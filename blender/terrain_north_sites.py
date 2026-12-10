"""Seat the north teaching terraces and the Daoxiang farm lanes on the final ground."""

import json
import math
from collections import defaultdict
from functools import lru_cache
from itertools import groupby
from operator import itemgetter
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

from biyun_lake import _splice
from geometry import Mesh
from refine_roads_west import _source_uv
from refine_terrain_north import RING as TRACK_SITE
from shore_geometry import bounds, overlaps
from site_geometry import inside, mesh_triangles, ring_distance, split_convex
from terrain_patch import append_patch_triangles, smooth
from west22_ground import split

DATA = Path(__file__).resolve().parents[1] / 'public/data'

# Road formation levels, in campus metres. The endpoints follow the adjoining
# carriageways. The low point of the west lane stays above Daoxiang's -8.59 m pool.
# The split at the northern tunnel mouth keeps its ramps and overhead road intact.
LANES = [
    [
        (-561, 976, -3.48),
        (-585, 974, -3.15),
        (-599, 961, -1.85),
        (-608, 925, 0.95),
        (-632, 919, 2.30),
    ],
    [
        (-749, 902.4, 1.84),
        (-766.1, 900, 1.03),
        (-772, 897, 0.68),
        (-779, 885, 0.26),
        (-780, 877, -0.1),
        (-774, 833, -2.25),
        (-768.3, 791.3, -5.16),
        (-769, 783, -5.52),
        (-778, 776, -5.86),
        (-801, 761.5, -5.75),
        (-818.2, 750.7, -5.12),
        (-827, 742.7, -4.48),
        (-838.4, 727.3, -3.60),
        (-848, 717.5, -3.13),
        (-855, 715, -2.96),
        (-864.5, 714.1, -2.96),
        (-871.6, 716.3, -2.96),
        (-876.3, 722.6, -2.96),
        (-878, 732, -2.96),
        (-879, 772.7, -2.96),
        (-878, 779, -2.96),
        (-859.8, 783.1, -2.96),
        (-855.4, 779.8, -2.96),
        (-854.3, 714.9, -2.96),
    ],
    [
        (-204.2, 993.8, -1.33),
        (-195.7, 968.8, -1.48),
        (-192.7, 947.3, -2.25),
        (-186.6, 906.3, -4.63),
        (-181.8, 871.8, -6.08),
        (-177.7, 839.7, -6.12),
        (-139.9, 789.7, -2.91),
        (-116.5, 754, -0.6),
        (-101.5, 731.5, -0.31),
    ],
    [
        (-292, 526, -2.23),
        (-286, 533.4, -1.99),
        (-255.9, 544.4, -0.65),
        (-234.4, 552.6, 0.05),
        (-215, 552.6, 0.20),
    ],
    [
        (-255.9, 544.4, -0.65),
        (-287, 634.4, -1.20),
        (-296.5, 662.6, -2.20),
        (-324.5, 679.6, -4.02),
    ],
    [
        (-463.1, 1231.0, -4.66),
        (-373, 1220.6, -3.69),
        (-342, 1217, -3.43),
        (-295, 1211.5, -3.14),
        (-251, 1206.5, -2.45),
        (-235, 1204.6, -1.84),
    ],
    [
        (-201, 1200.6, -1.37),
        (-186, 1199, -2.05),
        (-156, 1195.5, -3.55),
        (-112, 1190.4, -4.10),
        (-60, 1184.3, -3.96),
        (26.3, 1174.3, -3.75),
        (86, 1167.4, -1.82),
        (114.4, 1164.1, -1.56),
        (161.5, 1165.8, -0.82),
        (168.6, 1168.5, -0.65),
        (173, 1173.8, -0.60),
        (175, 1182.3, -0.60),
        (178.3, 1226.3, -0.63),
    ],
]


def segment(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy), t


def cells(box, size=24):
    for i in range(math.floor(box[0] / size), math.floor(box[2] / size) + 1):
        for j in range(math.floor(box[1] / size), math.floor(box[3] / size) + 1):
            yield i, j


def local_ground(mesh, box):
    local = Mesh()
    for face in mesh.f:
        pts = [mesh.v[k] for k in face]
        if overlaps(bounds(pts), box):
            local.face(pts, 0)
    return local


class SiteGrades:
    def __init__(self):
        self.near = defaultdict(list)
        self.shore_edges = defaultdict(list)
        buildings = json.loads((DATA / 'buildings.json').read_text())
        campus = json.loads((DATA / 'north-campus.json').read_text())
        for b in buildings:
            if (
                b.get('customModel') != 'north-campus'
                and b.get('landmark') != 'veterinary-hospital'
            ):
                continue
            ring = b['polygons'][0][0][:-1]
            rings = [ring]
            if b['id'] == 'north-campus/library':
                rings.extend(p[:-1] for p in campus['buildingSiteFootprints'])
            if b.get('landmark') == 'veterinary-hospital':
                # First tread of the street-facing stairs, beyond the mapped shell.
                rings.append(
                    [(-879.0, 740.0), (-878.8, 729.4), (-873.6, 729.5), (-873.8, 740.1)]
                )
            for p in rings:
                self.add('pad', p, b['elevation'], 18)
        for lane in LANES:
            for a, b in zip(lane, lane[1:]):
                self.add('lane', (a, b), None, 19)
        surfaces = json.loads((DATA / 'surfaces.json').read_text())
        # The west and east field ponds and the southernmost fishpond had
        # open lips 6–11 m above the bed left by Daoxiang's original DEM cut.
        fitted = {
            'relation/12867147',
            'way/956330008',
            'way/956330010',
            'way/956330011',
        }
        self.water = {}
        for lake in surfaces:
            if lake['id'] not in fitted:
                continue
            vertices = lake['vertices']
            indices = lake['triangles']
            triangles = [indices[i : i + 3] for i in range(0, len(indices), 3)]
            level = lake['waterLevel']
            self.water[level] = BVHTree.FromPolygons(
                [(x, y, 0) for x, y in vertices], triangles, all_triangles=True
            )
            # Triangle boundary includes the island and follows concave bays.
            edges = set()
            for face in triangles:
                for i, j in zip(face, face[1:] + face[:1]):
                    edge = tuple(sorted((i, j)))
                    if edge in edges:
                        edges.remove(edge)
                    else:
                        edges.add(edge)
            for i, j in sorted(edges):
                a, b = vertices[i], vertices[j]
                self.add('shore', (a, b), level, 21)
                for key in cells(bounds([a, b])):
                    self.shore_edges[key].append((a, b))
        self.tunnel = campus['underpass']['axis']
        # Keep the constructed stone crowns and smaller, higher ponds in place.
        self.ponds = [
            s['vertices']
            for s in surfaces
            if s['kind'] == 'water'
            and s['id'].startswith('way/956330')
            and s['id'] not in fitted
            and s['vertices']
        ]
        self.ponds.append(
            json.loads(Path(__file__).with_name('lakes_north_ground.json').read_text())[
                'pond'
            ]['vertices']
        )
        self.pond_bounds = [bounds(ring) for ring in self.ponds]
        self.controls = lru_cache(maxsize=131072)(self.controls)

    def add(self, kind, pts, level, margin):
        x0, y0, x1, y1 = bounds(pts)
        for key in cells((x0 - margin, y0 - margin, x1 + margin, y1 + margin)):
            self.near[key].append((kind, pts, level))

    def controls(self, x, y, ground):
        """Return local formation elevation and its blend into unmodified grade."""
        pt = (x, y)
        sites = self.near.get((math.floor(x / 24), math.floor(y / 24)), ())
        pads = []
        lane = (1e6, 0)
        shores = {}
        for kind, pts, z in sites:
            if kind == 'pad':
                distance = 0 if inside(pt, pts) else ring_distance(pt, pts)
                if distance < 18:
                    pads.append((distance, z))
            else:
                a, b = pts
                distance, t = segment(x, y, a, b)
                if kind == 'lane' and distance < lane[0]:
                    lane = distance, a[2] + t * (b[2] - a[2])
                elif kind == 'shore' and distance < 21:
                    shores[z] = min(shores.get(z, 21), distance)
        w = 0
        target = 0
        d, lane_z = lane
        if d < 19:
            w = smooth((19 - d) / 14)
            target = lane_z
        if pads:
            # Connected wings have different ground floors. The lower floor
            # sets the common gable grade; the higher wing gets a short plinth.
            nearest = min(d for d, z in pads)
            datum = sum(z / (1 + d) ** 2 for d, z in pads) / sum(
                1 / (1 + d) ** 2 for d, z in pads
            )
            pad_z = 0.015 + min(datum, min(z + max(0, d - 2.4) * 0.20 for d, z in pads))
            weight = smooth((18 - nearest) / 15.6)
            lane_weight = 1 - (1 - smooth((d - 3) / 5)) * smooth((nearest - 1.5) / 3)
            pad_weight = weight * lane_weight
            if w + pad_weight:
                target = (target * w * (1 - pad_weight) + pad_z * pad_weight) / (
                    w * (1 - pad_weight) + pad_weight
                )
                w = w * (1 - pad_weight) + pad_weight
        if shores and ground:
            sd = min(shores.values())
            wet_level = next(
                (
                    level
                    for level in shores
                    if self.water[level].ray_cast((x, y, 1), (0, 0, -1))[0] is not None
                ),
                None,
            )
            if wet_level is not None:
                bank = wet_level - 0.055 - 0.15 * min(7, shores[wet_level])
                sw = smooth((21 - shores[wet_level]) / 15)
            else:
                # Between two surveyed pools interpolate between their actual
                # lip elevations. Each keeps its own water level and outline.
                weights = {
                    z: smooth((21 - dist) / 15) / max(0.00001, dist)
                    for z, dist in shores.items()
                }
                bank = sum(
                    weight * (z - 0.055 + 0.24 * shores[z])
                    for z, weight in weights.items()
                ) / sum(weights.values())
                sw = smooth((21 - sd) / 15)
                for box, ring in zip(self.pond_bounds, self.ponds):
                    if overlaps(box, (x - 12, y - 12, x + 12, y + 12)):
                        if inside(pt, ring):
                            sw = 0
                            break
                        sw *= smooth(ring_distance(pt, ring) / max(0.001, min(12, sd)))
                old_d, old_z = self.carriageway(x, y)
                # A farm track outside the surveyed reprofiled runs remains
                # at its native height. Tie its soil shoulder back to that top.
                if old_d < 9 and w < 1:
                    rw = smooth((9 - old_d) / 7) * (1 - w)
                    target = (
                        (w * target + rw * (old_z - 0.16)) / (w + rw)
                        if w + rw
                        else target
                    )
                    w += rw
                if w:
                    free = min(max(0, old_d - 0.15), max(0, d - 3.4))
                    if pads:
                        free = min(free, max(0, nearest - 2))
                    sw *= 1 - smooth(sd / max(1.25, sd + free))
            combined = sw + w * (1 - sw)
            if combined:
                target = (bank * sw + target * w * (1 - sw)) / combined
            w = combined
        if ground and w and 930 < y < 990:
            # The farm drive grazes the raised northwest fishpond rim.
            for box, ring in zip(self.pond_bounds, self.ponds):
                if overlaps(box, (x - 4, y - 4, x + 4, y + 4)):
                    w *= 0 if inside(pt, ring) else smooth(ring_distance(pt, ring) / 4)
        if y > 1100 and w:
            td = min(
                segment(x, y, a, b)[0] for a, b in zip(self.tunnel, self.tunnel[1:])
            )
            w *= smooth((td - 13) / 12)
            if inside(pt, TRACK_SITE):
                w = 0
            else:
                w *= smooth(ring_distance(pt, TRACK_SITE) / 6)
        return w, target


def road_reference(mesh, material, grades):
    """Nearest old carriageway in plan, including the edge underneath a curb."""
    points = []
    faces = []
    heights = []
    for face, mat in zip(mesh.f, mesh.m):
        if mat not in material:
            continue
        p = [mesh.v[i] for i in face]
        if not any(cell in grades.near for cell in cells(bounds(p))):
            continue
        for i in range(1, len(p) - 1):
            a, b, c = p[0], p[i], p[i + 1]
            dx, dy = b[0] - a[0], b[1] - a[1]
            ex, ey = c[0] - a[0], c[1] - a[1]
            det = dx * ey - ex * dy
            if abs(det) < 1e-7:
                continue
            dz, ez = b[2] - a[2], c[2] - a[2]
            heights.append((a, (dz * ey - ez * dy) / det, (dx * ez - ex * dz) / det))
            k = len(points)
            faces.append((k, k + 1, k + 2))
            points.extend((x, y, 0) for x, y, z in (a, b, c))
    tree = BVHTree.FromPolygons(points, faces, all_triangles=True)

    def sample(x, y):
        hit, _, i, distance = tree.find_nearest((x, y, 0))
        a, dx, dy = heights[i]
        return distance, a[2] + (hit.x - a[0]) * dx + (hit.y - a[1]) * dy

    return sample


def mix(p, q, t=0.5):
    return tuple(a + t * (b - a) for a, b in zip(p, q))


def edge_breaks(rows):
    """Keep the fewest sampled edge stations needed by the local grade."""
    if len(rows) < 3:
        return []
    a, b = rows[0][2][2], rows[-1][2][2]
    error, i = max(
        (abs(row[2][2] - (a + (b - a) * j / (len(rows) - 1))), j)
        for j, row in enumerate(rows[1:-1], 1)
    )
    if error <= 0.010:
        return []
    return edge_breaks(rows[: i + 1]) + [rows[i]] + edge_breaks(rows[i:])


def fit_triangle(tri, place, patch, material, edge_step, grid_step):
    # Work in barycentric coordinates: a skinny terrain sliver and a vertical
    # curb face have the same well-conditioned parameter triangle.
    chart = ((0, 0), (1, 0), (0, 1))
    corners = [(uv, p, place(p)) for uv, p in zip(chart, tri)]
    boundary = []
    for i, (uv, p, v) in enumerate(corners):
        uv1, q, w = corners[(i + 1) % 3]
        count = max(1, math.ceil(math.dist(p[:2], q[:2]) / edge_step))
        between = []
        for j in range(1, count):
            t = j / count
            pt = mix(p, q, t)
            between.append((mix(uv, uv1, t), pt, place(pt)))
        boundary.extend([(uv, p, v), *edge_breaks([(uv, p, v), *between, (uv1, q, w)])])

    def sample(u, v):
        p = tuple(a + (b - a) * u + (c - a) * v for a, b, c in zip(*tri))
        return (u, v), p, place(p)

    interior = [sample(1 / 3, 1 / 3)]
    a, b, c = tri
    ux, uy = b[0] - a[0], b[1] - a[1]
    vx, vy = c[0] - a[0], c[1] - a[1]
    det = ux * vy - uy * vx
    if abs(det) > grid_step:
        x0, y0, x1, y1 = bounds(tri)
        for y in range(
            math.ceil(y0 / grid_step) * grid_step,
            math.ceil(y1 / grid_step) * grid_step,
            grid_step,
        ):
            for x in range(
                math.ceil(x0 / grid_step) * grid_step,
                math.ceil(x1 / grid_step) * grid_step,
                grid_step,
            ):
                u = ((x - a[0]) * vy - (y - a[1]) * vx) / det
                v = (ux * (y - a[1]) - uy * (x - a[0])) / det
                if min(u, v, 1 - u - v) > 0.00001:
                    interior.append(sample(u, v))

    def faces(rows):
        if len(rows) == 3:
            return [(0, 1, 2)]
        _, _, ff, source, _, _ = delaunay_2d_cdt(
            [Vector(row[0]) for row in rows], [], [], 0, 1e-7, True
        )
        return [tuple(source[k][0] for k in f) for f in ff]

    def error(row, ff):
        x, y = row[0]
        for i, j, k in ff:
            (ax, ay), _, a = boundary[i]
            (bx, by), _, b = boundary[j]
            (cx, cy), _, c = boundary[k]
            ux, uy = bx - ax, by - ay
            vx, vy = cx - ax, cy - ay
            det = ux * vy - vx * uy
            if abs(det) < 1e-14:
                continue
            u = ((x - ax) * vy - (y - ay) * vx) / det
            v = (ux * (y - ay) - uy * (x - ax)) / det
            if min(u, v, 1 - u - v) >= -1e-7:
                return abs(row[2][2] - a[2] - u * (b[2] - a[2]) - v * (c[2] - a[2]))
        return 0

    ff = faces(boundary)
    # Insert measured deviations only. Most source triangles retain all
    # three corners; broad earth banks gain points where their profile bends.
    while interior:
        e, idx = max((error(row, ff), i) for i, row in enumerate(interior))
        if e <= 0.024:
            break
        boundary.append(interior.pop(idx))
        ff = faces(boundary)
    for f in ff:
        append_patch_triangles(
            patch, [boundary[i][1] for i in f], [boundary[i][2] for i in f], material
        )
    return any(abs(row[1][2] - row[2][2]) > 1e-7 for row in boundary)


def grade_layer(mesh, grades, target, *, ground=False, finish=None):
    local = Mesh()
    sources = []
    for i, f in enumerate(mesh.f):
        p = [mesh.v[k] for k in f]
        if any(key in grades.near for key in cells(bounds(p))):
            local.face(p, mesh.m[i], _source_uv(mesh, i, p, ground))
            sources.append(i)
    patch = Mesh()
    removed = set()
    for i, triangles in groupby(mesh_triangles(local), key=itemgetter(1)):
        material = local.m[i]
        uv = dict(zip(local.f[i], local.face_uvs[i]))

        def place(p):
            x, y, z = p[:3]
            w, level = grades.controls(round(x, 6), round(y, 6), ground)
            height = z + w * (target(x, y, z, level, material) - z) if w else z
            return x, y, finish(x, y, height, material) if finish else height

        changed = False
        staged = Mesh()
        for ids, _ in triangles:
            tri = [(*local.v[k], *uv[k]) for k in ids]
            bb = bounds(tri)
            pieces = [tri]
            if ground:
                spans = {
                    (tuple(a), tuple(b))
                    for cell in cells(bb)
                    for a, b in grades.shore_edges.get(cell, ())
                    if overlaps(bounds([a, b]), bb)
                }
                for a, b in sorted(spans):
                    cut = []
                    for part in pieces:
                        if overlaps(bounds(part), bounds([a, b])):
                            sides = split(
                                part,
                                lambda q: (
                                    (b[0] - a[0]) * (q[1] - a[1])
                                    - (b[1] - a[1]) * (q[0] - a[0])
                                ),
                            )
                            cut.extend(p for p in sides if len(p) >= 3)
                        else:
                            cut.append(part)
                    pieces = cut
            for part in pieces:
                for k in range(1, len(part) - 1):
                    changed |= fit_triangle(
                        [part[0], part[k], part[k + 1]],
                        place,
                        staged,
                        material,
                        0.65 if finish else 2,
                        1 if finish else 3,
                    )
        if changed:
            removed.add(sources[i])
            patch.extend(staged)
    if removed:
        _splice(mesh, removed, patch)


def clear_paving_crests(ground, paths, material):
    # The maximum separation of two triangle planes occurs at an intersection
    # vertex. Catch narrow crests between the adaptive fit's sample stations.
    earth = [[ground.v[i] for i in ids] for ids, _ in mesh_triangles(ground)]
    paving = [
        [paths.v[i] for i in ids]
        for ids, f in mesh_triangles(paths)
        if paths.m[f] == material and min(paths.v[i][1] for i in ids) > 1155
    ]

    boxes = [bounds(tri) for tri in earth]
    tiles = defaultdict(list)
    for i, box in enumerate(boxes):
        for key in cells(box, 5):
            tiles[key].append(i)

    def overlaps_in_plan():
        for j, top in enumerate(paving):
            box = bounds(top)
            nearby = {i for key in cells(box, 5) for i in tiles[key]}
            for i in nearby:
                if overlaps(box, boxes[i]):
                    yield i, j

    lifts = {}
    for i, j in overlaps_in_plan():
        a, b, c = earth[i]
        normal = (Vector(b) - Vector(a)).cross(Vector(c) - Vector(a))
        if abs(normal.z) < 1e-7:
            continue
        top = paving[j]
        region, _ = split_convex(top, (a, b, c) if normal.z > 0 else (c, b, a))
        for x, y, z in region:
            soil = a[2] - ((x - a[0]) * normal.x + (y - a[1]) * normal.y) / normal.z
            lift = soil + 0.025 - z
            if lift > 0:
                for corner in top:
                    key = tuple(round(k, 5) for k in corner)
                    lifts[key] = max(lifts.get(key, 0), lift)
    for f, mat in zip(paths.f, paths.m):
        if mat == material:
            for index in f:
                x, y, z = paths.v[index]
                lift = lifts.get((round(x, 5), round(y, 5), round(z, 5)))
                if lift:
                    paths.v[index] = (x, y, z + lift)


def apply(base, colors):
    """Apply after the final road fits, before the last terrain/tree contact sync."""
    terrain = base['terrain']
    if getattr(terrain, 'north_sites_graded', False):
        return
    grades = SiteGrades()
    roads = base['roads']
    paths = base['north-campus-roads']
    road_z = road_reference(
        roads, {colors['road'], colors['asphalt'], colors['path']}, grades
    )
    grades.carriageway = road_z
    path_z = road_reference(paths, {colors['path']}, grades)
    grade_layer(terrain, grades, lambda x, y, z, level, mat: level, ground=True)

    def road(x, y, z, level, mat):
        offset = z - road_z(x, y)[1]
        if mat in {colors['road'], colors['path'], colors['asphalt']}:
            offset = max(-0.018, min(0.018, offset))
        return level + 0.095 + offset

    grade_layer(roads, grades, road)
    ring_ground = local_ground(terrain, (-510, 1140, 240, 1320))

    surface = BVHTree.FromPolygons(ring_ground.v, ring_ground.f)

    def paving_finish(x, y, z, material):
        if material == colors['path'] and y > 1155:
            hit = surface.ray_cast((x, y, 50), (0, 0, -1))[0]
            if hit is not None:
                return max(z, hit.z + 0.065)
        return z

    grade_layer(
        paths,
        grades,
        lambda x, y, z, level, mat: (
            level + 0.14 + max(-0.015, min(0.015, z - path_z(x, y)[1]))
            if mat == colors['path']
            else z + level + 0.095 - path_z(x, y)[1]
        ),
        finish=paving_finish,
    )
    clear_paving_crests(ring_ground, paths, colors['path'])
    for name, mesh in base.items():
        if name.startswith(('site-road-north-academic', 'site-mainwalk-')):
            grade_layer(mesh, grades, road)
    terrain.north_sites_graded = True
