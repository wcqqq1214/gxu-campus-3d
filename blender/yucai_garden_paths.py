"""Sculpture-garden walks: drop the unmapped OSM stub and rebuild the two real
garden paths as granite slabs set in grass.

The 2024-11-30 ortho shows both paths as light bands about 1.5 m wide and no
surface at all on way/842774983; campus photos show rectangular slabs with
grass joints. The OSM road surfaces of the rebuilt paths are skipped in
build_campus so nothing is left underneath the slabs.
"""

import json
import math
from pathlib import Path

from geometry import Mesh, tile_material

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'data/yucai-garden-paths.json'
NODE = 'site-yucai-stone-paths'
ORIGIN = (108.2882, 22.84715)
METRES_PER_DEGREE = 111320
SLAB = 0.9
JOINT = 0.05
# The lawn is draped at 0.26 m and the terrain grid is coarse, so the slab tops
# need enough clearance to stay above the interpolated lawn everywhere.
LIFT = 0.36
# The two walks cross, so the later one is laid a little higher to keep the
# junction free of coplanar flicker.
CROSSING_LIFT = 0.02
# Green surfaces are draped on triangles up to 28 m long, which lifts them above
# the slabs wherever the ground dips between their vertices. Triangles the walks
# cross are draped on this much finer grid instead.
WALK_STEP = 2.0


def load_config():
    data = json.loads(CONFIG.read_text())
    if data['version'] != 1:
        raise ValueError('Unsupported garden path configuration version')
    return data


def replaced_surface_ids():
    """OSM road surfaces that must not reach the base mesh."""
    config = load_config()
    return {item['id'] for item in config['removed']} | {
        item['id'] for item in config['stonePaths']
    }


def walks():
    """The configured walks as (axis, width) pairs."""
    config = load_config()
    axes = way_axes({item['id'] for item in config['stonePaths']})
    return [(axes[item['id']], item['width']) for item in config['stonePaths']]


def _side(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def _crosses(a, b, c, d):
    return _side(a, b, c) * _side(a, b, d) < 0 and _side(c, d, a) * _side(c, d, b) < 0


def _inside(p, triangle):
    sides = [_side(triangle[i - 1], triangle[i], p) for i in range(3)]
    return all(s >= 0 for s in sides) or all(s <= 0 for s in sides)


def _distance(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(
        0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy))
    )
    return math.dist(p, (a[0] + t * dx, a[1] + t * dy))


def _reaches(a, b, triangle, half):
    edges = [(triangle[i], triangle[i - 1]) for i in range(3)]
    if any(_crosses(a, b, *edge) for edge in edges):
        return True
    if any(_inside(p, triangle) for p in (a, b)):
        return True
    return (
        min(
            [_distance(v, a, b) for v in triangle]
            + [_distance(p, *edge) for edge in edges for p in (a, b)]
        )
        <= half
    )


def crosses_walk(points, walks):
    """True when a draped triangle reaches into a walk's band."""
    return any(
        _reaches(a, b, points, width / 2)
        for axis, width in walks
        for a, b in zip(axis, axis[1:])
    )


def way_axes(ids):
    geo = json.loads((ROOT / 'public/data/geography.geojson').read_text())
    mx = METRES_PER_DEGREE * math.cos(math.radians(ORIGIN[1]))
    axes = {}
    for feature in geo['features']:
        if feature['id'] in ids and feature['geometry']['type'] == 'LineString':
            axes[feature['id']] = [
                ((lon - ORIGIN[0]) * mx, (lat - ORIGIN[1]) * METRES_PER_DEGREE)
                for lon, lat in feature['geometry']['coordinates']
            ]
    missing = ids - set(axes)
    if missing:
        raise ValueError(f'Missing garden path axes: {sorted(missing)}')
    return axes


def unit(dx, dy):
    length = math.hypot(dx, dy)
    return dx / length, dy / length


def corridor(axis, width):
    """Left and right edges of the walk, mitred at every bend."""
    half = width / 2
    left, right = [], []
    for i, (x, y) in enumerate(axis):
        if i == 0:
            dx, dy = unit(axis[1][0] - x, axis[1][1] - y)
            nx, ny, reach = -dy, dx, 1.0
        elif i == len(axis) - 1:
            dx, dy = unit(x - axis[i - 1][0], y - axis[i - 1][1])
            nx, ny, reach = -dy, dx, 1.0
        else:
            ax, ay = unit(x - axis[i - 1][0], y - axis[i - 1][1])
            bx, by = unit(axis[i + 1][0] - x, axis[i + 1][1] - y)
            nx, ny = unit(-ay - by, ax + bx)
            reach = 1.0 / (nx * -ay + ny * ax)
        left.append((x + nx * half * reach, y + ny * half * reach))
        right.append((x - nx * half * reach, y - ny * half * reach))
    return left, right


def slab_walk(axis, width, elevation, finish, lift=LIFT):
    """Two slabs across the width, one course per 0.9 m, joints left open."""
    left, right = corridor(axis, width)
    mesh = Mesh()
    inset = JOINT / 2 / width
    for i in range(len(axis) - 1):
        length = math.dist(axis[i], axis[i + 1])
        if length < 1e-6:
            continue
        courses = max(1, round(length / SLAB))
        gap = JOINT / 2 / length
        for k in range(courses):
            t0 = k / courses + gap
            t1 = (k + 1) / courses - gap
            for side in range(2):
                u0 = side * 0.5 + inset
                u1 = (side + 1) * 0.5 - inset
                corners = []
                for t, u in ((t0, u0), (t1, u0), (t1, u1), (t0, u1)):
                    lx = left[i][0] + (left[i + 1][0] - left[i][0]) * t
                    ly = left[i][1] + (left[i + 1][1] - left[i][1]) * t
                    rx = right[i][0] + (right[i + 1][0] - right[i][0]) * t
                    ry = right[i][1] + (right[i + 1][1] - right[i][1]) * t
                    x = rx + (lx - rx) * u
                    y = ry + (ly - ry) * u
                    corners.append((x, y, elevation(x, y) + lift))
                mesh.face(corners, finish)
    return mesh


def add_yucai_garden_paths(base, C, elevation):
    if NODE in base:
        return
    config = load_config()
    if not config['stonePaths']:
        return
    tile_material(C, 'yucaiGardenSlab', 'stone.jpg', (0.70, 0.69, 0.65), roughness=0.86)
    axes = way_axes({item['id'] for item in config['stonePaths']})
    mesh = Mesh()
    for index, item in enumerate(config['stonePaths']):
        mesh.add_part(
            item['id'],
            slab_walk(
                axes[item['id']],
                item['width'],
                elevation,
                C['yucaiGardenSlab'],
                LIFT + index * CROSSING_LIFT,
            ),
        )
    base[NODE] = mesh
