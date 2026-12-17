"""Extend bare terrain to the horizon outside the surveyed DEM."""

import numpy as np

HORIZON = '远景地面 · 校外延伸'


def outer_edge(terrain):
    """Read every point of the original DEM rim, counterclockwise in plan."""
    raw = np.empty(len(terrain.data.vertices) * 3, np.float32)
    terrain.data.vertices.foreach_get('co', raw)
    pts = raw.reshape(-1, 3)
    x, y, _ = np.max(abs(pts), axis=0)
    edge = np.unique(pts[(abs(pts[:, 0]) == x) | (abs(pts[:, 1]) == y)], axis=0)
    ordered = edge[np.argsort(np.arctan2(edge[:, 1], edge[:, 0]))]
    gaps = np.linalg.norm(np.roll(ordered[:, :2], -1, axis=0) - ordered[:, :2], axis=1)
    if min(gaps) < 0.01 or max(gaps) > 25 or min(pts[:, 2]) <= -22:
        raise ValueError('Refit exterior plane to edited terrain')
    return ordered


def horizon(scene, collection):
    """Ease down to the viewer's -22 m ground outside the DEM, avoiding a
    sharp shadow below the edge. Never extend navigable or mapped surfaces."""
    import bpy

    if scene.objects.get(HORIZON):
        return
    boundary = outer_edge(scene.objects['terrain'])
    n = len(boundary)
    vertices = [tuple(p) for p in boundary]
    faces = []
    for radius, lift in [(1.05, 0.92), (1.21, 0.26), (1.37, 0.0), (0.0, 0.0)]:
        start = len(vertices)
        for i, (x, y, h) in enumerate(boundary):
            d = radius or 15000 / max(abs(x), abs(y))
            vertices.append((d * x, d * y, -22 + (h + 22) * lift))
            a, b = start + i, start + (i + 1) % n
            faces.append((a - n, a, b, b - n))
    mesh = bpy.data.meshes.new(HORIZON)
    mesh.from_pydata(vertices, [], faces)
    mesh.materials.append(bpy.data.materials['grass'])
    uv = mesh.uv_layers.new(name='米制平面纹理')
    uv.data.foreach_set(
        'uv', [v / 4 for f in faces for i in f for v in vertices[i][:2]]
    )
    mesh.polygons.foreach_set('use_smooth', [True] * len(faces))
    mesh.update()
    obj = bpy.data.objects.new(HORIZON, mesh)
    obj['source'] = 'lib/campus/scene.ts · 远景延伸面，不作为地形或通行依据'
    obj.hide_select = True
    collection.objects.link(obj)
    # Exclude the 30 km backdrop from Frame All while editing the campus.
    obj.hide_set(True)
