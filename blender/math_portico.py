"""Stone returns, bronze doors and lamps at the School of Mathematics.

The 2026 welcome photo shows the east doors open and the inscription on
their west jamb. The lobby beyond, swing angle and light positions are
interpretive. Local x runs east, y is negative on the approach.
"""

import math

from court_surfaces import Frame
from geometry import Mesh

THRESHOLD = 2.83
PITCH = 2.4
COPPER = 'a47450'
BRIGHT = 'd6af7d'
DARK = '564236'


def facing(m, x, y, h, width, height, tint):
    l, r = x - width / 2, x + width / 2
    b, t = h - height / 2, h + height / 2
    m.face([(l, y, b), (r, y, b), (r, y, t), (l, y, t)], tint)


def lining(m, glass, x, open_pair):
    # Deep bronze frame, narrow safety stripe and upper access sensor.
    for side in (-1, 1):
        m.box(x + side * 0.896, -0.272, 4.121, 0.079, 0.063, 2.58, COPPER)
        m.box(x + side * 0.856, -0.308, 4.127, 0.009, 0.012, 2.556, BRIGHT)
    m.box(x, -0.273, 5.337, 1.723, 0.081, 0.164, COPPER)
    m.box(x, -0.314, 5.391, 1.712, 0.012, 0.01, BRIGHT)
    m.box(x, -0.291, 2.898, 1.722, 0.083, 0.087, DARK if open_pair else COPPER)
    m.box(x, -0.363, 5.306, 0.282, 0.098, 0.061, '303334')
    m.box(x, -0.419, 5.307, 0.097, 0.017, 0.023, '77bd92')
    if open_pair:
        # Transverse passage seen through the open pair. The depth of the
        # building shell is fixed, so only the visible returns are drawn.
        facing(glass, x, -0.190, 4.089, 1.802, 2.488, '77665a')
        facing(glass, x, -0.194, 4.885, 1.715, 0.713, 'dcd4bb')
        facing(glass, x, -0.194, 3.186, 1.715, 0.589, 'ceb194')
        facing(glass, x - 0.14, -0.198, 4.006, 0.674, 1.447, '58483d')
        for s in (-1, 1):
            facing(glass, x - 0.14 + s * 0.145, -0.204, 4.08, 0.263, 1.15, '697472')
            facing(glass, x + s * 0.681, -0.199, 4.08, 0.279, 1.599, 'beb6a4')
        for z, w in [(5.079, 0.424), (4.913, 0.204)]:
            facing(glass, x - 0.065, -0.204, z, w, 0.041, 'fcf3d7')


def leaf(m, glass, x, sign, opened):
    # Place each leaf, infill and handle together around the hinge pin.
    angle = sign * math.radians(64 if opened else 0)
    hinge = x + sign * 0.844

    def xy(u, v):
        return (
            hinge - sign * u * math.cos(angle) - v * math.sin(angle),
            -0.332 - sign * u * math.sin(angle) + v * math.cos(angle),
        )

    def piece(mesh, u, v, z, w, d, h, c):
        mesh.box(*xy(u, v), z, w, d, h, c, angle)

    for u in (0.035, 0.802):
        piece(m, u, 0, 4.112, 0.066, 0.063, 2.296, COPPER)
        piece(m, u, -0.034, 4.113, 0.012, 0.009, 2.278, BRIGHT)
    for z, h in [(3.013, 0.109), (5.201, 0.101)]:
        piece(m, 0.419, 0, z, 0.712, 0.063, h, COPPER)
        piece(m, 0.419, -0.032, z + 0.032, 0.712, 0.012, 0.01, BRIGHT)
    for i, (z, h, c) in enumerate(
        [
            (3.313, 0.502, '857662'),
            (3.753, 0.384, '877663'),
            (4.425, 0.968, '71675b'),
            (5.035, 0.254, 'a79a83'),
        ]
    ):
        tint = ('596267', '707671', '817564', 'a8997e')[i] if sign * x < 0 else c
        piece(glass, 0.417, 0, z, 0.716, 0.018, h, tint)
    # Broad low-contrast reflections broken by the mullions.
    for u, w in [(0.292, 0.024), (0.318, 0.008), (0.681, 0.059)]:
        piece(glass, u, -0.012, 4.423, w, 0.004, 0.945, '9a947e')
    for z, h in [(3.874, 0.052), (3.811, 0.012)]:
        piece(m, 0.414, -0.016, z, 0.708, 0.009, h, '728a9b')
    for z in (3.697, 4.112):
        piece(m, 0.744, -0.074, z, 0.032, 0.108, 0.037, 'b89371')
    m.line((*xy(0.744, -0.126), 3.593), (*xy(0.744, -0.126), 4.239), 0.019, 'cfb091', 8)
    for z in (3.244, 4.984):
        m.cylinder(*xy(0, 0), z, 0.022, 0.109, 'b29675', 8)


def entrance(m, glass, lights):
    for k in (-1, 0, 1):
        x = k * PITCH
        lining(m, glass, x, k == 1)
        for sign in (-1, 1):
            leaf(m, glass, x, sign, k == 1)
        # Flush ceiling light under each of the three lintels.
        m.box(x, -0.682, 5.411, 0.506, 0.274, 0.046, '837767')
        lights.box(x, -0.682, 5.384, 0.419, 0.205, 0.022, 'ffedc2')


def piers(stone, m, lights):
    # Three broad joints on each return and a dark splash course at ground.
    for i in (-1.5, -0.5, 0.5, 1.5):
        x = i * PITCH
        for k, (bottom, top) in enumerate(
            [
                (2.818, 3.011),
                (3.015, 3.624),
                (3.629, 4.229),
                (4.234, 4.828),
                (4.834, 5.428),
                (5.433, 5.591),
            ]
        ):
            colour = (
                '655647'
                if not k
                else ('d6c2a3', 'cfbb9e', 'ddc9ab')[(int(i * 2) + k) % 3]
            )
            stone.box(x, -1.012, (top + bottom) / 2, 0.552, 0.035, top - bottom, colour)
            for side in [-1, 1]:
                if abs(i) == 1.5 and i * side > 0:
                    continue
                stone.box(
                    x + side * 0.276,
                    -0.625,
                    (top + bottom) / 2,
                    0.024,
                    0.754,
                    top - bottom,
                    colour,
                )
        if abs(i) > 1:
            m.box(x, -1.083, 4.249, 0.158, 0.125, 0.498, '524338')
            lights.box(x, -1.137, 4.249, 0.123, 0.123, 0.391, 'fff1c5')
            for z in (4.041, 4.457):
                m.box(x, -1.137, z, 0.185, 0.153, 0.029, '78583c')
            for hand in (-1, 1):
                m.box(x + hand * 0.066, -1.199, 4.249, 0.012, 0.017, 0.416, '65523e')
    for side in (-1, 1):
        m.box(PITCH / 2 + side * 0.21, -1.081, 4.267, 0.018, 0.034, 2.289, '857355')
        m.box(PITCH / 2, -1.081, 4.267 + side * 1.14, 0.427, 0.034, 0.021, '857355')
    for k in range(8):
        stone.box(
            (k - 3.5) * 1.0975,
            -1.396,
            5.824,
            1.09,
            0.029,
            0.463,
            'b6a185' if k % 3 else 'bca98d',
        )
    m.box(0, -1.418, 5.614, 8.794, 0.052, 0.043, DARK)
    m.box(0, -1.46, 6.038, 8.892, 0.06, 0.025, BRIGHT)


def apron(stone, m):
    # Top and two treads follow the fixed 130 mm risers. Leave the grooves
    # and brass nosings of mathematics_walk visible above the granite.
    for step in range(3):
        edge = -1.2 - 0.32 * step
        depth = 1.04 if not step else 0.32
        top = THRESHOLD - 0.13 * step
        for i in range(14):
            x = (i - 6.5) * 0.6
            tint = ('cbbfae', 'd1c6b2', 'c6baa7')[(i * 5 + step) % 3]
            stone.box(x, edge + depth / 2, top, 0.595, depth - 0.006, 0.014, tint)
            facing(stone, x, edge - 0.012, top - 0.066, 0.595, 0.125, 'b6a795')
        if step == 0:
            for k in (-1, 0, 1):
                m.box(
                    k * PITCH, -0.197, THRESHOLD + 0.011, 1.829, 0.075, 0.011, 'b29872'
                )


def lanterns(frame, ground, m, lights):
    for s in (-1, 1):
        x, y = s * 4.311, -2.223
        z = ground(*frame.xy(x, y))
        assert 2.39 < z < 2.61
        m.box(x, y, z + 0.018, 0.153, 0.153, 0.103, '4d4a41')
        m.box(x, y, z + 0.415, 0.071, 0.071, 0.769, '4d4942')
        for a in (-1, 1):
            for b in (-1, 1):
                m.box(
                    x + a * 0.084,
                    y + b * 0.084,
                    z + 0.908,
                    0.014,
                    0.014,
                    0.315,
                    '433c34',
                )
        for h in (0.767, 1.054):
            m.box(x, y, z + h, 0.228, 0.228, 0.039, '6e5b4c')
        lights.box(x, y, z + 0.912, 0.164, 0.164, 0.263, 'f8ecca')
        m.roof(x, y, z + 1.071, 0.269, 0.269, 0.071, '574e43')


def build(b, ground, lights):
    row = next(e for e in b['form']['entrances'] if e['primary'])
    frame = Frame(*row['center'], math.radians(180 - row['bearing']))
    assert row['id'] == 'southwest-main' and row['doorFrame']['bays'] == 3
    assert abs(row['width'] - PITCH * 3) < 1e-6
    m, glass, stone, bulbs = Mesh(), Mesh(), Mesh(), Mesh()
    entrance(m, glass, bulbs)
    piers(stone, m, bulbs)
    apron(stone, m)
    lanterns(frame, ground, m, bulbs)
    lights.extend(frame.place(bulbs))
    for key, label, mesh in [
        ('entry', '铜门、立柱壁灯与两侧庭灯', m),
        ('foyer', '近景玻璃和门厅可见部分', glass),
        ('stone', '入口石材和踏板', stone),
    ]:
        yield 'math-' + key, label, frame.place(mesh), 'buildings', {}
