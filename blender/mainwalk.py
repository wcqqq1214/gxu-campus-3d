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
        # The two gap-fill profiles here would cross the library square.
        # Its paving runs right to the south kerb of this road (02:03 in
        # BV15V4y1u7Eo). The red walk is on the opposite side.
        if (
            run['id'] == 'way/699156914'
            and run['side'] == '右'
            and run['station'] in {654.47, 703.983}
        ):
            continue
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


GRADED_WALKS = (
    'site-mainwalk--1--2',
    'site-mainwalk--1--1',
    'site-mainwalk--2--2',
    'site-sidewalk-west-market-north',
    'site-yucai-stone-paths',
)


def seat_graded_walks(base, elevation):
    """Sample the final triangulation once, falling back to the DEM at cuts."""
    from mathutils.bvhtree import BVHTree

    from site_geometry import mesh_triangles

    terrain = base['terrain']
    surface = BVHTree.FromPolygons(
        terrain.v, [tri for tri, _ in mesh_triangles(terrain)], all_triangles=True
    )

    def ground(x, y):
        hit = surface.ray_cast((x, y, 200), (0, 0, -1), 400)[0]
        return hit.z if hit is not None else elevation(x, y)

    for name in GRADED_WALKS:
        if name in base:
            seat_graded_walk(name, base[name], ground)


def seat_graded_walk(name, mesh, ground):
    """Conform existing walks after road and dry-plot grading, in ENU metres."""
    # Grading passes can leave mutable coordinates. The edge maps use tuple keys.
    mesh.v = list(map(tuple, mesh.v))
    if name == 'site-yucai-stone-paths':
        # Preserve the grass joints. Each stone gets its own four returns.
        for face, mat in list(zip(mesh.f, mesh.m)):
            corners = [mesh.v[i] for i in face]
            feet = _edge_bed(corners, ground)
            for j, a in enumerate(corners):
                b = corners[(j + 1) % len(corners)]
                mesh.face([a, feet[j], feet[(j + 1) % len(corners)], b], mat)
        return

    # Only the confirmed way/685682497 corridor needs its deck reseated.
    # Use a common vertical displacement for all copies of each XY column.
    ceiling = {}
    for x, y, z in mesh.v:
        if name == 'site-mainwalk--1--2' and -801 < y < -738 and -305 < x < -289:
            ceiling[x, y] = max(ceiling.get((x, y), -math.inf), z)
    for i, (x, y, z) in enumerate(mesh.v):
        if (x, y) in ceiling:
            drop = max(0, ceiling[x, y] - ground(x, y) - 0.245)
            mesh.v[i] = (x, y, z - drop)

    # The north market has a higher parking aisle behind it. Keep its
    # crossfall and retaining lip, and fit only the exposed toe to the bank.
    low = {}
    for x, y, z in mesh.v:
        low[x, y] = min(z, low.get((x, y), math.inf))
    targets = {}
    for face in mesh.f:
        pts = [mesh.v[i] for i in face]
        if len({p[:2] for p in pts}) != 2:
            continue
        for a, b in zip(pts, pts[1:] + pts[:1]):
            if a[:2] == b[:2] or a[2] > low[a[:2]] or b[2] > low[b[:2]]:
                continue
            if name == 'site-mainwalk--1--1' and not (
                -480 < a[0] < 5 and -490 < a[1] < -200
            ):
                continue
            if name == 'site-mainwalk--2--2' and not (
                -540 < a[0] < -500 and -950 < a[1] < -930
            ):
                continue
            gap = _exposure(a, b, ground)
            if gap > -0.004:
                for p in (a, b):
                    targets[p] = min(targets.get(p, p[2]), p[2] - gap - 0.025)
    for i, p in enumerate(mesh.v):
        if p in targets:
            mesh.v[i] = (*p[:2], targets[p])


def _exposure(a, b, ground):
    steps = max(1, math.ceil(math.dist(a[:2], b[:2]) / 0.035))
    return max(
        z - ground(x, y)
        for x, y, z in (
            tuple(u + (v - u) * i / steps for u, v in zip(a, b))
            for i in range(steps + 1)
        )
    )


def _edge_bed(corners, ground):
    feet = [(x, y, min(z - 0.02, ground(x, y) - 0.025)) for x, y, z in corners]
    for i in range(len(feet)):
        gap = _exposure(feet[i - 1], feet[i], ground)
        if gap > -0.01:
            for j in (i - 1, i):
                x, y, z = feet[j]
                feet[j] = (x, y, z - gap - 0.02)
    return feet
