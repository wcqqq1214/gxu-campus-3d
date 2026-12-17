"""South entrance details visible on the college's images/college.jpg.

The stone and lettering are meshes. No image, carved or otherwise, is
sampled into either the master or the web model.
"""

import math
from pathlib import Path

from agr_facades import condenser
from court_garden import planter
from geometry import Mesh
from south_gate import inscription

FONT = Path(__file__).parent / 'fonts/GXUCollegeSigns.ttf'
SLATE = ('4d585d', '566267', '5a6669', '5f6b6f', '667276', '6b7679', '778182', '818a87')


def source_stone(m, u, v, z, angle=0.386):
    """Blue-grey naturally split face on polished red granite. An oblique
    plane cut into the front receives the single red character 源.
    """
    stone = Mesh()
    for w, d, h, t, c in [
        (2.98, 1.97, -0.197, 0.678, '684747'),
        (3.03, 2.016, 0.157, 0.057, 'a27a69'),
        (2.332, 1.492, 0.344, 0.347, '6c3e35'),
        (2.354, 1.523, 0.498, 0.043, '885447'),
        (2.47, 1.623, 0.575, 0.118, '975c4d'),
        (2.44, 1.588, 0.64, 0.025, 'c6927e'),
        (2.074, 1.33, 0.689, 0.094, '62524b'),
    ]:
        stone.box(0, 0, h, w, d, t, c)
    for x in (-0.73, 0, 0.73):
        stone.box(x, -0.746, 0.342, 0.009, 0.013, 0.315, '50332e')
    profile = [
        (0.724, 0.839, 0.473, 0.082),
        (0.828, 0.925, 0.527, 0.081),
        (1.192, 0.974, 0.574, 0.024),
        (1.567, 0.966, 0.56, -0.008),
        (1.91, 0.939, 0.604, -0.049),
        (2.25, 0.857, 0.596, -0.092),
        (2.58, 0.699, 0.516, -0.122),
        (2.82, 0.568, 0.383, -0.137),
        (2.917, 0.472, 0.328, -0.183),
        (3.082, 0.269, 0.24, -0.246),
        (3.143, 0.152, 0.159, -0.224),
        (3.179, 0.058, 0.064, -0.19),
    ]

    def plane(x, z):
        return -0.438 + x * 0.058 + (z - 2.08) * 0.115

    def colour(x, y, z):
        vein = math.sin(12 * x + 3.1 * z + 1.7 * math.sin(3 * z + 8 * y))
        stratum = math.cos(5 * y + 6 * x + 1.38 * z + 2 * vein)
        n = round(
            3
            + 1.25 * stratum
            + 0.77 * vein
            + 0.78 * math.sin(4.8 * z - 2 * x)
            + 0.44 * math.sin(37 * x + 12 * z)
        )
        return SLATE[min(len(SLATE) - 1, max(0, n))]

    def ring(h, a, b, centre):
        points = []
        for i in range(38):
            t = math.tau * i / 38 + 0.082 * h
            surge = (
                1
                + 0.042 * math.sin(7 * t + 1.6 * h)
                + 0.049 * math.cos(5 * t - 2.48 * h)
                + 0.017 * math.sin(19 * t - 5 * h)
            )
            x = centre + a * math.cos(t) * surge
            z = h + 0.029 * math.cos(3 * t + 1.2 * h) + 0.013 * math.sin(11 * t)
            y = b * math.sin(t) * surge + 0.029 * math.cos(h * 3.71)
            points.append((x, max(y, plane(x, z)), z))
        return points

    last = ring(*profile[0])
    for band, (a, b) in enumerate(zip(profile, profile[1:])):
        count = 4 if band < 8 else 2
        for k in range(1, count + 1):
            row = ring(
                *(lo + (hi - lo) * k / count for lo, hi in zip(a, b, strict=True))
            )
            for j in range(len(row)):
                p, q, r, s = last[j - 1], last[j], row[j], row[j - 1]
                for tri in [(p, q, s), (q, r, s)]:
                    stone.face(
                        tri, colour(*(sum(axis) / 3 for axis in zip(*tri, strict=True)))
                    )
            last = row
    stone.face(last, SLATE[4])
    label = inscription(
        '源',
        0.029,
        0,
        2.125,
        0.482,
        0.445,
        'ca3f34',
        False,
        flat=True,
        curve_resolution=2,
    )
    label.v = [(x, plane(x, h) - 0.012, h) for x, _, h in label.v]
    stone.extend(label)
    stone.rotate_z(0, 0, angle)
    stone.v = [(x + u, y + v, h + z) for x, y, h in stone.v]
    m.extend(stone)


def nameplate(m, z):
    # A condensed upright, not the cursive lettering on the boulder.
    for j, letter in enumerate('生命科学与技术学院'):
        h = z + 10.628 - j * 0.733
        glyph = inscription(
            letter,
            0,
            0,
            0,
            1,
            0.918,
            '222234',
            False,
            font_path=FONT,
            flat=True,
            curve_resolution=2,
        )
        glyph.v = [(28.12 + 1.117 * x, -0.079, h + 0.687 * y) for x, _, y in glyph.v]
        m.extend(glyph)
    # The lower plates are partially hidden by palm leaves in the source.
    # Keep their satin and brass insets free of speculative small print.
    m.box(24.362, -0.215, z + 3.531, 4.149, 0.113, 1.016, '938975')
    m.box(24.362, -0.274, z + 3.531, 4.037, 0.042, 0.923, '847c70')
    m.box(27.053, -0.221, z + 3.531, 1.169, 0.126, 1.015, '9f8057')
    m.box(27.053, -0.286, z + 3.531, 1.073, 0.047, 0.925, 'b99d6e')
    for x in (22.465, 26.254, 26.61, 27.48):
        for k in (-1, 1):
            m.box(x, -0.313, z + 3.531 + k * 0.357, 0.049, 0.044, 0.049, 'eed4a8')


def portico(m, lights, plants, z):
    nameplate(m, z)

    # The dark underside remains visible behind the folded aluminium edges.
    # Cover the flare with individual, slightly varied panels and a light
    # drip edge. The soffit is already panelled in the original shell.
    def edge(t, w):
        return (19.8 + 1.5 * w) * t, -8.352 - w * 1.12, z + 8.242 + w * 2.23

    for i in range(42):
        a, b = (i - 21 + 0.012) / 21, (i - 20 - 0.012) / 21
        m.face(
            [edge(a, 0), edge(b, 0), edge(b, 1), edge(a, 1)],
            ('918b81', '8e887e', '8b857b', '928c81')[i % 4],
        )
    m.box(0, -9.47, z + 10.535, 42.823, 0.089, 0.126, '989085')
    m.box(0, -8.312, z + 8.011, 39.67, 0.114, 0.418, 'beb7ac')
    for side in (-1, 1):
        for i in range(9):

            def flank(t, w):
                return (
                    (19.84 + 1.5 * w) * side,
                    (-8.336 - 1.12 * w) * t,
                    z + 8.246 + w * 2.229,
                )

            a, b = (i + 0.01) / 9, (i + 0.99) / 9
            q = [flank(a, 0), flank(a, 1), flank(b, 1), flank(b, 0)]
            m.face(q if side > 0 else q[::-1], '78736b' if i % 2 else '746e67')
        m.box(side * 19.806, -4.15, z + 8.033, 0.098, 8.302, 0.394, 'c8c1b6')
    for x in range(-18, 19):
        m.box(x, -8.381, z + 8.032, 0.014, 0.035, 0.366, '726d66')
    for x in range(-15, 16, 6):
        m.box(x, -8.14, z + 7.436, 1.025, 0.118, 0.743, '565351')
        for side in (-1, 1):
            m.box(x + side * 0.487, -8.193, z + 7.436, 0.053, 0.067, 0.746, '77716c')
        lights.box(x, -3.752, z + 6.533, 1.17, 0.635, 0.064, 'ffe8bc')
    # The two long ribbons have recessed warm roller blinds behind the
    # ventilators. Existing vertical mullions at 0.20 m stay in front.
    for row in range(2):
        h = z + 13.92 + 3.96 * row
        pitch = 55.6 / 49
        for i in range(49):
            x = 0.65 + (i - 24) * pitch
            score = (i * 7 + row * 3 + i // 4) % 19
            if score in (1, 3, 8, 10, 12, 15, 17):
                continue
            height = (1.351, 0.853, 1.35, 1.29, 0.49, 1.085)[(i // 2 + row) % 6]
            c = ('968f80', '777e7e', 'b8b5a2', '7e837e', 'a9a89e')[
                (i // 2 + row + i // 7) % 5
            ]
            m.box(x, -0.19, h + 0.384 - height / 2, pitch - 0.126, 0.019, height, c)
            m.box(x, -0.202, h + 0.391 - height, pitch - 0.127, 0.022, 0.027, '625e56')
            if height > 1:
                for side in (-1, 1):
                    m.box(
                        x + side * 0.336,
                        -0.201,
                        h + 0.385 - height * 0.5,
                        0.029,
                        0.016,
                        height,
                        '73736e',
                    )
    for x in (-21.7, -20.689, -12.14, -1.67, -0.646, 7.41, 8.404, 17.84, 18.858):
        m.box(x, -0.246, z + 11.655, 0.955, 0.527, 0.074, '9e9484')
        condenser(
            m,
            x,
            -0.235,
            z + 11.972,
            {'paleRoof': 'dbd6ca', 'slate': '646361', 'metal': 'b5b4ae'},
        )
        for side in (-1, 1):
            m.line(
                (x + side * 0.334, -0.443, z + 11.65),
                (x + side * 0.334, -0.052, z + 11.326),
                0.017,
                '7b786e',
                4,
            )
    for side in (-1, 1):
        planter(m, plants, side * 11.184, -1.56, z + 1.36, 1.29, lime=side > 0)
        planter(
            m, plants, side * 11.891, -1.71, z + 1.36, 0.886, tall=False, lime=side < 0
        )
    m.box(0, -1.413, z + 1.371, 15.75, 1.577, 0.021, '746653')
    for i in range(13):
        m.box(0, -0.771 - 0.112 * i, z + 1.389, 15.652, 0.053, 0.018, '5b574e')
    for x in (-10, -6, -2, 2, 6, 10):
        if abs(x) < 8:
            for s in (-1, 1):
                for h in (2.164, 2.819):
                    m.box(x + s * 0.147, -0.643, z + h, 0.037, 0.111, 0.06, 'a3a498')
                m.cylinder(x + s * 0.147, -0.701, z + 2.50, 0.025, 0.883, 'c3bca3', 8)
        m.box(x, -0.596, z + 2.512, 2.548, 0.043, 0.076, 'c56759')
        m.box(x, -0.593, z + 1.453, 2.589, 0.035, 0.109, '797974')
    for x in (-12.4, 12.4):
        m.box(x, -2.169, z + 2.84, 0.68, 0.08, 0.884, '958055')
    for k in range(10):
        h = z - 0.29 + (k + 1) * 0.165
        v = -11.22 + k * 0.32
        m.box(0, v + 0.04, h + 0.006, 31.991, 0.081, 0.018, 'b7ae98')
        # Cover the centre of each compressed tread with stone split
        # into slabs. The lip and rear joint remain separate.
        ends = (
            [-15.976] + [1.52 * i + 0.529 * (k % 2) for i in range(-10, 11)] + [15.976]
        )
        for col, (a, b) in enumerate(zip(ends, ends[1:])):
            tint = ('c7bca5', 'c4baa5', 'c5bca9', 'c8bda8')[(3 * col + k * k) % 4]
            m.face(
                [
                    (u, n, h + 0.011)
                    for u, n in (
                        (a + 0.005, v + 0.079),
                        (b - 0.005, v + 0.079),
                        (b - 0.005, v + 0.315),
                        (a + 0.005, v + 0.315),
                    )
                ],
                tint,
            )
            m.face(
                [
                    (u, v - 0.006, p)
                    for u, p in (
                        (a + 0.007, h - 0.167),
                        (b - 0.007, h - 0.167),
                        (b - 0.007, h - 0.008),
                        (a + 0.007, h - 0.008),
                    )
                ],
                tint,
            )
        for i in range(-10, 11):
            m.box(
                1.52 * i + 0.529 * (k % 2),
                v - 0.007,
                h - 0.078,
                0.014,
                0.022,
                0.157,
                '8b847a',
            )
    for x in (-15.9, -8.48, -1.31, 5.62, 12.46):
        m.box(x, -4.912, z + 1.368, 0.013, 6.17, 0.019, '998f7c')
