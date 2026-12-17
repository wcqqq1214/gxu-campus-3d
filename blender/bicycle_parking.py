"""Paved bays in the Teaching 2 and Chongwen street views.

The southeast classroom views show two files of bicycles separated by a
clipped hedge and a palm. E01 facing east shows parking to the right of
the research lane. Counts, colours and exact lengths are illustrative.
Export the placement guides with the paving so the wheels use its grade.
"""

import math
import random

from geometry import Mesh

# Label, first easting, road search position, side, spaces, double-sided.
BAYS = [
    ('north', '二教 · 窗下车位', -67.4, -768, 1, 26, False),
    ('island', '二教 · 自行车绿岛', -57.95, -768, -1, 18, True),
    ('research', '崇文路 · 科研楼旁车位', -285.15, -985, -1, 16, False),
]
STEP = 0.935
DEPTH = 2.19
BED = 1.44


def edge(road, x, n, direction):
    lo, hi = 0, 5
    for _ in range(16):
        offset = (lo + hi) * 0.5
        y = n + direction * offset
        ok, pt, _, face = road.ray_cast((x, y, 16), (0, 0, -1))
        if (
            ok
            and road.data.materials[road.data.polygons[face].material_index].name
            == 'road'
        ):
            lo = offset
            z = pt.z
        else:
            hi = offset
    if not 1.25 < lo < 4:
        raise ValueError(('Changed road edge', x, n, lo))
    return n + direction * lo, z + 0.016


def bays(scene, ground):
    road = scene.objects['roads']
    rng = random.Random(258)
    for key, label, x0, n, side, count, island in BAYS:
        mesh = Mesh()
        bikes, plantings = [], []
        depth = 2 * DEPTH + BED if island else DEPTH
        stations = [edge(road, x0 + i * STEP, n, side) for i in range(count + 1)]
        for i, ((na, za), (nb, zb)) in enumerate(zip(stations, stations[1:])):
            start = x0 + i * STEP

            def point(u, v, h=0):
                return (
                    start + u * STEP,
                    na + (nb - na) * u + side * v,
                    za + (zb - za) * u + h,
                )

            def pave(lo, hi, h, material, base=None):
                corners = [
                    point(0, lo, h),
                    point(1, lo, h),
                    point(1, hi, h),
                    point(0, hi, h),
                ]
                if side < 0:
                    corners.reverse()
                mesh.face(corners, material)
                for a, b in zip(corners, corners[1:] + corners[:1], strict=True):
                    if a[0] == b[0] and not (
                        (i == 0 and a[0] == start) or (i == count - 1 and a[0] > start)
                    ):
                        continue

                    def foot(p):
                        x, y, _ = p
                        return (
                            x,
                            y,
                            ground(x, y) - 0.04 if base is None else p[2] - h + base,
                        )

                    mesh.face(
                        [a, foot(a), foot(b), b], '989183' if base is None else 'ada99c'
                    )

            pave(-0.025, depth, 0, rng.choice(('c4bfb4', 'c8c3b7', 'c3bfb5')))
            grade = (zb - za) / STEP
            if island:
                pave(DEPTH, DEPTH + BED, 0.125, 'cfccba', 0)
                pave(DEPTH + 0.12, DEPTH + BED - 0.12, 0.14, '675645', 0.125)
                if i in (1, 4, 7, 10, 13, 16):
                    plantings.append(
                        [
                            *point(0.5, depth / 2, 0.14),
                            math.atan2(nb - na, STEP),
                            grade,
                            0,
                        ]
                    )
                if i == 10:
                    plantings.append([*point(0.5, depth / 2, 0.14), 0, 0, 6.9])
            for row in range(1 + int(island)):
                if rng.random() < 0.14:
                    continue
                u = 0.5 + rng.uniform(-0.085, 0.085)
                v = row * (DEPTH + BED) + DEPTH * 0.5 + rng.uniform(-0.115, 0.115)
                heading = side * math.pi * 0.5 + rng.uniform(-0.19, 0.19)
                if (rng.random() < 0.26) != bool(row):
                    heading += math.pi
                kind = rng.choice((0, 1, 1, 1, 2))
                bikes.append(
                    [*point(u, v, 0.002), heading, grade * math.cos(heading), kind]
                )
        guides = {
            k: [[round(a, 5) for a in row] for row in rows]
            for k, rows in [('cycles', bikes), ('island', plantings)]
        }
        yield key, label, mesh, guides
