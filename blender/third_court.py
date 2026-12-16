"""Approaches to the Third Teaching Building, between Huicui and Nanning Hall.

The northeast view shows a corner hedge, stone bollards, the exposed
switchback and a shaded row of cars. The two footpaths at that stair differ
by 33 cm. Fill the gap without cutting back either side of the stair.
"""

import math

from campus_parking import parked_car
from court_garden import hedge, traffic_cone
from court_surfaces import Deck, grid, lit_surface, skirt, stations, tree_square
from geometry import Mesh
from second_lane import CONCRETE, stone_ball
from teaching_footprints import THIRD
from third_frontage import frontage
from third_lane import south_lane


def stone(x, y):
    return CONCRETE[(round(4.6 * x) + round(3.4 * y) * 13) % len(CONCRETE)]


def apron(paving, trim, xs, ys, top):
    grid(paving, xs, ys, top, stone)
    edge = (
        [(x, ys[0]) for x in xs]
        + [(xs[-1], y) for y in ys[1:]]
        + [(x, ys[-1]) for x in xs[-2::-1]]
        + [(xs[0], y) for y in ys[-2::-1]]
    )
    skirt(trim, [(x, y, top(x, y)) for x, y in edge], 0.71, '938f82')


def east_return(scene, datum, paving, trim, plants):
    foot = scene.objects['site-west-walk-grid-2-2']
    road = scene.objects['roads']

    def level(x, y):
        # Project the two kerb ends through the stair recess. The raised
        # northeast corner is retained by the narrow planted strip.
        outside = lit_surface(road, -31.34, y)
        join = max(min(y, -691.13), -696.11)
        south = lit_surface(foot, -34, -696.11)
        north = lit_surface(foot, -34, -691.13)
        line = south + (north - south) * (join + 696.11) / 4.98
        walk = max(
            line if -696.11 <= y <= -691.13 else -math.inf, lit_surface(foot, -34, y)
        )
        if not math.isfinite(walk + outside):
            raise ValueError(('Missing stair kerb', x, y))
        # Blend back to the existing gallery in the opening south of the
        # lower flight. No grade change to the first tread or the canopy.
        side = -35.62 if y > -688.9 or y < -699 else -34.44
        if x < side:
            landing = datum + 0.159
            return landing + (walk + 0.056 - landing) * (x + 37.81) / (side + 37.81)
        t = max(0, (x + 32.4) / 1.04)
        return (walk + 0.056) * (1 - t) + (outside + 0.041) * t

    xs = [
        -37.81,
        -37.19,
        -36.56,
        -36.1,
        -35.62,
        -35.03,
        -34.44,
        -33.74,
        -33.04,
        -32.40,
        -31.87,
        -31.36,
    ]
    ys = stations(-701.065, -686.145, 0.548)
    apron(paving, trim, xs, ys, level)
    deck = Deck(paving)
    for x in (-37.34, -35.87, -34.42, -32.39):
        deck.stripe(trim, (x, -700.944), (x, -686.228), 0.021, '908c80')
    for y in (-699.6, -697.06, -695.97, -693.64, -691.26, -688.76, -686.38):
        deck.stripe(trim, (-37.705, y), (-31.426, y), 0.023, '8c8778')
    # A slot drain beside the carriageway with paired rails.
    for u in (-31.91, -31.702):
        deck.stripe(trim, (u, -700.974), (u, -686.23), 0.041, '999b90')
    deck.stripe(trim, (-31.806, -700.974), (-31.806, -686.23), 0.168, '5f6560')
    for y in stations(-700.89, -686.29, 0.125):
        h = deck.height(-31.806, y)
        trim.box(-31.806, y, h + 0.025, 0.172, 0.046, 0.018, '858985')
    path = [
        (-36.46, y, deck.height(-36.46, y) - 0.021)
        for y in stations(-690.41, -686.79, 0.35)
    ]
    hedge(plants, path, 1.54, 0.606, lime=True)
    for y in stations(-690.6, -686.6, 0.51):
        trim.box(
            -35.635, y, deck.height(-35.635, y) + 0.016, 0.126, 0.487, 0.126, 'bcb4a4'
        )
    # The spheres cross the small concrete side lane, leaving a wider
    # pedestrian gap. A return at each end keeps the main road clear.
    for x, y in [
        (-36.09, y) for y in (-676.64, -675.765, -674.88, -673.31, -672.43)
    ] + [(-37.15, -672.53), (-37.15, -676.628)]:
        h = lit_surface(road, x, y, {'road'})
        if not math.isfinite(h):
            raise ValueError(('Outside concrete lane', x, y))
        stone_ball(trim, x, y, h)


def north_court(scene, paving, trim, plants, ground):
    road = scene.objects['roads']
    trees = []
    cars = Mesh()
    wheels = []
    parking = Mesh()

    def grade(x, y):
        top = lit_surface(road, x, -676.84, {'road'})
        if not math.isfinite(top):
            raise ValueError(('Missing lane', x))
        turn = max(0, (x + 40.56) / 5.06)
        return top + 0.012 + 0.068 * turn + (y + 676.947) * (0.061 - 0.034 * turn)

    xs = stations(-81.675, -40.56, 1.651) + stations(-40.56, -35.5, 1.02)[1:]
    ys = stations(-683.84, -676.947, 1.745)
    apron(parking, trim, xs, ys, grade)
    deck = Deck(parking)
    for x in xs[1:-1:2]:
        deck.stripe(trim, (x, -683.802), (x, -677.015), 0.019, 'a39e8f')
    for y in ys[1:-1]:
        deck.stripe(trim, (-81.62, y), (-35.56, y), 0.019, 'a6a292')
    # Existing crown centres remain on the same axis alongside the road.
    for x, y, h, k in [
        (-39, -682, 10.1, 1),
        (-54, -679, 10.8, 0),
        (-70, -679, 12.1, 0),
        (-61.3, -682.88, 8.82, 1),
        (-77.94, -682.72, 9.7, 1),
    ]:
        seat = tree_square(trim, x, y, deck.height(x, y) + 0.125, 1.575, 0.69)
        trees.append([x, y, h, k, round(seat, 5)])
    for j, (x, angle, finish) in enumerate(
        [
            (-43.57, -0.035, 'ink'),
            (-46.692, 0.021, 'silver'),
            (-57.22, math.pi + 0.048, 'pearl'),
            (-73.453, 0.019, 'ink'),
        ]
    ):
        parked_car(cars, wheels, deck.height, x, -680.805, angle, finish, hatch=j == 1)
        for s in (-1, 1):
            u = x + s * 1.39
            deck.stripe(trim, (u, -683.424), (u, -678.64), 0.054, 'ded9c7')
            trim.box(
                x + 0.737 * s,
                -683.061,
                deck.height(x + 0.737 * s, -683.061) + 0.063,
                0.544,
                0.154,
                0.15,
                '838275',
            )
    # The low hedge wraps around the corner tree, leaving the lane open.
    for a, b, lime in [
        (-81.29, -72.25, False),
        (-68.2, -57.56, False),
        (-53.92, -42.217, True),
        (-41.86, -36.41, True),
    ]:
        row = [(x, -684.56, ground(x, -684.56) - 0.018) for x in stations(a, b, 0.584)]
        hedge(plants, row, 1.196, 0.654, lime=lime)
    for x in (-36.17, -37.167):
        path = [
            (x, y, deck.height(x, y) - 0.017) for y in stations(-683.41, -679.29, 0.43)
        ]
        hedge(plants, path, 1.12, 0.451, lime=x > -37)
    for y in stations(-683.466, -679.258, 0.523):
        trim.box(
            -35.576, y, deck.height(-35.576, y) + 0.026, 0.108, 0.512, 0.135, 'c1bcaa'
        )
    paving.extend(parking)
    yield 'three-cars', '北窗 · 林下停车带', cars, 'roads', {'GXU_CarSeats': wheels}
    yield (
        'three-apron',
        '两端 · 石球、树池及排水篦',
        trim,
        'roads',
        {'GXU_CourtTrees': trees},
    )


def west_entry(scene, paving, trim, plants, ground):
    from rongjiang_courts import apron_height

    road = scene.objects['roads']

    def top(x, y):
        return apron_height(road, ground, x, y) + 0.016

    xs = stations(-129.51, -127.512, 0.51)
    ys = stations(-706.756, -693.376, 0.59)
    apron(paving, trim, xs, ys, top)
    apron(
        paving,
        trim,
        stations(-129.51, -124.17, 0.54),
        stations(ys[-1], -690.024, 0.62),
        top,
    )
    deck = Deck(paving)
    for y in (-705.73, -704.09, -701.59, -698.26, -696.11, -693.558, -692.698, -690.89):
        deck.stripe(trim, (-129.45, y), (-127.59, y), 0.018, '9c998b')
    traffic_cone(trim, -129.91, -696.315, apron_height(road, ground, -129.91, -696.315))
    row = [
        (x, -692.156, ground(x, -692.156) - 0.021)
        for x in stations(-123.72, -115.2, 0.586)
    ]
    hedge(plants, row, 1.026, 0.553)


def third(scene, b, ground):
    from campus_fitments import read

    datum = next(
        t['datum']
        for t in read('foundations')['foundations']
        if t['buildingId'] == THIRD
    )
    paving, trim, plants = Mesh(), Mesh(), Mesh()
    yield from frontage(b, datum)
    east_return(scene, datum, paving, trim, plants)
    west_entry(scene, paving, trim, plants, ground)
    yield from north_court(scene, paving, trim, plants, ground)
    yield from south_lane(scene, datum, ground, paving, plants)
    yield 'three-walk', '东阶、南廊和西梯 · 人行道接坡', paving, 'roads', {}
    yield 'three-hedge', '北窗、南廊及东梯 · 转角绿篱', plants, 'vegetation', {}
