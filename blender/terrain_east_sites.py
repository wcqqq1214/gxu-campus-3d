"""Final soil contacts at the east-campus lake, track, streets and buildings."""

import json
import math
from collections import defaultdict
from functools import lru_cache
from itertools import groupby
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

import biyun_verge
from geometry import Mesh
from lakes_east import LANDING, LVRONG, _plane
from refine_roads_west import _source_uv
from shore_geometry import bounds, overlaps
from site_geometry import inside, mesh_triangles, polygon_distance, ring_distance
from terrain_elevation import make_elevation
from terrain_patch import clone_unselected_faces, smooth

DATA = Path(__file__).resolve().parents[1] / 'public/data'

# The editable wall meshes end at either the finished floor or a 0.50 m plinth.
# Retain the exposed plinth wherever it already closes the grade.
FLOOR_WALLS = {
    'way/759191479',
    'way/759191480',
    'way/759191481',
    'way/759191482',
    'way/759191492',
    'way/1076517227',
    'east-campus/graduate-residence-1',
    'east-north/old-high-mid-s-east',
    'east-north/old-high-6',
    'east-north/old-high-9',
    'east-north/faculty-3a',
    'east-north/faculty-5',
}
PLINTH_WALLS = {
    'way/759096577',
    'way/822812186',
    'way/1501460942',
    'relation/20510973',
    'way/1076517222',
    'way/1076517223',
    'way/1076517224',
    'way/1076517225',
    'way/760176670',
    'relation/11971048',
    'way/760180267',
    'way/760180262',
}

# Each box encloses a measured ground contact; shoulders fade at its ends.
# Under the ordinary streets keep the original 0.40 m drape where it fits.
TRACK_LANE = (619, 6, 641, 211)
BIYUN_ROAD = (149, -8, 261, 61)
BIYUN_PINCH = (169, 33, 191.5, 45)
STREETS = (
    ('roads', (516, -536, 542, -500), 0.35),
    ('roads', (558, -490, 573, -466), 0.35),
    ('roads', (338, -230, 357, -207), 0.35),
    ('roads', TRACK_LANE, 0.15),
    ('site-road-north-housing', (429, 695, 532, 739), 0.15),
    ('site-animal-south-front-connection', (289, -286, 320, -247), 0.12),
    ('site-arts-west-canopy-connection', (332, -168, 363, -91), 0.12),
)


def expand(box, margin):
    return tuple(v + (-margin if i < 2 else margin) for i, v in enumerate(box))


def bins(box):
    for i in range(math.floor(box[0] / 32), math.floor(box[2] / 32) + 1):
        for j in range(math.floor(box[1] / 32), math.floor(box[3] / 32) + 1):
            yield i, j


class Pavement:
    """XY distance to a finish and elevation on its nearest upward triangle."""

    def __init__(self, mesh):
        self.tris = []
        for ids, _ in mesh_triangles(mesh):
            pts = [mesh.v[i] for i in ids]
            a, b, c = pts
            area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if area > 1e-8:
                self.tris.append(pts)
        faces = [(i, i + 1, i + 2) for i in range(0, 3 * len(self.tris), 3)]
        verts = [p for tri in self.tris for p in tri]
        self.tree = BVHTree.FromPolygons(verts, faces, all_triangles=True)
        self.plan = BVHTree.FromPolygons(
            [(x, y, 0) for x, y, _ in verts], faces, all_triangles=True
        )

    @lru_cache(32768)
    def contact(self, x, y):
        xy, _, index, distance = self.plan.find_nearest((x, y, 0), 6)
        if xy is None:
            return 6.0, 0.0
        p = self.tree.ray_cast((xy.x, xy.y, 100), (0, 0, -1))[0]
        return distance, p.z if p is not None else _plane(xy, self.tris[index])


def wall_profile(building, datum):
    low = datum + (0.018 if building['id'] in FLOOR_WALLS else -0.38)
    high = max(low, datum - 0.04)
    polygons = building['polygons']

    def height(x, y, old):
        distance = min(polygon_distance((x, y), poly) for poly in polygons)
        return distance, min(high, max(low, old))

    return height


def lake_profile(surface):
    ring, level = surface['vertices'], surface['waterLevel']

    @lru_cache(32768)
    def section(x, y):
        p = (x, y)
        distance = min(ring_distance(p, ring), ring_distance(p, LANDING))
        wet = inside(p, ring) and not inside(p, LANDING)
        return wet, distance

    def height(x, y, old):
        wet, d = section(x, y)
        if inside((x, y), LANDING):
            # The existing platform and access deck have their own freeboard.
            return old
        if wet:
            # Ease into the existing bed; dig out the southern shoal deeper inland.
            bank = level - 0.045 - 0.20 * min(d, 4)
            return min(old, bank) + max(0, bank - old) * smooth(1 - d / 5)
        bank = level - 0.045 + 0.23 * min(d, 4)
        return old + (bank - old) * smooth(1 - d / 8)

    return height


def _trim_biyun_verge(mesh, grass):
    ids = [i for i, mat in enumerate(mesh.m) if mat == grass and len(mesh.f[i]) == 3]
    triangles = np.asarray([[mesh.v[j] for j in mesh.f[i]] for i in ids]).reshape(
        -1, 3, 3
    )
    keep = biyun_verge.keep_graded(triangles)
    removed = {i for i, retain in zip(ids, keep) if not retain}
    result = clone_unselected_faces(mesh, removed)
    for i, face in enumerate(result.f):
        if result.m[i] != grass or len(face) != 3:
            continue
        for j, k in enumerate(face):
            x, y, z = mesh.v[k]
            point = biyun_verge.WEST_RIM.get((round(x * 1000), round(y * 1000)))
            if point is not None:
                result.v[k] = (*point, z)
                uv = list(result.face_uvs[i])
                uv[j] = (point[0] / 4, point[1] / 4)
                result.face_uvs[i] = uv
    return result


def apply(base, colors):
    terrain = base['terrain']
    if getattr(terrain, 'east_sites_graded', False):
        return
    regions = []
    index = defaultdict(list)

    def add(box, step, profile):
        number = len(regions)
        regions.append((box, step, profile))
        for cell in bins(box):
            index[cell].append(number)

    floor_rings = []
    elevation = make_elevation(json.loads((DATA / 'terrain.json').read_text()))
    for b in json.loads((DATA / 'buildings.json').read_text()):
        if b['id'] in FLOOR_WALLS | PLINTH_WALLS:
            datum = elevation(
                *b.get('form', {}).get('stairTower', {}).get('hostCenter', b['center'])
            )
            if b['id'] == 'way/1076517227':
                # The actual lowest stair and planter faces extend beyond the
                # mapped international-residence podium at its two entrances.
                ox, oy = b['architecture']['origin']
                c, s = (
                    math.cos(b['architecture']['angle']),
                    math.sin(b['architecture']['angle']),
                )
                for x0, y0, x1, y1 in [
                    (-2.5, -30.8, 16.5, -24.7),
                    (-36.33, 4.5, -31.7, 12.3),
                ]:
                    b['polygons'].append(
                        [
                            [
                                (ox + c * x - s * y, oy + s * x + c * y)
                                for x, y in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
                            ]
                        ]
                    )
            rings = [r for poly in b['polygons'] for r in poly]
            floor_rings.extend(rings)
            add(
                expand(bounds([p for r in rings for p in r]), 10),
                3.0,
                wall_profile(b, datum),
            )
    wall_count = len(regions)

    lake = next(
        s for s in json.loads((DATA / 'surfaces.json').read_text()) if s['id'] == LVRONG
    )
    add(expand(bounds(lake['vertices']), 8), 1.25, lake_profile(lake))

    rim_data = json.loads(
        Path(__file__).with_name('terrain_east_track_rim.json').read_text()
    )
    rim = rim_data['rings'][1]

    def track(x, y, old):
        # refine_terrain_east already inserted this exact breakline.
        if inside((x, y), rim):
            return max(old, rim_data['rimZ'] - 0.025)
        return old

    add(bounds(rim), math.inf, track)

    road_cells = set(index)
    for box in [BIYUN_ROAD, *(b for _, b, _ in STREETS)]:
        road_cells.update(bins(box))
    ordinary = Mesh()
    materials = {colors[m] for m in ('road', 'asphalt', 'path', 'pavingRed', 'curb')}
    for face, mat in zip(base['roads'].f, base['roads'].m):
        if mat in materials:
            pts = [base['roads'].v[k] for k in face]
            if any(cell in road_cells for cell in bins(bounds(pts))):
                ordinary.face(pts, mat)
    street = Pavement(ordinary)
    controls = defaultdict(set)
    # Resolve the strip between the nearest paved edge and an actual closed
    # wall. Both edges have fixed grades, sometimes less than a metre apart.
    for ring in floor_rings:
        for a, b in zip(ring, ring[1:] + ring[:1]):
            n = max(1, math.ceil(math.dist(a, b) / 1.2))
            for i in range(n):
                x, y = (u + (v - u) * i / n for u, v in zip(a, b))
                near, _, _, d = street.plan.find_nearest((x, y, 0), 5)
                if near is not None:
                    for q in [(x, y), (near.x, near.y)]:
                        controls[math.floor(q[0] / 8), math.floor(q[1] / 8)].add(q)

    bank = next(
        b
        for b in json.loads((DATA / 'basketball.json').read_text())['banks']
        if b['id'] == 'basketball-bank-east'
    )
    for name, box, clearance in STREETS:
        surface = street if name == 'roads' else Pavement(base[name])
        is_track_lane = box == TRACK_LANE

        def bed(
            x,
            y,
            old,
            surface=surface,
            box=box,
            clearance=clearance,
            track_lane=is_track_lane,
        ):
            distance, top = surface.contact(x, y)
            edge = min(x - box[0], y - box[1], box[2] - x, box[3] - y)
            w = smooth(edge / 3) * smooth(1 - distance / 3)
            if track_lane and w:
                # The higher basketball apron has a short vertical fascia; keep
                # soil at its foot and run the intervening bank to the lower lane.
                apron = polygon_distance((x, y), [bank['ground']])
                w *= min(1, apron / max(0.01, distance + apron))
            return old + w * (top - clearance - old)

        add(box, 0.40 if is_track_lane else 1.5, bed)

    shore = next(
        s['vertices']
        for s in json.loads((DATA / 'surfaces.json').read_text())
        if s['id'] == 'way/760093710'
    )
    walk = Pavement(base['site-mainwalk-0-0'])

    def lakeside_road(x, y, z):
        x0, y0, x1, y1 = BIYUN_ROAD
        edge = min(x - x0, y - y0, x1 - x, y1 - y)
        if edge <= 0 or inside((x, y), shore):
            return z
        # Use the higher walking surface when a kerb meets the carriageway.
        d, top = min(
            (walk.contact(x, y), street.contact(x, y)),
            key=lambda item: (item[0], -item[1]),
        )
        if d >= 3 or z <= top - 0.16:
            return z
        bank = smooth(ring_distance((x, y), shore) / 0.28)
        w = smooth(edge / 3) * smooth((3 - d) / 2.4) * bank
        return z + w * (top - 0.16 - z)

    add(BIYUN_ROAD, 0.65, lakeside_road)

    @lru_cache(65536)
    def grade(x, y, z):
        old = z
        walls = []
        for i in index.get((math.floor(x / 32), math.floor(y / 32)), ()):
            (x0, y0, x1, y1), _, rule = regions[i]
            if not (x0 <= x <= x1 and y0 <= y <= y1):
                continue
            if i < wall_count:
                d, target = rule(x, y, old)
                if d < 10:
                    walls.append((d, target))
            else:
                z = rule(x, y, z)
        if walls:
            # A nearby higher dormitory must not grade through its neighbour.
            # A wall has full weight at its own footprint and fades into the verge.
            weights = [smooth(1 - d / 10) / max(0.05, d) ** 2 for d, _ in walls]
            target = sum(w * t for w, (_, t) in zip(weights, walls)) / sum(weights)
            w = smooth((10 - min(d for d, _ in walls)) / 8)
            road_distance, _ = street.contact(x, y)
            wall_distance = min(d for d, _ in walls)
            road_run = max(0, road_distance - 0.08)
            ratio = road_run / max(0.001, road_run + wall_distance)
            w *= ratio + (1 - ratio) * smooth((road_distance - 3) / 2)
            z += w * (target - z)
        if z != old and not walls:
            distance, top = street.contact(x, y)
            if distance < 3:
                # Preserve the wearing course and its original bed during both
                # cut and fill. Away from its edge, allow the formation to slope.
                slope = max(0, distance - 0.45) * 0.95
                low = min(old, top - 0.40) - slope
                high = max(old, top - 0.09) + slope
                fitted = min(high, max(low, z))
                z += smooth((3 - distance) / 1.5) * (fitted - z)
        return z

    base['terrain'] = refit(terrain, colors['grass'], regions, index, grade, controls)
    base['terrain'].east_sites_graded = True
    verge = refit(
        base['site-biyun-lake'],
        colors['grass'],
        [(BIYUN_ROAD, 0.65, lakeside_road)],
        {k: [0] for k in bins(BIYUN_ROAD)},
        lakeside_road,
    )
    base['site-biyun-lake'] = _trim_biyun_verge(verge, colors['grass'])

    # The main walk almost touches the back of the granite coping at the
    # north-west bend. Extend the buried foot of the existing rear closure
    # wherever the road cut exposes it; keep the coping and lake face intact.
    stones = base['site-biyun-lake']
    granite = colors['biyunLakeGranite']
    for face, material in zip(stones.f, stones.m):
        if material != granite:
            continue
        pts = [stones.v[j] for j in face]
        x0, y0, x1, y1 = bounds(pts)
        if not overlaps((x0, y0, x1, y1), BIYUN_ROAD):
            continue
        for j, p in zip(face, pts):
            x, y, z = p
            if (
                any(
                    abs(q[0] - x) < 1e-5 and abs(q[1] - y) < 1e-5 and q[2] > z + 0.2
                    for q in pts
                )
                and ring_distance((x, y), shore) > 0.18
            ):
                h = lakeside_road(x, y, z)
                if h < z:
                    stones.v[j] = (x, y, h - 0.15)


def fitted_triangles(corners, edges, probes):
    """Keep only the stations needed for a one-centimetre piecewise planar fit."""
    points = corners + edges
    x0, y0 = corners[0][:2]
    while True:
        if len(points) == 3:
            triangles = [(0, 1, 2)]
        else:
            _, _, faces, sources, _, _ = delaunay_2d_cdt(
                [Vector((x - x0, y - y0)) for x, y, _ in points], [], [], 0, 1e-7, True
            )
            triangles = [tuple(sources[j][0] for j in face) for face in faces]
        if not probes:
            return points, triangles
        current = BVHTree.FromPolygons(points, triangles, all_triangles=True)
        worst = {}
        for i, q in enumerate(probes):
            p, _, face, _ = current.ray_cast((q[0], q[1], 100), (0, 0, -1))
            if p is not None:
                error = abs(p.z - q[2])
                if error > 0.01 and (face not in worst or error > worst[face][0]):
                    worst[face] = (error, i)
        if not worst:
            return points, triangles
        chosen = {i for _, i in worst.values()}
        points.extend(probes[i] for i in sorted(chosen))
        probes = [p for i, p in enumerate(probes) if i not in chosen]


def refit(mesh, material, regions, index, grade, controls=None):
    def stations(bb):
        if controls:
            for i in range(math.floor(bb[0] / 8), math.floor(bb[2] / 8) + 1):
                for j in range(math.floor(bb[1] / 8), math.floor(bb[3] / 8) + 1):
                    for p in controls.get((i, j), ()):
                        if bb[0] <= p[0] <= bb[2] and bb[1] <= p[1] <= bb[3]:
                            yield p

    local, originals, steps = Mesh(), [], []
    for i, (face, mat) in enumerate(zip(mesh.f, mesh.m)):
        if mat != material:
            continue
        pts = [mesh.v[j] for j in face]
        bb = bounds(pts)
        sizes = [
            regions[k][1]
            for cell in bins(bb)
            for k in index.get(cell, ())
            if overlaps(bb, regions[k][0])
        ]
        if sizes:
            local.face(pts, mat, _source_uv(mesh, i, pts, True))
            originals.append(i)
            steps.append(
                min([*sizes, 0.25]) if overlaps(bb, BIYUN_PINCH) else min(sizes)
            )

    def at(p):
        return (p[0], p[1], grade(*p[:3]))

    @lru_cache(maxsize=65536)
    def edge_points(a, b):
        # The same source edge receives identical stations from either face.
        bb = bounds([a, b])
        sizes = [
            regions[k][1]
            for cell in bins(bb)
            for k in index.get(cell, ())
            if overlaps(bb, regions[k][0])
        ]
        pitch = min(sizes, default=math.inf)
        if sizes and overlaps(bb, BIYUN_PINCH):
            pitch = min(pitch, 0.25)
        if next(stations(expand(bb, 0.35)), None) is not None:
            pitch = min(pitch, 0.6)
        n = math.ceil(math.dist(a[:2], b[:2]) / pitch)
        if n <= 1:
            return []
        sample = [
            at(tuple(u + (v - u) * i / n for u, v in zip(a, b))) for i in range(n + 1)
        ]

        def bends(i, j):
            if j - i < 2:
                return []
            err, k = max(
                (
                    abs(
                        sample[t][2]
                        - (
                            sample[i][2]
                            + (sample[j][2] - sample[i][2]) * (t - i) / (j - i)
                        )
                    ),
                    t,
                )
                for t in range(i + 1, j)
            )
            if err < 0.008:
                return []
            return bends(i, k) + [sample[k]] + bends(k, j)

        return bends(0, n)

    patch = Mesh()
    changed = set()
    for fi, group in groupby(mesh_triangles(local), key=lambda row: row[1]):
        dst = Mesh()
        modified = False
        for ids, _ in group:
            pts = [tuple(local.v[j]) for j in ids]
            uvs = [local.face_uvs[fi][local.f[fi].index(j)] for j in ids]
            corners = list(map(at, pts))
            a, b, c = pts
            det = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            extra, probes = [], []
            pitch = steps[fi]
            if abs(det) > 1e-8 and math.isfinite(pitch):
                for a, b in zip(pts, pts[1:] + pts[:1]):
                    if math.dist(a[:2], b[:2]) > min(0.6, pitch):
                        extra.extend(edge_points(*sorted((a, b))))
                x0, y0, x1, y1 = bounds(pts)
                if x1 - x0 > pitch and y1 - y0 > pitch:
                    # Insert interior stations only where the original graded
                    # triangle cannot represent a bend. Include the whole local
                    # lattice once it needs a fit, to locate the end of the slope.
                    for ix in range(math.ceil(x0 / pitch), math.ceil(x1 / pitch)):
                        for iy in range(math.ceil(y0 / pitch), math.ceil(y1 / pitch)):
                            xy = (ix * pitch, iy * pitch)
                            if inside(xy, pts) and ring_distance(xy, pts) > 1e-5:
                                probes.append(at((*xy, _plane(xy, pts))))
                for xy in stations(bounds(pts)):
                    if inside(xy, pts) and ring_distance(xy, pts) > 1e-5:
                        probes.append(at((*xy, _plane(xy, pts))))
            if not extra and not probes:
                modified |= any(abs(p[2] - q[2]) > 1e-7 for p, q in zip(pts, corners))
                dst.face(corners, material, uvs)
                continue
            points, tris = fitted_triangles(corners, extra, probes)
            if len(points) == 3:
                modified |= any(abs(p[2] - q[2]) > 1e-7 for p, q in zip(pts, corners))
                dst.face(corners, material, uvs)
                continue
            modified = True
            planes = [[(p[0], p[1], uv[k]) for p, uv in zip(pts, uvs)] for k in (0, 1)]
            for t in tris:
                verts = [points[j] for j in (t if det > 0 else t[::-1])]
                dst.face(
                    verts,
                    material,
                    [tuple(_plane(p, plane) for plane in planes) for p in verts],
                )
        if modified:
            changed.add(originals[fi])
            patch.extend(dst)
    result = clone_unselected_faces(mesh, changed)
    # Across separate source faces a grade station is one world-space vertex.
    # UVs stay per loop, including coincident corners with different textures.
    vertices = {tuple(mesh.v[j]): j for fi in changed for j in mesh.f[fi]}
    offset = len(result.f)
    for face in patch.f:
        indices = []
        for j in face:
            p = tuple(patch.v[j])
            k = vertices.get(p)
            if k is None:
                k = vertices[p] = len(result.v)
                result.v.append(p)
            indices.append(k)
        result.f.append(tuple(indices))
    result.m.extend(patch.m)
    result.face_uvs.update((offset + fi, uv) for fi, uv in patch.face_uvs.items())
    print(
        'East site contacts:',
        len(changed),
        'source faces graded,',
        len(patch.f) - len(changed),
        'net additional faces',
        flush=True,
    )
    return result
