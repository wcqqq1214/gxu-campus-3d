"""Street-facing west and north doors and the rear path of 校医院.

The March 2019 west and May 2016 north panoramas show the materials,
parking and entry arrangements. The canopy south of the building follows
aerial imagery. The service walk, planting rhythm and fixtures are inferred.
"""

import math

from campus_hospital import DEPTH, NOTCH, SPAN
from campus_hospital import frame as hospital_frame
from clinic_apron import cycle_shelter, forecourt, gardens, paving
from clinic_portals import portal
from court_garden import cycad, hedge, shrub
from court_surfaces import Deck, Frame, panel, stations
from geometry import Mesh


def grove(stone, leaves, frame, level):
    # Keep clear of the original broadleaves and the line of sight from
    # the southeast. Deform the edge of the mulch to the actual DEM.
    roots = []
    for i, (x, y, height) in enumerate(
        [
            (39.611, 2.285, 10.628),
            (39.407, 8.315, 11.496),
            (38.228, 14.975, 9.213),
            (39.75, 21.31, 11.527),
            (39.103, 27.61, 9.842),
            (38.048, 33.13, 9.343),
            (39.191, 39.728, 10.035),
            (38.65, 46.81, 8.109),
            (44.618, 4.691, 12.92),
            (44.713, 11.255, 10.511),
            (43.19, 17.139, 11.386),
            (45.727, 23.895, 8.685),
            (44.313, 30.155, 11.812),
            (44.243, 36.204, 9.429),
            (50.268, 14.38, 12.885),
            (49.563, 28.511, 9.624),
            (24.211, 56.461, 9.785),
            (17.476, 47.813, 6.626),
        ]
    ):
        h = level(x, y) + 0.035
        points = []
        for k in range(9):
            a = math.tau * k / 9
            r = 0.738 + math.cos(k * 2 + i) * 0.119
            u = x + math.cos(a) * r
            v = y + math.sin(a) * r
            points.append((u, v, level(u, v) + 0.018))
        for k, p in enumerate(points):
            stone.face(
                [(x, y, h), p, points[(k + 1) % 9]], '65533e' if k % 3 else '705c42'
            )
        roots.append(frame.tree(x, y, height, 1 if i in (1, 6, 10, 17) else 0, h))
        for j in range(2 if i % 4 == 2 else 1):
            u = x + 0.91 * math.cos(i + 2 * j)
            v = y + 0.91 * math.sin(i + 2 * j)
            shrub(
                leaves,
                u,
                v,
                level(u, v) - 0.071,
                0.791 + j * 0.192,
                0.922 + j * 0.155,
                lime=i % 5 == 0,
            )
    return roots


def rear(stone, leaves, lights, deck, level, metal, z):
    def height(u, v):
        h = level(u, v) + 0.074
        if v < 5 and u >= SPAN:
            h += (deck.height(u, -0.003) - level(u, 0) - 0.073) * (1 - v / 5)
        return h

    def at(u, v):
        return u, v, height(u, v)

    def flag(i, j, p, q):
        if p[0] > 35.468 or p[1] > 54.253:
            return '827c70'
        if p[0] < 32.92 and p[1] < 51.69:
            return '948d81'
        return ('aea591', 'aba18e', 'b1a897', 'aaa395')[(i * 3 + j * 7 + i * j) % 4]

    def walk(us, vs):
        panel(stone, stone, us, vs, at, flag, depth=0.488)

    ys = stations(0, DEPTH, 0.673)
    xs = [SPAN, 32.731, 32.924, 33.473, 34.026, 34.561, 35.109, 35.51, 35.648]
    edge = [DEPTH, 51.51, 51.698, 52.261, 52.825, 53.367, 53.925, 54.287, 54.418]
    walk(xs, ys)
    walk(xs, edge)
    walk(stations(NOTCH, SPAN, 0.612), edge)
    # Channel cover at each bay and a strip of hedge along the plinth.
    for j in range(17):
        y = (j + 0.68) * DEPTH / 17.36
        x = 32.819
        h = height(x, y)
        for i in range(7):
            v = y + 0.04 * (i - 3)
            stone.box(x, v, height(x, v) + 0.009, 0.158, 0.019, 0.044, '454643')
        if j % 4 in (1, 2):
            hedge(
                leaves,
                [
                    (33.474, v, height(33.474, v) - 0.057)
                    for v in (y - 1.52, y, y + 1.491)
                ],
                0.915,
                0.666,
                lime=j % 3 == 1,
            )
        elif j % 4 == 3:
            cycad(leaves, 33.445, y, height(33.445, y), 1.579)
        # Restrained curtain variation behind the existing bars. Fit
        # within the glass reveals instead of covering the aluminium.
        for floor, sill in enumerate([1.48, 5.16, 8.77]):
            if (j + floor * 3) % 7 not in (1, 3, 4):
                continue
            width = 1.26 if j % 6 == 4 else 1.74
            side = -1 if j % 2 else 1
            for i in range(4):
                v = y + side * (width / 2 - 0.08 - i * 0.079)
                metal.box(
                    SPAN + 0.062,
                    v,
                    z + sill + 0.711,
                    0.008,
                    0.08,
                    1.323,
                    ('789199', '92a59c', '91a59f', '738e8d')[i],
                )
    for start, stop in [
        (4.12, 10.8),
        (14.25, 21.34),
        (26.12, 31.31),
        (34.25, 39.1),
        (43.25, 48.71),
    ]:
        path = []
        for v in stations(start, stop, 1.04):
            h = level(36.426, v)
            path.append((36.426, v, h - 0.039))
        hedge(leaves, path, 1.128, 0.681, flowers=start > 24)
    for j, x in enumerate([19.649, 21.921, 23.484, 25.124, 27.013, 30.816, 32.32]):
        y = 55.384 + 0.246 * math.cos(j)
        shrub(leaves, x, y, level(x, y), 0.877, 0.841, lime=j in (1, 4))
    for y in (6.614, 23.817, 40.477, 50.677):
        x = 35.832
        h = level(x, y)
        stone.cylinder(x, y, h + 0.104, 0.214, 0.319, '968e80', 10)
        metal.cylinder(x, y, h + 0.571, 0.086, 0.864, '424948', 9)
        lights.cylinder(x, y, h + 1.09, 0.132, 0.19, 'f3deaf', 10)
        metal.cylinder(x, y, h + 1.212, 0.173, 0.064, '4f5754', 10, 0.11)


def clinic(scene, b, ground):
    at = hospital_frame(b)
    x, n = at(0, 0)
    u, v = at(1, 0)
    frame = Frame(x, n, math.atan2(v - n, u - x))

    def level(u, v):
        return ground(*frame.xy(u, v))

    z = level(SPAN / 2, -4.15)
    if abs(z - b['elevation']) > 0.015:
        raise ValueError(('Hospital sidewalk datum', z, b['elevation']))
    stone, metal, plants, lights, cars = [Mesh() for _ in range(5)]
    pad = paving(scene.objects['roads'], frame, z, level, stone)
    deck = Deck(pad)
    cycles, seats = forecourt(frame, deck, stone, cars)
    cycle_shelter(metal, lights, deck)
    roots = gardens(frame, deck, stone, plants)
    for north in [False, True]:
        portal(stone, metal, lights, deck, z, north)
    rear(stone, plants, lights, deck, level, metal, z)
    roots += grove(stone, plants, frame, level)
    yield (
        'clinic-walk',
        '西侧院坪与北侧砖道',
        frame.place(pad),
        'roads',
        {'GXU_Parking': dict(cycles=cycles, island=[])},
    )
    yield (
        'clinic-stone',
        '双门踏步、坡道、便道与树池',
        frame.place(stone),
        'roads',
        {'GXU_CourtTrees': roots},
    )
    yield (
        'clinic-cars',
        '西侧停车区',
        frame.place(cars),
        'roads',
        {'GXU_CarSeats': seats},
    )
    yield (
        'clinic-plants',
        '两侧花池和南侧林下灌木',
        frame.place(plants),
        'vegetation',
        {},
    )
    yield (
        'clinic-entry',
        '门廊、车棚、公告栏及南侧遮帘',
        frame.place(metal),
        'buildings',
        {},
    )
    yield 'clinic-lights', '前檐、便道和车棚照明', frame.place(lights), 'buildings', {}
