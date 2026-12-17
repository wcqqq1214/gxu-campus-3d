"""South entrance and lanterns of the College of Agriculture.
Recent and older GXU photographs both show the small red sign at the west
pair of piers. Its shelf now sits right on the modelled upper landing.
"""

import math
from pathlib import Path

from college_monuments import downlights, plate
from court_garden import planter
from south_gate import inscription

FONT = Path(__file__).parent / 'fonts/GXUCollegeSigns.ttf'


def heart(m, u, v, z):
    def ring(back, scale):
        out = []
        for i in range(38):
            t = -i * math.tau / 38
            h = (
                13 * math.cos(t)
                - 5 * math.cos(2 * t)
                - 2 * math.cos(3 * t)
                - math.cos(4 * t)
            )
            out.append(
                (u + scale * 0.342 * math.sin(t) ** 3, v + back, z + scale * 0.0217 * h)
            )
        return out

    prev = ring(0.084, 0.975)
    m.face(prev[::-1], '993224')
    for y, scale, tone in (
        (-0.062, 1, 'bb1f16'),
        (-0.084, 0.97, 'e6381e'),
        (-0.093, 0.892, 'e44328'),
    ):
        row = ring(y, scale)
        for i, p in enumerate(row):
            m.face([prev[i - 1], prev[i], p, row[i - 1]], tone)
        prev = row
    m.face(prev, 'dc2416')
    last = None
    for i in range(7):
        t = 3.67 + i * 0.149
        x = u + 0.293 * math.sin(t) ** 3
        h = z + 0.018 * (
            13 * math.cos(t)
            - 5 * math.cos(2 * t)
            - 2 * math.cos(3 * t)
            - math.cos(4 * t)
        )
        if last is not None:
            m.line(last, (x, v - 0.099, h), 0.012, 'ffe9c9', 5)
        last = (x, v - 0.099, h)


def greeting(m, u, v, z):
    m.box(u, v, z + 0.026, 2.103, 0.394, 0.056, '8e2316')
    m.box(u, v, z + 0.144, 2.204, 0.45, 0.211, 'd83319')
    m.box(u, v, z + 0.248, 2.229, 0.452, 0.016, 'ed4932')
    ink = 'f6b524'
    for h in (0.279, 0.749):
        m.box(u - 0.877, v + 0.011, z + h, 0.247, 0.149, 0.055, ink)
    m.box(u - 0.877, v + 0.011, z + 0.517, 0.114, 0.149, 0.491, ink)
    heart(m, u - 0.494, v + 0.019, z + 0.602)
    for text, x, h, w, d in [
        ('Love', -0.343, 0.34, 0.461, 0.145),
        ('农院', 0.47, 0.488, 1.062, 0.474),
    ]:
        sign = inscription(
            text,
            u + x,
            0,
            z + h,
            w,
            d,
            ink,
            False,
            font_path=FONT if text == '农院' else None,
            curve_resolution=2,
        )
        # Give the extruded letters a common bottom, independent of the
        # font's side bearings. Set depth in metres, not font units.
        bot = min(t for _, _, t in sign.v)
        depth = max(q for _, q, _ in sign.v)
        lift = v - (0.146 if text == 'Love' else 0.033)
        sign.v = [
            (a, lift + 0.054 * q / depth, z + 0.253 + t - bot) for a, q, t in sign.v
        ]
        m.extend(sign)


def porch(m, lights, plants, z):
    # Granite-clad projecting posts. Keep the plaques clear of plinth and
    # capital. The two inner signs are set back at the rear of the recess.
    for u in (-8.195, -4.632, 4.632, 8.195):
        m.box(u, 0.65, z + 0.643, 0.963, 0.954, 0.406, '8c8577')
        m.box(u, 0.65, z + 0.841, 0.945, 0.963, 0.029, '55554b')
        for j in range(5):
            m.box(u, 0.65, z + 1.177 + j * 0.39, 0.932, 0.929, 0.013, 'a9a088')
        if abs(u) < 5:
            plate(
                m,
                u,
                0.082,
                z + 1.991,
                0.406,
                2.069,
                '广西大学农学院' if u < 0 else '蔗糖产业省部共建协同创新中心',
            )
        else:
            for sign in [-1, 1]:
                plate(m, u + sign * 0.118, 0.043, z + 2.187, 0.186, 1.991, silver=True)
        m.box(u, 0.65, z + 2.974, 1, 1, 0.054, 'bfb5a1')
    for s in (-1, 1):
        m.box(s * 3.68, 4.091, z + 1.909, 0.512, 0.326, 2.899, 'bdb7a8')
        plate(
            m,
            s * 3.68,
            3.879,
            z + 1.947,
            0.359,
            2.012,
            '广西现代青年农场主学院' if s < 0 else '甘蔗与制糖产业学院',
        )
        planter(m, plants, s * 6.287, 0.851, z + 0.449, 1.463, tall=True, lime=s > 0)
        for i in range(3):
            x = s * (3.776 + 1.551 * i)
            m.box(
                x,
                4.581,
                z + 1.91,
                1.506,
                0.165,
                2.866,
                '555d56' if i == 0 else '495553',
            )
            m.box(x - s * 0.749, 4.452, z + 1.92, 0.058, 0.111, 2.92, '908879')
            for h in (0.624, 1.682, 2.656, 3.219):
                m.box(x, 4.432, z + h, 1.49, 0.111, 0.062, '918878')
        for x in (s * 0.125, s * 1.256):
            m.line((x, 4.199, z + 1.237), (x, 4.199, z + 1.935), 0.023, 'a29b84', 9)
            for h in (1.237, 1.935):
                m.line((x, 4.195, z + h), (x, 4.584, z + h), 0.021, 'a29b84', 8)
    for x in (-2.311, -1.173, 0, 1.173, 2.311):
        m.box(x, 4.462, z + 1.883, 0.062, 0.121, 2.838, '797972')
    for h in (0.484, 2.661, 3.293):
        m.box(0, 4.423, z + h, 5.934, 0.099, 0.064, '82847a')
    # Dormant LED equipment. The publicity text in the 2021 and 2026
    # photographs relates to individual events.
    for x in (-4.182, 4.182):
        m.box(x, 0.411, z + 3.139, 0.09, 0.164, 0.557, '5e5546')
    for j in range(9):
        m.box(0, 0.422, z + 2.94 + j * 0.052, 8.29, 0.021, 0.016, '302729')
    for u in (-6.661, -2.351, 2.351, 6.661):
        m.box(u, 2.531, z + 3.361, 0.157, 3.917, 0.091, 'c6c1b4')
    for v in (1.659, 3.507):
        downlights(m, lights, [-6.556, -2.988, 0, 2.988, 6.556], v, z + 3.396, 0.151)
    for i in range(32):
        m.box((i - 15.5) * 0.548, -0.223, z + 3.979, 0.014, 0.033, 1.094, 'a19a91')
    m.box(0, -0.247, z + 3.491, 17.958, 0.116, 0.052, 'a7a192')
    m.box(0, -0.299, z + 4.818, 18.146, 0.04, 0.05, 'd4cfc0')
    m.box(0, -0.303, z + 4.526, 18.107, 0.04, 0.036, '9a9589')
    greeting(m, -5.012, -0.048, z + 0.451)


def standard(m, light, x, y, z):
    """Flared stainless post, hexagonal lantern and curved eight-arm corona."""
    for h, r, t, col, r2 in [
        (0.14, 0.256, 0.385, '817e74', 0.243),
        (0.333, 0.244, 0.068, 'aba99b', 0.245),
        (0.64, 0.189, 0.58, '5f615b', 0.148),
        (0.961, 0.184, 0.099, '97978d', 0.156),
        (2.57, 0.118, 3.177, '555b59', 0.081),
        (4.147, 0.139, 0.113, 'a8a9a1', 0.172),
        (4.528, 0.189, 0.677, '636a69', 0.329),
        (4.917, 0.35, 0.123, 'a5a098', 0.223),
        (5.313, 0.18, 0.708, '777f7c', 0.291),
        (5.689, 0.382, 0.076, 'a9a896', 0.346),
        (5.78, 0.354, 0.156, '81887e', 0.144),
        (5.963, 0.044, 0.254, '979b8d', 0.047),
    ]:
        m.cylinder(x, y, z + h, r, t, col, 8 if h > 4 else 12, r2)
    for i in range(8):
        theta = i * math.pi * 0.25 + math.pi * 0.125

        def polar(d, h, a=0):
            return x + d * math.cos(theta + a), y + d * math.sin(theta + a), z + h

        for a in [-0.346, 0.346]:
            m.line(polar(0.207, 4.268, a), polar(0.329, 4.846, a), 0.023, 'b1b6af', 5)
        light.face(
            [
                polar(0.201, 5.06, -0.338),
                polar(0.201, 5.06, 0.338),
                polar(0.292, 5.58, 0.338),
                polar(0.292, 5.58, -0.338),
            ],
            'f1e4c5',
        )
        for t in [1, -1]:
            curve = [
                (0.27, 5.47),
                (0.382, 5.529),
                (0.502, 5.515),
                (0.608, 5.426),
                (0.715, 5.139),
                (0.82, 5.006),
                (0.955, 4.982),
                (1.068, 5.047),
                (1.126, 5.156),
                (1.126, 5.223),
            ]
            arc = [
                polar(d, h, t * math.sin(math.pi * k / 9) * 0.161)
                for k, (d, h) in enumerate(curve)
            ]
            for a, b in zip(arc, arc[1:]):
                m.line(a, b, 0.017, 'a4aba6', 6)
        u, v, h = polar(1.126, 5.239)
        m.cylinder(u, v, h, 0.084, 0.103, '838b83', 9, 0.104)
        light.ellipsoid(u, v, h + 0.144, 0.197, 0.197, 0.138, 'ebeee5', 12, 7)
    light.ellipsoid(x, y, z + 6.162, 0.227, 0.227, 0.156, 'f8f6ec', 14, 8)
