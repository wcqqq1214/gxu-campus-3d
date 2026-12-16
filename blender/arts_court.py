"""West entrance and shaded parking courts of the School of Arts.

The 2024 university repair notice (ghjjc.gxu.edu.cn/info/1011/3196.htm)
shows the door jambs. The school front view (art.gxu.edu.cn/info/1338/4615.htm)
and the west street panorama at 49°, 76° and 112° show the broad stair,
two stone cheeks, the red paving strip and parking on both sides.
The heights, paving joints and arrangement of vehicles are estimates.
"""

import math
from functools import lru_cache

from arts_elevations import ceramic, elevations
from arts_garden import courtyard
from arts_shore import lakeside
from campus_parking import parked_car
from court_garden import traffic_cone
from court_surfaces import Deck, Frame, lit_surface, panel, stations
from geometry import Mesh

# In this frame U runs to the left facing the entrance, V towards the street.
SOUTH, NORTH = -17.075, 15.58
MOUTH = 5.883
CORNER = 3.313
FLIGHT = 1.14
PALE = ('c1b6a6', 'c5baac', 'c6bdac', 'beb7a9', 'c7bbaa')
GRAY = ('a6a299', 'acaaa0', 'a39f97', 'a6a59e', 'aea89e')


def axes(b):
    door = next(e for e in b['form']['entrances'] if e.get('shelter'))
    p = door['shelter']['passages'][1]
    return Frame(
        *p[-1], math.atan2(p[-1][1] - p[0][1], p[-1][0] - p[0][0]) - math.pi / 2
    )


def forecourt(scene, f, ground, pad, trim):
    drive = scene.objects['site-arts-west-canopy-connection']
    walk = scene.objects['site-mainwalk-0--1']
    road = scene.objects['roads']

    @lru_cache(maxsize=None)
    def edge(u):
        a, b = 5.64, 9.11
        for _ in range(14):
            d = (a + b) / 2
            if math.isfinite(lit_surface(road, *f.xy(u, d))):
                b = d
            else:
                a = d
        last = b + 0.067
        h = lit_surface(road, *f.xy(u, last))
        if not math.isfinite(h) or a < 5.9:
            raise ValueError(('West entrance road edge', u, last))
        return last, h

    @lru_cache(maxsize=None)
    def stone(u, v):
        x, n = f.xy(u, v)
        end, road_h = edge(u)
        if v < 0:
            h = 2.895 + 0.0032 * v
        else:
            h = 2.895 + 0.0385 * min(v, 5.64)
            if v > 5.64:
                h += (road_h + 0.016 - h) * (v - 5.64) / (end - 5.64)
        return (
            u,
            v,
            max(
                h,
                ground(x, n) + 0.039,
                lit_surface(walk, x, n) + 0.017,
                lit_surface(drive, x, n) + 0.017,
                lit_surface(road, x, n) + 0.012,
            ),
        )

    # Four perpendicular returns. Keep the mapped doorway open and tie the
    # narrow paths either side of it back into the existing covered walk.
    def colour(i, j, a, c):
        bank = GRAY if abs(a[0] + c[0]) * 0.5 > 7.62 else PALE
        return bank[(5 * i + 3 * j + i * j + i // 4) % len(bank)]

    def span(a, b):
        return stations(a, b, 0.483)

    us = (
        span(-26.23, SOUTH)[:-1]
        + span(SOUTH, -MOUTH)[:-1]
        + span(-MOUTH, MOUTH)[:-1]
        + span(MOUTH, NORTH)[:-1]
        + span(NORTH, 24.66)
    )
    for side in (-1, 1):
        left, right = (SOUTH, -MOUTH) if side < 0 else (MOUTH, NORTH)
        strip = [u for u in us if left <= u <= right]
        panel(pad, trim, strip, stations(-4.217, 0, 0.476), stone, colour, depth=0.67)
    panel(
        pad,
        trim,
        [u for u in us if SOUTH <= u <= NORTH],
        stations(0, CORNER, 0.434),
        stone,
        colour,
        depth=0.72,
    )
    panel(pad, trim, us, stations(CORNER, 5.64, 0.415), stone, colour, depth=0.71)

    def road_join(u, t):
        return stone(u, 5.64 + (edge(u)[0] - 5.64) * t)

    panel(pad, trim, us, stations(0, 1, 0.114), road_join, colour, depth=0.82)

    # Rose brick edging, slabs of the pedestrian route and pale control joints.
    deck = Deck(pad)
    for side in (-1, 1):
        x = 7.62 * side
        deck.stripe(trim, (x, -4.141), (x, 6.347), 0.183, 'b17f73')
        deck.stripe(
            trim, (x - side * 0.112, -4.153), (x - side * 0.112, 6.365), 0.022, '806963'
        )
        deck.stripe(trim, (x, 6.257), (side * 22.789, 6.257), 0.177, 'b17f73')
        for j in range(-7, 11):
            y = j * 0.55
            deck.stripe(trim, (x - 0.089, y), (x + 0.089, y), 0.014, '916e60', 0.014)
    for j in range(-5, 6):
        x = j * 1.426
        deck.stripe(
            trim,
            (x, 0.015 if abs(x) < 6.05 else -4.07),
            (x, 7.033),
            0.018,
            'a09685',
            0.009,
        )
    for j in range(1, 5):
        deck.stripe(trim, (-7.5, 1.482 * j), (7.5, 1.482 * j), 0.019, '9d9280', 0.009)
    return deck


def entrance(b, deck, stone, trim, metal, light):
    door = b['form']['entrances'][0]
    canopy = door['shelter']
    depth = math.dist(*canopy['passages'][1])
    base = b['elevation'] + canopy['floorHeight']
    sill = base + 0.36
    top = sill + 0.016
    width = 5.276
    h0 = deck.height(0, FLIGHT)
    rise = (top - h0) / 3
    shades = ('b3afa5', 'bab6ab', 'b1aea4', 'b9b5a9', 'bfb9b0')
    xs = stations(-width, width, 0.688)

    # The old level change lies inside the columns. Carry the landing
    # past them and return the full width of the steps on the street side.
    back = -depth + 0.208
    for k in range(3):
        side = 0.432 + 0.354 * k
        z = top - rise * k
        ys = stations(back, side, 0.634) if not k else [back, side]
        panel(
            stone,
            trim,
            xs,
            ys,
            lambda u, v: (u, v, z),
            lambda i, j, a, b: shades[(i + 2 * j) % 5],
            depth=0.417,
        )
        trim.box(0, side + 0.008, z - 0.017, 2 * width, 0.031, 0.032, 'dbd6cd')
        for x in xs[1:-1]:
            trim.box(
                x, (back + side) * 0.5, z + 0.002, 0.011, side - back, 0.007, '716f68'
            )
            trim.box(
                x, side + 0.002, z - rise * 0.5, 0.012, 0.013, rise - 0.005, '736d61'
            )
        for v in ys[1:-1]:
            trim.box(0, v, z + 0.002, 2 * width, 0.009, 0.006, '8c877f')
        back = side

    for side in (-1, 1):
        u = side * 6.06
        trim.box(u, -0.26, base + 0.238, 1.536, 3.238, 0.576, 'b4a890')
        trim.box(u, -0.26, base + 0.493, 1.645, 3.294, 0.102, 'a09483')
        trim.box(u, -0.26, base + 0.564, 1.746, 3.348, 0.072, 'd7c8b5')
        trim.box(u, -0.26, base + 0.637, 1.799, 3.406, 0.107, 'c4b7a1')
        trim.box(u, -0.26, base + 0.699, 1.724, 3.294, 0.028, 'd1c5b0')
        for x in (-0.38, 0.38):
            trim.box(u + x, 1.362, base + 0.282, 0.01, 0.012, 0.387, '8e826f')
        for v in (-1.076, -0.26, 0.556):
            trim.box(u + side * 0.770, v, base + 0.276, 0.012, 0.012, 0.386, '918571')

    # Ceiling panels, recessed warm lights, door sills and brass fixings.
    for i in range(3):
        u = (i - 1) * 3.3
        for d in (0.901, 2.061, 3.221, 4.381, 5.541, 6.701):
            trim.box(u, -d, base + 3.196, 3.293, 0.016, 0.022, 'a79d8e')
        for d in (1.64, 5.97):
            metal.box(u, -d, base + 3.169, 0.958, 0.457, 0.055, '938a7e')
            light.box(u, -d, base + 3.132, 0.826, 0.357, 0.022, 'ffeac4')
        metal.box(u, -depth + 0.17, top + 0.009, 2.679, 0.122, 0.024, 'b4a697')
        for s in (-1, 1):
            for j in (0.767, 1.341):
                metal.box(
                    u + s * 0.119,
                    -depth + 0.206,
                    sill + j,
                    0.045,
                    0.099,
                    0.049,
                    'bdb7af',
                )
            metal.box(
                u + s * 0.119,
                -depth + 0.281,
                sill + 1.051,
                0.039,
                0.027,
                0.607,
                'bca683',
            )
            metal.box(
                u + s * 1.30,
                -depth + 0.211,
                sill + 2.027,
                0.087,
                0.038,
                0.221,
                '9a9384',
            )
            metal.box(
                u + s * 0.669, -depth + 0.19, sill + 2.63, 1.267, 0.076, 0.042, '493833'
            )
    for j in (-1.5, -0.5, 0.5, 1.5):
        u = j * 3.3
        for k in range(5):
            trim.box(
                u, -depth + 0.231, sill + 0.42 + 0.47 * k, 0.604, 0.021, 0.014, '645b4d'
            )
        trim.box(u, -depth + 0.225, sill + 0.071, 0.631, 0.046, 0.127, '797063')
        trim.box(u, -3.759, base + 3.196, 0.016, 6.908, 0.022, 'a9a094')
    for side in (-1, 1):
        u = side * 1.65
        metal.box(u, -depth + 0.251, sill + 1.549, 0.284, 0.027, 0.192, '84644a')
        trim.box(u, -depth + 0.271, sill + 1.549, 0.263, 0.016, 0.171, 'e6e0c9')
        for k in range(3):
            metal.box(
                u,
                -depth + 0.286,
                sill + 1.598 - 0.039 * k,
                (0.139, 0.187, 0.164)[k],
                0.014,
                0.015,
                'ac4b36',
            )


def balconies(trim, plants, porcelain, rose):
    """West returns, seen at eye level from the Arts stop.

    Keep the recess of the central portico and the original slab bearing.
    The north ledge has pots, the south has three condensers. Cables, clips
    and the exact locations below the parapet are approximate.
    """
    from court_garden import planter
    from teaching_lane import outside_unit, pipe

    for a, b in ((-16.849, -5.866), (5.862, 15.364)):
        mid = (a + b) * 0.5
        w = b - a
        trim.box(mid, -4.156, 6.91, w, 0.287, 0.783, 'caab94')
        ceramic(porcelain, a, b, 6.177, 7.228, -4.003)
        ceramic(rose, a, b, 6.11, 6.181, -4.001)
        trim.box(mid, -4.129, 7.278, w, 0.413, 0.097, 'af7a68')
        trim.box(mid, -4.147, 7.341, w, 0.424, 0.036, 'cfaf96')
        trim.box(mid, -4.126, 6.095, w, 0.345, 0.097, '99806a')
        # Drip flashing with exposed sections of the service line.
        trim.box(mid, -3.949, 6.73, w, 0.14, 0.067, 'bc9780')
        trim.line((a, -3.938, 6.79), (b, -3.938, 6.79), 0.021, '705f56', 6)
        for u in stations(a + 0.184, b - 0.114, 1.36):
            trim.box(u, -3.958, 6.785, 0.046, 0.134, 0.12, '9b8979')
        for u in stations(a + 0.093, b - 0.116, 1.492):
            trim.box(u, -3.914, 7.28, 0.014, 0.028, 0.086, '865846')
        # Retain the sill run on the parapet between the ground floor piers.
        edge = 15.204 if a > 0 else -16.694
        pipe(trim, edge, -3.928, 2.892, 6.807)
        trim.line((edge, -3.928, 6.807), (edge, -4.356, 7.103), 0.057, 'c7bca8', 8)
    for x in (-6.842, -15.146, -16.036):
        outside_unit(trim, x, -3.601, 6.38, side=1)
    for j, (x, y, size) in enumerate(
        (
            (14.393, -4.986, 1.151),
            (13.558, -4.827, 0.748),
            (12.663, -4.955, 0.84),
            (9.775, -4.746, 0.792),
        )
    ):
        planter(trim, plants, x, y, 6.521, size, tall=j in (0, 3), lime=j == 1)
    # Narrow return pipe and three saddles just clear of the corner tile.
    pipe(trim, -17.2, 3.513, 2.93, 13.405)
    trim.line((-17.2, 3.513, 13.394), (-17.2, 3.144, 13.484), 0.058, 'b6a697', 8)
    # Leave the sightline under the English lettering clear. The fascia
    # runs below the existing front cap, including the return at each side.
    for i in (-1, 1):
        trim.box(i * 5.892, -2.136, 6.67, 0.246, 4.043, 0.274, 'b3a592')
        trim.box(i * 5.918, -2.136, 6.818, 0.324, 4.059, 0.071, 'c2ae97')
    trim.box(0, 0.166, 6.752, 11.925, 0.107, 0.026, '887866')
    trim.box(0, 0.151, 6.122, 11.835, 0.074, 0.031, 'bcaf9e')


def parking(f, deck, trim):
    from court_surfaces import tree_square

    cars, seats = Mesh(), []
    # The two cars by the north wing face across the entrance. Three
    # face the south colonnade. Keep an unobstructed pedestrian route.
    for x, v, a, color, hatch in (
        (10.784, -2.412, 1.585, 'ink', True),
        (10.637, 0.648, 1.562, 'ink', False),
        (-9.49, -0.746, 3.198, 'claret', True),
        (-12.372, -0.622, 3.134, 'pearl', True),
        (-15.154, -0.795, 3.16, 'claret', False),
    ):
        parked_car(cars, seats, deck.height, x, v, a, color, hatch=hatch)
    for u, v in ((3.585, 5.088), (-3.675, 5.284)):
        traffic_cone(trim, u, v, deck.height(u, v))
    roots = []
    for x, y, h in (
        (-24.728, 5.312, 6.684),
        (-18.28, 5.404, 7.095),
        (16.935, 5.246, 6.58),
        (22.86, 5.198, 6.16),
    ):
        level = tree_square(trim, x, y, deck.height(x, y) + 0.186, 1.398, 0.462)
        roots.append(f.tree(x, y, h, 0, level))
    cycles = []
    for sign, us in (
        (-1, (19.81, 20.823, 21.862, 22.99)),
        (1, (18.501, 19.536, 20.57, 21.57)),
    ):
        for k, u in enumerate(us):
            v = 4.744 + (k % 3) * 0.134
            cycles.append(
                deck.parking(
                    f,
                    sign * u,
                    v,
                    math.pi / 2 + (0.086, -0.194, -0.062, 0.187)[k],
                    (4, 2, 1, 3)[k],
                )
            )
    wheels = [
        [[round(x, 5), round(y, 5), h] for a, b, h in car for x, y in (f.xy(a, b),)]
        for car in seats
    ]
    return f.place(cars), wheels, cycles, roots


def arts(scene, b, ground, annex, site):
    f = axes(b)
    pad, trim, metal, light, stone = Mesh(), Mesh(), Mesh(), Mesh(), Mesh()
    deck = forecourt(scene, f, ground, pad, trim)
    entrance(b, deck, stone, trim, metal, light)
    plants, porcelain, rose, details = Mesh(), Mesh(), Mesh(), Mesh()
    balconies(details, plants, porcelain, rose)
    cars, wheels, cycles, roots = parking(f, deck, trim)
    yield (
        'arts-plaza',
        '西门前场与两翼停车场',
        f.place(pad),
        'roads',
        {'GXU_Parking': {'cycles': cycles, 'island': []}},
    )
    yield 'arts-steps', '门廊、花岗岩台阶与石板地面', f.place(stone), 'roads', {}
    yield (
        'arts-trim',
        '石材拼缝与树池',
        f.place(trim),
        'roads',
        {'GXU_CourtTrees': roots},
    )
    f.place(details)
    f.place(porcelain)
    f.place(rose)
    elevations(b, annex, details, porcelain, rose)
    yield 'arts-porcelain', '粉白面砖', porcelain, 'buildings', {}
    yield 'arts-rose', '浅绛窗楣与线脚', rose, 'buildings', {}
    f.place(plants)
    court = Mesh()
    wood = Mesh()
    courtyard(scene, site, ground, court, plants, wood)
    yield from lakeside(scene, annex, ground, plants, wood)
    yield 'arts-wood', '中庭榕树与湖畔常绿乔木树干', wood, 'vegetation', {}
    yield 'arts-wings', '雨棚、压檐与外机', details, 'buildings', {}
    yield 'arts-court', '中庭树池、石凳与方砖', court, 'roads', {}
    yield 'arts-plants', '檐下盆栽、中庭榕荫和湖岸绿篱', plants, 'vegetation', {}
    yield 'arts-entry', '门把、包边与门框', f.place(metal), 'buildings', {}
    yield 'arts-lights', '廊下灯带', f.place(light), 'buildings', {}
    yield 'arts-cars', '东西向和南北向停车位', cars, 'roads', {'GXU_CarSeats': wheels}
