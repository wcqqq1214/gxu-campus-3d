"""Close finishes keyed to Junwu Academy's surveyed north and east elevations."""

import math

from court_garden import seed
from geometry import Mesh
from junwu_academy import (
    CORNER,
    DOOR,
    DOOR_PLANE,
    FACE,
    FLOOR,
    JOINT,
    LOWER,
    PIERS,
    RECESS,
    SIDE_WINDOWS,
    SILL,
    STAIRS,
    STOREY,
    WALL,
    hips,
    offices,
)
from south_gate import inscription

TILE = 'dfa365'
BROWN = '574333'
SILL_STONE = 'b1a28e'


def brickwork(m, x, base):
    # Stretcher bond across the front and both returns. Recessed, buff joints
    # have actual width so the piers read clearly against the pale soffit.
    rng = seed(x, FACE)
    tints = ['a16050', '985445', 'a5614d', '9f5d4f', 'a96555']

    def face(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        for k in range(122):
            z = base + k * 0.087
            for i in range(4):
                u = max(0, (i - (k % 2) * 0.5) / 3)
                v = min(1, (i + 1 - (k % 2) * 0.5) / 3)
                if v <= u:
                    continue
                m.face(
                    [
                        (a[0] + dx * p, a[1] + dy * p, z + h)
                        for p, h in [
                            (u + 0.004, 0),
                            (v - 0.004, 0),
                            (v - 0.004, 0.082),
                            (u + 0.004, 0.082),
                        ]
                    ],
                    rng.choice(tints),
                )

    a, b = x - 0.386, x + 0.386
    n = FACE + 0.399
    m.box(x, FACE + 0.011, base + 5.313, 0.767, 0.77, 10.626, 'ae8c7b')
    face((b, n), (a, n))
    face((a, n), (a, n - 0.77))
    face((b, n - 0.77), (b, n))
    m.box(x, FACE + 0.018, base + 0.118, 0.796, 0.781, 0.236, '724937')


def plaque(m, base):
    x, n = PIERS[3], FACE + 0.421
    m.box(x, n, base + 2.16, 0.409, 0.087, 2.032, '663a2e')
    m.box(x, n + 0.054, base + 2.16, 0.362, 0.026, 1.981, '462927')
    for i, char in enumerate('君武学堂'):
        glyph = inscription(
            char,
            x,
            n + 0.076,
            base + 2.822 - 0.451 * i,
            0.287,
            0.318,
            'f1c275',
            False,
            curve_resolution=2,
        )
        glyph.rotate_z(x, n + 0.076, math.pi)
        m.extend(glyph)


def barred(m, x, n, bottom, w, h):
    # The vertical bars sit forward of the pane and the white casing.
    count = max(3, round(w / 0.155))
    for i in range(count + 1):
        m.box(
            x + w * (i / count - 0.5),
            n + 0.254,
            bottom + h / 2,
            0.021,
            0.025,
            h + 0.028,
            BROWN,
        )
    for y in (0, h * 0.752, h):
        m.box(x, n + 0.263, bottom + y, w + 0.037, 0.03, 0.029, BROWN)
    m.box(x, n + 0.188, bottom - 0.054, w + 0.164, 0.209, 0.071, SILL_STONE)


def leaves(m, x, n, z, w):
    m.box(x, n + 0.002, z + 1.08, w - 0.061, 0.025, 2.105, '4c322a')
    for sign in (-1, 1):
        m.box(
            x + sign * (w / 2 - 0.017), n + 0.01, z + 1.079, 0.042, 0.035, 2.158, BROWN
        )
    m.box(x, n + 0.011, z + 2.149, w + 0.02, 0.048, 0.066, BROWN)
    m.box(x, n + 0.008, z + 2.246, 0.254, 0.015, 0.097, '38577c')
    m.box(x - 0.317, n + 0.025, z + 0.955, 0.069, 0.031, 0.263, 'a3987d')
    m.line(
        (x - 0.324, n + 0.069, z + 0.997),
        (x - 0.183, n + 0.069, z + 0.997),
        0.016,
        'ccbda3',
    )
    m.box(x - 0.318, n + 0.045, z + 0.997, 0.031, 0.064, 0.036, 'a69879')


def gallery(m, lights, z):
    base = z + FLOOR
    for x in PIERS:
        brickwork(m, x, base)
    plaque(m, base)
    for k in range(3):
        floor = base + STOREY * k
        lid = floor + STOREY - (0.23 if k < 2 else 0.09)
        for x, w, is_door in offices():
            if is_door:
                leaves(m, x, WALL + 0.105, floor, w)
            else:
                barred(m, x, WALL, floor + SILL, w, 2.084)
        for i, (x, u) in enumerate(zip(PIERS, PIERS[1:])):
            length = u - x - 0.776
            mid = (x + u) / 2
            if k:
                m.box(mid, FACE + 0.068, floor + 0.043, length, 0.633, 0.554, TILE)
                m.box(mid, FACE + 0.352, floor + 0.314, length, 0.079, 0.037, 'eaba79')
                m.box(mid, FACE + 0.31, floor - 0.237, length, 0.141, 0.039, 'b08c66')
            m.box(mid, FACE - 0.731, lid - 0.091, 0.191, 1.714, 0.182, 'e2dac9')
            if i != 1:
                m.box(
                    mid,
                    WALL + 0.092,
                    lid - 0.319,
                    length + 0.76,
                    0.077,
                    0.063,
                    'cac2b5',
                )
            for side in (-1, 1):
                cx = mid + 1.371 * side
                m.cylinder(cx, FACE - 0.797, lid - 0.037, 0.178, 0.075, '9e9f97', 10)
                lights.cylinder(
                    cx, FACE - 0.797, lid - 0.085, 0.142, 0.036, 'fff1cd', 10
                )
        for i in (0, 2, 5):
            x = PIERS[i] + 2.89
            m.box(x, WALL + 0.043, floor + 1.85, 0.367, 0.037, 1.072, '65818a')
            m.box(x, WALL + 0.067, floor + 1.86, 0.329, 0.019, 0.948, 'a4bfc3')
            m.box(x, WALL + 0.081, floor + 1.571, 0.261, 0.008, 0.136, '648794')
        # Warm, rendered stair end with a rectangular aperture on each floor.
        side = STAIRS[1][0] + STAIRS[1][1] / 2
        m.box(
            (side + JOINT) / 2,
            FACE + 0.398,
            floor + STOREY / 2,
            JOINT - side,
            0.042,
            STOREY,
            TILE,
        )
        for level in (0.392, STOREY - 0.393):
            if k == 0 and level < 1:
                continue
            m.box(
                (side + PIERS[-1]) / 2,
                FACE + 0.396,
                floor + level,
                side - PIERS[-1],
                0.03,
                0.784,
                TILE,
            )
        for a in (-0.139, 0.139):
            for t in (0, 0.274):
                m.box(
                    JOINT - 0.528 + a,
                    FACE + 0.428,
                    floor + 2.52 + t,
                    0.116,
                    0.019,
                    0.112,
                    '795a43',
                )
    roof = base + 3 * STOREY
    m.box(-262.93, -965.346, roof + 0.113, 39.863, 0.042, 0.159, '9f5046')
    m.box(-262.93, -965.339, roof + 0.202, 39.939, 0.087, 0.064, 'ded4b9')


def ridge_tiles(m, eave):
    faces, edges = hips(eave)
    # Reuse the actual hip triangles for every course. A straight line at
    # constant height intersects both sloping sides without overhanging a valley.
    for i, polygon in enumerate(faces):
        for k in range(23):
            h = eave + 0.029 + 0.086 * k
            points = []
            for a, b in zip(polygon, polygon[1:] + polygon[:1]):
                if min(a[2], b[2]) <= h < max(a[2], b[2]):
                    t = (h - a[2]) / (b[2] - a[2])
                    points.append(
                        (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, h + 0.008)
                    )
            if len(points) == 2 and math.dist(*points) > 0.061:
                m.line(*points, 0.017, '98503b' if (i + k) % 3 else '874639', 4)
        axis = 0 if i in (0, 1, 3, 5) else 1
        left = min(p[axis] for p in polygon)
        right = max(p[axis] for p in polygon)
        for k in range(math.ceil((right - left) / 0.221)):
            pos = left + 0.095 + 0.221 * k
            points = []
            for a, b in zip(polygon, polygon[1:] + polygon[:1]):
                if min(a[axis], b[axis]) <= pos < max(a[axis], b[axis]):
                    t = (pos - a[axis]) / (b[axis] - a[axis])
                    x, y, h = (p + (q - p) * t for p, q in zip(a, b))
                    points.append((x, y, h + 0.018))
            if len(points) == 2 and math.dist(*points) > 0.056:
                m.line(
                    *points,
                    0.038,
                    ('a55741', 'ac5f4a', 'b4634a', 'b1674b')[(i + k * 19) % 4],
                    5,
                )
    for a, b in edges:
        m.line(a, b, 0.094, '873f31', 8)
        m.line((*a[:2], a[2] + 0.082), (*b[:2], b[2] + 0.082), 0.068, 'ad5645', 7)


def pink_wing(m, lights, z):
    base = z + LOWER
    eave = base + 2 * STOREY
    ridge_tiles(m, eave)
    # Horizontal rendered strips wrap both steps in the plan. Stop the
    # low plinth at the doorway and let the middle band run above the hood.
    for a, b in [
        ((JOINT, WALL), (-206.2, WALL)),
        ((-206.2, WALL), (-206.2, RECESS)),
        ((-206.2, RECESS), (-193.395, RECESS)),
        ((-193.395, RECESS), (-193.395, -981.465)),
        ((-193.395, -981.465), (-206.2, -981.465)),
        ((-206.2, -981.405), (JOINT, -981.405)),
    ]:
        yaw = math.atan2(b[1] - a[1], b[0] - a[0])
        cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        w = math.dist(a, b)
        for height, thick, tone in [
            (-0.119, 0.86, '918779'),
            (0.599, 0.577, 'dca573'),
            (3.648, 1.579, 'e2ac78'),
            (6.742, 0.176, 'd89c60'),
            (6.89, 0.118, 'b98262'),
        ]:
            if a == (CORNER, WALL) and height < 1:
                for p, q in ((RECESS, DOOR - 0.846), (DOOR + 0.846, WALL)):
                    m.box(CORNER, (p + q) / 2, base + height, 0.066, q - p, thick, tone)
            else:
                m.box(cx, cy, base + height, w + 0.034, 0.058, thick, tone, yaw)
    for j in range(9):
        x = -241.252 + j * 4.092
        for k in (0, 1):
            barred(m, x, WALL, base + STOREY * k + 0.987, 1.554, 1.791)
    for x in SIDE_WINDOWS:
        for k in (0, 1):
            barred(m, x, RECESS, base + STOREY * k + 0.995, 1.231, 1.73)
    upper = Mesh()
    barred(upper, 0, 0, base + 4.606, 1.15, 1.862)
    upper.v = [(CORNER + y, DOOR - x, h) for x, y, h in upper.v]
    m.extend(upper)
    for sign in (-1, 1):
        n = DOOR + sign * 0.409
        m.box(DOOR_PLANE + 0.123, n, base + 1.212, 0.056, 0.797, 2.423, '4b2e29')
        for h in (0.583, 1.753):
            m.box(DOOR_PLANE + 0.162, n, base + h, 0.027, 0.634, 1.016, '684039')
        n = DOOR + sign * 0.087
        m.line(
            (DOOR_PLANE + 0.237, n, base + 0.927),
            (DOOR_PLANE + 0.237, n, base + 1.418),
            0.021,
            'b7a586',
        )
        for h in (0.969, 1.365):
            m.line(
                (DOOR_PLANE + 0.152, n, base + h),
                (DOOR_PLANE + 0.235, n, base + h),
                0.019,
                '93856d',
            )
    m.box(CORNER + 1.881, DOOR, base + 2.756, 0.112, 2.481, 0.216, '85694f')
    lights.box(CORNER + 0.39, DOOR, base + 2.601, 0.239, 0.411, 0.066, 'ffe5a7')
    for x in (-242.497, -221.111, -206.474, -194.31):
        y = WALL + 0.157 if x < -206 else RECESS + 0.12
        m.cylinder(x, y, base + 3.301, 0.067, 7.019, 'd7ccaf', 8)
        for h in (0.69, 2.41, 4.17, 5.892):
            m.cylinder(x, y, base + h, 0.084, 0.069, '84847c', 8)
            m.box(x, y - 0.081, base + h, 0.077, 0.162, 0.037, '777671')


def fixtures(z):
    m, lights = Mesh(), Mesh()
    gallery(m, lights, z)
    pink_wing(m, lights, z)
    return m, lights
