"""South lecturing hall. Hardware on the original steps and 64-bay drum."""

import math

from academic_hall import CAP, RADIUS
from college_facades import attach
from geometry import Mesh

STEEL = '78878c'
FRAME = '39494d'
BRASS = 'b8915b'


def sill(x, n, z, trim, stone, lights):
    """Slip reveals around the existing recessed 1.6 m doors without covering them."""

    def joint(l, r, h):
        stone.box(x + (l + r) / 2, n - 0.426, z + h, r - l, 0.016, 0.015, '9c9c96')

    for a, b in ((-5, -0.0), (0, 5)):
        for h in (2.551, 3.362, 4.173, 4.984, 5.795):
            joint(a, b, h)
    for d in (-4.169, -2.494, -0.81, 0.81, 2.494, 4.169):
        stone.box(x + d, n - 0.426, z + 3.051, 0.014, 0.014, 5.49, 'aeada6')
    for a, b in ((-5, -2.453), (-0.846, 0.846), (2.453, 5)):
        stone.box(x + (a + b) / 2, n - 0.444, z + 0.4, b - a, 0.066, 0.21, '95948d')
        for h in (0.93, 1.741):
            joint(a, b, h)
    for sign in (-1, 1):
        u = x + sign * 1.65
        for h, t in ((0.38, 0.124), (1.237, 0.049), (1.343, 0.018), (2.422, 0.046)):
            trim.box(u, n - 0.122, z + h, 1.56, 0.026, t, STEEL if h < 1 else 'a0a89b')
        for dx in (-0.079, 0.079):
            trim.line(
                (u + dx, n - 0.202, z + 1.012),
                (u + dx, n - 0.202, z + 1.574),
                0.023,
                BRASS,
                8,
            )
            for h in (1.061, 1.523):
                trim.line(
                    (u + dx, n - 0.125, z + h), (u + dx, n - 0.202, z + h), 0.021, BRASS
                )
        trim.box(u, n - 0.121, z + 0.315, 1.639, 0.26, 0.032, '8f8e7e')
        trim.box(u, n - 0.478, z + 2.715, 0.48, 0.112, 0.183, FRAME)
        lights.box(u, n - 0.541, z + 2.707, 0.384, 0.014, 0.085, 'b4dbb4')
        trim.box(u, n - 1.083, z + 5.77, 2.436, 0.288, 0.18, FRAME)
        lights.box(u, n - 1.083, z + 5.668, 2.202, 0.194, 0.038, 'fff0d9')
    for d in (-3.0, 0, 3.0):
        trim.box(x + d, n - 0.526, z + 2.191, 0.126, 0.22, 0.644, FRAME)
        lights.box(x + d, n - 0.632, z + 2.188, 0.085, 0.026, 0.463, 'ffe8c2')


def flight(x, n, z, side, metal, stone, lights):
    """Connect a mid-landing, two handrails and the missing drum-side return."""
    base = n - 2.75

    def p(u, v, h):
        return x + side * (3.76 + u), base + v, z + h

    for j in range(30):
        d = 0.305 * j + (1.38 if j >= 15 else 0)
        h = 0.37 + 0.178 * (j + 1)
        # Fine contrasting inserts just behind the existing metal nose.
        for off in (0.103, 0.148):
            stone.box(*p(d + off, 0, h + 0.006), 0.017, 2.053, 0.013, '817e74')
        if j % 4 == 1:
            for v in (-0.91, 0.91):
                metal.box(*p(d - 0.008, v, h - 0.088), 0.024, 0.173, 0.08, FRAME)
                lights.box(*p(d - 0.022, v, h - 0.088), 0.013, 0.11, 0.046, 'ffdfad')
    for v in (-1.04, 1.04):
        for d in (4.85, 5.126, 5.402, 5.678):
            metal.line(p(d, v, 3.034), p(d, v, 4.149), 0.021, STEEL, 5)
        for a, b, h, j in (
            (0, 4.575, 0.37, 3.04),
            (4.575, 5.955, 3.04, 3.04),
            (5.955, 10.53, 3.04, 5.71),
        ):
            metal.line(p(a, v, h + 0.39), p(b, v, j + 0.39), 0.021, STEEL)
            metal.line(p(a, v, h + 1.117), p(b, v, j + 1.117), 0.027, 'b3ada3')
        metal.line(p(0, v, 1.48), p(-0.292, v, 1.48), 0.037, STEEL)
        metal.line(p(-0.292, v, 1.48), p(-0.292, v, 1.268), 0.036, STEEL)
    # Upper landing is 2.14 m across. Stop either side on the curved wall.
    for h in (0.17, 0.365, 0.56, 0.755, 0.95, 1.08):
        r = 0.038 if h > 1 else 0.017
        metal.line(p(10.53, 1.04, 5.71 + h), p(10.53, 3.13, 5.71 + h), r, STEEL)
        if h > 1:
            continue
        metal.line(p(10.53, -1.04, 5.71 + h), p(12.53, -1.04, 5.71 + h), r, STEEL)
        metal.line(p(12.53, -1.04, 5.71 + h), p(12.53, 4.22, 5.71 + h), r, STEEL)
    for u, v in ((10.53, 2.085), (10.53, 3.11), (11.53, -1.04)):
        metal.line(p(u, v, 5.71), p(u, v, 6.79), 0.033, STEEL)

    # A double door fits between the sixth and seventh curtain mullions.
    def drum(i):
        a = side * math.tau * i / 64
        return x + 25.54 * math.sin(a), n + 16 - 18.96 * math.cos(a)

    a, b = (drum(i) for i in ((6, 7) if side == 1 else (7, 6)))
    w = math.dist(a, b)
    axis = (
        *(0.5 * (l + r) for l, r in zip(a, b)),
        math.atan2(b[1] - a[1], b[0] - a[0]),
        w,
    )
    door = Mesh()
    door.box(0, -0.179, 0.12, w - 0.13, 0.375, 0.24, 'bcbbae')
    door.box(0, -0.121, 0.334, w - 0.16, 0.258, 0.242, 'd1d1c7')
    for k in (-1, 0, 1):
        door.box(k * (w / 2 - 0.156), -0.102, 1.672, 0.069, 0.156, 2.467, STEEL)
    for h in (0.532, 1.444, 2.88):
        door.box(0, -0.119, h, w - 0.262, 0.127, 0.079, STEEL)
    for k in (-1, 1):
        door.box(0.094 * k, -0.211, 1.478, 0.036, 0.054, 0.681, BRASS)
    attach(metal, door, axis, z + 5.71)


def ring(height, trim, lights):
    """Thin bronze edge under the overhang, concentric with the actual cap."""

    def point(i, r, h):
        a = math.tau * i / 48
        return CAP[0] + r * math.sin(a), CAP[1] - r * math.cos(a), height + h

    for i in range(48):
        for obj, r, a, b, c in (
            (trim, 0.096, 0.222, 0.446, '946843'),
            (lights, 0.101, 0.128, 0.198, 'ffc389'),
        ):
            obj.face(
                [
                    point(i, RADIUS + r, a),
                    point(i + 1, RADIUS + r, a),
                    point(i + 1, RADIUS + r, b),
                    point(i, RADIUS + r, b),
                ],
                c,
            )
        trim.line(point(i, 26.8, -1.15), point(i + 1, 26.8, -0.13), 0.054, '626e73')
        if i % 2 == 0:
            trim.cylinder(*point(i, 28.5, -0.106), 0.229, 0.117, FRAME, 10)
            lights.cylinder(*point(i, 28.5, -0.167), 0.167, 0.02, 'ffe3b4', 10)


def entry(x, n, z, height, metal, stone, lights):
    sill(x, n, z, metal, stone, lights)
    for side in (-1, 1):
        flight(x, n, z, side, metal, stone, lights)
    ring(z + height, metal, lights)


def gallery(x, n, z, height, lights):
    """Silhouette visible through the outer drum, not a room or seating plan.

    An inner wall keeps the outside world out of the reflections. Recessed
    ledges and a freestanding colonnade give the lobby its real parallax.
    """
    frame = Mesh()
    sill = z + 5.86
    top = z + height - 1.36
    pitch = (top - sill) / 5

    def p(i, d, h):
        a = math.tau * i / 64
        return x + (25.54 - d) * math.sin(a), n + 16 - (18.96 - d) * math.cos(a), h

    for i in range(64):

        def strip(obj, d, a, b, color, e=None):
            e = d if e is None else e
            obj.face([p(i, d, a), p(i + 1, d, a), p(i + 1, e, b), p(i, e, b)], color)

        # The gallery floor joins the back of the exposed 3.60 m overhang.
        strip(frame, 0.032, sill + 0.041, sill + 0.041, 'bdb5a7', 6.83)
        strip(
            frame,
            6.62,
            sill,
            top + 0.13,
            ('555956', '615953', '545355', '515051')[i % 4],
        )
        strip(frame, 6.82, top, top, '494949', 0.04)
        for j in range(5):
            level = sill + j * pitch
            recess = 3.29 if j in (1, 2) else 4.64
            if j:
                strip(
                    frame,
                    recess,
                    level - 0.52,
                    level + 0.106,
                    'a3a49e' if j <= 2 else '72746f',
                )
                strip(frame, recess, level + 0.106, level + 0.106, '897f71', 6.65)
                strip(frame, 6.65, level - 0.52, level - 0.52, '797875', recess)
                if j < 3:
                    strip(frame, recess + 0.15, level + 1.021, level + 1.114, 'cccbc0')
                    frame.line(
                        p(i, recess + 0.14, level + 0.1),
                        p(i, recess + 0.14, level + 1.104),
                        0.045,
                        '797c76',
                    )
            if i % 4 != 3 and (j <= 1 or i % 2 == 0):
                strip(
                    lights,
                    recess + 0.45,
                    level + pitch - 0.648,
                    level + pitch - 0.595,
                    'ffe7c6',
                )
            if j < 2:
                strip(
                    frame,
                    6.553,
                    level + 0.21,
                    level + 2.91,
                    '82918e' if i % 3 == 1 else '35474c',
                )
                frame.line(p(i, 6.47, level), p(i, 6.47, level + 3.04), 0.067, '999a94')
                strip(frame, 6.418, level + 2.88, level + 3.091, 'b3b1a7')
                strip(frame, 6.46, level + 0.13, level + 0.31, '646a68')
                strip(frame, 6.456, level + 2.36, level + 2.44, '878986')
        if i % 4 == 2:
            frame.line(p(i, 1.41, sill), p(i, 1.41, top), 0.247, 'c1c4be', 10)
            frame.line(p(i, 1.41, top - 3.768), p(i - 2, 0.62, top), 0.087, 'acaea7')
            frame.line(p(i, 1.41, top - 3.768), p(i + 2, 0.62, top), 0.087, 'acaea7')
    return frame
