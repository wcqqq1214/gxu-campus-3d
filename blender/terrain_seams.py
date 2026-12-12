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


# Directed ground edges measured in EN metres and their interior station counts.
# Round only for lookup. Work on the same float32 coordinates as Mesh.object.
_NORTH_PATH = ((98.450, 1173.082), (112.514, 1171.401))
_GROUND_EDGES = {
    ((-44.302, 603.215), (-39.380, 608.119)): 13,
    ((-13.011, -902.371), (-12.670, -882.754)): 2,
    # Split the diagonal before the adjoining side of the same triangle.
    ((232.452, 25.312), (228.625, 19.617)): 2,
    ((236.279, 25.312), (232.452, 25.312)): 1,
    ((230.563, 22.500), (233.587, 27.000)): 1,
    ((590.698, -117.701), (585.671, -103.092)): 1,
    ((236.279, 19.617), (241.800, 24.050)): 4,
    ((-78.760, 665.072), (-76.791, 666.970)): 4,
    ((-84.492, 686.489), (-82.581, 686.522)): 2,
    ((651.737, -76.505), (652.581, -58.850)): 1,
    ((-109.279, 745.437), (-108.194, 741.718)): 1,
    ((-200.591, 985.987), (-201.822, 984.271)): 1,
    _NORTH_PATH: 1,
}
# These strips are covered before quantization. Only split the temporary mesh.
_EXPORT_EDGES = {
    ((95.000, 292.500), (93.750, 291.250)): 2,
    ((-112.356, 750.218), (-109.279, 745.437)): 1,
    ((-106.044, 739.832), (-109.701, 734.227)): 8,
}


def _measured_chains(vertices, faces, rules):
    # Limit auxiliary storage to the measured strips, even on the campus mesh.
    bands = defaultdict(list)
    for (x, y), (u, v) in rules:
        for row in range(int(min(y, v)) - 1, int(max(y, v)) + 2):
            bands[row].append((min(x, u) - 0.01, max(x, u) + 0.01))
    local = {
        k: tuple(map(float, np.float32(p)))
        for k, p in enumerate(vertices)
        if int(p[1]) in bands and any(a <= p[0] <= b for a, b in bands[int(p[1])])
    }
    keys = {k: (round(x, 3), round(y, 3)) for k, (x, y, _) in local.items()}
    corners = {}
    parents = {}
    for i, face in enumerate(faces):
        if len(face) != 3:
            continue
        a, b, c = face
        if a not in local and b not in local and c not in local:
            continue
        x, y, z = np.float32([vertices[k] for k in face]).astype(float)
        n = np.cross(y - x, z - x)
        if n[2] <= 0.9 * np.linalg.norm(n):
            continue
        for u, v in ((a, b), (b, c), (c, a)):
            if u in local:
                corners[local[u]] = u
                edge = keys[u], keys.get(v)
                if edge in rules:
                    parents[edge] = i, u, v

    for edge, count in rules.items():
        if edge not in parents:
            continue
        i, a, b = parents[edge]
        start = np.array(local[a])
        d = local[b] - start
        length2 = d[:2] @ d[:2]
        # Only the surveyed path midpoint sits 11.5 mm below its long edge.
        height_limit = 0.012 if edge == _NORTH_PATH else 0.00015
        chain = []
        for p, k in corners.items():
            if p in (local[a], local[b]):
                continue
            offset = p - start
            t = (offset[:2] @ d[:2]) / length2
            if 0 < t < 1:
                dx, dy, dz = offset - t * d
                if hypot(dx, dy) < 0.00015 and abs(dz) < height_limit:
                    chain.append((t, k))
        if len(chain) == count:
            yield i, a, b, sorted(chain)


def conform_measured_edges(vertices, faces, uvs, owners, *, export=False):
    """Split graded ground in place. Owners are materials or export source faces."""
    rules = _GROUND_EDGES | _EXPORT_EDGES if export else _GROUND_EDGES
    changed = set()
    for i, a, b, chain in _measured_chains(vertices, faces, rules):
        c = next(k for k in faces[i] if k != a and k != b)
        boundary = [a, *(k for _, k in chain), b]
        children = [(u, v, c) for u, v in zip(boundary, boundary[1:])]
        xyz = np.float32([[vertices[k] for k in f] for f in children]).astype(float)
        if np.any(np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0])[:, 2] <= 0):
            continue
        if export or i in uvs:
            values = uvs[i]
        else:
            values = [np.float32(vertices[k])[:2] / 4 for k in faces[i]]
        uv = dict(zip(faces[i], np.asarray(values, float)))
        for t, k in chain:
            uv[k] = (1 - t) * uv[a] + t * uv[b]
        for j, child in enumerate(children):
            values = [tuple(uv[k]) for k in child]
            if j:
                faces.append(child)
                owners.append(owners[i])
                if export:
                    uvs.append(values)
                else:
                    uvs[len(faces) - 1] = values
            else:
                faces[i] = child
                uvs[i] = values
        changed.add(i)
    return len(changed)


# East road, ENU metres. Northing, east shoulder offset, four measured levels.
_EAST_BED = (
    (40.1, 1.1, 0.010881203, 0.19690572, 0.22184128, 0.08404662),
    (44.0, 1.25, 0.11262182, 0.28728017, 0.31472757, 0.20464958),
    (52.0, 1.55, 0.13648786, 0.2900164, 0.31677487, 0.21676987),
    (64.0, 1.85, 0.13478252, 0.29134852, 0.3161542, 0.21422301),
    (76.0, 2.15, 0.13478252, 0.2893401, 0.31010392, 0.20581853),
    (80.0, 1.2, 0.13559067, 0.28912678, 0.31228453, 0.21346049),
    (88.0, 1.2, 0.1356536, 0.2892828, 0.31379116, 0.21461512),
    (96.0, 1.2, 0.13578868, 0.28959814, 0.31491295, 0.21509996),
    (100.0, 1.2, 0.13585591, 0.2897876, 0.31530178, 0.21515475),
    (104.0, 1.2, 0.13589089, 0.28982258, 0.3149264, 0.21525785),
    (108.0, 1.3, 0.120925866, 0.27485755, 0.30011272, 0.20036246),
    (112.0, 1.4, 0.0059981574, 0.17005433, 0.19529907, 0.06546707),
    (114.0, 1.4, -0.1139838, 0.010072377, 0.03548416, -0.08451584),
)


def add_east_bed(terrain, grass):
    """Keep the lower channel and its walls intact beneath the graded roadbed."""
    points = []
    for north, right, *levels in _EAST_BED:
        axis = 629.25 - 0.031 * (north - 98)
        offsets = (-0.91, -0.63, right, right + 0.32)
        points.extend((axis + dx, north, z) for dx, z in zip(offsets, levels))
    points = list(map(tuple, np.float32(points).tolist()))
    existing = {tuple(p) for p in terrain.v if 40 <= p[1] <= 114 and 627 <= p[0] <= 633}
    if existing.issuperset(points):
        return

    start = len(terrain.v)
    terrain.v.extend(points)
    for row in range(0, len(points) - 4, 4):
        for a in range(row, row + 3):
            for face in ((a, a + 1, a + 5), (a, a + 5, a + 4)):
                terrain.face_uvs[len(terrain.f)] = [
                    (points[k][0] / 4, points[k][1] / 4) for k in face
                ]
                terrain.f.append(tuple(start + k for k in face))
                terrain.m.append(grass)
