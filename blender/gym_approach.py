"""通和路北侧综合体育馆前场。横坐标相对南入口中轴，北向为正。

参考街景 09007200121903051258526419B、…555339B 和 …574119B 及广西大学
综合体育馆航拍。树池和踏步宽度从连续画面估算，标高接项目既有路缘。
"""

from bisect import bisect_right
from math import ceil

# Three individual tree pits leave four independent flights, bounded by
# longer beds at the side drives. The western tree belongs to vegetation.json.
PITS = ((-15.31, -12.57), (-1.38, 1.38), (12.26, 15.0))
WINGS = ((-40.0, -26.22), (26.22, 38.6))
BEDS = (WINGS[0], *PITS, WINGS[1])
GAPS = tuple((a[1], b[0]) for a, b in zip(BEDS, BEDS[1:]))
EDGES = sorted({u for bed in BEDS for u in bed} | {-27.0, 27.0})
RIM = (
    (-46.55, -439.36, 2.140),
    (-43, -439.27, 2.152),
    (-38, -439.13, 2.232),
    (-33, -438.98, 2.338),
    (-26.22, -438.78, 2.456),
    (-20, -438.59, 2.519),
    (-14, -438.42, 2.559),
    (-8, -438.24, 2.602),
    (0, -438.005, 2.647),
    (4.5, -437.87, 2.689),
    (8, -437.77, 2.759),
    (16, -437.54, 2.799),
    (23, -437.33, 2.844),
    (27, -437.20, 2.876),
    (31.55, -436.65, 2.863),
    (38.60, -435.35, 2.853),
)
WEST_TREE = (-99.4, -432.9)
SOIL = 0.488
PIT_FRONT = -1.04
PIT_BACK = 3.42
WEST, EAST = RIM[0][0], RIM[-2][0]
TREAD = 0.396
RISE = 0.147


def kerb(u):
    j = max(1, min(len(RIM) - 1, bisect_right(RIM, (u, 0))))
    (a, n, h), (b, v, z) = RIM[j - 1 : j + 1]
    t = (u - a) / (b - a)
    return n + (v - n) * t, h + (z - h) * t


def toe(u):
    return -433.78 + 0.022 * u


def lower(u):
    return 2.681 + 0.00542 * u


def west_root_height():
    """Seat the retained tree on the raised soil, clear of the crossfall.

    Round upwards on a half-millimetre grid and leave 3 mm for the trunk
    radius on the slope and the separately quantized tree and paving meshes.
    """
    u = sum(PITS[0]) / 2
    return round(ceil((lower(u) + SOIL) * 2000) / 2000 + 0.003, 6)


def terrace(u, n):
    # Transition the crossfall back to the level main stair and arcades.
    heel = toe(u) + TREAD * 3
    s = max(0, min(1, (n - heel) / (-411.303 - heel)))
    return (1 - s) * (lower(u) + RISE * 3) + s * 3.163


def rows():
    """Continuous strip down to the kerb. The stair and planting use real holes."""
    seams = sorted(
        {
            WEST,
            EAST,
            *[u for u, _, _ in RIM if u <= EAST],
            *[u for u in EDGES if u <= EAST],
        }
    )
    for a, b in zip(seams, seams[1:]):
        yield 'foot', a, b
    for a, b in GAPS:
        yield 'base', a, b
        yield 'head', a, b
    for a, b in zip(EDGES, EDGES[1:]):
        yield 'court', a, b
        yield 'wing', a, b


def point(u, v, section):
    n0, h0 = kerb(u)
    n1 = toe(u)
    h = lower(u)
    if section == 'foot':
        n = n0 + (n1 + PIT_FRONT - n0) * v
        edge = h - 0.018 if -26.22 <= u <= 26.22 else h0 + 0.064
        return n, h0 + (edge - h0) * v
    if section == 'base':
        return n1 + PIT_FRONT * (1 - v), h - 0.018 * (1 - v)
    if section == 'head':
        n = n1 + 3 * TREAD + (PIT_BACK - 3 * TREAD) * v
    elif section == 'court':
        n = n1 + PIT_BACK + (-411.303 - n1 - PIT_BACK) * v
    else:
        n = -411.303 + (-394.005 + 411.303) * v
    return n, terrace(u, n)


def foundation(m, x, z, colors):
    # Keep this coarse shell below the jointed stone skin. It supplies both
    # LODs and stays walkable while the detailed layer is streaming.
    depth = z - 1.32

    def side(a, b, material='stone'):
        m.face([(a[0], a[1], depth), (b[0], b[1], depth), b, a], colors[material])

    for name, a, b in rows():
        if name == 'court' or name == 'wing':
            cols = 1
        else:
            cols = 2

        def position(u, t):
            n, h = point(u, t, name)
            return x + u, n, h - 0.036

        for i in range(cols):
            left = a + (b - a) * i / cols
            right = a + (b - a) * (i + 1) / cols
            p, q, r, s = (
                position(left, 0),
                position(right, 0),
                position(right, 1),
                position(left, 1),
            )
            m.face([p, q, r], colors['path'])
            m.face([p, r, s], colors['path'])
            if name == 'foot':
                side(p, q)
            if name == 'wing':
                side(r, s)
            if i == 0 and a == (WEST if name == 'foot' else WINGS[0][0]):
                side(s, p)
            if i == cols - 1 and b == (EAST if name == 'foot' else WINGS[1][1]):
                side(q, r)
    for a, b in GAPS:
        for j in range(3):

            def at(u, s, h):
                return x + u, toe(u) + TREAD * s, lower(u) + RISE * h - 0.036

            p, q = at(a, j, j + 1), at(b, j, j + 1)
            m.face([p, q, at(b, j + 1, j + 1), at(a, j + 1, j + 1)], colors['path'])
            m.face([at(a, j, j), at(b, j, j), q, p], colors['stone'])
    for a, b in BEDS:

        def bed(u, v):
            return x + u, toe(u) + v, lower(u) + 0.46

        rim = [bed(a, PIT_FRONT), bed(b, PIT_FRONT), bed(b, PIT_BACK), bed(a, PIT_BACK)]
        m.face(rim, colors['green'])
        for p, q in zip(rim, rim[1:] + rim[:1]):
            side(p, q, 'paleRoof')
