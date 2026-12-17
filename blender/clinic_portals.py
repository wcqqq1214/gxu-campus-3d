"""Stone nosings, ramps and glazed vestibules of the two clinic doors."""

import math

from court_surfaces import panel, stations
from geometry import Mesh


def flight(m, x, width, start, run, count, top, end):
    tread = run / count
    for j in range(count):
        h = top + (end - top) * (j + 1) / (count + 1)
        p = start - (j + 0.5) * tread
        lip = p - 0.5 * tread
        m.box(x, p, h - 0.207, width, tread + 0.001, 0.414, 'aca79e')
        m.box(
            x,
            p,
            h - 0.013,
            width,
            tread - 0.002,
            0.026,
            'bcb7ac' if j % 3 else 'b1aba0',
        )
        m.box(x, lip - 0.006, h - 0.026, width + 0.003, 0.019, 0.055, 'dcd6c6')
        m.box(x, lip - 0.005, h - 0.064, width, 0.011, 0.018, '68645d')
        for d in [0.036, 0.052]:
            m.box(x, lip + d, h + 0.002, width - 0.119, 0.009, 0.006, '847d73')
        n = math.ceil(width / 0.927)
        for i in range(1, n):
            m.box(
                x + width * (i / n - 0.5),
                p,
                h + 0.002,
                0.009,
                tread - 0.051,
                0.005,
                '8c867e',
            )


def slope(m, x, width, start, run, top, foot, light=False):
    def at(u, v):
        s = (start - v) / run
        return u, v, top * (1 - s) + foot(u) * s

    palette = (
        ('b3a996', 'b7afa3', 'a89f92', 'bbb1a4')
        if light
        else ('958d7b', '9c9483', '8b8475', '918778')
    )
    ys = stations(start - run, start, 0.245 if light else 0.31)
    xs = stations(x - width / 2, x + width / 2, 0.389 if light else 0.412)
    panel(m, m, xs, ys, at, lambda i, j, *_: palette[(i * 5 + j * 11) % 4], depth=0.285)
    for v in ys[1:-1]:
        for a, b in zip(xs, xs[1:]):
            if light:
                for offset in (0.007, 0.036):
                    m.line(
                        at(a + 0.004, v + offset),
                        at(b - 0.004, v + offset),
                        0.008,
                        '7b7369',
                        5,
                    )
            else:
                m.line(at(a, v - 0.14), at(b, v + 0.14), 0.012, '776f5e', 5)
                m.line(at(a, v + 0.14), at(b, v - 0.14), 0.012, '796e60', 5)


def portal(stone, metal, lights, deck, z, north):
    m, s, lit = Mesh(), Mesh(), Mesh()
    top = z + 0.849
    if north:
        x0 = -27.4

        def foot(x):
            return deck.height(-4.539, -x) + 0.012

        width, depth = 5.573, 1.804
        y, drop, height = -0.128, 1.642, 3.91
        flight(s, x0, 3.28, -depth, 2.734, 9, top, foot(x0))
        for sign in (-1, 1):
            slope(s, x0 + sign * 2.23, 1.174, -depth, 2.733, top, foot)
        # A freestanding case attached to the side of the planter.
        for x in (-35.392, -33.496):
            h = deck.height(-2.262, -x)
            m.box(x, -2.261, (z + 1.622 + h) / 2, 0.075, 0.076, z + 1.622 - h, '384c3a')
            m.box(x, -2.26, h + 0.116, 0.173, 0.169, 0.235, '837865')
        m.box(-34.446, -2.262, z + 0.892, 2.04, 0.103, 1.27, '374b39')
        m.box(-34.446, -2.315, z + 0.88, 1.924, 0.033, 1.134, 'b4be9d')
        m.box(-34.446, -2.317, z + 1.589, 2.211, 0.36, 0.089, '446547')
        for i in range(4):
            x = -35.142 + i * 0.463
            m.box(x, -2.336, z + 0.872, 0.414, 0.015, 0.971, 'dbd7bf')
            m.box(x, -2.347, z + 1.246, 0.344, 0.014, 0.057, '88604a')
            m.box(
                x,
                -2.347,
                z + 1.032,
                0.313,
                0.009,
                0.204,
                ('7c8768', '829494', 'a68877', '69857a')[i],
            )
            for j in range(4):
                m.box(
                    x,
                    -2.349,
                    z + 0.817 - j * 0.089,
                    0.32 - (0.07 if j == 3 else 0),
                    0.01,
                    0.022,
                    '99968b',
                )
    else:
        x0 = 16.19
        width, depth = 10.302, 2.44
        y, drop, height = 0.174, 2.951, 3.81
        for sign in [-1, 1]:
            flight(s, x0 + sign * 3.404, 3.466, -depth, 1.562, 5, top, z + 0.226)
        slope(
            s,
            x0,
            3.318,
            -depth,
            2.357,
            top,
            lambda x: deck.height(x, -4.798) + 0.014,
            True,
        )
        for sign in [-1, 1]:
            x = x0 + sign * 5.28
            s.box(x, -1.986, z + 1.13, 0.305, 4.336, 0.061, 'c1b9ab')
        # Dark granite skirting beneath the two western window banks.
        for start, end in [(3.86, 12.38), (20.0, 28.51)]:
            for i, x in enumerate(stations(start + 0.342, end - 0.342, 0.706)):
                s.box(
                    x,
                    0.243,
                    z + 1.098,
                    0.69,
                    0.064,
                    0.424,
                    '807663' if i % 3 else '8e806c',
                )
            s.box(
                (start + end) / 2, 0.214, z + 1.319, end - start, 0.108, 0.086, 'b1a18e'
            )
    # Thin flags over the existing vestibule. Handrails and high-level
    # signage belong to the retained building.
    panel(
        s,
        s,
        stations(x0 - width / 2, x0 + width / 2, 0.624),
        stations(-depth, -0.035, 0.486),
        lambda u, v: (u, v, top),
        lambda i, j, *_: ('bfb9a9', 'c5c0b3', 'c3bbad')[(i * 7 + j) % 3],
        depth=0.177,
    )
    width = 5.68 if north else 9.6
    m.box(
        x0,
        -drop + 0.026,
        z + height - 0.053,
        width + 0.021,
        0.091,
        0.156,
        'b28077' if north else 'b7a596',
    )
    m.box(x0, -drop - 0.028, z + height + 0.042, width + 0.032, 0.039, 0.054, 'd7c5b1')
    for i in range(-5, 6):
        m.box(
            x0 + i * width / 12,
            -drop - 0.023,
            z + height - 0.037,
            0.012,
            0.013,
            0.161,
            '8b776c',
        )
    for x in [x0 - 1.488, x0, x0 + 1.488] if north else [x0 - 2.64, x0, x0 + 2.64]:
        h = z + height - 0.127
        m.box(x, -drop * 0.513, h, 0.888, 0.213, 0.116, '656960')
        lit.box(x, -drop * 0.513, h - 0.062, 0.829, 0.159, 0.033, 'ffefdc')
    for x in [x0] if north else [x0 - 7.60 / 3, x0, x0 + 7.6 / 3]:
        w = 2.257 if north else 1.16
        for sign in (-1, 1):
            dx = x + sign * 0.5 * w
            m.box(dx, y - 0.031, z + 1.744, w - 0.05, 0.042, 0.047, 'c7cec8')
            m.box(dx, y - 0.031, z + 0.942, w - 0.052, 0.049, 0.151, '908c7c')
            for h in [1.6, 2.089]:
                m.box(x + sign * 0.136, y - 0.062, z + h, 0.039, 0.142, 0.039, '988050')
            m.cylinder(x + sign * 0.136, y - 0.128, z + 1.84, 0.023, 0.572, 'dbbe84', 7)
    # Blue notice and hours plates, with no inferred text.
    for sign in [-1, 1]:
        x = x0 + sign * (2.676 if north else 3.804)
        face = -0.061 if north else 0.032
        m.box(x, face, z + 2.005, 0.339 if north else 0.217, 0.057, 0.576, 'b2a684')
        m.box(
            x,
            face - 0.037,
            z + 2.016,
            0.319 if north else 0.201,
            0.024,
            0.535,
            '345875',
        )
        for i in range(4):
            m.box(x, face - 0.051, z + 2.149 - i * 0.082, 0.131, 0.011, 0.02, 'c7c6b3')
    for part, out in [(m, metal), (s, stone), (lit, lights)]:
        if north:
            part.v = [(v, -u, h) for u, v, h in part.v]
        out.extend(part)
