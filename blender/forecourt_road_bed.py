"""Fit the final graduate forecourt grass to the planes of the displayed pavement."""

from collections import defaultdict
from copy import copy
from functools import lru_cache
from math import ceil, floor

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from geometry import Mesh
from next_terrain_east import (
    FORECOURT,
    FORECOURT_CLEARANCE,
    FORECOURT_FADE,
    FORECOURT_WALKS,
    smooth,
)
from refine_roads_west import _bands, _source_uv
from shore_geometry import bounds, overlaps
from site_geometry import inside, mesh_triangles, ring_distance
from west22_ground import split


def signed_area(poly):
    if len(poly) < 3:
        return 0.0
    x, y = poly[0][:2]
    return sum(
        (a[0] - x) * (b[1] - y) - (b[0] - x) * (a[1] - y)
        for a, b in zip(poly[1:], poly[2:])
    )


def split_convex(poly, ring):
    outside = []
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if not poly:
            break
        dx, dy = b[0] - a[0], b[1] - a[1]
        poly, part = split(poly, lambda p: dx * (p[1] - a[1]) - dy * (p[0] - a[0]))
        if len(part) >= 3:
            outside.append(part)
    return poly, outside


def cells(box):
    for x in range(floor(box[0] / 2), floor(box[2] / 2) + 1):
        for y in range(floor(box[1] / 2), floor(box[3] / 2) + 1):
            yield x, y


def finish_bed(road, soil, colors, *, decoded_roads=False):
    outline = FORECOURT if signed_area(FORECOURT) > 0 else FORECOURT[::-1]
    x0, y0, x1, y1 = bounds(outline)
    band = FORECOURT_FADE
    extent = x0 - band, y0 - band, x1 + band, y1 + band
    west, south, east, north = extent
    outer = [(west, south), (east, south), (east, north), (west, north)]
    local = Mesh()
    for face, mat in zip(road.f, road.m):
        if mat not in {colors['path'], colors['asphalt'], colors['curb']}:
            continue
        points = [road.v[i] for i in face]
        if overlaps(bounds(points), extent):
            local.face(points, mat)
    facets, boxes, planes, index = [], [], [], defaultdict(list)
    for ids, _ in mesh_triangles(local):
        tri = [local.v[i] for i in ids]
        d = signed_area(tri)
        if abs(d) < 1e-9:
            continue
        if d < 0:
            tri.reverse()
        a, b, c = tri
        ux, uy, uz = [b[k] - a[k] for k in range(3)]
        vx, vy, vz = [c[k] - a[k] for k in range(3)]
        d = ux * vy - uy * vx
        box = bounds(tri)
        for cell in cells(box):
            index[cell].append(len(facets))
        facets.append(tri)
        boxes.append(box)
        planes.append((a, (uz * vy - uy * vz) / d, (ux * vz - uz * vx) / d))
    if not facets:
        raise ValueError('Missing forecourt path triangles')

    def z_at(i, x, y):
        a, dx, dy = planes[i]
        return a[2] + dx * (x - a[0]) + dy * (y - a[1])

    def surface(owners, x, y):
        if len(owners) == 1:
            return owners[0]
        # The two registered crossing walks use their upper visible sheet.
        # A 25 mm margin covers the quantized edge, only where a sheet exists.
        high = any(
            inside((x, y), r) or ring_distance((x, y), r) < 0.025
            for r in FORECOURT_WALKS
        )
        return (max if high else min)(owners, key=lambda i: z_at(i, x, y))

    flat = BVHTree.FromPolygons(
        [(x, y, 0) for tri in facets for x, y, z in tri],
        [range(3 * i, 3 * i + 3) for i in range(len(facets))],
        all_triangles=True,
    )

    @lru_cache(maxsize=8192)
    def shoulder(x, y):
        dist = ring_distance((x, y), outline)
        if dist >= band:
            return 0, 0
        # Use the nearest point on the plaza boundary, approached from inside.
        candidates = []
        for a, b in zip(outline, outline[1:] + outline[:1]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            t = max(
                0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy))
            )
            px, py = a[0] + t * dx, a[1] + t * dy
            candidates.append(((px - x) ** 2 + (py - y) ** 2, px, py))
        _, px, py = min(candidates)
        q = Vector(
            (px + ((x0 + x1) / 2 - px) * 0.0005, py + ((y0 + y1) / 2 - py) * 0.0005, 0)
        )
        near = flat.find_nearest(q)
        owners = [i for _, _, i, _ in flat.find_nearest_range(q, near[3] + 0.0001)]
        owner = surface(owners or [near[2]], q.x, q.y)
        return smooth(1 - dist / band), z_at(owner, px, py) - FORECOURT_CLEARANCE

    def contact(poly):
        box = bounds(poly)
        parts = [(poly, ())]
        candidates = sorted(
            {i for cell in cells(box) for i in index[cell] if overlaps(box, boxes[i])}
        )
        for i in candidates:
            split = []
            for face, owners in parts:
                if overlaps(bounds(face), boxes[i]):
                    hit, rest = split_convex(face, facets[i])
                    if abs(signed_area(hit)) > 1e-10:
                        split.append((hit, (*owners, i)))
                        split.extend(
                            (p, owners) for p in rest if abs(signed_area(p)) > 1e-10
                        )
                        continue
                split.append((face, owners))
            parts = split
        for face, owners in parts:
            if owners:
                x, y = (sum(p[k] for p in face) / len(face) for k in (0, 1))
                owner = surface(owners, x, y)
                yield (
                    owners,
                    [
                        (x, y, z_at(owner, x, y) - FORECOURT_CLEARANCE, u, v)
                        for x, y, _, u, v in face
                    ],
                )
            else:
                yield (), face

    result = copy(soil)
    result.v = list(soil.v)
    result.f, result.m, result.face_uvs = [], [], {}
    local = Mesh()
    for i, (face, mat) in enumerate(zip(soil.f, soil.m)):
        pts = [soil.v[j] for j in face]
        if mat == colors['grass'] and overlaps(bounds(pts), extent):
            local.face(pts, mat, _source_uv(soil, i, pts, True))
        else:
            if i in soil.face_uvs:
                result.face_uvs[len(result.f)] = soil.face_uvs[i]
            result.f.append(face)
            result.m.append(mat)

    def emit(poly):
        for j in range(1, len(poly) - 1):
            tri = [poly[0], poly[j], poly[j + 1]]
            if abs(signed_area(tri)) > 1e-10:
                result.face([p[:3] for p in tri], colors['grass'], [p[3:] for p in tri])

    for ids, i in mesh_triangles(local):
        uv = dict(zip(local.f[i], local.face_uvs[i]))
        src = [(*local.v[k], *uv[k]) for k in ids]
        if decoded_roads:
            # Native grass is already graded. Recut a triangle only when the
            # decoded pavement invalidates its contact or its upper-sheet clearance.
            core, apron = split_convex(src, outline)
            if abs(signed_area(core)) > 1e-10:
                parts = list(contact(core))
                a, b, c = src
                det = signed_area(src)
                if abs(det) <= 1e-10:
                    emit(src)
                    continue
                dx = (
                    (b[2] - a[2]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[2] - a[2])
                ) / det
                dy = (
                    (b[0] - a[0]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[0] - a[0])
                ) / det

                def invalid(owners, piece):
                    for x, y, target, _, _ in piece:
                        old = a[2] + dx * (x - a[0]) + dy * (y - a[1])
                        upper = max(z_at(i, x, y) for i in owners)
                        if abs(old - target) > 0.015 or upper - old > 0.298:
                            return True
                    return False

                if any(invalid(owners, piece) for owners, piece in parts if owners):
                    for _, piece in parts:
                        emit(piece)
                    for piece in apron:
                        emit(piece)
                    continue
            emit(src)
            continue
        region, rest = split_convex(src, outer)
        if abs(signed_area(region)) < 1e-10:
            result.face([p[:3] for p in src], colors['grass'], [p[3:] for p in src])
            continue
        for p in rest:
            emit(p)
        core, apron = split_convex(region, outline)
        if abs(signed_area(core)) > 1e-10:
            for _, p in contact(core):
                emit(p)
        for p in apron:
            for row in _bands(p, 1, range(ceil(south), ceil(north))):
                for cell in _bands(row, 0, range(ceil(west), ceil(east))):
                    adjusted = []
                    for x, y, z, u, v in cell:
                        weight, height = shoulder(x, y)
                        adjusted.append((x, y, z + weight * (height - z), u, v))
                    emit(adjusted)
    result.graduate_forecourt_bedded = True
    return result
