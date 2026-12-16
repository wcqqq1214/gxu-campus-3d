"""Turn the two open ends of Huixue's raised east landing into the garden.

The wide pale central axis, low yellow-green and dark red planting and row
of shade trees are visible in the modern lawn photograph. Side connections
and the plan dimensions of the two beds are proportional reconstructions.
"""

import math
from functools import cache

from court_garden import cycad, hedge, shrub
from court_surfaces import grid, skirt, stations
from entrance_paving import Approach
from geometry import Mesh


def wrap(scene, ground, x, mid, h, z):
    # The original 4 m-wide strip beneath the steps has a fixed elevation
    # of z + 70 mm. Continue its ends to the north court and south sidewalk.
    top = z + 0.07
    end = mid + h + 3.5
    left = x + 3.3
    right = x + 15
    low = mid - h - 3.5
    p = Mesh()

    def finish(a, b):
        if min(right - a, a - left, abs(abs(b - mid) - (h + 0.5))) < 0.261:
            return '998f7f'
        return ('c6beb0', 'beb7aa', 'c4bcae', 'cec5b6', 'c5beb3')[
            int(71 * a + 35 * b) % 5
        ]

    xs = [*stations(left, x + 11, 0.713), *stations(x + 11, right, 0.68)[1:]]
    ys = stations(end - 3, end, 0.601)

    @cache
    def level(a, b):
        return max(ground(a, b) + 0.044, top + 0.135 * (right - a) / (right - left))

    grid(p, xs, ys, level, finish)
    skirt(p, [(a, ys[0], level(a, ys[0])) for a in xs if a <= x + 11 + 0.001])
    skirt(p, [(right, b, level(right, b)) for b in ys])
    # Turn the corner and butt to the same granite as the north promenade.
    join = x + 6.38
    a = Approach(left, end, math.pi, scene.objects['site-mainwalk--1--1'], 7, 16)
    run, walk = a.kerb(0.0)

    @cache
    def towards(u, v):
        edge = max(
            z + 0.205 + (walk + 0.012 - z - 0.205) * (v - end) / run,
            ground(left, v) + 0.051,
        )
        t = (u - left) / (join - left)
        return max(
            (1 - t) * edge + t * (level(join, end) - (v - end) * 0.051),
            ground(u, v) + 0.044,
        )

    nx = stations(left, join, 0.633)
    ny = stations(end, end + 2.962, 0.617)
    grid(p, nx, ny, towards, finish)
    skirt(p, [(u, ny[-1], towards(u, ny[-1])) for u in reversed(nx)])
    skirt(
        p,
        [(u, end, level(u, end)) for u in reversed(xs) if u > join]
        + [(join, b, towards(join, b)) for b in ny],
    )
    # On the southern corner only the original four metre landing returns.
    # The last bay leads east, to the lawn road.
    court = Approach(
        right, low, math.pi * 0.5, scene.objects['site-mainwalk--1--2'], 16, 21
    )

    def point(u, t):
        length, road = court.kerb(u)
        xy = court.xy(u, t * length)
        return *xy, max(ground(*xy) + 0.036, top + t * (road + 0.015 - top))

    xs = stations(x + 11, right, 0.68)
    ys = stations(low, low + 3, 0.601)

    def fixed(*_):
        return top

    grid(p, xs, ys, fixed, finish)
    skirt(p, [(xs[0], v, top) for v in reversed(ys)] + [(u, low, top) for u in xs[1:]])
    for i in range(5):
        for j in range(25):
            edges = ([0] if i == 0 else [2] if i == 4 else []) + (
                [1] if j == 24 else []
            )
            tint = (
                '9c9486'
                if i in (0, 4) or j == 24
                else ('c5bfaf', 'c6c1b4', 'c1b7a9', 'c4bfb2')[(i + 3 * j) % 4]
            )
            court.tile(
                i * 0.6, (i + 1) * 0.6, j / 25, (j + 1) / 25, point, tint, edges, 0.64
            )
    p.extend(court.m)
    return p


def gardens(scene, ground, x, mid, half, z, saucer, trim, light):
    yield (
        'east-returns',
        '东阶两端转角及草坪路出口',
        wrap(scene, ground, x, mid, half, z),
        'roads',
    )
    plants = Mesh()
    for sign in (-1, 1):

        def here(u, v):
            a, b = x + u, mid + v * sign
            return a, b, ground(a, b)

        # Stone base courses close the gap under the sidewalk in the two
        # deeper dips in the terrain. Leave the original nose fully visible.
        for u in (11.057, 14.943):
            for i in range(15):
                run = (half + 0.5 - 16.49) / 15
                v = 16.49 + (i + 0.5) * run
                a, b, soil = here(u, v)
                h = z - 0.046 - soil
                if h < -0.061:
                    continue
                trim.box(
                    a,
                    b,
                    z - 0.046 - (h + 0.145) * 0.5,
                    0.156,
                    run - 0.014,
                    h + 0.145,
                    'a59d8d',
                )
        # Double ribbons divided at mid-bay. The two interior trunk centres
        # remain free, and the clipped shrubs never cover the vent windows.
        for u, start, end, tint in [
            (15.61, 20.106, 38.63, False),
            (16.39, 20.51, 38.14, True),
            (4.4, 22.35, 38.57, True),
            (5.3, 22.09, 38.73, False),
        ]:
            path = [here(u, v) for v in stations(start, end, 0.67)]
            hedge(
                plants,
                path,
                0.83,
                0.703 if tint else 0.563,
                burgundy=tint,
                lime=not tint,
            )
        for run in (23.3, 28.35, 33.53, 37.38):
            a, b, t = here(9.143, run)
            shrub(plants, a, b, t - 0.051, 0.944, 1.423)
            cycad(plants, *here(9.151, run - 1.796), 0.831)
        # A low bed faces the lawn. Keep the red sidewalk accessible along
        # the whole court, with planting behind the promenade streetlights.
        u = 31.773 if sign < 0 else 30.524
        for begin, finish, red in [
            (21.64, 26.818, False),
            (26.889, 32.69, True),
            (32.767, 37.731, False),
        ]:
            hedge(
                plants,
                [here(u, v) for v in stations(begin, finish, 0.412)],
                1.079,
                0.488,
                burgundy=red,
                lime=not red,
            )
        saucer(trim, light, *here(20.85, 35.146))
    yield 'east-topiary', '东阶红叶与金叶绿篱', plants, 'vegetation'
