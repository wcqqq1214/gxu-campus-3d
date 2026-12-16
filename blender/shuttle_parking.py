"""Open campus carts facing the service drive, as in the 2019 Yucai sequence.

Wheel positions and the two kerbs are metric. Counts and paint are a sample
of the row in the photographs, not a record of an operating fleet.
"""

import math

from campus_parking import parked_car
from court_garden import point, seed
from court_surfaces import Deck, Frame, panel, stations
from entrance_paving import Approach
from geometry import Mesh

# Contact points in shuttles.ts, half wheelbase and half track in metres.
AXLE = 1.43
TRACK = 0.681


def seat(deck, x, n, angle, kind):
    # In the web template +Z is the passenger side, hence -north at yaw 0.
    feet = [
        (u, v, deck.height(*point(x, n, angle, u, -v)))
        for u in (-AXLE, AXLE)
        for v in (-TRACK, TRACK)
    ]
    z = sum(h for _, _, h in feet) / 4
    along = sum(u * h for u, _, h in feet) / (4 * AXLE**2)
    cross = sum(v * h for _, v, h in feet) / (4 * TRACK**2)
    offset = max(abs(z + along * u + cross * v - h) for u, v, h in feet)
    if offset > 0.006 or math.hypot(along, cross) > 0.105:
        raise ValueError(('Uneven cart bay', x, n, feet, offset))
    return [
        round(v, 6)
        for v in (x, n, z + 0.002, angle, along / math.hypot(1, cross), cross, kind)
    ]


def verge(scene, ground, trim):
    roads = scene.objects['roads']
    west = Approach(-283, 0, -math.pi / 2, roads, 0.9, 6.73)
    east = Approach(-283, 0, math.pi / 2, roads, 0.98, 5.88)
    a, b = -1104.06, -1065.92
    rng = seed(-283, a)

    def surface(u, n):
        w, l = west.kerb(-n)
        e, r = east.kerb(n)
        x = -283 - w + u * (e + w)
        # Leave the high footpath edge free of grass; feather into existing
        # turf at the two ends without moving either road.
        z = l + (r - l) * u + 0.008
        drop = max(0, 1 - min(b - n, n - a) / 1.42) * min(1, u * 7, (1 - u) * 7)
        if drop:
            base = ground(x, n)
            for key in ('paving-campus-verge-m1-m3', 'paving-campus-verge-m1-m4'):
                hit, p, _, _ = scene.objects[key].ray_cast((x, n, 8), (0, 0, -1))
                if hit:
                    base = max(base, p.z)
            z += (base + 0.028 - z) * drop
        return x, n, z

    def finish(i, j, p, q):
        x, n = p[:2]
        wheel = abs((n + 1086.4) % 2.17 - 1.07)
        if i in (0, 1, 2) or x < -285.05:
            tones = ['758953', '798e56', '768956']
        elif (n > -1074 or wheel > 0.82) and x > -284.75:
            tones = ['9a946b', '8d8e5f', '929361']
        else:
            tones = ['818c55', '858f5b', '7e8a54']
        return rng.choice(tones)

    pad = Mesh()
    panel(
        pad,
        trim,
        stations(0, 1, 0.052),
        stations(a, b, 0.375),
        surface,
        finish,
        depth=1.08,
    )
    return pad


def parking(scene, building, ground):
    trim, cars, supports = Mesh(), Mesh(), []
    lawn = verge(scene, ground, trim)
    deck = Deck(lawn)
    # Gaps in the row keep the shade trees, the pavement and lamp clear.
    carts = [
        seat(deck, x, n, yaw, kind)
        for x, n, yaw, kind in [
            (-282.86, -1076.59, 0.032, 0),
            (-282.97, -1078.82, -0.024, 1),
            (-282.74, -1081.05, 0.017, 0),
            (-282.84, -1083.17, 0.037, 1),
            (-282.78, -1085.98, -0.012, 2),
            (-282.98, -1088.17, 0.024, 0),
            (-282.72, -1090.31, -0.014, 0),
            (-282.88, -1092.46, 0.003, 0),
            (-283.18, -1095.42, -0.023, 2),
            (-283.39, -1097.67, 0.013, 1),
            (-283.24, -1099.82, -0.035, 0),
        ]
    ]
    for x, n, yaw, tint, hatch in [
        (-282.83, -1068.67, -1.579, 'silver', False),
        (-282.92, -1071.24, -1.553, 'blue', True),
        (-282.68, -1073.71, -1.621, 'pearl', False),
    ]:
        parked_car(cars, supports, deck.height, x, n, yaw, tint, hatch=hatch)
    frame = Frame(0, 0, 0)
    trees = [
        frame.tree(x, n, h, 0, deck.height(x, n))
        for x, n, h in [
            (-285.48, -1075.17, 10.7),
            (-285.562, -1084.58, 12.1),
            (-285.994, -1093.99, 10.2),
            (-286.26, -1101.65, 9.6),
        ]
    ]
    yield (
        'shuttle-lawn',
        '育才路 · 接驳车草地停放带',
        lawn,
        'roads',
        {
            'GXU_Parking': {'cycles': [], 'shuttles': carts, 'island': []},
            'GXU_CourtTrees': trees,
        },
    )
    yield 'shuttle-verge', '育才路 · 草坡侧缘', trim, 'roads', {}
    yield (
        'shuttle-cars',
        '育才路 · 北侧小客车',
        cars,
        'roads',
        {'GXU_CarSeats': supports},
    )
