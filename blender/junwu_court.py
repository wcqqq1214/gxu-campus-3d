"""Join the continuous stepped gallery and tiled wing of Junwu to both roads."""

import math

from court_garden import seed
from court_surfaces import Deck, Frame, lit_surface, panel, stations
from entrance_paving import Approach
from geometry import Mesh
from junwu_academy import (
    CORNER,
    DOOR,
    DOOR_PLANE,
    FACE,
    FLOOR,
    JOINT,
    LOWER,
    RECESS,
    WALL,
    WEST,
)
from junwu_front import fixtures
from third_lane import flagstone, patch

END = -193.395
VERGE = 'paving-campus-verge-m1-m3'


def walks(scene, ground, pad, trim, z):
    curb = Approach(0, -974, math.pi, scene.objects['roads'], 0, 15)
    side = Approach(-201, 0, math.pi / 2, scene.objects['roads'], 1.22, 17)

    def start(x):
        d, h = curb.kerb(-x)
        return d - 974, h + 0.016

    def stone(i, j, a, b):
        return flagstone(*a[:2])

    def datum(x, n):
        return max(ground(x, n), lit_surface(scene.objects[VERGE], x, n)) + 0.031

    # Use a constant tread depth, independent of the slight kerb skew.
    top = z + FLOOR
    line = FACE + 0.38
    low = z + 0.42

    def fore(x, v):
        end, h = start(x)
        y = line + (end - line) * v
        return x, y, low + (h - low) * v

    panel(pad, trim, stations(WEST, JOINT, 0.546), stations(0, 1, 0.249), fore, stone)
    for j in range(3):
        n = line + 0.315 * j
        rise = top - (top - low) * j / 3
        for i, (a, b) in enumerate(zip((xs := stations(WEST, JOINT, 0.85)), xs[1:])):
            m = (a + b) / 2
            trim.box(
                m,
                n + 0.157,
                rise - 0.231,
                b - a,
                0.316,
                0.462,
                ('c2b8a4', 'cbc2af', 'c9bfac')[i % 3],
            )
            trim.box(m, n + 0.302, rise - 0.014, b - a, 0.058, 0.032, 'd7d0bd')
            trim.box(m, n + 0.313, rise - 0.051, b - a, 0.014, 0.025, '837d71')

    # The first tread overlaps the top of the plinth and two risers
    # descend to the third riser at the walk.
    def at_wall(x):
        return max(
            datum(x, WALL),
            z + LOWER - 0.019 + max(0, CORNER - x) * 0.006 - max(0, x + 201) * 0.048,
        )

    def run(x, v):
        n, h = start(x)
        y = WALL + (n - WALL) * v
        return x, y, max(datum(x, y), at_wall(x) * (1 - v) + h * v)

    xs = stations(JOINT, CORNER, 0.536)[:-1] + stations(CORNER, END, 0.513)
    panel(pad, trim, xs, stations(0, 1, 0.156), run, stone)

    def apron(x, n):
        return max(datum(x, n), at_wall(x))

    patch(
        pad,
        trim,
        stations(CORNER, END, 0.513),
        stations(RECESS, WALL, 0.491),
        apron,
        flagstone,
    )
    level = z + LOWER - 0.003
    trim.box(
        (CORNER + DOOR_PLANE) / 2,
        DOOR,
        level - 0.197,
        CORNER - DOOR_PLANE,
        1.696,
        0.394,
        'b8ab95',
    )
    trim.box(CORNER + 0.083, DOOR, level - 0.117, 0.184, 1.849, 0.234, 'c6bea7')

    def bend(u, n):
        # The service drive turns southwest at the lower corner.
        d, h = side.kerb(min(n, -964.63))
        x = END + (-201 + d - END) * u
        p = (
            apron(END, n)
            if n < WALL
            else run(END, (n - WALL) / (start(END)[0] - WALL))[2]
        )
        south = max(0.0, min(1.0, (RECESS - n) / 7.5))
        p = p * (1 - south) + max(datum(END, n), h + 0.031) * south
        return x, n, max(datum(x, n), p * (1 - u) + (h + 0.013) * u)

    panel(
        pad, trim, stations(0, 1, 0.1), stations(-979.214, -964.57, 0.31), bend, stone
    )
    # A thin scored joint at each flag change, stopping before the road.
    deck = Deck(pad)
    for x in (
        -241.342,
        -237.246,
        -233.15,
        -229.054,
        -224.958,
        -220.862,
        -216.766,
        -212.67,
        -208.574,
        -205.692,
        -201.921,
        -197.556,
        -194.436,
    ):
        deck.stripe(
            trim,
            (x, RECESS + 0.047 if x > CORNER else WALL + 0.037),
            (x, start(x)[0] - 0.032),
            0.018,
            '918572',
            0.009,
        )
    return deck


def junwu(scene, b, ground):
    assert b['id'] == 'way/759079682'
    z = b['elevation']
    pad, trim = Mesh(), Mesh()
    deck = walks(scene, ground, pad, trim, z)
    elements, lights = fixtures(z)
    rng = seed(DOOR, RECESS)
    frame = Frame(0, 0, 0)
    bikes = []
    for x, n, yaw, kind in [
        (-204.783, -968.71, 2.981, 1),
        (-204.821, -967.817, 3.089, 0),
        (-204.744, -966.969, 3.103, 2),
        (-198.91, -970.31, -1.295, 4),
        (-197.971, -970.375, -1.414, 1),
        (-197.145, -970.223, -1.211, 3),
        (-195.957, -970.289, -1.365, 0),
    ]:
        bikes.append(deck.parking(frame, x, n + rng.uniform(-0.031, 0.028), yaw, kind))
    yield (
        'junwu-walk',
        '君武学堂 · 北廊外沿及东门转弯',
        pad,
        'roads',
        {'GXU_Parking': {'cycles': bikes, 'island': []}},
    )
    yield 'junwu-steps', '君武学堂 · 三级台阶与分缝', trim, 'roads', {}
    yield (
        'junwu-gallery',
        '君武学堂 · 竖匾、砖柱、瓦垄及窗栅',
        elements,
        'buildings',
        {},
    )
    yield 'junwu-lights', '君武学堂 · 柱间廊灯及雨篷灯', lights, 'buildings', {}
