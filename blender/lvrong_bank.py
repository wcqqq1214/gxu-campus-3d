"""Regrade the folded grass strips and road bed at Lvrong Lake."""

from bisect import bisect_left
from pathlib import Path

import numpy as np


def _key(points):
    # Match the editable mesh's float32 corners without reversing the winding.
    a, b, c = map(tuple, np.asarray(points, dtype=np.float32))
    return min((a, b, c), (b, c, a), (c, a, b))


def _remove_loose(terrain, retired):
    # Keep corners still used by the opposite bank. Move only the live tail
    # into the vacated slots instead of renumbering the entire campus.
    for face in terrain.f:
        retired.difference_update(face)
    end = len(terrain.v) - len(retired)
    holes = sorted(i for i in retired if i < end)
    tail = (i for i in range(end, len(terrain.v)) if i not in retired)
    moved = dict(zip(tail, holes))
    for old, new in moved.items():
        terrain.v[new] = terrain.v[old]
    del terrain.v[end:]
    tail_indices = moved.keys()
    for i, face in enumerate(terrain.f):
        if not tail_indices.isdisjoint(face):
            terrain.f[i] = tuple(moved.get(k, k) for k in face)


def grade_lvrong_bank(terrain, grass):
    """Apply the surveyed ENU triangles after campus grading."""
    with np.load(Path(__file__).with_suffix('.npz')) as data:
        parents, counts, children = data['parent'], data['count'], data['child']
    local = {}
    for i, face in enumerate(terrain.f):
        x, y, _ = terrain.v[face[0]]
        if 59 < x < 99 and 235 < y < 295 and len(face) == 3 and terrain.m[i] == grass:
            local[_key([terrain.v[k] for k in face])] = i

    indices = [local[_key(p)] for p in parents]
    retired = {k for i in indices for k in terrain.f[i]}
    removed = []
    groups = np.split(children, np.cumsum(counts)[:-1])
    for i, group in sorted(zip(indices, groups)):
        if not len(group):
            removed.append(i)
            terrain.face_uvs.pop(i, None)
        for j, points in enumerate(group):
            xyz = list(map(tuple, points))
            uv = list(map(tuple, points[:, :2] / 4))
            if j:
                terrain.face(xyz, grass, uv)
            else:
                first = len(terrain.v)
                terrain.v.extend(xyz)
                terrain.f[i] = (first, first + 1, first + 2)
                terrain.face_uvs[i] = uv

    for i in reversed(removed):
        terrain.f.pop(i)
        terrain.m.pop(i)
    terrain.face_uvs = {
        i - bisect_left(removed, i): uv for i, uv in terrain.face_uvs.items()
    }
    _remove_loose(terrain, retired)
