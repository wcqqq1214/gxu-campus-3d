"""Shared terrain local-patch extraction, cell splitting, and smoothstep helpers."""

import math
from copy import copy

from geometry import Mesh
from refine_roads_west import _bands, _source_uv, _split


def smooth(value):
    t = min(1.0, max(0.0, value))
    return t * t * (3.0 - 2.0 * t)


def local_faces(mesh, box, *, ground=True, missing_error=None):
    x0, y0, x1, y1 = box
    local, selected = Mesh(), set()
    for i, face in enumerate(mesh.f):
        points = [mesh.v[j] for j in face]
        if (
            max(p[0] for p in points) <= x0
            or min(p[0] for p in points) >= x1
            or max(p[1] for p in points) <= y0
            or min(p[1] for p in points) >= y1
        ):
            continue
        local.face(points, mesh.m[i], _source_uv(mesh, i, points, ground))
        selected.add(i)
    if missing_error and not selected:
        raise ValueError(missing_error)
    return local, selected


def cut_grid_cells(poly, box, *, step=None, xs=None, ys=None):
    x0, y0, x1, y1 = box
    for axis, cut, high in (
        (0, x0, True),
        (0, x1, False),
        (1, y0, True),
        (1, y1, False),
    ):
        low, upper = _split(poly, axis, cut)
        poly, outside = (upper, low) if high else (low, upper)
        if len(outside) >= 3:
            yield outside, False
        if len(poly) < 3:
            return
    if xs is None:
        xs = [i * step for i in range(math.ceil(x0 / step), math.floor(x1 / step) + 1)]
    if ys is None:
        ys = [i * step for i in range(math.ceil(y0 / step), math.floor(y1 / step) + 1)]
    for row in _bands(poly, 1, ys):
        for piece in _bands(row, 0, xs):
            yield piece, True


def clone_unselected_faces(terrain, selected):
    result = copy(terrain)
    result.v = list(terrain.v)
    result.f, result.m, result.face_uvs = [], [], {}
    for i, face in enumerate(terrain.f):
        if i not in selected:
            if i in terrain.face_uvs:
                result.face_uvs[len(result.f)] = terrain.face_uvs[i]
            result.f.append(face)
            result.m.append(terrain.m[i])
    return result


def append_patch_triangles(result, piece, vertices, material_index):
    for j in range(1, len(piece) - 1):
        corners = (0, j, j + 1)
        a, b, c = (vertices[k] for k in corners)
        ab, ac = (
            [b[k] - a[k] for k in range(3)],
            [c[k] - a[k] for k in range(3)],
        )
        cross = (
            ab[1] * ac[2] - ab[2] * ac[1],
            ab[2] * ac[0] - ab[0] * ac[2],
            ab[0] * ac[1] - ab[1] * ac[0],
        )
        if sum(v * v for v in cross) < 1e-16:
            continue
        result.face(
            [vertices[k] for k in corners],
            material_index,
            [piece[k][3:] for k in corners],
        )
