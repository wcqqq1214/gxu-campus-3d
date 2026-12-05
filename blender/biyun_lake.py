"""Biyun Lake: water datum correction, stone revetment, balustrade, lamps and canopies.

The prepared water level sits about 1 m above the modelled lake bed and above the
lakeside promenade, so the lake read as a raised slab. Campus photos show the
promenade and the south platform standing clear of the water behind a granite
kerb with a stone balustrade, so the datum is lowered and the shore is given a
stone edge. The mapped shore runs through the carriageway at the south-east
junction and along the east shore road, so it is cut back to a corridor beside
the road. The south platform keeps its bollards and chains. The two white
canopies on the south point come from the 2024-11-30 ortho image.
"""

import json
import math
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

from geometry import Mesh, tile_material
from site_geometry import mesh_triangles

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'data/biyun-lake.json'
NODE = 'site-biyun-lake'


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


def _pierces(heights, bottom, top):
    """True where a part standing between two heights breaks through a deck.

    `heights` are the deck faces above the part's plan position: a kerb, a
    marking or a bollard standing higher must not hide the deck under it.
    """
    return any(bottom < z < top for z in heights)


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
    centre = tuple(platform['xy'])
    near = [p for p in posts if math.dist(p[:2], centre) <= platform['radius']]
    return near, [p for p in posts if math.dist(p[:2], centre) > platform['radius']]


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
    ground = _ground_reader(base['terrain'])
    paving = _ground_reader(base['roads'])
    # Where a bridge deck or its landing runs over the shore the balustrade and
    # the lamps stop at the deck instead of standing through it.
    decks = _deck_reader(
        *(mesh for key, mesh in base.items() if key.startswith('infra-lake-bridge-'))
    )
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
    top = config['balustrade']['height'] + config['balustrade']['capHeight']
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
        if not any(_pierces(decks(qx, qy), crest, crest + top) for qx, qy in footprint):
            posts.append((px, py, crest))

    platform, edge = split_posts(posts, config['platform'])
    stride = max(1, round(config['lamps']['spacing'] / config['balustrade']['spacing']))
    lit = [
        (lx, ly, max(ground(lx, ly), paving(lx, ly)))
        for lx, ly in lamp_sites(
            ring, spec['capWidth'], config['lamps']['offset'], stride
        )
        if _distance_to(promenade['vertices'], lx, ly) <= config['lamps']['reach']
    ]
    lit = [
        (x, y, z)
        for x, y, z in lit
        if not _pierces(decks(x, y), z, z + config['lamps']['height'] + 0.42)
    ]
    mesh = Mesh()
    mesh.add_part('01_驳岸与压顶', revetment(rows, stone))
    mesh.add_part('02_石栏杆', balustrade(edge, config['balustrade'], stone))
    mesh.add_part(
        '03_石墩与铁链', bollards(platform, config['bollards'], stone, C['dark'])
    )
    mesh.add_part('04_庭院灯', lamps(lit, config['lamps'], C['metal'], C['white']))
    for index, item in enumerate(config['canopies']):
        x, y = item['xy']
        mesh.add_part(
            f'0{5 + index}_膜结构',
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
