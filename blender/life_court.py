"""Life Sciences south lawn and its two access routes in the wall frame.

The field of view in the two GXU photos is from the southeast. The
perpendicular bays, open lawn and diagonal drives also show in World Imagery.
Stair and ramp datums come from life_sciences.porch. Offsets, colours and
the number of vehicles and plants are estimates, not a current inventory.
"""

import math
import random

from campus_parking import parked_car
from college_facades import wall_frame
from court_garden import cycad, hedge, shrub
from court_surfaces import Deck, Frame, lit_surface, panel, stations
from geometry import Mesh
from life_portico import portico, source_stone
from life_sciences import WEST_RAMP, cheek_top

LANE = ('a29f95', 'a4a097', 'a7a49b', 'a6a299', 'a5a195', 'a9a59a')
GRIT = ('858582', '878784', '878886', '898886', '888885', '888985')
BAND = ('797970', '827e75', '807e78', '7e7d75')
LIP = -11.214
FRONT = -16.79
EAST = 38.65
WEST = -40.166
LOT = 28.3


def cross_grade(u):
    # The west road is lower. Keep clearance over the raised grass edging
    # along the uphill shoulder of the walk.
    return 3.073 + 0.0058 * u + min(0, u + 33) * 0.022


def lane_height(u, v):
    toe = 2.954 + min(u + 16, 0) * 0.0065 + max(u - 16, 0) * 0.0075
    t = (v - LIP) / (FRONT - LIP)
    return toe + t * (cross_grade(u) - toe)


def course(i, j, a, b):
    palette = LANE if j not in (0, 7) else BAND
    return palette[(i * i + 31 * i + 7 * j + i * j * 11 + j * j) % len(palette)]


def paving(frame, roads, pad, stone):
    def paving_top(u, v):
        h = lane_height(u, v)
        if u < -37:
            t = (-37 - u) / (-37 - WEST)
            h += (
                lit_surface(roads, *frame.xy(WEST, v)) + 0.014 - lane_height(WEST, v)
            ) * t
        if not math.isfinite(h):
            raise ValueError(('Life Sciences west road', u, v))
        return u, v, h

    def row(a, b):
        return stations(a, b, 0.956)

    # Use identical stations at the mat/bay interfaces. Side strips of
    # the cycle court take the crossfall back down to the planted bank.
    xs = [WEST]
    for a, b in zip([WEST, -25.6, 16.4, LOT], [-25.6, 16.4, LOT, EAST], strict=True):
        xs += row(a, b)[1:]
    panel(pad, stone, xs, stations(FRONT, LIP, 0.73), paving_top, course, depth=0.638)
    panel(
        pad,
        stone,
        row(-25.6, 16.4),
        stations(-19.24, FRONT, 0.62),
        lambda u, v: (u, v, cross_grade(u) + 0.03 * (v - FRONT)),
        course,
        depth=0.585,
    )

    # Keep the corner level with the Yucai walk, then roll down to its
    # carriageway. Parking bays sit on a constant plane between the breaks.
    def east_top(u, v):
        if v >= -39.5:
            h = cross_grade(u) + (v - FRONT) * 0.0266
        elif v >= -44:
            h = cross_grade(u) + (-39.5 - FRONT) * 0.0266 + (v + 39.5) * 0.0085
        else:
            end = lit_surface(roads, *frame.xy(u, -48.58))
            if not math.isfinite(end):
                raise ValueError(('Life Sciences south road', u))
            h = east_top(u, -44)[2]
            h += (end + 0.02 - h) * (v + 44) / -4.58
        return u, v, h

    vs = (
        stations(-48.58, -44, 0.78)
        + stations(-44, -39.5, 0.81)[1:]
        + stations(-39.5, FRONT, 1.2)[1:]
    )
    panel(
        pad,
        stone,
        row(LOT, EAST),
        vs,
        east_top,
        lambda i, j, a, b: GRIT[(i + 7 * j + j * i) % 6],
        depth=0.662,
    )

    # Ramp is level across the door, but falls across its lower lip.
    # Continue to both ends of that lip, avoiding a jump at the outside corner.
    def spur(t, v):
        start = -36.83 + 3.98 * t
        u = start + (-31 - start) * v
        s = (1 - t) * 3.1
        n = LIP + (-7.8 + s - LIP) * v
        ramp = 3.03 + 0.115 * min(1, s / 1.8) + 0.005 * max(0, s - 1.8) / 1.3
        return (
            u,
            n,
            lane_height(start, LIP) * (1 - v)
            + v * (ramp + 0.002)
            + 0.022 * math.sin(math.pi * v),
        )

    panel(
        pad, stone, stations(0, 1, 0.2), stations(0, 1, 0.11), spur, course, depth=0.606
    )

    # The second diagonal is visible between the east hedge and curved
    # lower wing. Keep the inner path against the gable.
    def side(t, v):
        x = 31.61 + 5.89 * t
        u = x * (1 - v) + (22.27 + 4.306 * t) * v
        return u, LIP * (1 - v) - 2.12 * v, lane_height(x, LIP) * (1 - v) + 3.179 * v

    panel(
        pad,
        stone,
        stations(0, 1, 0.15),
        stations(0, 1, 0.064),
        side,
        course,
        depth=0.552,
    )
    panel(
        pad,
        stone,
        stations(18.68, 32.62, 0.906),
        stations(-2.12, 0, 0.62),
        lambda u, v: (u, v, 3.179 + 0.021 * (v + 2.12)),
        course,
        depth=0.48,
    )
    deck = Deck(pad)
    # Expansion joints and fine rebates. Lift only the grooves, not
    # the underlying access slab or tyres.
    for u in xs[4:-1:4]:
        deck.stripe(stone, (u, FRONT + 0.09), (u, LIP - 0.084), 0.018, '72746e')
    for v in (FRONT + 0.19, LIP - 0.185):
        deck.stripe(stone, (-39.87, v), (EAST - 0.05, v), 0.03, 'c7c3b8')
    return deck


def west_trim(stone, z):
    ramp = Mesh()
    for i in range(3):
        ramp.face(
            [
                (x, y, z + h)
                for x, y, h in (WEST_RAMP[4], WEST_RAMP[i], WEST_RAMP[i + 1])
            ],
            'ffffff',
        )
    deck = Deck(ramp)
    for k in range(1, 14):
        u = -31 + k * 0.96
        deck.stripe(stone, (u, -7.795), (u, -4.702), 0.022, 'a19c94')
    for n in (-7.711, -4.788):
        deck.stripe(stone, (-30.993, n), (-17.612, n), 0.148, 'c0bba9')
    # A run of fine grooves stops short of the side bands.
    for k in range(1, 76):
        u = -31 + k * 0.176
        deck.stripe(stone, (u, -7.621), (u, -4.986), 0.009, 'aba99e')


def parked(frame, deck, stone, cars):
    for j in range(9):
        v = -18.8 - j * 2.657
        deck.stripe(stone, (28.39, v), (33.85, v), 0.076, 'dedbc9')
        if j < 8:
            for sign in (-1, 1):
                n = v - 1.329 + sign * 0.717
                h = deck.height(28.97, n)
                stone.box(28.97, n, h + 0.048, 0.154, 0.564, 0.103, '3b3c39')
                stone.box(28.97, n, h + 0.101, 0.167, 0.193, 0.026, 'd2aa57')
    seats = []
    for bay, color, turn in [
        (0, 'pearl', 1),
        (2, 'ink', -1),
        (3, 'silver', 1),
        (5, 'claret', -1),
        (7, 'pearl', 1),
    ]:
        parked_car(
            cars,
            seats,
            deck.height,
            31.113,
            -20.128 - bay * 2.657,
            turn * math.pi / 2 + 0.009 * math.sin(bay),
            color,
            hatch=bay in (0, 5),
        )
    contacts = [
        [[round(c, 5) for c in (*frame.xy(x, y), h)] for x, y, h in seat]
        for seat in seats
    ]
    cycles = []
    rng = random.Random(12874251)
    for x, count in [(-24.65, 11), (-13.27, 10), (2.47, 7), (10.03, 6)]:
        for i in range(count):
            u = x + 0.989 * i
            v = -18 + rng.uniform(-0.081, 0.072)
            angle = rng.choice([1.58, 4.746]) + rng.uniform(-0.147, 0.217)
            cycles.append(deck.parking(frame, u, v, angle, rng.randrange(5)))
    return cycles, contacts


def mast(m, lights, x, y, z):
    m.cylinder(x, y, z + 0.077, 0.18, 0.506, 'c0b8a7', 12)
    m.cylinder(x, y, z + 0.559, 0.149, 0.862, 'a8aaa5', 12, 0.098)
    m.cylinder(x, y, z + 3.64, 0.089, 6.394, 'c4c6bf', 12, 0.057)
    for h in (0.32, 0.952, 6.5, 6.74):
        m.cylinder(x, y, z + h, 0.121 if h > 3 else 0.159, 0.064, '83877c')
    for side in (-1, 1):
        start = (x, y, z + 6.522)
        elbow = (x + side * 0.454, y, z + 6.79)
        m.line(start, elbow, 0.045, 'b3b5b3')
        m.line(elbow, (x + side * 0.881, y, z + 6.85), 0.042, 'a7a9a4')
        u = x + side * 1.02
        m.box(u, y, z + 6.88, 0.573, 0.267, 0.117, '959b9c')
        m.box(u, y, z + 6.814, 0.615, 0.293, 0.061, 'c7c8be')
        lights.box(u, y, z + 6.774, 0.502, 0.231, 0.049, 'ffe9c3')


def plant(frame, level, stone, plants, metal, lights, z0):
    roots = []
    for u, height in [(-13.19, 4.42), (-0.64, 4.79), (12.37, 4.215)]:
        v = -20.793
        z = level(u, v) + 0.041
        stone.cylinder(u, v, z - 0.135, 0.516, 0.27, '66583f', 14)
        roots.append(frame.tree(u, v, height, 0, z))
        for i in range(3):
            a = math.tau * i / 3
            x, y = u + 0.374 * math.cos(a), v + 0.374 * math.sin(a)
            metal.line(
                (x, y, z - 0.088),
                (u + 0.057 * math.cos(a), v + 0.057 * math.sin(a), z + 1.33),
                0.029,
                '776043',
            )
        metal.cylinder(u, v, z + 1.296, 0.106, 0.071, '494331')
    for u, v, h in [(-28.16, -2.631, 6.88), (33.36, -5.15, 6.474)]:
        z = level(u, v) + 0.138
        stone.cylinder(u, v, z - 0.254, 0.726, 0.496, '998e77', 14)
        stone.cylinder(u, v, z - 0.026, 0.633, 0.052, '73634b', 14)
        roots.append(frame.tree(u, v, h, 2, z))
    # Short hedges follow the ten steps. The coping shares the shell slope.
    for side in (-1, 1):
        u = side * 16.8

        def slope(v):
            return z0 + cheek_top(v)

        hedge(plants, [(u, v, slope(v) - 0.012) for v in (-11.16, -8.12)], 1.433, 0.502)
        for edge in (-1, 1):
            x = u + edge * 0.763
            for a, b in zip(
                (-11.22, -10.41, -9.62, -8.82),
                (-10.418, -9.63, -8.83, -8.02),
                strict=True,
            ):
                stone.face(
                    [
                        (x + w, v, slope(v) + 0.021)
                        for w, v in [(-0.075, a), (0.075, a), (0.075, b), (-0.075, b)]
                    ],
                    'd9cdb5',
                )
                q = x + edge * 0.075
                face = [
                    (q, a, slope(a) - 0.108),
                    (q, b, slope(b) - 0.108),
                    (q, b, slope(b) + 0.021),
                    (q, a, slope(a) + 0.021),
                ]
                stone.face(face if edge == 1 else face[::-1], 'b7a997')
        x = side * 18.231
        path = []
        for j in range(10 if side > 0 else 3):
            v = -10.61 + j * 0.943
            ground = level(x, v)
            path.append((x, v, ground))
            shrub(plants, x + side * 0.708, v, ground, 0.612, 0.763, lime=j % 4 == 0)
        hedge(plants, path, 1.418, 1.112)
        for j in range(5):
            t = -3.43 - j * 1.59
            u = side * (20.19 + 0.26 * math.cos(j * 3))
            if side < 0 and t > -8.28:
                continue
            cycad(plants, u, t, level(u, t), 2.52 - 0.327 * math.cos(j + side))
    hedge(
        plants,
        [(-31, -4.246, level(-31, -4.246)), (-17.99, -4.246, level(-17.99, -4.246))],
        0.666,
        0.597,
    )
    for u, v in [
        (-22, -2.72),
        (-24.292, -2.18),
        (-26.37, -2.44),
        (-29.75, -2.58),
        (-32, -3.38),
        (32.736, -3.03),
        (34.16, -6.484),
        (36.88, -6.5),
        (37.74, -7.81),
        (27.427, -9.72),
        (25.47, -8.84),
        (22.52, -6.61),
        (22.384, -9.31),
    ]:
        cycad(plants, u, v, level(u, v), 2.235 + 0.302 * math.sin(u))
    for p in [
        [(-29.85, -10.43), (-18, -10.43)],
        [(17.88, -10.452), (29.18, -10.452)],
        [(33.892, -3.297), (38.962, -6.382), (39.712, -10.326)],
    ]:
        hedge(
            plants,
            [(u, v, level(u, v)) for u, v in p],
            1.184,
            0.626,
            lime=True,
            flowers=True,
        )
    # Low fire hydrant visible in the foliage beside the east cheek.
    x, n = 23.72, -10.036
    h = level(x, n)
    for r, z, t, col in [
        (0.131, 0.152, 0.376, '91433b'),
        (0.092, 0.508, 0.691, 'c54933'),
        (0.149, 0.769, 0.059, 'e45b46'),
        (0.124, 0.829, 0.073, 'c7402d'),
        (0.043, 0.895, 0.074, 'bd4832'),
    ]:
        metal.cylinder(x, n, h + z, r, t, col, 12)
    metal.line(
        (x - 0.173, n, h + 0.692), (x + 0.173, n, h + 0.692), 0.063, 'c34631', 10
    )
    for side in (-1, 1):
        metal.line(
            (x + side * 0.143, n, h + 0.692),
            (x + side * 0.196, n, h + 0.692),
            0.079,
            'a7a18b',
            10,
        )

    # The east end of the lawn remains an open sight line to the wall name.
    x, v = 21.082, -21.446
    source_stone(stone, x, v, level(x, v) + 0.061)
    for i, (u, n, r) in enumerate(
        [
            (18.72, -21, 0.889),
            (19.29, -20.481, 0.747),
            (23.437, -21.776, 0.897),
            (23.914, -20.659, 0.609),
            (21.35, -19.7, 0.632),
            (18.17, -22.428, 0.566),
            (24.913, -20.969, 0.993),
        ]
    ):
        shrub(plants, u, n, level(u, n), r, r * 0.816, lime=i in (1, 4))
    for u in [26.74, 26.19]:
        hedge(
            plants,
            [(u, v, level(u, v)) for v in (-37, -30, -26, -21, -19.5)],
            0.644,
            0.502 if u > 26.4 else 0.396,
            lime=u > 26.4,
        )
    mast(stone, lights, -22.432, -23.267, level(-22.432, -23.267))
    return roots


def life(scene, b, ground):
    frame = Frame(*wall_frame(b['polygons'][0][0], 11)[:3])
    slab, stone, plants, metal, cars, lights = [Mesh() for _ in range(6)]

    def level(u, v):
        x, y = frame.xy(u, v)
        return max(ground(x, y), lit_surface(scene.objects['green'], x, y))

    deck = paving(frame, scene.objects['roads'], slab, stone)
    west_trim(stone, b['elevation'])
    cycles, seats = parked(frame, deck, stone, cars)
    roots = plant(frame, level, stone, plants, metal, lights, b['elevation'])
    portico(metal, lights, plants, b['elevation'])
    yield (
        'life-walk',
        '南门横路、前坪与两侧接坡',
        frame.place(slab),
        'roads',
        {'GXU_Parking': dict(cycles=cycles, island=[])},
    )
    yield (
        'life-stone',
        '源石、植穴、路缘和双头庭灯',
        frame.place(stone),
        'roads',
        {'GXU_CourtTrees': roots},
    )
    yield (
        'life-cars',
        '草坪东侧车列',
        frame.place(cars),
        'roads',
        {'GXU_CarSeats': seats},
    )
    yield 'life-plants', '斜篱、苏铁与景石花境', frame.place(plants), 'vegetation', {}
    yield (
        'life-entry',
        '南门院名、雨檐分板与遮阳帘',
        frame.place(metal),
        'buildings',
        {},
    )
    yield 'life-lights', '南廊顶灯、草坪照明', frame.place(lights), 'buildings', {}
