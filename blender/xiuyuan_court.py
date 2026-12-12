"""Remove the two footway overlays after the legacy Xiuyuan grades have settled."""

from collections import defaultdict

import numpy as np


def _crossing(triangles):
    # Follow way/1501460958 from its west end. The plaza shares grid points
    # with it, sometimes even at the same height, but no complete XYZ edges.
    edges = defaultdict(list)
    neighbors = []
    for i, triangle in enumerate(triangles.astype(np.float32)):
        a, b, c = map(tuple, triangle)
        links = []
        for u, v in ((a, b), (b, c), (c, a)):
            owners = edges[tuple(sorted((u, v)))]
            owners.append(i)
            links.append(owners)
        neighbors.append(links)

    west = triangles[:, :, 0].min(axis=1)
    pending = list(np.flatnonzero(west < 574))
    seen = np.zeros(len(triangles), dtype=bool)
    while pending:
        i = pending.pop()
        if not seen[i]:
            seen[i] = True
            for owners in neighbors[i]:
                pending.extend(owners)
    # The court starts at x=574.26. Retain the entire straddling cell up
    # to the next grid line, including its slightly quantized Draco edge.
    return seen & (west > 574.9)


def keep_faces(xyz, faces):
    """Mask over roads/path triangles, in east/north/up metres."""
    xy = xyz[faces, :2]
    x0, y0 = xy.min(axis=1).T
    x1, y1 = xy.max(axis=1).T
    # Both triangles of way/1501460956 span its full length and width.
    # The adjoining north and south stair ways end at these same stations.
    north_south = (
        (abs(x0 - 609.40) < 0.03)
        & (abs(x1 - 611.60) < 0.03)
        & (abs(y0 + 484.787) < 0.02)
        & (abs(y1 + 462.301) < 0.02)
    )
    band = (x0 > 573.3) & (x1 < 604.57) & (y0 > -477.63) & (y1 < -475.37)
    keep = ~north_south
    keep[band] = ~_crossing(xyz[faces[band]])
    return keep


def heights(x, y, z):
    # South stair toe: the native terrain reaches 26 mm above the old
    # pavement. Raise only its low SE corner, leaving the steps in place.
    corner = (
        (abs(x - 614.841) < 0.01) & (abs(y + 500.083) < 0.01) & (abs(z - 0.597) < 0.01)
    )
    return np.where(corner, 0.67, z)


def apply(roads, path):
    ids = [i for i, m in enumerate(roads.m) if m == path and len(roads.f[i]) == 3]
    faces = np.asarray([roads.f[i] for i in ids], dtype=np.int32)
    xyz = np.asarray(roads.v)
    vertices = np.unique(faces)
    x, y, z = xyz[vertices].T
    levels = heights(x, y, z)
    for i in np.flatnonzero(levels != z):
        roads.v[vertices[i]] = (float(x[i]), float(y[i]), float(levels[i]))

    removed = set(np.asarray(ids)[~keep_faces(xyz, faces)])
    retained = [i for i in range(len(roads.f)) if i not in removed]
    roads.f = [roads.f[i] for i in retained]
    roads.m = [roads.m[i] for i in retained]
    roads.face_uvs = {
        j: roads.face_uvs[i] for j, i in enumerate(retained) if i in roads.face_uvs
    }
