"""Close the gap under floating water edges with a stone revetment.

The lake-bed grading in the geodata lowers the ground around a lake, so an
unbanked water sheet floats above its own shoreline. This adds a vertical
stone wall under those open edges, from just above the water down into the
ground. Wall heights are model ties, not surveyed.
"""

import math

from mathutils.bvhtree import BVHTree

from site_geometry import mesh_triangles

CURB = 0.13  # Wall top above the water surface, matching lakes_north.
FOOT = 0.3  # Wall foot below the lowest ground sample.
MIN_GAP = 0.05  # Lower gaps are flush with the water and need no wall.
MAX_GAP = 2.5  # Taller gaps need a terrain fix, not a wall.
STEP = 5.0  # Long edges are sampled at least this often.


def _key(vertex):
    return tuple(round(value, 3) for value in vertex)


def _contains(face, x, y):
    def side(a, b):
        return (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])

    signs = [side(face[i], face[(i + 1) % 3]) for i in range(3)]
    return not (any(s < 0 for s in signs) and any(s > 0 for s in signs))


def add_revetments(base, surfaces, ids, C):
    """Add walls under the open edges of the named water surfaces.

    Returns the number of wall faces added.
    """
    water, terrain = base['water'], base['terrain']
    faces = [
        [water.v[i] for i in face]
        for face, material in zip(water.f, water.m)
        if material == C['water']
    ]
    if not faces:
        return 0
    parent = list(range(len(faces)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}
    directed = set()
    for i, face in enumerate(faces):
        for vertex in face:
            key = _key(vertex)
            if key in seen:
                parent[find(i)] = find(seen[key])
            else:
                seen[key] = i
        for a, b in ((face[0], face[1]), (face[1], face[2]), (face[2], face[0])):
            directed.add((_key(a), _key(b)))
    triangles = [indices for indices, _ in mesh_triangles(terrain)]
    ground = BVHTree.FromPolygons(terrain.v, triangles, all_triangles=True)

    def height(x, y):
        hit = ground.ray_cast((x, y, 200), (0, 0, -1), 400)[0]
        return None if hit is None else hit.z

    added = 0
    for surface_id in ids:
        surface = next(s for s in surfaces if s['id'] == surface_id)
        vertices, indices = surface['vertices'], surface['triangles']
        cx = sum(vertices[k][0] for k in indices[:3]) / 3
        cy = sum(vertices[k][1] for k in indices[:3]) / 3
        seeds = [i for i, face in enumerate(faces) if _contains(face, cx, cy)]
        if not seeds:
            raise ValueError(f'No water face covers {surface_id}')
        root = find(seeds[0])
        for i, face in enumerate(faces):
            if find(i) != root:
                continue
            area = (face[1][0] - face[0][0]) * (face[2][1] - face[0][1]) - (
                face[2][0] - face[0][0]
            ) * (face[1][1] - face[0][1])
            edges = ((face[0], face[1]), (face[1], face[2]), (face[2], face[0]))
            if area < 0:
                edges = tuple((b, a) for a, b in edges)
            for a, b in edges:
                if (_key(b), _key(a)) in directed:
                    continue
                level = a[2]
                steps = max(1, math.ceil(math.dist(a[:2], b[:2]) / STEP))
                nodes = [
                    (
                        a[0] + (b[0] - a[0]) * k / steps,
                        a[1] + (b[1] - a[1]) * k / steps,
                    )
                    for k in range(steps + 1)
                ]
                heights = [height(*node) for node in nodes]
                for k in range(steps):
                    if heights[k] is None or heights[k + 1] is None:
                        continue
                    low = min(heights[k], heights[k + 1])
                    if not MIN_GAP < level - low <= MAX_GAP:
                        continue
                    p, q = nodes[k], nodes[k + 1]
                    water.face(
                        [
                            (p[0], p[1], low - FOOT),
                            (q[0], q[1], low - FOOT),
                            (q[0], q[1], level + CURB),
                            (p[0], p[1], level + CURB),
                        ],
                        C['stone'],
                    )
                    added += 1
    return added
