"""Liberal Arts light well within OSM relation 11970573.

Amap B030305431, 2024-07-03, photograph 2 (2a6cf62affaec329af99e1a100ee53b8)
shows an open painted floor with dark grated drains, pale gallery tiles,
white parapets, barred windows and red doors. Keep the court open.
Position, colours and bay counts are estimates. Preserve the wall openings
and the narrower western return. No photograph is used as a texture.
"""

import math

from court_surfaces import Frame, stations
from geometry import Mesh

# x is east from the re-entrant corner; y is north from the court axis.
WEST, EAST = -16.205, 26.91
NORTH, SOUTH, RETURN = 4.66, -4.66, -2.418
DRAIN = 2.945
IVORY = 'e6e1d6'
PALE = 'd6d1c6'


def slab(m, x0, x1, y0, y1, z, tint):
    m.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], tint)


def walkway(m, x0, x1, y0, y1, z):
    xs, ys = stations(x0, x1, 0.75), stations(y0, y1, 0.68)
    shades = ('dad0bf', 'd8cebb', 'ded4c3', 'd8cebe')
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        for j, (c, d) in enumerate(zip(ys, ys[1:])):
            slab(m, a, b, c, d, z, shades[(i + j * 3 + i // 5) % 4])
            if i:
                slab(m, a - 0.005, a + 0.005, c, d, z + 0.003, 'ab9e8f')
    for t in ys[1:-1]:
        slab(m, x0, x1, t - 0.006, t + 0.006, z + 0.003, 'afa899')


def floor(m, z):
    # The recess is dry in the model. Rain and puddles are transient.
    m.box(13.46, 0, z - 0.107, 26.97, 9.38, 0.21, '938980', bottom=False)
    m.box(WEST / 2, 1.12, z - 0.106, -WEST + 0.046, 7.12, 0.208, 'a69e8f', bottom=False)
    walkway(m, WEST, 0, RETURN, NORTH, z + 0.035)
    walkway(m, 0, EAST, -4.66, -3.095, z + 0.035)
    walkway(m, 0, EAST, 3.095, 4.66, z + 0.035)
    walkway(m, 24.94, EAST, -3.095, 3.095, z + 0.035)
    walkway(m, 0, 0.39, -3.095, 3.095, z + 0.035)
    xs = stations(0.39, 24.94, 1.56)
    ys = stations(-DRAIN, DRAIN, 1.1)
    colors = ('77a99d', '75a79a', '76a89c', '75a698', '73a599')
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        for j, (c, d) in enumerate(zip(ys, ys[1:])):
            slab(m, a, b, c, d, z, colors[(i * 7 + j * 3 + i * j + j // 3) % 5])
    for side in (-1, 1):
        y = side * (DRAIN + 0.075)
        m.box(12.665, y, z + 0.008, 24.55, 0.15, 0.032, '404743')
        m.box(12.665, y + side * 0.07, z + 0.018, 24.55, 0.025, 0.034, '686d65')
        for x in stations(0.45, 24.88, 0.122):
            slab(m, x - 0.019, x + 0.019, y - 0.058, y + 0.058, z + 0.029, '777970')
    # Close both short changes of level down to the painted floor.
    for x in (0.39, 24.94):
        m.box(x, 0, z + 0.012, 0.017, 6.19, 0.045, 'b6ae9e')


def door(m, x, wall, side, h, *, paired=False):
    """Frame with a small dark transom and panelled wooden leaves."""
    w = 1.74 if paired else 0.98

    def part(dx, n, z, b, d, t, c):
        m.box(x + dx, wall - side * n, h + z, b, d, t, c, bottom=False)

    part(0, 0.148, 1.255, w + 0.113, 0.156, 2.51, '512826')
    part(0, 0.238, 2.291, w - 0.046, 0.035, 0.301, '352c2b')
    for j in range(1 if not paired else 2):
        span = (w - 0.045) / (2 if paired else 1)
        u = (j - 0.5) * span if paired else 0
        part(
            u, 0.24, 1.045, span - 0.012, 0.065, 2.06, '78342c' if paired else '652e29'
        )
        if h < 6.0:
            for v, t in ((0.474, 0.56), (1.419, 1.01)):
                part(u, 0.281, v, span - 0.19, 0.031, t, '492928')
                part(u, 0.304, v, span - 0.259, 0.025, t - 0.092, '79382f')
            part(
                u + (-1 if j == 0 else 1) * 0.36,
                0.34,
                1.032,
                0.045,
                0.081,
                0.176,
                'c6b797',
            )
        part(w / 2 + 0.289, 0.154, 2.06, 0.35, 0.061, 0.204, '614b36')


def gallery(m, x0, x1, y, side, z, levels, spacing, centers):
    """Cantilevered galleries aligned with the six existing window courses."""
    mid = (x0 + x1) / 2
    length = x1 - x0

    # Inward distance from the surveyed wall face.
    def run(lo, hi, h, t, c):
        m.box(mid, y - side * (lo + hi) * 0.5, h, length, hi - lo, t, c)

    run(-0.014, 0.112, z + 0.438, 0.812, 'bdbbb0')
    run(0.11, 0.128, z + 0.108, 0.109, 'a19281')
    # Light render between the original paired windows. The nearer model
    # has 32 cm deep frames. Keep the grilles in front at both distances.
    for a, b in zip(
        [x0] + [u + 1.13 for u in centers], [u - 1.13 for u in centers] + [x1]
    ):
        m.box(
            (a + b) / 2,
            y - side * 0.025,
            z + 9.88,
            b - a,
            0.093,
            18.07,
            'ede7dd',
            bottom=False,
        )
    for k in range(levels):
        run(-0.016, 0.068, z + k * spacing + 2.806, 0.448, 'e7e2d9')
        if k:
            run(-0.018, 0.07, z + k * spacing + 0.364, 0.78, 'e9e4de')
    # First-storey window grilles only. Reuse the original panes behind them.
    for u in centers:
        if y == SOUTH and abs(u - 12.56) < 2.22:
            continue
        for end in (-1, 1):
            m.box(
                u + end * 0.994,
                y - side * 0.21,
                z + 1.742,
                0.032,
                0.299,
                1.75,
                'afa99d',
            )
        for x in [u + 0.159 * j for j in range(-6, 7)]:
            m.box(
                x,
                y - side * 0.371,
                z + 1.742,
                0.021,
                0.026,
                1.75,
                'aaa99f',
                bottom=False,
            )
        for height in (0.865, 1.699, 2.613):
            m.box(u, y - side * 0.372, z + height, 2, 0.036, 0.036, '9c9b94')
    for k in range(1, levels + 1):
        top = z + k * spacing
        roof = k == levels
        run(-0.032, 1.61, top - 0.141, 0.233, PALE if roof else 'ddd9cf')
        run(1.49, 1.645, top - 0.197, 0.229, 'c7c5bc')
        if not roof:
            run(1.491, 1.622, top + 0.405, 0.889, IVORY)
            run(1.452, 1.676, top + 0.894, 0.11, 'f3eee4')
            run(1.637, 1.652, top - 0.039, 0.046, 'aaa89f')
        else:
            run(1.472, 1.676, top + 0.018, 0.109, 'd5d3c8')
        for i, x in enumerate(centers):
            m.box(x - 1.64, y - side * 0.8, top - 0.328, 0.195, 1.581, 0.166, PALE)
            if k <= 2 and i % 2 == 0:
                m.cylinder(x, y - side * 0.86, top - 0.281, 0.123, 0.053, 'aaa8a2', 10)
                m.cylinder(x, y - side * 0.86, top - 0.314, 0.107, 0.024, 'fff3d9', 10)
        # Dark door heads remain visible above the solid parapet.
        for i, (a, b) in enumerate(zip(centers, centers[1:])):
            x = (a + b) / 2
            if k == 1 and side == -1 and abs(x - 12.56) < 3.6:
                continue
            if k > 1 or i % 2 == 0:
                door(m, x, y, side, top - spacing + 0.035)
    # Joints and the underside conduit along the gallery.
    run(0.166, 0.199, z + 2.815, 0.041, 'bcb9b1')
    for x in centers[1::2]:
        m.box(x, y - side * 1.747, z + 2.91, 0.282, 0.178, 0.171, '46484b')
        m.box(x, y - side * 1.845, z + 2.914, 0.235, 0.021, 0.125, 'c6c7bd')


def atrium(b):
    ring = b['polygons'][0][1]
    if len(ring) != 7 or math.dist(ring[2], (-73.729, -796.951)) > 0.04:
        raise ValueError('Review the Liberal Arts courtyard survey')
    levels = int(b['levels'])
    z = b['elevation'] + 0.097
    axis = Frame(
        ring[2][0],
        ring[2][1] - SOUTH,
        math.atan2(ring[3][1] - ring[2][1], ring[3][0] - ring[2][0]),
    )
    deck = Mesh()
    floor(deck, z)
    m = Mesh()
    for a, c, y, s, bays in (
        (WEST, EAST, NORTH, 1, 10),
        (0, EAST, SOUTH, -1, 6),
        (WEST, 0, RETURN, -1, 4),
    ):
        gallery(
            m,
            a,
            c,
            y,
            s,
            z,
            levels,
            b['height'] / levels,
            [a + (i + 0.5) * (c - a) / bays for i in range(bays)],
        )
    # The return of the south gallery and the entrance threshold.
    for k in range(1, levels + 1):
        top = z + k * b['height'] / levels
        m.box(0.791, -2.74, top - 0.14, 1.618, 3.19, 0.231, 'dedad0')
        if k < levels:
            m.box(1.539, -2, top + 0.40, 0.132, 2.24, 0.89, IVORY)
            m.box(1.539, -2, top + 0.89, 0.204, 2.27, 0.115, 'f3eee4')
    # Dark reveals of the south entrance line up with the existing outer portal.
    for i in range(4):
        u = 12.56 + (i - 1.5) * 1.025
        m.box(u, SOUTH + 0.221, z + 1.42, 1.022, 0.187, 2.781, '424346')
        m.box(u, SOUTH + 0.328, z + 1.492, 0.956, 0.033, 2.417, '505759')
        m.box(u - 0.481, SOUTH + 0.353, z + 1.403, 0.047, 0.068, 2.769, 'a89980')
        m.box(u, SOUTH + 0.362, z + 1.253, 0.994, 0.031, 0.074, 'c5bcac')
    m.box(12.56, SOUTH + 0.334, z + 2.78, 4.17, 0.164, 0.13, '776550')
    # Centre the notice board on the sixth pier, clear of the grilles and doors.
    board = WEST + 6 * (EAST - WEST) / 10
    m.box(board, NORTH - 0.159, z + 1.55, 1.58, 0.193, 1.08, '9a4237')
    for i in range(4):
        m.box(
            board + (i - 1.5) * 0.35,
            NORTH - 0.275,
            z + 1.48,
            0.305,
            0.028,
            0.678,
            'e7d9be',
        )
    yield (
        'yulin-atrium',
        '文学院天井 · 回廊、木门与窗栏',
        axis.place(m),
        'buildings',
        {},
    )
    yield 'yulin-floor', '文学院天井 · 场地与两侧沟盖', axis.place(deck), 'roads', {}
