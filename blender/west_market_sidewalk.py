"""Street-view fitted north sidewalk opposite the west campus market, OSM 759150549."""

from bisect import bisect_right
from functools import lru_cache
from math import ceil, hypot, sqrt

from geometry import Mesh, tile_material
from road_review_west import _sampler

NODE = 'site-sidewalk-west-market-north'
WEST, EAST = -584.80, -520.85
END = (
    EAST + 2.1
)  # only the concrete landing at the east drop, not the whole access aisle
WIDTH = 5.5
BED = (WEST - 2, -229, END + 3, -219.5)
BOUNDS = (BED[0] - 1, -236, BED[2] + 1, -214)
FRONT_GRATES = (-581.1, -565.0, -554.4, -545.7, -534.3, -528.4, -523.1)
GRATES = tuple((x, 0.99) for x in FRONT_GRATES) + ((-583.65, 4.51), (-522.2, 4.51))
HALF = 0.61
CROSSFALL = 0.017
ROAD_SLOPE_LIMIT = 0.073


def edges(x):
    return -227.625 + (x + 550) * 0.009, -222.155 + (x + 550) * 0.0179


def corner_inset(d, r):
    return 0.0 if d >= r else r - sqrt(max(0.0, d * (2 * r - d)))


def grade_profile(road):
    # Closest midrange of upper/lower Lipschitz envelopes. This moderates the
    # existing 9.8% street rise while staying within a low kerb of its edge.
    xs = [BED[0] + i * 0.5 for i in range(ceil((BED[2] - BED[0]) * 2) + 1)]
    zs = [road(x, edges(x)[0] - 0.14) for x in xs]
    levels = []
    for x in xs:
        low = min(z + ROAD_SLOPE_LIMIT * abs(x - t) for t, z in zip(xs, zs))
        high = max(z - ROAD_SLOPE_LIMIT * abs(x - t) for t, z in zip(xs, zs))
        levels.append((low + high) / 2)

    def datum(x):
        i = max(0, min(len(xs) - 2, bisect_right(xs, x) - 1))
        return levels[i] + (levels[i + 1] - levels[i]) * (x - xs[i]) * 2

    return datum


def local_bed(terrain, datum):
    """Seat the paving in a narrow earth bed. Retain the drivable surfaces."""
    from road_review_east import _grade_ground

    old = _sampler(terrain, BOUNDS)

    def target(x, y):
        front, back = edges(x)
        # The lower face of the small east landing follows the same longitudinal
        # grade as the street. Feather only outside the supported top.
        dx = max(WEST - x, x - END, 0)
        dy = max(front - y, y - back, 0)
        fade = max(0, 1 - hypot(dx / 1.65, dy / 1.35))
        z = old(x, y)
        bed = datum(x) + CROSSFALL * (y - front) - 0.115
        return z + fade * (bed - z)

    _grade_ground(terrain, BED, target, 1.0)


def apply(base, colors):
    if NODE in base:
        return
    road = _sampler(base['roads'], BOUNDS)
    datum = grade_profile(road)
    local_bed(base['terrain'], datum)
    ground = _sampler(base['terrain'], BOUNDS)
    tile_material(
        colors, 'westWalkRedBond', 'road-review-west-red-bond.png', (0.36, 0.12, 0.09)
    )
    tile_material(
        colors, 'westMarketGrate', 'west-market-grate.png', (0.09, 0.18, 0.12)
    )
    out = Mesh()

    @lru_cache(None)
    def section(s, d):
        x = s + corner_inset(d, 2.05) * max(0, 1 - (s - WEST) / 3.2)
        x -= corner_inset(d, 1.05) * max(0, 1 - (EAST - s) / 2.0)
        front, back = edges(x)
        # Reserve the last 16 cm for the independent parking-side retaining edge.
        y = front + (back - 0.16 - front) * d / WIDTH
        across = max(0, min(1, (d - 1.4) / 0.65, (3.8 - d) / 0.65))
        along = max(0, 1 - (EAST - s) / 4.8)
        z = datum(x) + CROSSFALL * (y - front) + 0.125 - 0.117 * across * along
        return (x, y, z)

    rows = {WEST, WEST + 0.15, WEST + 3.2, EAST - 4.8, EAST - 2, EAST - 0.15, EAST}
    rows.update(range(-584, -520))
    cols = {
        0,
        0.038,
        0.15,
        0.34,
        0.65,
        1,
        1.4,
        2.05,
        2.5,
        3.15,
        3.8,
        4,
        4.7,
        WIDTH - 0.14,
        WIDTH,
    }
    for s, d in GRATES:
        rows.update((s - HALF, s + HALF))
        cols.update((d - HALF, d + HALF))
    # Dense circumferential sampling at the street-facing arc; avoid skewed
    # parameter cells turning a planar longitudinal ramp into a steep corner.
    cols.update((0.01, 0.08, 0.23, 0.46, 0.81, 1.68))
    rows, cols = sorted(rows), sorted(cols)
    for a, b in zip(rows, rows[1:]):
        for c, e in zip(cols, cols[1:]):
            s, d = (a + b) / 2, (c + e) / 2
            st = [(a, c), (b, c), (b, e), (a, e)]
            pts = [section(*pair) for pair in st]
            pit = next(
                ((u, v) for u, v in GRATES if abs(s - u) < HALF and abs(d - v) < HALF),
                None,
            )
            mat = colors['westWalkRedBond']
            uv = [((x - WEST) / 0.85, (y + 228) / 0.85) for x, y, _ in pts]
            if pit:
                mat = colors['westMarketGrate']
                uv = [
                    ((u - pit[0]) / (2 * HALF) + 0.5, (v - pit[1]) / (2 * HALF) + 0.5)
                    for u, v in st
                ]
            elif d < 0.15 or d > WIDTH - 0.14 or s < WEST + 0.15 or s > EAST - 0.15:
                mat, uv = colors['curb'], None
            out.face(pts, mat, uv)

    def skirt(a, b, mat):
        out.face(
            [
                a,
                (*a[:2], min(a[2] - 0.02, ground(*a[:2]) - 0.055)),
                (*b[:2], min(b[2] - 0.02, ground(*b[:2]) - 0.055)),
                b,
            ],
            mat,
        )

    perimeter = (
        [(s, 0) for s in rows]
        + [(EAST, d) for d in cols[1:]]
        + [(s, WIDTH) for s in rows[-2::-1]]
        + [(WEST, d) for d in cols[-2:0:-1]]
    )
    for first, second in zip(perimeter, perimeter[1:] + perimeter[:1]):
        skirt(section(*first), section(*second), colors['curb'])

    # The rear parking edge is visibly above the bricks in the middle views.
    # Contain the retained higher road here, outside the pedestrian surface.
    def wall(s):
        a = section(s, WIDTH)
        x, y, z = a
        back = edges(x)[1]
        weight = max(0, min(1, (s - WEST) / 3, (EAST - s) / 3))
        h = z + max(0.035, (road(x, back + 0.12) - z) * weight)
        return a, (x, y, h), (x, back, h)

    for s, t in zip(rows, rows[1:]):
        a, b, c = wall(s)
        d, e, f = wall(t)
        out.face([a, d, e, b], colors['curb'])
        out.face([b, e, f, c], colors['curb'])
        skirt(f, c, colors['curb'])
    for s in (WEST, EAST):
        a, b, c = wall(s)
        end = [(*a[:2], ground(*a[:2]) - 0.055), b, c, (*c[:2], ground(*c[:2]) - 0.055)]
        out.face(end if s == WEST else list(reversed(end)), colors['curb'])

    # Documented east concrete receiver. Only the 2.1 m landing on the street
    # side of the parking aisle is needed to join the ramp to the existing road.
    def landing(t, d):
        lip = section(EAST, d)
        x = lip[0] + t * (END - lip[0])
        front, back = edges(x)
        y = front + (back - 0.16 - front) * d / WIDTH
        street = road(x, front - 0.14)
        blend = max(0, 1 - d / 1.4)
        z = datum(x) + CROSSFALL * (y - front) + (street - datum(x)) * blend
        return (x, y, z)

    landing_cols = [d for d in cols if d <= 3.8]
    for c, e in zip(landing_cols, landing_cols[1:]):
        for i in range(3):
            a, b = i / 3, (i + 1) / 3
            out.face(
                [landing(t, d) for t, d in ((a, c), (b, c), (b, e), (a, e))],
                colors['drainStone'],
            )
        skirt(landing(1, c), landing(1, e), colors['drainStone'])
    for i in range(3):
        a, b = i / 3, (i + 1) / 3
        skirt(landing(a, 0), landing(b, 0), colors['drainStone'])
        skirt(landing(b, 3.8), landing(a, 3.8), colors['drainStone'])
    base[NODE] = out
