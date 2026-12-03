"""West gym forecourt from the east curb of Rongjiang Road to the hall and pool."""

import json
from bisect import bisect_right
from pathlib import Path

from geometry import material, tile_material

PROFILE = Path(__file__).with_name('west_gym_apron.json')
# Heights at the stair-side and wall-side edges of the original near-building
# grade strip, relative to the 3.09 m stadium datum.
GRADE = [
    (-394, -0.28, -0.09),
    (-381, -0.16, -0.04),
    (-375, -0.10, -0.01),
    (-353, 0.22, 0.13),
    (-332, 0.33, 0.18),
    (-309, 0.38, 0.20),
    (-293, 0.39, 0.21),
    (-274, 0.37, 0.20),
    (-255, 0.19, 0.12),
    (-247, 0.16, 0.14),
]


def sample(rows, axis, pos):
    j = min(len(rows) - 1, max(1, bisect_right([p[axis] for p in rows], pos)))
    a, b = rows[j - 1 : j + 1]
    t = (pos - a[axis]) / (b[axis] - a[axis])
    return [x + t * (y - x) for x, y in zip(a, b)]


def west_apron(mesh, colors, z):
    profile = json.loads(PROFILE.read_text())
    tile_material(colors, 'gymPavers', 'west-gym-pavers.png', (1, 1, 1), 0.85)
    if 'gymApronEdge' not in colors:
        colors['gymApronEdge'] = material('gymApronEdge', (0.31, 0.29, 0.26), 0.89)
    curb, wells = profile['curbENU'], profile['treeWellsEN']
    # Decoded south cap of the mainwalk donor 12e8f0b7, N=-394 m.
    curb_x, curb_h = -136.9393157959, 3.0870761871
    road_east, walk_h = -133.9390716553, 2.9525184631
    wall = -124.95
    # Sampled stair stubs/landing remain at their own site grade. Most of the
    # crossfall to the street is taken up outside the line of the stair.
    cheek = -131.64

    def row(n):
        e, _, edge_z = sample(curb, 1, n)
        _, low, high = sample(GRADE, 0, n)
        at_cheek = z + low + (high - low) * (cheek + 133.86) / (wall + 133.86)

        def point(x):
            if x >= cheek:
                h = at_cheek + (z + high - at_cheek) * (x - cheek) / (wall - cheek)
            else:
                h = edge_z + (at_cheek - edge_z) * (x - e) / (cheek - e)
            # Match the end of the independently clipped 3 m public sidewalk.
            if n < -390:
                t = (x - curb_x) / (road_east - curb_x)
                south = (
                    curb_h + (walk_h - curb_h) * t
                    if x <= road_east
                    else walk_h
                    + (z + high - walk_h) * (x - road_east) / (wall - road_east)
                )
                w = (-390 - n) / 4
                h = (1 - w) * h + w * south
            return (x, n, h)

        return [point(x) for x in (e, road_east, -133.49, -132.21, cheek, wall)]

    ys = sorted(
        {n for _, n, _ in curb}
        | {n for n, _, _ in GRADE}
        | {-390.0}
        | {n + d for _, n in wells for d in (-0.71, 0.71)}
    )
    rows = [row(n) for n in ys]

    def skirt(a, b, depth, finish):
        mesh.face(
            [(a[0], a[1], a[2] - depth), (b[0], b[1], b[2] - depth), b, a], finish
        )

    for a, b in zip(rows, rows[1:]):
        center = (a[0][1] + b[0][1]) / 2
        for j in range(len(a) - 1):
            if j == 2 and any(abs(n - center) < 0.71 for _, n in wells):
                continue
            mesh.face([a[j], a[j + 1], b[j + 1]], colors['gymPavers'])
            mesh.face([a[j], b[j + 1], b[j]], colors['gymPavers'])
        skirt(b[0], a[0], 0.78, colors['gymApronEdge'])
        skirt(a[-1], b[-1], 0.30, colors['gymApronEdge'])
    # Only the mainwalk owns the shared south cap. Keep the exposed curb-side
    # sliver. Allow half a far-LOD Draco cell so rounding cannot reintroduce
    # coincident wall faces. The paving vertices keep their original positions.
    south = rows[0]
    half_cell = (ys[-1] - ys[0]) / (2 * (2**15 - 1))

    west_e = curb_x - half_cell
    west_u = curb_h + (walk_h - curb_h) * (west_e - curb_x) / (road_east - curb_x)
    west_end = (west_e, south[0][1], west_u)
    # Keep the original minimum U of this material, which anchors Draco's grid.
    east_start = (road_east + half_cell, south[1][1], south[1][2])
    skirt(south[0], west_end, 0.78, colors['gymApronEdge'])
    for edge in ([east_start, *south[2:]], rows[-1][::-1]):
        for a, b in zip(edge, edge[1:]):
            skirt(a, b, 0.78, colors['gymApronEdge'])
    for _, n in wells:
        # Keep the hole and its planted surface disjoint from the paving mesh.
        lower, upper = row(n - 0.71), row(n + 0.71)
        rim = [lower[2], lower[3], upper[3], upper[2]]
        for a, b in zip(rim, rim[1:] + rim[:1]):
            skirt(b, a, 0.09, colors['gymApronEdge'])
        soil = [(x, y, h - 0.085) for x, y, h in rim]
        mesh.face(soil, colors['green'])
