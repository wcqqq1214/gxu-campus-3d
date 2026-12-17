"""Tree-lined lane between Teaching Three, the low association offices and Two.

The SE panorama shows cycle parking parallel to the gallery, with a wide
footpath between the bicycles and the doors. Palms stand at the SW end.
Keep both stepped thresholds, the existing trees and the through road clear.
"""

import math

from bicycle_parking import edge
from court_garden import hedge, seed
from court_surfaces import Deck, Frame, grid, lit_surface, skirt, stations, tree_square
from geometry import Mesh
from second_lane import CONCRETE

FRAME = Frame(0, 0, 0)
FRONT = -701.407
BAY = -706.584


def concrete(x, y):
    return CONCRETE[(round(x * 3.19) + round(y * 5.71)) % len(CONCRETE)]


def flagstone(x, y):
    return ('c3b7a7', 'bab19e', 'c3baaa', 'c0b7a8', 'bfb6a5')[
        (round(x * 4.91) + round(y * 3.29)) % 5
    ]


def patch(pad, trim, xs, ys, level, tone=concrete):
    grid(pad, xs, ys, level, tone)
    outline = (
        [(x, ys[0]) for x in xs]
        + [(xs[-1], y) for y in ys[1:]]
        + [(x, ys[-1]) for x in xs[-2::-1]]
        + [(xs[0], y) for y in ys[-2::-1]]
    )
    skirt(trim, [(x, y, level(x, y)) for x, y in outline], 0.73, '938e82')


def link(pad, trim, road, ground, x0, x1, y, top):
    """Follow the real, slightly oblique edge of the lane."""
    xs = stations(x0, x1, 0.57)
    strips = []
    for x in xs:
        low, h = edge(road, x, -714, 1)
        low -= 0.029
        strips.append(
            [
                (
                    x,
                    low + (y - low) * i / 11,
                    max(
                        h + (top(x, y) - h) * i / 11,
                        ground(x, low + (y - low) * i / 11) + 0.038,
                    ),
                )
                for i in range(12)
            ]
        )
    for lhs, rhs in zip(strips, strips[1:]):
        for j in range(11):
            a, b, c, d = lhs[j], rhs[j], rhs[j + 1], lhs[j + 1]
            tone = flagstone(*a[:2])
            pad.face([a, b, c], tone)
            pad.face([a, c, d], tone)
    skirt(
        trim,
        [s[0] for s in strips]
        + strips[-1][1:]
        + [s[-1] for s in strips[-2::-1]]
        + strips[0][-2::-1],
        0.46,
    )
    for row in (strips[0], strips[-1]):
        sign = 1 if row is strips[0] else -1
        for a, b in zip(row, row[1:]):
            x, v, h = a
            _, w, k = b
            trim.face(
                [
                    (x, v, h + 0.013),
                    (x + sign * 0.09, v, h + 0.013),
                    (x + sign * 0.09, w, k + 0.013),
                    (x, w, k + 0.013),
                ][::sign],
                '9c9584',
            )


def gallery_walk(scene, datum, ground, trim, leaves):
    road = scene.objects['roads']
    paving = Mesh()
    rng = seed(-74.1, -706)

    def level(x, y):
        t = (FRONT - y) / (FRONT - BAY)
        return max(
            datum + 0.014 - t * (0.083 + 0.045 * min(1, max(0, (x + 74) / 12))),
            ground(x, y) + 0.052,
        )

    west, east = -90.024, -39.962
    xs = stations(west, east, 1.082)
    ys = stations(BAY, FRONT, 0.640)
    patch(paving, trim, xs, ys, level)
    # Soft shadows and wheel positions are sampled against this surface,
    # before the return paths or the little concrete kerbs are attached.
    deck = Deck(paving)
    for y in (-706.449, -704.186, -704.019, -701.681):
        deck.stripe(trim, (west + 0.095, y), (east - 0.095, y), 0.036, 'a39c8d')
    for x in xs[1:-1:3]:
        deck.stripe(trim, (x, BAY + 0.204), (x, FRONT - 0.204), 0.023, 'a89f92')
    cycles = []
    for x0, count in [
        (-84.947, 7),
        (-76.525, 6),
        (-69.043, 6),
        (-62.494, 5),
        (-52.838, 11),
    ]:
        pitch = 1.015
        x1 = x0 + pitch * count
        for y in (-706.305, -704.349):
            deck.stripe(trim, (x0, y), (x1, y), 0.053, 'd6d5bf')
        for i in range(count + 1):
            x = x0 + i * pitch
            for v, d in [(-706.237, 1), (-704.415, -1)]:
                deck.stripe(trim, (x, v), (x, v + d * 0.396), 0.042, 'dad6c3')
            if i == count or rng.random() < 0.195:
                continue
            yaw = math.pi / 2 + rng.uniform(-0.164, 0.164)
            if rng.random() < 0.28:
                yaw += math.pi
            cycles.append(
                deck.parking(
                    FRAME,
                    x + 0.515 + rng.uniform(-0.061, 0.061),
                    -705.343 + rng.uniform(-0.093, 0.093),
                    yaw,
                    rng.choice((0, 1, 1, 2, 3, 4)),
                )
            )
    # Breaks in the cycle racks line up with the wider paved paths.
    for a, b in [(-89.58, -85.87), (-56.45, -53.66), (-41.937, -40.004)]:
        link(paving, trim, road, ground, a, b, BAY, level)
    # The last tree at (-38,-704) sits between the two paths. Flare the
    # connection to the red walk north of its drip line.
    walk = scene.objects['site-west-walk-grid-2-2']

    def return_level(x, y):
        t = (x - east) / (-35.473 - east)
        return level(east, y) * (1 - t) + (lit_surface(walk, -35.47, y) + 0.024) * t

    patch(
        paving,
        trim,
        stations(east, -35.473, 0.57),
        stations(-702.979, -701.076, 0.457),
        return_level,
        flagstone,
    )
    # Hedge backs facing the classroom doors, open gaps for the trees and
    # the existing single-arm street lights beside the traffic lane.
    for a, b in [
        (-85.26, -78.03),
        (-77.15, -71.18),
        (-70.38, -63.92),
        (-62.81, -57.32),
        (-50.46, -42.21),
    ]:
        hedge(
            leaves,
            [(x, -706.963, ground(x, -706.963) - 0.041) for x in stations(a, b, 0.66)],
            0.674,
            0.553,
            lime=(a < -80 or a > -55),
        )
    yield (
        'three-bikes',
        '南廊 · 非机动车停放带与树下人行道',
        paving,
        'roads',
        {'GXU_Parking': {'cycles': cycles, 'island': []}},
    )


def west_lane(scene, datum, ground, paving, trim, leaves):
    road = scene.objects['roads']
    from rongjiang_courts import apron_height

    west, east = -128.58, -105.575
    throat, step = -709.23, -706.754

    def level(x, y):
        h = datum - 0.094 + 0.029 * (y - step)
        # The west court is lower than the first classroom. Roll the return
        # into it, leaving the three steps at the end of the teaching wing.
        f = min(1, max(0, (x - west) / 5.71))
        h = f * h + (1 - f) * (apron_height(road, ground, west, y) + 0.017)
        return max(h, ground(x, y) + 0.064)

    walk = Mesh()
    xs = stations(west, east, 0.799)
    ys = stations(throat, step, 0.496)
    patch(walk, trim, xs, ys, level)
    deck = Deck(walk)
    for y in (throat + 0.102, step - 0.18):
        deck.stripe(trim, (west + 0.044, y), (east - 0.045, y), 0.047, '9b9589')
    for x in xs[1:-1:2]:
        deck.stripe(trim, (x, throat + 0.154), (x, step - 0.233), 0.026, 'a9a397')
    # Four palms stand out from the broadleaf row. All are placed in
    # discrete wells, keeping the south-west entrance and the lane open.
    seats = []
    for x, h in [
        (-124.86, 11.29),
        (-120.91, 13.28),
        (-112.66, 10.95),
        (-108.47, 12.72),
    ]:
        y = -708.582
        z = tree_square(trim, x, y, deck.height(x, y) + 0.134, 1.237, 0.48)
        seats.append(FRAME.tree(x, y, h, 2, z))
    paving.extend(walk)
    for a, b in ((-128.58, -125.93), (-115.73, -113.654), (-107.35, -105.575)):
        link(paving, trim, road, ground, a, b, throat, level)
    # Retain the existing small green verge beneath the avenue trees.
    for x0, x1 in [(-124.337, -118.511), (-112.848, -108.829)]:
        hedge(
            leaves,
            [
                (x, -709.683, ground(x, -709.683) - 0.057)
                for x in stations(x0, x1, 0.487)
            ],
            0.624,
            0.49,
        )
    # A short paved strip connects the projecting gallery to the road.
    for x in stations(-105.298, -90.299, 2.24):
        h = lit_surface(road, x, -712.11)
        if not math.isfinite(h):
            raise ValueError(('Missing lane', x))

    def toe(x, y):
        return max(
            ground(x, y) + 0.064, min(datum + 0.033, datum - 0.019 + (y + 711) * 0.029)
        )

    link(paving, trim, road, ground, -105.298, -90.299, -710.676, toe)
    return seats


def south_lane(scene, datum, ground, paving, leaves):
    trim = Mesh()
    yield from gallery_walk(scene, datum, ground, trim, leaves)
    palms = west_lane(scene, datum, ground, paving, trim, leaves)
    yield (
        'three-south',
        '南廊 · 棕榈树池、道牙和停车位标线',
        trim,
        'roads',
        {'GXU_CourtTrees': palms},
    )
