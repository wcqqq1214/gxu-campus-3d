"""Close surveyed gaps under paving on the baked grass mesh."""

from pathlib import Path

import numpy as np


def _vertices(attrs, points):
    # UV distinguishes coincident corners on different sides of a wall.
    pos, uv = attrs['POSITION'], attrs['TEXCOORD_0']
    slots = {tuple(row): i for i, row in enumerate(points)}
    indices = np.full(len(points), -1)
    for i in np.flatnonzero(np.isin(pos[:, 0], points[:, 0])):
        slot = slots.get((*pos[i], *uv[i]))
        if slot is not None:
            if indices[slot] >= 0:
                raise ValueError(f'Ambiguous paving corner at {pos[i]}')
            indices[slot] = i
    missing = np.flatnonzero(indices < 0)
    if len(missing):
        raise ValueError(f'Missing paving corner at {points[missing[0], :3]}')
    return indices


def _parents(faces, count, vertices, parents, banks):
    # Accept cyclic reordering only. Inspect just the faces touching two known corners.
    known = np.zeros(count, bool)
    known[vertices] = True
    pending = set(map(tuple, vertices[banks]))
    targets = set(map(tuple, vertices[parents]))
    remove = []
    for i in np.flatnonzero(known[faces].sum(axis=1, dtype=np.uint8) >= 2):
        a, b, c = faces[i]
        for tri in ((a, b, c), (b, c, a), (c, a, b)):
            pending.discard(tri[:2])
            if tri in targets:
                targets.remove(tri)
                remove.append(i)
    if pending or targets:
        raise ValueError('Paving boundary or parent face changed')
    return remove


def close_paving_gaps(attrs, faces):
    """Reuse the original corners for splits and append only the new paving surface."""
    with np.load(Path(__file__).with_suffix('.npz')) as data:
        count = len(attrs['POSITION'])
        vertices = _vertices(attrs, data['points'])
        remove = _parents(faces, count, vertices, data['parents'], data['banks'])

        # Align the three short-bank corners to the opposite edge before tiling.
        seam = _vertices(attrs, data['seam_points'])
        yzv = data['seam_yzv']
        attrs['POSITION'][seam, 1:] = yzv[:, :2]
        attrs['TEXCOORD_0'][seam, 1] = yzv[:, 2]

        # Smooth corners follow the current bake. Walls have separate flat normals and UVs.
        normals = attrs['NORMAL'][vertices[data['sources']]]
        smooth = (normals * data['weights'][:, :, None]).sum(axis=1)
        smooth /= np.linalg.norm(smooth, axis=1)[:, None]
        corners = data['corners']
        attrs['POSITION'] = np.vstack((attrs['POSITION'], corners[:, :3]))
        attrs['TEXCOORD_0'] = np.vstack((attrs['TEXCOORD_0'], corners[:, 3:]))
        attrs['NORMAL'] = np.vstack((attrs['NORMAL'], smooth.astype('f'), data['flat']))

        local = np.concatenate((vertices, count + np.arange(len(corners))))
        added = local[data['triangles']].astype(faces.dtype)
        return np.vstack((np.delete(faces, remove, axis=0), added))
