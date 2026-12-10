"""Grade the grass banks between the physics terrace and its three service drives."""

from functools import lru_cache
from itertools import groupby
from math import ceil, floor

from mathutils.bvhtree import BVHTree

from geometry import Mesh
from refine_roads_west import _bands, _source_uv
from shore_geometry import bounds, overlaps
from site_geometry import mesh_triangles
from terrain_patch import append_patch_triangles, clone_unselected_faces, smooth

WINDOW = (-749, -892, -620, -791)
STATION = 4
# The construction cuts feather out 4.5 m from the asphalt. Stay inside the
# inner scar to retain the surveyed 8.85 m terrace and its original rim.
INNER_WIDTH = 3.5
WEST_EDGE = 2.85
NORTH_EDGE = 2.75
EAST_EDGE = 4.28


def west_x(y):
    # way/759096572 turns due south at the end of the lab's west wing.
    return -710.77 - max(0, y + 864.85) * 0.18575


def north_y(x):
    return -801.60 + (x + 722.5) * 0.01408


def east_x(y):
    return -622.59 - (y + 874.68) * 0.0242


def north_crest(x):
    return north_y(x) - NORTH_EDGE - INNER_WIDTH


def section(start, end, ties, ground):
    rows = [tuple(ground(*p) for p in ties(s)) for s in range(start, end + 1, STATION)]

    def elevations(s):
        t = (s - start) / STATION
        i = min(len(rows) - 2, max(0, floor(t)))
        f = min(1, max(0, t - i))
        return tuple(a + f * (b - a) for a, b in zip(rows[i], rows[i + 1]))

    return elevations


def ground_sampler(terrain, grass):
    vertices, polygons = [], []
    for face, mat in zip(terrain.f, terrain.m):
        if mat != grass:
            continue
        pts = [terrain.v[i] for i in face]
        if overlaps(bounds(pts), WINDOW):
            start = len(vertices)
            polygons.append(tuple(range(start, start + len(pts))))
            vertices.extend(pts)
    tree = BVHTree.FromPolygons(vertices, polygons)

    def ground(x, y):
        hit = tree.ray_cast((x, y, 90), (0, 0, -1))[0]
        if hit is None:
            raise ValueError(f'Missing physics bank tie at ({x}, {y})')
        return hit.z

    return ground


def batter(z, d, width, toe, crest, end):
    if not (0 < d < width and end > 0):
        return None
    # A rounded grass toe meets the existing subgrade. Blend the last two
    # metres into the in-situ soil on the crest, clear of the plinth.
    roll = min(0.9, width / 8)
    rise = d * d / (2 * roll) if d < roll else d - roll / 2
    target = toe + (crest - toe) * rise / (width - roll / 2)
    w = smooth(d / 0.5) * smooth((width - d) / min(2, width / 4)) * smooth(end)
    return z + w * (target - z)


def cut_along(poly, offset, stations):
    """Cut a source triangle at straight kerb and crest lines in plan."""
    projected = [(*p, offset(p[0], p[1])) for p in poly]
    for part in _bands(projected, 5, stations):
        yield [p[:5] for p in part]


def bank_cells(poly):
    x0, y0, x1, y1 = bounds(poly)
    step = 1.5
    ys = [step * i for i in range(floor(y0 / step) + 1, ceil(y1 / step))]
    if y0 < -864.85 < y1:
        ys = sorted(set([*ys, -864.85]))
    xs = [step * i for i in range(floor(x0 / step) + 1, ceil(x1 / step))]
    # The west road turns at y=-864.85. On each side every offset below is
    # affine, so both sides of a cut share precisely the same XYZ and UVs.
    for row in _bands(poly, 1, ys):
        for cell in _bands(row, 0, xs):
            pieces = [cell]
            for offset, edges in FENCES:
                pieces = [part for q in pieces for part in cut_along(q, offset, edges)]
            yield from pieces


FENCES = (
    (lambda x, y: x - west_x(y), (-21, -WEST_EDGE, WEST_EDGE, WEST_EDGE + INNER_WIDTH)),
    (lambda x, y: north_y(x) - y, (NORTH_EDGE, NORTH_EDGE + INNER_WIDTH)),
    (lambda x, y: east_x(y) - x, (EAST_EDGE, EAST_EDGE + INNER_WIDTH)),
)


def fit_banks(terrain, grass, grade):
    selected, local = [], Mesh()
    for i, (face, mat) in enumerate(zip(terrain.f, terrain.m)):
        if mat != grass:
            continue
        pts = [terrain.v[k] for k in face]
        if overlaps(bounds(pts), WINDOW):
            selected.append(i)
            local.face(pts, mat, _source_uv(terrain, i, pts, True))
    changed, patch = set(), Mesh()
    for i, triangles in groupby(mesh_triangles(local), key=lambda item: item[1]):
        uv = dict(zip(local.f[i], local.face_uvs[i]))
        rebuilt = Mesh()
        moved = False
        for ids, _ in triangles:
            poly = [(*local.v[k], *uv[k]) for k in ids]
            for cell in bank_cells(poly):
                pts = [(x, y, grade(x, y, z)) for x, y, z, _, _ in cell]
                if any(abs(a[2] - b[2]) > 1e-7 for a, b in zip(pts, cell)):
                    moved = True
                append_patch_triangles(rebuilt, cell, pts, grass)
        if moved:
            changed.add(selected[i])
            patch.extend(rebuilt)
    result = clone_unselected_faces(terrain, changed)
    result.extend(patch)
    return result


def grade_physics_verges(terrain, grass):
    ground = ground_sampler(terrain, grass)
    west = section(
        -892,
        -792,
        lambda y: (
            (west_x(y), y),
            (west_x(y) - 21, y),
            (west_x(y) + WEST_EDGE + INNER_WIDTH, y),
        ),
        ground,
    )
    north = section(
        -724, -624, lambda x: ((x, north_y(x)), (x, north_crest(x))), ground
    )
    east = section(
        -888,
        -800,
        lambda y: ((east_x(y), y), (east_x(y) - EAST_EDGE - INNER_WIDTH, y)),
        ground,
    )

    @lru_cache(maxsize=262144)
    def grade(x, y, z):
        if not (WINDOW[0] < x < WINDOW[2] and WINDOW[1] < y < WINDOW[3]):
            return z
        west_offset = x - west_x(y)
        north_verge = north_y(x) - NORTH_EDGE
        east_verge = east_x(y) - EAST_EDGE
        fitted = []

        def add(d, width, toe, crest, end):
            h = batter(z, d, width, toe, crest, end)
            if h is not None:
                fitted.append(h)

        toe, outside, inside = west(y)
        end = min((y + 892) / 9, (-791 - y) / 10)
        if west_offset < 0:
            add(-west_offset - WEST_EDGE, 21 - WEST_EDGE, toe, outside, end)
        elif y < north_verge:
            width = INNER_WIDTH
            add(
                west_offset - WEST_EDGE,
                width,
                toe,
                inside,
                min(end, (north_verge - y) / 2),
            )

        if west_offset > WEST_EDGE and x < east_verge and y < north_verge:
            # The north gallery, its stairs and the return landing have
            # concrete piers extending from the facade to the road shoulder.
            clearance = max(-675.6 - x, x + 638.2)
            toe, crest = north(x)
            add(
                north_verge - y,
                north_verge - north_crest(x),
                toe,
                crest,
                min((west_offset - WEST_EDGE) / 2, (east_verge - x) / 2, clearance / 3),
            )

        if -888 < y < -802 and x > -634.5 and y < north_verge:
            # Preserve the two independent raised approaches and stair bases
            # on the east frontage. Run the batter out on either side.
            stairs = max(-837.0 - y, y + 820.3)
            short_drive = max(-864.3 - y, y + 852.9)
            toe, crest = east(y)
            add(
                east_verge - x,
                INNER_WIDTH,
                toe,
                crest,
                min((y + 888) / 6, (north_verge - y) / 3, stairs / 3, short_drive / 3),
            )
        return min(fitted) if fitted else z

    # Split long source triangles before moving the bank. A triangle whose
    # apex lies on the verge can otherwise pull soil out from under the lab.
    return fit_banks(terrain, grass, grade)
