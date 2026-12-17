"""Animal Science's south lobby, memorial garden and approach.
Use the 2026 alumni photograph for the bilingual fascia and the older,
wider GXU view for the layout of the forecourt. Positions are approximate.
"""

import math
import random
from pathlib import Path

from animal_memorial import monument
from campus_parking import parked_car
from college_monuments import bamboo, downlights, entrance, link_surface
from court_garden import cycad, hedge, planter, shrub
from court_surfaces import Deck, panel, stations, tree_square
from geometry import Mesh
from south_gate import inscription

FONT = Path(__file__).parent / 'fonts/GXUCollegeSigns.ttf'
GREY = ('8e908e', '9d9e9b', '959993', '9a9b95', 'a7a79f', '969892')
BLUE = ('53645d', '455859', '4b5b55', '5c6966', '616f68')


def porcelain(m, lights, plants, z):
    # Clad over the earlier gold lettering with the two-line sign
    # visible in both the 2025 drill and the 2026 photograph.
    m.box(0, -0.801, z + 3.812, 13.789, 0.126, 1.386, 'd8d7cd')
    for i in range(-10, 11):
        x = i * 0.642
        m.box(x, -0.866, z + 3.812, 0.008, 0.011, 1.369, 'c3c3ba')
    for h in (3.168, 3.237, 4.472):
        m.box(0, -0.864, z + h, 13.786, 0.019, 0.016, 'b0b0a9')
    for text, h, tall in [
        ('动物科学技术学院', 4.011, 0.612),
        ('COLLEGE OF ANIMAL SCIENCE AND TECHNOLOGY', 3.488, 0.191),
    ]:
        name = inscription(
            text,
            0,
            -0.891,
            z + h,
            7.621,
            tall,
            '273441',
            False,
            font_path=FONT,
            flat=True,
            curve_resolution=2,
        )

        def extent(index):
            return max(p[index] for p in name.v) - min(p[index] for p in name.v)

        sx, sy = 7.621 / extent(0), tall / extent(2)
        name.v = [(x * sx, y, z + h + (q - z - h) * sy) for x, y, q in name.v]
        shadow = Mesh()
        shadow.v = [(x + 0.018, y + 0.013, h - 0.032) for x, y, h in name.v]
        shadow.f = name.f
        shadow.m = ['92938e'] * len(name.f)
        m.extend(shadow)
        m.extend(name)
    m.box(0, -0.037, z + 2.769, 4.866, 0.093, 0.675, '453d36')
    m.box(0, -0.086, z + 2.777, 4.653, 0.018, 0.578, '251f1c')
    for k in range(7):
        m.box(0, -0.099, z + 2.53 + 0.072 * k, 4.614, 0.009, 0.014, '392a24')
    # Mottos on the short transverse beams, no event graphics.
    for s, title in [(-1, '党建强'), (1, '发展强')]:
        m.box(s * 3.466, 0.337, z + 2.924, 2.018, 0.194, 0.407, 'd6cfc2')
        m.extend(
            inscription(
                title,
                s * 3.467,
                0.225,
                z + 2.916,
                1.091,
                0.246,
                '893a2a',
                False,
                font_path=FONT,
                flat=True,
                curve_resolution=2,
            )
        )
        m.box(s * 2.34, 0.246, z + 1.871, 0.374, 0.503, 2.641, 'c4a58a')
        for j in range(1, 6):
            m.box(
                s * 2.34, -0.014, z + 0.546 + j * 0.434, 0.373, 0.018, 0.011, '9d7c66'
            )
        m.box(s * 2.343, 2.453, z + 3.091, 0.344, 4.216, 0.208, 'd4cdc1')
        for k in range(3):
            x = s * (2.54 + k * 1.072)
            m.box(x, 4.367, z + 1.771, 1.051, 0.059, 2.429, '283739')
            for h in (0.74, 1.54, 2.452):
                m.box(x, 4.318, z + h, 1.067, 0.067, 0.048, '7e766d')
            m.box(x - s * 0.501, 4.298, z + 1.79, 0.047, 0.057, 2.449, '716755')
        for x in (s * 0.099, s * 1.176):
            m.line((x, 4.296, z + 1.357), (x, 4.296, z + 1.981), 0.022, 'b9ac86', 7)
            for h in (1.357, 1.981):
                m.line((x, 4.293, z + h), (x, 4.497, z + h), 0.02, 'b9ab86', 7)
        for j in range(4):
            u = 6.915 * s
            m.box(u * 0.948, 1.202 + j * 0.83, z + 1.936, 0.116, 0.731, 2.44, '3e403d')
        for h in (0.591, 1.264, 2.395, 2.865):
            m.box(s * 6.465, 2.575, z + h, 0.176, 3.812, 0.024, '938677')
        planter(m, plants, s * 5.67, 1.572, z + 0.552, 1.111, tall=True)
    for u in [-4.542, -1.141, 1.141, 4.542]:
        m.box(u, 2.13, z + 3.432, 0.093, 4.663, 0.205, 'c7beac')
    # The central part is open up to the underside of the existing 3.6 m slab.
    downlights(m, lights, [-3.529, 0, 3.529], -0.382, z + 3.114, 0.168)
    downlights(m, lights, [-3.498, 0, 3.498], 2.653, z + 3.588, 0.185)
    for i in range(2):
        y = -0.301 - i * 0.3
        h = z + 0.55 - 0.15 * i
        m.box(0, y - 0.012, h - 0.021, 13.897, 0.028, 0.045, 'd9d3c7')
        for j in range(-6, 7):
            m.box(j * 1.012, y + 0.139, h + 0.004, 0.014, 0.267, 0.008, '877f72')
    # Partly drawn shades behind the pilasters of the central stair hall.
    pitch = (13.894 - 0.44) / 8
    for level in range(1, 7):
        head = level * 3.3 + (3.88 if level == 5 else 2.8)
        for i in range(8):
            k = (i * i + 3 * level + i * level * 5) % 13
            if k in (0, 1, 4, 7, 10) or (level, i) in ((2, 1), (3, 6), (4, 3), (6, 5)):
                continue
            x = (i - 3.5) * pitch
            drop = (0.463, 0.972, 1.221, 1.493, 0.718)[k % 5]
            if level == 1:
                drop = min(1.299, drop)
            w = 1.344 if k % 3 else 0.645
            x += 0.37 if k % 3 == 0 else 0
            m.box(
                x,
                -0.128,
                z + head - drop * 0.5,
                w,
                0.025,
                drop,
                ('958e80', '948a7a', 'a9a69b', '787f7d')[k % 4],
            )
            m.box(x, -0.144, z + head - drop, w, 0.015, 0.029, '68604d')


def edge_planter(m, x, y, z, w, d):
    # Grey-green brick with staggered joints and a narrow bench cap.
    m.box(x, y, z - 0.201, w, d, 0.641, '374841')
    nrows = 4
    for k in range(nrows):
        h = z - 0.354 + 0.132 * k
        for s in (-1, 1):
            for length, axis in ((w, 0), (d, 1)):
                grid = stations(-length / 2, length / 2, 0.388)
                if k % 2:
                    grid = (
                        grid[:1]
                        + [(a + b) * 0.5 for a, b in zip(grid, grid[1:])]
                        + grid[-1:]
                    )
                for i, (a, b) in enumerate(zip(grid, grid[1:])):
                    width = b - a - 0.012
                    mid = (b + a) * 0.5
                    tone = BLUE[(k * 13 + i * 7 + axis + i * k) % 5]
                    if axis:
                        m.box(
                            x + s * w * 0.5,
                            y + mid,
                            h,
                            0.026,
                            width,
                            0.121,
                            tone,
                            bottom=False,
                        )
                    else:
                        m.box(
                            x + mid,
                            y + s * d * 0.5,
                            h,
                            width,
                            0.026,
                            0.121,
                            tone,
                            bottom=False,
                        )
    m.box(x, y, z + 0.113, w + 0.106, d + 0.106, 0.082, '676864')
    m.box(x, y, z + 0.137, w - 0.256, d - 0.256, 0.053, '5a5444')


def memorial_garden(pad, m, bronze, plants, link, z, frame):
    roots = []

    def top(u, v):
        edge = link.height(6.926, v) + 0.085
        soil = z + 1.049 - 0.106 * v + min(0.124, max(-0.213, (u - 12.3) * 0.054))
        # Level flagstone insert for the plinth. Retain the change of
        # grade outside the lowest step, towards the road.
        table = z + 2.092
        t = min(1, max(0, (-v - 4.4) / 2.65), max(0, (v + 12.64) / 2.33))
        deck = soil + t * (table - soil)
        return u, v, edge + (deck - edge) * min(1, max(0, (u - 6.948) / 2.336))

    def flags(i, j, a, b):
        if i % 4 == 2 and j % 4 == 1:
            return '777f80'
        return GREY[(i * i + 43 * j + i * 7 + j * i) % 6]

    panel(
        pad,
        m,
        stations(6.949, 9.284, 0.61) + stations(9.284, 17.93, 0.574)[1:],
        stations(-14.83, -12.64, 0.61)
        + stations(-12.64, -10.31, 0.58)[1:]
        + stations(-10.31, -7.05, 0.598)[1:]
        + stations(-7.05, -4.4, 0.617)[1:]
        + stations(-4.4, -0.693, 0.622)[1:],
        top,
        flags,
        depth=1.158,
    )
    terrace = Deck(pad)
    x, v = 11.19, -8.685
    monument(m, bronze, x, v, z + 2.092)
    # Planting platform behind the bronze and the smaller square in front.
    u, n = 11.786, -5.696
    edge_planter(m, u, n, z + 2.346, 4.347, 1.844)
    m.box(u, n, z + 1.833, 4.308, 1.822, 0.307, '4c5753')
    bamboo(plants, 10.618, -5.614, z + 2.489, 4.991, 275)
    bamboo(plants, 12.884, -5.607, z + 2.476, 4.18, 189)
    for x, y in [(11.71, -5.949), (13.382, -5.847), (10.07, -6.18)]:
        shrub(plants, x, y, z + 2.477, 0.558, 0.547)
    # Square green masonry plant well beside the memorial.
    u, n = 12.705, -12.925
    edge_planter(m, u, n, z + 2.754, 2.008, 1.826)
    roots.append(frame.tree(u, n, 5.976, 1, z + 2.9175))
    for u, v, h in [(8.214, -3.744, 12.33), (15.277, -3.135, 10.806)]:
        r = tree_square(m, u, v, terrace.height(u, v) + 0.256, 1.476, 0.598)
        roots.append(frame.tree(u, v, h, 2, r))
    for j in range(4):
        v = -1.41 - j * 0.642
        shrub(
            plants,
            10.223 + j * 0.982,
            v,
            terrace.height(10.223 + j * 0.982, v),
            0.946,
            1.235,
            lime=j % 3 == 0,
        )
    # Narrow row of cycles behind and east of the statue, beside the lawn.
    cycles = []
    for j in range(7):
        u, v = 16.127 + 0.044 * math.sin(j), -5.92 - j * 1.112
        cycles.append(
            terrace.parking(
                frame, u, v, math.pi * (j % 2) + 0.052 * math.cos(2 * j), (j * 3) % 5
            )
        )
    for v in (-5.13, -13.35):
        terrace.stripe(m, (14.892, v), (17.772, v), 0.044, 'dbd4b7')
    hedge(
        plants,
        [
            (14.511, v, terrace.height(14.511, v))
            for v in (-13.627, -11.86, -9.574, -7.617, -5.248)
        ],
        0.735,
        0.602,
        flowers=True,
    )
    return roots, cycles


def west(m, plants, ground, z, frame):
    x, v = -8.422, -3.394
    r = tree_square(m, x, v, z + 0.672, 1.672, 0.64)
    roots = [frame.tree(x, v, 11.744, 2, r)]
    # A second palm against the west return.
    x, v = -15.922, -2.987
    r = tree_square(m, x, v, z + 0.256, 1.632, 0.421)
    roots.append(frame.tree(x, v, 10.712, 2, r))

    def h(u, v):
        return ground(*frame.xy(u, v))

    def bloom(x, y, z, r):
        # Clouds of magenta bracts on top of each leafy crown.
        shrub(plants, x, y, z, r, 1.19 * r)
        rng = random.Random(round(abs(x) * 137))
        for i in range(108):
            a = i * 2.399
            t = rng.uniform(0.25, 1.59)
            dx = x + math.sin(a) * math.sin(t) * r * 0.964
            dy = y + math.cos(a) * math.sin(t) * r * 0.964
            dz = z + r * (0.638 + 0.473 * math.cos(t) + rng.uniform(-0.044, 0.17))
            for j in range(3):
                b = j * math.tau / 3 + a
                w = rng.uniform(0.062, 0.17)
                p = (dx, dy, dz)
                c = (dx + w * math.cos(b), dy + w * math.sin(b), dz + 0.083)
                plants.face(
                    [
                        p,
                        (c[0] - 0.067 * math.sin(b), c[1] + 0.067 * math.cos(b), c[2]),
                        (c[0], c[1], c[2] + 0.071),
                    ],
                    rng.choice(('ba2750', 'df4871', 'cf2256', 'ee7189', '972753')),
                )

    for u, v, r in [
        (-8.78, -7.329, 1.443),
        (-10.35, -6.524, 1.162),
        (-10.044, -8.301, 1.21),
        (-11.713, -6.746, 0.95),
    ]:
        bloom(u, v, h(u, v), r)
    for u in (-13.104, -18.85):
        cycad(plants, u, -5.13, h(u, -5.13), 1.476)
    hedge(
        plants,
        [(u, -8.948, h(u, -8.948)) for u in (-21, -18, -14, -12, -10.118)],
        0.862,
        0.476,
        lime=True,
    )
    return roots


def bays(slab, m, cars, frame, link, z):
    # Continue the crossfall of the existing apron. The middle span is
    # planar and reduced in pitch. Leave a clear lane east of the last car.
    def top(u, v):
        t = min(1, (v + 24.039) / 1.745, (-v - 13.663) / 3.488)
        ref = link.height(u, v)
        flat = z + 2.533 + 0.07 * u - 0.062 * (v + 20)
        return u, v, ref + 0.019 + t * (flat - ref)

    panel(
        slab,
        m,
        stations(-6.893, 6.892, 1.092),
        stations(-24.039, -22.294, 0.73)
        + stations(-22.294, -17.151, 0.869)[1:]
        + stations(-17.151, -13.663, 0.897)[1:],
        top,
        lambda i, j, a, b: ('aaaca6', 'b0aea9', 'b6b3a9', 'adada8')[
            (i + 7 * j + i * j) % 4
        ],
        depth=0.587,
    )
    deck = Deck(slab)
    seats = []
    xs = [-5.276, -2.649, 0.011, 2.642]
    for u in [s - 1.311 for s in xs] + [3.949]:
        deck.stripe(m, (u, -22.322), (u, -17.158), 0.068, 'e4ddc8')
    deck.stripe(m, (-6.558, -22.348), (3.98, -22.348), 0.07, 'e3dfcf')
    for j, col in enumerate(['ink', 'silver', 'pearl', 'blue']):
        parked_car(
            cars,
            seats,
            deck.height,
            xs[j],
            -19.792 + 0.098 * math.sin(j),
            (math.pi if j in (0, 3) else 0) + 0.013 * math.cos(j),
            col,
            hatch=j == 3,
        )
    return [
        [[round(t, 5) for t in (*frame.xy(u, v), h)] for u, v, h in row]
        for row in seats
    ]


def animal(scene, b, ground):
    from animal_wing import animal_wing

    frame = entrance(b)
    z = b['elevation']
    link = link_surface(scene, frame, 'animal')
    slab, stone, plants, metal, lights, cars = [Mesh() for _ in range(6)]
    porcelain(metal, lights, plants, z)
    bronze = Mesh()
    roots, cycles = memorial_garden(slab, stone, bronze, plants, link, z, frame)
    roots += west(stone, plants, ground, z, frame)
    seats = bays(slab, stone, cars, frame, link, z)
    for y in (-0.754, -4.134, -7.625, -11.16):
        link.stripe(stone, (-6.811, y), (6.815, y), 0.019, '887f73')
    for u in (-4.648, 0, 4.648):
        link.stripe(stone, (u, -13.562), (u, -0.782), 0.019, '847d6f')
    yield (
        'animal-walk',
        '纪念广场与斜坡车坪',
        frame.place(slab),
        'roads',
        {'GXU_Parking': dict(cycles=cycles, island=[])},
    )
    yield (
        'animal-stone',
        '王丕建先生纪念台与青砖树池',
        frame.place(stone),
        'roads',
        {'GXU_CourtTrees': roots},
    )
    yield (
        'animal-cars',
        '动科院前坪车辆',
        frame.place(cars),
        'roads',
        {'GXU_CarSeats': seats},
    )
    yield 'animal-bronze', '纪念台铜像', frame.place(bronze), 'roads', {}
    yield 'animal-entry', '双语门楣、门厅与遮帘', frame.place(metal), 'buildings', {}
    yield (
        'animal-plants',
        '三角梅、竹丛和南廊绿植',
        frame.place(plants),
        'vegetation',
        {},
    )
    yield 'animal-lights', '南门顶灯', frame.place(lights), 'buildings', {}
    yield from animal_wing(scene, b, ground)
