"""Terrain grading used by the west grandstand passage."""

from geometry import Mesh
from lakes_east import _cdt, _plane, _splice
from refine_roads_west import _source_uv
from shore_geometry import bounds, overlaps
from site_geometry import mesh_triangles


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
    for face, parent in zip(triangles, owners):
        if parent:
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
