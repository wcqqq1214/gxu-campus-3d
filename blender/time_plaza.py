"""Time Plaza, from the north library road to the south walk at Teaching Six.

The road edges fix the offset axes. The four stone colours, grass insets,
flag sizes and light positions are estimates from the south approach view.
"""

import math
from functools import lru_cache

from court_garden import garden_lantern, hedge, shrub
from court_surfaces import Deck, Frame, lit_surface, panel, stations
from geometry import Mesh
from time_gate import ISLAND, RIM, STATIONS, island_edge

ANGLE = math.radians(11.73)
SOUTH = -43.984
WEST = -10.345
EAST = 0.813
NORTH = (4.359, 10.873)
CROSSING = (40.08, 49.6)
TOP = 86.076
LIFT = 0.036
LOW = ('707577', '737774', '797c79')
MEDIUM = ('a6a7a4', 'acacaa', 'a7a9a9')
HIGH = ('c7bfb1', 'c6c1b7', 'c3beb2')
PALE = ('d4cabb', 'd0c8ba', 'd6cebd')


def shade(tints, i, j):
    return tints[(i * 419 + j * 523 + i * j * 439) % 13 % len(tints)]


def circumference(landmark, frame, stone):
    """Follow the actual 64 chords and varying levels of the island.
    The inner edge is level. Slope down to the road in short wedges.
    """
    inner = [frame.local(*island_edge(landmark, i, ISLAND)) for i in range(STATIONS)]
    outer = [frame.local(*island_edge(landmark, i, RIM)) for i in range(STATIONS)]
    widths = (0.19, 0.13, 0.584, 0.62, 0.62, 0.62, 0.529, 0.123, 0.209)
    assert abs(sum(widths) + ISLAND - RIM) < 1e-5
    palette = [MEDIUM, LOW, HIGH, PALE, HIGH, HIGH, HIGH, LOW, MEDIUM]

    def face(i, t, dr):
        k = (i + 1) % STATIONS
        s = dr / (RIM - ISLAND)
        return tuple(
            ((1 - s) * a + s * b) * (1 - t)
            + ((1 - s) * d + s * c) * t
            + (0 if j < 2 else LIFT)
            for j, (a, b, c, d) in enumerate(
                zip(inner[i], outer[i], outer[k], inner[k])
            )
        )

    for i in range(STATIONS):
        for mid in (0, 1):
            t = mid / 2
            r = 0
            a = face(i, t, 0)
            d = face(i, t + 0.5, 0)
            stone.face([d, (*d[:2], d[2] - 0.16), (*a[:2], a[2] - 0.16), a], '87887e')
            for j, width in enumerate(widths):
                r += width
                b = face(i, t, r)
                c = face(i, t + 0.5, r)
                tint = shade(palette[j], 2 * i + mid, j)
                stone.face([a, b, c], tint)
                stone.face([a, c, d], tint)
                a, d = b, c
            stone.face([a, (*a[:2], a[2] - 0.26), (*d[:2], d[2] - 0.26), d], '999993')

    @lru_cache(None)
    def meet(u, sign):
        for a, b in zip(outer, outer[1:] + outer[:1]):
            if sign * a[1] > 0 and min(a[0], b[0]) <= u <= max(a[0], b[0]):
                t = (u - a[0]) / (b[0] - a[0])
                return (a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t + LIFT)
        raise ValueError(('Time Plaza rim', u, sign))

    return meet


def paving(landmark, frame, level, road):
    ring, strips = Mesh(), Mesh()
    meet = circumference(landmark, frame, ring)
    # Maintain the two different measured widths. Keep the dark paired
    # ribbons in front of the tablet, with a paler centre on the north side.
    south = [
        WEST,
        -9.725,
        -9.105,
        -7.245,
        -6.005,
        -5.385,
        -4.765,
        -4.145,
        -3.525,
        -2.905,
        -2.285,
        -1.665,
        -1.045,
        -0.425,
        0.195,
        EAST,
    ]
    south_tints = [
        PALE,
        HIGH,
        MEDIUM,
        MEDIUM,
        HIGH,
        PALE,
        LOW,
        PALE,
        PALE,
        LOW,
        HIGH,
        HIGH,
        MEDIUM,
        HIGH,
        LOW,
    ]
    north = [
        NORTH[0],
        4.535,
        5.155,
        5.775,
        6.395,
        7.015,
        8.255,
        8.875,
        9.495,
        10.115,
        10.735,
        NORTH[1],
    ]
    north_tints = [LOW, HIGH, HIGH, MEDIUM, LOW, PALE, LOW, MEDIUM, HIGH, HIGH, LOW]

    def strip(us, vs, point, colors):
        assert len(us) == len(colors) + 1
        panel(
            strips,
            strips,
            us,
            vs,
            point,
            lambda i, j, a, b: shade(colors[i], i, j),
            depth=0.285,
        )

    for sign, xs, colors, far in (
        (-1, south, south_tints, SOUTH),
        (1, north, north_tints, CROSSING[0]),
    ):
        # Stay on the path when sampling a point on a path/grass seam.
        def at(u, t):
            v0, h = meet(u, sign)
            dist = (t if sign > 0 else 1 - t) * abs(far - v0)
            v = v0 + sign * dist
            path = (
                road(
                    min(xs[-1] - 0.052, max(xs[0] + 0.052, u)),
                    v0 + sign * max(dist, 2.21),
                )
                + LIFT
            )
            p = min(1.0, dist / 3.12)
            return u, v, h * (1 - p) + path * p

        strip(xs, stations(0, 1, 1 / 28), at, colors)

    def between(u, v):
        return u, v, road(u, v) + LIFT

    strip(
        north,
        stations(CROSSING[1], TOP, 1.41),
        lambda u, v: (
            u,
            v,
            road(min(north[-1] - 0.052, max(north[0] + 0.052, u)), v) + LIFT,
        ),
        north_tints,
    )
    # A long granite border continues past the garden paths into the shade
    # trees. The street kerbs north and south are not parallel to the walks.
    for block, low, high, xs, colors in [
        ('library', -66.955, SOUTH, south, south_tints),
        ('garden', *CROSSING, north, north_tints),
        ('six', TOP, 92.243, north, north_tints),
    ]:
        left, right = [], []
        for side, start, end, result in (
            (-1, xs[0], -41.159 if block == 'library' else -41.83, left),
            (1, xs[-1], 37.82, right),
        ):
            values = [start]
            band = []

            def add(distance, tints):
                values.append(start + side * distance)
                band.append(tints)

            add(0.31, MEDIUM)
            add(0.62, LOW)
            d = 0.62
            while d + 5.88 < abs(end - start):
                for _ in range(3):
                    d += 1.86
                    add(d, HIGH if block != 'garden' else PALE)
                d += 0.31
                add(d, MEDIUM)
            if abs(end - start) - d > 0.29:
                for p in stations(d, abs(end - start) - 0.24, 1.8)[1:]:
                    add(p, HIGH)
            add(abs(end - start), MEDIUM)
            result.extend((values[1:], band))
        us = left[0][::-1] + xs + right[0]
        bands = left[1][::-1] + colors + right[1]

        def edge(u, v):
            t = (v - low) / (high - low)
            if block == 'library':
                v += 0.00312 * u * (1 - t)
            if block == 'six':
                v += 0.03645 * u * t
                # A narrow old kerb passes under the sixth building approach.
                # Bridge both lips instead of sampling inside the cut.
                if -14 < u < 6 and v < 89.18:
                    return (
                        u,
                        v,
                        max(road(u, v), road(u, v + 0.66), road(u, v + 1.29) - 0.011)
                        + LIFT,
                    )
            return between(u, v)

        strip(us, stations(low, high, 1.23), edge, bands)

    # Step across turf east of the broad south path. These are separate
    # stones, so both the raised edges and the grass gaps survive close up.
    for i in range(36):
        v = -43.397 + 0.802 * i

        def flag(u, v):
            return u, v, level(u, v) + 0.063

        panel(
            ring,
            ring,
            [1.82, 3.128],
            [v - 0.295, v + 0.295],
            flag,
            lambda *_: shade(MEDIUM, i, 1),
            depth=0.165,
        )
    return ring, strips


GARDEN_LIGHTS = (
    (-12.57, -36.9),
    (4.84, -35.4),
    (-14.43, -18.9),
    (6.57, -17.87),
    (-17.34, 4.37),
    (17.27, 3.57),
    (-4.99, 17.43),
    (14.36, 19.48),
    (2.51, 36.45),
    (13.58, 35.42),
    (-18.04, 38.16),
    (-32.37, 38.24),
    (23.78, 38.15),
    (1.73, 55.19),
    (13.64, 55.69),
    (1.88, 73.83),
    (13.03, 69.46),
    (13.65, 83.76),
    (-7.44, 83.96),
    (23.62, 84.32),
)


def library_shade(frame, apron, plants):
    """Asymmetric tree cover in BV1hNpuznEqH at 01:01, looking south.
    The planted openings, heights and western second row are approximate.
    """
    deck = Deck.on_walk(apron)
    wells = Mesh()
    roots = []
    # Short red insets at the edge of the east-west road.
    for start, end in [(-37.325, -11.461), (1.282, 34.041)]:
        deck.stripe(wells, (start, -65.376), (end, -65.376), 1.991, 'a56352', 0.012)
        for v in (-66.408, -64.344):
            deck.stripe(wells, (start, v), (end, v), 0.079, '9a9283', 0.013)
    for i, (x, y, h, kind) in enumerate(
        [
            (4.65, -46.741, 12.1, 2),
            (11.924, -46.754, 12.86, 2),
            (19.12, -46.819, 11.99, 2),
            (26.371, -46.792, 13.08, 2),
            (32.745, -49.516, 12.28, 0),
            (29.238, -58.744, 13.641, 0),
            (20.177, -59.144, 12.547, 0),
            (-14.037, -48.383, 12.754, 0),
            (-22.451, -48.474, 14.833, 0),
            (-31.265, -48.621, 15.545, 0),
            (-36.826, -56.964, 13.354, 0),
            (-28.613, -58.643, 15.291, 0),
            (-20.071, -58.832, 14.672, 0),
            (-12.041, -58.756, 10.837, 1),
        ]
    ):
        r = 0.724 if kind == 2 else 1.324
        level = deck.height(x, y) + 0.067
        roots.append(frame.tree(x, y, h, kind, level))
        for j in range(4):
            a = math.pi * j / 2
            c, s = math.cos(a), math.sin(a)

            def at(u, v, lift):
                px = x + u * c - v * s
                py = y + u * s + v * c
                return px, py, deck.height(px, py) + lift

            def course(u, v):
                return at(u, v, 0.167 if kind != 2 else 0.113)

            m, n = at(-r, -r, 0.078), at(r, -r, 0.078)
            wells.face([(x, y, level), m, n], '6b5944' if j % 2 == 0 else '62503d')
            panel(
                wells,
                wells,
                stations(-r - 0.139, r, 0.673),
                [-r - 0.139, -r],
                course,
                lambda k, *_: shade(HIGH, k, j),
                depth=0.215,
            )
            if kind != 2:
                pos = at(0.418, -0.796, 0.034)
                shrub(plants, *pos, 0.543, 0.611 + 0.027 * j, lime=(i + j) % 5 == 0)
    return wells, roots


def plaza(scene, landmark, ground):
    frame = Frame(*landmark['center'], ANGLE)
    paths = scene.objects['roads']
    grass = scene.objects['green']

    def grade(u, v):
        p = frame.xy(u, v)
        return max(ground(*p), lit_surface(grass, *p))

    def road(u, v):
        z = lit_surface(paths, *frame.xy(u, v))
        if not math.isfinite(z):
            raise ValueError(('Missing time plaza road', u, v))
        return z

    ring, apron = paving(landmark, frame, grade, road)
    plants, trim, lights = Mesh(), Mesh(), Mesh()

    # Long, low opening along the left side of the walk. Granite margins
    # are on the running slope, with loose golden tips above the soil.
    def bed(u, v):
        return u, v, road(u, v) + LIFT + 0.047

    wells, roots = library_shade(frame, apron, plants)
    for low, high in ((-56.23, -39.465), (-32.654, -23.243)):
        vs = stations(low, high, 0.647)
        panel(
            ring,
            ring,
            [-9.12, -9.033, -7.473, -7.39],
            vs,
            bed,
            lambda i, j, *_: '4c4634' if i == 1 and 0 < j < len(vs) - 2 else 'aca798',
            depth=0.118,
        )
        for i in range(2):
            x = -8.614 + 0.721 * i
            hedge(
                plants,
                [bed(x, v) for v in vs[1:-1]],
                0.806,
                0.41 - 0.065 * i,
                lime=True,
                flowers=i == 1,
            )
    # Small understory groups follow the existing taller trees on the
    # outside of the lawn, keeping both views of the sculpture open.
    for u, v in [
        (-23.6, -32.2),
        (17.2, -30.0),
        (29.9, -31.7),
        (22.0, -18.0),
        (-25.4, 17.5),
        (-13.5, 30.8),
        (-15.0, 60.1),
        (21.4, 77.2),
    ]:
        for i in range(5):
            a = i * 2.4 + v
            x = u + (1.57 + 0.24 * i) * math.cos(a)
            y = v + (1.57 + 0.24 * i) * math.sin(a)
            if lit_surface(paths, *frame.xy(x, y)) > 0:
                continue
            shrub(
                plants,
                x,
                y,
                grade(x, y),
                0.531 + 0.065 * i,
                0.686 + 0.266 * math.sin(a),
                lime=i == 3,
            )
    for x, y in GARDEN_LIGHTS:
        if lit_surface(paths, *frame.xy(x, y)) > 0:
            raise ValueError(('Lantern in public path', x, y))
        garden_lantern(trim, lights, x, y, grade(x, y))

    for key, label, mesh, layer in [
        ('time-axis', '双轴拼石、图书馆北广场与六教横道', apron, 'roads'),
        ('time-ring', '放射环石、草地汀步与花池压边', ring, 'roads'),
        ('time-garden', '金叶花池与林缘灌丛', plants, 'vegetation'),
        ('time-metal', '庭灯灯柱与灯罩', trim, 'buildings'),
        ('time-lights', '庭灯灯芯', lights, 'buildings'),
    ]:
        yield key, label, frame.place(mesh), layer, {}
    yield (
        'time-wells',
        '北广场树池、东侧棕榈与西侧林荫',
        frame.place(wells),
        'roads',
        {'GXU_CourtTrees': roots},
    )
