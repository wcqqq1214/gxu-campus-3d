"""Unbranded, parked campus vehicles in the existing faculty parking bays.

+Y faces forward. Each pair of tyres is sprung independently. The deck height
function samples the actual paved mesh, not the coarse campus DEM.
"""

import math
from functools import lru_cache

from court_garden import point
from geometry import Mesh

PAINT = {
    # rocker, door, shoulder, roof
    'pearl': ('909795', 'd4d5cd', 'efeee5', 'faf8f0'),
    'silver': ('666e73', '9da5a6', 'bfc5c7', 'd4d9d9'),
    'ink': ('1b2127', '303942', '464f58', '596675'),
    'claret': ('55272c', '753436', '913e39', 'a9564b'),
    'blue': ('1e3555', '2b5285', '416da9', '608bb4'),
    'teal': ('203c40', '456b6b', '648887', '829e9f'),
}
AXLE, TRACK, RADIUS = 1.332, 0.768, 0.313
TRIM, SHADE, TREAD, SATIN, CHROME = '272b2e', '181c20', '252629', '7c8488', 'c6cdcd'


def wheel(m, sign, v):
    """A tyre with a rounded shoulder, inset rim, brake and five split spokes."""
    n = 16

    def at(radius, u, t):
        a = t * math.tau / n
        return (
            sign * (TRACK + u),
            v + radius * math.sin(a),
            RADIUS - radius * math.cos(a),
        )

    def quad(p, c):
        m.face(p if sign > 0 else p[::-1], c)

    # Walk from the inner brake face towards the external hub.
    last = None
    for r, d, c in (
        (0.27, -0.094, TREAD),
        (0.304, -0.079, SHADE),
        (RADIUS, -0.055, TREAD),
        (RADIUS, 0.055, '202124'),
        (0.302, 0.081, TREAD),
        (0.274, 0.093, '313235'),
        (0.205, 0.091, TREAD),
        (0.195, 0.098, SATIN),
        (0.178, 0.098, CHROME),
        (0.17, 0.063, '495259'),
    ):
        ring = [at(r, d, i) for i in range(n)]
        if last:
            for j in range(n):
                quad([last[j - 1], last[j], ring[j], ring[j - 1]], c)
        else:
            quad(ring[::-1], SHADE)
        last = ring
    quad(last, '393d40')
    for i in range(5):
        j = i * n / 5
        quad(
            [
                at(0.053, 0.10, j - 0.78),
                at(0.191, 0.095, j - 0.52),
                at(0.191, 0.095, j - 0.07),
                at(0.063, 0.1, j + 0.39),
            ],
            'a6acac',
        )
        quad(
            [
                at(0.053, 0.102, j - 0.32),
                at(0.19, 0.098, j + 0.34),
                at(0.19, 0.098, j + 0.63),
                at(0.044, 0.102, j + 0.43),
            ],
            'd5d9d7',
        )
    for r, d, c in ((0.063, 0.103, CHROME), (0.038, 0.106, '626669')):
        quad([at(r, d, i * 2) for i in range(8)], c)


def body_shell(m, paint, hatch):
    base, door, edge, roof = paint
    tail = -2.065 if hatch else -2.297
    nose = 2.242
    belt = 0.911 if hatch else 0.878
    # Each station gives the longitudinal coordinate, half width, sill height
    # and shoulder height. The lower edge follows the wheel cut-outs.
    stations = [
        (tail, 0.645, 0.303, belt - 0.069),
        (tail + 0.11, 0.804, 0.271, belt + 0.011),
    ]
    for axle in (-AXLE, AXLE):
        if axle > 0:
            stations.extend(
                [
                    (-0.74, 0.884, 0.184, belt - 0.022),
                    (0.61, 0.882, 0.184, belt - 0.045),
                ]
            )
        stations.append((axle - 0.381, 0.86, 0.204, belt - 0.035 * axle))
        for j in range(9):
            t = math.pi * j / 8
            v = axle - 0.368 * math.cos(t)
            stations.append(
                (
                    v,
                    0.885 - 0.022 * (abs(v) - 1.25),
                    RADIUS + 0.369 * math.sin(t),
                    belt - 0.035 * v,
                )
            )
        stations.append((axle + 0.381, 0.857, 0.225, belt - 0.035 * axle))
    stations.extend(
        [
            (1.925, 0.846, 0.241, 0.775),
            (2.137, 0.77, 0.262, 0.71),
            (nose, 0.561, 0.283, 0.675),
        ]
    )

    def side(sign, p, c):
        m.face(p if sign == 1 else p[::-1], c)

    for sign in (-1, 1):
        last = None
        for v, w, lo, hi in stations:
            x = sign * w
            row = [
                (0.81 * x, v, lo + 0.025),
                (0.967 * x, v, lo),
                (1.01 * x, v, lo + 0.044),
                (x, v, 0.68 * hi + 0.32 * lo),
                (0.997 * x, v, hi - 0.069),
                (0.931 * x, v, hi - 0.007),
                (0.798 * x, v, hi + 0.035),
                (0, v, hi + 0.063),
            ]
            if last:
                for j, c in enumerate((SHADE, base, door, door, edge, edge, door)):
                    side(sign, [last[j], row[j], row[j + 1], last[j + 1]], c)
            last = row
        # Spring line, door seams, window trim and pull handles.
        for a, b in ((-0.927, -0.233), (-0.21, 0.936)):
            m.line(
                (sign * 0.885, a, belt - 0.087 - 0.024 * a),
                (sign * 0.885, b, belt - 0.087 - 0.024 * b),
                0.009,
                edge,
                4,
            )
            m.box(
                sign * 0.893,
                a + 0.152,
                belt - 0.168 - 0.026 * a,
                0.036,
                0.16,
                0.039,
                CHROME,
            )
            m.box(
                sign * 0.89,
                a + 0.152,
                belt - 0.19 - 0.026 * a,
                0.026,
                0.171,
                0.014,
                base,
            )
        for y in (-0.959, -0.235, 0.95):
            m.line(
                (sign * 0.881, y, 0.269),
                (sign * 0.889, y, belt - 0.059 - 0.03 * y),
                0.0065,
                base,
                4,
            )
        m.box(sign * 0.877, 0, 0.226, 0.055, 1.91, 0.085, base)
        m.box(sign * 0.889, 0, 0.267, 0.034, 1.86, 0.021, SATIN)
        for y in (-AXLE, AXLE):
            for i in range(8):

                def arc(j, r):
                    t = j * math.pi / 8
                    v = y - r * math.cos(t)
                    return (
                        sign * (0.894 - 0.022 * (abs(v) - 1.25)),
                        v,
                        RADIUS + r * math.sin(t),
                    )

                side(
                    sign,
                    [arc(i, 0.369), arc(i + 1, 0.369), arc(i + 1, 0.39), arc(i, 0.39)],
                    base,
                )
        # Mirror pedestals and two-tone shells.
        m.line(
            (sign * 0.792, 0.788, belt + 0.048),
            (sign * 0.955, 0.727, belt + 0.089),
            0.034,
            TRIM,
            6,
        )
        m.box(sign * 0.97, 0.73, belt + 0.09, 0.182, 0.118, 0.096, TRIM, sign * 0.22)
        m.box(sign * 0.969, 0.74, belt + 0.135, 0.189, 0.135, 0.064, edge, sign * 0.22)
        m.box(sign * 0.97, 0.67, belt + 0.097, 0.134, 0.018, 0.067, SATIN, sign * 0.22)

    m.box(0, 0.02, 0.309, 1.452, 3.9, 0.24, SHADE)
    for y in (-AXLE, AXLE):
        m.box(0, y, 0.513, 1.481, 0.711, 0.364, SHADE)
    return tail, nose, belt


def cabin(m, paint, hatch, belt):
    base, door, edge, roof = paint
    # Continuous shoulder-to-roof sections. Shallow station intervals form
    # the A and C pillars, with a slightly inset B pillar between the doors.
    extra = 0.109 if hatch else 0
    br = -1.873 if hatch else -1.663
    levels = [
        (br, 0.821, belt + 0.053, -1.857 if hatch else -1.631, 0.75, belt + 0.071),
        (
            br + 0.137,
            0.823,
            belt + 0.034,
            -1.497 if hatch else -0.937,
            0.679,
            1.361 + extra,
        ),
        (-1.14, 0.826, belt + 0.017, -1.194 if hatch else -0.812, 0.683, 1.405 + extra),
        (
            -1.058,
            0.828,
            belt + 0.013,
            -1.103 if hatch else -0.736,
            0.684,
            1.414 + extra,
        ),
        (-0.297, 0.829, belt - 0.012, -0.30, 0.681, 1.45 + extra),
        (-0.193, 0.83, belt - 0.015, -0.19, 0.68, 1.45 + extra),
        (0.921, 0.832, belt - 0.047, 0.343, 0.68, 1.382 + extra),
        (1.079, 0.815, belt - 0.055, 0.413, 0.659, 1.358 + extra),
    ]
    for sign in (-1, 1):

        def face(q, c):
            m.face(q if sign > 0 else q[::-1], c)

        def line(p, q, r, c):
            m.line(p, q, r, c, 5)

        lower = []
        upper = []
        for a, x, z, b, w, h in levels:
            lower.append((sign * x, a, z))
            upper.append((sign * w, b, h))

        def arch(pt):
            x, y, z = pt
            return [
                pt,
                (x * 0.91, y, z + 0.041),
                (x * 0.72, y, z + 0.059),
                (0, y, z + 0.077),
            ]

        for j, c in enumerate((door, '354753', TRIM, '324754', SHADE, '394e5a', door)):
            a, b = lower[j : j + 2]
            d, e = upper[j : j + 2]
            face([a, b, e, d], c)
            face([(a[0], a[1], a[2] - 0.11), (b[0], b[1], b[2] - 0.11), b, a], door)
            line(a, b, 0.012, CHROME)
            line(d, e, 0.017, TRIM if 0 < j < 6 else edge)
            if j:
                left, right = arch(d), arch(e)
                for k, tint in enumerate((door, edge, roof)):
                    face([left[k], right[k], right[k + 1], left[k + 1]], tint)
        for j, k in ((0, 1), (-1, -1)):
            x, v, z = lower[j]
            a = [
                lower[j],
                (0.91 * x, v, z + 0.04),
                (0.72 * x, v, z + 0.057),
                (0, v, z + 0.076),
            ]
            b = arch(upper[k])
            for i in range(3):
                shell = [a[i], a[i + 1], b[i + 1], b[i]]
                face(shell if j == 0 else shell[::-1], (base, '3a4e57', '435968')[i])
            line(lower[j], upper[k], 0.032, edge)
        if hatch and sign > 0:
            m.box(0, -1.548, 1.529, 1.4, 0.19, 0.049, door)
            m.box(0, -1.643, 1.526, 0.55, 0.01, 0.024, '952b27')
        elif not hatch:
            m.line(
                (sign * 0.62, 1.011, belt + 0.013),
                (sign * 0.08, 1.014, belt + 0.049),
                0.012,
                TRIM,
                5,
            )


def ends(m, paint, tail, nose, hatch):
    base, door, edge, _ = paint
    for sign, v, w, z in (
        (1, nose, 0.56, 0.674),
        (-1, tail, 0.644, 0.834 if hatch else 0.806),
    ):
        m.box(0, v - sign * 0.046, (z + 0.261) / 2, w * 2, 0.137, z - 0.219, door)
        m.box(0, v + sign * 0.014, 0.32, w * 2 + 0.02, 0.045, 0.115, TRIM)
        m.box(0, v + sign * 0.035, 0.407, w * 2 - 0.063, 0.041, 0.055, edge)
        m.box(0, v + sign * 0.067, 0.474, 0.462, 0.026, 0.146, TRIM)
        m.box(0, v + sign * 0.084, 0.475, 0.407, 0.012, 0.117, '254a78')
        for s in (-1, 1):
            v1 = v - sign * 0.106
            x1 = 0.77 if sign > 0 else 0.803
            edge_y = v + 0.027 * sign
            q = [
                (s * x1, v1, 0.268),
                (s * w, edge_y, 0.283),
                (s * w, edge_y, z),
                (s * x1, v1, z + 0.034),
            ]
            m.face(q if s * sign > 0 else q[::-1], door)
            if sign > 0:
                lamp = [
                    (s * 0.378, v + 0.025, 0.581),
                    (s * 0.556, v + 0.033, 0.55),
                    (s * 0.762, v - 0.097, 0.644),
                    (s * 0.816, v - 0.201, 0.751),
                    (s * 0.565, v + 0.027, 0.669),
                    (s * 0.435, v + 0.026, 0.65),
                ]
                m.face(lamp[::-1] if s > 0 else lamp, 'b2c1c1')
                for a, b in zip(lamp[1:3], lamp[2:4]):
                    m.line(a, b, 0.014, 'e8f1ef', 5)
                m.line(lamp[2], lamp[3], 0.01, 'cb873b', 4)
                m.box(s * 0.467, v + 0.046, 0.372, 0.138, 0.022, 0.05, '717a7a')
            else:
                q = [
                    (s * 0.366, v - 0.031, z - 0.151),
                    (s * 0.657, v - 0.039, z - 0.168),
                    (s * 0.804, v + 0.089, z - 0.106),
                    (s * 0.842, v + 0.174, z + 0.022),
                    (s * 0.612, v - 0.035, z - 0.018),
                    (s * 0.41, v - 0.031, z - 0.045),
                ]
                m.face(q if s > 0 else q[::-1], 'a12523')
                m.line(q[1], q[2], 0.022, 'df4531', 5)
                m.box(s * 0.522, v - 0.037, z - 0.097, 0.169, 0.024, 0.032, 'dabab0')
                m.box(s * 0.454, v - 0.046, 0.316, 0.135, 0.02, 0.041, '762521')
        if sign > 0:
            m.box(0, v + 0.041, 0.57, 0.774, 0.045, 0.211, SHADE)
            for dz in (0, 0.052, 0.103):
                m.box(0, v + 0.065, 0.562 + dz, 0.781, 0.016, 0.01, SATIN)
        else:
            m.box(0, v - 0.039, z - 0.183, 0.765, 0.012, 0.021, CHROME)


@lru_cache(maxsize=None)
def shell(color, hatch):
    m = Mesh()
    tail, nose, belt = body_shell(m, PAINT[color], hatch)
    cabin(m, PAINT[color], hatch, belt)
    ends(m, PAINT[color], tail, nose, hatch)
    return m


def parked_car(mesh, seats, height, x, y, angle, color, *, hatch=False):
    """Seat wheels on a possibly twisted slab. Preserve a planar chassis."""

    def at(u, v):
        return point(x, y, angle, u, v)

    feet = []
    for i in (-1, 1):
        for j in (-1, 1):
            u, v = i * TRACK, j * AXLE
            t = height(*at(u, v))
            feet.append((u, v, t))
            rim = Mesh()
            wheel(rim, i, v)
            slope = (height(*at(u + 0.061, v)) - height(*at(u - 0.061, v))) / 0.122
            rim.v = [(*at(a, b), t + 0.002 + c + slope * (a - u)) for a, b, c in rim.v]
            mesh.extend(rim)
    z = sum(h for _, _, h in feet) / 4
    du = sum(a * h for a, _, h in feet) / (4 * TRACK**2)
    dv = sum(b * h for _, b, h in feet) / (4 * AXLE**2)
    if (
        max(abs(z + du * u + dv * v - h) for u, v, h in feet) > 0.085
        or math.hypot(du, dv) > 0.135
    ):
        raise ValueError(('Reposition on a flatter bay', x, y, feet))
    model = shell(color, hatch)
    start = len(mesh.v)
    mesh.extend(model)
    mesh.v[start:] = [(*at(a, b), z + du * a + dv * b + c) for a, b, c in model.v]
    seats.append([[round(q, 5) for q in (*at(u, v), h)] for u, v, h in feet])
