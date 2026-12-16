"""Seasonal south-gate shade and planted edges.

References gate2026 and gate2024 show small sky-blue gabled tents in
front of the piers and clipped burgundy foliage either side. Dimensions
are illustrative. Preserve the paving, the open side routes and island.
"""

import json
import math
import random
from pathlib import Path

from geometry import Mesh

# Beside the columns, not across either gate opening or the carriageway.
GARDEN = json.loads(
    (Path(__file__).resolve().parents[1] / 'data/south-gate-garden.json').read_text()
)
CANOPIES = GARDEN['tents']


def shade(gate):
    m = Mesh()

    def bearing(x, y):
        ok, point, _, face = gate.ray_cast((x, y, 20), (0, 0, -1))
        if (
            not ok
            or gate.data.materials[gate.data.polygons[face].material_index].name
            != 'gatePavingStone'
        ):
            raise ValueError(f'South gate canopy misses stone pavement at {x, y}')
        return point.z

    for index, (x, y) in enumerate(CANOPIES):
        steel = 'ccd1cf'
        edge = '91bada'
        sky = ['75b6d5', '94c6df', '8dbed8'][index]
        half = 1.31
        corners = [
            (x + dx * half, y + dy * half)
            for dx, dy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ]
        z = max(bearing(*p) for p in corners) + 2.34
        for a, b in zip(corners, corners[1:] + corners[:1], strict=True):
            e, n = a
            floor = bearing(e, n)
            m.cylinder(e, n, floor + 0.012, 0.113, 0.04, '5d686a', 10)
            m.box(e, n, (floor + z) * 0.5, 0.046, 0.046, z - floor, steel)
            m.box(e, n, floor + 0.061, 0.079, 0.079, 0.13, '485963')
            m.box(e, n, z - 0.32, 0.073, 0.073, 0.108, '5e7b89')
            m.line((e, n, z - 0.36), (x, y, z + 0.74), 0.022, steel, 5)
            for low in (-0.08, -0.28):
                m.line((e, n, z + low), (b[0], b[1], z - 0.36 - low), 0.019, steel, 5)

            def fabric(t, lift):
                # Stitched fly: shallow scalloped edge, folds towards the hub.
                u = a[0] + (b[0] - a[0]) * t
                v = a[1] + (b[1] - a[1]) * t
                dz = lift * (0.57 + 0.26 * lift) + (
                    0.028 * math.cos(8 * math.pi * t) - 0.083 * math.sin(math.pi * t)
                ) * (1 - lift)
                return (
                    x + (u - x) * 1.076 * (1 - lift),
                    y + (v - y) * 1.076 * (1 - lift),
                    z + dz,
                )

            for k in range(20):
                u, v = k / 20, (k + 1) / 20
                left, right = fabric(u, 0), fabric(v, 0)
                m.face(
                    [
                        (p[0], p[1], p[2] - dz)
                        for p, dz in [
                            (left, 0.162),
                            (right, 0.162),
                            (right, 0),
                            (left, 0),
                        ]
                    ],
                    edge,
                )
                for s in range(5):
                    t = s / 5
                    coords = [fabric(u, t), fabric(v, t), fabric(v, t + 0.2)]
                    if s != 4:
                        coords.append(fabric(u, t + 0.2))
                    m.face(coords, sky if k % 5 else '85bfdc')
            m.line(fabric(0, 0), fabric(0, 1), 0.013, 'd7e1e6', 5)
        m.cylinder(x, y, z + 0.848, 0.038, 0.068, steel, 8)
        folding_table(m, x, y + 0.25, bearing)
        if index == 2:
            for dx in (-0.49, 0.49):
                notice(m, x + dx, y - 0.82, bearing)
    return m


def folding_table(m, x, y, bearing):
    """Small trestles under the shade, inside the four tent feet."""
    z = bearing(x, y) + 0.79
    m.box(x, y, z, 1.84, 0.68, 0.039, 'bac4ca')
    m.box(x, y, z - 0.053, 1.79, 0.64, 0.067, '536474')
    for side in (-1, 1):
        a = x + side * 0.76
        for corner in (-1, 1):
            b = y + 0.27 * corner
            foot = bearing(a, b)
            m.line((a, b, foot), (a, b, z - 0.02), 0.024, '667681')
            m.cylinder(a, b, foot + 0.037, 0.031, 0.08, '394654', 8)
            m.line((a, b, z - 0.44), (x + 0.38 * side, b, z - 0.06), 0.014, '526274')
        m.line((a, y - 0.27, z - 0.42), (a, y + 0.27, z - 0.42), 0.015, '707e86')
    m.box(x, y - 0.331, z - 0.256, 1.75, 0.018, 0.44, '75414a')


def notice(m, x, y, bearing):
    """Two folding boards beside the east tent. No copied notices or decals."""
    ground = bearing(x, y)

    def point(u, v, offset=0):
        return x + u, y - 0.25 + 0.52 * v - offset, ground + 0.11 + 1.21 * v

    for dx in (-0.398, 0.398):
        for edge in (-1, 1):
            a, b = x + dx, y + edge * 0.295
            m.line((a, b, bearing(a, b)), point(dx, 1), 0.024, 'c1c6c5')
        m.line(point(dx, 0.07), (x + dx, y + 0.289, ground + 0.21), 0.013, '556975')
    for level in (0.015, 1):
        m.line(point(-0.413, level), point(0.413, level), 0.021, 'd4d7cf')

    def sheet(u, w, v, h, offset, tint):
        m.face(
            [
                point(u, v, offset),
                point(u + w, v, offset),
                point(u + w, v + h, offset),
                point(u, v + h, offset),
            ],
            tint,
        )

    sheet(-0.393, 0.786, 0.012, 0.978, 0, 'd7dedf')
    sheet(-0.366, 0.732, 0.064, 0.898, 0.009, '327baf')
    sheet(-0.36, 0.72, 0.814, 0.132, 0.015, '22537d')
    for j in range(6):
        sheet(-0.29, 0.51 + 0.023 * (j % 3), 0.742 - j * 0.1, 0.014, 0.017, '90b6cd')


def ornamental_beds(ground):
    m = Mesh()
    rng = random.Random(202605)
    for side in (-1, 1):
        # Meandering planting on grass only. The paving is an exclusion,
        # including the sweep where the branches meet the public road.
        for j in range(39):
            y = -1271 + 0.48 * j
            x = (-396.05 if side < 0 else -354.02) + side * 0.025 * max(0.0, -1257 - y)
            if abs(y - GARDEN['standards'][int(side > 0)][1]) < 1.57:
                continue
            for row in (0, 1):
                cx = x + side * (row * 0.83 + rng.uniform(-0.1, 0.1))
                cy = y + rng.uniform(-0.1, 0.1)
                z = ground(cx, cy)
                h = 0.38 + row * 0.25
                hues = (
                    ['794045', '703d3e', '763d4e', '572e40']
                    if row == 0
                    else ['627333', '5c782f', '496637', '67863d']
                )
                m.ellipsoid(
                    cx, cy, z + h * 0.53, 0.501, 0.51, h * 0.71, rng.choice(hues), 8, 4
                )
                for _ in range(7):
                    a = rng.random() * math.tau
                    d = rng.uniform(0.13, 0.35)
                    m.ellipsoid(
                        cx + math.cos(a) * d,
                        cy + math.sin(a) * d,
                        z + h * rng.uniform(0.62, 1.11),
                        0.214,
                        0.205,
                        0.17,
                        rng.choice(hues),
                        5,
                        2,
                    )
    return m
