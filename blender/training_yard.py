"""The workshop court opposite Mechanical College.

The campus photo and 2019 street sequence show the curved porch and paved
parking on the upper side of the site. Parked cars, vents, slab joints, beds
and equipment are representative. Keep a through route to both shutters.
"""

import math

from campus_parking import parked_car
from court_garden import hedge, seed, traffic_cone
from court_surfaces import Deck, Frame, lit_surface, panel, rail, stations, tree_square
from engineering_training import BUILDING_ID, NORTH_FLOOR
from entrance_paving import Approach
from geometry import Mesh
from third_lane import concrete
from workshop_hardware import fittings

VERGE = 'paving-campus-verge-m1-m3'
FRAME = Frame(0, 0, 0)
END = -218.523
LEVEL = NORTH_FLOOR - 0.029
START = -275.30
SHUTTER = -226.978


def interpolate(a, b, t):
    return a + t * (b - a)


def ground_plan(ring, x):
    if x <= ring[0][0]:
        return ring[0][1]
    for (x0, y0), (x1, y1) in zip(ring[:4], ring[1:5]):
        if x0 <= x <= x1:
            return interpolate(y0, y1, (x - x0) / (x1 - x0))
    raise ValueError(x)


def square(scene, ring, ground, trim):
    """Fit three short facets to the oblique junction and the long north road."""
    road = scene.objects['roads']
    north = Approach(0, -1043.653, math.pi, road, 0.002, 15.716)
    west = Approach(-268, 0, -math.pi / 2, road, 0.38, 9.524)
    verge = scene.objects[VERGE]
    corner = ring[0][0]
    joint = north.north + north.kerb(-START)[0] - 0.029

    def point(x, t):
        y0 = ground_plan(ring, x) - 0.018
        length, kerb = north.kerb(-x)
        n = interpolate(y0, north.north + length, t)
        level = interpolate(LEVEL, kerb + 0.018, t)
        if x < corner:
            # The edge of the west road rises towards the junction. Blend
            # laterally across the corner instead of twisting the parking row.
            u = (x - START) / (corner - START)
            # Beyond the junction a westward ray first hits the oblique
            # north road. Clamp at the join to avoid a triangular notch.
            width, h = west.kerb(-min(joint, n))
            u0 = west.x - width
            x = interpolate(u0, corner, u)
            n -= (1 - u) * 0.017 * t
            level = interpolate(h + 0.02, level, u)
        if abs(x - SHUTTER) < 2.53:
            # The built-in ramp falls 60 mm over the last metre.
            t0 = max(0, min(1, 2.53 - abs(x - SHUTTER)))
            d = max(0, n - y0)
            sill = NORTH_FLOOR - 0.06 * min(1, d) - 0.014
            level = interpolate(level, sill, t0 * max(0, min(1, (3.52 - d) / 2.35)))
        return x, n, max(ground(x, n) + 0.034, lit_surface(verge, x, n) + 0.019, level)

    def color(i, j, a, c):
        if j == 0:
            return 'beb4a4'
        if j == 17:
            return '9f9688'
        return concrete(a[0], c[1])

    xs = [START]
    for x, _ in ring[:4]:
        xs += stations(xs[-1], x, 0.582)[1:]
    xs += stations(xs[-1], END, 0.683)[1:]
    xs.append(-261.205)  # turn between the two straight north kerbs
    xs.sort()
    walk = Mesh()
    panel(walk, trim, xs, stations(0, 0.967, 0.057) + [1], point, color, depth=1.817)
    return walk


def scoring(deck, m):
    # Saw-cuts in large poured panels. The shutter approach stays clear.
    for x, n, t in [
        (-272.542, -1057.549, -1042.338),
        (-269.627, -1057.56, -1041.288),
        (-266.604, -1052.731, -1039.895),
        (-263.603, -1048.454, -1038.477),
        (-260.566, -1045.817, -1037.486),
        (-257.551, -1043.452, -1037.039),
        (-254.61, -1043.396, -1036.813),
        (-251.556, -1043.39, -1036.474),
        (-248.574, -1043.38, -1036.291),
        (-245.55, -1043.39, -1035.928),
        (-242.557, -1043.411, -1035.734),
        (-239.575, -1043.411, -1035.416),
        (-236.551, -1043.453, -1035.16),
        (-233.562, -1043.431, -1034.927),
        (-230.525, -1043.419, -1034.69),
        (-224.216, -1043.424, -1034.131),
        (-221.216, -1043.424, -1033.883),
    ]:
        deck.stripe(m, (x, n), (x, t), 0.021, 'a8a08e')
    for x0, x1, n in [
        (-275.073, -267.124, -1053.954),
        (-275.091, -265.745, -1050.976),
        (-275.134, -263.236, -1048.034),
        (-275.154, -259.733, -1045.379),
        (-272.641, -218.623, -1042.517),
        (-265.185, -218.615, -1039.063),
        (-242.725, -218.62, -1036.076),
    ]:
        deck.stripe(m, (x0, n), (x1, n), 0.019, 'a8a192')


def bank(deck, scene, ground, trim, plants):
    """Two planted returns from the retaining curb to the low service yard."""
    verge = scene.objects[VERGE]

    def slope(u, t, east):
        if east:
            x0, n0 = END - 0.015, u
            x, n = x0 + t * 2.704, n0
        else:
            x0, n0 = u, -1057.677
            x, n = u, n0 - t * 3.68
        base = deck.height(x0, n0) - 0.041
        h = max(ground(x, n), lit_surface(verge, x, n))
        return x, n, interpolate(base, h + 0.038, t)

    for east, a, b in [(True, -1043.379, -1033.371), (False, -274.779, -268.851)]:
        us = stations(a, b, 0.643)

        def point(u, t, east=east):
            return slope(u, t, east)

        for lo, hi in zip(us, us[1:]):
            for j in range(6):
                pts = [
                    point(lo, j / 6),
                    point(lo, (j + 1) / 6),
                    point(hi, (j + 1) / 6),
                    point(hi, j / 6),
                ]
                plants.face(pts, '789454' if j % 2 else '7c9957')
        for t in (0.152, 0.419):
            hedge(
                plants,
                [point(u, t) for u in us],
                0.63 if east else 0.88,
                0.496,
                lime=t > 0.28,
            )
        if east:
            x = END - 0.118
            n0, n1 = -1043.255, -1033.866
            gap = [(x, n, deck.height(x, n)) for n in (n0, n1)]
        else:
            n = -1057.536
            gap = [(x, n, deck.height(x, n)) for x in (-274.69, -268.89)]
        rail(trim, *gap, step=1.19, height=0.867)


def shade(deck, trim):
    roots = []
    for x, n, h, w in [
        (-273.689, -1053.714, 10.1, 1.416),
        (-250.182, -1041.508, 10.8, 1.562),
        (-238.62, -1041.72, 12.2, 1.477),
        (-231.579, -1041.651, 10.3, 1.388),
        (-220.36, -1041.388, 10.7, 1.564),
    ]:
        lid = (
            max(
                deck.height(x + w * i, n + w * j)
                for i in (-0.5, 0.5)
                for j in (-0.5, 0.5)
            )
            + 0.078
        )
        seat = tree_square(trim, x, n, lid, w)
        roots.append(FRAME.tree(x, n, h, 0, seat))
    for x, n in [(-249.5, -1042.317), (-220.33, -1042.438), (-272.603, -1054.571)]:
        traffic_cone(trim, x, n, deck.height(x, n))
    return roots


def vehicles(deck):
    cars = Mesh()
    seats = []
    for x, n, yaw, color, hatch in [
        (-270.709, -1051.604, 1.122, 'silver', True),
        (-272.036, -1047.991, 1.606, 'ink', False),
        (-267.747, -1043.301, 2.491, 'blue', True),
        (-260.084, -1041.115, -0.719, 'pearl', False),
        (-256.095, -1040.69, 0.049, 'silver', False),
        (-253.271, -1040.548, 3.126, 'ink', True),
        (-243.713, -1040.986, 1.501, 'pearl', True),
        (-235.149, -1041.423, -1.564, 'blue', False),
    ]:
        parked_car(cars, seats, deck.height, x, n, yaw, color, hatch=hatch)
    return cars, {'GXU_CarSeats': seats}


def bicycles(deck, trim):
    parked = []
    rng = seed(-247.3, -1041)
    for start, count in [(-248.788, 3), (-240.491, 1), (-224.279, 3)]:
        for i in range(count):
            x = start + 0.974 * i
            n = -1041.699 + rng.uniform(-0.119, 0.118)
            parked.append(
                deck.parking(
                    FRAME,
                    x,
                    n,
                    math.pi / 2 + rng.uniform(-0.174, 0.172),
                    rng.choice((0, 0, 1, 2, 3, 4)),
                )
            )
        deck.stripe(
            trim,
            (start - 0.382, -1040.58),
            (start + count * 0.974 - 0.518, -1040.58),
            0.058,
            'c6ae6f',
        )
    return parked


def training(scene, b, ground):
    if b['id'] != BUILDING_ID or abs(b['elevation'] - 0.07) > 0.06:
        raise ValueError('Recheck the high workshop terrace and the service entry')
    trim, plants = Mesh(), Mesh()
    ring = b['polygons'][0][0]
    walk = square(scene, ring, ground, trim)
    deck = Deck(walk)
    scoring(deck, trim)
    roots = shade(deck, trim)
    bank(deck, scene, ground, trim, plants)
    cars, support = vehicles(deck)
    bikes = bicycles(deck, trim)
    detail, lights = fittings(ring)
    yield (
        'training-workshop',
        '北车间 · 小门、窗栅、落水及柱头',
        detail,
        'buildings',
        {},
    )
    yield 'training-lights', '工训中心 · 卷闸上方与弧廊照明', lights, 'buildings', {}
    yield 'training-banks', '工训中心 · 前场两端坡地及绿篱', plants, 'vegetation', {}
    yield (
        'training-square',
        '车间前场 · 转角、铺地与北侧通道',
        walk,
        'roads',
        {'GXU_Parking': {'cycles': bikes, 'island': []}},
    )
    yield 'training-cars', '工训中心 · 雨篷前与树下停放车辆', cars, 'roads', support
    yield (
        'training-curb',
        '工训中心 · 树池、收边与分缝',
        trim,
        'roads',
        {'GXU_CourtTrees': roots},
    )
