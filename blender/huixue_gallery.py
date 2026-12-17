"""Street frontage of Huixue Hall, in campus metres.

The pale forecourt, single-arm casements and the forked garden standards
follow the 2019 north and west street views. The site was still being
landscaped. Counts, open window positions and paving joints are estimates.
"""

import math
from functools import cache

from court_garden import seed
from court_surfaces import Deck, Frame, grid, lit_surface, skirt, stations
from entrance_paving import Approach
from geometry import Mesh
from huixue_gardens import gardens
from lawn_street import borders


def saucer(body, light, x, y, z):
    """Three struts support the white reflector above the lawn."""
    for h, r, upper, depth, tone in [
        (0.054, 0.182, 0.173, 0.184, 'acaea3'),
        (0.286, 0.124, 0.109, 0.335, 'ebece4'),
        (0.458, 0.119, 0.093, 0.049, 'a2a7a1'),
        (1.735, 0.073, 0.056, 2.52, 'dce2dc'),
        (3.074, 0.065, 0.131, 0.17, 'bdc5bc'),
        (3.155, 0.144, 0.144, 0.042, 'e3e4dd'),
        (3.694, 0.462, 0.441, 0.048, 'adbab7'),
        (3.751, 0.437, 0.208, 0.071, 'efede5'),
        (3.8, 0.186, 0.088, 0.031, 'd0d5ce'),
    ]:
        body.cylinder(x, y, z + h, r, depth, tone, 16, upper)
    for i in range(3):
        a = i * math.tau / 3 + 0.82
        c, s = math.cos(a), math.sin(a)
        body.line(
            (x + 0.081 * c, y + 0.081 * s, z + 3.162),
            (x + 0.391 * c, y + 0.391 * s, z + 3.67),
            0.016,
            'e0dfd5',
            6,
        )
    light.cylinder(x, y, z + 3.579, 0.202, 0.182, 'ffeaca', 18, 0.43)


def west(scene, walk, back, mid, z, ground, trim, light, half):
    frame = Frame(back, mid, 0)
    lawn = scene.objects['site-huixue-west-lawn']

    @cache
    def soil(u, v):
        x, y = frame.xy(u, v)
        return max(ground(x, y), lit_surface(lawn, x, y))

    # At each return the header course follows exactly the side of the
    # existing central ramp. The rest of the forecourt falls to the lawn.
    side = 6.47
    end = half - 1.14
    border = [
        sorted(
            (x - back, h)
            for x, y, h in walk.v
            if abs(y - mid - sign * 3.4) < 0.0001 and h > z - 0.1
        )
        for sign in (-1, 1)
    ]

    @cache
    def deck(u, v):
        base = z + 0.204 + 0.0012 * u
        if abs(v) < 5.801:
            joins = border[int(v > 0)]
            for (a, h), (b, l) in zip(joins, joins[1:]):
                if a <= u <= b and b - a > 0.0001:
                    base += (h + (u - a) / (b - a) * (l - h) - base) * max(
                        0, (5.8 - abs(v)) / 2.4
                    )
                    break
        return max(min(base, soil(u, v) + 0.811), soil(u, v) + 0.047)

    def tint(u, v):
        if u < 0.25 - side or min(abs(abs(v) - 5.8), end - abs(v), abs(u + 1.5)) < 0.15:
            return '968e80'
        if -3.22 < u < -0.16 and 8.48 < abs(v) < 24.77:
            return ('b8b1a0', 'bdb5a6', 'bab0a0')[int(7 * u + 17 * v) % 3]
        return ('ccc4b1', 'c8c0b2', 'c9c3b6', 'c6bfaf', 'c9c4b8')[
            int(19 * u + 13 * v) % 5
        ]

    p, rim = Mesh(), Mesh()
    for sign in (-1, 1):
        joints = [u for u, h in border[int(sign > 0)] if -side + 0.37 < u < -1.92]
        xs = sorted(set([-side, 0.235 - side, -1.5, *joints]))
        start = stations(3.4, 5.8, 0.61)
        ys = sorted(sign * v for v in start)
        grid(p, xs, ys, deck, tint)
        xs += [-1.253, -0.714, -0.122, 0]
        long = stations(5.8, end - 0.22, 0.721)
        ys = sorted(sign * v for v in [*long, end])
        grid(p, xs, ys, deck, tint)
        edge = [(u, sign * end, deck(u, sign * end)) for u in reversed(xs)]
        edge += [
            (-side, sign * v, deck(-side, sign * v))
            for v in reversed(start[:-1] + long)
        ]
        skirt(rim, edge if sign > 0 else edge[::-1], 1.24)
        for v in [10.72, 29.09]:
            u = -7.79
            saucer(trim, light, *frame.xy(u, v * sign), soil(u, sign * v))
    slab = Deck(p)
    bikes = []
    for sign, spaces in [
        (-1, (0, 1, 2, 3, 4, 5, 7, 8, 11)),
        (1, (0, 1, 3, 4, 6, 7, 8, 9, 13)),
    ]:
        for i in spaces:
            rng = seed(sign, i)
            u = -1.69 + rng.uniform(-0.129, 0.129)
            v = (9.223 + i * 1.063) * sign + rng.uniform(-0.067, 0.067)
            a = rng.uniform(-0.201, 0.208)
            kind = rng.choice([0, 1, 2, 3, 4])
            bikes.append(slab.parking(frame, u, v, a, kind))
    p.extend(rim)
    yield (
        'west-wing',
        '西廊停车带及雨棚回接',
        frame.place(p),
        'roads',
        {'GXU_Parking': {'cycles': bikes, 'island': []}},
    )
    # Flush recessed lights are seated in both levels of the soffit.
    for u, h in [(2.276, 5.37), (-1.657, 5.63)]:
        for i in range(-3, 4):
            x, y = frame.xy(u, i * 1.49)
            trim.cylinder(x, y, z + h - 0.043, 0.175, 0.098, '5c6262', 14)
            light.cylinder(x, y, z + h - 0.095, 0.131, 0.017, 'f7dfb3', 14)


def frontage(scene, walk, front, back, half, mid, z, ground):
    metal, light = Mesh(), Mesh()
    yield 'hall-kerb', '大草坪西沿路石与排水箅', borders(scene), 'roads'
    yield from west(scene, walk, back, mid, z, ground, metal, light, half)
    yield from gardens(scene, ground, front, mid, half, z, saucer, metal, light)
    end = front - (front - back) * 0.64
    north = mid + half + 3.5
    yield (
        'north-promenade',
        '北廊基座前的石板步道',
        promenade(scene, ground, metal, end - 9.4, front + 3.3, north, z),
        'roads',
    )
    for sign in (-1, 1):
        plinth(metal, front, end, mid + sign * (half + 3.5), z, sign)
    yield 'hall-trim', '庭院灯、台基悬窗和回廊栏板', metal, 'buildings'
    yield 'hall-lights', '雨棚筒灯与庭院灯罩', light, 'buildings'


def promenade(scene, ground, trim, west, east, wall, z):
    # The two existing mature trees belong to the original campus survey.
    # Exclude their squares from the slab itself. Follow the taper of the
    # sidewalk with a varying last course, rather than a straight overlap.
    # The original sidewalk is split at a crossing. Use its return there.
    kerbs = [
        Approach(0, wall, math.pi, scene.objects[name], 7, 12)
        for name in ('site-mainwalk--1--1', 'site-west-walk-grid-1-1')
    ]

    @cache
    def road(x):
        try:
            return kerbs[0].kerb(-x)
        except ValueError:
            return kerbs[1].kerb(-x)

    wells = ((-231.0, -459.7), (-198.3, -461.8))
    radius = 0.837

    @cache
    def at(x, y):
        run, h = road(x)
        if y == 0:
            y = wall + run
        t = (y - wall) / run
        grade = (z + 0.205) * (1 - t) + (h + 0.012) * t
        return (x, y, max(grade, ground(x, y) + 0.051))

    def courses(a, b, centres, step):
        axis = [a]
        for c in sorted(centres):
            axis.extend(stations(axis[-1], c - radius, step)[1:])
            axis.extend((c, c + radius))
        axis.extend(stations(axis[-1], b, step)[1:])
        return axis

    xs = courses(west, east, [x for x, y in wells], 0.81)
    ys = courses(wall, -458.863, [y for x, y in wells], 0.638) + [0]
    p = Mesh()
    for i, (x, u) in enumerate(zip(xs, xs[1:])):
        for j, (n, v) in enumerate(zip(ys, ys[1:])):
            if any(
                abs((x + u) / 2 - a) < radius and abs((n + v) / 2 - b) < radius
                for a, b in wells
            ):
                continue
            a, b, c, d = at(x, n), at(u, n), at(u, v), at(x, v)
            tint = ('c3bdad', 'cbc4b6', 'c8c0ae', 'c4bfb3', 'ccc4b4', 'c7c1b4')[
                (7 * i + j * 5 + j * i * 3) % 6
            ]
            if i in (0, len(xs) - 2) or j in (0, len(ys) - 2):
                tint = '9b998f'
            if j == 2 or (i % 13 == 1 and j > 2):
                tint = 'b7b0a3'
            p.face([a, b, c], tint)
            p.face([a, c, d], tint)
            if v == 0:
                skirt(p, [c, d], 0.43)
            if u == east:
                skirt(p, [b, c], 0.68)
    for x, y in wells:
        for i in range(4):
            angle = i * math.pi / 2
            c, s = math.cos(angle), math.sin(angle)

            def pt(u, v):
                return at(x + u * c - v * s, y + u * s + v * c)

            # Segmented coping follows the slope, including at each corner.
            for side in (-1, 1):
                edge = [pt(side * u, radius) for u in (0, radius)]
                skirt(p, edge if side == -1 else edge[::-1], 0.58)
                inside = [pt(side * u, radius - 0.118) for u in (0, radius - 0.118)]
                band = [(a, b, t + 0.055) for a, b, t in edge + inside[::-1]]
                if side == 1:
                    band.reverse()
                trim.face(band, 'ded7c6')
                skirt(trim, band + [band[0]], 0.067, '8d8777')
    return p


def plinth(trim, front, end, north, z, sign):
    """Top hung vents along the charcoal stone. Preserve all original glazing."""
    pitch = (front - end - 6) / 46
    for i in range(46):
        x = front - 3 - (i + 0.5) * pitch
        y = north + 0.11 * sign
        for k in (-1, 1):
            trim.box(x + k * 0.253, y, z + 1.508, 0.034, 0.137, 1.584, '46505a')
        trim.box(x, y, z + 0.724, 0.617, 0.25, 0.062, '7b8689')
        trim.box(x, y, z + 2.302, 0.566, 0.132, 0.053, '505861')
        trim.box(x, y, z + 1.61, 0.506, 0.088, 0.038, '556370')
        if i in (
            (1, 3, 5, 6, 8, 11, 12, 16, 22, 26, 29, 32, 33, 34, 39, 41, 44)
            if sign > 0
            else (2, 12, 22, 27, 30, 40)
        ):
            # Each outward pane is held by two real folding stays.
            high, low = z + 2.251, z + 1.749
            inner, outer = y + sign * 0.078, y + sign * 0.488
            a = (x - 0.226, inner, high)
            b = (x + 0.226, inner, high)
            c = (x + 0.226, outer, low)
            d = (x - 0.226, outer, low)
            trim.face([a, b, c, d] if sign > 0 else [d, c, b, a], '8299a7')
            for u, v in ((a, b), (b, c), (c, d), (d, a)):
                trim.line(u, v, 0.021, 'bcc7cb', 5)
            for k in (-1, 1):
                trim.line(
                    (x + 0.209 * k, y, z + 1.641),
                    (x + 0.209 * k, outer, low),
                    0.012,
                    '8b969c',
                    5,
                )
    # The rail has a clear head and evenly spaced fine verticals between
    # the existing 18 structural posts, also wrapping the front corner.
    run = (front - end) / 17
    y = north - sign * 0.25
    for bay in range(17):
        trim.box(
            end + (bay + 0.5) * run, y, z + 3.223, run - 0.064, 0.043, 0.039, '657176'
        )
        for j in range(1, 18):
            xx = end + (bay + j / 18) * run
            trim.box(xx, y, z + 3.657, 0.026, 0.029, 0.858, '626a6d')
    for i in range(1, 14):
        trim.box(front + i * 3.08 / 14, y, z + 3.713, 0.026, 0.029, 0.712, '656d6e')
