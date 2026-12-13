"""Planting at the sixth teaching building. Positions in local metres."""

import math

from geometry import Mesh


def _crown(mesh, x, y, z, radius, height, color):
    # Irregular shoulders, with a broad domed top and a tucked-in skirt.
    low, high = [], []
    for i, scale in enumerate((1, 0.83, 1.08, 0.91, 1.02, 0.87, 0.96)):
        angle = i * math.tau / 7 + x + y
        u = radius * scale * math.cos(angle)
        v = radius * scale * math.sin(angle)
        low.append((x + u, y + v, z + height * (scale - 1.19)))
        high.append(
            (x + 0.72 * u + 0.08 * radius, y + 0.7 * v, z + height * (1.59 - scale))
        )
    for i in range(7):
        j = (i + 1) % 7
        mesh.face([low[i], low[j], high[j], high[i]], color)
        mesh.face([high[i], high[j], (x, y, z + height)], color)
        mesh.face([low[j], low[i], (x, y, z - height * 0.91)], color)


def _leaves(mesh, x, y, z, C):
    # Two folded faces per leaf, with a raised midrib.
    for i in range(9):
        angle = i * 2.4 + x
        dx, dy = math.cos(angle), math.sin(angle)
        size = 0.44 + (i % 4) * 0.11

        def point(u, v, h):
            return (
                x + size * (u * dx - v * dy),
                y + size * (u * dy + v * dx),
                z + h * size,
            )

        root = point(0, 0, 0)
        ridge = point(0.43, 0, 0.82)
        tip = point(0.96, 0, 0.49 + 0.09 * (i % 3))
        for side in (-1, 1):
            lip = point(0.5, side * 0.16, 0.69)
            loop = [root, ridge, tip, lip]
            mesh.face(
                loop if side > 0 else loop[::-1], C['leaf3' if side > 0 else 'leaf']
            )


def court_beds(mesh, z, C, detail):
    # Keep the 8 m through route and the side door axes free.
    beds = Mesh()
    for x, y, w, d in [
        (-7.2, -0.45, 1.94, 7.6),
        (7.2, 0.25, 1.94, 7.6),
        (-34.55, -5.45, 4.75, 1.54),
        (-34.55, 4.85, 4.75, 1.54),
        (35.24, -5.15, 4.75, 1.54),
        (35.24, 5.15, 4.75, 1.54),
    ]:
        beds.box(x, y, z + 0.17, w, d, 0.4, C['sixthGranite'], bottom=False)
        beds.box(x, y, z + 0.41, w + 0.14, d + 0.14, 0.1, C['gateStone'], bottom=False)
        beds.box(x, y, z + 0.455, w - 0.44, d - 0.44, 0.07, C['grass'], bottom=False)
        if not detail:
            continue
        n = 7 if d > w else 4
        for i in range(n):
            u = i - (n - 1) / 2
            dx, dy = (0.17 * (-1) ** i, u) if d > w else (u, 0)
            _crown(
                beds, x + dx, y + dy, z + 0.68, 0.67, 0.38 + 0.07 * (i % 3), C['leaf']
            )
            _leaves(beds, x + dx, y + dy, z + 0.83, C)
    mesh.add_part('内庭 · 避开通道的种植池与石坐沿', beds)


def plaza_trees(mesh, surface, C, detail):
    trees = Mesh()
    # The 2017 photo shows staked young trees. Neither island contains a campus tree point.
    for side, x, y in [(-1, -22.35, -49.15), (1, 22.35, -52.6)]:
        z = surface(x, y)
        trees.cylinder(x, y, z + 1.78, 0.135, 3.8, C['bark'], 7, 0.075)
        for i in range(5):
            angle = i * 2.4 + side
            dx, dy = math.cos(angle), math.sin(angle)
            h = 3.6 + i * 0.35
            if detail:
                trees.line(
                    (x, y, z + 2.14 + i * 0.28),
                    (x + dx, y + dy, z + h),
                    0.055,
                    C['bark'],
                    5,
                )
            for j in range(3 if detail else 1):
                u, v = x + dx * (1.1 + j * 0.3), y + dy * (1.1 + j * 0.3)
                _crown(
                    trees,
                    u - dy * j * 0.37,
                    v + dx * j * 0.37,
                    z + h - 0.26 * j,
                    1.37 - j * 0.19,
                    1.44 - j * 0.21,
                    C[('leaf3', 'green', 'leaf')[j] if detail else 'green'],
                )
        _crown(trees, x, y, z + 5.38, 1.65, 1.46, C['green'])
        if not detail:
            continue
        for i in range(3):
            angle = i * math.tau / 3
            dx, dy = math.cos(angle), math.sin(angle)
            u, v = x + dx * 1.19, y + dy * 1.19
            trees.line(
                (u, v, surface(u, v) - 0.08),
                (x + dx * 0.08, y + dy * 0.08, z + 2.51),
                0.041,
                C['wood'],
                5,
            )
        for i in range(22):
            a = i * 2.4
            r = math.sqrt((i + 1) / 22)
            u, v = x + 2.12 * r * math.cos(a), y + 2.76 * r * math.sin(a)
            ground = surface(u, v)
            _crown(
                trees,
                u,
                v,
                ground + 0.2,
                0.74,
                0.36 + (i % 3) * 0.11,
                C['green' if i % 3 else 'leaf'],
            )
            if i % 3 == 0:
                _leaves(trees, u, v, ground + 0.34, C)
    mesh.add_part('南广场 · 双岛乔灌与支撑', trees)
