"""Pedestrian links from the Fifth Teaching Building to Mathematics.

There are two fixed surveyed-model aprons by the red building, a higher
access lane at the west mathematics portico, and a sloping kerb by the lake.
Connect them in the existing terrain without flattening the tree banks.
The east-west walk, stair divisions and planting are interpolated.
"""

import math

from court_garden import cycad, garden_lantern, hedge, planter, shrub
from court_surfaces import grid, lit_surface, skirt, stations, tree_square
from geometry import Mesh
from math_avenue import lawn, portico, south_parking
from math_avenue import paving as south_paving
from math_portico import build as math_entry

CENTRE = -858.866
HALF = 1.142
NORTH = 1.958
SOUTH = 2.057
EAST = -222.066
WEST = -270.626


def paving(x, v):
    if abs(v) > 0.953:
        return 'a6917a'
    return ('c6bcaa', 'c6b8a5', 'b9ad9d', 'c5bcac')[
        (round(x * 2) * 11 + round(v * 3) * 5) % 4
    ]


def smooth(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def main_path(scene):
    approach = scene.objects['site-mathematics-north-connection']
    roads = scene.objects['roads']
    walk = Mesh()

    def row(x, v):
        blend = smooth((-253.8 - x) / 7.385)
        n = CENTRE + v - 2.522 * blend
        height = NORTH + (SOUTH - NORTH) * (HALF - v) / (2 * HALF)
        if blend:
            threshold = lit_surface(approach, -261.18, -861.388 + v)
            assert 2.2 < threshold < 2.5
            height += (threshold + 0.018 - height) * blend
        if x > -208:
            t = smooth((x + 208) / 18.754)
            h = lit_surface(roads, -189.246, n)
            assert 2 < h < 2.4
            height += (h + 0.024 - height) * t
        return x, n, height

    xs = stations(-261.158, -253.8, 0.59) + stations(-253.8, -189.246, 0.584)[1:]
    vs = [-HALF, -0.974, -0.917, -0.462, 0, 0.462, 0.917, 0.974, HALF]
    grid(walk, xs, vs, lambda x, v: 0, paving)
    walk.v = [row(x, v) for x, v, _ in walk.v]
    for s in (-1, 1):
        edge = [row(x, s * HALF) for x in xs]
        skirt(walk, edge if s < 0 else edge[::-1], 0.619, '9e8e77')
    return walk


def handrail(m, x, start, end, h, k, count):
    """Bottom plates are indexed to real treads, including the landings."""
    for i in range(count):
        if i == 0 or (i == count - 1 or i % 3 == 0) and i != count - 2:
            y = start + (end - start) * i / (count - 1)
            z = h + (k - h) * i / (count - 1)
            m.cylinder(x, y, z + 0.031, 0.074, 0.071, '686c69', 9)
            m.cylinder(x, y, z + 0.428, 0.023, 0.91, '5d6562', 8)
    for level, r, c in (
        (0.258, 0.014, '797c76'),
        (0.521, 0.014, '777976'),
        (0.872, 0.029, 'b5afa3'),
    ):
        m.line((x, start, h + level), (x, end, k + level), r, c, 9)


def flight(m, trim, x, width, lo, hi, start, end, n, tread, apron, rest=0):
    """All treads rise towards -Y, from the gallery to the upper lane."""
    riser = (hi - lo) / n
    left, right = x - width / 2, x + width / 2

    def slab(y, v, z, step):
        xs = stations(left, right, 0.757)
        grid(
            m,
            xs,
            stations(v, y, 0.53),
            lambda a, b: z,
            lambda a, b: ('c6bbaa', 'bdb4a7', 'b9ad9f', 'c3b7a8')[
                round(a * 2 + step) % 4
            ],
        )
        rim = [(left, v, z), (right, v, z), (right, y, z), (left, y, z), (left, v, z)]
        skirt(m, rim, 0.747, '998973')

    def sidecap(y, v, z):
        for a in (left, right):
            trim.box(a, (y + v) / 2, z - 0.247, 0.288, y - v, 0.688, '957f67')
            trim.box(a, (y + v) / 2, z + 0.111, 0.318, y - v - 0.005, 0.071, 'd4c6b0')

    y = start - apron
    slab(start, y, lo, 0)
    sidecap(start, y, lo)
    rails = []
    group = []
    for i in range(n):
        z = lo + (i + 1) * riser
        v = y - tread
        long = rest if i + 1 == n // 2 else 0
        slab(y, v - long, z, i)
        sidecap(y, v - long, z)
        # Stone nosing with two inset dark strips in each flamed tread.
        trim.box(x, y - 0.013, z - 0.017, width - 0.277, 0.039, 0.051, 'e4d8c8')
        for shift in (0.06, 0.103):
            trim.box(x, y - shift, z + 0.006, width - 0.286, 0.018, 0.014, '8a806f')
        group.append((y - 0.139, z + 0.146))
        if long:
            rails.append(group)
            group = []
        y = v - long
    rails.append(group)
    assert y - end > 0.177, (y, end)
    slab(y, end, hi, n)
    sidecap(y, end, hi)
    for a in (left, right):
        for part in rails:
            first, last = part[0], part[-1]
            handrail(trim, a, first[0], last[0], first[1], last[1], len(part))
        for p, q in zip(rails, rails[1:]):
            m0, h0 = p[-1]
            m1, h1 = q[0]
            for h, r in ((0.258, 0.014), (0.521, 0.014), (0.872, 0.029)):
                trim.line((a, m0, h0 + h), (a, m1, h1 + h), r, 'aca694', 8)


def transverse(scene):
    trim = Mesh()
    surface = main_path(scene)
    # Original gallery slabs meet the start of the first tread and the landing.
    flight(
        surface,
        trim,
        EAST,
        5.281,
        0.067,
        NORTH,
        -852.746,
        CENTRE + HALF,
        12,
        0.321,
        0.647,
    )
    flight(
        surface,
        trim,
        WEST,
        3.357,
        0.034,
        2.397,
        -850.012,
        -859.876,
        15,
        0.449,
        0.567,
        1.225,
    )
    # Fan from the shaded lane to the north stair door just east of the lawn.
    xs = stations(-225.027, -221.194, 0.585)
    ns = stations(-868.13, CENTRE - HALF, 0.514)

    def fan(x, n):
        t = (n - (CENTRE - HALF)) / (-868.13 - (CENTRE - HALF))
        w = 1 + smooth((t - 0.62) / 0.38) * 0.808
        return -223.11 + (x + 223.11) * w, n, SOUTH + (2.399 - SOUTH) * smooth(t * 2.05)

    patch = Mesh()
    grid(patch, xs, ns, lambda x, n: 0, lambda x, n: paving(-n, (x + 223.11) * 0.536))
    patch.v = [fan(x, y) for x, y, _ in patch.v]
    for x in (xs[0], xs[-1]):
        edge = [fan(x, n) for n in ns]
        skirt(patch, edge if x == xs[-1] else edge[::-1], 0.262)
    surface.extend(patch)
    return surface, trim


def clipped_bank(ground, m, points, width, height, *, lime=False, flowers=False):
    path = []
    for p, q in zip(points, points[1:]):
        for t in stations(0, 1, 1.005 / math.dist(p, q))[:-1]:
            x, n = (a + (b - a) * t for a, b in zip(p, q))
            path.append((x, n, ground(x, n) - 0.063))
    p = points[-1]
    hedge(
        m, path + [(*p, ground(*p) - 0.063)], width, height, lime=lime, flowers=flowers
    )


def gardens(ground, trim, leaves, lights):
    for x, w in ((EAST, 5.281), (WEST, 3.357)):
        for s in (-1, 1):
            a = x + s * (w / 2 + 0.848)
            start, end = (-853.09, -857.144) if x == EAST else (-850.754, -859.09)
            clipped_bank(
                ground, leaves, [(a, start), (a, end)], 0.947, 0.612, flowers=x == EAST
            )
            for i in range(3):
                n = start + (end - start) * (i + 0.36) / 3
                e = a + s * 0.764
                shrub(
                    leaves, e, n, ground(e, n) - 0.071, 0.538, 0.767, lime=bool(i % 2)
                )
    # Open break below the stair inscription, then clipped planting against
    # the lower two-storey piers. Keep the white gallery's pavement clear.
    for a, b, n, h in (
        (-252.12, -248.57, -850.192, 0.637),
        (-240.955, -233.382, -850.11, 0.549),
        (-211.28, -204.52, -849.928, 0.547),
    ):
        clipped_bank(ground, leaves, [(a, n), (b, n)], 0.915, h, flowers=True)
        for x in (a + 0.474, b - 0.474):
            cycad(leaves, x, n - 0.876, ground(x, n - 0.876) - 0.038, 0.863)
    for a, b, n in (
        (-279.611, -275.082, -850.883),
        (-265.871, -258.56, -850.96),
        (-219.23, -204.178, -866.41),
        (-255.111, -239.412, -866.475),
    ):
        clipped_bank(ground, leaves, [(a, n), (b, n)], 0.736, 0.48, lime=True)
    for x, n in [
        (-224.831, -860.823),
        (-239.182, -857.038),
        (-255.856, -857.304),
        (-205.762, -860.884),
        (-273.282, -858.866),
    ]:
        garden_lantern(trim, lights, x, n, ground(x, n) - 0.039)


def college(trim, leaves, lights, ground):
    """Existing portico at the southwest; paired palms and the north lawn."""
    for k in range(3):
        x = -274.41
        z = 2.83 - 0.13 * k
        y = -884.94 - 0.32 * k
        trim.box(x, y, z - 0.025, 8.414, 0.04, 0.058, 'd5c7b8', -0.0011)
        for t in (0.06, 0.11):
            trim.box(x, y + t, z + 0.008, 8.396, 0.018, 0.019, '83796d', -0.0011)
    for i in range(3):
        y = -864.556 + 0.30 * i
        trim.box(-264.34, y, 2.723 - 0.12 * i, 6.403, 0.041, 0.052, 'cfbfac', -0.00118)
        trim.box(
            -264.34,
            y - 0.066,
            2.748 - 0.12 * i,
            6.396,
            0.027,
            0.018,
            '948577',
            -0.00118,
        )
    for s in (-1, 1):
        planter(trim, leaves, -264.34 + 2.687 * s, -865.804, 2.74, 0.864)
        planter(trim, leaves, -223.118 + 2.68 * s, -867.379, 2.399, 0.694, lime=True)
    for a, n, Z, w in (
        (-264.348, -866.56, 5.765, 1.819),
        (-223.12, -867.383, 5.515, 1.744),
    ):
        for i in (-1, 0, 1):
            trim.cylinder(a + i * w, n, Z, 0.216, 0.063, '776c59', 12)
            lights.cylinder(a + i * w, n, Z - 0.039, 0.179, 0.036, 'ffeac6', 12)
    portico(trim, leaves, lights)
    lawn(ground, trim, leaves)
    # Tree wells sit on the hard shoulder, outside the existing access lane.
    trees = []
    for x, n, h, kind in [
        (-279.467, -885.673, 12.3, 2),
        (-269.352, -885.834, 11.43, 2),
        (-264.114, -885.447, 11.968, 2),
    ]:
        seat = (
            max(ground(x + u, n + v) for u in (-0.66, 0.66) for v in (-0.66, 0.66))
            + 0.114
        )
        h0 = tree_square(trim, x, n, seat, 1.318)
        trees.append([round(v, 5) for v in (x, n, h, kind, h0)])
    return trees


def mathematics(scene, b, ground):
    path, trim = transverse(scene)
    plants, lights = Mesh(), Mesh()
    gardens(ground, trim, plants, lights)
    trees = college(trim, plants, lights, ground)
    yield from math_entry(b, ground, lights)
    yield from south_parking(scene, ground, trim, trees)
    yield (
        'math-front',
        '数信南侧 · 入口与树阵横道',
        south_paving(scene, ground),
        'roads',
        {},
    )
    yield 'math-path', '两楼之间 · 台阶和树荫横道', path, 'roads', {}
    yield (
        'math-grounds',
        '数信立体字、扶手和树池',
        trim,
        'buildings',
        {'GXU_CourtTrees': trees},
    )
    yield 'math-planting', '草坡花境和门廊盆栽', plants, 'vegetation', {}
    yield 'math-lights', '门厅和树荫路灯', lights, 'buildings', {}
