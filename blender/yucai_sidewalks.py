"""Photo-fitted sidewalk additions along Junwu and Chongwen roads, in campus metres."""

import json
from bisect import bisect_right
from pathlib import Path

from geometry import Mesh, material, tile_material

NODE = 'site-yucai-sidewalks'
PROFILES = Path(__file__).with_name('yucai_sidewalk_profiles.json')
# (south, north, offset to near and far edges), metres from the curb.
# None clips an opening at the unmodified longitudinal path. Positions
# are estimates from reciprocal views, not surveyed tree coordinates.
OPENINGS = {
    'W1': [(-985.93, -984.33, 1.58, 3.18), (-977.96, -976.36, 1.22, 2.82)],
    'W2': [
        (-1039.85, -1037.60, 1.15, None),
        (-1034.45, -1032.20, 0.48, None),
        (-1030.55, -1028.30, 0.48, None),
        (-1023.50, -1021.25, 0.48, None),
        (-1012.10, -1009.95, 0.48, None),
        (-1008.25, -1006.25, 0.48, None),
        (-1006.15, -1004.15, 0.48, None),
    ],
    'E1': [
        (-1009.65, -1007.25, 0.10, None),
        (-1001.55, -999.15, 0.10, None),
        (-995.30, -994, 0.10, None),
    ],
    'E2': [],
}


def section_at(rows, norths, north):
    index = min(len(rows) - 2, bisect_right(norths, north) - 1)
    a, b = rows[index : index + 2]
    ratio = (north - a[0]) / (b[0] - a[0])
    return [v + ratio * (w - v) for v, w in zip(a[1:], b[1:])]


def sidewalk_strip(rows, openings, finish):
    # Rows store north, curb/path east, curb/path elevation, and two buried
    # skirt elevations. W1 uses a surveyed curb and an estimated rear profile.
    norths = [row[0] for row in rows]
    stations = sorted(set(norths) | {n for a, b, _, _ in openings for n in (a, b)})
    # The last column follows the existing path or W1's back edge.
    offsets = [
        0.0,
        *sorted(
            {d for _, _, near, far in openings for d in (near, far) if d is not None}
        ),
        None,
    ]
    mesh = Mesh()
    bed_heights = []
    for north in stations:
        x0, x1, z0, z1, bed0, bed1 = section_at(rows, norths, north)
        for d in offsets:
            t = 1.0 if d is None else d / abs(x1 - x0)
            mesh.v.append((x0 + t * (x1 - x0), north, z0 + t * (z1 - z0)))
            bed_heights.append(bed0 + t * (bed1 - bed0))

    rim = {}
    cols = len(offsets)
    for j, (a, b) in enumerate(zip(stations, stations[1:])):
        mid = (a + b) / 2
        cuts = [(near, far) for start, end, near, far in openings if start < mid < end]
        for col, d in enumerate(offsets[:-1]):
            if any(near <= d and (far is None or d < far) for near, far in cuts):
                continue
            low = j * cols + col
            face = (low, low + 1, low + cols + 1, low + cols)
            if rows[0][2] < rows[0][1]:
                face = face[::-1]
            mesh.f.append(face)
            for v, w in zip(face, (*face[1:], face[0])):
                if (w, v) in rim:
                    del rim[w, v]
                else:
                    rim[v, w] = True

    lower = {}
    for v, w in rim:
        for i in (v, w):
            if i not in lower:
                lower[i] = len(mesh.v)
                mesh.v.append((*mesh.v[i][:2], bed_heights[i]))
        mesh.f.append((w, v, lower[v], lower[w]))
    mesh.m = [finish] * len(mesh.f)
    # Ground and skirt textures are metre-scaled in a local frame. Small UV
    # magnitudes preserve fine aggregate at the GLB texture precision.
    for index, face in enumerate(mesh.f):
        x, y, _ = mesh.v[face[0]]
        dx = abs(mesh.v[face[1]][0] - x)
        dy = abs(mesh.v[face[1]][1] - y)
        vertical = max(face) >= len(bed_heights)
        axes = (1 if dy > dx else 0, 2) if vertical else (0, 1)
        origin = (rows[0][1], rows[0][0], 0)
        mesh.face_uvs[index] = [
            tuple((mesh.v[v][k] - origin[k]) / 0.8 for k in axes) for v in face
        ]
    return mesh


def tree_grate(rows, opening, metal):
    """Flush square open lattice in W01; leave the central root opening clear."""
    south, north, near, far = opening
    norths = [r[0] for r in rows]
    # Flat bars are tessellated into a single plane so intersections do not
    # double up. The 4 cm frame and half-metre trunk opening are estimates.
    pitch = (far - near) / 10
    grid = [0.0, 0.04]
    for k in range(1, 10):
        grid.extend((k * pitch - 0.016, k * pitch + 0.016))
    grid.extend((far - near - 0.04, far - near))
    mesh = Mesh()
    for v in grid:
        y = min(north, south + v)
        x0, x1, z0, z1, _, _ = section_at(rows, norths, y)
        for u in grid:
            t = (near + u) / abs(x1 - x0)
            mesh.v.append((x0 + t * (x1 - x0), y, z0 + t * (z1 - z0) - 0.008))
    cols = len(grid)
    for j in range(cols - 1):
        for i in range(cols - 1):
            if i % 2 and j % 2:
                continue
            if (
                0.55 < (grid[i] + grid[i + 1]) / 2 < 1.05
                and 0.55 < (grid[j] + grid[j + 1]) / 2 < 1.05
            ):
                continue
            k = j * cols + i
            mesh.f.append((k + cols, k + cols + 1, k + 1, k))
            mesh.m.append(metal)
    return mesh


def add_yucai_sidewalks(base, colors):
    if NODE in base:
        return
    tile_material(
        colors,
        'yucaiSidewalkAggregate',
        'yucai-sidewalk-finish.jpg',
        (0.283, 0.100, 0.082),
        roughness=0.94,
    )
    mesh = Mesh()
    for name, rows in json.loads(PROFILES.read_text()).items():
        segment = sidewalk_strip(rows, OPENINGS[name], colors['yucaiSidewalkAggregate'])
        if name == 'W1':
            grate_color = 'yucaiSidewalkGrate'
            if grate_color not in colors:
                colors[grate_color] = material(
                    grate_color, (0.062, 0.174, 0.119), 0.81, 0.18
                )
            for opening in OPENINGS[name]:
                segment.extend(tree_grate(rows, opening, colors[grate_color]))
        mesh.add_part(name, segment)
    base[NODE] = mesh
