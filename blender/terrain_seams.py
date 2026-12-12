"""Make the two triangulations of a shared terrain boundary use the same stations."""

from collections import defaultdict
from math import hypot

import numpy as np


def _open_chains(xyz, triangles):
    """Return intermediate vertices on the opposite bank of a one-sided edge."""
    points = xyz[triangles]
    normals = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    # A shared tip can also belong to a retaining face. Keep its grading
    # untouched, including faces whose wall tilts up to 15 degrees from vertical.
    walls = np.abs(normals[:, 2]) < np.sin(np.deg2rad(15)) * np.linalg.norm(
        normals, axis=1
    )
    wall_vertices = set(triangles[walls].ravel())
    valid = np.flatnonzero(np.any(normals != 0, axis=1))
    ends = triangles[valid][:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
    keys = ends.min(axis=1) * np.int64(len(xyz)) + ends.max(axis=1)
    _, first, counts = np.unique(keys, return_index=True, return_counts=True)
    boundary = first[counts == 1]
    upward = boundary[normals[valid[boundary // 3], 2] > 0]
    outgoing = defaultdict(list)
    for edge in upward:
        outgoing[ends[edge, 0]].append(edge)

    for edge in upward:
        end, start = ends[edge]
        x, y = xyz[start, :2]
        dx, dy = xyz[end, :2] - [x, y]
        length = hypot(dx, dy)
        dx, dy = dx / length, dy / length
        station = 0
        vertex = start
        interior = []
        while vertex != end:
            matches = []
            for other in outgoing[vertex]:
                target = ends[other, 1]
                u, v = xyz[target, :2] - [x, y]
                along = u * dx + v * dy
                # One float32 ULP at the campus perimeter. Compare XY only
                # along the chain, but require both endpoints to match in XYZ.
                if abs(u * dy - v * dx) <= 0.00015 and station < along <= length + 1e-9:
                    matches.append((target, along))
            if len(matches) != 1:
                break
            vertex, station = matches[0]
            if vertex != end:
                interior.append((vertex, 1 - station / length))
        if vertex == end and interior:
            face = valid[edge // 3]
            if any(k in wall_vertices for k, _ in interior):
                continue
            wall_corners = wall_vertices.intersection(triangles[face])
            if wall_corners:
                # Only one endpoint may touch a wall. Axis-aligned edges stay
                # collinear on the Draco grid, but diagonal midpoints can drift.
                tip = triangles[face, (edge + 2) % 3]
                if len(wall_corners) != 1 or tip in wall_corners:
                    continue
                if len(interior) != 1 or dx == 0 or dy == 0:
                    continue
                mid = interior[0][0]
                error = xyz[mid] - (xyz[start] + xyz[end]) * 0.5
                half_ulp = 0.5 * abs(float(np.spacing(np.float32(xyz[mid, 2]))))
                if error[:2].any() or abs(error[2]) > half_ulp:
                    continue
                # Keep another open edge from losing wall protection on a rerun.
                a, b = (tip, end) if start in wall_corners else (start, tip)
                if any(ends[e, 1] == b for e in outgoing[a]):
                    continue
            yield face, edge % 3, interior[::-1]


def terrain_face_repairs(mesh):
    """Map affected source polygons to triangles and UVs before selecting export parts."""
    mesh.calc_loop_triangles()
    positions = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get('co', positions.ravel())
    indices = np.empty((len(mesh.loop_triangles), 3), np.int32)
    mesh.loop_triangles.foreach_get('vertices', indices.ravel())
    xyz, inverse = np.unique(positions, axis=0, return_inverse=True)
    xyz = xyz.astype(np.float64)
    triangles = inverse.ravel()[indices]
    splits = defaultdict(dict)
    for face, side, chain in _open_chains(xyz, triangles):
        splits[face][side] = chain

    affected = {mesh.loop_triangles[int(i)].polygon_index for i in splits}
    repairs = defaultdict(list)
    uv_data = mesh.uv_layers.active.data
    for i, tri in enumerate(mesh.loop_triangles):
        if tri.polygon_index not in affected:
            continue
        original = tuple(triangles[i])
        uvs = {k: np.array(uv_data[l].uv) for k, l in zip(original, tri.loops)}
        faces = [original]
        for side, chain in splits.get(i, {}).items():
            a, b = original[side], original[(side + 1) % 3]
            # A second side of the same original triangle can also need splits.
            parent = next(f for f in faces if a in f and b in f)
            c = next(k for k in parent if k != a and k != b)
            boundary = [a, *(k for k, _ in chain), b]
            children = [(p, q, c) for p, q in zip(boundary, boundary[1:])]
            points = xyz[children]
            u, v = points[:, 1] - points[:, 0], points[:, 2] - points[:, 0]
            if np.any(u[:, 0] * v[:, 1] <= u[:, 1] * v[:, 0]):
                continue
            faces.remove(parent)
            faces.extend(children)
            for k, t in chain:
                uvs[k] = (1 - t) * uvs[a] + t * uvs[b]
        repairs[tri.polygon_index].extend(
            ([tuple(xyz[k]) for k in face], [tuple(uvs[k]) for k in face])
            for face in faces
        )
    return repairs


def conform_native_terrain(terrain):
    """Apply the same boundary stations to editable ground before tree grounding."""
    import bpy

    obj = terrain.object(
        'terrain-seam-source', bpy.context.scene.collection, {'layer': 'terrain'}
    )
    mesh = obj.data
    try:
        repairs = terrain_face_repairs(mesh)
    finally:
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)
    for polygon, children in repairs.items():
        # Keep original polygon numbers for every other patch and UV override.
        material = terrain.m[polygon]
        for i, (xyz, uv) in enumerate(children):
            if i:
                terrain.face(xyz, material, uv)
            else:
                start = len(terrain.v)
                terrain.v.extend(xyz)
                terrain.f[polygon] = tuple(range(start, len(terrain.v)))
                terrain.face_uvs[polygon] = uv
    return len(repairs)
