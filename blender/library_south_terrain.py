"""Terrace, retaining wall and south bank beside the library-side road.

Street view of 2019-03-05 (panoids 09007200121903051019354099B, ...19382899B,
...19440219B): the forecourt lies 1.2-1.5 m above the north sidewalk behind a
grey retaining wall that starts at the sidewalk's outer edge, and the south
side is a grass bank that rises away from the road and flattens east of the
entrance. The released terrain instead carries a ditch north of the road and
a 2 m drop on the south.

The terrain is refined to 1 m cells inside BOUNDS and regraded: beside the
pavement it stays below the paved edge, north of the wall it rises to the
terrace and on the south to the bank. A wall and a short grass ribbon hide
the cells at the wall; sunken footpaths are lifted onto the terrace.
"""

import math
from bisect import bisect_left, bisect_right
from copy import copy

from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from geometry import Mesh
from library_south_road import (
    LIFT,
    local_tree,
    paved_edge,
    profile,
    smooth,
    surface_height,
)
from library_south_steps import RUN, STAIR, flight, floor
from refine_roads_west import _bands, _source_uv, _split
from site_geometry import mesh_triangles

BOUNDS = (150.0, -636.0, 298.0, -505.0)
STEP = 1.0
# North of the road, cells within this distance of the paved edge stay below
# it where the lawn stands above the kerb. One cell diagonal further the
# terrain is at the terrace, and the wall hides the step between the two.
# The south bank has no step to hide.
LOW = 1.5
TERRACE = 3.50
WALL = 1.5
RISE = 2.0
FADE = 45.0
SKIRT = 3.2
# Library-side limit of the lawn. It lies four metres inside the south edge
# of the forecourt, the west court paving and the east walk-in, so the lawn is
# level up to those edges and fades out beneath them. East of the forecourt it
# turns north-east, away from the paving that ramps down to the south.
LIBRARY_EDGE = (
    (160.0, -530.0),
    (183.0, -526.5),
    (184.5, -532.0),
    (198.5, -532.0),
    (199.6, -542.9),
    (213.7, -539.8),
    (226.0, -537.1),
    (236.0, -532.3),
    (240.0, -530.4),
    (244.4, -526.4),
    (248.7, -522.4),
    (252.0, -519.0),
    (262.0, -512.0),
)
# Level of the lawn: the forecourt level in the west, falling east of E232 to
# the released ground beside the forecourt's east end, which is lower.
LIBRARY_LEVEL = ((232.0, TERRACE), (240.0, 2.90))
PAVEMENT = ('asphalt', 'pavingRed', 'path', 'curb', 'roadYellow')


def _interp(points, x):
    """Linear interpolation through (x, y) points, clamped at both ends."""
    if x <= points[0][0]:
        return points[0][1]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x <= x1:
            return y0 + (x - x0) / (x1 - x0) * (y1 - y0)
    return points[-1][1]


def locate(x, y):
    """Station easting and signed offset (north positive) of a point.

    The foot of the perpendicular picks the segment. Past the bend the
    previous segment's extension runs closer to the south side than the
    point's own segment, and the nearest centreline point would be the
    wrong one: 8.5 m from the road there reads as 5.7 m.
    """
    sections, xs = profile()
    index = bisect_right(xs, x)
    best = None
    for i in range(max(0, index - 12), min(len(xs) - 1, index + 11)):
        a, b = sections[i : i + 2]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length2 = dx * dx + dy * dy
        t = ((x - a[0]) * dx + (y - a[1]) * dy) / length2
        s = max(0.0, min(1.0, t))
        px, py = a[0] + s * dx, a[1] + s * dy
        key = (not 0.0 <= t <= 1.0, math.hypot(x - px, y - py))
        if best is None or key < best[0]:
            best = key, px, (dx * (y - py) - dy * (x - px)) / math.sqrt(length2)
    return best[1], best[2]


def edge_table(approach, road, colors):
    """Outer paved offset and its height per side at every second station."""
    pavement = {colors[k] for k in PAVEMENT}
    tops = [local_tree(m, pavement) for m in (approach, road)]
    table = {-1: [], 1: []}
    for k in range(155, 292, 2):
        for side in (-1, 1):
            outer, edge, _ = paved_edge(tops, k, side)
            table[side].append((float(k), outer, edge))
    return table, tops


def paved(table, side, station):
    rows = table[side]
    i = max(0, min(len(rows) - 2, int((station - rows[0][0]) // 2)))
    (k0, o0, e0), (k1, o1, e1) = rows[i], rows[i + 1]
    t = max(0.0, min(1.0, (station - k0) / (k1 - k0)))
    return o0 + t * (o1 - o0), e0 + t * (e1 - e0)


def terrace_level(edge, x):
    """Lawn level beside the paved edge; x is the world easting."""
    return min(TERRACE, edge + WALL, _interp(LIBRARY_LEVEL, x))


def lawn_weight(x, y):
    """Share of the terrace a point north of the wall receives."""
    return (
        smooth((x - 151.0) / 6.0)
        * smooth((266.0 - x) / 6.0)
        * smooth((_interp(LIBRARY_EDGE, x) - y + 4.0) / 4.0)
    )


def seat(x, y, z, edge, tops, dist):
    """Terrain under the pavement: 0.3 m below it beside the edge, deeper in untouched.

    The released ground drops metres below the road, and a cell that reaches
    the kerb from there would show as a cliff beside the pavement.
    """
    if dist < -2.0:
        return min(z, edge - 0.3)
    top = surface_height(tops, x, y)
    return top - 0.3 if top is not None else min(z, edge - 0.3)


def target(x, y, z, table, tops, footprint, inside=False):
    """Regraded terrain height at a point."""
    station, d = locate(x, y)
    side = 1 if d >= 0 else -1
    outer, edge = paved(table, side, station)
    if d > 0:
        lawn = (terrace_level(edge, x) - 0.06) * lawn_weight(x, y)
        # A piece inside the flight's cut is lowered whole. Deciding per vertex
        # would leave the piece's boundary vertices on the lawn, and the lawn
        # would slope down over the top tread along the seam.
        if inside:
            return min(z, floor(_cut((x, y), footprint)[1], edge, lawn))
        # Cells within reach of the kerb stay below the pavement. Where the
        # lawn stands above the kerb the wall hides the step between the two,
        # so the higher the lawn the further the cells reach.
        low = LOW * smooth((lawn - edge + 0.06) / 0.3)
        if d <= outer + low:
            return seat(x, y, z, edge, tops, outer - d)
        return max(z, lawn)
    dist = -d - outer
    if dist <= 0.0:
        return seat(x, y, z, edge, tops, dist)
    # The bank is steep beside the bridge and nearly level at the entrance. It
    # starts 0.3 m below the paved edge and climbs from there, so no cell steps
    # up beside the kerb; cells that straddle the edge stay below the pavement.
    crest = 12.0 + 8.0 * smooth((station - 180.0) / 45.0)
    rise = RISE - (RISE - 0.3) * smooth((station - 180.0) / 45.0)
    weight = smooth((x - 151.0) / 6.0) * smooth((298.0 - x) / 10.0)
    weight *= smooth((crest + FADE - dist) / FADE)
    return max(z, (edge - 0.3 + (rise + 0.3) * min(1.0, dist / crest)) * weight)


def notch_footprint(tops):
    """Wall line and top-riser line of the flight, west to east."""
    wall, top = [], []
    for k in range(int(STAIR[0]), int(STAIR[1]) + 1, 2):
        outer, _, xy = paved_edge(tops, k, 1)
        wall.append(xy(outer))
        top.append(xy(outer + RUN))
    return wall, top


def _segment_distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length2 = dx * dx + dy * dy
    t = (
        0.0
        if not length2
        else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length2))
    )
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _cut(p, footprint):
    """Signed distance to the flight's footprint and the wall-line distance."""
    wall, top = footprint
    polygon = wall + top[::-1]
    inside = False
    best = None
    for i, a in enumerate(polygon):
        b = polygon[(i + 1) % len(polygon)]
        distance = _segment_distance(p, a, b)
        best = distance if best is None else min(best, distance)
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (p[1] - a[1]) * (
            b[0] - a[0]
        ) / (b[1] - a[1]):
            inside = not inside
    wall_distance = min(_segment_distance(p, a, b) for a, b in zip(wall, wall[1:]))
    return (-best if inside else best), wall_distance


def notch_field(p, footprint):
    """Field that is negative inside the cut the flight makes in the terrace."""
    return _cut(p, footprint)[0]


def cut_cells(poly, footprint=None):
    """Cell pieces with their activity and whether they lie in the flight."""
    x0, y0, x1, y1 = BOUNDS
    for axis, cut, high in (
        (0, x0, True),
        (0, x1, False),
        (1, y0, True),
        (1, y1, False),
    ):
        low, upper = _split(poly, axis, cut)
        poly, outside = (upper, low) if high else (low, upper)
        if len(outside) >= 3:
            yield outside, False, False
        if len(poly) < 3:
            return
    xs = [i * STEP for i in range(math.ceil(x0 / STEP), math.floor(x1 / STEP) + 1)]
    ys = [i * STEP for i in range(math.ceil(y0 / STEP), math.floor(y1 / STEP) + 1)]
    for row in _bands(poly, 1, ys):
        for piece in _bands(row, 0, xs):
            if footprint is None:
                yield piece, True, False
                continue
            # A cell that straddles the cut would interpolate the terrace into
            # the flight, so the pieces are separated along its boundary.
            for part, inside in _cut_partition(piece, footprint):
                yield part, True, inside


def local_faces(mesh):
    x0, y0, x1, y1 = BOUNDS
    local, selected = Mesh(), set()
    for i, face in enumerate(mesh.f):
        points = [mesh.v[j] for j in face]
        if (
            max(p[0] for p in points) <= x0
            or min(p[0] for p in points) >= x1
            or max(p[1] for p in points) <= y0
            or min(p[1] for p in points) >= y1
        ):
            continue
        local.face(points, mesh.m[i], _source_uv(mesh, i, points, True))
        selected.add(i)
    if not selected:
        raise ValueError('Missing library south terrain')
    return local, selected


def refine(terrain, table, tops, footprint):
    local, selected = local_faces(terrain)
    triangles = mesh_triangles(local)
    result = copy(terrain)
    result.v = list(terrain.v)
    result.f, result.m, result.face_uvs = [], [], {}
    for i, face in enumerate(terrain.f):
        if i not in selected:
            if i in terrain.face_uvs:
                result.face_uvs[len(result.f)] = terrain.face_uvs[i]
            result.f.append(face)
            result.m.append(terrain.m[i])
    for triangle, source_index in triangles:
        uv = local.face_uvs[source_index]
        poly = [(*local.v[j], *uv[local.f[source_index].index(j)]) for j in triangle]
        for piece, active, inside in cut_cells(poly, footprint):
            vertices = [
                (
                    x,
                    y,
                    target(x, y, z, table, tops, footprint, inside) if active else z,
                )
                for x, y, z, *_ in piece
            ]
            for j in range(1, len(piece) - 1):
                corners = (0, j, j + 1)
                a, b, c = (vertices[k] for k in corners)
                ab, ac = (
                    [b[k] - a[k] for k in range(3)],
                    [c[k] - a[k] for k in range(3)],
                )
                cross = (
                    ab[1] * ac[2] - ab[2] * ac[1],
                    ab[2] * ac[0] - ab[0] * ac[2],
                    ab[0] * ac[1] - ab[1] * ac[0],
                )
                if sum(v * v for v in cross) < 1e-16:
                    continue
                result.face(
                    [vertices[k] for k in corners],
                    local.m[source_index],
                    [piece[k][3:] for k in corners],
                )
    return result


def _area(poly):
    return abs(
        sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))
    )


def _clip(poly, a, b):
    """Split a polygon at the line through a and b into its left and right."""
    left, right = [], []

    def side(p):
        return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])

    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        sp, sq = side(p), side(q)
        if sp >= 0.0:
            left.append(p)
        if sp <= 0.0:
            right.append(p)
        if sp * sq >= 0.0:
            continue
        t = sp / (sp - sq)
        point = tuple(v + t * (w - v) for v, w in zip(p, q))
        left.append(point)
        right.append(point)
    return left, right


def _split_convex(piece, cutter):
    """Partition a convex piece by a convex cutter into inside and outside."""
    inside = piece
    outside = []
    for i, a in enumerate(cutter):
        left, right = _clip(inside, a, cutter[(i + 1) % len(cutter)])
        if len(right) >= 3 and _area(right) >= 1e-10:
            outside.append(right)
        inside = left
        if len(inside) < 3:
            break
    return inside, outside


def _triangles(poly):
    """Fan a convex polygon, tessellating it when it turns concave."""
    turns = {
        (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) > 0.0
        for a, b, c in zip(poly, poly[1:] + poly[:1], poly[2:] + poly[:2])
    }
    if len(turns) == 1:
        return [(0, j, j + 1) for j in range(1, len(poly) - 1)]
    flat = [[Vector((p[0], p[1], 0.0)) for p in poly]]
    return [tuple(t) for t in tessellate_polygon(flat)]


def _cut_partition(piece, footprint):
    """Partition a piece into the parts inside and outside the flight's cut."""
    wall, top = footprint
    if (
        max(p[0] for p in piece) <= min(p[0] for p in wall + top)
        or min(p[0] for p in piece) >= max(p[0] for p in wall + top)
        or max(p[1] for p in piece) <= min(p[1] for p in wall + top)
        or min(p[1] for p in piece) >= max(p[1] for p in wall + top)
    ):
        yield piece, False
        return
    quads = [[wall[i], wall[i + 1], top[i + 1], top[i]] for i in range(len(wall) - 1)]
    # The footprint follows the bend of the road, so it is not convex. Its
    # rows are, and each triangle of the piece is split by them in turn.
    for corners in _triangles(piece):
        remaining = [tuple(piece[k] for k in corners)]
        for quad in quads:
            following = []
            for part in remaining:
                inside, outside = _split_convex(part, quad)
                if len(inside) >= 3 and _area(inside) >= 1e-10:
                    yield inside, True
                following.extend(outside)
            remaining = following
            if not remaining:
                break
        for part in remaining:
            yield part, False


def _field_split(poly, field):
    """Split an attributed polygon at a scalar field's zero contour."""
    low, high = [], []
    values = [field(p) for p in poly]
    for i, a in enumerate(poly):
        j = (i + 1) % len(poly)
        b = poly[j]
        da, db = values[i], values[j]
        if da <= 0.0:
            low.append(a)
        if da >= 0.0:
            high.append(a)
        if da * db >= 0.0:
            continue
        # The road offset is not linear along a long garden-path edge. Find
        # the actual contour crossing, then interpolate source Z and UV there.
        left, right = 0.0, 1.0
        for _ in range(40):
            t = (left + right) / 2
            point = tuple(v + t * (w - v) for v, w in zip(a, b))
            if (field(point) < 0.0) == (da < 0.0):
                left = t
            else:
                right = t
        t = (left + right) / 2
        point = tuple(v + t * (w - v) for v, w in zip(a, b))
        low.append(point)
        high.append(point)
    return low, high


def _path_pieces(poly, table, footprint):
    """Partition a path triangle at the terrace lift boundaries."""
    for piece, active in _lift_pieces(poly, table):
        # The flight replaces the terrace path inside its cut.
        for part, inside in _cut_partition(piece, footprint):
            if not inside:
                yield part, active


def _lift_pieces(poly, table):
    """Pieces of a path triangle before the flight's cut is removed."""
    cuts = {151.0, 157.0, 260.0, 266.0, *(x for x, _ in LIBRARY_EDGE)}
    cuts.update(range(152, 157))
    cuts.update(range(261, 266))
    cuts = sorted(cuts)
    bands = [poly]
    for cut in cuts:
        bands = [
            piece
            for band in bands
            for piece in _split(band, 0, cut)
            if len(piece) >= 3 and _area(piece) >= 1e-10
        ]
    for band in bands:
        if max(p[0] for p in band) <= 151.0 or min(p[0] for p in band) >= 266.0:
            yield band, False
            continue
        # Within an easting band this is a plane: y = LIBRARY_EDGE(x) + 4.
        south, north = _field_split(
            band, lambda p: p[1] - _interp(LIBRARY_EDGE, p[0]) - 4.0
        )
        if len(north) >= 3 and _area(north) >= 1e-10:
            yield north, False
        if len(south) < 3 or _area(south) < 1e-10:
            continue

        def outside_lawn(p):
            station, d = locate(p[0], p[1])
            outer, _ = paved(table, 1, station)
            return d - outer - LOW

        # Separate the smooth fade from the full terrace as well as its zero
        # support. A long triangle otherwise interpolates a partially weighted
        # source vertex into the level lawn even after the outer-edge cut.
        full, fade = _field_split(south, lambda p: p[1] - _interp(LIBRARY_EDGE, p[0]))
        for region in (full, fade):
            if len(region) < 3 or _area(region) < 1e-10:
                continue
            near, far = _field_split(region, outside_lawn)
            if len(near) >= 3 and _area(near) >= 1e-10:
                yield near, False
            if len(far) >= 3 and _area(far) >= 1e-10:
                # The raised sheet includes its boundary vertices. Leaving
                # those at the sunken source level would merely move the buried
                # interior to the first triangle next to the cut.
                yield far, True


def _refit_paths(mesh, path, table, footprint):
    local, selected = Mesh(), set()
    north = max(y for _, y in LIBRARY_EDGE) + 4.0
    for i, face in enumerate(mesh.f):
        if mesh.m[i] != path:
            continue
        points = [mesh.v[j] for j in face]
        if (
            max(p[0] for p in points) <= 151.0
            or min(p[0] for p in points) >= 266.0
            or max(p[1] for p in points) <= BOUNDS[1]
            or min(p[1] for p in points) >= north
        ):
            continue
        local.face(points, path, _source_uv(mesh, i, points, False))
        selected.add(i)
    if not selected:
        return

    triangles = mesh_triangles(local)
    rest = copy(mesh)
    orphans = {j for i in selected for j in mesh.f[i]}
    for i, face in enumerate(mesh.f):
        if i not in selected:
            orphans.difference_update(face)
    removed = sorted(orphans)
    rest.v = [v for i, v in enumerate(mesh.v) if i not in orphans]
    rest.f, rest.m, rest.face_uvs = [], [], {}
    for i, face in enumerate(mesh.f):
        if i in selected:
            continue
        if i in mesh.face_uvs:
            rest.face_uvs[len(rest.f)] = mesh.face_uvs[i]
        rest.f.append(tuple(j - bisect_left(removed, j) for j in face))
        rest.m.append(mesh.m[i])
    rest.parts = [
        (name, a - bisect_left(removed, a), b - bisect_left(removed, b))
        for name, a, b in mesh.parts
    ]

    for ids, source_index in triangles:
        source = local.f[source_index]
        uv = local.face_uvs[source_index]
        poly = [(*local.v[j], *uv[source.index(j)]) for j in ids]
        for piece, active in _path_pieces(poly, table, footprint):
            vertices = []
            for x, y, z, *_ in piece:
                if active:
                    station, _ = locate(x, y)
                    _, edge = paved(table, 1, station)
                    top = (terrace_level(edge, x) - 0.06) * lawn_weight(x, y) + LIFT
                    z = max(z, top)
                vertices.append((x, y, z))
            for j in range(1, len(piece) - 1):
                corners = (0, j, j + 1)
                a, b, c = (vertices[k] for k in corners)
                area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
                if abs(area) < 1e-10:
                    continue
                rest.face(
                    [vertices[k] for k in corners],
                    path,
                    [piece[k][3:] for k in corners],
                )

    mesh.v, mesh.f, mesh.m = rest.v, rest.f, rest.m
    mesh.face_uvs, mesh.parts = rest.face_uvs, rest.parts


def lift_paths(approach, road, colors, table, footprint):
    """Footpaths inside the terrace rise onto it instead of being buried."""
    for mesh in (approach, road):
        _refit_paths(mesh, colors['path'], table, footprint)


def wall_rows(tops, ground):
    """Wall rows: paved edge, lawn and wall top with their locators."""
    rows = []
    for k in range(153, 266, 2):
        outer, edge, xy = paved_edge(tops, k, 1)
        # The wall stands at xy(outer), not at the station. Its level and its
        # share of the terrace follow the easting of the wall point itself,
        # which is up to 3 m west of the station on this ENE road.
        wx, wy = xy(outer)
        top = (terrace_level(edge, wx) - 0.06) * lawn_weight(wx, wy) + 0.06
        # Where the terrace has faded below the kerb there is nothing to hold.
        if top < edge - 0.05:
            rows.append(None)
            continue
        # The ribbon's far edge rests on the lawn. A fixed drop would hang
        # over the terrace where it fades in the west and sink under it
        # where the lawn falls away to the east.
        far = xy(outer + SKIRT)
        lawn = surface_height(ground, *far)
        ribbon = top - 0.04 if lawn is None else lawn - 0.02
        rows.append(
            {
                'station': float(k),
                'outer': outer,
                'edge': edge,
                'xy': xy,
                'far': far,
                'lawn': top - 0.06,
                'top': top,
                'ribbon': ribbon,
                'skirt': SKIRT,
            }
        )
    return rows


def _between(rows, span):
    """Rows whose stations fall inside a station span."""
    return [r for r in rows if r is not None and span[0] <= r['station'] <= span[1]]


def wall(rows, colors):
    """Retaining wall at the sidewalk's outer edge and the grass behind it."""
    mesh = Mesh()
    last = None
    for row in rows:
        if row is None:
            last = None
            continue
        points = [
            (*row['xy'](row['outer']), row['edge'] - 0.02),
            (*row['xy'](row['outer']), row['top']),
            (*row['far'], row['ribbon']),
        ]
        # The flight interrupts the wall between its two end rows.
        cut = (
            last is not None
            and STAIR[0] <= last['station']
            and row['station'] <= STAIR[1]
        )
        if last is not None and not cut:
            if last['top'] >= last['edge'] + 0.03 and row['top'] >= row['edge'] + 0.05:
                mesh.face(
                    [last['points'][0], points[0], points[1], last['points'][1]],
                    colors['bridgeConcrete'],
                )
            mesh.face(
                [last['points'][1], points[1], points[2], last['points'][2]],
                colors['grass'],
            )
        last = dict(row, points=points)
    return mesh


def apply(base, colors):
    approach = base['infra-approach-bocui-bridge']
    road = base['roads']
    table, tops = edge_table(approach, road, colors)
    footprint = notch_footprint(tops)
    base['terrain'] = refine(base['terrain'], table, tops, footprint)
    lift_paths(approach, road, colors, table, footprint)
    rows = wall_rows(tops, [local_tree(base['terrain'])])
    approach.add_part('图书馆南路 · 图书馆侧挡墙与台地', wall(rows, colors))
    approach.add_part(
        '图书馆南路 · 图书馆侧台阶', flight(_between(rows, STAIR), colors)
    )
