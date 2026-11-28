"""Outdoor tennis and volleyball courts beside the west track, in model metres."""

import math

from mathutils.bvhtree import BVHTree

from geometry import Mesh
from lakes_east import _cdt, _plane, _splice
from refine_roads_west import _source_uv
from shore_geometry import bounds, overlaps
from site_geometry import inside, mesh_triangles, ring_distance, split_convex
from sports import strip
from student_center import ccw, inset

# Shared visual datums per bank. The tennis polygon inside the hall is separate.
BANKS = (
    ('tennis', (1076517249, 1076517248, 1076517247, 957503105, 1076517246)),
    ('tennis', (1076517251, 1076517252, 1076517250)),
    ('volleyball', (778713780, 1076517243)),
)
RIM = 3.0
FINISH = 0.045


class CourtBank:
    def __init__(self, sport, level, courts):
        self.sport = sport
        self.level = level
        self.courts = courts
        ring = courts[0]
        a, b = max(zip(ring, ring[1:] + ring[:1]), key=lambda ab: math.dist(*ab))
        if a[1] > b[1]:
            a, b = b, a
        self.origin = a
        length = math.dist(a, b)
        self.nx, self.ny = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        self.frame = bounds([self.local(*p) for court in courts for p in court])
        self.bounds = bounds(self.ring(0))

    def local(self, x, y):
        x, y = x - self.origin[0], y - self.origin[1]
        return x * self.ny - y * self.nx, x * self.nx + y * self.ny

    def world(self, u, v):
        return (
            self.origin[0] + u * self.ny + v * self.nx,
            self.origin[1] - u * self.nx + v * self.ny,
        )

    def ring(self, inset):
        a, b, c, d = self.frame
        return [
            self.world(x, y)
            for x, y in (
                (a + inset, b + inset),
                (c - inset, b + inset),
                (c - inset, d - inset),
                (a + inset, d - inset),
            )
        ]

    @property
    def contours(self):
        return [self.ring(i) for i in (0, RIM / 2, RIM)]

    def height(self, x, y, original):
        u, v = self.local(x, y)
        a, b, c, d = self.frame
        t = max(0, min(1, min(u - a, v - b, c - u, d - v) / RIM))
        return original + (self.level - original) * t


def load_banks(surfaces, basketball_bank):
    by_id = {s['id']: s['vertices'] for s in surfaces}
    return [
        CourtBank(
            sport,
            basketball_bank['elevation'] - FINISH if sport == 'volleyball' else 3.55,
            [by_id[f'way/{i}'] for i in ids],
        )
        for sport, ids in BANKS
    ]


class ApproachStrip:
    """Blend a graded strip into existing soil outside its two contact lines."""

    def __init__(self, outer, core, level):
        self.bounds = outer
        self.core = core
        self.level = level
        self.contours = []
        for t in (0, 0.5, 1):
            a, b, c, d = [p + t * (q - p) for p, q in zip(outer, core)]
            self.contours.append([(a, b), (c, b), (c, d), (a, d)])

    def weight(self, x, y):
        a, b, c, d = self.bounds
        left, south, right, north = self.core
        return max(
            0,
            min(
                1,
                (x - a) / (left - a),
                (c - x) / (c - right),
                (y - b) / (south - b),
                (d - y) / (d - north),
            ),
        )

    def height(self, x, y, original):
        return original + self.weight(x, y) * (self.level - original)


class VolleyballTerrace(ApproachStrip):
    """A level playing apron with open earth shoulders to the adjoining paths."""

    def __init__(self, basketball):
        self.finish = basketball['elevation']
        left, right, north = -438.0, -384.4, -264.8
        super().__init__(
            (-456, -304, -368, -243),
            (left - 1, -301.2, -376.9, north + 1),
            self.finish - 0.012,
        )
        ring = basketball['ground']

        # Include changes of direction in the mapped edge so the equal-height
        # pavements meet along the same polyline without overlapping.
        def north_edge(x):
            return max(
                a[1] + (x - a[0]) * (b[1] - a[1]) / (b[0] - a[0])
                for a, b in zip(ring, ring[1:])
                if min(a[0], b[0]) <= x <= max(a[0], b[0]) and a[0] != b[0]
            )

        south = [(left, north_edge(left))]
        south.extend(
            sorted(
                (x, y)
                for x, y in ring[:-1]
                if left < x < right and abs(y - north_edge(x)) < 0.001
            )
        )
        south.append((right, north_edge(right)))
        self.paving = [*south, (right, north), (left, north)]

    def weight(self, x, y):
        t = super().weight(x, y)
        return t * t * (3 - 2 * t)

    def surround(self, court, material):
        mesh = Mesh()
        # Cut the existing terracotta apron out of the surrounding paving.
        _, pieces = split_convex(
            [(*p, self.finish) for p in self.paving], court.ring(RIM)
        )
        for piece in pieces:
            mesh.face(piece, material)
        return mesh


class TrackBed:
    def __init__(self, field):
        self.ring = ccw(field['ground'])
        self.contours = [inset(self.ring, -3), inset(self.ring, -1.5), self.ring]
        self.bounds = bounds(self.contours[0])
        # Leave 65 mm below the mapped apron, and clearance under the north path.
        self.level = field['elevation'] + 0.37

    def height(self, x, y, original):
        if inside((x, y), self.ring):
            return self.level
        distance = ring_distance((x, y), self.ring)
        weight = max(0, 1 - distance / 3)
        return original + weight * (self.level - original)


def tennis_ground(banks):
    level = banks[0].level
    return [
        # The longer west strip also supports the flat end of the service drive.
        ApproachStrip(
            (-256, -332, -175.8, -241.6), (-241.9, -328.25, -177.75, -244.25), level
        ),
        ApproachStrip(
            (-184, -286.8, -145.35, -241.6), (-179, -284.06, -148.08, -244.25), level
        ),
        ApproachStrip(
            (-257.5, -288, -238, -235.95), (-250.65, -280, -241.0, -256.5), level
        ),
    ]


def tennis_drive_height(y, old, finish):
    # The lane joins the campus street at its north end. Keep that junction's
    # existing crossfall and bring the lower half flush with the court entrance.
    t = max(0, min(1, (-235.95 - y) / 20.5))
    return old + (finish - old) * t


class DriveBed(ApproachStrip):
    """Shape the roadbed and shoulders from the finished lane triangles."""

    def __init__(self, triangles, shoulders=(2, 2, 2, 2), clearance=FINISH):
        vertices = [p for tri in triangles for p in tri]
        a, b, c, d = bounds(vertices)
        west, south, east, north = shoulders
        super().__init__((a - west, b - south, c + east, d + north), (a, b, c, d), 0)
        self.clearance = clearance
        self.triangles = triangles
        self.seams = [
            (p[:2], q[:2]) for tri in triangles for p, q in zip(tri, tri[1:] + tri[:1])
        ]
        self.plan = BVHTree.FromPolygons(
            [(x, y, 0) for x, y, _ in vertices],
            [tuple(range(i, i + 3)) for i in range(0, len(vertices), 3)],
            all_triangles=True,
        )

    def height(self, x, y, original):
        nearest, _, face, _ = self.plan.find_nearest((x, y, 0))
        bed = _plane(nearest, self.triangles[face]) - self.clearance
        return original + self.weight(x, y) * (bed - original)


def grade_tennis_drive(roads, road_material, finish):
    driveway = []
    for face, mat in zip(roads.f, roads.m):
        if mat == road_material and all(
            -250.75 < roads.v[k][0] < -245.15 and -277.5 < roads.v[k][1] < -235.75
            for k in face
        ):
            driveway.append(face)
    for k in {k for face in driveway for k in face}:
        x, y, old = roads.v[k]
        roads.v[k] = (x, y, tennis_drive_height(y, old, finish))
    surface = Mesh()
    for face in driveway:
        surface.face([roads.v[k] for k in face], road_material)
    return DriveBed([[surface.v[k] for k in tri] for tri, _ in mesh_triangles(surface)])


def grade_volleyball_path(roads, road_material, finish):
    # Only the three cross-sections beside the apron change elevation. The
    # existing path faces carry the grade back to both original junctions.
    surface = Mesh()
    for face, mat in zip(roads.f, roads.m):
        if mat != road_material or not all(
            -384 < roads.v[k][0] < -375 and -344.5 < roads.v[k][1] < -254.8
            for k in face
        ):
            continue
        for k in face:
            x, y, z = roads.v[k]
            if -318 < y < -264:
                roads.v[k] = (x, y, finish)
        surface.face([roads.v[k] for k in face], mat)
    return DriveBed(
        [[surface.v[k] for k in tri] for tri, _ in mesh_triangles(surface)],
        shoulders=(2, 3, 9, 3),
        clearance=0.012,
    )


def _row_edge(bank, north):
    edge = []
    for court in bank.courts:
        points = sorted(court, key=lambda p: bank.local(*p)[1])
        edge.extend(points[-2:] if north else points[:2])
    return sorted(set(map(tuple, edge)), key=lambda p: p[0])


def _edge_point(edge, value, axis):
    for a, b in zip(edge, edge[1:]):
        if (
            min(a[axis], b[axis]) <= value <= max(a[axis], b[axis])
            and a[axis] != b[axis]
        ):
            t = (value - a[axis]) / (b[axis] - a[axis])
            return tuple(u + t * (v - u) for u, v in zip(a, b))
    raise ValueError('Tennis walkway does not meet its mapped edge')


def tennis_walkways(banks, driveway, material):
    mesh = Mesh()
    north, south = banks[:2]
    finish = north.level + FINISH

    def pave(ring):
        mesh.face([(*p[:2], finish) for p in ccw(ring)], material)

    # Partition the mapped footprints around the existing coloured aprons.
    for bank in (north, south):
        for ring in bank.courts:
            _, pieces = split_convex([(*p, finish) for p in ccw(ring)], bank.ring(RIM))
            for piece in pieces:
                pave(piece)

    upper = _row_edge(north, False)
    lower = _row_edge(south, True)
    # Follow the hall facade at the L-shaped corner, including the slight
    # change of direction where the mapped edges join.
    east = lower[-1][0] + (upper[0][1] - lower[-1][1]) * south.nx / south.ny
    upper = [p for p in upper if p[0] < east] + [_edge_point(upper, east, 0)]
    pave(lower + upper[::-1])

    drive_edge = sorted(sorted(driveway, key=lambda p: p[0])[-2:], key=lambda p: p[1])
    court_edge = [upper[0], _row_edge(north, True)[0]]
    # A short crossing at the level end of the mapped driveway.
    pave(
        [
            _edge_point(drive_edge, -275, 1),
            _edge_point(court_edge, -275, 1),
            _edge_point(court_edge, -271, 1),
            _edge_point(drive_edge, -271, 1),
        ]
    )
    return mesh


def west_approaches(banks, field, terrace):
    bed = TrackBed(field)
    return [
        *tennis_ground(banks),
        terrace,
        # Support the existing parallel path and its shoulder up to the track straight.
        ApproachStrip(
            (-383.05, -408, -365, -297),
            (-381.85, -399, -367.7, -304),
            bed.level,
        ),
        bed,
    ]


def _clip_grade_edges(points, edges, corners, winding):
    # Giving the CDT distant constraints can label exterior faces as part of a
    # very narrow source triangle. Clip on the three source half-planes first.
    vertices, segments = [p[:2] for p in corners], []
    sides = list(zip(corners, (*corners[1:], corners[0])))
    sign = 1 if winding > 0 else -1
    for i, j in edges:
        p, q = points[i], points[j]
        lo, hi = 0.0, 1.0
        for a, b in sides:
            dx, dy = b[0] - a[0], b[1] - a[1]
            u = sign * (dx * (p[1] - a[1]) - dy * (p[0] - a[0]))
            v = sign * (dx * (q[1] - a[1]) - dy * (q[0] - a[0]))
            if u < 0 and v < 0:
                hi = -1
                break
            if u < 0:
                lo = max(lo, u / (u - v))
            elif v < 0:
                hi = min(hi, u / (u - v))
        if hi > lo:
            segments.append((len(vertices), len(vertices) + 1))
            vertices.extend(
                tuple(a + t * (b - a) for a, b in zip(p, q)) for t in (lo, hi)
            )
    return vertices, segments


def _graded_faces(xy, triangles, owners):
    # The CDT can emit a triangle along a cut boundary. Once graded, its
    # middle vertex can stand well above the straight chord. Split any face
    # spanning that chord at the same vertex instead of raising a vertical fin.
    cuts, faces = {}, []
    for tri, owner in zip(triangles, owners):
        if not owner:
            continue
        a, b, c = xy[tri[0]], xy[tri[1]], xy[tri[2]]
        area = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
        edges = [(tri[i], tri[(i + 1) % 3], tri[(i + 2) % 3]) for i in range(3)]
        i, j, k = max(edges, key=lambda e: math.dist(xy[e[0]], xy[e[1]]))
        if area <= math.dist(xy[i], xy[j]) * 0.00001:
            cuts[tuple(sorted((i, j)))] = k
        else:
            faces.append(tri)
    while faces:
        face = faces.pop()
        for i in range(3):
            a, b, c = face[i], face[(i + 1) % 3], face[(i + 2) % 3]
            k = cuts.get(tuple(sorted((a, b))))
            if k is not None and k != c:
                faces.extend(((a, k, c), (k, b, c)))
                break
        else:
            yield face


def grade_triangle(corners, uvs, banks):
    """Constrain the original triangle and UV plane at both ends of each slope."""
    a, b, c = corners
    winding = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
    if not banks or abs(winding) < 1e-9:
        yield corners, uvs
        return
    points = [p[:2] for p in corners]
    edges = []
    for bank in banks:
        previous = None
        for ring in bank.contours:
            start = len(points)
            points.extend(ring)
            for j in range(len(ring)):
                edges.append((start + j, start + (j + 1) % len(ring)))
                if previous is not None:
                    edges.append((previous + j, start + j))
            previous = start
        for p, q in getattr(bank, 'seams', ()):
            edges.append((len(points), len(points) + 1))
            points.extend((p, q))
    points, edges = _clip_grade_edges(points, edges, corners, winding)
    xy, triangles, owners = _cdt(points, edges, [(0, 1, 2)], points[0])
    uv_planes = [[(*p[:2], uv[k]) for p, uv in zip(corners, uvs)] for k in (0, 1)]
    for face in _graded_faces(xy, triangles, owners):
        verts, tex = [], []
        for i in face if winding > 0 else reversed(face):
            x, y = xy[i]
            z = _plane((x, y), corners)
            for bank in banks:
                z = bank.height(x, y, z)
            verts.append((x, y, z))
            tex.append(tuple(_plane((x, y), plane) for plane in uv_planes))
        yield verts, tex


def grade_ground(terrain, banks):
    local, result, removed = Mesh(), Mesh(), set()
    for i, face in enumerate(terrain.f):
        pts = [terrain.v[k] for k in face]
        area = bounds(pts)
        if any(overlaps(area, bank.bounds) for bank in banks):
            local.face(pts, terrain.m[i], _source_uv(terrain, i, pts, True))
            removed.add(i)
    for ids, i in mesh_triangles(local):
        corners = [local.v[k] for k in ids]
        uvs = [local.face_uvs[i][local.f[i].index(k)] for k in ids]
        area = bounds(corners)
        active = [bank for bank in banks if overlaps(area, bank.bounds)]
        for verts, tex in grade_triangle(corners, uvs, active):
            result.face(verts, local.m[i], tex)
    _splice(terrain, removed, result)


def court_model(banks, colors):
    model = Mesh()
    for bank in banks:
        tennis = bank.sport == 'tennis'
        z = bank.level + FINISH
        model.face(
            [(*p, z) for p in bank.ring(RIM)],
            colors['courtApron' if tennis else 'sport'],
        )
        w, h = (10.97 / 2, 23.77 / 2) if tennis else (4.5, 9)
        for court in bank.courts:
            a, b, c, d = bounds([bank.local(*p) for p in court])
            cx, cy = (a + c) / 2, (b + d) / 2

            def pos(x, y):
                return bank.world(cx + x, cy + y)

            def paint(points, closed=False):
                strip(
                    model,
                    [pos(*p) for p in points],
                    z + 0.018,
                    0.075,
                    colors['sportWhite'],
                    closed,
                )

            outline = [(-w, -h), (w, -h), (w, h), (-w, h)]
            model.face(
                [(*pos(*p), z + 0.009) for p in outline],
                colors['courtGreen' if tennis else 'courtKey'],
            )
            paint(outline, True)
            if tennis:
                for x in (-4.115, 4.115):
                    paint([(x, -h), (x, h)])
                for y in (-6.4, 6.4):
                    paint([(-4.115, y), (4.115, y)])
                paint([(0, -6.4), (0, 6.4)])
            else:
                for y in (-3, 0, 3):
                    paint([(-w, y), (w, y)])

            height = 1.07 if tennis else 2.43
            span = w + (0.914 if tennis else 0.5)
            for x in (-span, span):
                model.cylinder(
                    *pos(x, 0), z + height / 2, 0.048, height, colors['courtMetal'], 8
                )
            # Open mesh and a white top tape remain legible at ground level.
            bottom = 0.08 if tennis else height - 1
            for i in range(7):
                high = bottom + (height - bottom) * i / 6
                sag = 0.156 * i / 6 if tennis else 0
                mat = colors['sportWhite' if i == 6 else 'courtFrame']
                for x in (-span, span):
                    model.line(
                        (*pos(x, 0), z + high),
                        (*pos(0, 0), z + high - sag),
                        0.022 if i == 6 else 0.01,
                        mat,
                        4,
                    )
            for i in range(1, 24):
                x = span * (i / 12 - 1)
                top = height - (0.156 * (1 - abs(x) / span) if tennis else 0)
                model.line(
                    (*pos(x, 0), z + bottom),
                    (*pos(x, 0), z + top),
                    0.01,
                    colors['courtFrame'],
                    4,
                )
    return model
