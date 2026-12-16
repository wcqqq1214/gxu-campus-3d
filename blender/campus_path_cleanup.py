"""Finish the native path mesh after pavement grading."""

import numpy as np

import west_walk_landings
import xiuyuan_court
import yucai_paving_cleanup


def tower_arcade(x, y, z):
    """Legacy footway inside the tower café, 0.40 m above the stair foot.

    Only remove the raised ring and its spur within the building. The
    exterior walk and the adjoining network retain their original grade.
    """
    return (
        (x > 236.55)
        & (x < 259.80)
        & (y > 39.10)
        & (y < 53.42)
        & (abs(z - 4.09) < 0.023)
    )


def apply(roads, path):
    xyz = np.asarray(roads.v)
    ids = [i for i, material in enumerate(roads.m) if material == path]
    triangles = [i for i in ids if len(roads.f[i]) == 3]
    faces = np.asarray([roads.f[i] for i in triangles], dtype=np.int32).reshape(-1, 3)
    keep = (
        xiuyuan_court.keep_faces(xyz, faces)
        & west_walk_landings.keep_faces(xyz, faces)
        & yucai_paving_cleanup.keep_faces(xyz, faces)
    )
    removed = {i for i, retain in zip(triangles, keep) if not retain}
    quad_ids = [i for i in ids if len(roads.f[i]) == 4]
    quads = np.asarray([roads.f[i] for i in quad_ids], dtype=np.int32).reshape(-1, 4)
    keep_quads = west_walk_landings.keep_faces(xyz, quads)
    removed.update(i for i, retain in zip(quad_ids, keep_quads) if not retain)

    arcade = tower_arcade(*xyz.T)
    removed.update(i for i in ids if np.all(arcade[list(roads.f[i])]))

    corners = np.unique(faces)
    x, y, z = xyz[corners].T
    levels = xiuyuan_court.heights(x, y, z)
    for i in np.flatnonzero(levels != z):
        roads.v[corners[i]] = (float(x[i]), float(y[i]), float(levels[i]))

    # The west landings also include clipped quads and pentagons.
    indices = np.fromiter((v for i in ids for v in roads.f[i]), dtype=np.intp)
    vertices = np.unique(indices)
    original = xyz[vertices]
    fitted = np.column_stack(west_walk_landings.fit(*original.T))
    for i in np.flatnonzero((fitted != original).any(axis=1)):
        roads.v[vertices[i]] = tuple(fitted[i])

    retained = [i for i in range(len(roads.f)) if i not in removed]
    roads.f = [roads.f[i] for i in retained]
    roads.m = [roads.m[i] for i in retained]
    roads.face_uvs = {
        j: roads.face_uvs[i] for j, i in enumerate(retained) if i in roads.face_uvs
    }
