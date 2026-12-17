"""Rebuild the optional street planting and lamp layer from the *delivered* scene.

Run after terrain or building exports. The editable trees are left untouched.
Coordinates are east, north, elevation in metres (the first five fields of a
tree match vegetation.json). Render estimates, not a survey of individual trees.
"""

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import shapely as sh

import vegetation_exclusions as ground
import vegetation_reservations as crowns
from avenue_furniture import avenue_details, sidewalk_wells

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'public/data'


def read(name):
    return json.loads((DATA / f'{name}.json').read_text())


def source(name):
    return json.loads((ROOT / 'data' / f'{name}.json').read_text())


def keep_open():
    north = next(s for s in read('sites')['sites'] if s['id'] == 'library-north')
    # Keep the two reviewed open spaces. Do not re-seed vegetable plots,
    # the cleared construction site or areas with individually traced crowns.
    return sh.union_all(
        [
            sh.Polygon(read('campus-roads')['lawn']['polygon']),
            sh.Polygon(north['pavingPolygon']),
            sh.Polygon(source('east-graduate-construction-site')['polygon']),
            *[sh.Polygon(p) for p in source('east-north-field-vegetation')['beds']],
            sh.box(-39, -595, 114, -459),  # mapped west dorm canopy
            sh.box(-392, -1237, -356, -964),  # Yucai memorial walk and portal sightline
            sh.box(-397, -1298, -350, -1236),  # south gate planting islands
            # Tall infill must not obscure the paired stairs and doors in the
            # October 2026 front view of the agricultural lecture hall.
            sh.Polygon([(147, 459), (171, 459), (177, 507), (141, 507)]),
            # Keep the time gate legible looking up its lawn from the library.
            sh.Polygon([(174, -389), (197, -343), (214, -350), (226, -397)]),
            *[
                sh.Polygon(b['northForm']['portalCeiling']).convex_hull.buffer(3)
                for b in read('buildings')
                if b.get('northForm', {}).get('portalCeiling')
            ],
        ]
    )


def library_square():
    # Open apron from the two garden fronts to the red edge of the road.
    # Trace in the axis of the building so the west corner cannot leak
    # onto the library steps or the avenue across the carriageway.
    arch = next(
        b['architecture'] for b in read('buildings') if b.get('landmark') == 'library'
    )
    x, n = arch['origin']
    c, s = math.cos(arch['angle']), math.sin(arch['angle'])
    return sh.Polygon(
        [
            (x + c * u - s * v, n + s * u + c * v)
            for u, v in [(-50.5, 36), (50.4, 36), (50.4, 67.34), (-50.5, 67.34)]
        ]
    )


def entrance_views():
    # Keep doorway approaches clear from step to kerb. These exclusions apply
    # only to the generated layer, never to the individually modelled trees.
    return sh.union_all(
        [
            sh.Polygon(
                [(812, 5), (823, 5), (867, 10), (867, 26), (823, 30), (812, 30)]
            ),
            sh.box(598, 750, 641, 763),
            library_square(),
            sh.box(-111, -787.5, -98, -768),  # Teaching 2, recessed south lobby
            sh.box(-124.44, -822.33, -37.96, -804.99),  # Yulin's two south entrances
            # Hospital. Keep generated beds and roadside stems away from
            # the existing ramps, the cycle shelter and the two aprons.
            sh.Polygon(
                [
                    (363.313, -246.677),
                    (373.824, -290.072),
                    (389.054, -286.384),
                    (380.045, -249.189),
                    (420.029, -239.505),
                    (418.527, -233.304),
                ]
            ),
            # Agriculture. Two planted strips along the south drive and
            # the two short links into the lower carriageway.
            sh.Polygon(
                [(266.8, -364.8), (263.9, -351.5), (346.4, -332.9), (349.4, -346.2)]
            ),
            sh.Polygon(
                [
                    (264.86, -399.94),
                    (262.88, -391.16),
                    (272.64, -388.96),
                    (274.62, -397.74),
                ]
            ),
            sh.Polygon(
                [
                    (359.85, -370.2),
                    (361.34, -376.85),
                    (368.95, -375.13),
                    (367.44, -368.4),
                ]
            ),
            # Animal Science's two palms, the bronze and the cycle edge.
            sh.Polygon(
                [
                    (283.56, -267.47),
                    (281.21, -255.71),
                    (323.37, -247.27),
                    (326.51, -262.95),
                    (310.43, -269.23),
                    (296.70, -271.98),
                    (295.33, -265.12),
                ]
            ),
            # Keep the diagonal Sports doorway and flagged post clear.
            sh.Polygon(
                [
                    (-169, -446),
                    (-149, -443),
                    (-149, -418),
                    (-160, -417),
                    (-161, -435),
                    (-169, -441),
                ]
            ),
            sh.box(-229, -750, -213, -723),  # Computer College, north stair
            sh.box(
                463.7, -247.1, 476.9, -240.14
            ),  # Teaching 11, lane opposite the two stairs
            # Civil Engineering. Two staked trees flank the grass oval.
            sh.box(-498.3, -863.45, -466.9, -845.2),
            sh.box(-435.9, -875.5, -317.9, -844.0),  # North laboratory square
            sh.box(276.5, -15, 285, 24),  # Activity Centre, curved south facade
            sh.box(-886, 730, -874, 744),  # Veterinary Hospital, west entrance
            sh.Polygon(
                [(435, -366), (449, -364), (471, -401), (461, -405), (440, -374)]
            ),  # residence canopy
        ]
    )


class Grid:
    def __init__(self, path):
        self.path = path
        meta = json.loads((path / 'grid.json').read_text())
        self.e, self.n, self.scale = meta['x0'], meta['n0'], meta['scale']
        self.shape = meta['height'], meta['width']
        self.z = self.channel('elevation', np.float32)
        self.flags = self.channel('flags')
        self.street = self.channel('boulevard')
        self.lane = self.channel('lane')
        self.walk = self.channel('path')
        self.wall = self.channel('wall')
        self.fixed = self.channel('obstacle')
        self.hard = self.channel('hard')
        self.lawn = self.flags == 1
        boundary = sh.union_all(
            [sh.Polygon(r) for r in read('campus-boundary')['rings']]
        )
        self.boundary = boundary
        self.available = boundary.buffer(-1.2).difference(keep_open().buffer(0.6))
        sh.prepare(self.available)

    def channel(self, name, dtype=np.uint8):
        return np.memmap(self.path / name, dtype=dtype, mode='r', shape=self.shape)

    def candidates(self, mask, step):
        r, c = np.nonzero(mask[::step, ::step])
        r *= step
        c *= step
        inside = sh.contains_xy(
            self.available, self.e + c / self.scale, self.n + r / self.scale
        )
        return r[inside], c[inside]

    def point(self, r, c):
        return [
            self.e + c / self.scale,
            self.n + r / self.scale,
            round(float(self.z[r, c]), 5),
        ]


def reserve(mask, r, c, radius):
    """Radius and indices are in half-metre cells."""
    left, bot = max(0, c - radius), max(0, r - radius)
    right, top = min(mask.shape[1], c + radius + 1), min(mask.shape[0], r + radius + 1)
    y, x = np.ogrid[bot - r : top - r, left - c : right - c]
    mask[bot:top, left:right] |= x * x + y * y <= radius * radius


def jitter(rows, columns, salt):
    """Cell-local tie-breakers. Moving one kerb must not re-seed the whole campus."""
    code = (
        rows.astype(np.uint32) * 0x9E3779B1
        + columns.astype(np.uint32) * 0x85EBCA77
        + salt
    )
    code = (code ^ (code >> 16)) * 0x7FEB352D
    code = (code ^ (code >> 15)) * 0x846CA68B
    return (code ^ (code >> 16)) / 4294967296.0


def preserve_edge_trees(g, rows):
    """Retain the planted north row and gate trees without relying on external walls."""
    retained = []
    for x, n, h, kind in source('campus-edge-trees'):
        i, j = round((n - g.n) * g.scale), round((x - g.e) * g.scale)
        if not g.lawn[i, j] or not sh.contains_xy(g.available, x, n):
            continue
        clearance = (float(g.fixed[i, j]) / 10 - 0.61) / 1.09
        height = round(min(h, clearance / (0.399, 0.282, 0.251)[kind]), 1)
        if height >= (7.4, 6.9, 7.8)[kind]:
            retained.append([x, n, height, kind, g.point(i, j)[2]])
    free = [
        row for row in rows if all(math.dist(row[:2], p[:2]) > 7.4 for p in retained)
    ]
    return free + retained


def trees(g):
    # Prefer the planting strip immediately behind each walk, then gaps
    # in the line along secondary lanes and the paths in residential courts.
    # In the north there are also three planted courts enclosed by the
    # teaching wings, separated from the main walk by a whole building.
    north = g.n + np.arange(g.shape[0])[:, None] / g.scale > 1170
    frontage = (
        (g.street <= 86) | (g.lane <= 48) | (g.walk <= 50) | (north & (g.wall < 90))
    )
    r, c = g.candidates(g.lawn & frontage & (g.hard >= 10) & (g.fixed >= 24), 2)
    main = g.street[r, c].astype(float)
    lane = g.lane[r, c].astype(float)
    foot = g.walk[r, c].astype(float)
    rank = np.minimum.reduce([abs(main - 46), 18 + abs(lane - 22), 26 + abs(foot - 19)])
    rank += jitter(r, c, 1928) * 12
    accent = jitter(r, c, 1929)
    shape = jitter(r, c, 1930)
    heights = jitter(r, c, 1931)
    spacing_jitter = jitter(r, c, 1932)
    occupied = np.zeros(g.shape, bool)
    # Keep the existing north portal lamp at Teaching 6 clear of infill
    # crowns when the new walks change the ranking of candidate cells.
    reserve(
        occupied,
        round((-92 - g.n) * g.scale),
        round((267 - g.e) * g.scale),
        round(3.65 * g.scale),
    )
    for x, n, h, *_ in read('vegetation'):
        reserve(
            occupied,
            round((n - g.n) * 2),
            round((x - g.e) * 2),
            round(2 * max(5.9, h * 0.56)),
        )
    result = []
    for k in np.argsort(rank, kind='stable'):
        i, j = int(r[k]), int(c[k])
        if occupied[i, j]:
            continue
        e, n, z = g.point(i, j)
        if (
            max(
                abs(g.z[i + dy, j + dx] - z)
                for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]
            )
            > 0.18
        ):
            continue
        # Geometry radii are bounded in the shared street tree templates.
        # Campus courtyards have more compact broadleaves. Palm accents
        # are confined to the gate approaches and the teaching axis.
        clearance = (float(g.fixed[i, j]) / 10 - 0.61) / 1.09
        at_gate = (e < -738 and -262 < n < -211) or (-442 < e < -309 and n < -1130)
        axis = (134 < e < 345 and -548 < n < -60) or (
            -475 < e < -291 and -1140 < n < -955
        )
        if at_gate or (axis and accent[k] < 0.16):
            kind = 2
        else:
            kind = int(clearance < 3.4 or shape[k] < 0.18)
        h = round(
            min(9.5 + 4.3 * heights[k], clearance / (0.399, 0.282, 0.251)[kind]), 1
        )
        if h < (7.4, 6.9, 7.8)[kind]:
            continue
        result.append([e, n, h, kind, z])
        spacing = (7.5 if main[k] < 64 or n > 1170 else 9.5) + spacing_jitter[k] * 2.8
        reserve(occupied, i, j, round(2 * max(spacing, h * 0.78)))
    return preserve_edge_trees(g, result)


def lamps(g, trees):
    # A short outreach towards the carriageway. The stem is seated on
    # the actual walk or verge, never on lane paint or a junction surface.
    north = g.n + np.arange(g.shape[0])[:, None] / g.scale > 1160
    lane = np.where(north, g.walk, g.lane)
    strip = (lane >= 8) & (lane <= 17)
    r, c = g.candidates(
        strip & (g.lawn | ((g.flags & 254) == 4)) & (g.fixed >= 8) & (g.lane >= 7), 1
    )
    score = (
        abs(lane[r, c].astype(float) - 10)
        + jitter(r, c, 1933) * 4
        + (g.street[r, c] > 20) * 8
    )
    occupied = np.zeros(g.shape, bool)
    # The lamp reaches 1.08 m toward the road, with a further .41 m
    # for the housing. Check the end as well as the base against crowns.
    for e, n, h, kind, *_ in trees:
        radius = (0.445, 0.39, 0.33, 0.43)[kind] * h + 0.35
        reserve(
            occupied, round((n - g.n) * 2), round((e - g.e) * 2), math.ceil(radius * 2)
        )
    positions = []
    for k in np.argsort(score, kind='stable'):
        i, j = int(r[k]), int(c[k])
        if occupied[i, j]:
            continue
        u = int(lane[i, j - 2]) - int(lane[i, j + 2])
        v = int(lane[i - 2, j]) - int(lane[i + 2, j])
        if math.hypot(u, v) < 13:
            continue
        e, n, z = g.point(i, j)
        angle = round(math.atan2(v, u), 3)
        if any(
            occupied[i + round(d * math.sin(angle)), j + round(d * math.cos(angle))]
            for d in (1, 2, 3)
        ):
            continue
        post = [e, n, z, angle]
        # White standards with paired panels are visible on the May 2026
        # Huicui lawn photo and along the north side of Huixue in 2019.
        chongwen = -305 < e < -282 and -1140 < n < -923 and g.street[i, j] <= 17
        lawn = -146 < e < -133 and -568 < n < -464
        hall = -258 < e < -175 and -459 < n < -455
        if ((chongwen or lawn) and abs(u) > abs(v)) or (hall and abs(u) < abs(v)):
            post.append(2)
        positions.append(post)
        reserve(occupied, i, j, 43 if g.street[i, j] < 21 else 50)
    return positions


def gate_frontages(g, existing):
    """Only the four gate-side trees rooted on the campus side of the line."""
    stems = [
        (-816, -213, 10.1, 0),
        (-807, -213, 9.9, 1),
        (-821, -201, 10.4, 0),
        (827, 4, 8.2, 0),
    ]
    result = []
    for e, n, h, kind in stems:
        r, c = round((n - g.n) * 2), round((e - g.e) * 2)
        x, y, z = g.point(r, c)
        radius = h * (0.4, 0.282, 0.251)[kind]
        if not g.lawn[r, c] or g.hard[r, c] < 13 or g.wall[r, c] < 11 * radius + 5:
            continue
        if np.ptp(g.z[r - 1 : r + 2, c - 1 : c + 2]) > 0.32:
            continue
        if any(
            math.dist((x, y), row[:2]) < max(7.4, h * 0.69, row[2] * 0.61)
            for row in existing + result
        ):
            continue
        result.append([x, y, h, kind, z])
    return result


def planting(g, trees, lamps):
    # Follow the contour of each road or path, not the axis of the map.
    # Keep both ends of a bed on turf, even on corners or sloping ground.
    route = np.minimum(g.walk, g.lane)
    r, c = g.candidates(g.lawn & (g.hard >= 10) & (route <= 29) & (g.fixed > 14), 1)
    occupied = np.zeros(g.shape, bool)
    for e, n, *_ in trees + lamps:
        reserve(occupied, round((n - g.n) * 2), round((e - g.e) * 2), 4)
    score = abs(route[r, c].astype(float) - 14) + jitter(r, c, 1934) * 5
    result = []
    for k in np.argsort(score, kind='stable'):
        i, j = int(r[k]), int(c[k])
        if occupied[i, j]:
            continue
        e, n, z = g.point(i, j)
        # Recesses and deliberate openings in the hedge, with longer runs
        # on the major avenues. No fencing off paths across open lawns.
        if math.sin(e * 0.152 + n * 0.16) + math.cos(n * 0.094 - e * 0.19) < (
            -0.35 if g.street[i, j] < 100 else 0.57
        ):
            continue
        u = int(route[i + 3, j]) - int(route[i - 3, j])
        v = int(route[i, j - 3]) - int(route[i, j + 3])
        if math.hypot(u, v) < 21:
            continue
        angle = math.atan2(v, u)
        a, b = round(3 * math.cos(angle)), round(3 * math.sin(angle))
        lo, hi = (i - b, j - a), (i + b, j + a)
        if (
            min(g.hard[lo], g.hard[hi]) < 10
            or occupied[lo]
            or occupied[hi]
            or max(abs(z - g.z[lo]), abs(z - g.z[hi])) > 0.16
            or abs((g.z[lo] + g.z[hi]) / 2 - z) > 0.065
        ):
            continue
        flowering = math.sin(e * 0.15 + n * 0.06) + math.sin(n * 0.28 - e * 0.02) > 1.04
        result.append(
            [
                e,
                n,
                z,
                round(angle, 3),
                round(float(g.z[hi] - g.z[lo]) / 3, 3),
                int(flowering),
            ]
        )
        reserve(occupied, i, j, 6)
    return result


def beds_on_ground(g, beds, masks):
    if not beds:
        return []
    # Swept footprint of the largest template (including flowering tips).
    u, v = np.meshgrid(np.linspace(-1.91, 1.91, 11), np.linspace(-0.82, 0.82, 5))
    e, n, z, angle, slope, _ = (a[:, None] for a in np.array(beds).T)
    x = e + u.flatten() * np.cos(angle) - v.flatten() * np.sin(angle)
    y = n + u.flatten() * np.sin(angle) + v.flatten() * np.cos(angle)
    col = np.rint((x - g.e) * g.scale).astype(int)
    row = np.rint((y - g.n) * g.scale).astype(int)
    height = z + slope * u.flatten()
    ok = g.lawn[row, col] & (np.abs(g.z[row, col] - height) < 0.18)
    corners = np.array([0, 10, 54, 44])
    outlines = sh.polygons(np.stack([x[:, corners], y[:, corners]], axis=2))
    usable = (
        ok.all(axis=1)
        & sh.contains(g.available, outlines)
        & sh.disjoint(entrance_views(), outlines)
    )
    hits, _ = sh.STRtree([m.geometry for m in masks]).query(
        outlines, predicate='intersects'
    )
    usable[hits] = False
    return [r for r, valid in zip(beds, usable, strict=True) if valid]


def east_lakeside_clearance(rows, lights, beds):
    """Keep the road and the brick walk past East 1B–3 free of infill."""

    def blocked(item, margin):
        x, n = item[:2]
        # Outer kerb of the parallel run in blender/east_lakeside.py.
        return -153 < n < -7 and 579.16 - 0.03136 * n - margin < x < 587.6 - 0.03136 * n

    def on_biyun_walk(item):
        x, n = item[:2]
        return 590 < x < 749 and -8.5 < n - 0.0825 * (x - 590) < -3.4

    return (
        [p for p in rows if not blocked(p, 0.45)],
        [p for p in lights if not blocked(p, 0.54)],
        [p for p in beds if not blocked(p, 3.45) and not on_biyun_walk(p)],
    )


def activity_court_clearance(rows, lights, beds):
    """Reserve the two drives, east door landing and recessed parking bays."""
    sys.path.insert(0, str(ROOT / 'blender'))
    try:
        from activity_drive import BAYS, axis, lane, west_axis, width
    finally:
        sys.path.pop(0)

    def clear(item, margin):
        x, n = item[:2]
        if not (210 < x < 366 and 4 < n < 110):
            return True
        if 42 < n < 109 and abs(x - west_axis(n)) < 4.45 + margin:
            return False
        if 5.75 < n < 89.35 and abs(x - axis(n)) < width(n) + margin:
            return False
        if 324.8 < x < 343 and 26 < n < 45.95:
            return False
        if 338 < x < 353 and 44.2 < n < 49.1:
            return False
        if 238 < x < 242.4 + margin and 79 < n < 84:
            return False
        return not any(
            start - margin < n < start + count * 2.62 + margin
            and 2.4 - margin < side * (x - lane(n)) < 7.9 + margin
            for side, start, count in BAYS
        )

    return (
        [p for p in rows if clear(p, 1.12)],
        [p for p in lights if clear(p, 0.68)],
        [p for p in beds if clear(p, 1.85)],
    )


def refit_activity_court(layout, posts):
    """Keep all hand-placed street furniture outside the edited court intact."""
    trees, lamps, beds = activity_court_clearance(
        layout['trees'], layout['lamps'], layout['beds']
    )
    seats = {(x, n): (z, angle) for x, n, z, angle in posts}
    if not seats or len(seats) != len(posts):
        raise ValueError('Missing or duplicate activity centre lamp seats')
    lights = []
    for lamp in lamps:
        xy = tuple(lamp[:2])
        if xy in seats:
            lamp = [*xy, *seats.pop(xy)]
        lights.append(lamp)
    if seats:
        raise ValueError(('Unmatched activity centre lamps', sorted(seats)))
    return {**layout, 'trees': trees, 'lamps': lights, 'beds': beds}


def generate(path):
    g = Grid(path)
    data = {name: read(name) for name in set(ground.INPUT_NAMES + crowns.INPUT_NAMES)}
    clear, _ = ground.ground_masks(data)
    reserved = crowns.crown_reservations(data)
    rows, _ = ground.filter_ground(trees(g), clear)
    rows, _ = crowns.filter_reservations(rows, reserved)
    # Respect the full crown at public lawns and platforms.
    open_ground = keep_open()
    rows = [
        row
        for row in rows
        if sh.Point(row[:2]).distance(open_ground)
        > row[2] * (0.4, 0.282, 0.251)[row[3]] + 0.2
    ]
    old = read('vegetation')
    wells = sidewalk_wells(g)
    # Tall palm at the outside of the east pier in the gate2026 photograph.
    # Retain both existing broadleaves to its east, off the pavement.
    x, n = -348, -1255
    r, c = round((n - g.n) * g.scale), round((x - g.e) * g.scale)
    assert g.lawn[r, c] and g.fixed[r, c] >= 44
    rows.append([x, n, 13.8, 2, g.point(r, c)[2]])
    entrances = entrance_views()
    rows = [row for row in rows if not sh.contains_xy(entrances, *row[:2])]
    # The tree pits built into the forecourts are fixed just like the
    # original avenue wells. Keep both the light arm and its stem clear.
    parking = json.loads((g.path / 'parking.json').read_text())
    planted = parking['trees']
    lights = lamps(g, old + wells + planted + rows)
    # Anchor the student centre lights on the finished stone, including
    # both the causeway and the graded section around the water tower.
    lights = [row for row in lights if not sh.contains_xy(entrances, *row[:2])]
    # Along Rongjiang the lamps are on the paved lake bank. Keep the
    # open aprons at the hotel, teaching wings and the Law School clear.
    lights = [p for p in lights if not (-826.3 < p[1] < -595.6 and -145 < p[0] < -125)]
    for post in parking.get('lampSeats', ()):
        lights = [p for p in lights if math.dist(p[:2], post[:2]) > 7]
        lights.append(post)
    # The south view through the Civil oval has a post at the east
    # end of the verge, clear of the lettering and the braced trunks.
    lights = [
        post
        for post in lights
        if not (-492 < post[0] < -470 and -867.5 < post[1] < -863.9)
    ]
    i, j = round((-865.5 - g.n) * g.scale), round((-474 - g.e) * g.scale)
    assert g.flags[i, j] == 5 and g.wall[i, j] > 50 and g.fixed[i, j] >= 8
    lights.append([*g.point(i, j), -1.571, 2])
    # Five-globe lamp standards flanking the main gate in the 2026 photo.
    # Keep them on the grass, outside both of the pedestrian openings.
    for x, n in source('south-gate-garden')['standards']:
        i, j = round((n - g.n) * g.scale), round((x - g.e) * g.scale)
        assert g.lawn[i, j] and g.fixed[i, j] >= 7
        anchor = g.point(i, j)
        lights = [lamp for lamp in lights if math.dist(lamp[:2], anchor[:2]) > 12]
        lights.append([*anchor, 0, 1])
    # One multi-globe standard can be seen on the eastern brick strip
    # in Teaching 10's 2020 entrance footage. Read its new paving height.
    i, j = round((-214 - g.n) * g.scale), round((178.5 - g.e) * g.scale)
    if g.flags[i, j] == 17 and g.wall[i, j] > 50:
        lights.append([*g.point(i, j), 0, 1])
    # Black five-globe standards down the palm walk west of Electrical
    # Engineering. Sample the actual stone between the regular pits.
    for n in (-837.0, -824.5, -812.0):
        j = round((-373.0 - g.e) * g.scale)
        i = round((n - g.n) * g.scale)
        if g.flags[i, j] == 17 and g.wall[i, j] > 15:
            lights.append([*g.point(i, j), 0, 1])
    # Resume the avenue lighting across the granite forecourt. Keep
    # each post outside the central view and next to its own palm island.
    for x in (-398.0, -357.5, -323.0):
        i = round((-852.0 - g.n) * g.scale)
        j = round((x - g.e) * g.scale)
        if g.flags[i, j] == 17 and g.wall[i, j] > 15:
            lights.append([*g.point(i, j), 0, 1])
    pits, drains = avenue_details(g, old + wells, lights)
    avenue = wells + planted + [[e, n, h, 0, z] for e, n, z, _, _, _, h in pits]
    # Prefer the measured kerb alignment over the infill on adjoining grass.
    centers = sh.STRtree(sh.points(np.asarray(avenue)[:, :2]))
    close, _ = centers.query(
        sh.points(np.asarray(rows)[:, :2]), predicate='dwithin', distance=5.85
    )
    discard = set(close)
    rows = [row for i, row in enumerate(rows) if i not in discard]
    beds = planting(g, old + rows + avenue, lights)
    beds = beds_on_ground(g, beds, clear)
    apron = library_square().buffer(2.4)
    beds = [b for b in beds if not sh.contains_xy(apron, *b[:2])]
    # The small hedge strips along the old grass verge would cross the new
    # granite drains in front of the comprehensive laboratory.
    beds = [b for b in beds if not (-436.2 < b[0] < -317.5 and -867.4 < b[1] < -844.6)]
    # The old strip under the Yulin parking bays meets the new grid,
    # and two low planters now follow the west entrance instead.
    beds = [
        b for b in beds if not (-126.61 < b[0] < -36.38 and -823.4 < b[1] < -788.15)
    ]
    # Reserve the new planted strip, including the inside of the curved
    # lake junction. Its hedges are placed on the modelled grade.
    beds = [
        b
        for b in beds
        if not (
            (243 < b[0] < 251 and 27 < b[1] < 31)
            or (288 < b[0] < 294 and 7 < b[1] < 16)
            or (320 < b[0] < 337 and -7.5 < b[1] < -3)
            or (
                220 < b[0] < 315
                and -11.5
                < (b[0] - 280.4307) * 0.38915 + (b[1] - 11.065) * 0.92118
                < -7.93
            )
        )
    ]

    # The stadium forecourt has its own surveyed tree pits and light standards.
    # Filter after placement so the seed and spacing elsewhere stay identical.
    def off_stadium(p):
        return not (-125.94 < p[0] < -45.8 and -439.65 < p[1] < -393.0)

    # The south steps of the laboratory have a broad crown inside the
    # editable Yucai Plaza model. Keep its original infill clearance after
    # the canopy height adjustment changed the rasterized planting mask.
    rows = [
        p
        for p in rows
        if off_stadium(p) and math.hypot(p[0] + 348.59, p[1] + 940.74) > 12.6
    ]
    lights = [p for p in lights if off_stadium(p)]
    beds = [p for p in beds if off_stadium(p)]
    rows, lights, beds = east_lakeside_clearance(rows, lights, beds)
    rows, lights, beds = activity_court_clearance(rows, lights, beds)

    # The materials forecourt carries its own tree grilles. Leave the stair
    # axis and the northern parking strip clear of generated lawn planting.
    def off_plaza(p):
        return not (-490.25 < p[0] < -462.25 and -925.85 < p[1] < -874.10)

    rows = [p for p in rows if off_plaza(p)]
    beds = [p for p in beds if off_plaza(p)]
    frontage = gate_frontages(g, old + rows + avenue) + planted
    for name, items in [
        ('base', old),
        ('infill', rows),
        ('frontage', frontage),
        ('avenue', avenue),
        ('shrubs', parking['shrubs']),
        ('shuttles', parking['shuttles']),
        ('island', parking['island']),
        ('beds', beds),
    ]:
        if (
            items
            and not sh.intersects_xy(
                g.boundary, *np.array([p[:2] for p in items]).T
            ).all()
        ):
            raise ValueError(f'Plants outside campus in {name}')
    return {
        'trees': rows,
        'frontage': frontage,
        'lamps': lights,
        'beds': beds,
        'pits': pits,
        'wells': wells,
        'drains': drains,
        'shrubs': parking['shrubs'],
        'cycles': parking['cycles'],
        'shuttles': parking['shuttles'],
        'island': parking['island'],
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--grid', type=Path, help='reuse a local decoded grid during layout iteration'
    )
    parser.add_argument(
        '--activity-court',
        action='store_true',
        help='clear the student centre drives and reseat lights in the existing layout',
    )
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        if not args.grid:
            subprocess.run(
                ['node', 'scripts/streetscape-ground.mjs', tmp], cwd=ROOT, check=True
            )
        grid = args.grid or Path(tmp)
        if args.activity_court:
            parking = json.loads((grid / 'parking.json').read_text())
            layout = refit_activity_court(
                read('streetscape'), parking['activityLampSeats']
            )
        else:
            layout = generate(grid)
        print({key: len(rows) for key, rows in layout.items()})
        (DATA / 'streetscape.json').write_text(
            json.dumps(layout, separators=(',', ':')) + '\n'
        )
