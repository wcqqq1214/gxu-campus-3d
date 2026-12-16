"""South of Mathematics, facing the tree-lined road north of Teaching One.

The westbound and eastbound views on 686131235 bracket the red sign,
grass-block parking, the square shrubs and the tiled portico. The fifth
Environment still supplies the detail on the flush entrance and stair screen.
The old 2019 positions are indicative, tied here to the actual street edges.
"""

import math

from campus_parking import parked_car
from court_garden import planter, shrub
from court_surfaces import (
    Deck,
    Frame,
    grid,
    landing_walk,
    lit_surface,
    skirt,
    stations,
    tree_square,
)
from entrance_paving import Approach
from geometry import Mesh
from mathematics_sign import sculpture

WALK_X = -235.608
ENTRY = -227.278


def stair_screen(m, x, z):
    """Open octagons over the existing stair glazing. Keep individual reveals."""
    pit = 0.431
    for i in range(6):
        for j in range(4):
            u = x + (i - 2.5) * pit
            h = z + (j - 1.5) * pit
            ring = [
                (
                    u + 0.186 * math.cos((k + 0.5) * math.pi / 4),
                    h + 0.186 * math.sin((k + 0.5) * math.pi / 4),
                )
                for k in range(8)
            ]
            for a, b in zip(ring, ring[1:] + ring[:1]):

                def q(p):
                    return max(abs(p[0] - u), abs(p[1] - h))

                def frame(p):
                    d = pit * 0.5 / q(p)
                    return (u + d * (p[0] - u), -878.108, h + d * (p[1] - h))

                left = (a[0], -878.108, a[1])
                right = (b[0], -878.108, b[1])
                m.face([left, frame(a), frame(b), right], 'deded0')
                m.face(
                    [left, right, (b[0], -877.928, b[1]), (a[0], -877.928, a[1])],
                    'bbb4a5',
                )
    for s in (-1, 1):
        m.box(x + 1.331 * s, -878.013, z, 0.095, 0.248, 1.778, 'dcd8c9')
        m.box(x, -878.013, z + 0.94 * s, 2.757, 0.248, 0.162, 'dcd8c9')


def portico(m, plants, lights):
    # Soffit and tile edge on the long canopy. The frame is slightly
    # proud of the old facade, preserving all the return-wall glazing.
    x = ENTRY
    m.box(x, -878.922, 5.634, 9.971, 2.331, 0.292, 'd9d7c6')
    m.box(x, -880.075, 5.796, 10.031, 0.166, 0.104, '808674')
    m.box(x, -880.102, 5.497, 10.015, 0.124, 0.057, 'a49b82')
    for u in (-4.653, -1.696, 1.696, 4.653):
        m.box(x + u, -878.058, 3.94, 0.344, 0.432, 3.181, 'd7d1bc')
        m.box(x + u, -878.069, 2.624, 0.396, 0.492, 0.384, 'aba899')
    for u in (-3.138, 0, 3.138):
        m.cylinder(x + u, -879.057, 5.465, 0.228, 0.063, '827863', 16)
        lights.cylinder(x + u, -879.057, 5.418, 0.182, 0.039, 'fbe6be', 16)
    m.box(x, -878.034, 4.032, 3.114, 0.218, 3.046, '616057')
    for s in (-1, 1):
        u = x + 0.681 * s
        m.box(u, -878.162, 3.762, 1.314, 0.126, 2.528, 'a19b8e')
        m.box(u, -878.232, 3.772, 1.175, 0.041, 2.346, '6f746e')
        for k in range(14):
            z = 2.656 + k * 0.156
            for q in (-1, 1):
                m.line(
                    (u, -878.273, z),
                    (u + q * 0.576, -878.273, z + 0.207),
                    0.016,
                    'c5c2b1',
                    5,
                )
        m.box(u, -878.266, 3.754, 0.044, 0.058, 2.329, 'bcb9ad')
        m.box(x + 0.123 * s, -878.329, 3.689, 0.042, 0.086, 0.55, '746049')
        m.box(x + 1.397 * s, -878.21, 3.789, 0.064, 0.092, 2.54, 'e8e5d6')
        planter(m, plants, x + s * 2.702, -878.824, 2.515, 0.799, lime=s > 0)
    for z in (5.075, 5.382):
        m.box(x, -878.193, z, 2.872, 0.168, 0.063, 'c8c9bd')
    for z in (7.64, 10.94, 14.24):
        stair_screen(m, x, z)
    for side in (-1, 1):
        m.box(x + side * 1.522, -877.967, 10.689, 0.343, 0.374, 9.732, 'e7dfd0')
    # Lower edge of the common entrance across the side openings.
    m.box(x, -878.583, 2.496, 9.674, 1.446, 0.037, 'cbc2ae')
    m.box(x, -879.313, 2.507, 9.68, 0.081, 0.042, 'a9a18d')


def lawn(ground, trim, leaves):
    # Both panorama directions see the name from the roadway. Keep it
    # below the established trees, in the opening east of the approach.
    x, n = -225.714, -892.352
    z = (
        max(ground(x + t, n + v) for t in (-2.954, 0, 2.954) for v in (-0.271, 0.271))
        + 0.009
    )
    graphic = Frame(x, n, -0.012).place(sculpture())
    graphic.v = [(a, b, c + z) for a, b, c in graphic.v]
    trim.extend(graphic)
    for k in range(11):
        x = -232.225 + k * 2.231
        n = -894.179 + 0.012 * (x + 232)
        shrub(leaves, x, n, ground(x, n) - 0.03, 0.538, 0.633 + 0.051 * math.sin(k * 3))
    for x in (-232.376, -238.597):
        for k in range(4):
            n = -891.791 + 2.743 * k
            shrub(leaves, x, n, ground(x, n) - 0.029, 0.603, 0.619 + 0.047 * k)
    for x, n in [
        (-246.271, -894.312),
        (-248.876, -894.49),
        (-251.481, -894.51),
        (-254.086, -894.61),
        (-256.691, -894.63),
        (-259.296, -894.71),
    ]:
        shrub(leaves, x, n, ground(x, n) - 0.05, 0.599, 0.529)


def paving(scene, ground):
    m = Mesh()
    xs = stations(WALK_X - 1.635, -221.82, 0.597)
    ns = stations(-881.537, -877.843, 0.566)

    def level(x, n):
        return 2.479 + 0.045 * max(0, -n - 879.377)

    grid(
        m,
        xs,
        ns,
        level,
        lambda x, n: ('c0b6a5', 'c7beaf', 'c4bbaa', 'c9bfb0')[
            round(13 * x + n * 3) % 4
        ],
    )
    skirt(
        m,
        [
            (x, n, level(x, n))
            for x, n in [(WALK_X + 1.635, ns[0]), (xs[-1], ns[0]), (xs[-1], ns[-1])]
        ],
        0.392,
    )
    skirt(m, [(xs[0], n, level(xs[0], n)) for n in ns[::-1]], 0.303)
    apron = landing_walk(
        scene,
        ground,
        Frame(WALK_X, ns[0], 0),
        'roads',
        start=0,
        near=11,
        far=17,
        width=3.27,
        top=level(xs[0], ns[0]),
        end_width=3.76,
        shoulders=('paving-campus-verge-m1-m3',),
    )
    m.extend(apron)
    return m


def south_parking(scene, ground, trim, roots):
    """Perpendicular grass-block bays. Keep the gap around the mature tree."""
    roads = Approach(0, -910, math.pi, scene.objects['roads'], 5, 12)
    verge = scene.objects['paving-campus-verge-m1-m3']
    pavers, paint, cars = Mesh(), Mesh(), Mesh()
    seats = []
    pitch, depth = 2.797, 5.343

    def profile(e, d):
        run, h = roads.kerb(-e)
        n = -910 + run - d
        return (
            e,
            n,
            max(
                h + 0.027 + 0.01 * d,
                ground(e, n) + 0.058,
                lit_surface(verge, e, n) + 0.039,
            ),
        )

    lots = [
        (-267.231, 3, [(1, 'ink', False, 3.16)]),
        (-253.39, 3, [(2, 'silver', True, 0.025)]),
        (-241.628, 4, [(1, 'pearl', False, 3.125), (3, 'blue', True, 0.012)]),
        (-224.693, 2, []),
        (-216.097, 3, [(1, 'pearl', True, 3.16)]),
    ]
    for west, count, parking in lots:
        east = west + pitch * count
        xs = stations(west, east, 0.529)
        ds = stations(0, depth, 0.481)[::-1]
        lot = Mesh()
        for a, b in zip(xs, xs[1:]):
            for u, v in zip(ds, ds[1:]):
                quad = [(a, u), (b, u), (b, v), (a, v)]
                for f in ((0, 1, 2), (0, 2, 3)):
                    lot.face(
                        [profile(*quad[k]) for k in f],
                        'entryGrassPaver',
                        [
                            (
                                0.196 + 0.605 * quad[k][1] / depth,
                                0.24 + (quad[k][0] - west) / 18.17,
                            )
                            for k in f
                        ],
                    )
        deck = Deck(lot)
        pavers.extend(lot)
        rim = [profile(west, u) for u in ds[::-1]]
        rim.extend(profile(x, depth) for x in xs[1:])
        rim.extend(profile(east, d) for d in ds[1:])
        skirt(trim, rim, 0.832)
        for a, b in zip(rim, rim[1:]):
            x, y, z = ((u + v) / 2 for u, v in zip(a, b))
            trim.box(
                x,
                y,
                z + 0.046,
                math.dist(a[:2], b[:2]) - 0.009,
                0.117,
                0.146,
                'b6b4a4',
                math.atan2(b[1] - a[1], b[0] - a[0]),
            )
        for i in range(count + 1):
            x = west + pitch * i + (0.158 if not i else -0.158 if i == count else 0)
            deck.stripe(
                paint,
                profile(x, 0.166)[:2],
                profile(x, depth - 0.145)[:2],
                0.079,
                'e6e5da',
            )
        deck.stripe(
            paint,
            profile(west + 0.126, depth - 0.193)[:2],
            profile(east - 0.126, depth - 0.193)[:2],
            0.079,
            'e6e5da',
        )
        for i, color, hatch, angle in parking:
            x, n, _ = profile(west + pitch * (i + 0.5), 2.685)
            parked_car(cars, seats, deck.height, x, n, angle, color, hatch=hatch)
    # Match the breaks in the two parking-edge views. Tree discs sit on soil.
    for x, y, h in [
        (-256.014, -905.751, 12.3),
        (-243.449, -905.132, 11.755),
        (-217.589, -904.575, 11.856),
        (-204.68, -905.427, 12.8),
    ]:
        z = (
            max(ground(x + u, y + v) for u in (-0.715, 0.715) for v in (-0.715, 0.715))
            + 0.112
        )
        seat = tree_square(trim, x, y, z, 1.425)
        roots.append([round(q, 5) for q in (x, y, h, 0, seat)])
    yield 'math-pavers', '南侧树下植草砖停车位', pavers, 'roads', {}
    yield 'math-inlays', '树下车位线', paint, 'roads', {}
    yield 'math-cars', '南侧林荫停车带', cars, 'roads', {'GXU_CarSeats': seats}
