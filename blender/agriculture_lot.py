"""Two parking courts across the drive from Agriculture.

The parked rows and planted breaks follow the layout in World Imagery.
Wheel positions and finishes are illustrative. Break the slope at each
aisle and follow the road triangles at both ends of the driveways.
"""

import math

from campus_parking import parked_car
from court_garden import shrub
from court_surfaces import (
    Deck,
    lit_surface,
    open_tree_wells,
    panel,
    stations,
    tree_square,
)
from geometry import Mesh

LEVELS = (-36.527, -30.8, -25.6, -20.4, -14.4, -9.2)
WEST = (
    (-50.18, -38.05, -26.31, -15.46, -4.56),
    (
        (-2.891, -3.142, -3.419, -3.554, -3.623),
        (-2.794, -3.023, -3.241, -3.504, -3.393),
        (-2.598, -2.824, -2.976, -3.102, -3.027),
        (-2.311, -2.464, -2.603, -2.732, -2.602),
        (-1.873, -1.768, -1.753, -1.731, -1.602),
        (-1.532, -1.328, -1.255, -1.141, -1.056),
    ),
    (-50.18, -44.367),
    (-10.422, -4.56),
)
EAST = (
    (5.32, 17.47, 26.39, 39.61, 54.416),
    (
        (-3.564, -3.299, -3.058, -2.542, -2.194),
        (-3.216, -3.07, -2.913, -2.38, -2.006),
        (-2.664, -2.652, -2.634, -2.158, -1.824),
        (-2.088, -2.162, -2.183, -1.942, -1.52),
        (-1.204, -1.413, -1.554, -1.385, -1.09),
        (-0.807, -0.964, -1.193, -1.149, -0.746),
    ),
    (48.343, 54.416),
    (5.32, 11.227),
)
# Four existing trees retain their own natural soil and absolute elevation.
TRUNKS = [(280.3, -386.4), (295.4, -382), (329.3, -371.7), (359.2, -371)]
PAVERS = ('aca495', 'a59b8b', 'aea18f', 'a99f8e', 'afa496', 'ac9f8c')
ASPHALT = ('858582', '898582', '878785', '848582', '868885', '888784')


def segment(xs, x):
    for k, b in enumerate(xs[1:]):
        if x <= b + 0.00001:
            return k, (x - xs[k]) / (b - xs[k])
    raise ValueError(('Agriculture car park outside bank', x))


def shade(i, j, a, b):
    x = (a[0] + b[0]) * 0.5
    y = (a[1] + b[1]) * 0.5
    driveway = -44.367 > x or x > 48.343 or -10.422 < x < 11.227
    if not driveway:
        for start in (-35.95, -25.6, -14.4):
            if start < y < start + 5.155:
                return PAVERS[(i * 47 + 3 * j + i * j) % 6]
    return ASPHALT[(i * 3 + j * 7 + i * j) % 6]


def ramp(roads, frame, z, slab, trim, zone):
    xs, levels, south, north = zone

    def local(x, y):
        i, t = segment(xs, x)
        j, s = segment(LEVELS, y)

        def at(k):
            return levels[k][i] * (1 - t) + levels[k][i + 1] * t

        return x, y, z + at(j) * (1 - s) + at(j + 1) * s

    def access(a, b, start, end):
        def section(x, y):
            t = (y - start) / (end - start)
            h = local(x, start)[2]
            lip = lit_surface(roads, *frame.xy(x, end))
            if not math.isfinite(lip):
                raise ValueError(('Agriculture entrance road', x, end))
            return x, y, h * (1 - t) + (lip + 0.019) * t

        panel(
            slab,
            trim,
            stations(a, b, 0.622),
            stations(min(start, end), max(start, end), 0.589),
            section,
            lambda i, j, a, b: ASPHALT[(i + j * 5 + i * j) % 6],
            depth=1.119,
        )

    def chain(values, size):
        out = [values[0]]
        for a, b in zip(values, values[1:]):
            out.extend(stations(a, b, size)[1:])
        return out

    us = chain(sorted(set([*xs, *south, *north])), 0.866)
    vs = chain(LEVELS, 0.898)
    panel(slab, trim, us, vs, local, shade, depth=1.293)
    access(*north, LEVELS[-1], -4.878)
    access(*south, LEVELS[0], -42.193)


def court(roads, frame, z, m, cars, plants):
    slab = Mesh()
    for zone in (WEST, EAST):
        ramp(roads, frame, z, slab, m, zone)
    deck = Deck(slab)
    wells = []
    for x, y in TRUNKS:
        u, v, _ = frame.local(x, y, 0)
        wells.append((u, v, 0.859))
        level = deck.height(u, v)
        tree_square(m, u, v, level + 0.242, 1.968, 1.224, opening=0.812)
    surface = open_tree_wells(slab, wells)
    deck = Deck(surface)
    for _, _, south, north in (WEST, EAST):
        for a, b, p, q in [(*north, -9.113, -5.773), (*south, -40.986, -36.018)]:
            for u in [a + 0.144, b - 0.144]:
                deck.stripe(m, (u, p), (u, q), 0.082, 'dccb88')
            deck.stripe(
                m, (a + 0.144, q - 0.373), (b - 0.144, q - 0.373), 0.136, 'dad7c4'
            )
    for x0, x1 in ((-44.17, -10.706), (11.585, 48.086)):
        count = 13 if x0 < 0 else 14
        for v in (-11.795, -23.016, -33.347):
            for i in range(count + 1):
                x = x0 + i * (x1 - x0) / count
                if not any(
                    abs(x - u) < 1.067 and abs(v - y) < 3.50 for u, y, _ in wells
                ):
                    deck.stripe(m, (x, v - 2.449), (x, v + 2.441), 0.071, 'dedbcc')
                if i < count:
                    b = x + (x1 - x0) / count
                    if not any(
                        x - 1.05 < u < b + 1.05 and abs(v + 2.472 - y) < 1.062
                        for u, y, _ in wells
                    ):
                        deck.stripe(m, (x, v + 2.472), (b, v + 2.472), 0.071, 'dedbcc')
    roots = []
    for x, v, h in [
        (-30.042, -22.795, 7.729),
        (-14.507, -22.92, 6.946),
        (25.912, -23.169, 7.323),
        (38.96, -23.207, 7.87),
    ]:
        r = tree_square(m, x, v, deck.height(x, v) + 0.193, 1.765, 0.611)
        roots.append(frame.tree(x, v, h, 0, r))
        for sign in (-1, 1):
            shrub(
                plants,
                x + 0.182 * sign,
                v + 0.457 * sign,
                r,
                0.356,
                0.383,
                lime=sign > 0,
            )
    contacts = []
    for zone, rows in [
        (WEST, ((0, 2, 4, 7, 9, 10), (1, 3, 8, 10), (2, 8))),
        (EAST, ((3, 4, 6, 10, 12), (0, 3, 7, 8, 12), (4, 8))),
    ]:
        a, b, n = (-44.17, -10.706, 13) if zone == WEST else (11.585, 48.086, 14)
        for j, occupied in enumerate(rows):
            y = (-11.795, -23.016, -33.347)[j]
            for i in occupied:
                x = a + (i + 0.5) * (b - a) / n + 0.05 * math.cos(3 * i + 2 * j)
                turn = math.pi if (i * 3 + 5 * j) % 7 in (0, 3, 5) else 0
                r = (i * 3 + 5 * j + (0 if a < 0 else 1)) % 10
                paint = (
                    'pearl',
                    'silver',
                    'ink',
                    'pearl',
                    'ink',
                    'silver',
                    'claret',
                    'pearl',
                    'blue',
                    'ink',
                )[r]
                parked_car(
                    cars,
                    contacts,
                    deck.height,
                    x,
                    y + 0.108 * math.sin(i - j),
                    turn + 0.014 * math.cos(4 * i + j),
                    paint,
                    hatch=r in (0, 1, 6, 9),
                )
                for sign in (-1, 1):
                    pos = x + sign * 0.733
                    depth = y + 2.308
                    hit = deck.height(pos, depth)
                    m.box(pos, depth, hit + 0.024, 0.586, 0.154, 0.129, '3c3e3b')
                    m.box(pos, depth, hit + 0.092, 0.205, 0.162, 0.041, 'd2ae54')
    seats = [
        [[round(q, 5) for q in (*frame.xy(x, y), h)] for x, y, h in row]
        for row in contacts
    ]
    return surface, seats, roots
