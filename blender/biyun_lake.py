"""Biyun Lake: water datum correction, shore band, stone revetment, balustrade, lamps and canopies.

The prepared water level sits about 1 m above the modelled lake bed and above the
lakeside promenade, so the lake read as a raised slab. Campus photos show the
promenade and the south platform standing clear of the water behind a granite
kerb with a stone balustrade, so the datum is lowered and the shore is given a
stone edge. The mapped shore runs through the carriageway at the south-east
junction and along the east shore road, so it is cut back to a corridor beside
the road. The prepared ground around the lake is graded for the prepared datum
and then overwritten by neighbouring lakes and buildings, so the band is put
back, the terrain is cut along the shoreline and the ground behind the coping
is raised to the kerb. The south platform
keeps its bollards and chains. The two white canopies on the south point come
from the 2024-11-30 ortho image.
"""

import json
import math
from bisect import bisect_left
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon

from geometry import Mesh, tile_material
from site_geometry import inside, mesh_triangles, ring_distance

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'data/biyun-lake.json'
NODE = 'site-biyun-lake'
SHORE_GAP = 4.0  # Metres from another lake's shore where this band no longer lifts.


def load_config():
    data = json.loads(CONFIG.read_text())
    if data['version'] != 1:
        raise ValueError('Unsupported Biyun Lake configuration version')
    return data


def trimmed_ring(ring, replace):
    """Ring with each configured stretch swapped for its replacement points.

    A replacement starts and ends on existing vertices of the ring; its points in
    between take the place of the vertices the ring had between them.
    """
    result = []
    index = 0
    while index < len(ring):
        stretch = next(
            (r for r in replace if math.dist(r[0], ring[index]) < 0.02), None
        )
        if stretch is None:
            result.append(ring[index])
            index += 1
            continue
        end = next(
            (
                i
                for i in range(index + 1, len(ring))
                if math.dist(ring[i], stretch[-1]) < 0.02
            ),
            None,
        )
        if end is None:
            raise ValueError(
                f'Replacement does not end on a ring vertex: {stretch[-1]}'
            )
        result.append(ring[index])
        result.extend(stretch[1:-1])
        result.append(ring[end])
        index = end + 1
    return result


def _triangulate(ring):
    """Counter-clockwise triangle indices that cover the ring."""
    indices = []
    outline = [[Vector((x, y, 0.0)) for x, y in ring]]
    for a, b, c in tessellate_polygon(outline):
        (x1, y1), (x2, y2), (x3, y3) = ring[a], ring[b], ring[c]
        if (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1) < 0:
            b, c = c, b
        indices += [a, b, c]
    return indices


def correct_water_level(surfaces):
    """Put the lake at the datum the modelled bank can retain and trim its shore.

    Only this lake moves. `public/data/infrastructure.json` still records the
    prepared 4.08 m for the two bridges that cross it; their deck structure
    bottoms out at 2.38 m, below the 3.08 m lake bed, so nothing visible changes.
    The water sheet is re-triangulated, so the trimmed stretch leaves no water
    under the road it used to reach into.
    """
    config = load_config()
    for surface in surfaces:
        if surface['id'] == config['waterId']:
            surface['waterLevel'] = config['waterLevel']
            ring = trimmed_ring(surface['vertices'], config['shoreline']['replace'])
            surface['vertices'] = ring
            surface['triangles'] = _triangulate(ring)
            return
    raise ValueError(f'Missing lake surface {config["waterId"]}')


def correct_bridge_water_levels(infrastructure):
    """Give the crossings the datum the modelled lake uses.

    ``public/data/infrastructure.json`` keeps the prepared 4.08 m. The wall feet
    derived from it stay below the terrain either way, but the culvert mouths
    are anchored on this level so that they straddle the corrected water.
    """
    config = load_config()
    for bridge in infrastructure['lakeBridges']:
        if bridge['osmId'] in config['bridgeIds']:
            bridge['waterLevel'] = config['waterLevel']


def _facing(mesh, coords, material, normal):
    a, b, c = coords[0], coords[1], coords[2]
    u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    cross = (
        u[1] * v[2] - u[2] * v[1],
        u[2] * v[0] - u[0] * v[2],
        u[0] * v[1] - u[1] * v[0],
    )
    if sum(p * q for p, q in zip(cross, normal)) < 0:
        coords = coords[::-1]
    mesh.face(coords, material)


def _ring(ring):
    """Outward mitre normal per vertex and the length of every edge."""
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
    outward = 1 if area > 0 else -1
    directions = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        directions.append((dy / length * outward, -dx / length * outward))
    count = len(ring)
    mitres = []
    for i in range(count):
        a, b = directions[i - 1], directions[i]
        den = 1 + a[0] * b[0] + a[1] * b[1]
        mitres.append(((a[0] + b[0]) / den, (a[1] + b[1]) / den))
    lengths = [math.dist(a, b) for a, b in zip(ring, ring[1:] + ring[:1])]
    return mitres, lengths


def _point_at(ring, mitres, lengths, distance):
    """Ring point and mitre normal at an arc length from the first vertex."""
    count = len(ring)
    i = 0
    while distance > lengths[i] and i < count - 1:
        distance -= lengths[i]
        i += 1
    t = distance / lengths[i]
    a, b = ring[i], ring[(i + 1) % count]
    m0, m1 = mitres[i], mitres[(i + 1) % count]
    return (
        (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t),
        (m0[0] * (1 - t) + m1[0] * t, m0[1] * (1 - t) + m1[1] * t),
    )


def stations(ring, step):
    """Points along the ring every `step` metres with outward mitre normals."""
    mitres, lengths = _ring(ring)
    count = len(ring)
    result = []
    for i, length in enumerate(lengths):
        a, b = ring[i], ring[(i + 1) % count]
        m0, m1 = mitres[i], mitres[(i + 1) % count]
        steps = max(1, math.ceil(length / step))
        for j in range(steps):
            t = j / steps
            result.append(
                (
                    (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t),
                    (m0[0] * (1 - t) + m1[0] * t, m0[1] * (1 - t) + m1[1] * t),
                )
            )
    return result


def ring_posts(ring, spacing):
    """Posts at equal arc length, so the column closes on itself."""
    mitres, lengths = _ring(ring)
    total = sum(lengths)
    count = max(1, round(total / spacing))
    return [_point_at(ring, mitres, lengths, total * k / count) for k in range(count)]


def lamp_sites(posts, cap_width, offset, stride):
    """Lamp bases behind the coping, one per `stride` posts in ring order."""
    reach = cap_width + offset
    return [(x + nx * reach, y + ny * reach) for (x, y), (nx, ny) in posts[::stride]]


def _surface_reader(*meshes):
    """Highest face of the meshes above a plan point, or None where they have none."""
    trees = [
        BVHTree.FromPolygons(
            mesh.v, [t for t, _ in mesh_triangles(mesh)], all_triangles=True
        )
        for mesh in meshes
    ]

    def surface(x, y):
        heights = [
            hit.z
            for tree in trees
            if (hit := tree.ray_cast(Vector((x, y, 500)), Vector((0, 0, -1)), 1000)[0])
            is not None
        ]
        return max(heights) if heights else None

    return surface


def _deck_reader(*meshes):
    """Face heights of the meshes above a plan point, highest first."""
    trees = [
        BVHTree.FromPolygons(
            mesh.v, [t for t, _ in mesh_triangles(mesh)], all_triangles=True
        )
        for mesh in meshes
    ]

    def heights(x, y):
        found = []
        for tree in trees:
            z = 500.0
            while (
                hit := tree.ray_cast(Vector((x, y, z)), Vector((0, 0, -1)), z)[0]
            ) is not None:
                found.append(hit.z)
                z = hit.z - 1e-4
        return found

    return heights


def _ground_reader(*meshes):
    surface = _surface_reader(*meshes)

    def ground(x, y):
        height = surface(x, y)
        return -10.0 if height is None else height

    return ground


def _under_deck(heights, foot):
    """True where a deck face stands above the foot of a part.

    `heights` are the deck faces above the part's plan position: anything above
    its foot hides it, whether the part reaches the deck or not.
    """
    return any(z > foot for z in heights)


def _distance_to(path, x, y):
    best = math.inf
    for a, b in zip(path, path[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        if length < 1e-9:
            continue
        t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (length * length)))
        best = min(best, math.hypot(x - a[0] - dx * t, y - a[1] - dy * t))
    return best


def _shore_rings(surface):
    """The outer shoreline and any island rings of a water surface."""
    from lakes_east_bank import _rings

    outer, islands = _rings(surface)
    return [outer, *islands]


def restore_shore_band(terrain, ring, band, outlines=(), others=()):
    """Put the shore band back at the datum this lake's own grading gave it.

    Data preparation flattens the ground within 22 m of the water to the
    prepared level minus one metre, and later grading entries overwrite it: a
    neighbouring lake digs the north-west corner down to 1.09 m, and buildings
    beside the south-west shore raise the lake bed above the corrected water.
    Inside the water the ground must not stand above the band level; on land it
    must not fall below it, except where a building has already graded its own
    footing. Towards another lake the band fades out: it is lifted in full at
    this lake's own shore and wherever the other shoreline is a full reach
    away, and not at all inside that lake or within SHORE_GAP of its shore, so
    the ground between two lakes falls from one shore to the other instead of
    ending in a step.
    """
    level = band['level']
    reach = band['reach']
    x0, y0, x1, y1 = band['window']
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    near = []
    for rings in others:
        outer = rings[0]
        if not outer:
            continue
        if max(min(p[0] for p in outer) - x1, x0 - max(p[0] for p in outer)) > reach:
            continue
        if max(min(p[1] for p in outer) - y1, y0 - max(p[1] for p in outer)) > reach:
            continue
        near.append(rings)
    for index, (x, y, z) in enumerate(terrain.v):
        if not (min(xs) - reach <= x <= max(xs) + reach):
            continue
        if not (min(ys) - reach <= y <= max(ys) + reach):
            continue
        if inside((x, y), ring):
            if z > level:
                terrain.v[index] = (x, y, level)
        elif z < level and x0 <= x <= x1 and y0 <= y <= y1:
            distance = ring_distance((x, y), ring)
            if distance > reach:
                continue
            if any(ring_distance((x, y), outline) <= 3.0 for outline in outlines):
                continue
            weight = 1.0
            for rings in near:
                if inside((x, y), rings[0]):
                    weight = 0.0
                    break
                gap = min(ring_distance((x, y), r) for r in rings)
                span = min(distance + gap, reach) - SHORE_GAP
                if span > 0:
                    weight = min(weight, max(0.0, (gap - SHORE_GAP) / span))
                else:
                    weight = 0.0
            if weight > 0:
                terrain.v[index] = (x, y, z + (level - z) * weight)


def _crossing(p, q, a, b):
    """Intersection of segments p-q and a-b, or None.

    Both segments are ordered before the intersection is solved, so the two
    faces that share an edge cut it at the same point.
    """
    if (q[0], q[1]) < (p[0], p[1]):
        p, q = q, p
    if (b[0], b[1]) < (a[0], a[1]):
        a, b = b, a
    rx, ry = q[0] - p[0], q[1] - p[1]
    sx, sy = b[0] - a[0], b[1] - a[1]
    den = rx * sy - ry * sx
    if abs(den) < 1e-12:
        return None
    t = ((a[0] - p[0]) * sy - (a[1] - p[1]) * sx) / den
    u = ((a[0] - p[0]) * ry - (a[1] - p[1]) * rx) / den
    if not (-1e-9 <= t <= 1 + 1e-9 and -1e-9 <= u <= 1 + 1e-9):
        return None
    return (p[0] + rx * t, p[1] + ry * t)


def _clip_segment(a, b, polygon):
    """Part of the ring segment a-b inside the convex face polygon, or None."""
    count = len(polygon)
    area = sum(
        p[0] * q[1] - q[0] * p[1] for p, q in zip(polygon, polygon[1:] + polygon[:1])
    )
    sign = 1.0 if area > 0 else -1.0
    span = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
    near, far = None, None
    for index in range(count):
        p, q = polygon[index], polygon[(index + 1) % count]
        ex, ey = q[0] - p[0], q[1] - p[1]
        da = sign * (ex * (a[1] - p[1]) - ey * (a[0] - p[0]))
        db = sign * (ex * (b[1] - p[1]) - ey * (b[0] - p[0]))
        if da < 0 and db < 0:
            return None
        if (da < 0) == (db < 0):
            continue
        point = _crossing(p, q, a, b)
        if point is None:
            # The line of this edge is crossed beyond the edge itself.
            continue
        t = (
            (point[0] - a[0]) * (b[0] - a[0]) + (point[1] - a[1]) * (b[1] - a[1])
        ) / span
        if da < 0:
            if near is None or t > near[0]:
                near = (t, point)
        elif far is None or t < far[0]:
            far = (t, point)
    if near and far and near[0] > far[0]:
        return None
    return (near[1] if near else a, far[1] if far else b)


def _face_value(points, values, x, y):
    """Value of the face at a plan point, interpolated over its fan triangles."""
    for index in range(1, len(points) - 1):
        a, b, c = points[0], points[index], points[index + 1]
        den = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(den) < 1e-12:
            continue
        u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / den
        w = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / den
        v = 1.0 - u - w
        if u >= -1e-6 and w >= -1e-6 and v >= -1e-6:
            return tuple(
                v * values[0][k] + u * values[index][k] + w * values[index + 1][k]
                for k in range(len(values[0]))
            )
    return values[0]


def _splice(mesh, removed, replacement):
    """Replace faces in place, keeping untouched positions, UVs and parts."""
    keep = [i for i in range(len(mesh.f)) if i not in removed]
    used = sorted({k for i in keep for k in mesh.f[i]})
    remap = {k: j for j, k in enumerate(used)}
    mesh.v = [mesh.v[k] for k in used]
    mesh.f = [tuple(remap[k] for k in mesh.f[i]) for i in keep]
    mesh.m = [mesh.m[i] for i in keep]
    mesh.face_uvs = {
        j: mesh.face_uvs[i] for j, i in enumerate(keep) if i in mesh.face_uvs
    }
    mesh.parts = [
        (name, bisect_left(used, a), bisect_left(used, b)) for name, a, b in mesh.parts
    ]
    mesh.extend(replacement)


def split_at_shore(terrain, ring, level):
    """Cut the terrain along the shoreline and put the lake side on the band level.

    A face that straddles the shore is re-triangulated along it, so the ground
    inside the water sits on the band level whatever the land beside it does.
    Faces that only touch the shore take the same cut points and keep their
    heights, so the mesh stays closed.
    """
    closed = list(ring) + list(ring[:1])
    spans = list(zip(closed, closed[1:]))
    boxes = [
        (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))
        for a, b in spans
    ]
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    removed = set()
    patch = Mesh()
    for index, face in enumerate(terrain.f):
        points = [terrain.v[k] for k in face]
        x0 = min(p[0] for p in points)
        x1 = max(p[0] for p in points)
        y0 = min(p[1] for p in points)
        y1 = max(p[1] for p in points)
        if x1 < min(xs) or x0 > max(xs) or y1 < min(ys) or y0 > max(ys):
            continue
        segments = [
            clipped
            for (a, b), (bx0, by0, bx1, by1) in zip(spans, boxes)
            if not (x1 < bx0 or x0 > bx1 or y1 < by0 or y0 > by1)
            and (clipped := _clip_segment(a, b, points)) is not None
        ]
        if not segments:
            continue
        removed.add(index)
        material = terrain.m[index]
        uvs = terrain.face_uvs.get(index)
        outline = [(p[0], p[1]) for p in points]
        edges = [(i, (i + 1) % len(outline)) for i in range(len(outline))]
        for start, end in segments:
            first = len(outline)
            outline += [start, end]
            edges.append((first, first + 1))
        origin = (min(p[0] for p in outline), min(p[1] for p in outline))
        verts, _, tris, sources, _, _ = delaunay_2d_cdt(
            [Vector((p[0] - origin[0], p[1] - origin[1])) for p in outline],
            edges,
            [list(range(len(points)))],
            1,
            1e-6,
            True,
        )
        positions = [
            outline[ids[0]] if ids else (v.x + origin[0], v.y + origin[1])
            for v, ids in zip(verts, sources)
        ]
        heights = [(p[2],) for p in points]
        for tri in tris:
            xy = [positions[k] for k in tri]
            centre = (sum(p[0] for p in xy) / 3, sum(p[1] for p in xy) / 3)
            wet = inside(centre, ring)
            patch.face(
                [
                    (x, y, level if wet else _face_value(points, heights, x, y)[0])
                    for x, y in xy
                ],
                material,
                [_face_value(points, uvs, x, y) for x, y in xy] if uvs else None,
            )
    if removed:
        _splice(terrain, removed, patch)
    return terrain


def _outlines_near(ring, margin):
    """Building outlines that can reach the shore, to keep the verge off them."""
    data = json.loads((ROOT / 'public/data/buildings.json').read_text())
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    x0, x1 = min(xs) - margin, max(xs) + margin
    y0, y1 = min(ys) - margin, max(ys) + margin
    outlines = []
    for building in data:
        for polygon in building.get('polygons') or []:
            outline = [(p[0], p[1]) for p in polygon[0]]
            px = [p[0] for p in outline]
            py = [p[1] for p in outline]
            if max(px) < x0 or min(px) > x1 or max(py) < y0 or min(py) > y1:
                continue
            outlines.append(outline)
    return outlines


def _clear_run(origin, normal, limit, blocked, crest):
    """Distance along the outward normal that stays clear of other surfaces.

    The run ends on the edge of the first surface in the way, so the verge meets
    a road or a wall instead of leaving a slot of ground between them.
    """
    step = 0.25
    distance = 0.0
    while distance < limit:
        following = min(limit, distance + step)
        if blocked(
            origin[0] + normal[0] * following,
            origin[1] + normal[1] * following,
            crest,
        ):
            for _ in range(4):
                middle = (distance + following) / 2
                if blocked(
                    origin[0] + normal[0] * middle,
                    origin[1] + normal[1] * middle,
                    crest,
                ):
                    following = middle
                else:
                    distance = middle
            return distance
        distance = following
    return limit


def verge(rows, spec, ground, blocked, material):
    """Verge behind the coping: level at the crest, then a bank down to the ground.

    `rows` are the revetment stations; the verge starts at the rear edge of the
    coping and stops at the first road, paving, lawn, building or deck.
    """
    width, fall = spec['width'], spec['fall']
    profiles = []
    for _, front, back, _, nx, ny in rows:
        crest = front[2]
        level = _clear_run(back, (nx, ny), width, blocked, crest)
        if level < 0.3:
            profiles.append(None)
            continue
        ox, oy = back[0] + nx * level, back[1] + ny * level
        if ground(ox, oy) > crest - 0.02:
            profiles.append(None)
            continue
        toe = _clear_run(back, (nx, ny), level + fall, blocked, crest)
        if toe < level + 0.25:
            toe = level
        tx, ty = back[0] + nx * toe, back[1] + ny * toe
        profiles.append((back, (ox, oy, crest), (tx, ty, min(crest, ground(tx, ty)))))
    mesh = Mesh()
    if all(profile is not None for profile in profiles):
        runs = [(profiles, True)]
    else:
        start = profiles.index(None)
        runs = []
        current = []
        for profile in profiles[start:] + profiles[:start]:
            if profile is None:
                if current:
                    runs.append((current, False))
                current = []
            else:
                current.append(profile)
        if current:
            runs.append((current, False))
    for run, closed in runs:
        pairs = list(zip(run, run[1:]))
        if closed:
            pairs.append((run[-1], run[0]))
        for a, b in pairs:
            _facing(mesh, [a[0], b[0], b[1], a[1]], material, (0, 0, 1))
            if a[2] != a[1] or b[2] != b[1]:
                _facing(mesh, [a[1], b[1], b[2], a[2]], material, (0, 0, 1))
        if closed or len(run) < 2:
            continue
        for end, other in ((run[0], run[1]), (run[-1], run[-2])):
            if end[2] == end[1]:
                continue
            _facing(
                mesh,
                [end[0], end[1], end[2]],
                material,
                (end[0][0] - other[0][0], end[0][1] - other[0][1], 0),
            )
    return mesh


def revetment(rows, material):
    """Wall face, coping and rear closure along the shore stations."""
    mesh = Mesh()
    for a, b in zip(rows, rows[1:] + rows[:1]):
        _facing(mesh, [a[0], b[0], b[1], a[1]], material, (-a[4], -a[5], 0))
        _facing(mesh, [a[1], b[1], b[2], a[2]], material, (0, 0, 1))
        _facing(mesh, [a[2], b[2], b[3], a[3]], material, (a[4], a[5], 0))
    return mesh


def _bar(mesh, a, b, width, z0, z1, material):
    """Rectangular bar from a to b (xy pairs) between two heights."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    if length < 1e-6:
        return
    px, py = -dy / length * width / 2, dx / length * width / 2
    corners = [
        (a[0] - px, a[1] - py),
        (b[0] - px, b[1] - py),
        (b[0] + px, b[1] + py),
        (a[0] + px, a[1] + py),
    ]
    top = [(x, y, z1) for x, y in corners]
    bottom = [(x, y, z0) for x, y in corners]
    _facing(mesh, top, material, (0, 0, 1))
    _facing(mesh, bottom, material, (0, 0, -1))
    for i in range(4):
        j = (i + 1) % 4
        mx = (corners[i][0] + corners[j][0]) / 2 - (a[0] + b[0]) / 2
        my = (corners[i][1] + corners[j][1]) / 2 - (a[1] + b[1]) / 2
        _facing(mesh, [bottom[i], bottom[j], top[j], top[i]], material, (mx, my, 0))


def split_posts(posts, platform):
    """Posts on the south platform take bollards; the rest carry the balustrade."""
    outline = platform['polygon']
    near = [p for p in posts if inside(p[:2], outline)]
    return near, [p for p in posts if not inside(p[:2], outline)]


def balustrade(points, spec, stone):
    """Square stone posts with a cap, a top rail and a lower rail."""
    mesh = Mesh()
    half = spec['post'] / 2
    limit = spec['spacing'] * 1.6
    count = len(points)
    for index, (x, y, z) in enumerate(points):
        before = points[index - 1]
        after = points[(index + 1) % count]
        if math.dist(before[:2], (x, y)) > limit:
            # Across the platform gap: orient on the neighbour that is still near.
            before = points[index]
        if math.dist(after[:2], (x, y)) > limit:
            after = points[index]
        dx, dy = after[0] - before[0], after[1] - before[1]
        length = math.hypot(dx, dy)
        ux, uy = (dx / length * half, dy / length * half) if length else (half, 0.0)
        _bar(
            mesh,
            (x - ux, y - uy),
            (x + ux, y + uy),
            spec['post'],
            z,
            z + spec['height'],
            stone,
        )
        cap = spec['cap'] / 2
        cx, cy = ux / half * cap, uy / half * cap
        _bar(
            mesh,
            (x - cx, y - cy),
            (x + cx, y + cy),
            spec['cap'],
            z + spec['height'],
            z + spec['height'] + spec['capHeight'],
            stone,
        )
    for a, b in zip(points, points[1:] + points[:1]):
        if math.dist(a[:2], b[:2]) > limit:
            continue
        for key, size in (('topRail', 'topRailSize'), ('lowRail', 'lowRailSize')):
            top = a[2] + spec[key]
            _bar(mesh, a[:2], b[:2], spec[size], top - spec[size], top, stone)
    return mesh


def bollards(points, spec, stone, chain):
    """Stone posts with a chain between neighbours."""
    mesh = Mesh()
    radius, height = spec['radius'], spec['height']
    sides = 10
    for x, y, z in points:
        base = [
            (
                x + radius * math.cos(2 * math.pi * i / sides),
                y + radius * math.sin(2 * math.pi * i / sides),
                z,
            )
            for i in range(sides)
        ]
        top = [(px, py, z + height) for px, py, _ in base]
        for i in range(sides):
            j = (i + 1) % sides
            mid = math.pi * (i + j) / sides
            _facing(
                mesh,
                [base[i], base[j], top[j], top[i]],
                stone,
                (math.cos(mid), math.sin(mid), 0),
            )
        for i in range(1, sides - 1):
            _facing(mesh, [top[0], top[i], top[i + 1]], stone, (0, 0, 1))
    for a, b in zip(points, points[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        if length > spec['spacing'] * 1.6:
            continue
        px, py = -dy / length * 0.02, dx / length * 0.02
        z = a[2] + height * 0.62
        corners = [
            (a[0] - px, a[1] - py),
            (b[0] - px, b[1] - py),
            (b[0] + px, b[1] + py),
            (a[0] + px, a[1] + py),
        ]
        top = [(x, y, z + 0.02) for x, y in corners]
        bottom = [(x, y, z - 0.02) for x, y in corners]
        _facing(mesh, top, chain, (0, 0, 1))
        _facing(mesh, bottom, chain, (0, 0, -1))
        for i in range(4):
            j = (i + 1) % 4
            mx = (corners[i][0] + corners[j][0]) / 2 - (a[0] + b[0]) / 2
            my = (corners[i][1] + corners[j][1]) / 2 - (a[1] + b[1]) / 2
            _facing(mesh, [bottom[i], bottom[j], top[j], top[i]], chain, (mx, my, 0))
    return mesh


def lamps(points, spec, metal, glass):
    """Slender pole with a lantern head."""
    mesh = Mesh()
    radius, height = spec['radius'], spec['height']
    sides = 8
    for x, y, z in points:
        base = [
            (
                x + radius * math.cos(2 * math.pi * i / sides),
                y + radius * math.sin(2 * math.pi * i / sides),
                z,
            )
            for i in range(sides)
        ]
        top = [(px, py, z + height) for px, py, _ in base]
        for i in range(sides):
            j = (i + 1) % sides
            mid = math.pi * (i + j) / sides
            _facing(
                mesh,
                [base[i], base[j], top[j], top[i]],
                metal,
                (math.cos(mid), math.sin(mid), 0),
            )
        _facing(mesh, top, glass, (0, 0, 1))
        ring = [
            (
                x + 0.17 * math.cos(2 * math.pi * i / sides),
                y + 0.17 * math.sin(2 * math.pi * i / sides),
                z + height,
            )
            for i in range(sides)
        ]
        upper = [(px, py, pz + 0.42) for px, py, pz in ring]
        for i in range(sides):
            j = (i + 1) % sides
            mid = math.pi * (i + j) / sides
            _facing(
                mesh,
                [ring[i], ring[j], upper[j], upper[i]],
                glass,
                (math.cos(mid), math.sin(mid), 0),
            )
        _facing(mesh, upper, metal, (0, 0, 1))
    return mesh


def canopy(x, y, z, radius, height, membrane, pole):
    """Eight-point membrane umbrella on a single post."""
    mesh = Mesh()
    sides = 8
    rim = [
        (
            x + radius * math.cos(2 * math.pi * i / sides),
            y + radius * math.sin(2 * math.pi * i / sides),
            z + height - 0.55,
        )
        for i in range(sides)
    ]
    apex = (x, y, z + height)
    for i in range(sides):
        j = (i + 1) % sides
        mid = math.pi * (i + j) / sides
        outward = (math.cos(mid), math.sin(mid), 1.2)
        _facing(mesh, [rim[i], rim[j], apex], membrane, outward)
        _facing(
            mesh, [rim[j], rim[i], apex], membrane, (-outward[0], -outward[1], -1.2)
        )
    stem = [
        (
            x + 0.09 * math.cos(2 * math.pi * i / 6),
            y + 0.09 * math.sin(2 * math.pi * i / 6),
            z - 0.2,
        )
        for i in range(6)
    ]
    upper = [(px, py, z + height - 0.05) for px, py, _ in stem]
    for i in range(6):
        j = (i + 1) % 6
        mid = math.pi * (i + j) / 6
        _facing(
            mesh,
            [stem[i], stem[j], upper[j], upper[i]],
            pole,
            (math.cos(mid), math.sin(mid), 0),
        )
    return mesh


def add_biyun_lake(base, C, surfaces):
    if NODE in base:
        return
    config = load_config()
    water = next(s for s in surfaces if s['id'] == config['waterId'])
    level = water['waterLevel']
    promenade = next((s for s in surfaces if s['id'] == config['promenadeId']), None)
    if promenade is None:
        raise ValueError(f'Missing promenade surface {config["promenadeId"]}')
    spec = config['revetment']
    outlines = _outlines_near(water['vertices'], 8.0)
    restore_shore_band(
        base['terrain'],
        water['vertices'],
        config['shoreBand'],
        outlines,
        [
            _shore_rings(s)
            for s in surfaces
            if s.get('kind') == 'water' and s['id'] != config['waterId']
        ],
    )
    split_at_shore(base['terrain'], water['vertices'], config['shoreBand']['level'])
    ground = _ground_reader(base['terrain'])
    paving = _ground_reader(base['roads'])
    # Where a bridge deck or its landing runs over the shore the balustrade, the
    # lamps and the verge stop at the deck instead of standing under it.
    decks = _deck_reader(
        *(mesh for key, mesh in base.items() if key.startswith('infra-lake-bridge-'))
    )
    covered = _surface_reader(
        base['roads'],
        base['green'],
        *(mesh for key, mesh in base.items() if key.startswith('paving-')),
    )

    def blocked(x, y, crest):
        """True where a road, paving, lawn, building or deck owns the ground."""
        if covered(x, y) is not None or _under_deck(decks(x, y), crest):
            return True
        return any(inside((x, y), outline) for outline in outlines)

    def foot(x, y):
        """Height a lamp stands on: the verge where there is one, else the ground."""
        crest = max(level + spec['freeboard'], ground(x, y) + 0.08)
        if ground(x, y) < crest - 0.02 and not blocked(x, y, crest):
            return crest
        return max(ground(x, y), paving(x, y))

    tile_material(
        C, 'biyunLakeGranite', 'stone.jpg', (0.71, 0.70, 0.67), roughness=0.86
    )
    stone = C['biyunLakeGranite']

    rows = []
    for (x, y), (nx, ny) in stations(water['vertices'], spec['step']):
        gx, gy = x + nx * spec['capWidth'], y + ny * spec['capWidth']
        crest = max(level + spec['freeboard'], ground(gx, gy) + 0.08)
        rows.append(
            (
                (x, y, level - spec['foot']),
                (x, y, crest),
                (gx, gy, crest),
                (gx, gy, min(crest, ground(gx, gy)) - 0.3),
                nx,
                ny,
            )
        )

    ring = ring_posts(water['vertices'], config['balustrade']['spacing'])
    cap = config['balustrade']['cap'] / 2
    posts = []
    for (x, y), (nx, ny) in ring:
        gx, gy = x + nx * spec['capWidth'], y + ny * spec['capWidth']
        crest = max(level + spec['freeboard'], ground(gx, gy) + 0.08)
        px, py = x + nx * spec['capWidth'] / 2, y + ny * spec['capWidth'] / 2
        # The cap is the widest part of a post, so the deck is tested under its
        # centre and its four corners.
        reach = cap / math.hypot(nx, ny)
        footprint = [(px, py)] + [
            (px + (sx * nx - sy * ny) * reach, py + (sx * ny + sy * nx) * reach)
            for sx in (-1, 1)
            for sy in (-1, 1)
        ]
        if not any(_under_deck(decks(qx, qy), crest) for qx, qy in footprint):
            posts.append((px, py, crest))

    platform, edge = split_posts(posts, config['platform'])
    stride = max(1, round(config['lamps']['spacing'] / config['balustrade']['spacing']))
    lit = [
        (lx, ly, foot(lx, ly))
        for lx, ly in lamp_sites(
            ring, spec['capWidth'], config['lamps']['offset'], stride
        )
        if _distance_to(promenade['vertices'], lx, ly) <= config['lamps']['reach']
    ]
    lit = [(x, y, z) for x, y, z in lit if not _under_deck(decks(x, y), z)]
    mesh = Mesh()
    mesh.add_part('01_驳岸与压顶', revetment(rows, stone))
    mesh.add_part(
        '02_岸顶草带',
        verge(rows, config['shoreBand']['verge'], ground, blocked, C['grass']),
    )
    mesh.add_part('03_石栏杆', balustrade(edge, config['balustrade'], stone))
    mesh.add_part(
        '04_石墩与铁链', bollards(platform, config['bollards'], stone, C['dark'])
    )
    mesh.add_part('05_庭院灯', lamps(lit, config['lamps'], C['metal'], C['white']))
    for index, item in enumerate(config['canopies']):
        x, y = item['xy']
        mesh.add_part(
            f'0{6 + index}_膜结构',
            canopy(
                x,
                y,
                ground(x, y),
                item['radius'],
                item['height'],
                C['white'],
                C['metal'],
            ),
        )
    base[NODE] = mesh
