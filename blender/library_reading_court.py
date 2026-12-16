"""彤书屋·漓江书院. Open reading court below the library's east return.

The operator's exterior view and the opening photographs show a low curving
stage, a glazed corner and a tiered outdoor reading area facing the windows.
Plan extent follows the aerial and the surveyed L-shaped recess. Heights,
tread count and letter spacing are fitted estimates. Only the shopfront
depth visible from this court is represented.
"""

import math
from pathlib import Path

from court_garden import planter
from court_surfaces import open_tree_wells, panel, rail, stations, tree_square
from geometry import Mesh
from library_excavation import EAST, NORTH
from south_gate import inscription

LANDING = 3.94
RISE = 0.16
RUN = 0.308
TIERS = 7
BASE = LANDING - 3 * TIERS * RISE
SILL = BASE + 0.103
TOE = 38.87 - 3 * TIERS * RUN
STONE = 'd0bba2'
GLOW = 'ffe4b3'
WOOD = 'aa7146'
BRONZE = '856546'
FONT = Path(__file__).parent / 'fonts/GXUCollegeSigns.ttf'


def ribbon(m, a, b, lo, hi, color):
    m.face([(*a, lo), (*b, lo), (*b, hi), (*a, hi)], color)


def outline(x):
    # Smooth double return where the canopy passes around the door.
    return (
        26.16
        + 0.82 * math.cos(0.505 * (x - 45.72))
        + 0.36 * math.cos(1.047 * (x - 44.9))
    )


def apron(x):
    return (
        28.83
        + 0.83 * math.sin(0.615 * (x - 42.83))
        + 0.42 * math.cos(0.927 * (x - 40.42))
    )


def court(m, lights):
    m.box(46.28, 30.25, BASE - 0.239, 19.73, 18.12, 0.448, '978d80')
    # Low circular sweeps are built as adjoining strips. The luminous reveal
    # follows the fascia so it stays in contact throughout the bend.
    xs = stations(36.94, 55.66, 0.219)
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        for j, top in enumerate([SILL, BASE]):
            y0, y1 = (21.84, 21.84) if j == 0 else (apron(a), apron(b))
            y2, y3 = (apron(a), apron(b)) if j == 0 else (TOE + 0.12, TOE + 0.12)
            tint = 'd7c5af' if j == 0 else ('ada89e', 'afaaa0', 'aca79d')[(i // 2) % 3]
            m.face([(a, y0, top), (b, y1, top), (b, y3, top), (a, y2, top)], tint)
        p, q = (b, apron(b)), (a, apron(a))
        ribbon(m, p, q, BASE - 0.02, SILL, 'b5a187')
        ribbon(
            lights,
            (p[0], p[1] + 0.009),
            (q[0], q[1] + 0.009),
            BASE + 0.025,
            BASE + 0.047,
            GLOW,
        )

    # Thin joints follow the rectilinear module of the lower court.
    for y in stations(29.98, TOE, 0.39):
        m.box(46.32, y, BASE + 0.002, 18.19, 0.013, 0.004, '837c70')
    for i, x in enumerate(stations(37.67, 55, 0.87)):
        start = apron(x) + 0.009
        m.box(x, (TOE + start) / 2, BASE + 0.003, 0.012, TOE - start, 0.005, '837c70')
        if i % 3 == 1:
            m.box(x, 31.178, BASE + 0.004, 0.282, 0.151, 0.009, '8d8981')

    for x in (36.855, 55.561):
        m.box(x, 30.27, 2.36, 0.586, 17.89, 4.59, STONE)
        m.box(x, 30.27, 4.663, 0.612, 17.89, 0.086, 'e4d5bf')
    m.box(46.23, 39.046, 2.012, 19.25, 0.348, 3.78, STONE)
    m.box(46.29, 21.779, 2.012, 19.51, 0.77, 3.78, STONE)
    # The side stair flights run alongside the broader reading seats.
    for j in range(3 * TIERS):
        y = TOE + (j + 0.5) * RUN
        h = (j + 1) * RISE
        for x, w in [(38.641, 3.032), (53.928, 2.761)]:
            m.box(
                x,
                y,
                BASE + h / 2 - 0.035,
                w,
                RUN,
                h + 0.07,
                'c4afa0' if j % 2 else 'cbb6a4',
            )
            m.box(
                x,
                y - RUN / 2 + 0.041,
                BASE + h + 0.003,
                w - 0.026,
                0.035,
                0.007,
                '9b8571',
            )
    for j in range(TIERS):
        y = TOE + (j * 3 + 1.5) * RUN
        h = (j + 1) * 3 * RISE
        m.box(46.356, y, BASE + h / 2 - 0.093, 12.396, 3 * RUN, h - 0.055, 'ac9581')
        m.box(
            46.356,
            y - 0.019,
            BASE + h - 0.082,
            12.396,
            3 * RUN + 0.038,
            0.096,
            'c7ae95',
        )
        m.box(
            46.356,
            y - 0.018,
            BASE + h - 0.017,
            12.405,
            3 * RUN + 0.033,
            0.034,
            'd5bfa8',
        )
        lights.box(
            46.356, y - 1.5 * RUN - 0.008, BASE + h - 0.151, 12.32, 0.023, 0.028, GLOW
        )
        for k in range(1, 7):
            x = 40.158 + 12.396 * k / 7 + (0.28 if j % 2 else -0.23)
            m.box(x, y - 0.02, BASE + h + 0.002, 0.012, 3 * RUN + 0.02, 0.004, 'af9377')
    # Recessed steps leave the north edge walkable at full height.
    m.box(46.21, 39.022, LANDING - 0.075, 18.385, 0.314, 0.15, 'ccc0ac')
    for col, row in [(1, 2), (3, 1), (5, 2), (7, 4), (8, 4), (2, 5)]:
        x = 40.931 + col * 1.243
        y = TOE + (row + 0.48) * 3 * RUN
        h = BASE + (row + 1) * 3 * RISE
        m.cylinder(x, y, h + 0.053, 0.241, 0.106, 'af8857', 16, topr=0.246)
        m.cylinder(x, y, h + 0.109, 0.224, 0.018, 'c4a673', 16, topr=0.201)


def soffit(m, trim, lights, lit):
    xs = stations(37.055, 55.64, 0.173)
    for k, (a, b) in enumerate(zip(xs, xs[1:])):
        left, right = outline(a), outline(b)
        for z, tint in [(3.415, 'c99464'), (3.971, 'ceae8c')]:
            face = [(a, 21.94, z), (b, 21.94, z), (b, right, z), (a, left, z)]
            m.face(face if z > 3.8 else face[::-1], tint)
        ribbon(m, (b, right), (a, left), 3.415, 3.971, 'b67c49')
        ribbon(trim, (b, right + 0.005), (a, left + 0.005), 3.932, 3.984, 'daab77')
        if k % 6 == 1:
            m.box(a, (22.02 + left) / 2, 3.409, 0.018, left - 22.02, 0.014, '875f41')
            lights.cylinder(a, 24.62, 3.396, 0.063, 0.023, 'ffeec7', 10)

    # White openwork letters on a slim curved steel support, visible in the
    # 2025 publisher photograph. Read left to right from north to south.
    labels = [
        (letter, 54.12 - 0.926 * i, 0.824, 0.787 if i < 2 else 0.656)
        for i, letter in enumerate('阅读创造无限可能')
    ]
    labels.append(('READING IS EVERYTHING', 43.24, 6.746, 0.361))
    for text, center, w, h in labels:
        glyphs = inscription(
            text, 0, 0, 0, w, h, 'fffbe9', False, font_path=FONT, curve_resolution=1
        )
        if len(glyphs.f) < 30:
            raise ValueError(f'Incomplete letters on reading court: {text}')
        glyphs.v = [
            (center - x, outline(center - x) - 0.034 - y, 4.008 + h / 2 + z)
            for x, y, z in glyphs.v
        ]
        lit.extend(glyphs)
        for x in (
            [center] if len(text) == 1 else stations(center - 3.12, center + 3.12, 0.79)
        ):
            trim.box(x, outline(x) - 0.086, 4.069, 0.021, 0.036, 0.212, BRONZE)

    # Existing upper windows and columns remain visible above the canopy.
    rail(trim, (38.38, 23.16, 3.971), (54.83, 23.16, 3.971), step=1.735, height=1.004)
    for x in stations(38.38, 54.83, 1.72)[:-1]:
        for a, b in [(4.128, 4.81), (4.81, 4.128)]:
            trim.line((x, 23.159, a), (x + 1.644, 23.159, b), 0.016, '908979', 5)
    m.box(38.956, 27.316, 3.675, 3.89, 9.001, 0.555, 'b07849')
    m.box(38.95, 27.316, 3.975, 3.903, 9.005, 0.063, 'd5b485')
    rail(trim, (40.765, 26.093, 4.002), (40.765, 31.68, 4.002), step=1.57)


def shelves(m, left, y, length, rows):
    # Short, shallow runs are enough to give the corner windows parallax.
    palette = (
        'd0b696',
        '466267',
        'a55c4c',
        '9c9f8c',
        'a58b63',
        'eee0d0',
        'd6d8d2',
        'e1c699',
    )
    w = length / rows
    m.box(left + length / 2, y - 0.16, 1.947, length, 0.125, 2.557, 'a77d52')
    for i in range(rows + 1):
        m.box(left + w * i, y, 1.902, 0.045, 0.38, 2.495, 'caa070')
    for i in range(5):
        z = 1.069 + i * 0.409
        m.box(left + length / 2, y, z, length, 0.392, 0.042, 'dfb480')
        for j in range(rows):
            for k in range(7):
                index = 17 * i + 11 * j + 7 * k + j * k
                h = 0.245 + (index % 9) * 0.011
                u = left + (j + 0.055 + (k + 0.5) * 0.126) * w
                m.box(
                    u,
                    y + 0.042,
                    z + 0.021 + h / 2,
                    w * 0.119,
                    0.21,
                    h,
                    palette[index % 8],
                )


def shop(m, trim, lights, plants, lit):
    m.box(46.294, 22.108, 1.991, 18.12, 0.087, 2.91, 'b88d64')
    m.box(37.254, 27.227, 1.982, 0.277, 10.474, 2.932, 'c89364')
    # Books stop at the jambs. Recess the doors and leave the middle two
    # leaves slid open, with a clear threshold facing the lower court.
    shelves(lit, 38.269, 22.51, 1.597, 2)
    shelves(lit, 45.012, 22.51, 10.021, 9)
    for i in range(4):
        x = 40.62 + i * 1.143
        lit.box(
            x, 22.174, 1.98, 1.121, 0.029, 2.525, '826449' if i in (1, 2) else 'a5865f'
        )
        lit.box(x, 22.212, 3.12, 0.863, 0.048, 0.064, 'fff6cb')
    for i in range(2):
        x = 40.692 + 3.47 * i
        lit.box(x, 22.83, 1.001, 0.778, 1.156, 0.702, 'b48655')
        lit.box(x, 22.83, 1.37, 0.814, 1.184, 0.059, 'dfba82')
        for k, col in enumerate(('8c6561', 'e4d6b4', '8b979b', 'dbc9b5')):
            lit.box(
                x + 0.031 * math.sin(k * 7.12),
                23.08,
                1.425 + 0.055 * k,
                0.311,
                0.243,
                0.053,
                col,
                0.063 * k,
            )
    lit.box(42.347, 22.988, 3.29, 4.63, 1.686, 0.092, 'e9d9b9')
    lit.box(42.347, 23.076, 3.226, 3.161, 0.104, 0.046, 'fffdda')
    m.box(42.34, 23.145, SILL + 0.012, 4.88, 1.922, 0.024, 'dbc7ab')
    # Side shelving turns the corner at the same floor level.
    end = Mesh()
    shelves(end, -31.523, 0, 8.212, 6)
    end.rotate_z(0, 0, -math.pi / 2)
    end.v = [(37.738 + x, y, z) for x, y, z in end.v]
    lit.extend(end)

    def elevation(left, right, windows, side=False):
        pitch = (right - left) / windows

        def beam(x, d, z, w, b, h, c):
            if side:
                trim.box(38.81 + d, -x, z, b, w, h, c)
            else:
                trim.box(x, 23.932 + d, z, w, b, h, c)

        for i in range(windows):
            x = left + (i + 0.5) * pitch
            door = not side and i in (1, 2, 3, 4)
            if not door:
                beam(x, 0, 1.051, pitch, 0.192, 0.745, 'b99c77')
                beam(x, 0, 1.438, pitch, 0.233, 0.054, 'd2bc9d')
            beam(x, 0, 3.212, pitch, 0.136, 0.401, '647879')
            beam(x, 0.081, 3.007, pitch, 0.062, 0.054, 'ddd2bf')
            beam(x, 0.079, 3.38, pitch, 0.092, 0.09, 'd1bea5')
            if not door:
                beam(x, 0.082, 2.252, pitch, 0.049, 0.042, 'b2b8b3')
            if door and i in (1, 4):
                beam(x, 0.071, SILL + 0.057, pitch, 0.054, 0.106, '9b9e95')
                beam(x, 0.067, 2.828, pitch, 0.062, 0.083, 'b9b6a2')
                beam(
                    x + (-1 if i % 2 else 1) * 0.442,
                    0.162,
                    1.673,
                    0.035,
                    0.039,
                    0.841,
                    'dad5c6',
                )
            elif not door:
                beam(x, -0.068, 2.89, pitch, 0.019, 0.164, '576f70')
        for i in range(windows + 1):
            if side or i != 3:
                beam(left + i * pitch, 0.081, 2.028, 0.049, 0.073, 2.753, 'c8c7bc')

    elevation(38.809, 55.292, 14)
    elevation(-31.787, -23.89, 7, True)
    for x in (39.823, 44.784, 53.965):
        trim.box(x, 24.055, 2.043, 0.711, 0.424, 2.751, 'b79269')
        trim.box(x, 24.297, 2.175, 0.516, 0.033, 0.786, '705d4b')
        lit.box(x, 24.323, 2.175, 0.478, 0.023, 0.747, 'ffeacf')
        trim.box(x, 24.34, 2.233, 0.241, 0.013, 0.437, '70999a')
    # Identify the shop at eye level. The larger letters above are the
    # photographed reading motto, kept separate from this door sign.
    trim.box(42.328, 24.102, 3.145, 3.481, 0.102, 0.478, BRONZE)
    sign = inscription(
        '漓江书院',
        0,
        0,
        3.147,
        2.755,
        0.334,
        'fff3cb',
        False,
        font_path=FONT,
        curve_resolution=1,
    )
    sign.rotate_z(0, 0, math.pi)
    sign.v = [(42.328 + x, 24.171 + y, z) for x, y, z in sign.v]
    lit.extend(sign)
    # Narrow illuminated marker beside the outer stair, visible above
    # the parapet in the operator's view from the lower level.
    trim.box(55.586, 36.681, 5.598, 0.529, 0.687, 2.019, '735838')
    for sign_x in (-1, 1):
        lit.box(55.586 + sign_x * 0.266, 36.681, 5.598, 0.023, 0.584, 1.915, 'f3deb3')
        mark = inscription(
            '漓\n江\n书\n院',
            0,
            0,
            5.598,
            0.377,
            1.713,
            '71452e',
            False,
            font_path=FONT,
            flat=True,
            curve_resolution=1,
        )
        mark.rotate_z(0, 0, sign_x * math.pi / 2)
        mark.v = [(55.586 + sign_x * 0.291 + x, 36.681 + y, z) for x, y, z in mark.v]
        trim.extend(mark)
    lit.box(55.586, 37.03, 5.598, 0.441, 0.021, 1.916, 'f4dfb3')
    mark = inscription(
        '漓\n江\n书\n院',
        0,
        0,
        5.598,
        0.325,
        1.69,
        '71452e',
        False,
        font_path=FONT,
        flat=True,
        curve_resolution=1,
    )
    mark.rotate_z(0, 0, math.pi)
    mark.v = [(55.586 + x, 37.051 + y, z) for x, y, z in mark.v]
    trim.extend(mark)
    for i in range(10):
        lights.box(39.321 + i * 1.623, 23.404, 3.309, 1.174, 0.064, 0.042, 'ffe6b7')
    for x, y in [
        (39.959, 24.641),
        (45.084, 24.672),
        (53.923, 24.648),
        (39.313, 30.336),
    ]:
        planter(m, plants, x, y, SILL, 0.553)


def upper(frame, ground):
    walk = Mesh()

    # Leave the top step fully visible, then ease onto the sloping apron.
    def granite(i, j, *_):
        return ('b5b0a5', 'b6b1a8', 'b3b0a8')[(3 * i + j) % 3]

    def approach(x, y):
        h = ground(*frame.xy(x, y)) + 0.047
        t = min(1, max(0, (y - NORTH) / 6.577))
        if x < 37.36:
            return x, y, h
        return x, y, max(h, LANDING + (h - LANDING) * t)

    for x0, x1, y1 in [
        (36.254, 39.427, 39.422),
        (39.427, 50.182, 45.727),
        (50.182, 55.875, 49.623),
    ]:
        panel(
            walk,
            walk,
            stations(x0, x1, 0.472),
            stations(NORTH - 0.018, y1, 0.376),
            approach,
            granite,
            depth=0.349,
        )

    def side(x, y):
        h = ground(*frame.xy(x, y)) + 0.055
        t = (x - EAST) / 7.042
        return x, y, max(h, LANDING + (h - LANDING) * min(1, t * 1.9))

    panel(
        walk,
        walk,
        stations(EAST, 62.941, 0.427),
        stations(21.96, NORTH - 0.018, 0.547),
        side,
        granite,
        depth=0.392,
    )
    panel(
        walk,
        walk,
        stations(55.875, 62.941, 0.43),
        stations(NORTH - 0.018, 49.623, 0.507),
        lambda x, y: (
            x,
            y,
            max(
                ground(*frame.xy(x, y)) + 0.055,
                side(x, 39.132)[2] - 0.087 * (y - 39.132),
            ),
        ),
        granite,
        depth=0.478,
    )
    x, y, _ = frame.local(249.8, -432.7, 0)
    h = approach(x, y)[2]
    walk = open_tree_wells(walk, [(x, y, 0.853)])
    tree_square(walk, x, y, h + 0.079, 1.82, 0.49, opening=0.446)
    return walk


def reading_court(frame, ground, plants):
    structure, trim, lights = Mesh(), Mesh(), Mesh()
    court(structure, lights)
    lit = Mesh()
    soffit(structure, trim, lights, lit)
    shop(structure, trim, lights, plants, lit)
    yield (
        'library-shop',
        '漓江书院 · 外檐字、书架、灯箱',
        frame.place(lit),
        'buildings',
        {},
    )
    yield (
        'library-reading',
        '漓江书院 · 下沉广场和阶梯坐席',
        frame.place(structure),
        'buildings',
        {},
    )
    yield (
        'library-books',
        '漓江书院 · 窗框、门扇与栏杆',
        frame.place(trim),
        'buildings',
        {},
    )
    yield (
        'library-reading-lights',
        '漓江书院 · 门楣和台阶灯带',
        frame.place(lights),
        'buildings',
        {},
    )
    yield (
        'library-return',
        '书院上层入口步道',
        frame.place(upper(frame, ground)),
        'roads',
        {},
    )
