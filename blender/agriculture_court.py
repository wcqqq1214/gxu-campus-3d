"""Agriculture south entrance, name stone, palm beds and opposing car courts.
Heights are measured in the south portal frame. The existing landside
drive falls to the east by about 20 cm across the foot of the steps.
"""

import math

from agriculture_lot import court
from agriculture_porch import porch, standard
from college_monuments import entrance, incised_stone
from court_garden import cycad, hedge, shrub
from court_surfaces import lit_surface, panel, stations, tree_square
from geometry import Mesh


def threshold(stone, z, road):
    # Leave the historic three-step profile in place. Bring the shoulder
    # of the road up to it on the east and meet the existing west bay.
    def join(x, v):
        r = road(x, v)
        h = road(x, -0.933)
        diff = max(0, z + 0.034 - h)
        return x, v, r + 0.013 + diff * (3.354 + v) / 2.454

    def flag(i, j, a, b):
        return ('a39d92', 'ada69b', 'a59e95', 'a5a097')[(i + 3 * j + i * j) % 4]

    panel(
        stone,
        stone,
        stations(-8.91, 8.909, 0.613),
        stations(-3.354, -0.899, 0.439),
        join,
        flag,
        depth=0.395,
    )
    for j in range(3):
        v = -0.301 - 0.3 * j
        h = z + 0.45 - 0.15 * j
        stone.box(0, v - 0.004, h - 0.019, 17.824, 0.036, 0.046, 'd6cbba')
        stone.box(0, v - 0.022, h - 0.043, 17.815, 0.011, 0.012, '7a7063')
        for k in range(-9, 10):
            x = 0.926 * k
            stone.box(x, v + 0.144, h + 0.004, 0.012, 0.236, 0.009, '817c76')
    for j in range(6):
        stone.box(0, 0.263 + 0.766 * j, z + 0.454, 17.716, 0.014, 0.009, '8f8b80')
    for k in range(-9, 10):
        stone.box(0.926 * k, 2.314, z + 0.455, 0.011, 4.594, 0.01, 'a79d91')


def south_beds(m, plants, z, road, frame):
    # The canopy and stone plinth stand on opposing sides of the portico.
    # The two stretches of green on the facades are retained by a
    # low continuous coping, stepped back from both outer wings.
    roots = []
    for east, a, b in [(False, -41.946, -8.911), (True, 8.912, 46.893)]:

        def height(u):
            return (
                z
                + (0.199 if not east else 0.129)
                + (min(u + 17, 0) * 0.008 if not east else 0.003 * max(u - 25, 0))
            )

        def run(u, v):
            h = road(u, -0.795) + 0.015
            t = (v + 0.79) / 0.736
            return u, v, h + (height(u) - h) * t

        def color(i, j, p, q):
            return ('a7a290', '9a9386', 'a3998c', '9b9888')[(i + 5 * j) % 4]

        us = stations(a, b, 1.158)
        # Narrow edging between the drive and the planting.
        panel(m, m, us, [-0.79, -0.475, -0.231, -0.054], run, color, depth=1.282)
        panel(
            m,
            m,
            us,
            [-0.054, 1.36, 3.542, 4.692],
            lambda u, v: (u, v, height(u) - 0.024),
            lambda i, j, p, q: ('736b46', '686e46', '65683e', '776e51')[
                (i * j + i + j) % 4
            ],
            depth=1.318,
        )
        for x, u in zip(us, us[1:]):
            mid = (x + u) / 2
            m.box(
                mid, 0.005, height(mid) + 0.018, u - x - 0.009, 0.157, 0.141, 'b5af9f'
            )
        segments = [(9.219, 12.407), (17.996, 46.462)] if east else [(-41.386, -9.213)]
        for lo, hi in segments:
            hedge(
                plants,
                [(u, 0.566, height(u) - 0.042) for u in stations(lo, hi, 3.932)],
                0.875,
                0.586,
                lime=True,
            )
            hedge(
                plants,
                [(u, 1.169, height(u) - 0.052) for u in stations(lo, hi, 4)],
                0.686,
                0.638,
                flowers=True,
            )
        stems = (
            [
                (-38.411, 2.784, 10.429),
                (-28.537, 2.491, 9.925),
                (-20.634, 2.927, 10.342),
                (-12.425, 2.369, 8.817),
            ]
            if not east
            else [
                (10.884, 2.398, 6.813),
                (19.614, 2.875, 8.294),
                (27.429, 2.37, 9.426),
                (36.312, 2.661, 10.712),
                (43.882, 2.393, 9.74),
            ]
        )
        for i, (x, v, h) in enumerate(stems):
            roots.append(frame.tree(x, v, h, 2, height(x) - 0.024))
            for sign in (-1, 1):
                u = x + sign * 0.846
                shrub(
                    plants, u, v - 0.128, height(u) - 0.032, 0.8, 0.763, lime=i % 2 == 1
                )
        if east:
            x, v = 15.182, 1.418
            incised_stone(m, x, v, height(x), forestry=False)
            for u in (12.243, 18.027):
                cycad(plants, u, 2.241, height(u) - 0.046, 1.399)
            for u in (10.133, 11.345, 13.818, 15.328, 16.984, 18.35):
                shrub(plants, u, 3.371, height(u) - 0.069, 0.862, 0.784, lime=u > 16)
            for x, y, h, turn in [
                (10.414, 3.324, 4.018, 0.283),
                (11.292, 3.415, 3.612, 0.521),
                (12.114, 3.389, 4.12, 0.784),
                (17.95, 3.6, 3.635, 1.116),
                (18.514, 3.468, 3.782, 2.55),
            ]:
                a, b = x + math.cos(turn) * 0.677, y + 0.361 * math.sin(turn)
                m.line(
                    (x, y, height(x) - 0.069),
                    (a, b, height(x) + h * 0.639),
                    0.067,
                    '777353',
                    7,
                )
                cycad(plants, a, b, height(x) + h * 0.586, h * 0.674)
        else:
            for u in [-35.763, -32, -26.99, -16.159, -10.299]:
                cycad(plants, u, 2.587, height(u) - 0.046, 1.436)
    return roots


def median(m, plants, lights, frame, ground):
    def g(x, y):
        return ground(*frame.xy(x, y))

    for x, v in [(-17.9, -7.52), (21.97, -7.11)]:
        standard(m, lights, x, v, g(x, v))
    roots = []
    # Match the opposing strips between the drive and the parking rows.
    # Shorten both hedges at each opening. Keep the view across the lawn.
    for lo, hi in [(-48.728, -10.955), (11.834, 52.791)]:
        for j, y in enumerate((-7.165, -8.352)):
            hedge(
                plants,
                [(x, y, g(x, y)) for x in stations(lo, hi, 1.396)],
                0.87,
                0.621 if j == 0 else 0.453,
                lime=j == 1,
                flowers=j == 0,
            )
    for x, v, h in [
        (-42.541, -7.714, 9.479),
        (-31.41, -7.526, 10.561),
        (-21.681, -7.593, 10.439),
        (-13.317, -7.385, 9.717),
        (18.32, -7.446, 10.338),
        (26.195, -7.659, 9.714),
        (34.625, -7.611, 11.62),
        (44.29, -7.574, 10.807),
    ]:
        r = tree_square(m, x, v, g(x, v) + 0.226, 1.396, 0.635)
        roots.append(frame.tree(x, v, h, 2, r))
    # A pair of short planted terraces along the long central separator.
    # Stitch the banks to the old slope without replacing the surveyed tree
    # just south of them.
    for x in (-3.946, 4.734):
        hedge(
            plants,
            [(x, y, g(x, y)) for y in stations(-33.999, -10.258, 1.325)],
            0.702,
            0.633,
            lime=True,
        )
    for y in (-34.126, -10.015):
        hedge(
            plants,
            [(x, y, g(x, y)) for x in stations(-3.988, 4.712, 1.147)],
            0.769,
            0.646,
            flowers=True,
        )
    for i, (x, v) in enumerate(
        [(-1.76, -16.825), (1.897, -21.302), (-1.153, -26.121), (0.715, -30.136)]
    ):
        h = g(x, v)
        r = tree_square(m, x, v, h + 0.243, 1.608, 0.65)
        roots.append(frame.tree(x, v, 7.914 + (i % 3) * 0.563, 0, r))
        for j in range(5):
            a = 0.614 + j * 1.25663
            u, y = x + 1.506 * math.cos(a), v + 1.506 * math.sin(a)
            shrub(plants, u, y, g(u, y), 0.659, 0.641, lime=(i + j) % 2 == 0)
    return roots


def agriculture(scene, b, ground):
    z = b['elevation']
    frame = entrance(b)
    roads = scene.objects['roads']

    def road(u, v):
        h = lit_surface(roads, *frame.xy(u, v))
        if not math.isfinite(h):
            raise ValueError(('Agriculture south road', u, v))
        return h

    stone, metal, plants, lights, cars = [Mesh() for _ in range(5)]
    porch(metal, lights, plants, z)
    threshold(stone, z, road)
    roots = south_beds(stone, plants, z, road, frame)
    roots += median(stone, plants, lights, frame, ground)
    slab, seats, shade = court(roads, frame, z, stone, cars, plants)
    roots += shade
    yield 'agriculture-walk', '南侧两片车坪和接坡', frame.place(slab), 'roads', {}
    yield (
        'agriculture-stone',
        '院石、阶沿、球灯和树池',
        frame.place(stone),
        'roads',
        {'GXU_CourtTrees': roots},
    )
    yield (
        'agriculture-cars',
        '南侧分列停车',
        frame.place(cars),
        'roads',
        {'GXU_CarSeats': seats},
    )
    yield (
        'agriculture-entry',
        '农学院南门、柱牌和红心小景',
        frame.place(metal),
        'buildings',
        {},
    )
    yield (
        'agriculture-plants',
        '正门绿篱、棕榈花境与中间绿岛',
        frame.place(plants),
        'vegetation',
        {},
    )
    yield 'agriculture-lights', '门廊与九球灯', frame.place(lights), 'buildings', {}
    from agriculture_wing import agriculture_wing

    yield from agriculture_wing(scene, b, ground)
