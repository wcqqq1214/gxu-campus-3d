"""Final soil contacts at the west lakes, Huixue Hall and the west campus residences."""

import json
import math
from pathlib import Path

from mathutils.bvhtree import BVHTree

from geometry import Mesh
from lakes_east import _cdt, _plane, _splice
from refine_roads_west import _source_uv
from refine_terrain_west import submesh
from shore_geometry import bounds, overlaps, triangles_into
from site_geometry import (
    inside,
    mesh_triangles,
    polygon_distance,
    ring_distance,
    split_convex,
)
from student_center import ccw, inset
from terrain_patch import smooth
from west_sport_courts import _clip_grade_edges

DATA = Path(__file__).resolve().parents[1] / 'public' / 'data'
# Only the unseated portions of the four final water outlines. Jinghu's stone
# coping on the opposite shore and Cuihu's reviewed island are outside these cuts.
BAYS = {
    'way/730978706': [(-791, -462, -754, -349)],
    'way/730978704': [(-673, -592, -630, -558), (-641, -643, -572, -587)],
    'way/685589483': [(-488, -216, -453, -116)],
    'way/685589481': [(-405, -723, -384, -692)],
}
# Generic buildings with a measured gap below the 0.5 m skirt or a buried
# ground floor. Use their mapped wall outline and the existing building datum.
WALLS = (
    759494062,
    1076517242,
    1076517231,
    759494063,
    759494029,
    759494025,
    759348012,
    759348013,
    759348014,
    759348015,
    759494051,
    759494030,
    759494039,
    759337804,
    759340892,
    759337813,
    759342787,
    759342788,
    759342790,
    759342789,
    759337791,
    759337792,
)


def rect(box):
    x0, y0, x1, y1 = box
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def segments(ring):
    return zip(ring, ring[1:] + ring[:1])


class GradingArea:
    def __init__(self, box, step):
        self.bounds = box
        self.contours = [rect(box)]
        a, b, c, d = box
        self.seams = [
            ((x, b), (x, d)) for x in range(math.ceil(a), math.ceil(c), step)
        ] + [((a, y), (c, y)) for y in range(math.ceil(b), math.ceil(d), step)]

    def margin(self, x, y):
        a, b, c, d = self.bounds
        return min(x - a, c - x, y - b, d - y)


class LakeBed(GradingArea):
    def __init__(self, box, rings, level, buildings):
        super().__init__(box, 4)
        self.ring, self.holes, self.level = rings[0], rings[1:], level
        self.plots = [
            poly
            for b in buildings
            if overlaps(b['bounds'], box)
            for poly in b['polygons']
        ]
        self.seams.extend(
            (a, b)
            for line in (self.ring, *(p[0] for p in self.plots))
            for a, b in segments(line)
            if overlaps(bounds([a, b]), box)
        )

    def height(self, x, y, original):
        w = smooth(self.margin(x, y) / 3)
        if w == 0:
            return original
        d = ring_distance((x, y), self.ring)
        # Keep already submerged terrain. A short earth slope reaches the
        # original dry land before the nearby dormitory foundations.
        for hole in self.holes:
            w *= smooth(polygon_distance((x, y), [hole]) / 2)
        if inside((x, y), self.ring):
            dz = -min(0.42, d * 0.24)
        else:
            dz = 0.4 * d
            for plot in self.plots:
                free = polygon_distance((x, y), plot)
                if d > 1e-5:
                    w *= smooth(free / (d + free))
        return original + w * min(0, self.level - 0.045 + dz - original)


class Surface:
    """Nearest point on finished paving in plan, with its true triangle elevation."""

    def __init__(self, mesh, box, materials):
        m = submesh(mesh, box)
        self.triangles = []
        for f, i in mesh_triangles(m):
            a, b, c = (m.v[j] for j in f)
            area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if area > 1e-7 and m.m[i] in materials:
                self.triangles.append((a, b, c))
        self.plan = BVHTree.FromPolygons(
            [(x, y, 0) for t in self.triangles for x, y, z in t],
            [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(self.triangles))],
            all_triangles=True,
        )

    def nearest(self, x, y):
        p, _, i, d = self.plan.find_nearest((x, y, 0))
        return _plane(p, self.triangles[i]), d


class WallPad(GradingArea):
    def __init__(self, ring, low, high, run, road, court_edge=None):
        self.ring, self.low, self.high, self.run, self.road = ring, low, high, run, road
        outer = inset(ring, -run)
        super().__init__(bounds(outer), 5)
        self.contours = [outer, inset(ring, -run / 2), ring]
        self.neighbours = []
        self.court_edge = court_edge
        self.south = min(p[1] for p in ring)

    def distance(self, x, y):
        return 0 if inside((x, y), self.ring) else ring_distance((x, y), self.ring)

    def height(self, x, y, original):
        d = self.distance(x, y)
        if d >= self.run:
            return original
        w = smooth(1 - d / self.run)
        if self.court_edge is not None:
            w *= smooth((y - self.court_edge) / (self.south - self.court_edge))
        # The high toilet block and the store next door stand one metre apart.
        # Meet both footings and reserve the shared alley for the transition.
        if d > 1e-5:
            for neighbour in self.neighbours:
                gap = neighbour.distance(x, y)
                w *= gap / (gap + d)
        road, offset = self.road.nearest(x, y)
        target = max(self.low, min(original, self.high))
        # Hit both the existing road and the true wall toe even where the verge
        # narrows to less than a metre. Keep the existing cut under the road.
        if d > 1e-4:
            w *= min(1, offset / min(2.0, offset + d))
        elif offset < 0.02:
            target = min(target, road - 0.045)
        return original + w * (target - original)


class PavingBed(GradingArea):
    def __init__(self, box, surface, clearance, run, cut_only=False):
        super().__init__(box, 2)
        self.surface, self.clearance, self.run = surface, clearance, run
        self.cut_only = cut_only

    def height(self, x, y, original):
        w = smooth(self.margin(x, y) / 2)
        if w == 0:
            return original
        z, d = self.surface.nearest(x, y)
        target = z - self.clearance
        change = min(0, target - original) if self.cut_only else target - original
        return original + w * smooth((self.run - d) / (self.run - 0.4)) * change


def grade_ground(terrain, grades):
    """Intersect the breaklines with each source plane, including its UV plane."""
    for grade in grades:
        lines = [
            *grade.seams,
            *(line for ring in grade.contours for line in segments(ring)),
        ]
        grade.lines = [(a, b, bounds((a, b))) for a, b in lines]
    local, patch = Mesh(), Mesh()
    removed, active = set(), []
    for i, face in enumerate(terrain.f):
        pts = [terrain.v[j] for j in face]
        box = bounds(pts)
        selected = [g for g in grades if overlaps(box, g.bounds)]
        if selected:
            local.face(pts, terrain.m[i], _source_uv(terrain, i, pts, True))
            removed.add(i)
            active.append(selected)
    for tri, i in mesh_triangles(local):
        pts = [local.v[j] for j in tri]
        uv = [local.face_uvs[i][local.f[i].index(j)] for j in tri]
        box = bounds(pts)
        local_grades = [g for g in active[i] if overlaps(box, g.bounds)]

        def at(x, y, z):
            for g in local_grades:
                z = g.height(x, y, z)
            return x, y, z

        corners = [at(*p) for p in pts]
        a, b, c = pts
        det = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(det) < 1e-9:
            patch.face(corners, local.m[i], uv)
            continue
        cut = [
            (a, b) for g in local_grades for a, b, bb in g.lines if overlaps(box, bb)
        ]
        points = [p for line in cut for p in line]
        edges = [(j, j + 1) for j in range(0, len(points), 2)]
        points, edges = _clip_grade_edges(points, edges, pts, det)
        if not edges:
            patch.face(corners, local.m[i], uv)
            continue
        xy, faces, owners = _cdt(points, edges, [(0, 1, 2)], pts[0][:2])
        faces = [
            f if det > 0 else f[::-1] for f, parent in zip(faces, owners) if parent
        ]
        vertices = [at(x, y, _plane((x, y), pts)) for x, y in xy]
        # A contour crossing an unchanged or perfectly planar patch costs no
        # geometry. Retain its triangle and original UVs even inside a work box.
        if all(abs(z - _plane((x, y), corners)) < 1e-5 for x, y, z in vertices):
            patch.face(corners, local.m[i], uv)
            continue
        planes = [[(*p[:2], t[k]) for p, t in zip(pts, uv)] for k in (0, 1)]
        uvs = [tuple(_plane(p, plane) for plane in planes) for p in xy]
        for f in faces:
            a, b, c = (xy[j] for j in f)
            if (
                abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
                > 1e-9
            ):
                patch.face([vertices[j] for j in f], local.m[i], [uvs[j] for j in f])
    # The bollard-walk cut has paired corners on the same plan position.
    # Close its exposed grass return on the lower verge without extending the
    # elevated walkway plane into the steep lawn east of it.
    verge = {}
    for i, (x, y, z) in enumerate(patch.v):
        if -415 < x < -398 and -611 < y < -594:
            verge.setdefault((round(x, 4), round(y, 4)), []).append(i)
    for corners in verge.values():
        z = min(patch.v[i][2] for i in corners)
        for i in corners:
            patch.v[i] = (*patch.v[i][:2], z)
    _splice(terrain, removed, patch)


def roadside_footing(terrain, building, material):
    """Close the exposed east plinth return where the pavement crosses the wall."""
    # The street passes the east gable below the bottom of the 0.5 m facade
    # skirt. A masonry return behind its face can reach the soil at both LODs
    # without raising a lip through the street.
    ring = inset(ccw(building['polygons'][0][0]), 0.018)
    local = submesh(terrain, building['bounds'])
    tree = BVHTree.FromPolygons(
        local.v, [f for f, _ in mesh_triangles(local)], all_triangles=True
    )
    top = building['elevation'] - 0.48
    mesh = Mesh()
    for a, b in segments(ring):
        count = math.ceil(math.dist(a, b) / 0.4)
        edge = []
        for i in range(count + 1):
            x, y = [v + (w - v) * i / count for v, w in zip(a, b)]
            z = tree.ray_cast((x, y, 50), (0, 0, -1))[0].z
            edge.append((x, y, min(top, z - 0.035)))
        for lo, hi in zip(edge, edge[1:]):
            face = [lo, hi] + [(*p[:2], top) for p in (hi, lo) if p[2] < top]
            if len(face) > 2:
                mesh.face(face, material)
    return mesh


def apply(base, colors):
    """Apply after west road, court, shoreline and sidewalk meshes are complete."""
    terrain = base['terrain']
    shores = {
        s['id']: s
        for s in json.loads((DATA / 'surfaces.json').read_text())
        if s['id'] in BAYS
    }
    profiles = json.loads(
        Path(__file__).with_name('lakes_west_profiles.json').read_text()
    )
    buildings = {b['id']: b for b in json.loads((DATA / 'buildings.json').read_text())}
    outlines = {s['id']: s['outline'] for s in profiles}
    beds = [
        LakeBed(
            box, outlines.get(osm, [s['vertices']]), s['waterLevel'], buildings.values()
        )
        for osm, s in shores.items()
        for box in BAYS[osm]
    ]

    roads = {colors[k] for k in ('road', 'asphalt', 'path')}
    road = Surface(base['roads'], (-850, -610, -150, 15), roads)
    pads = []
    for i in WALLS:
        b = buildings[f'way/{i}']
        z = b['elevation']
        # The two south walls face the finished north edge of the volleyball
        # terrace (VolleyballTerrace.paving); leave its flat apron in place.
        court_edge = -264.8 if i in (1076517242, 1076517231) else None
        pads.append(
            WallPad(ccw(b['polygons'][0][0]), z - 0.35, z - 0.06, 6, road, court_edge)
        )

    # The hall's podium, stair toe and thin forecourt have different foot levels.
    # Measurements refer to the built mesh rather than its OSM roof outline.
    for box, z in [
        ((-282.15, -553.25, -178.85, -468.23), 2.265),
        ((-179, -531.8, -167.8, -489.65), 2.265),
        ((-167.9, -550.18, -163.86, -471.27), 2.13),
    ]:
        pads.append(WallPad(rect(box), z, z, 5, road))
    for p in pads:
        p.neighbours = [q for q in pads if q is not p and overlaps(p.bounds, q.bounds)]

    market = (-608, -237.5, -498, -217)
    beds.append(
        PavingBed(
            market, Surface(base['roads'], market, roads), 0.10, 1.5, cut_only=True
        )
    )
    # The two office connector meshes close to their intended 12 cm beds.
    # Run the exposed soil out past each edge instead of leaving the cut vertical.
    for node, box in [
        ('site-office-north-front-connection', (-251, -617, -238, -574)),
        ('site-office-south-front-connection', (-244, -678, -231, -645)),
    ]:
        beds.append(PavingBed(box, Surface(base[node], box, {colors['path']}), 0.12, 3))
    walk = (-415, -611, -398, -594)
    beds.append(PavingBed(walk, Surface(base['roads'], walk, roads), 0.045, 1.8))
    # Small edge penetrations at the north dorm verges and the track's
    # northwest apron. Constrain both sides of the actual pavement boundary.
    for node, box, materials, clearance in [
        ('roads', (-667, -24, -656, -9), roads, 0.06),
        ('roads', (-345, -206, -333, -195), roads, 0.06),
        ('sports-west-track', (-373, -305, -363, -292), {colors['trackApron']}, 0.065),
    ]:
        surface = Surface(base[node], box, materials)
        bed = PavingBed(box, surface, clearance, 1.3, cut_only=True)
        bed.seams.extend(
            (a[:2], b[:2]) for tri in surface.triangles for a, b in segments(tri)
        )
        beds.append(bed)
    grade_ground(terrain, [*pads, *beds])

    base['site-west-residence-retaining-wall'] = roadside_footing(
        terrain, buildings['way/759494025'], colors['stone']
    )

    # Keep the mapped rear lawn on the newly graded slope all the way to the wall.
    lawn = base['site-huixue-west-lawn']
    box = bounds(lawn.v)
    crop = submesh(terrain, box)
    grass = Mesh()
    for f, _ in mesh_triangles(crop):
        piece, _ = split_convex([crop.v[i] for i in f], rect(box))
        triangles_into(grass, [(x, y, z + 0.025) for x, y, z in piece], lawn.m[0])
    base['site-huixue-west-lawn'] = grass
