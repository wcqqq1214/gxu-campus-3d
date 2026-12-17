"""Fittings on the lakeside walk, in world coordinates."""

import math

from college_monuments import bamboo
from court_surfaces import Deck, lit_surface, open_tree_wells, stations, tree_square
from geometry import Mesh
from rongjiang_clearance import centre


def crossing(road, trim):
    # A faded crossing in front of the lawn. Each corner follows the
    # crowned lane rather than sharing one horizontal decal plane.
    for k in range(-4, 5):

        def at(d, y):
            x = centre(y) + 0.773 * k + d
            h = lit_surface(road, x, y)
            if not math.isfinite(h):
                raise ValueError(('North crossing', x, y))
            return x, y, h + 0.016

        rows = stations(-600.94, -596.23, 0.436)
        for a, b in zip(rows, rows[1:]):
            trim.face(
                [at(-0.181, a), at(0.181, a), at(0.181, b), at(-0.181, b)],
                'dcd8c9' if k % 3 else 'd4d0c1',
            )


def screen(road, trim, n, side):
    x = centre(n) + side * 3.461
    z = lit_surface(road, x, n)
    # Follow the longitudinal grade even at the north fall.
    dy = lit_surface(road, x, n + 0.36) - lit_surface(road, x, n - 0.36)

    def at(u, v, h):
        return x + u, n + v, z + v * dy / 0.72 + h

    def quad(w, a, b, h, tint):
        trim.face([at(-w, a, h), at(w, a, h), at(w, b, h), at(-w, b, h)], tint)

    quad(0.215, -0.371, 0.371, 0.012, '655f53')
    quad(0.184, -0.33, 0.33, 0.018, '302e2b')
    for i in range(12):
        v = -0.32 + 0.0554 * i
        quad(0.186, v, v + 0.031, 0.022, '575954')


def bench(trim, deck, n):
    x = centre(n) - 6.41
    z = deck.height(x, n)
    for k in (-1, 1):
        trim.box(x, n + k * 1.035, z + 0.033, 0.654, 0.338, 0.972, 'bcb7aa')
        trim.box(x, n + k * 1.035, z + 0.523, 0.669, 0.348, 0.054, 'd5d2c7')
        trim.box(x, n + k * 0.83, z + 0.327, 0.423, 0.083, 0.092, '50473f')
    for k, color in enumerate(['894f34', '955235', '985536', '83482e', '985536']):
        u = x + (k - 2) * 0.094
        trim.box(u, n, z + 0.404, 0.084, 1.756, 0.068, color)
        for j in (-1, 1):
            trim.cylinder(u, n + j * 0.826, z + 0.438, 0.0098, 0.004, '5a4d40', 6)


def fittings(road, section, flags, concrete, trim, turf):
    """Set out lamps, square soil openings and the low stone-ended seats."""
    crossing(road, trim)
    deck = Deck(flags)
    lights = []
    for n in [-608.92, -637.86, -661.32, -686.82, -711.68, -739.74, -779.15, -821.13]:
        x, near, *_ = section(n)
        x -= near + 0.391
        lights.append(
            [round(x, 5), n, round(deck.height(x, n), 5), 0.0205 if n > -811 else 0.16]
        )
    for i, n in enumerate(
        [
            -613.47,
            -623.85,
            -650.7,
            -664.97,
            -681.04,
            -706.39,
            -729.95,
            -748.2,
            -768.1,
            -788.56,
            -805.11,
        ]
    ):
        screen(road, trim, n, -1)
        if i not in (3, 5, 6):
            screen(road, trim, n - 1.87, 1)
    for n in [-733.16, -743.81, -749.65, -755.6]:
        bench(trim, deck, n)
    wells, trees = [], []
    for n, h in [
        (-604.1, 8.9),
        (-625.62, 10.3),
        (-647.48, 11.7),
        (-679.52, 10.4),
        (-705.22, 8.4),
        (-724.97, 10.9),
    ]:
        x = centre(n) - 5.086
        height = deck.height(x, n)
        z = tree_square(trim, x, n, height + 0.065, 1.301, 0.45)
        trees.append([round(x, 5), n, h, 0, round(z, 5)])
        wells.append((x, n, 0.581))
    # A single mature tree by the NW corner of No. 2. Keep the entrance
    # open on either side. The March views show no continuous verge.
    x, n = -129.8, -749.3
    z = tree_square(trim, x, n, Deck(concrete).height(x, n) + 0.069, 1.347, 0.512)
    trees.append([x, n, 11.69, 0, round(z, 5)])
    concrete = open_tree_wells(concrete, [(x, n, 0.601)])
    green = Mesh()
    soil = Deck.on_walk(turf)
    for i, n in enumerate(
        [-762.81, -765.04, -767.23, -772.1, -781.64, -784.1, -792.35, -794.69]
    ):
        x = centre(n) - (4.949 + 0.18 * math.sin(4 * i))
        bamboo(
            green, x, n, soil.height(x, n), 4.96 + 0.79 * math.cos(i * 1.75), 4627 + i
        )
    return open_tree_wells(flags, wells), concrete, lights, trees, green
