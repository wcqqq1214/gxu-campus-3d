"""The two sides of the south entrance to Forestry.

The college banner and June 2026 entrance photograph show bamboo behind
the inscribed stone, a folded steel gate and dense planting. On the older
street view there is a paved, shaded cycle bay to the west. Keep the existing
palm at the outer corner and the new planting off the old front steps.
"""

import math
import random

from college_monuments import (
    bamboo,
    downlights,
    entrance,
    incised_stone,
    link_surface,
    notice,
    plate,
)
from court_garden import cycad, hedge, planter, shrub
from court_surfaces import Deck, panel, stations, tree_square
from geometry import Mesh
from south_gate import inscription

PAVE = ('ac8774', 'a57f6d', '9d7766', 'a48276', 'a98678', 'b18d79')
GRIT = ('ada598', 'aaa397', 'b1a698', 'b4a99a', 'ab9e90', 'a89e91')


def west(frame, link, pad, stone, plants, z):
    rng = random.Random(11564703)

    def cross(u, v):
        t = max(0, (u + 8.65) / 1.65)
        target = z + 0.486 - 0.058 * (v + 3.842) - 0.006 * (u + 8.65)
        if t:
            edge = (
                max(z + 0.327, link.height(-6.99, v) + 0.009)
                if v <= -4.11
                else z + 0.383 + 0.012 * v
            )
            target += t * (edge - target)
        return u, v, target

    panel(
        pad,
        stone,
        stations(-22.43, -8.65, 0.544) + [-8.2, -7.7, -7.3, -7],
        stations(-8.122, -4.114, 0.53) + stations(-4.114, -0.074, 0.55)[1:],
        cross,
        lambda i, j, a, b: (PAVE if a[0] < -10.64 else GRIT)[rng.randrange(6)],
        depth=0.674,
    )
    bay = Deck(pad)
    roots = []
    for x, y, h in [(-13.164, -2.681, 8.642), (-19.45, -2.667, 9.818)]:
        seat = tree_square(stone, x, y, bay.height(x, y) + 0.172, 1.73, 0.396)
        roots.append(frame.tree(x, y, h, 0, seat))
    stone.box(-16.192, -1.388, z + 0.273, 12.32, 1.491, 0.638, '786955')
    stone.box(-16.192, -2.086, z + 0.615, 12.32, 0.157, 0.11, 'aaa18d')
    hedge(
        plants,
        [(-22.11, -1.346, z + 0.541), (-10.446, -1.346, z + 0.541)],
        1.134,
        0.742,
    )
    for v in (-7.486, -4.809):
        bay.stripe(stone, (-21.42, v), (-10.394, v), 0.058, 'e2d6b1')
    for u in (-21.386, -15.83, -10.425):
        bay.stripe(stone, (u, -7.465), (u, -4.822), 0.052, 'ddd1b3')
    cycles = []
    for i in (0, 1, 3, 4, 5, 6, 8, 9, 10):
        u = -20.894 + i * 0.982 + rng.uniform(-0.075, 0.081)
        v = -6.031 + rng.uniform(-0.233, 0.227)
        turn = math.pi * (1.5 if i % 5 else 0.5) + rng.uniform(-0.184, 0.15)
        cycles.append(bay.parking(frame, u, v, turn, rng.randrange(5)))
    cycles.append(bay.parking(frame, -8.62, -2.13, 1.218, 3))
    # The notice next to the palm is blue with a narrow enamelled rim.
    u, v = -10.05, -7.231
    floor = bay.height(u, v)
    stone.cylinder(u, v, floor + 0.647, 0.032, 1.32, '946146', 8)
    stone.box(u, v, floor + 1.218, 0.707, 0.039, 0.376, 'ebdebe')
    stone.box(u, v - 0.023, floor + 1.218, 0.672, 0.013, 0.336, '23609a')
    stone.extend(
        inscription(
            '严禁停车',
            u,
            v - 0.036,
            floor + 1.239,
            0.549,
            0.128,
            'f0ecdc',
            False,
            flat=True,
            curve_resolution=1,
        )
    )
    stone.box(u, v - 0.036, floor + 1.111, 0.57, 0.01, 0.016, 'd5d6cc')
    # Keep the west palm in the soil between the paving and the road.
    # A low verge covers the exposed shoulder of the raised approach.
    hedge(
        plants,
        [
            (-11.597, -9.427, z + 0.723),
            (-9, -9.441, z + 0.787),
            (-7.366, -9.413, z + 0.767),
            (-7.383, -8.52, z + 0.589),
        ],
        0.821,
        0.524,
        lime=True,
    )
    hedge(
        plants,
        [
            (-22.326, -9.426, z + 0.764),
            (-17.582, -9.293, z + 0.744),
            (-13.646, -9.216, z + 0.703),
        ],
        0.742,
        0.506,
    )
    return roots, cycles


def folded_gate(m, x, y, z):
    # Stainless accordion gate seen against the back of the stone.
    for i in range(9):
        v = y + 0.242 * i
        for side in (-1, 1):
            a = x + side * 0.321
            m.line((a, v, z + 0.101), (a, v, z + 1.218), 0.023, 'bec4bc', 6)
            m.line(
                (a - 0.024, v, z + 0.083),
                (a + 0.024, v, z + 0.083),
                0.084,
                '373b36',
                10,
            )
            if i < 8:
                for h, t in ((0.262, 0.961), (0.961, 0.262)):
                    m.line((a, v, z + h), (a, v + 0.242, z + t), 0.016, '969f96', 5)
        m.line((x - 0.342, v, z + 1.214), (x + 0.342, v, z + 1.214), 0.034, 'dcdfce', 7)
    m.box(x, y - 0.04, z + 0.764, 0.613, 0.059, 0.718, '797d77')
    m.box(x, y - 0.083, z + 0.791, 0.518, 0.031, 0.477, '3e4140')


def memorial(m, plants, z):
    # An open walk around the red tile plinth. The front edge is just
    # below the incline of the existing road, the back retains the bank.
    m.box(11.181, -4.681, z + 0.306, 8.184, 7.416, 0.686, '806d58')
    m.box(11.181, -4.681, z + 0.646, 8.155, 7.361, 0.039, '735744')
    for u in (7.143, 15.215):
        m.box(u, -4.67, z + 0.675, 0.135, 7.437, 0.196, 'b5ad9c')
    for v in (-8.34, -1.022):
        m.box(11.183, v, z + 0.675, 8.092, 0.145, 0.196, 'b5ad9c')
    for i in range(9):
        for j in range(6):
            x = 8.09 + 0.412 * i
            y = -8.061 + 0.419 * j
            m.box(
                x,
                y,
                z + 0.678,
                0.406,
                0.414,
                0.092,
                PAVE[(i * 5 + j * 7 + i * j) % 6],
                bottom=False,
            )
    incised_stone(m, 9.983, -6.756, z + 0.732, forestry=True)
    folded_gate(m, 7.735, -5.274, z + 0.663)
    bamboo(plants, 9.889, -4.696, z + 0.646, 5.328, 76)
    bamboo(plants, 11.476, -4.212, z + 0.648, 4.635, 158)
    cycad(plants, 13.984, -5.884, z + 0.66, 1.459)
    cycad(plants, 12.512, -6.936, z + 0.66, 0.986)
    for i, (x, y, r) in enumerate(
        [
            (8.574, -2.13, 0.857),
            (9.506, -2.44, 0.824),
            (12.118, -2.059, 0.751),
            (14.258, -2.100, 0.888),
            (13.632, -3.861, 1.029),
            (12.541, -5.122, 0.543),
            (14.342, -7.468, 0.728),
            (13.47, -7.628, 0.432),
        ]
    ):
        shrub(plants, x, y, z + 0.641, r, 0.855 * r, lime=i % 3 == 1)
    hedge(
        plants,
        [
            (14.711, -6.178, z + 0.626),
            (14.71, -1.455, z + 0.626),
            (9.22, -1.444, z + 0.626),
        ],
        0.494,
        0.457,
        flowers=True,
    )


def portico(m, plants, lights, z):
    # Slim projecting blades up to the underside of the stone roof.
    for i in (-1, 0, 1):
        u = i * 1.12
        m.box(u, -3.439, z + 5.53, 0.159, 0.646, 1.287, 'c8ad83')
        m.box(u, -3.769, z + 5.53, 0.152, 0.028, 1.288, 'e0c9a4')
        for side in (-1, 1):
            m.box(
                side * 7.152, -1.6 + i * 0.77, z + 5.53, 0.579, 0.156, 1.287, 'd3ba92'
            )
    for h in (3.45, 3.948, 4.639, 5.073, 5.735):
        m.box(0, -3.348, z + h, 14.202, 0.023, 0.024, 'a88d65')
    for i in range(-8, 9):
        if not i:
            continue
        m.box(i * 0.88, -4.354, z + 6.138, 0.012, 0.017, 0.28, 'aa9174')
    m.box(0, -4.359, z + 6.274, 15.939, 0.036, 0.045, 'e0c7a1')
    m.box(0, -4.344, z + 6.007, 15.941, 0.022, 0.039, '866e51')
    for s in (-1, 1):
        for u in (s * 6.55, s * 4.929):
            for h in (1.144, 2.072, 2.976):
                m.box(u, -3.137, z + h, 0.769, 0.014, 0.014, 'ad9571')
            plate(
                m,
                u,
                -3.236,
                z + 2.269,
                0.352,
                1.942,
                '广西大学林学院' if u == -6.55 else '',
                silver=abs(u) < 6,
            )
            if u != -6.55:
                # Other plaques are too oblique to identify in the views.
                # Preserve their dark insets without attributing a name.
                m.box(u, -3.265, z + 2.269, 0.226, 0.009, 1.707, '5c5842')
        planter(m, plants, s * 5.504, -1.102, z + 0.603, 1.036, tall=False, lime=s > 0)
        for j in range(3):
            x = s * (2.244 + 0.767 * j)
            m.box(
                x,
                -0.096,
                z + 1.913,
                0.731,
                0.143,
                2.537,
                '363f40' if j == 0 else '48514c',
            )
            for h in (0.7, 1.626, 2.494, 3.157):
                m.box(x, -0.192, z + h, 0.779, 0.071, 0.052, '9b907c')
            m.box(x + s * 0.343, -0.19, z + 1.937, 0.043, 0.065, 2.504, 'a19a89')
    m.box(0, -0.219, z + 0.743, 4.205, 0.079, 0.166, '625b4d')
    for x in (-2.092, -1.404, -0.704, 0, 0.704, 1.404, 2.092):
        m.box(x, -0.231, z + 1.941, 0.043, 0.043, 2.711, '85857b')
    m.box(0, -0.243, z + 2.782, 4.213, 0.056, 0.061, 'bab3a2')
    notice(m, -3.685, -0.696, z + 0.61)
    downlights(m, lights, (-5.756, -2.34, 0, 2.34, 5.756), -1.588, z + 3.499, 0.157)
    for x in (-3.562, -1.167, 1.167, 3.562):
        m.box(x, -1.341, z + 3.486, 0.026, 2.582, 0.029, 'aaa08d')


def stairs(m, link, z):
    for i in range(3):
        v = -3.2 - (i + 1) * 0.3
        h = z + 0.6 - i * 0.12
        m.box(0, v - 0.009, h - 0.018, 14.023, 0.044, 0.039, 'd7cebb')
        m.box(0, v - 0.012, h - 0.048, 14.006, 0.021, 0.018, '756f61')
        for j in range(1, 14):
            m.box(j - 7, v + 0.154, h + 0.004, 0.011, 0.255, 0.011, '999385')
    # At the west end of the stair the land briefly overtops the path.
    # A tapered stone return protects that last corner.
    m.box(-6.883, -3.789, z + 0.249, 0.237, 1.222, 0.528, 'b9afa1')
    m.box(-6.883, -3.789, z + 0.531, 0.25, 1.224, 0.055, 'cbc3b3')
    for u in (-5.88, -2.936, 0, 2.936, 5.88):
        link.stripe(m, (u, -4.234), (u, -10.344), 0.017, '8b847b')
    for v in (-4.255, -7.136, -10.178):
        link.stripe(m, (-6.919, v), (6.922, v), 0.019, '8f887d')
    u, v = -3.434, -5.794

    def circle(r):
        return [
            (u + math.cos(i * math.pi / 16) * r, v + math.sin(i * math.pi / 16) * r)
            for i in range(32)
        ]

    for r, t, col in (
        (0.382, 0.014, '645c54'),
        (0.346, 0.02, '908478'),
        (0.328, 0.026, '665d55'),
    ):
        m.extend(link.patch.cut(circle(r), lambda *_: col, t, convex=True))
    for i in range(-3, 4):
        x = u + i * 0.073
        d = math.sqrt(0.309**2 - (u - x) ** 2)
        link.stripe(m, (x, v - d), (x, v + d), 0.01, '7f776b', 0.029)


def forestry(scene, b, ground):
    frame = entrance(b)
    link = link_surface(scene, frame, 'forestry')
    z = b['elevation']
    pad, stone, plants, metal, lights = [Mesh() for _ in range(5)]
    roots, cycles = west(frame, link, pad, stone, plants, z)
    stairs(stone, link, z)
    memorial(stone, plants, z)
    portico(metal, plants, lights, z)
    yield (
        'forestry-walk',
        '西侧红砖车坪',
        frame.place(pad),
        'roads',
        {'GXU_Parking': dict(cycles=cycles, island=[])},
    )
    yield (
        'forestry-stone',
        '院石、门阶和树池',
        frame.place(stone),
        'roads',
        {'GXU_CourtTrees': roots},
    )
    yield (
        'forestry-entry',
        '林院南门、金属挂牌及门廊',
        frame.place(metal),
        'buildings',
        {},
    )
    yield 'forestry-plants', '竹丛与苏铁花台', frame.place(plants), 'vegetation', {}
    yield 'forestry-lights', '林院檐下灯', frame.place(lights), 'buildings', {}
