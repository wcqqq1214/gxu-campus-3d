"""Electrical Engineering. A paved south forecourt between two retained aprons."""

import math
from functools import lru_cache

from campus_parking import parked_car
from court_garden import hedge, planter, seed, shrub
from court_surfaces import Deck, Frame, lit_surface, panel, stations, tree_square
from electrical_college import BUILDING_ID
from entrance_paving import Approach
from geometry import Mesh

WORLD = Frame(0, 0, 0)
W, E = -369.3, -355.0
FACE = -824.19
STONE = ('bfb5a6', 'c5bfb3', 'c6bfaf', 'bbb4a6', 'b3aea3', 'bcb6aa')
PALMS = (-352.96, -344.82, -336.68, -328.54)


def paths(scene, ground, trim, z):
    """Follow the western and southern roads to their common corner.

    Preserve the west door landing, the two exposed step noses and the
    right-hand ramp. Take the actual last station of the old court at -355.
    """
    pad = Mesh()
    road = scene.objects['roads']
    side = Approach(-369, 0, -math.pi / 2, road, 1.36, 12)
    front = Approach(0, -824.4, 0, road, 1.02, 21.5)
    existing = scene.objects['site-electrical-entrances']
    east = scene.objects['site-west-walk-grid-1-2']
    verges = [scene.objects['paving-campus-verge-m%d-m3' % i] for i in (1, 2)]

    @lru_cache(None)
    def south(x):
        d, h = front.kerb(x)
        return -824.4 - d, h

    def stone(i, j, a, c):
        return STONE[(37 * i + 29 * j + i * j * 7) % len(STONE)]

    def join(x, n, h):
        return max(
            h,
            ground(x, n) + 0.021,
            *(lit_surface(obj, x, n) + 0.014 for obj in [*verges, existing, east]),
        )

    def slope(x, n):
        end, edge = south(x)
        t = max(0, (-826 - n) / (-826 - end))
        return (z + 0.004) * (1 - t) + (edge + 0.018) * t

    # The public footway undulates below the lawn along its middle section.
    # Retain a low kerb there, with flush connections at both ends.
    def plaza(x, v):
        end, _ = south(x)
        n = end + (FACE - end) * v
        h = slope(x, n)
        s = max(0, 1 - (-303.21 - x) / 6.2)
        if s > 0:
            ramp = lit_surface(east, -303.139, n)
            if n > -824.42:
                ramp = lit_surface(existing, -304.18, -824.168)
            if math.isfinite(ramp):
                h += (max(0, ramp + 0.018 - h)) * s
        return x, n, join(x, n, h)

    panel(
        pad,
        trim,
        stations(E - 0.015, -303.207, 0.604),
        stations(0, 1, 0.0322),
        plaza,
        stone,
    )

    # Continue the lawn-side paving past the rounded west tower. Split it at
    # the corner of the existing approach, preserving the section at that joint.
    end = south(W)[0]
    for _ in range(3):
        limit = -369 - side.kerb(-end - 0.071)[0]
        end = south(limit + 0.034)[0]

    def wing(u, n):
        d, h = side.kerb(min(-n, -end - 0.071))
        x = -369 - d + (d + 369 + W + 0.012) * u
        target = slope(W, n) if n < FACE else z + 0.02
        return x, n, join(x, n, (h + 0.019) * (1 - u) + target * u)

    panel(pad, trim, stations(0, 1, 0.1), stations(end, -805.34, 0.521), wing, stone)

    def east_strip(x, n):
        return x, n, lit_surface(existing, x, n) + 0.014

    panel(
        pad,
        trim,
        stations(-304.88, -303.295, 0.357),
        stations(-823.92, -818.81, 0.42),
        east_strip,
        stone,
        depth=0.152,
    )
    deck = Deck(pad)
    for x in (*PALMS, -320.4, -311.83, -307.76):
        deck.stripe(
            trim, (x, south(x)[0] + 0.10), (x, FACE - 0.058), 0.064, '90897f', 0.012
        )
    for n in (-826.55, -830.66, -834.47, -838.54):
        deck.stripe(trim, (E + 0.025, n), (-303.43, n), 0.049, 'a29688')
    for x0, x1 in [(-374.09, W - 0.042), (E + 0.031, -303.38)]:
        deck.stripe(
            trim, (x0, south(x0)[0] + 0.953), (x1, south(x1)[0] + 0.953), 0.17, '625c54'
        )

    # Pale squares at the edge of each darker course in the west
    # forecourt. The scores follow the retained smooth apron only.
    def inset(a, b, c, d, tint, lift=0.009):
        pts = [
            (x, n, lit_surface(existing, x, n) + lift)
            for x, n in ((a, c), (b, c), (b, d), (a, d))
        ]
        trim.face(pts[:3], tint)
        trim.face([pts[0], pts[2], pts[3]], tint)

    for j in range(4):
        y = -826.55 - j * 4.033
        inset(W + 0.035, E - 0.041, y - 0.052, y + 0.052, 'a39889')
        for i in range(24):
            x = W + 0.057 + i * 0.591
            colour = ('d9d0bc', 'b6a99a', 'c9bfab', 'c6b8a8')[(i + 3 * j) % 4]
            inset(x, x + 0.582, y - 0.516, y - 0.063, colour)
    for x in (-368.77, -365.276, -361.782, -358.288, -355.42):
        inset(x - 0.036, x + 0.036, -841.545, -826.069, 'a99b8d', 0.014)
    return pad, deck


def stakes(trim, x, n, seat, deck):
    """Three plain timbers bound to the smooth part of a young palm trunk."""
    for j in range(-8, 9):
        u = x + 0.085 * j
        gap = 0.215 if abs(j) <= 2 else 0.008
        for sign in (-1, 1):
            trim.box(
                u,
                n + sign * (0.752 + gap) / 2,
                seat + 0.012,
                0.061,
                0.752 - gap,
                0.037,
                '4f7767',
            )
    z = seat + 2.73
    for i in range(3):
        a = i * math.tau / 3 + 0.446
        c, s = math.cos(a), math.sin(a)
        u, v = x + 1.018 * c, n + 1.018 * s
        h = deck.height(u, v)
        trim.line(
            (u, v, h - 0.021),
            (x + 0.187 * c, n + 0.187 * s, z + 0.14),
            0.052,
            '936b48',
            7,
        )
        trim.cylinder(u, v, h + 0.208, 0.035, 0.433, '785538', 6)
    trim.cylinder(x, n, z, 0.222, 0.171, '403b32', 12)
    for dz in (-0.054, 0.041):
        trim.cylinder(x, n, z + dz, 0.229, 0.024, 'ddad53', 12)


def planting(deck, trim, plants):
    roots = []

    def well(x, n, h, kind, w):
        level = max(
            deck.height(x + u * w, n + v * w) for u in (-0.5, 0.5) for v in (-0.5, 0.5)
        )
        seat = tree_square(trim, x, n, level + 0.088, w)
        roots.append(WORLD.tree(x, n, h, kind, seat))
        return seat

    for i, x in enumerate(PALMS):
        n = -837.26
        seat = well(x, n, (10.83, 11.45, 10.57, 11.16)[i], 2, 1.697)
        stakes(trim, x, n, seat, deck)
    # Mature west row without timber braces. Leave the north-south walk
    # clear between these palms and the smaller potted topiary.
    for i in range(6):
        well(-373.27 - 0.092 * i, -840.28 + 6.23 * i, 9.12 + 0.397 * (i % 3), 2, 1.32)

    for x, n, h in ((-305.983, -829.185, 9.89), (-305.902, -839.237, 10.67)):
        well(x, n, h, 0, 1.639)

    # Keep the established shade tree in its original soil position.
    tree_square(
        trim, -317.30, -835.90, deck.height(-317.3, -835.9) + 0.097, 1.93, opening=0.452
    )
    for i in range(9):
        x, n = -369.969, -840.195 + i * 1.926
        h = deck.height(x, n)
        trim.cylinder(x, n, h + 0.185, 0.197, 0.395, '785d43', 11, 0.321)
        trim.cylinder(x, n, h + 0.371, 0.341, 0.076, '8d6c4b', 11)
        trim.cylinder(x, n, h + 0.397, 0.307, 0.049, '584830', 11)
        shrub(plants, x, n, h + 0.393, 0.552 + (i % 2) * 0.04, 0.815, lime=i % 5 == 2)
    for a, b in [(-354.62, -344.94), (-342.94, -331.247), (-329.264, -319.638)]:
        n = -831.91
        for side in (-1, 1):
            y = n + side * 0.695
            z = deck.height((a + b) * 0.5, y)
            trim.box((a + b) * 0.5, y, z + 0.026, b - a, 0.134, 0.182, 'b4ad9f')
            trim.box((a + b) * 0.5, y, z + 0.118, b - a, 0.129, 0.019, 'd2cbbb')
        for x in (a, b):
            trim.box(x, n, deck.height(x, n) + 0.034, 0.139, 1.526, 0.185, 'b7b1a4')
        trim.box(
            (a + b) / 2,
            n,
            deck.height((a + b) / 2, n) + 0.039,
            b - a,
            1.332,
            0.111,
            '67573b',
        )
        path = [
            (x, n, deck.height(x, n) + 0.078) for x in stations(a + 0.1, b - 0.1, 0.533)
        ]
        hedge(plants, path, 1.252, 0.638, lime=True)
    return roots


def parking(deck, trim):
    cars, seats = Mesh(), []
    for x, n, angle, color, hatch in [
        (-350.518, -837.14, 0.042, 'silver', False),
        (-347.429, -837.04, -0.087, 'ink', True),
        (-326.115, -837.23, 3.132, 'silver', False),
        (-323.26, -837.00, 0.038, 'pearl', False),
        (-308.984, -835.49, -0.052, 'teal', True),
    ]:
        parked_car(cars, seats, deck.height, x, n, angle, color, hatch=hatch)
    for x in (-351.971, -349.044, -346.087, -327.422, -324.602, -321.667):
        deck.stripe(trim, (x, -839.903), (x, -834.948), 0.062, 'dbd4c3', 0.01)

    cycles = []
    rng = seed(E, FACE)
    for x0, n0, count, step, direction in [
        (-353.62, -825.916, 5, 1.09, 1),
        (-343.28, -825.923, 3, 1.03, 1),
        (-335.32, -825.881, 5, 1.036, -1),
        (-324.672, -825.949, 4, 1.14, 1),
        (-353.46, -833.73, 4, 1.069, 1),
        (-341.748, -833.803, 6, 1.013, 1),
        (-331.734, -833.78, 4, 1.072, 1),
        (-309.248, -826.206, 3, 1.026, -1),
    ]:
        for i in range(count):
            x = x0 + i * step + rng.uniform(-0.04, 0.04)
            n = n0 + rng.uniform(-0.107, 0.133)
            cycles.append(
                deck.parking(
                    WORLD,
                    x,
                    n,
                    direction * math.pi / 2 + rng.uniform(-0.154, 0.151),
                    rng.choice([0, 1, 1, 2, 3, 4]),
                )
            )
    return cars, seats, cycles


def electrical(scene, b, ground):
    assert b['id'] == BUILDING_ID
    from electrical_front import fixtures

    trim, plants = Mesh(), Mesh()
    pad, deck = paths(scene, ground, trim, b['elevation'])
    roots = planting(deck, trim, plants)
    east = scene.objects['site-electrical-entrances']
    for y, height in [(-822.542, 7.563), (-806.786, 7.291)]:
        x = -302.031
        h = lit_surface(east, x, y)
        seat = tree_square(trim, x, y, h + 0.096, 1.428, 0.217)
        roots.append(WORLD.tree(x, y, height, 0, seat))
    for y in (-817.743, -809.178):
        x = -305.19
        planter(
            trim, plants, x, y, lit_surface(east, x, y), 0.837, tall=False, lime=True
        )
    cars, seats, cycles = parking(deck, trim)
    for y, angle, kind in [
        (-820.019, -0.282, 1),
        (-821.062, 0.143, 3),
        (-822.19, 3.111, 2),
        (-823.137, 0.097, 4),
    ]:
        cycles.append(deck.parking(WORLD, -304.062, y, angle, kind))
    from court_surfaces import open_tree_wells

    pad = open_tree_wells(pad, [(-317.3, -835.9, 0.452)])
    yield from fixtures(b['elevation'], trim, plants, deck)
    yield (
        'electric-plaza',
        '南广场与西侧通道',
        pad,
        'roads',
        {'GXU_Parking': {'cycles': cycles, 'island': []}},
    )
    yield (
        'electric-detail',
        '石材嵌缝、树池及棕榈支撑',
        trim,
        'roads',
        {'GXU_CourtTrees': roots},
    )
    yield 'electric-beds', '低绿篱与球形盆栽', plants, 'vegetation', {}
    yield (
        'electric-cars',
        '南侧树间停车位',
        cars,
        'roads',
        {'GXU_CarSeats': seats},
    )
