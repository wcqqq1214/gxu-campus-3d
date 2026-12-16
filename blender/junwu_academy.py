"""Junwu Academy between the language building and Mechanical Engineering.

2019 views show a tall arcaded bank, an open stair at the colour change
and a two-storey hip roof beyond. Bay ends, concealed walls and rise are
inferred inside the existing map outline. Positions use campus metres.
"""

import math

from college_details import pane
from geometry import Mesh

WEST = -282.48
JOINT = -243.38
WALL = -967.895
PIERS = tuple(-282.048 + 5.766 * i for i in range(7))
FACE = -966.314
FLOOR = 0.806
STOREY = 3.55
LOWER = 0.227
# The northeast approach and the view from the east show the door in
# the short, east-facing return. The longer north face has three windows.
DOOR = -970.557
CORNER = -206.2
DOOR_PLANE = CORNER - 0.583
SIDE_WINDOWS = (-204.39, -201.882, -199.032)
RECESS = -971.79
STAIRS = ((PIERS[1] + 1.708, 2.575), (PIERS[-1] + 1.279, 1.709))
SILL = 0.923


def hips(z):
    """Equal pitches meet at the re-entrant corner without overlapping roofs."""
    w, c, e = -243.356, -205.606, -192.794
    n, s, step = -967.269, -982.078, -971.174
    u, v = (n - s) / 2, (step - s) / 2
    slope = 0.259
    a, b, d = (w, s, z), (e, s, z), (e, step, z)
    f, g, h = (c, step, z), (c, n, z), (w, n, z)
    p = w + u, s + u, z + slope * u
    q = c - u, s + u, z + slope * u
    r = c - v, s + v, z + slope * v
    t = e - v, s + v, z + slope * v
    # The long south pitch splits at the change in ridge height.
    return (
        (
            (a, b, t, r),
            (a, r, q, p),
            (b, d, t),
            (d, f, r, t),
            (g, q, r, f),
            (g, h, p, q),
            (a, p, h),
        ),
        ((a, p), (h, p), (p, q), (g, q), (r, f), (r, t), (t, d), (t, b)),
    )


def offices():
    """Light, narrow sidelight and paired office doors along the north wall."""
    for i, x in enumerate(PIERS[:-1]):
        if i == 1:
            yield x + 3.753, 0.94, True
            yield x + 4.947, 0.739, False
        elif i in (0, 2, 5):
            yield x + 1.593, 2.039, False
            yield x + 3.637, 0.933, False
            yield x + 4.923, 0.912, True
        else:
            yield x + 0.875, 0.918, True
            yield x + 2.104, 0.918, True
            yield x + 3.492, 0.83, False
            yield x + 4.809, 0.824, False


def stair_bays(m, base, C, detail):
    # Stepped returns stop behind the first half landing. The open mouths
    # remain part of the same facade at both levels of detail.
    for x, w in STAIRS:
        for i in range(3):
            z = base + i * STOREY
            m.box(x, WALL - 2.705, z - 0.074, w, 5.417, 0.148, C['gateStone'])
            if i == 2:
                m.box(x, WALL - 2.431, z + 1.482, w, 0.11, 2.964, C['tenWall'])
                continue
            m.box(
                x, WALL - 4.785, z + STOREY / 2 - 0.084, w, 1.261, 0.168, C['gateStone']
            )
            for j in (0, 1):
                for k in range(10):
                    d = 1.133 + 0.302 * ((9 - k if j else k) + 0.5)
                    h = (k + 1 + j * 10) * STOREY / 20
                    m.box(
                        x + (j - 0.5) * w * 0.5,
                        WALL - d,
                        z + h - 0.136,
                        w * 0.5,
                        0.305,
                        0.272,
                        C['gateStone'],
                    )
            if detail:
                for sign in (-1, 1):
                    start, end = (0, STOREY / 2) if sign < 0 else (STOREY, STOREY / 2)
                    for distance, height in ((1.19, start), (4.113, end)):
                        m.box(
                            x + 0.065 * sign,
                            WALL - distance,
                            z + height + 0.448,
                            0.04,
                            0.042,
                            0.913,
                            C['metal'],
                        )
                    m.line(
                        (x + 0.065 * sign, WALL - 1.19, z + 0.883 + start),
                        (x + 0.065 * sign, WALL - 4.113, z + 0.883 + end),
                        0.039,
                        C['wood'],
                    )
    a, b = WEST, WALL - 5.414
    for x, w in (*STAIRS, (JOINT, 0)):
        r = x - w / 2
        m.box(
            (a + r) / 2,
            (WALL + b) / 2,
            base + 5.325,
            r - a,
            WALL - b,
            10.65,
            C['tenWall'],
        )
        a = x + w / 2


def balustrade(m, x, end, z, C, detail, *, side=False):
    """The rail meets each pier face. Lathed spindles sit on a solid sill."""
    a, b = x + 0.381, end - 0.381
    mid = (a + b) / 2
    white = C['white']

    def block(h, w, d, thickness):
        if side:
            m.box(x, FACE - 0.79, z + h, d, 1.596, thickness, white)
        else:
            m.box(mid, FACE, z + h, w, d, thickness, white)

    block(0.134, b - a, 0.211, 0.268)
    block(0.971, b - a, 0.222, 0.118)
    if detail:
        block(1.047, b - a, 0.248, 0.042)
        block(0.295, b - a, 0.189, 0.054)
    count = 5 if side else (15 if detail else 9)
    for i in range(count):
        u = (i + 0.5) / count
        px, py = (x, FACE - 1.583 * u) if side else (a + (b - a) * u, FACE)
        if not detail:
            m.box(px, py, z + 0.588, 0.123, 0.123, 0.668, white)
            continue
        rings = []
        for h, r in (
            (0.321, 0.078),
            (0.383, 0.081),
            (0.409, 0.055),
            (0.571, 0.095),
            (0.639, 0.101),
            (0.777, 0.051),
            (0.856, 0.052),
            (0.862, 0.084),
            (0.918, 0.084),
        ):
            ring = [
                (
                    px + r * math.cos(i * math.tau / 6),
                    py + r * math.sin(i * math.tau / 6),
                    z + h,
                )
                for i in range(6)
            ]
            if rings:
                for i in range(6):
                    j = (i + 1) % 6
                    m.face([rings[i], rings[j], ring[j], ring[i]], white)
            rings = ring


def gallery(m, f, z, C, detail):
    base = z + FLOOR
    mid = (WEST + JOINT) / 2
    north = FACE + 0.38
    rear = WALL - 5.414
    m.box(
        mid,
        -974.65,
        z - 0.4 + (FLOOR + 0.4) / 2,
        JOINT - WEST,
        13.51,
        FLOOR + 0.4,
        C['gateStone'],
    )
    m.box(
        mid,
        (rear - 981.405) / 2,
        base + 5.325,
        JOINT - WEST,
        rear + 981.405,
        10.65,
        C['tenWall'],
    )
    stair_bays(m, base, C, detail)
    roof = base + STOREY * 3
    m.box(mid, -973.756, roof + 0.028, 39.864, 16.806, 0.236, C['gateTrim'])
    m.box(mid, -973.756, roof + 0.157, 39.508, 16.492, 0.092, C['gateStone'])
    for x in PIERS:
        m.box(x, FACE, base + 5.315, 0.763, 0.745, 10.67, C['red'])
    # Three rectangular landings cut into the ochre stair end.
    core = PIERS[-1] + 0.3815
    solid = STAIRS[1][0] + STAIRS[1][1] * 0.5
    m.box(
        (solid + JOINT) / 2,
        (north + WALL) / 2,
        base + 5.325,
        JOINT - solid,
        north - WALL,
        10.65,
        C['tenWall'],
    )
    for i in range(3):
        level = base + i * STOREY
        thickness = 0.23 if i else FLOOR + 0.4
        m.box(
            mid,
            (north + WALL) / 2,
            level - thickness / 2,
            JOINT - WEST,
            north - WALL,
            thickness,
            C['gateStone'],
        )
        m.box(
            (core + solid) / 2,
            north - 0.143,
            level + STOREY - 0.387,
            solid - core,
            0.284,
            0.777,
            C['tenWall'],
        )
        if i:
            m.box(
                (core + solid) / 2,
                north - 0.132,
                level + 0.387,
                solid - core,
                0.262,
                0.774,
                C['tenWall'],
            )
            for x, end in zip(PIERS, PIERS[1:]):
                balustrade(f, x, end, level, C, detail)
            balustrade(f, PIERS[0], PIERS[0] + 2.3, level, C, detail, side=True)
        for x, width, door in offices():
            if door:
                f.box(x, WALL + 0.052, level + 1.077, width, 0.103, 2.152, C['wood'])
            else:
                pane(f, x, WALL, level + SILL + 1.042, width, 2.084, (0, 1), C, detail)
        for j in range(10):
            pane(
                f,
                -280.4 + j * 3.84,
                -981.405,
                level + 1.876,
                1.8,
                1.68,
                (0, -1),
                C,
                detail,
            )
        for y in (-971.6, -975.35, -979.0):
            pane(f, WEST, y, level + 1.787, 1.62, 1.7, (-1, 0), C, detail)


def wing(m, f, z, C, detail):
    base = z + LOWER
    eave = base + 2 * STOREY

    # Leave a real recess on the east end of the long two-storey wing.
    def block(left, right, south, north, foot):
        m.box(
            (left + right) / 2,
            (south + north) / 2,
            (foot + eave) / 2,
            right - left,
            north - south,
            eave - foot,
            C['pink'],
        )

    block(JOINT, DOOR_PLANE, -981.405, WALL, z - 0.4)
    block(DOOR_PLANE, CORNER, -981.405, DOOR - 0.848, z - 0.4)
    block(DOOR_PLANE, CORNER, DOOR + 0.848, WALL, z - 0.4)
    block(DOOR_PLANE, CORNER, DOOR - 0.848, DOOR + 0.848, base + 2.617)
    block(CORNER, -193.395, -981.465, RECESS, z - 0.4)
    f.box(DOOR_PLANE + 0.052, DOOR, base + 1.309, 0.115, 1.696, 2.618, C['wood'])
    m.box(CORNER + 0.891, DOOR, base + 2.742, 1.942, 2.462, 0.216, C['libraryStone'])
    m.box(-224.48, -974.67, eave - 0.115, 37.75, 14.803, 0.23, C['gateTrim'])
    m.box(-199.2, -976.626, eave - 0.115, 12.812, 10.895, 0.23, C['gateTrim'])
    for polygon in hips(eave)[0]:
        m.face(polygon, C['red'])
    for k in range(2):
        level = base + STOREY * k
        for j in range(9):
            x = -241.252 + j * 4.092
            pane(f, x, WALL, level + 1.883, 1.554, 1.791, (0, 1), C, detail)
        for j in range(12):
            x = -241.25 + j * 4.126
            y = -981.405 if x < -206.2 else -981.465
            pane(f, x, y, level + 1.865, 1.65, 1.73, (0, -1), C, False)
        for x in SIDE_WINDOWS:
            pane(f, x, RECESS, level + 1.86, 1.231, 1.73, (0, 1), C, detail)
    pane(f, CORNER, DOOR, base + 5.537, 1.15, 1.862, (1, 0), C, detail)


def build(b, z, C, detail):
    m = Mesh()
    f = Mesh()
    gallery(m, f, z, C, detail)
    wing(m, f, z, C, detail)
    m.add_part('红楼外廊与东翼', f)
    return m
