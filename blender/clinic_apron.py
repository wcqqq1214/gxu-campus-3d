"""Two hospital forecourts. Local u runs south and v east.

Keep the old glass, ramps, handrails and thresholds. The old OSM deck
shares a DEM with the beds but the two finished roads follow a higher
surface. Re-lay the aprons on a continuous grade up to those roads.
"""

import math
import random

from campus_parking import parked_car
from court_garden import hedge, shrub
from court_surfaces import (
    Deck,
    lit_surface,
    open_tree_wells,
    panel,
    stations,
    tree_square,
)
from geometry import Mesh

CENTRE = 16.19
WEST = -14.953
NORTH = -5.645
SOUTH = 37.603
STONE = ('b4afa4', 'b9b3a8', 'b2aea5', 'b6b4aa', 'bdb6a9', 'b4b0aa')
PARK = ('91857b', '948775', '8f8471', '897f72', '988a76', '978675')
CLAY = ('a47867', 'ac8473', '9f7d6b', 'aa8071', 'a88478', 'a77a6d')
RIM = ('837a70', '847b72', '867d72', '8a8179', '898073', '8c8073')


def chain(xs, step):
    row = [xs[0]]
    for a, b in zip(xs, xs[1:]):
        row.extend(stations(a, b, step)[1:])
    return row


def blend(a, b, t):
    return a + (b - a) * max(0, min(t, 1))


def paving(roads, frame, z, level, stone):
    def street(u, v):
        h = lit_surface(roads, *frame.xy(u, v))
        if not math.isfinite(h):
            raise ValueError(('Clinic apron beyond road', u, v))
        return h + 0.018

    def west(u, v):
        # Smooth crossfall into the parking bays. Hold a single datum
        # across the two flights. The south lot climbs slightly faster.
        base = z + 0.226 + min(0, u - 10.568) * 0.020 + max(0, u - 21.79) * 0.028
        h = blend(base, street(u, WEST), (-v - 4.0) / (-WEST - 4.0))
        h = blend(h, street(NORTH, v), (1.26 - u) / (1.26 - NORTH))
        return u, v, max(h, level(u, v) + 0.077)

    def granite(i, j, a, b):
        x = (a[0] + b[0]) / 2
        if a[1] < WEST + 0.27 or abs(x - 10.855) < 0.09 or abs(x - 21.525) < 0.09:
            palette = RIM
        elif 10.855 <= x <= 21.525:
            palette = STONE
        elif x < 0.46:
            palette = CLAY
        else:
            palette = PARK
        return palette[(i * 13 + j * 7 + i * j + (i ^ j)) % 6]

    slab = Mesh()
    us = chain(
        [
            NORTH,
            -3.38,
            0,
            0.46,
            10.767,
            10.943,
            14.53,
            17.85,
            21.437,
            21.613,
            32.38,
            SOUTH,
        ],
        0.708,
    )
    vs = chain([WEST, WEST + 0.298, -12.79, -4.0, 0], 0.406)
    panel(slab, stone, us, vs, west, granite, depth=1.241)

    def north(u, v):
        rim = street(NORTH, v)
        base = level(u, v)
        # Keep the existing transverse ramp exposed to its foot. Join
        # the bottom of the north steps across a level landing.
        ramp = blend(rim, base + 0.045, (u + 5.27) / 1.91)
        h = rim - 0.016 * max(0, u + 4.60)
        h = blend(h, ramp, min((v - 5.21) / 3.41, (18.45 - v) / 3.03))
        h = blend(west(u, 0)[2], h, v / 1.39)
        return u, v, max(base + 0.041, h)

    def north_tint(i, j, a, b):
        x = (a[0] + b[0]) / 2
        palette = CLAY if x < -3.68 else PARK
        if x < -5.411 or -3.71 < x < -3.51:
            palette = RIM
        return palette[(i * 19 + j * 11 + i * j) % 6]

    panel(
        slab,
        stone,
        chain([NORTH, -5.409, -4.55, -3.72, -3.52, -1.79, 0], 0.417),
        chain([0, 9.69, 17.36, 24.48, 30.32, 41.508], 0.643),
        north,
        north_tint,
        depth=0.777,
    )
    x, y, _ = frame.local(373.3, -255.1, 0)
    top = Deck(slab).height(x, y) + 0.197
    # A mature tree from the survey stays in its original soil.
    tree_square(stone, x, y, top, 2.002, 1.296, opening=0.792)
    return open_tree_wells(slab, [(x, y, 0.839)])


def gardens(frame, deck, stone, plants):
    roots = []
    for u, v, h, kind, w in [
        (-2.166, -8.707, 10.63, 0, 1.812),
        (3.529, -11.663, 9.645, 1, 1.412),
        (8.693, -10.16, 9.24, 2, 1.238),
        (8.333, -4.757, 8.424, 2, 1.297),
        (23.267, -10.81, 10.884, 2, 1.31),
        (35.346, -12.662, 11.562, 0, 1.973),
        (-3.811, 2.574, 10.83, 0, 1.663),
        (-4.288, 22.726, 8.762, 1, 1.397),
        (-4.253, 31.729, 9.578, 0, 1.525),
        (-4.296, 39.916, 10.685, 1, 1.422),
    ]:
        r = tree_square(stone, u, v, deck.height(u, v) + 0.137, w, 0.706)
        roots.append(frame.tree(u, v, h, kind, r))
        if w >= 1.6:
            for sign in (-1, 1):
                shrub(
                    plants,
                    u - 0.526 * sign,
                    v + 0.293 * sign,
                    r,
                    0.248,
                    0.246,
                    lime=sign < 0,
                )
    for a, b in [(1.0, 10.42), (21.971, 31.432)]:
        # Reuse the six divisions under the existing low hedge.
        path = []
        for i in range(6):
            x = a + (i + 0.5) * (b - a) / 6
            top = deck.height(x, -1.588) + 0.237
            path.append((x, -1.555, top))
            stone.box(
                x, -1.58, top - 0.235, (b - a) / 6 - 0.007, 1.696, 0.454, '867d70'
            )
            stone.box(
                x, -1.58, top - 0.022, (b - a) / 6 - 0.003, 1.771, 0.067, 'c2b7a4'
            )
            stone.box(
                x, -1.58, top + 0.018, (b - a) / 6 - 0.061, 1.585, 0.035, '61573f'
            )
        hedge(plants, path, 1.462, 0.541, lime=True, flowers=True)
    for a, b in [(1.05, 8.437), (19.471, 24.202), (30.531, 41.431)]:
        vs = stations(a, b, 1.157)
        path = []
        for p, q in zip(vs, vs[1:]):
            y = (p + q) / 2
            top = deck.height(-1.382, y) + 0.58
            stone.box(-1.186, y, top - 0.617, 1.871, q - p - 0.007, 1.189, '827b71')
            stone.box(-1.186, y, top - 0.069, 1.938, q - p - 0.007, 0.142, 'bcb5a4')
            for h in [-0.198, -0.405]:
                stone.box(-2.123, y, top + h, 0.014, q - p - 0.029, 0.012, '635c55')
            path.append((-1.132, y, top))
        hedge(plants, path, 1.734, 0.699)
    return roots


def forecourt(frame, deck, stone, cars):
    contacts = []
    for u, v, heading, finish, hatch in [
        (24.05, -5.62, 0.057, 'pearl', True),
        (30.32, -5.834, -0.041, 'silver', False),
    ]:
        parked_car(cars, contacts, deck.height, u, v, heading, finish, hatch=hatch)
    seats = [
        [[round(c, 5) for c in (*frame.xy(u, v), z)] for u, v, z in seat]
        for seat in contacts
    ]
    cycles = []
    rng = random.Random(759170267)

    def row(u, v, angle, n, step):
        for i in range(n):
            x = u + math.sin(angle) * i * step + rng.uniform(-0.049, 0.043)
            y = v + math.cos(angle) * i * step + rng.uniform(-0.069, 0.064)
            a = angle + rng.choice([0, math.pi]) + rng.uniform(-0.163, 0.114)
            cycles.append(deck.parking(frame, x, y, a, rng.randrange(5)))

    row(-0.142, -4.185, math.pi / 2, 8, 0.936)
    row(0.72, -9.188, math.pi / 2, 7, 0.914)
    row(8.958, -7.431, 0.037, 2, 1.013)
    row(35.93, -10.532, 0, 10, 0.957)
    row(-3.29, 33.104, 0.024, 4, 1.01)
    row(-3.284, 19.928, 0, 2, 1.004)
    for a, b in [(19.528, 22.001), (32.546, 38.348)]:
        deck.stripe(stone, (-4.355, a), (-4.355, b), 0.06, 'cfc8b0')
        for v in [a, b]:
            deck.stripe(stone, (-4.36, v), (-2.225, v), 0.058, 'cfc8b0')
    # Narrow inset drainage grate. The two beds, ramp mouth and entire
    # pedestrian axis stay clear of both the cycle racks and the cars.
    for x in (11.796, 20.547):
        v = -5.126
        for a, b in [(-0.26, -0.028), (0.028, 0.26)]:
            deck.stripe(stone, (x + a, v), (x + b, v), 0.457, '68635e')
        for i in range(8):
            y = v + (i - 3.5) * 0.052
            deck.stripe(stone, (x - 0.244, y), (x + 0.244, y), 0.023, '383931', 0.022)
    return cycles, seats


def cycle_shelter(m, lights, deck):
    # Blue-grey monopitch roof on the south edge of the western car
    # park. Run it parallel to the fall of the pavers.
    def eave(u, v):
        return deck.height(36, v) + 2.554 + (u - 36) * 0.069

    xs = (34.283, 37.466)
    ys = stations(-11.49, -0.708, 2.787)
    for x in xs:
        for v in ys:
            low, top = deck.height(x, v), eave(x, v)
            m.box(x, v, (low + top) / 2, 0.079, 0.078, top - low, '475157')
            m.box(x, v, low + 0.077, 0.219, 0.213, 0.199, 'a5a293')
            y = v + (0.436 if v < -4 else -0.436)
            m.line((x, v, top - 0.631), (x, y, eave(x, y) - 0.043), 0.033, '5f6e70')
        for a, b in zip(ys, ys[1:]):
            for h in [0.057, 0.204]:
                m.line((x, a, eave(x, a) - h), (x, b, eave(x, b) - h), 0.046, '46565e')
    for v in ys:
        m.line(
            (xs[0], v, eave(xs[0], v) - 0.081),
            (xs[1], v, eave(xs[1], v) - 0.081),
            0.056,
            '485356',
        )
    for x in stations(34.024, 37.578, 0.344):
        v0, v1 = -11.705, -0.483
        for a, b in zip([v0, *ys], [*ys, v1]):
            m.line(
                (x, a, eave(x, a) + 0.012), (x, b, eave(x, b) + 0.012), 0.023, '657f87'
            )
    for a, b in zip(ys, ys[1:]):
        for height in [0.39, 1.646]:
            m.line(
                (37.474, a, deck.height(37.474, a) + height),
                (37.474, b, deck.height(37.474, b) + height),
                0.031,
                '474c49',
            )
        for i in range(16):
            v = a + (i + 0.5) * (b - a) / 16
            low = deck.height(37.474, v)
            m.box(37.474, v, low + 1.012, 0.026, 0.027, 1.258, '434a49')
        mid = (a + b) / 2
        lights.box(
            35.863, mid, eave(35.863, mid) - 0.143, 0.824, 0.093, 0.054, 'f0ecdf'
        )
    panel(
        m,
        m,
        [34.024, 37.578],
        [-11.705, *ys, -0.483],
        lambda u, v: (u, v, eave(u, v)),
        lambda *_: '55778a',
        depth=0.086,
    )
