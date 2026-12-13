"""Restore the service lane between the civil annex and the western apartment block.

Street views at the lane mouth show a 4 m carriageway with kerbs on both sides,
a planting strip against the apartment and a lawn against the annex, all level
with the south road, the brick sidewalk and the annex forecourt. The draped lane
was 5 m wide, tilted against the annex and buried the apartment's east wall
under a soil bank.
"""

import json
from pathlib import Path

from mathutils.bvhtree import BVHTree

from geometry import Mesh, tile_material
from materials_north_road import split
from next_roads_west import _delta as reach_delta
from v5_roads_west import _offset as v5_offset

APARTMENT = 'way/759096576'
DATUM = 1.20  # apartment floor, level with the lane and the south road
PAD = 1.18
ROAD = 1.20  # lane mouth and the south road past the block
NORTH = 0.76  # published lane level where it meets the north road
BOX = (-612.0, -882.0, -500.0, -790.0)
WEST, EAST = -554.6, -550.6  # carriageway edges against the apartment and the annex
WALL_W, WALL_E = -555.61, -548.73
KERB = 0.15
KERB_TOP = 0.14  # south road kerbs, two centimetres above the brick sidewalk
FLARE = -834.5  # the carriageway meets the published alignment north of here
WALK = 3.0  # brick sidewalk along the south road, west of the lane
WALK_ROWS = tuple(y / 2 for y in range(-1741, -1733))
ANNEX_SOUTH = -864.1  # the annex's south wall line
ROOT = Path(__file__).resolve().parents[1]
# Soil stations: pad feather, kerb faces, lane ends, road fades.
X_CUTS = (
    -604.0,
    -572.0,
    -566.0,
    WALL_W,
    WEST - KERB,
    WEST,
    EAST,
    EAST + KERB,
    WALL_E,
    -541.0,
    -535.0,
    -518.0,
    -512.0,
)
Y_CUTS = (-836.5, -834.18, -832.9, -826.0, -797.2, -795.6)
BAND = 0.2  # carriageway selection margin beyond the kerb lines
# next_roads_west and v5_roads_west re-cut their area on even metres and add
# their own profile to every vertex there; the stations below keep that
# addition linear across each face, so the compensation in west() cancels it.
# The west road passes run up to x=-587; physics_approaches regrades everything
# west of x=-604, so the lane keeps to the east of that line.
WEST_X_CUTS = tuple(float(x) for x in range(-603, -585))
WEST_Y_CUTS = tuple(y / 2 for y in range(-1760, -1731))


def ramp(x, lo, hi):
    return min(1.0, max(0.0, (x - lo) / (hi - lo)))


def mix(a, b, weight):
    return a + weight * (b - a)


def north_edge(x):
    """South road's north kerb line (way/759096567)."""
    return -869.139 + 0.00869 * (x + 458.708)


def south_edge(x):
    return -877.139 + 0.00869 * (x + 458.64)


def lane_level(y):
    return mix(ROAD, NORTH, ramp(y, -835.0, -797.6))


def south_weight(x):
    return ramp(x, -604.0, -598.0) * (1 - ramp(x, -518.0, -512.0))


def west_edge(y):
    return WEST if y <= FLARE else WEST - 0.74 * (y - FLARE) / 1.6


def east_edge(y):
    return EAST if y <= FLARE else EAST + 0.27 * (y - FLARE) / 1.31


def west(x, y):
    """Height the later west road passes add to the south road here."""
    return reach_delta('materials', x, y) + v5_offset(x, y)


def ground(x, y, road):
    """Soil level and blend weight at an ENU point, or None where unchanged.

    `road` is the regraded carriageway height beside the point, or None.
    """
    north = north_edge(x)
    lane = lane_level(y)
    if WALL_W < x < WALL_E and north <= y < -832.9:
        if x < WEST:
            return lane + 0.10, 1.0
        if x > EAST:
            return mix(lane + 0.10, PAD, ramp(x, EAST, WALL_E)), 1.0
        return lane - 0.09, 1.0
    if y < north:
        # The materials college frontage south of the kerb keeps its own level;
        # the soil between the kerbs follows the carriageway above it.
        weight = south_weight(x) * ramp(y, south_edge(x), south_edge(x) + 1.0)
        if weight <= 0:
            return None
        return (ROAD - 0.09 if road is None else road - 0.09), weight
    if x > WALL_W:
        weight = 1 - ramp(y, -797.2, -795.6)
        if y < ANNEX_SOUTH:
            # The annex forecourt shares the plane of the lane and its own floor.
            weight *= 1 - ramp(x, -518.0, -512.0)
            return (PAD, weight) if weight > 0 else None
        if y < -832.9:
            return None
        weight *= 1 - ramp(x, -541.0, -535.0)
        return (lane - 0.09, weight) if weight > 0 else None
    lawn = ramp(x, -572.0, -566.0) * (1 - ramp(y, -797.2, -795.6))
    # The pad holds under the whole footprint and fades north of the west wing.
    weight = max(lawn, 1 - ramp(y, -836.5, -826.0)) * (x >= -604.0)
    if weight <= 0:
        return None
    # West of the block the pad follows the south road's own climb.
    level = PAD if road is None else road - 0.02
    return mix(level, lane - 0.09, ramp(y, -834.18, -826.0) * lawn), weight


def inside(pts):
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    return BOX[0] < cx < BOX[2] and BOX[1] < cy < BOX[3]


def cut(parts, signed):
    return [q for p in parts for q in split(p, signed)]


def carriageway(surface, x, y, compensate=True):
    """Carriageway height beside an ENU point once the west passes have run."""
    y = min(max(y, south_edge(x) + 0.3), north_edge(x) - 0.3)
    hit = surface.ray_cast((x, y, 50), (0, 0, -1), 100)[0]
    return None if hit is None else hit.z + (west(x, y) if compensate else 0.0)


def regrade_terrain(mesh, roads, colors, compensate=True):
    surface = BVHTree.FromPolygons(
        roads.v,
        [
            face
            for face, mat in zip(roads.f, roads.m)
            if mat in (colors['asphalt'], colors['road'])
            and inside([roads.v[j] for j in face])
        ],
    )
    new = Mesh()
    new.v = mesh.v.copy()
    for face, mat in zip(mesh.f, mesh.m):
        pts = [mesh.v[j] for j in face]
        if not inside(pts):
            new.f.append(face)
            new.m.append(mat)
            continue
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        parts = [pts]
        for x in X_CUTS + (WEST_X_CUTS if cx < -585.0 else ()):
            parts = cut(parts, lambda v, x=x: v[0] - x)
        for y in Y_CUTS + (WEST_Y_CUTS if cx < -585.0 and cy < -865.0 else ()):
            parts = cut(parts, lambda v, y=y: v[1] - y)
        parts = cut(parts, lambda v: v[1] - south_edge(v[0]))
        for part in parts:
            coords = []
            for x, y, z in part:
                level = ground(x, y, carriageway(surface, x, y, compensate))
                if level is None:
                    coords.append((x, y, z))
                    continue
                target = level[0] - (west(x, y) if compensate else 0.0)
                coords.append((x, y, mix(z, target, level[1])))
            new.face(coords, mat)
    mesh.v, mesh.f, mesh.m, mesh.face_uvs = new.v, new.f, new.m, {}


def regrade_roads(mesh, colors, compensate=True):
    new = Mesh()
    new.v = mesh.v.copy()
    carriage = (colors['asphalt'], colors['road'])
    markings = (colors['roadYellow'], colors['roadWhite'])

    def keep(face, mat, uv):
        if uv:
            new.face_uvs[len(new.f)] = uv
        new.f.append(face)
        new.m.append(mat)

    for i, (face, mat) in enumerate(zip(mesh.f, mesh.m)):
        pts = [mesh.v[j] for j in face]
        uv = mesh.face_uvs.get(i)
        if not inside(pts):
            keep(face, mat, uv)
            continue
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        poly = [(*p, *(uv[j] if uv else ())) for j, p in enumerate(pts)]
        if south_edge(cx) - BAND < cy < north_edge(cx) + BAND:
            # Kerbs and markings ride on the carriageway they belong to.
            if mat in carriage or mat in markings:
                target = ROAD
            elif mat == colors['curb']:
                target = ROAD + KERB_TOP
            else:
                keep(face, mat, uv)
                continue
            parts = [poly]
            for x in (-604.0, -518.0, -512.0) + (WEST_X_CUTS if cx < -585.0 else ()):
                parts = cut(parts, lambda v, x=x: v[0] - x)
            for part in parts:
                new.face(
                    [
                        (
                            x,
                            y,
                            mix(
                                z,
                                target - (west(x, y) if compensate else 0.0),
                                south_weight(x),
                            ),
                        )
                        for x, y, z, *_ in part
                    ],
                    mat,
                    [p[3:] for p in part] if uv else None,
                )
        elif (
            mat == colors['road']
            and WALL_W - 1 < cx < WALL_E + 0.6
            and cy > north_edge(cx) - 0.2
        ):
            parts = cut([poly], lambda v: v[1] + 832.9)
            parts = cut(parts, lambda v: v[0] - WEST)
            parts = cut(parts, lambda v: v[0] - EAST)
            parts = cut(parts, lambda v: v[0] - WEST + 0.74 * (v[1] - FLARE) / 1.6)
            parts = cut(parts, lambda v: v[0] - EAST - 0.27 * (v[1] - FLARE) / 1.31)
            for part in parts:
                px = sum(p[0] for p in part) / len(part)
                py = sum(p[1] for p in part) / len(part)
                if py < -832.9 and not west_edge(py) <= px <= east_edge(py):
                    continue
                new.face(
                    [(x, y, lane_level(y)) for x, y, *_ in part],
                    mat,
                    [p[3:] for p in part] if uv else None,
                )
        else:
            keep(face, mat, uv)
    mesh.v, mesh.f, mesh.m, mesh.face_uvs = new.v, new.f, new.m, new.face_uvs


def finalize_south_road(base, colors):
    """Reapply the surveyed level after every late road pass has run."""
    regrade_roads(base['roads'], colors, compensate=False)
    regrade_terrain(base['terrain'], base['roads'], colors, compensate=False)


def add_kerbs(added, colors):
    for side, inner in ((-1, west_edge), (1, east_edge)):
        ys = [north_edge(inner(-869.95)), -860.0, -850.0, -840.0, FLARE, -832.9]
        for y0, y1 in zip(ys, ys[1:]):
            edges = []
            for y in (y0, y1):
                x = inner(y)
                lane = lane_level(y)
                edges.append(
                    (
                        min(x, x + side * KERB),
                        max(x, x + side * KERB),
                        lane + 0.12,
                        lane - 0.03 if side < 0 else lane + 0.04,
                        lane + 0.04 if side < 0 else lane - 0.03,
                    )
                )
            (l0, r0, t0, low_r0, low_l0), (l1, r1, t1, low_r1, low_l1) = edges
            added.face(
                [(l0, y0, t0), (r0, y0, t0), (r1, y1, t1), (l1, y1, t1)], colors['curb']
            )
            added.face(
                [(r0, y0, low_r0), (r1, y1, low_r1), (r1, y1, t1), (r0, y0, t0)],
                colors['curb'],
            )
            added.face(
                [(l1, y1, low_l1), (l0, y0, low_l0), (l0, y0, t0), (l1, y1, t1)],
                colors['curb'],
            )
        l, r, t, low_r, low_l = edges[0]
        added.face(
            [(l, ys[0], low_l), (r, ys[0], low_r), (r, ys[0], t), (l, ys[0], t)],
            colors['curb'],
        )
        l, r, t, low_r, low_l = edges[-1]
        added.face(
            [(r, ys[-1], low_r), (l, ys[-1], low_l), (l, ys[-1], t), (r, ys[-1], t)],
            colors['curb'],
        )


def add_walk(added, colors, roads):
    """Brick sidewalk on the south road's north side, west of the lane."""
    tile_material(
        colors,
        'yucaiSidewalkAggregate',
        'yucai-sidewalk-finish.jpg',
        (0.283, 0.100, 0.082),
        roughness=0.94,
    )
    asphalt = [
        face
        for face, mat in zip(roads.f, roads.m)
        if mat == colors['asphalt'] and inside([roads.v[j] for j in face])
    ]
    surface = BVHTree.FromPolygons(roads.v, asphalt)

    def top(x, y):
        """Sidewalk level before the west road passes add their profile."""
        kerb = north_edge(x) - 0.5
        hit = surface.ray_cast((x, kerb, 50), (0, 0, -1), 100)[0]
        level = (hit.z if hit is not None else ROAD - west(x, kerb)) + 0.12
        return level + west(x, kerb) - west(x, y)

    def rows(x):
        y = north_edge(x)
        return [y] + [max(y, r) for r in WALK_ROWS if r < y + WALK] + [y + WALK]

    xs = tuple(float(x) for x in range(-604, -585)) + (
        -580.0,
        -570.0,
        -560.0,
        WEST - KERB,
    )
    for a, b in zip(xs, xs[1:]):
        ra, rb = rows(a), rows(b)
        for (ya0, ya1), (yb0, yb1) in zip(zip(ra, ra[1:]), zip(rb, rb[1:])):
            if ya1 - ya0 < 1e-9 and yb1 - yb0 < 1e-9:
                continue
            quad = [(a, ya0), (b, yb0), (b, yb1), (a, ya1)]
            added.face(
                [(x, y, top(x, y)) for x, y in quad],
                colors['yucaiSidewalkAggregate'],
                [(x / 0.8, y / 0.8) for x, y in quad],
            )
        ya, yb = ra[0], rb[0]
        za, zb = top(a, ya), top(b, yb)
        added.face(
            [(a, ya, za - 0.15), (b, yb, zb - 0.15), (b, yb, zb), (a, ya, za)],
            colors['curb'],
        )
        ya, yb = ra[-1], rb[-1]
        za, zb = top(a, ya), top(b, yb)
        added.face(
            [(b, yb, zb - 0.2), (a, ya, za - 0.2), (a, ya, za), (b, yb, zb)],
            colors['curb'],
        )
    a = xs[0]
    ya, yb = rows(a)[0], rows(a)[-1]
    za, zb = top(a, ya), top(a, yb)
    added.face(
        [(a, yb, zb - 0.2), (a, ya, za - 0.15), (a, ya, za), (a, yb, zb)],
        colors['curb'],
    )


def build_civil_west_lane(base, colors):
    regrade_roads(base['roads'], colors)
    regrade_terrain(base['terrain'], base['roads'], colors)
    added = Mesh()
    add_kerbs(added, colors)
    add_walk(added, colors, base['roads'])
    base['roads'].extend(added)


def grade_civil_west_walk(base):
    """Seat the surveyed sidewalk on the regraded south road (after add_mainwalks)."""
    mesh = base.get('site-mainwalk--2--2')
    if mesh is None:
        return
    runs = json.loads((ROOT / 'blender/mainwalk_profiles.json').read_text())
    rows = next(r for r in runs if r['id'] == 'way/759096567')['rows']
    for i, (x, y, z) in enumerate(mesh.v):
        row = min(rows, key=lambda r: abs(r[0] - x))
        if -871 < y < -866 and abs(row[0] - x) < 0.1:
            mesh.v[i] = (x, y, z + ROAD + 0.12 - row[2])
