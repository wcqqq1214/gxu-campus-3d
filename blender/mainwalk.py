"""Build campus main-road sidewalk infill from surveyed GLB cross sections (ENU metres)."""

import json
import math
from pathlib import Path

from geometry import Mesh, tile_material

PROFILES = Path(__file__).with_name('mainwalk_profiles.json')


def walk_mesh(run, finish, curb):
    mesh = Mesh()
    rows = run['rows']
    depth = run['bedDepth']
    reverse = run['side'] == '右'
    distance = 0
    uv = []
    for index, (x, y, h, x2, y2, h2) in enumerate(rows):
        if index:
            distance += math.dist((x, y), rows[index - 1][:2])
        width = math.hypot(x2 - x, y2 - y)
        uv.extend(((distance / 0.8, 0), (distance / 0.8, width / 0.8)))
        mesh.v.extend(
            ((x, y, h), (x2, y2, h2), (x, y, h - depth), (x2, y2, h2 - depth))
        )

    def face(indices, mat):
        if reverse:
            indices = indices[::-1]
        if mat == finish:
            mesh.face_uvs[len(mesh.f)] = [uv[(i // 4) * 2 + i % 4] for i in indices]
        mesh.f.append(indices)
        mesh.m.append(mat)

    for i in range(0, len(mesh.v) - 4, 4):
        j = i + 4
        face((i, j, j + 1), finish)
        face((i, j + 1, i + 1), finish)
        face((j, i, i + 2, j + 2), curb)
        face((i + 1, j + 1, j + 3, i + 3), curb)
    i = len(mesh.v) - 4
    face((0, 1, 3, 2), curb)
    face((i + 1, i, i + 2, i + 3), curb)
    return mesh


def add_mainwalks(base, colors):
    tile_material(
        colors,
        'yucaiSidewalkAggregate',
        'yucai-sidewalk-finish.jpg',
        (0.283, 0.100, 0.082),
        roughness=0.94,
    )
    for run in json.loads(PROFILES.read_text()):
        # Regional batches retain centimetre-scale positions with normal base export settings.
        rows = run['rows']
        x, y = rows[len(rows) // 2][:2]
        name = f'site-mainwalk-{math.floor(x / 480)}-{math.floor(y / 480)}'
        if run.get('interface'):
            # Give the gym handoff its own position grid, anchored at the cut.
            name = 'site-mainwalk-' + run['interface']
        if name not in base:
            base[name] = Mesh()
        mesh = walk_mesh(run, colors['yucaiSidewalkAggregate'], colors['curb'])
        label = f'{run["id"]} {run["side"]} {run["station"]:.1f}m'
        base[name].add_part(label, mesh)
