"""Set Yueya and Zijing at their own lakeside ground and grade an earth bank.

The prepared datum for each lake is the smoothed DEM at one point inside it, and
the prepared ground around it is pushed a metre below that datum, so both lakes
read as raised slabs. The lakeside ground is the only height evidence there is,
so the water is set just below it, the shore is graded as a bank that runs into
the water, and the bed is dug below the new surface. The freeboard, the cut
slope and the bed depth are model ties, not surveyed. A neighbouring lake within
reach keeps its own bed and shoreline. A road that hugs the waterline is not
cut from under, and its bank runs straight from the road edge to the water.
"""

import hashlib
import json
import math
from bisect import bisect_left

from mathutils.bvhtree import BVHTree

from geometry import Mesh
from lakes_east import REVISIONS, _cdt, _plane, _splice, _yueya_ring
from shore_geometry import bounds, overlaps
from site_geometry import inside, mesh_triangles, ring_distance

YUEYA = 'way/535275551'
ZIJING = 'relation/11382821'
LAKES = (YUEYA, ZIJING)
ISLAND_START = 29  # Zijing's vertices are its outer ring, then the island ring.
FREEBOARD = 0.1  # Water below the lowest tenth of the lakeside ground.
GROUND_BAND = (0.5, 2.0, 5.0, 10.0)  # Metres outside the shoreline that set it.
LIP = 0.1  # Bank height above the water, reached one metre from the waterline.
CUT_SLOPE = 0.28  # Rise per metre where the bank cuts into higher ground.
BED_DEPTH = 0.6  # Lake bed below the water.
BED_RUN = 2.0  # Metres from the waterline to full depth.
REACH = 24.0  # Metres around the waterline that get a fine terrain sample.
FADE = 40.0  # Metres from the waterline where lifted ground is back to itself.
ROAD_SHORE = 6.0  # A road this close to the waterline holds the ground under it.
ROAD_REACH = 6.0  # Metres from such a road where its bank is still a straight run.
ROAD_RAMP = 3.0  # Metres from a road over the water where its fill reaches the bed.
ROAD_EDGE = 0.05  # Points this close to a road count as on it.
STEP = 2.0
CELL = 16.0  # Bucket size for locating output triangles in their source.
# mathutils rebuilds CDT vertices in float32, so a vertex that lies on a
# waterline is a few micrometres off it. Anything this close counts as on it.
WATERLINE = 1e-3
# Thinner triangles are needles left by earlier grades; they are dropped rather
# than used as CDT faces.
MIN_ALTITUDE = 1e-3
# An output triangle may reach this far past the edge of the source face it
# belongs to; float32 CDT vertices land micrometres off their constraints.
OWNER_TOLERANCE = 2e-3
# A line and a vertex this close count as the same point: a CDT vertex is put
# back on an input coordinate, and a line runs through a terrain vertex.
TOUCH = 1e-4
# A vertex this far inside an output triangle means the triangle spans it.
# Closer than that it is on an edge, where float32 vertices sit micrometres off.
SPANNING = 1e-4
PREPARED_LEVELS = {}
UNMOVED = ('terrain', 'water', 'sports', 'context')


def _rings(surface):
    """The outer shoreline and the island rings, as the water was patched."""
    if surface['id'] == YUEYA:
        return _yueya_ring(surface), []
    if surface['id'] == ZIJING:
        return surface['vertices'][:ISLAND_START], [surface['vertices'][ISLAND_START:]]
    return surface['vertices'], []


def _water(xy, outer, islands):
    return inside(xy, outer) and not any(inside(xy, ring) for ring in islands)


def _ground(terrain):
    return BVHTree.FromPolygons(
        terrain.v, [t for t, _ in mesh_triangles(terrain)], all_triangles=True
    )


def _area(points):
    (ax, ay), (bx, by), (cx, cy) = [p[:2] for p in points]
    return ((bx - ax) * (cy - ay) - (by - ay) * (cx - ax)) / 2


def _altitude(points):
    (ax, ay), (bx, by), (cx, cy) = [p[:2] for p in points]
    longest = max(
        math.dist((ax, ay), (bx, by)),
        math.dist((bx, by), (cx, cy)),
        math.dist((cx, cy), (ax, ay)),
    )
    return 2 * abs(_area(points)) / longest if longest else 0.0


def _quantile(values, q):
    ordered = sorted(values)
    position = q * (len(ordered) - 1)
    low = math.floor(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def lower_water_levels(surfaces, terrain):
    """Put each lake a little below the ground around its outer shore."""
    ground = _ground(terrain)
    for surface in surfaces:
        if surface['id'] not in LAKES:
            continue
        data = json.dumps(surface['vertices'], separators=(',', ':')).encode()
        if hashlib.sha256(data).hexdigest() != REVISIONS[surface['id']]:
            raise ValueError(f'East lake bank controls need review: {surface["id"]}')
        outer, _ = _rings(surface)
        heights = []
        for a, b in zip(outer, outer[1:] + outer[:1]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = math.hypot(dx, dy)
            if length < 1e-6:
                continue
            nx, ny = dy / length, -dx / length
            for t in (0.25, 0.75):
                px, py = a[0] + dx * t, a[1] + dy * t
                for d in GROUND_BAND:
                    x, y = px + nx * d, py + ny * d
                    if inside((x, y), outer):
                        x, y = px - nx * d, py - ny * d
                    if inside((x, y), outer):
                        continue
                    hit = ground.ray_cast((x, y, 500), (0, 0, -1), 1000)[0]
                    if hit is not None:
                        heights.append(hit.z)
        if not heights:
            raise ValueError(f'No lakeside ground around {surface["id"]}')
        PREPARED_LEVELS[surface['id']] = surface['waterLevel']
        surface['waterLevel'] = round(_quantile(heights, 0.1) - FREEBOARD, 2)
        print(
            'East lake datum',
            surface['id'],
            PREPARED_LEVELS[surface['id']],
            '->',
            surface['waterLevel'],
            'ground p10/p50/p90',
            *(round(_quantile(heights, q), 2) for q in (0.1, 0.5, 0.9)),
            flush=True,
        )


def _contains(triangle, p):
    """True when p is strictly inside the XY triangle."""
    (ax, ay), (bx, by), (cx, cy) = triangle
    d1 = (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)
    d2 = (cx - bx) * (p[1] - by) - (cy - by) * (p[0] - bx)
    d3 = (ax - cx) * (p[1] - cy) - (ay - cy) * (p[0] - cx)
    return (d1 > 0 and d2 > 0 and d3 > 0) or (d1 < 0 and d2 < 0 and d3 < 0)


def _depth(triangle, p):
    """How far p is inside the XY triangle, in metres; negative outside."""
    (ax, ay), (bx, by), (cx, cy) = triangle
    d1 = (bx - ax) * (p[1] - ay) - (by - ay) * (p[0] - ax)
    d2 = (cx - bx) * (p[1] - by) - (cy - by) * (p[0] - bx)
    d3 = (ax - cx) * (p[1] - cy) - (ay - cy) * (p[0] - cx)
    turn = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    if not turn:
        return -math.inf
    scale = 1.0 if turn > 0 else -1.0
    return scale * min(
        d1 / math.hypot(bx - ax, by - ay),
        d2 / math.hypot(cx - bx, cy - by),
        d3 / math.hypot(ax - cx, ay - cy),
    )


def _index(source):
    """Find the source triangle a point lies in, within OWNER_TOLERANCE."""
    buckets = {}
    for i, triangle in enumerate(source):
        x0, y0, x1, y1 = bounds(triangle)
        for cx in range(math.floor(x0 / CELL), math.floor(x1 / CELL) + 1):
            for cy in range(math.floor(y0 / CELL), math.floor(y1 / CELL) + 1):
                buckets.setdefault((cx, cy), []).append(i)

    def host(p):
        best, depth = None, -OWNER_TOLERANCE
        for i in buckets.get((math.floor(p[0] / CELL), math.floor(p[1] / CELL)), ()):
            inside = _depth(source[i], p)
            if inside > depth:
                best, depth = i, inside
        return best, depth

    return host


def _locate(host, triangles):
    """Index of the source triangle holding each output triangle, or None.

    mathutils reports the input faces behind each output triangle, but a few
    small input faces turn up as parents of triangles anywhere in the result, so
    the owner is found by point location instead. A triangle that reaches a
    micrometre past a source edge still belongs to it; one with no source
    within OWNER_TOLERANCE is outside the terrain and is dropped.
    """
    owners = []
    for triangle in triangles:
        mx = sum(p[0] for p in triangle) / 3
        my = sum(p[1] for p in triangle) / 3
        probes = [(mx, my)] + [
            ((4 * p[0] + mx) / 5, (4 * p[1] + my) / 5) for p in triangle
        ]
        owner, _ = max((host(probe) for probe in probes), key=lambda found: found[1])
        owners.append(owner)
    return owners


def _spans(triangle, cells):
    """True when a vertex of the triangulation lies inside the triangle.

    Where a line passes a few micrometres from a vertex the triangulation
    gets two vertices for one corner, and mathutils can then return a triangle
    that runs across a vertex instead of stopping at it.
    """
    if _altitude(triangle) <= MIN_ALTITUDE:
        return False
    x0, y0, x1, y1 = bounds(triangle)
    for cx in range(math.floor(x0 / CELL), math.floor(x1 / CELL) + 1):
        for cy in range(math.floor(y0 / CELL), math.floor(y1 / CELL) + 1):
            for vertex in cells.get((cx, cy), ()):
                if _depth(triangle, vertex) > SPANNING:
                    return True
    return False


def _foreign(surfaces, ring):
    """Shorelines of other water bodies the fine bank sample could reach."""
    x0, y0, x1, y1 = bounds(ring)
    near = []
    for surface in surfaces:
        if surface.get('kind') != 'water' or surface['id'] in LAKES:
            continue
        other = surface['vertices']
        if not other:
            continue
        ox0, oy0, ox1, oy1 = bounds(other)
        if max(ox0 - x1, x0 - ox1) > FADE + STEP:
            continue
        if max(oy0 - y1, y0 - oy1) > FADE + STEP:
            continue
        near.append(other)
    return near


def _segment_distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = dx * dx + dy * dy
    t = 0.0
    if length:
        t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _platforms(base, ring):
    """Road faces that hug the waterline, as bank constraints and a BVH.

    A road this close to the shore is the ground there. Cutting the bank under
    it would tilt the road, so the ground under it is not cut, its edges
    become bank vertices, and the bank runs straight from them to the water.
    """
    x0, y0, x1, y1 = bounds(ring)
    margin = ROAD_SHORE + 1
    lines = []
    seen = set()
    verts = []
    tris = []
    for key, mesh in base.items():
        if key in UNMOVED or not mesh.v:
            continue
        for ids, _ in mesh_triangles(mesh):
            pts = [mesh.v[k][:2] for k in ids]
            bx0, by0, bx1, by1 = bounds(pts)
            if (
                bx1 < x0 - margin
                or bx0 > x1 + margin
                or by1 < y0 - margin
                or by0 > y1 + margin
            ):
                continue
            near = min(ring_distance(p, ring) for p in pts) <= ROAD_SHORE
            if not near:
                for q in ring:
                    if not (bx0 - ROAD_SHORE <= q[0] <= bx1 + ROAD_SHORE):
                        continue
                    if not (by0 - ROAD_SHORE <= q[1] <= by1 + ROAD_SHORE):
                        continue
                    if (
                        _contains(pts, q)
                        or min(
                            _segment_distance(q, pts[i], pts[(i + 1) % 3])
                            for i in range(3)
                        )
                        <= ROAD_SHORE
                    ):
                        near = True
                        break
            if not near:
                continue
            start = len(verts)
            verts.extend(mesh.v[k] for k in ids)
            tris.append((start, start + 1, start + 2))
            for i in range(3):
                edge = (pts[i], pts[(i + 1) % 3])
                if edge not in seen:
                    seen.add(edge)
                    lines.append(list(edge))
    if not tris:
        return [], None
    return lines, BVHTree.FromPolygons(verts, tris, all_triangles=True)


def _snap(xy, points):
    """Put CDT vertices back on the input coordinates they were meant to be on.

    mathutils rebuilds vertices in float32, so a vertex where a road edge
    crosses a grid line lands a few micrometres off the line. Later steps that
    select faces by an exact box then miss the faces on the far side of it.
    """
    xs = sorted({p[0] for p in points})
    ys = sorted({p[1] for p in points})

    def nearest(values, v):
        i = bisect_left(values, v)
        best = v
        for j in (i - 1, i):
            if 0 <= j < len(values) and abs(values[j] - v) <= TOUCH:
                if best == v or abs(values[j] - v) < abs(best - v):
                    best = values[j]
        return best

    return [(nearest(xs, x), nearest(ys, y)) for x, y in xy]


def _conform(lines, vertices):
    """Run each line through the terrain vertices it already touches.

    Where an earlier grade met a constraint the terrain has a vertex on it.
    A line that passes a few micrometres from that vertex makes the
    triangulation add a second vertex beside it, which is what lets mathutils
    return a triangle that spans a vertex. Snapping line vertices onto terrain
    vertices and splitting segments at the ones between them keeps one vertex
    per corner.
    """
    cells = {}
    for i, vertex in enumerate(vertices):
        cells.setdefault((math.floor(vertex[0]), math.floor(vertex[1])), []).append(i)

    def closest(p):
        best, distance = None, TOUCH
        cx, cy = math.floor(p[0]), math.floor(p[1])
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for i in cells.get((cx + dx, cy + dy), ()):
                    found = math.dist(vertices[i], p)
                    if found <= distance:
                        best, distance = i, found
        return best

    conformed = []
    for line in lines:
        snapped = []
        for p in line:
            i = closest(p)
            snapped.append(vertices[i] if i is not None else p)
        out = [snapped[0]]
        for a, b in zip(snapped, snapped[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = dx * dx + dy * dy
            between = {}
            if length:
                for cx in range(
                    math.floor(min(a[0], b[0]) - TOUCH),
                    math.floor(max(a[0], b[0]) + TOUCH) + 1,
                ):
                    for cy in range(
                        math.floor(min(a[1], b[1]) - TOUCH),
                        math.floor(max(a[1], b[1]) + TOUCH) + 1,
                    ):
                        for i in cells.get((cx, cy), ()):
                            v = vertices[i]
                            t = ((v[0] - a[0]) * dx + (v[1] - a[1]) * dy) / length
                            if not 0.0 < t < 1.0:
                                continue
                            off = math.hypot(v[0] - a[0] - t * dx, v[1] - a[1] - t * dy)
                            if off <= TOUCH:
                                between[i] = t
            for i, _ in sorted(between.items(), key=lambda item: item[1]):
                out.append(vertices[i])
            out.append(b)
        conformed.append([p for j, p in enumerate(out) if not j or p != out[j - 1]])
    return conformed


def _grade(terrain, rings, height, foreign=(), extra=()):
    """Constrain the terrain to the waterlines and apply height to the result.

    Only the triangles near the rings get a fine sample; everything else keeps
    its original plane. Output inherits each source triangle's material. No
    sample is added inside another lake, whose bed keeps the triangles and
    heights its own grade gave it. ``extra`` lines are further bank vertices.
    """
    ring_lines = [ring + ring[:1] for ring in rings]
    lines = ring_lines + [list(line) for line in extra]

    def near(p):
        return min(ring_distance(p, line) for line in ring_lines)

    x0, y0, x1, y1 = bounds([p for line in ring_lines for p in line])
    # The lifted ground reaches FADE from the waterline, so the triangles that
    # carry it have to reach that far too, or the lift stops at a step.
    area = (x0 - FADE - 2, y0 - FADE - 2, x1 + FADE + 2, y1 + FADE + 2)
    subset = Mesh()
    removed = set()
    for i, face in enumerate(terrain.f):
        verts = [terrain.v[k] for k in face]
        if overlaps(bounds(verts), area):
            subset.face(verts, terrain.m[i])
            removed.add(i)
    source = [
        (ids, f)
        for ids, f in mesh_triangles(subset)
        if _altitude([subset.v[k] for k in ids]) > MIN_ALTITUDE
    ]
    points = list(subset.v)
    edges = []
    for line in _conform(lines, [v[:2] for v in subset.v]):
        start = len(points)
        points.extend(line)
        edges.extend((j, j + 1) for j in range(start, len(points) - 1))
    grid = {}
    for y in range(math.floor(y0 - REACH), math.ceil(y1 + REACH) + 1, int(STEP)):
        for x in range(math.floor(x0 - REACH), math.ceil(x1 + REACH) + 1, int(STEP)):
            if near((x, y)) <= REACH and not any(
                inside((x, y), ring) for ring in foreign
            ):
                grid[x, y] = len(points)
                points.append((x, y))
    for (x, y), i in grid.items():
        if (x - STEP, y) in grid:
            edges.append((grid[x - STEP, y], i))
        if (x, y - STEP) in grid:
            edges.append((grid[x, y - STEP], i))
    xy, tris, _ = _cdt(points, edges, [ids for ids, _ in source], (x0, y0))
    xy = _snap(xy, points)
    triangles = [[xy[k] for k in tri] for tri in tris]
    host = _index([[subset.v[k][:2] for k in ids] for ids, _ in source])
    owners = _locate(host, triangles)
    cells = {}
    for vertex in set(xy):
        cells.setdefault(
            (math.floor(vertex[0] / CELL), math.floor(vertex[1] / CELL)), []
        ).append(vertex)
    out = Mesh()
    covered = 0.0
    # Every located triangle is kept, needles included: dropping one leaves a
    # hole that later ray casts fall through.
    for tri, corners, owner in zip(tris, triangles, owners):
        if owner is None:
            continue
        if _spans(corners, cells):
            raise ValueError(
                'East lake bank triangulation spans a vertex near '
                f'({corners[0][0]:.2f}, {corners[0][1]:.2f})'
            )
        ids, f = source[owner]
        original = [subset.v[k] for k in ids]
        out.face(
            [(*xy[k], height(xy[k], _plane(xy[k], original))) for k in tri], subset.m[f]
        )
        covered += abs(_area(corners))
    expected = sum(abs(_area([subset.v[k] for k in ids])) for ids, _ in source)
    if not math.isclose(covered, expected, abs_tol=0.05):
        raise ValueError(f'East lake bank terrain lost {expected - covered:.3f} m2')
    _splice(terrain, removed, out)


def grade_banks(base, surfaces):
    """Grade both shores into the water and carry the ground layers with them."""
    terrain = base['terrain']
    before = _ground(terrain)
    zones = []
    for surface in surfaces:
        if surface['id'] not in LAKES:
            continue
        outer, islands = _rings(surface)
        level = surface['waterLevel']
        foreign = _foreign(surfaces, outer)
        road_lines, roads = _platforms(base, outer)

        def height(
            xy,
            z,
            outer=outer,
            islands=islands,
            level=level,
            foreign=foreign,
            roads=roads,
        ):
            held = False
            gap = None
            near = None
            over = False
            if roads is not None:
                held = (
                    roads.ray_cast((xy[0], xy[1], 500), (0, 0, -1), 1000)[0] is not None
                )
                if not held:
                    near = roads.find_nearest((xy[0], xy[1], z))[0]
                    if near is not None:
                        gap = math.hypot(near.x - xy[0], near.y - xy[1])
                        held = gap <= ROAD_EDGE
                        over = inside((near.x, near.y), outer)
            d = ring_distance(xy, outer)
            if d <= WATERLINE and not held:
                return level  # On the waterline itself.
            if any(
                ring_distance(xy, ring) <= WATERLINE or inside(xy, ring)
                for ring in islands
            ):
                return z  # The island keeps the grade its path and bridges need.
            if any(inside(xy, ring) for ring in foreign):
                return z  # Another lake's bed is not this bank's to grade.
            if inside(xy, outer):
                d = min((d, *(ring_distance(xy, ring) for ring in islands)))
                bed = min(z, level - BED_DEPTH * min(1, d / BED_RUN))
                if held:
                    # A road over the water stands on the ground it had.
                    return max(z, level + LIP)
                if gap is None or gap >= ROAD_REACH or not over:
                    return bed
                if gap + d <= ring_distance((near.x, near.y), outer) + 0.3:
                    # Between a road that stands over the water and the shore.
                    return max(bed, level + (z - level) * d / (d + gap))
                # The fill under a road over the water reaches the bed within
                # ROAD_RAMP metres of the road edge.
                return max(bed, z + (bed - z) * min(1.0, gap / ROAD_RAMP))
            bank = level + LIP * min(1.0, d)
            if z < bank:
                return z + (bank - z) * max(
                    0.0, 1 - max(0.0, d - REACH) / (FADE - REACH)
                )
            if held:
                return z  # A road at the shore is not cut from under.
            cut = bank + CUT_SLOPE * d
            if gap is not None and gap < ROAD_REACH:
                # A straight bank from the road edge down to the waterline. The
                # cut still caps the bank, and nothing rises above the ground
                # it replaces.
                return max(min(z, cut), level + (z - level) * d / (d + gap))
            return min(z, cut)

        _grade(terrain, [outer, *islands], height, foreign, road_lines)
        zones.append((outer, islands, bounds(outer)))
    after = _ground(terrain)

    def in_zone(x, y):
        return any(
            box[0] - FADE <= x <= box[2] + FADE and box[1] - FADE <= y <= box[3] + FADE
            for _, _, box in zones
        )

    moved = {}
    for key, mesh in base.items():
        if key in UNMOVED or not mesh.v:
            continue
        for i, (x, y, z) in enumerate(mesh.v):
            if not in_zone(x, y):
                continue
            if any(_water((x, y), outer, islands) for outer, islands, _ in zones):
                continue
            new = after.ray_cast((x, y, 500), (0, 0, -1), 1000)[0]
            old = before.ray_cast((x, y, 500), (0, 0, -1), 1000)[0]
            if new is None or old is None or abs(new.z - old.z) < 1e-4:
                continue
            mesh.v[i] = (x, y, z + new.z - old.z)
            moved[key] = moved.get(key, 0) + 1
    print('East lake bank vertices moved', sum(moved.values()), moved, flush=True)
