"""Comprehensive Laboratory, paved north square between the two teaching wings.

The 2019 March view 09007200121903051332040679B, looking south, shows
the stone through lane, two palm islands, paired cycle rows and a line of
potted shrubs. Positions and sizes are fitted to the model, not survey data.
"""

import math
from functools import lru_cache

from campus_parking import parked_car
from court_garden import planter, seed
from court_surfaces import Deck, Frame, lit_surface, panel, stations
from geometry import Mesh
from laboratory import NORTH_RISERS, NORTH_TREAD, gallery_lines
from laboratory_hall import hall

WORLD = Frame(0, 0, 0)
W, E = -435.15, -318.51
NORTH = -843.056
LINE = -854.9
TREE_ROW = (-430.4, -418.7, -410.6, -341.5, -329.5)
ISLAND = 18.977
STONE = 'b9b4a8'


def pavement(scene, ground, trim, x, toe):
    """Meet the eight returns and two recessed thresholds opposite the avenue.

    Work northwards from the first exposed riser. The right and left wings
    have different recesses. Keep the actual crossfall of the road below.
    """
    road = scene.objects['roads']
    verge = scene.objects['paving-campus-verge-m2-m3']
    pad = Mesh()

    @lru_cache(maxsize=None)
    def level(u, n):
        # Leave the bottom tread visible on both sides of the wide stair.
        h = ground(u, n)
        if n < -849.57:
            return max(h + 0.031, 2.168 - 0.0058 * max(0, n + 866))
        return max(
            h + 0.042,
            lit_surface(road, u, n) + 0.022,
            lit_surface(verge, u, n) + 0.025,
            2.103 if n <= -844.66 else 2.082,
        )

    def band(u):
        return stations(u[0], u[1], 1.08)

    def tint(i, j, a, c):
        # The smaller staggered courses are drawn in metres on both viewers.
        return STONE

    left, right = x - 20.56, x + 20.56
    # Small overlaps under the threshold prevent grass cracks at oblique views.
    profile = [
        (W, -870.401),
        (-431.031, -867.272),
        (-412.714, -869.433),
        (-401.734, -883.666),
        (left, toe - 0.044),
        (right, -883.666),
        (-353.941, -869.666),
        (-343.837, -866.586),
        (-335.68, -868.826),
        (-332.812, -866.48),
        (-325.48, -868.683),
        (E, 0),
    ]
    # In the two narrow wings the last station follows the basement wall,
    # so a path remains open between the wall and the teaching blocks.
    ys = {back for _, back in profile[:-1]}
    ys.update(
        [
            NORTH,
            -849.72,
            -849.41,
            -848.312,
            -847.997,
            -847.754,
            -843.373,
            -857.231,
            -861.22,
            -866.0,
        ]
    )
    levels = sorted(ys)
    rows = [
        v for a, b in zip(levels, levels[1:]) for v in stations(a, b, 0.934)[:-1]
    ] + [NORTH]
    for (a, back), (b, _) in zip(profile, profile[1:]):
        panel(
            pad,
            trim,
            band((a, b)),
            [n for n in rows if n >= back],
            lambda u, v: (u, v, level(u, v)),
            tint,
            depth=0.421,
        )
    return pad, Deck(pad)


def islands(deck, trim, plants, cx):
    """Grass runs under the two rows of palms, inside a low stone curb."""
    roots = []
    for sign in (-1, 1):
        x = cx + sign * ISLAND
        a, b = -867.451, -857.281
        r = 1.302

        def top(u, n):
            return deck.height(u, n) + 0.089

        def surface(u, n):
            return u, n, top(u, n)

        panel(
            trim,
            trim,
            stations(x - r, x + r, 0.512),
            stations(a, b, 0.44),
            surface,
            lambda i, j, *_: ('6b783d', '738146', '76874c', '7b894d')[(2 * i + j) % 4],
            depth=0.174,
        )
        for s in (-1, 1):
            u = x + s * (r + 0.025)
            vs = stations(a - 0.092, b + 0.092, 0.694)
            for i, (p, q) in enumerate(zip(vs, vs[1:])):
                trim.box(
                    u,
                    (p + q) / 2,
                    top(u, (p + q) / 2) - 0.025,
                    0.131,
                    q - p - 0.008,
                    0.129,
                    ('878573', '888875', '868476')[i % 3],
                )
        for n in (a - 0.023, b + 0.023):
            trim.box(x, n, top(x, n) - 0.021, 2 * r - 0.071, 0.14, 0.128, '989380')
        # Use real mesh heights at the bases, including the last course of
        # the slope, instead of a fixed height for the three trunks.
        for n, height in [(-866.24, 12.51), (-862.27, 10.86), (-858.46, 11.86)]:
            seat = top(x, n) + 0.023
            trim.cylinder(x, n, seat - 0.036, 0.453, 0.072, '786447', 14)
            roots.append(WORLD.tree(x, n, height + sign * 0.286, 2, seat))

    # Movable clipped shrubs. Leave a wider pedestrian opening on the axis.
    for sign in (-1, 1):
        for i in range(6):
            x = cx + sign * (2.132 + i * 2.87)
            n = -857.416 + 0.042 * math.cos(x)
            planter(
                trim,
                plants,
                x,
                n,
                deck.height(x, n),
                1.026 + 0.037 * math.sin(x),
                tall=False,
                lime=i % 3 == 0,
            )
    return roots


def drainage(deck, trim):
    """Stone gutter and grated inlets either side of the central crossing."""
    for n in (-847.706, -843.212):
        deck.stripe(trim, (W + 0.134, n), (E - 0.133, n), 0.269, '76736c', 0.011)
    for x, n in [
        (-424.273, -847.72),
        (-391.273, -847.72),
        (-378.328, -843.156),
        (-351.993, -847.72),
        (-376.14, -857.431),
        (-394.83, -862.71),
        (-359.83, -852.34),
    ]:
        h = deck.height(x, n)
        trim.box(x, n, h + 0.009, 0.694, 0.47, 0.021, '7c7973')
        trim.box(x, n, h + 0.019, 0.637, 0.405, 0.014, '393c38')
        for i in range(-6, 7):
            trim.box(x + i * 0.046, n, h + 0.032, 0.026, 0.423, 0.015, '65685e')
        trim.box(x, n, h + 0.032, 0.651, 0.031, 0.016, '55574f')


def parking(deck, trim, cx):
    rng = seed(cx, LINE)
    cars, seats, cycles = Mesh(), [], []
    # A clear aisle separates the parked bikes from the rail at the stair.
    for sign in (-1, 1):
        for x0, n0, count, turn in (
            (20.349, -874.187, 6, 0),
            (21.671, -868.401, 8, 1),
            (16.587, -865.441, 6, 0),
        ):
            for j in range(count):
                x = cx + sign * (x0 + rng.uniform(-0.084, 0.081))
                n = n0 + j * 0.973 + rng.uniform(-0.055, 0.056)
                heading = math.pi * (turn + (1 if sign < 0 else 0)) + rng.uniform(
                    -0.189, 0.164
                )
                cycles.append(
                    deck.parking(
                        WORLD, x, n, heading, rng.choice([0, 1, 1, 2, 3, 3, 4])
                    )
                )
        x = cx + sign * 15.606
        deck.stripe(trim, (x, -867.417), (x, -858.24), 0.081, 'e3daca')
        deck.stripe(trim, (x, -858.24), (x + sign * 1.878, -858.24), 0.081, 'e3daca')
    for i, (x, tints) in enumerate(
        [
            (-431.692, ('pearl', 'blue', None)),
            (-416.694, (None, 'ink', 'silver')),
            (-343.241, ('silver', None)),
            (-329.883, ('blue', None, 'pearl', None)),
        ]
    ):
        for j in range(len(tints) + 1):
            u = x + (j - 0.5) * 2.731
            deck.stripe(trim, (u, -864.671), (u, -859.278), 0.082, 'e4dece')
            if j == len(tints):
                break
            tint = tints[j]
            if tint:
                parked_car(
                    cars,
                    seats,
                    deck.height,
                    x + j * 2.731,
                    -861.967 + rng.uniform(-0.28, 0.26),
                    (math.pi if (i + j) % 4 == 0 else 0) + rng.uniform(-0.046, 0.038),
                    tint,
                    hatch=(i + j) % 3 == 0,
                )
        deck.stripe(trim, (x - 1.365, -864.671), (u, -864.671), 0.073, 'ded8ca')
    return cars, seats, cycles


def laboratory_square(scene, b, ground):
    from court_surfaces import flush_grille, open_tree_wells

    a, c, d, e = b['bounds']
    x = (a + d) / 2
    _, stair = gallery_lines(e - c)
    toe = (c + e) / 2 + stair + NORTH_RISERS * NORTH_TREAD
    trim, plants = Mesh(), Mesh()
    pad, deck = pavement(scene, ground, trim, x, toe)
    radius = 0.886
    pad = open_tree_wells(pad, [(u, LINE, 3 * radius / 7) for u in TREE_ROW])
    for u in TREE_ROW:
        flush_grille(trim, u, LINE, deck.height, radius, open_root=True)
    roots = islands(deck, trim, plants, x)
    drainage(deck, trim)
    cars, seats, cycles = parking(deck, trim, x)
    yield (
        'lab-square',
        '北阶、穿行道和两翼铺地',
        pad,
        'roads',
        {'GXU_Parking': {'cycles': cycles, 'island': []}},
    )
    yield (
        'lab-curb',
        '棕榈树池、过街排水槽与停车带',
        trim,
        'roads',
        {'GXU_CourtTrees': roots},
    )
    yield from hall(b)
    yield 'lab-beds', '北阶盆景', plants, 'vegetation', {}
    yield 'lab-cars', '两侧学院门前车位', cars, 'roads', {'GXU_CarSeats': seats}
