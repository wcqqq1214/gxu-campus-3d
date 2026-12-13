"""Trim grass along the west market's U4.415 brick apron and close the ramp sides.

The western toe follows N=-236.895. East of the ramp it follows
N=-236.810+0.065*(E+584). Both turn back before the raised road edges.
Each group in the native ENU table lists a graded parent then its children.
"""

import json
from pathlib import Path

import numpy as np


def _key(points):
    # Match the editable mesh's float32 corners, independent of loop start.
    return tuple(sorted(map(tuple, points)))


def trim_market_verge(terrain):
    """Replace surveyed triangles after finish_verges, before tree grounding."""
    data = json.loads(Path(__file__).with_suffix('.json').read_text())
    vertices = np.asarray(data['vertices'], dtype=np.float32).astype(float)
    groups = data['faces']
    local = {}
    for i, face in enumerate(terrain.f):
        x, y, _ = terrain.v[face[0]]
        if -600 < x < -568 and -241 < y < -235 and len(face) == 3:
            points = np.asarray([terrain.v[k] for k in face], dtype=np.float32)
            local[_key(points)] = i

    parents = [local.get(_key(vertices[group[0]])) for group in groups]
    if None in parents:
        if all(_key(vertices[f]) in local for group in groups for f in group[1:]):
            return 0
        raise ValueError(f'West market: {parents.count(None)} graded faces missing')

    for i, group in zip(parents, groups):
        material = terrain.m[i]
        children = vertices[group[1:]]
        xy = children[:, :, :2]
        # All surveyed parents use the ground projection unless UVs were
        # supplied explicitly. Interpolate those in the actual loop order.
        if i in terrain.face_uvs:
            p = np.asarray([terrain.v[k][:2] for k in terrain.f[i]], dtype=np.float32)
            p = p.astype(float)
            uv = np.asarray(terrain.face_uvs[i])
            gradient = np.linalg.solve(p[1:] - p[0], uv[1:] - uv[0])
            uvs = uv[0] + (xy - p[0]) @ gradient
        else:
            uvs = xy / 4

        # These parents have independent corners. Reuse them for the first
        # child so there are no loose vertices or shifts in other face IDs.
        for k, point in zip(terrain.f[i], children[0]):
            terrain.v[k] = tuple(point)
        terrain.face_uvs[i] = list(map(tuple, uvs[0]))
        for points, corners in zip(children[1:], uvs[1:]):
            terrain.face(list(map(tuple, points)), material, list(map(tuple, corners)))
    return len(parents)


def close_market_ramp(roads, path):
    """Seat the two exposed sides of way/1544361470 below the market floor."""
    local = []
    for i in np.flatnonzero(np.asarray(roads.m) == path):
        face = roads.f[i]
        if len(face) == 3 and all(
            -588 < roads.v[k][0] < -583 and -252.1 < roads.v[k][1] < -235.8
            for k in face
        ):
            local.append([roads.v[k] for k in face])

    # Mesh.face can give adjacent triangles distinct indices at one position.
    # Identify shared edges on the same float32 grid as compact_source.
    vertices, ids = np.unique(
        np.asarray(local, dtype=np.float32).reshape(-1, 3), axis=0, return_inverse=True
    )
    edges = ids.reshape(-1, 3)[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
    _, first, counts = np.unique(
        np.sort(edges, axis=1), axis=0, return_index=True, return_counts=True
    )
    rim = vertices[edges[first[counts == 1]]]
    x, y, z = rim.transpose(2, 0, 1)
    west = (x.max(1) < -586.35) & (y[:, 1] < y[:, 0])
    east = (x.min(1) > -584.9) & (y[:, 1] > y[:, 0])
    # Exclude the buried edge on replay. Both ends join existing roads.
    sides = rim[(west | east) & (z.min(1) > 4.24)]
    for a, b in sides:
        # U4.22 is 25 mm below the lowest approach soil. Reverse the top
        # edge to face outward and project the new UVs along north and up.
        c, d = (*a[:2], 4.22), (*b[:2], 4.22)
        for tri in ((tuple(a), c, tuple(b)), (tuple(b), c, d)):
            roads.face(tri, path, [(n / 4, u / 4) for _, n, u in tri])
    return 2 * len(sides)
