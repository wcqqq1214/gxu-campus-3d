"""Open red fretwork at the south lawn of the mathematics college.

The fifth Environment photograph identifies both the reading order and the
pi medallion. Model the silhouette as metal strips with real openings. Use
bundled lettering. The hidden fixings and the reverse are estimates.
"""

import math

from geometry import Mesh
from south_gate import inscription

ENAMEL = 'a41b26'
LIP = 'be2829'
RETURN = '77151b'
GOLD = 'eab345'


def ribbon(m, points, width, tint, depth=0.069, offset=0, closed=False):
    """An extruded flat bar in XZ, with joined corners at changes of direction."""
    rails = []
    for i, (x, z) in enumerate(points):
        a = points[i - 1] if i or closed else points[0]
        b = (
            points[(i + 1) % len(points)]
            if i + 1 < len(points) or closed
            else points[-1]
        )
        angle = math.atan2(b[1] - a[1], b[0] - a[0])
        r = (width if isinstance(width, (float, int)) else width[i]) * 0.5
        du, dv = -r * math.sin(angle), r * math.cos(angle)
        rails.append(
            [
                (x - du, offset - depth / 2, z - dv),
                (x + du, offset - depth / 2, z + dv),
                (x + du, offset + depth / 2, z + dv),
                (x - du, offset + depth / 2, z - dv),
            ]
        )
    for a, b in zip(rails, rails[1:] + ([rails[0]] if closed else [])):
        for j, c in enumerate((tint, LIP, RETURN, RETURN)):
            k = (j + 1) % 4
            m.face([a[j], b[j], b[k], a[k]], c)
    if not closed:
        m.face(rails[0], RETURN)
        m.face(rails[-1][::-1], RETURN)


def circle(x, z, r, n):
    return [
        (
            x + r * math.cos((i + 0.5) * math.tau / n),
            z + r * math.sin((i + 0.5) * math.tau / n),
        )
        for i in range(n)
    ]


def disc(m, x, z, r, tint, n=8, depth=0.089):
    outline = circle(x, z, r, n)
    front = [(a, -depth * 0.5, b) for a, b in outline]
    back = [(a, depth * 0.5, b) for a, b in outline]
    m.face(front, tint)
    m.face(back[::-1], tint)
    for i in range(n):
        m.face([front[i - 1], back[i - 1], back[i], front[i]], RETURN)


def octagon(m, x, z, r, text):
    disc(m, x, z, r * 0.746, ENAMEL)
    outer = circle(x, z, r, 8)
    ribbon(m, outer, 0.029, LIP, closed=True)
    ribbon(m, circle(x, z, r * 0.773, 8), 0.015, RETURN, 0.044, closed=True)
    for a, b in zip(outer, outer[1:] + outer[:1]):

        def lattice(t, scale):
            return [
                c + ((1 - t) * u + t * v - c) * scale for c, u, v in zip((x, z), a, b)
            ]

        # Open diagonals joining the central plaque to its rim.
        path = [
            lattice(t, q)
            for t, q in ((0, 1), (0.25, 0.757), (0.5, 0.98), (0.75, 0.757), (1, 1))
        ]
        ribbon(m, path, 0.012, ENAMEL, 0.042)
    size = r * (1.093 if text in '数信' else 0.919)
    m.extend(
        inscription(
            text, x, -0.052, z, size, size, GOLD, False, curve_resolution=2, flat=True
        )
    )


def scroll(m, sign, control):
    # Interpolate a sequence of offset, height and strip width stations.
    sample = []
    knots = [control[0], *control, control[-1]]
    for a, b, c, d in zip(knots, knots[1:], knots[2:], knots[3:]):
        for k in range(5):
            t = k / 5
            sample.append(
                tuple(
                    0.5
                    * (
                        2 * B
                        + (C - A) * t
                        + (2 * A - 5 * B + 4 * C - D) * t * t
                        + (3 * (B - C) - A + D) * t * t * t
                    )
                    for A, B, C, D in zip(a, b, c, d)
                )
            )
    sample.append(control[-1])
    ribbon(
        m,
        [(x * sign, h) for x, h, _ in sample],
        [w for _, _, w in sample],
        ENAMEL,
        0.124,
    )


def badge(m, side):
    x = side * 1.611
    z = 0.422
    disc(m, x, z, 0.222, 'eee7db', 24, 0.081)
    ribbon(m, circle(x, z, 0.222, 24), 0.022, ENAMEL, 0.098, closed=True)
    ribbon(m, circle(x, z, 0.181, 24), 0.011, ENAMEL, 0.091, closed=True)
    if side == 1:
        # Pi and the small radial graduation ticks.
        ribbon(
            m,
            [(x - 0.116, z + 0.049), (x + 0.113, z + 0.049)],
            0.025,
            ENAMEL,
            0.014,
            -0.054,
        )
        for u in (-0.053, 0.053):
            ribbon(
                m,
                [(x + u, z + 0.053), (x + u, z - 0.082), (x + u * 1.5, z - 0.114)],
                0.023,
                ENAMEL,
                0.014,
                -0.054,
            )
        for i in range(9):
            a = 0.27 + i * 0.322
            ribbon(
                m,
                [(x + q * math.cos(a), z + q * math.sin(a)) for q in (0.166, 0.197)],
                0.01,
                RETURN,
                0.009,
                -0.056,
            )
    else:
        pts = circle(x, z, 0.156, 10)
        for i in range(5):
            f = pts[i * 2]
            ribbon(m, [f, (x, z), pts[(i * 2 + 3) % 10]], 0.013, ENAMEL, 0.012, -0.053)


def sculpture():
    m = Mesh()
    m.box(0, 0, -0.173, 5.782, 0.505, 0.648, RETURN)
    m.box(0, 0, 0.095, 5.91, 0.562, 0.208, ENAMEL)
    m.box(0, 0, 0.187, 5.929, 0.574, 0.023, LIP)
    for i, ch in enumerate('厚德博学数严谨求是'):
        offset = i - 4
        x = math.copysign(0.454 * abs(offset) + 0.086, offset) if offset else 0
        octagon(m, x, 1.363 if offset else 1.43, 0.245 if offset else 0.351, ch)
    octagon(m, 0, 0.604, 0.351, '信')
    for x in (-0.106, 0.106):
        m.box(x, 0, 0.99, 0.049, 0.075, 1.62, RETURN)
    for side in (-1, 1):
        badge(m, side)
        scroll(
            m,
            side,
            [
                (0.433, 0.234, 0.055),
                (0.752, 0.276, 0.113),
                (1.14, 0.682, 0.076),
                (1.46, 0.759, 0.057),
                (1.786, 0.754, 0.058),
                (2.206, 1.041, 0.118),
                (2.39, 0.936, 0.118),
                (2.494, 0.738, 0.108),
            ],
        )
        scroll(
            m,
            side,
            [
                (0.641, 0.219, 0.068),
                (0.955, 0.386, 0.095),
                (1.116, 0.559, 0.109),
                (1.276, 0.536, 0.098),
                (1.311, 0.435, 0.082),
                (1.195, 0.453, 0.072),
                (1.175, 0.345, 0.118),
                (1.277, 0.255, 0.112),
            ],
        )
        scroll(
            m,
            side,
            [
                (2.652, 0.238, 0.048),
                (2.36, 0.325, 0.108),
                (2.169, 0.58, 0.114),
                (2.204, 0.811, 0.13),
                (2.363, 0.914, 0.134),
                (2.553, 0.778, 0.109),
                (2.534, 0.67, 0.073),
                (2.424, 0.664, 0.051),
                (2.457, 0.733, 0.033),
            ],
        )
        scroll(
            m,
            side,
            [
                (2.67, 0.264, 0.038),
                (2.522, 0.317, 0.115),
                (2.285, 0.247, 0.102),
                (2.025, 0.271, 0.096),
                (1.989, 0.416, 0.089),
                (2.047, 0.492, 0.056),
                (2.181, 0.441, 0.064),
            ],
        )
        m.box(side * 2.16, 0, 1.083, 0.064, 0.077, 0.23, RETURN)
    return m
