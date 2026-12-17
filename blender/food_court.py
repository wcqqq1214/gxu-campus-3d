"""Shared forecourts between the food engineering tower and the two labs."""

import math
from functools import lru_cache

from campus_parking import parked_car
from court_garden import hedge, planter, seed, shrub
from court_surfaces import Deck, Frame, lit_surface, panel, stations, tree_square
from entrance_paving import Approach
from food_college import BUILDING_ID
from food_front import fixtures
from geometry import Mesh
from third_lane import flagstone, patch

FRAME = Frame(0, 0, 0)
SOUTH, TURN, NORTH = -1120.239, -1096.53, -1088.452
EDGE = -571.956
JUNCTION = -1084.456
BED = (-586.563, -1076.793, -575.216, -1060.96)


def mix(a, b, t):
    return a + (b - a) * max(0, min(1, t))


def court_grade(scene, ground, z):
    """Give the front a continuous grade out from the recessed lobby.

    The surveyed curve comes to within 12 cm of the southern corner of
    the porch. Respect its old sill and raised return, then spread the
    elevation change under the canopy instead of a vertical lip.
    """
    road = scene.objects['roads']
    east = Approach(-571, 0, math.pi / 2, road, -0.041, 42)
    north = Approach(0, -1073, math.pi, road, 1.0, 22)
    verges = [scene.objects['paving-campus-verge-m2-m%d' % k] for k in (3, 4)]

    def low(x, n):
        # Fan the fall of the higher laboratory entrance out towards
        # the lower six-storey north elevation, retaining its lowest sill.
        landing = 1.764 - 0.169 * math.hypot(min(x + 571.27, 0), min(n + 1084.98, 0))
        # A shallow crown between the north lab and the loop around the
        # green clears either triangulation of the terrain quads.
        edge = min(x + 591.7, -574.29 - x, n + 1084.37, -1062.93 - n)
        crown = mix(0, 0.084, edge / 3.21)
        return max(
            landing,
            ground(x, n) + 0.04 + crown,
            *(lit_surface(ob, x, n) + 0.026 for ob in verges),
        )

    @lru_cache(None)
    def drive(n):
        d, h = east.kerb(n)
        return -571 + d, h

    @lru_cache(None)
    def lane(x):
        d, h = north.kerb(-x)
        return -1073 + d, h

    def front(x, n):
        end, h = drive(n)
        # Flush to the original stone at x=-572.10 and 0.135 over datum.
        face = mix(-571.17, EDGE, (n + 1112.85) / 0.51)
        high = mix(z + 0.166, h + 0.024, (x - face) / (end - face))
        # An existing raised cheek under the northern canopy post.
        raised = 0.040 + min(1, max(0, (n + 1101.18) / 2.74)) * 0.599
        lip = z + 0.163 + raised * min(1, max(0, (x + 570.36) / 3.42))
        return max(low(x, n), high, lip if n >= -1112.43 else z + 0.095)

    def yard(x, n):
        if n <= TURN:
            return front(x, n)
        if n < NORTH:
            return max(
                low(x, n),
                mix(front(x, TURN), low(x, NORTH), (n - TURN) / (NORTH - TURN)),
            )
        end, h = lane(x)
        t = (n + 1065.83) / (end + 1065.83)
        return (
            max(low(x, n), mix(ground(x, -1065.83) + 0.045, h + 0.022, t))
            if t > 0
            else low(x, n)
        )

    return yard, drive, lane


def walks(scene, ground, z, trim):
    pad = Mesh()
    yard, drive, lane = court_grade(scene, ground, z)

    def tone(i, j, a, c):
        return flagstone(a[0], a[1])

    # Follow the porch floor as far as the wall on either side.
    def bend(u, n):
        start = mix(-571.141, EDGE, (n + 1112.85) / 0.51)
        x = mix(start, drive(n)[0], u)
        return x, n, yard(x, n)

    def corner(u, n):
        outer = mix(drive(TURN)[0], -565.811, (n - TURN) / (NORTH - TURN))
        x = mix(EDGE, outer, u)
        return x, n, yard(x, n)

    panel(pad, trim, stations(0, 1, 1 / 32), stations(SOUTH, TURN, 0.345), bend, tone)
    panel(pad, trim, stations(0, 1, 1 / 32), stations(TURN, NORTH, 0.361), corner, tone)

    def piece(a, b, c, d):
        patch(pad, trim, stations(a, c, 0.446), stations(b, d, 0.463), yard, flagstone)

    piece(-593.987, NORTH, -565.789, JUNCTION)
    piece(-590.225, JUNCTION, -569.296, -1076.793)
    a, b, c, d = BED
    piece(-598.913, b, a, d)
    piece(c, b, -569.296, d)

    def ramp(x, t):
        n = mix(d, lane(x)[0], t)
        return x, n, yard(x, n)

    panel(
        pad,
        trim,
        stations(-598.913, -569.296, 0.391),
        stations(0, 1, 0.156),
        ramp,
        tone,
    )
    return pad, Deck(pad), yard


def garden(ground, yard, trim, plants):
    """Retain the mature tree at the north end and its original grade."""
    a, b, c, d = BED
    for x0, y0, x1, y1 in ((a, b, c, b), (c, b, c, d), (c, d, a, d), (a, d, a, b)):
        length = math.hypot(x1 - x0, y1 - y0)
        dx, dy = (x1 - x0) / length, (y1 - y0) / length

        def line(u, v):
            x = x0 + u * dx - v * dy
            n = y0 + u * dy + v * dx
            return x, n, yard(x, n) + 0.081

        pts = stations(0, length, 0.682)

        # Short earthen batter down to the old turf, instead of burying
        # the existing tree in a new flat lawn.
        def soil(u, v):
            x, n, h = line(u, v)
            return (
                x,
                n,
                mix(
                    max(ground(x, n) + 0.02, h - 0.166),
                    ground(x, n) - 0.02,
                    (v - 0.102) / 1.035,
                ),
            )

        # Taper the soil return at the north tree's root flare. Keep
        # the kerb line and the actual underlying terrain untouched.
        def extent(t):
            x, n, _ = line(t, 1.137)
            return 0.891 if math.hypot(x + 579.8, n + 1062.4) < 1.16 else 1.137

        for p, q in zip(pts, pts[1:]):
            trim.face(
                [
                    soil(p, 0.102),
                    soil(q, 0.102),
                    soil(q, extent(q)),
                    soil(p, extent(p)),
                ],
                '665d42',
            )
            quad = [line(p, 0.0), line(q, 0.0), line(q, 0.137), line(p, 0.137)]
            trim.face(quad, 'c8bfab')
            for i in (0, 2):
                v, w = quad[i : i + 2]
                trim.face(
                    [v, (*v[:2], v[2] - 0.738), (*w[:2], w[2] - 0.738), w], '968a79'
                )
        row = []
        for u in stations(0.391, length - 0.39, 0.5):
            x, n, h = line(u, 0.485)
            row.append(soil(u, 0.485))
        hedge(plants, row, 0.755, 0.494, lime=x0 == c)

    for x, n, rise, width, lime in [
        (-583.72, -1065.32, 0.791, 1.035, False),
        (-584.93, -1066.43, 0.556, 0.703, True),
        (-579.03, -1069.28, 0.861, 1.166, False),
        (-583.64, -1072.8, 0.748, 0.865, False),
        (-580.14, -1074.81, 0.824, 0.992, True),
        (-578.04, -1070.35, 0.572, 0.793, True),
        (-582.185, -1073.06, 0.581, 0.714, True),
        (-582.321, -1065.323, 0.377, 0.662, False),
    ]:
        shrub(plants, x, n, ground(x, n) - 0.035, width, rise, lime=lime)
    roots = []
    for x, n, h in [
        (-583.761, -1071.58, 7.82),
        (-577.53, -1067.663, 7.37),
        (-577.384, -1074.669, 6.21),
    ]:
        seat = tree_square(trim, x, n, ground(x, n) + 0.09, 0.851, 0.33)
        roots.append(FRAME.tree(x, n, h, 0, seat))
    return roots


def cover(trim, deck, x, n):
    """Draped blue cover over the row of two-wheelers at the west lab wall."""
    rng = seed(x, n)
    ribs = []
    for j in range(33):
        t = (j - 16) * 0.125
        high = math.cos(t * math.tau) * 0.047 + rng.uniform(-0.014, 0.014)
        shoulder = -0.058 * (j % 2) + 0.029
        row = []
        for u, z in [
            (-0.992, 0.268),
            (-0.795, 0.738),
            (-0.613, 1.372),
            (-0.388, 1.391),
            (0.212, 1.301),
            (0.512, 1.343),
            (0.727, 1.087),
            (0.961, 0.351),
        ]:
            xx = x + u + shoulder * (0.35 if z > 1 else 1)
            y = n + t
            row.append((xx, y, deck.height(xx, y) + z + high))
        if ribs:
            for i in range(7):
                a, b = ribs[-1][i : i + 2]
                c, d = row[i : i + 2]
                trim.face(
                    [a, b, d, c],
                    ('437598', '4b7fa3', '396892', '3e7191')[(i + j * 3) % 4],
                )
        ribs.append(row)
    for j in (0, 32):
        row = ribs[j]
        trim.face(row if not j else row[::-1], '315c81')
        for i in (0, -1):
            u, v, h = row[i]
            trim.line((u, v, h), (u, v, h - 0.194), 0.011, '776856', 5)


def parking(trim, deck):
    cycles = []
    rng = seed(-581.512, -1070.1)

    def bike(x, n, yaw, kind=None):
        cycles.append(
            deck.parking(
                FRAME, x, n, yaw, kind if kind is not None else rng.randrange(5)
            )
        )

    for j in range(8):
        bike(
            -588.69 + 1.072 * j,
            -1083.553 + rng.uniform(-0.07, 0.095),
            1.56 + rng.uniform(-0.16, 0.17),
        )
    for j in range(9):
        bike(
            -587.88 + rng.uniform(-0.086, 0.083),
            -1073.87 + 1.132 * j,
            rng.uniform(-0.16, 0.166),
        )
    for j in range(6):
        bike(
            -570.645 + rng.uniform(-0.061, 0.072),
            -1075.04 + j * 1.025,
            3.055 + rng.uniform(-0.143, 0.124),
        )
    for j in range(4):
        bike(-597.584, -1065.94 + 1.005 * j, 0.025, 0)
    cover(trim, deck, -597.584, -1064.439)
    for j in range(5):
        bike(-570.672, -1095.824 + 1.034 * j, 0.086 + rng.uniform(-0.113, 0.139))
    for j in range(4):
        bike(-570.112, -1114.973 - 1.071 * j, 0.05 + rng.uniform(-0.097, 0.129))
    cars, seats = Mesh(), []
    for x, n, yaw, color, hatch in [
        (-560.534, -1096.653, 1.081, 'pearl', False),
        (-576.54, -1083.69, 1.539, 'silver', True),
        (-593.83, -1073.47, 0.045, 'pearl', True),
    ]:
        parked_car(cars, seats, deck.height, x, n, yaw, color, hatch=hatch)
    return cars, seats, cycles


def food(scene, b, ground):
    assert b['id'] == BUILDING_ID
    yield from fixtures(b['elevation'])
    trim, plants = Mesh(), Mesh()
    pad, deck, yard = walks(scene, ground, b['elevation'], trim)
    roots = garden(ground, yard, trim, plants)
    cars, seats, cycles = parking(trim, deck)
    for x, n in [
        (-570.801, -1099.187),
        (-570.324, -1110.82),
        (-597.954, -1073.02),
        (-597.896, -1066.792),
    ]:
        planter(trim, plants, x, n, deck.height(x, n), 0.841)
    yield (
        'food-court',
        '北庭与东门接坡',
        pad,
        'roads',
        {'GXU_Parking': {'cycles': cycles, 'island': []}},
    )
    yield 'food-curb', '中庭缘石、车罩和树池', trim, 'roads', {'GXU_CourtTrees': roots}
    yield 'food-garden', '实验楼之间的绿岛', plants, 'vegetation', {}
    yield 'food-cars', '楼间车辆', cars, 'roads', {'GXU_CarSeats': seats}
