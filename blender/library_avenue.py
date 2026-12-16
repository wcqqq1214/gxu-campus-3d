"""Tree pits and verges on the actual sloping walks at the library.

Trees are spaced from the SE 2019 panoramas. The type, height and number
of surviving braces are estimates. Older views give the alignment, not
the present canopy. Positions are road stations, not global X coordinates.
"""

import math

from court_garden import hedge, seed, shrub
from court_surfaces import Deck, lit_surface, panel, stations
from geometry import Mesh
from library_bocui import CROSSING, cross_stations, offset, piece, section, walks

# In the photograph the palms are just over a metre behind the kerb.
# The broadleaf trees begin again after the short west flight.
NORTH_TREES = [
    160.91,
    176.22,
    182.86,
    189.4,
    196.17,
    202.85,
    209.4,
    216.42,
    222.54,
    243.34,
    249.91,
    256.27,
    262.34,
    268.21,
    274.31,
    280.47,
    285.44,
    290.46,
]
SOUTH_TREES = [
    219.14,
    224.27,
    233.55,
    239.61,
    245.77,
    251.32,
    259.71,
    265.81,
    271.65,
    277.3,
    282.25,
    287.12,
    291.93,
]


def tree_pit(mesh, deck, bank, station, kind, brace):
    rng = seed(station, bank.side)
    _, _, c, s = section(station)
    x, y, _ = bank.position(station, 1.16 if kind else 1.187)
    z = deck.height(x, y)

    def pt(u, v, dz):
        return (x + u * c - v * s, y + u * s + v * c, z + dz)

    def at(u, v, rise):
        e, n, _ = pt(u, v, 0)
        return e, n, deck.height(e, n) + rise

    def inset(a, b, d, e, rise, tint):
        quad = [at(a, d, rise), at(b, d, rise), at(b, e, rise), at(a, e, rise)]
        piece(mesh, quad[:3], tint=tint)
        piece(mesh, [quad[0], quad[2], quad[3]], tint=tint)

    # Thin green cast plates surround an earth opening. The trunk sits on
    # the small central cap. All four corners follow the crossfall.
    r = 0.598 if kind else 0.557
    m = r - 0.071
    for a, b in [(-r, -m), (m, r)]:
        inset(a, b, -r, r, 0.035, 'cfc9b4')
        inset(-m, m, a, b, 0.035, 'cec5ae')
    inset(-m, m, -m, m, 0.015, '43392e')
    u = 0.185
    for i in range(16):
        a = (i - 8) * m / 8
        b = a + m / 8 - 0.011
        for lo, hi in [(-m, -u), (u, m)] if 5 <= i < 11 else [(-m, m)]:
            inset(a, b, lo, hi, 0.029, ('31614b', '346d58', '41755c')[i % 3])
    for i in (-1, 0, 1):
        d = i * 0.307
        for lo, hi in [(-m, -u), (u, m)] if i == 0 else [(-m, m)]:
            inset(lo, hi, d - 0.013, d + 0.013, 0.032, '36705d')
    mesh.cylinder(x, y, z + 0.003, 0.165, 0.034, '544633', 10)
    if brace:
        lift = 1.818 if kind else 1.522
        for i in range(3):
            a = math.tau * i / 3 + 0.23 * bank.side
            ux, uy = math.cos(a), math.sin(a)
            foot = at(ux * 0.711, uy * 0.711, -0.014)
            head = pt(ux * 0.118, uy * 0.118, lift)
            mesh.line(foot, head, 0.037, '845d3d', 7)
            mesh.line(foot, pt(ux * 0.61, uy * 0.61, lift * 0.17), 0.041, '473c32', 7)
        mesh.cylinder(x, y, z + lift - 0.018, 0.171, 0.092, '846839', 9)
        mesh.cylinder(x, y, z + lift + 0.042, 0.174, 0.026, 'b8954a', 9)
    h = rng.uniform(7.91, 9.41) if kind else rng.uniform(6.48, 7.91)
    return [round(q, 5) for q in (x, y, h, kind, z + 0.02)]


def street_trees(banks, red, plum, trim):
    roots = []
    east = Deck(red)
    west = Deck(plum)
    seats = []
    for bank, rows in zip(banks, [NORTH_TREES, SOUTH_TREES], strict=True):
        for i, station in enumerate(rows):
            kind = 2 if station > 232 else 0
            roots.append(
                tree_pit(
                    trim,
                    east if kind else west,
                    bank,
                    station,
                    kind,
                    242 < station < 264 or i % 4 == 1,
                )
            )
        coords = [259.04, 287.88] if bank.side == 1 else [254.99, 280.15]
        for x in coords:
            _, _, c, s = section(x)
            a, b, _ = bank.position(x, 0.649)
            seats.append(
                [
                    round(a, 5),
                    round(b, 5),
                    round(east.height(a, b), 5),
                    round(math.atan2(-c * bank.side, s * bank.side), 5),
                ]
            )
    return roots, seats


def turf(frame, bank, edges, ground, plants):
    soil = Mesh()

    def xyz(a, b, t):
        return tuple(u + (v - u) * t for u, v in zip(a, b))

    def grass(i, j, *_):
        return ('728447', '74874a', '728346', '748448')[(i * j + 3 * j + i) % 4]

    # Two long leaves of lawn taper to the red path at the crossing. The
    # soil sits just below the stone edging at the mouth and merges back
    # into the bank long before the east wing. Keep off the palm grates.
    def patch(left):
        start, end = edges[0 if left else 1]
        sign = -1 if left else 1

        def at(u, v):
            edge = xyz(start, end, v)
            if left:
                road = bank.get(CROSSING[0] - u * 10.923)[0](1)
                limit = frame.xy(26.17 - u * 11.319, -52.182 - u * 4.17)
            else:
                road = bank.get(CROSSING[1] + u * 14.869)[0](1)
                limit = frame.xy(31.365 + u * 14.768, -48.829 + u * 5.966)
            x = road[0] + (limit[0] - road[0]) * v
            y = road[1] + (limit[1] - road[1]) * v
            # Retain the position of the actual angled walk boundary.
            dx, dy = end[0] - start[0], end[1] - start[1]
            ratio = 0.146 * sign / math.hypot(dx, dy)
            x += ratio * dy
            y -= ratio * dx
            if u == 0:
                x = edge[0] + ratio * dy
                y = edge[1] - ratio * dx
            z = ground(x, y)
            near = edge[2] - 0.021
            target = road[2] - 0.034
            h = max(z + 0.038, target - min(1, v * 2.65) * max(0, target - z - 0.051))
            h = max(h, near - min(1, 6.1 * u) * max(0, near - z - 0.045))
            return x, y, h

        panel(
            soil,
            soil,
            stations(0, 1, 0.039)[::-1] if left else stations(0, 1, 0.033),
            stations(0, 1, 0.052),
            at,
            grass,
            depth=0.619,
        )
        return at

    left, right = patch(True), patch(False)
    deck = Deck.on_walk(soil)
    roots = []
    for where, s, t, h in [
        (left, 0.32, 0.55, 4.43),
        (right, 0.39, 0.48, 5.56),
        (right, 0.87, 0.51, 6.98),
    ]:
        x, y, _ = where(s, t)
        roots.append([round(v, 5) for v in (x, y, h, 0, deck.height(x, y))])

    # These shrubs are in the building's axes; the combined library planting
    # mesh is transformed only once by library_front.
    def small(site, u, v, r, h):
        a, b, z = frame.local(*site(u, v))
        shrub(plants, a, b, z, r, h)

    for i in range(7):
        small(
            right,
            0.122 + 0.122 * i,
            0.811 + 0.053 * math.sin(i * 2),
            0.92 + 0.073 * (i % 3),
            1.19 + 0.18 * (i % 3),
        )
    for c in [0.34, 0.72]:
        line = [
            frame.local(*right(c + i * 0.022, 0.255 + 0.028 * math.cos(i)))
            for i in range(10)
        ]
        hedge(plants, line, 0.739, 0.573, lime=True)
    return soil, roots


def ramp_bank(soil, bank, ground):
    """Span the gap between the south ramp foundation and the cut terrain."""
    xs = [x for x in cross_stations() if 226.7 <= x <= 235.52]

    def edge(x, v):
        at, _, width, _ = bank.get(x)
        p = at(1)
        q = offset(section(x), -max(9.94, width + 1.32))
        # Sink the far edge in the intact lawn. Follow each paving vertex
        # on the inside so a narrow strip cannot show through the bend.
        z = ground(*q) - 0.047
        return (
            q[0] + (p[0] - q[0]) * v,
            q[1] + (p[1] - q[1]) * v,
            z + (p[2] - 0.087 - z) * v,
        )

    panel(soil, soil, xs, [0, 0.48, 1], edge, lambda *_: '748448', depth=2.69)


def greens(frame, bank, ground, plants):
    # Small irregular groups over the retaining edge. Retain the full
    # flight and the unobstructed link to the south doors. The university
    # maintenance bulletin (spring 2024 week 3) records garlic vine here.
    for lo, hi in [
        (177.27, 185.62),
        (190.14, 201.08),
        (205.56, 214.24),
        (218.16, 223.49),
    ]:
        points = []
        for x in stations(lo, hi, 0.645):
            _, _, d, _ = bank.get(x)
            pt = offset(section(x), max(8.536, d) + 0.523)
            h = max(ground(*pt), lit_surface(bank.approach, *pt, {'grass'}))
            points.append(frame.local(*pt, h))
        first = len(plants.m)
        hedge(plants, points, 0.844, 0.535, flowers=True)
        flowers = {
            'aa2658': '865288',
            'b52c68': '97689a',
            'dc4882': 'ba83b2',
            'cd5671': 'c495bf',
        }
        for k in range(first, len(plants.m)):
            plants.m[k] = flowers.get(plants.m[k], plants.m[k])


def street(scene, frame, ground, plants, trim):
    banks, edges, red, plum, curbs, stone = walks(scene, frame)
    roots, lights = street_trees(banks, red, plum, trim)
    soil, greenery = turf(frame, banks[0], edges, ground, plants)
    ramp_bank(soil, banks[1], ground)
    greens(frame, banks[0], ground, plants)
    yield (
        'library-avenue',
        '南路树池、树篦和支撑',
        trim,
        'roads',
        {'GXU_CourtTrees': roots},
    )
    yield (
        'library-red',
        '南路东段红砖和过街入口',
        red,
        'roads',
        {'GXU_LampSeats': lights},
    )
    yield 'library-plum', '南路桥头紫红砖', plum, 'roads', {}
    yield 'library-south-ramp', '南路石材坡口', stone, 'roads', {}
    yield 'library-south-kerb', '南路倒角石缘和压边', curbs, 'roads', {}
    yield (
        'library-south-lawn',
        '南路东侧草带和南坡护岸',
        soil,
        'roads',
        {'GXU_CourtTrees': greenery},
    )
