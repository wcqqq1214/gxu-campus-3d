"""The east steps, lower lawn court and bays of the materials college.

Work in the existing entry frame with u positive south, v positive east.
Positions beyond the documented stairs, parking and planting islands are
photo estimates. Do not invent the lettering obscured by the tree trunk.
"""

import math
import random

from campus_parking import parked_car
from court_garden import cycad, hedge, planter, shrub
from court_surfaces import Frame, flush_grille, lit_surface, tree_square
from geometry import Mesh


def monolith(m, u, v, z):
    """Honey-coloured standing stone next to the low retaining wall."""
    rng = random.Random(11564999)
    m.box(u, v, z - 0.457, 1.437, 2.45, 1.293, '968978')
    for h in (-0.501, -0.217, 0.063):
        m.box(u, v, z + h, 1.451, 2.465, 0.017, '817266')
    for i in (-1, 1):
        m.box(u, v + i * 0.417, z - 0.378, 1.453, 0.014, 1.037, '85776e')
    m.box(u, v, z + 0.217, 1.527, 2.54, 0.145, 'd2c6b2')
    m.box(u, v, z + 0.309, 1.34, 2.423, 0.062, '7e745e')
    rows = []
    n = 37
    hues = ('9c5d29', 'b27130', 'ba8035', 'c89347', 'd3a256', 'dfb662', 'edd397')
    profile = (
        (0.277, 0.423, 0.897, 0.057),
        (0.442, 0.485, 0.951, 0.065),
        (0.607, 0.477, 0.995, 0.095),
        (0.864, 0.436, 1.017, 0.072),
        (1.19, 0.438, 1.052, 0.034),
        (1.354, 0.46, 0.987, -0.006),
        (1.63, 0.473, 0.938, -0.047),
        (2.061, 0.457, 0.893, -0.049),
        (2.337, 0.37, 0.773, -0.084),
        (2.673, 0.304, 0.608, -0.116),
        (2.838, 0.287, 0.531, -0.15),
        (3.09, 0.215, 0.382, -0.163),
        (3.24, 0.176, 0.233, -0.194),
        (3.294, 0.071, 0.106, -0.211),
    )
    samples = []
    for low, high in zip(profile, profile[1:]):
        samples.extend(
            [low, tuple((a + b) / 2 for a, b in zip(low, high, strict=True))]
        )
    samples.append(profile[-1])
    for i, (h, a, b, t) in enumerate(samples):
        row = []
        for j in range(n):
            angle = math.tau * (j + 0.034 * i) / n
            stratum = (
                1
                + 0.061 * math.sin(4 * angle - 0.64 * h)
                + 0.041 * math.sin(10 * angle + 0.925 * h)
                + rng.uniform(-0.031, 0.032)
            )
            row.append(
                (
                    u + a * stratum * math.cos(angle),
                    v + t + b * stratum * math.sin(angle),
                    z + h + rng.uniform(-0.023, 0.023),
                )
            )
        if rows:
            old = rows[-1]
            for j in range(n):
                shade = min(
                    5,
                    max(
                        0,
                        round(
                            2.7
                            + 0.72 * math.sin(2.27 * j + 0.39 * i)
                            + 0.6 * math.sin(0.355 * i)
                            + rng.uniform(-0.54, 0.624)
                        ),
                    ),
                )
                if j in (0, 3, 11, 14, 23, 33) and i > 1:
                    shade = 5 if j % 2 else 4
                m.face([old[j - 1], old[j], row[j]], hues[shade])
                m.face(
                    [old[j - 1], row[j], row[j - 1]],
                    hues[shade + int(rng.random() > 0.58)],
                )
        rows.append(row)
    m.face(row, hues[5])
    # Narrow lighter seams visible in the ridged side of the stone.
    for j in (7, 9, 11, 25, 27, 28):
        for i in range(2, len(rows) - 2):

            def pt(k, f):
                a, b = rows[k][j], rows[k][j - 1]
                x, y, h = [p + (q - p) * f for p, q in zip(a, b)]
                return x + (x - u) * 0.015, y + (y - v) * 0.012, h

            m.face(
                [pt(i, 0.154), pt(i, 0.008), pt(i + 1, 0.006), pt(i + 1, 0.189)],
                'e9c783' if j % 2 else '965c2b',
            )


def globe_fixture(m, lamps, u, v, z):
    m.cylinder(u, v, z + 0.211, 0.123, 0.46, '9c9c8f', 10, 0.11)
    m.cylinder(u, v, z + 1.895, 0.068, 3.237, 'babcb6', 9, 0.049)
    for i in range(5):
        angle = i * math.pi / 2
        x, y = u + 0.306 * math.cos(angle), v + 0.306 * math.sin(angle)
        h = z + 3.522
        if i == 4:
            x, y = u, v
            h += 0.35
        m.line((u, v, z + 3.311), (x, y, h), 0.027, 'a4a29a', 6)
        m.cylinder(x, y, h, 0.085, 0.118, 'aaa8a0', 8, 0.098)
        ring = None
        for j in range(7):
            t = 0.056 + j * (math.pi - 0.112) / 6
            d = 0.17 * math.sin(t)
            current = [
                (
                    x + d * math.cos(k * math.tau / 9),
                    y + d * math.sin(k * math.tau / 9),
                    h + 0.202 - 0.17 * math.cos(t),
                )
                for k in range(9)
            ]
            if ring:
                for k in range(9):
                    lamps.face(
                        [ring[k - 1], ring[k], current[k], current[k - 1]], 'f1efde'
                    )
            ring = current


def bays(frame, top):
    m = Mesh()
    seated = []
    # Shorter vehicles on the taper. The north tyres are split between the
    # road-owned and the tower-owned portions of the same grass pavers.
    for w, v, a, color, hatch in [
        (-22.83, 18.42, -0.021, 'silver', False),
        (-22.84, 15.935, 0.016, 'blue', True),
        (-22.875, 13.423, 0.02, 'pearl', False),
        (18.61, 8.12, math.pi - 0.014, 'ink', True),
        (18.62, 4.838, math.pi + 0.021, 'silver', False),
    ]:
        x, n = frame.xy(w, v)
        parked_car(
            m, seated, top, x, n, frame.angle + math.pi / 2 + a, color, hatch=hatch
        )
    yield (
        'materials-cars',
        '两段植草砖停车坪 · 静置车辆',
        m,
        'roads',
        {'GXU_CarSeats': seated},
    )


def steps(stone, light, plants, p, z):
    lower = p['landscape']['lowerFlight']
    for d, low, high, width, n, tread in (
        (
            lower['toe'],
            lower['baseHeight'],
            p['baseHeight'],
            lower['width'],
            lower['risers'],
            lower['tread'],
        ),
        (
            p['toe'],
            p['baseHeight'],
            p['platformHeight'],
            p['platformWidth'],
            p['outerRisers'],
            p['tread'],
        ),
        (
            p['innerStart'],
            p['platformHeight'],
            p['doorLandingHeight'],
            p['stairWidth'],
            p['innerRisers'],
            p['tread'],
        ),
    ):
        count = round(width / 1.18)
        for i in range(n):
            v = -d - i * tread
            h = z + low + (high - low) * (i + 1) / n
            stone.box(0, v - 0.008, h - 0.015, width - 0.048, 0.033, 0.033, 'd1c7b4')
            for band in (0.045, 0.082):
                stone.box(0, v - band, h + 0.005, width - 0.095, 0.016, 0.01, '898578')
            for j in range(1, count):
                w = width * (j / count - 0.5)
                stone.face(
                    [
                        (w - 0.006, v - tread, h + 0.007),
                        (w + 0.006, v - tread, h + 0.007),
                        (w + 0.006, v - 0.104, h + 0.007),
                        (w - 0.006, v - 0.104, h + 0.007),
                    ],
                    '958f83',
                )

    # The inner flight stays open under the two transverse canopy beams.
    # Embed the warm line lamps and stops in their actual undersides.
    cover = p['canopy']
    ceiling = z + cover['topHeight'] - cover['thickness']
    for t in (0.33, 0.66):
        v = cover['frontOffset'] - t * cover['depth']
        for i in range(-3, 4):
            w = i * cover['width'] / 7
            stone.box(w, v, ceiling - 0.016, 0.962, 0.158, 0.064, '34393a')
            light.box(w, v, ceiling - 0.053, 0.891, 0.085, 0.021, 'fff3cb')
    for side in (-1, 1):
        for i in range(2):
            planter(
                stone,
                plants,
                side * 5.302,
                -3.431 - i * 1.361,
                z + p['platformHeight'],
                1.15 - i * 0.235,
                lime=True,
                tall=i == 0,
            )
        for depth in (1.30, 7.10):
            x = side * 4.5
            for h, r in ((0.061, 0.361), (0.491, 0.363), (0.533, 0.341), (1.76, 0.336)):
                stone.cylinder(
                    x, -depth, z + p['platformHeight'] + h, r, 0.044, '8f9794', 16
                )
    for v in (
        0.671,
        -0.156,
        -0.983,
        -1.81,
        -2.637,
        -3.464,
        -4.291,
        -5.118,
        -5.945,
        -6.772,
    ):
        stone.box(0, v, z + p['platformHeight'] + 0.007, 11.66, 0.017, 0.011, 'a9a595')


def planting(frame, stone, greens, light, sample):
    trees = []

    # A paired shadow over the east pavement, leaving the full central flight
    # and the change of direction at the head of the side steps unobstructed.
    def terrace(u, v):
        return sample(u, v, {'stone'})

    for x, y, h in (
        (-15.031, 17.171, 8.82),
        (-12.657, 21.267, 9.41),
        (13.219, 19.752, 9.65),
    ):
        seat = flush_grille(stone, x, y, terrace, 0.678)
        trees.append(frame.tree(x, y, h, 0, seat))
    for u, v in ((-11.964, 12.815), (11.92, 7.326)):
        globe_fixture(stone, light, u, v, terrace(u, v))

    # Keep the original chamfers and crossing of the lower walk. All planting
    # reads its own surface. Half this lawn belongs to the adjoining road.
    def rooted(x, y):
        return sample(x, y, {'grass'})

    for x, y, h, kind in ((-22.205, 9.272, 7.8, 1), (-15.18, 9.919, 6.93, 1)):
        seat = tree_square(stone, x, y, rooted(x, y) + 0.141, 1.077)
        trees.append(frame.tree(x, y, h, kind, seat))
    for line, lime in (
        (
            [
                (-24.63, 11.205),
                (-24.5, 8.942),
                (-23.81, 8.005),
                (-22.661, 7.762),
                (-20.268, 8.115),
            ],
            True,
        ),
        ([(-24.36, 11.41), (-21.112, 11.48)], False),
        ([(-16.19, 8.189), (-14.33, 8.586), (-13.795, 9.26), (-13.712, 11.647)], True),
    ):
        hedge(
            greens,
            [(x, y, rooted(x, y) - 0.016) for x, y in line],
            0.776,
            0.612 if lime else 0.733,
            lime=lime,
        )
    for i, (x, y) in enumerate(
        ((-23.536, 10.269), (-20.981, 9.352), (-15.722, 11.332))
    ):
        cycad(greens, x, y, rooted(x, y) - 0.04, 1.167 + i * 0.071)
    for i in range(6):
        x = -23.6 + i * 0.386
        shrub(greens, x, 10.947, rooted(x, 10.947), 0.342, 0.347, lime=True)
    return trees


def materials(scene, b, ground):
    spec = next(e for e in b['form']['entrances'] if 'recessedStairEntry' in e)
    frame = Frame(*spec['center'], -math.radians(spec['bearing']))
    supports = [scene.objects[b['name']], scene.objects['roads']]

    def top(x, y, surfaces=frozenset(['materialsGrassPaver', 'entryGrassPaver'])):
        h = max(lit_surface(o, x, y, surfaces) for o in supports)
        if not math.isfinite(h):
            raise ValueError(('Check the materials approach', x, y, surfaces))
        return h

    def sample(w, v, materials):
        return top(*frame.xy(w, v), materials)

    yield from bays(frame, top)
    stone, green, lights = Mesh(), Mesh(), Mesh()
    # The sloping bank also carries a separately modelled red footway.
    # Check the whole plinth and a 16 cm clearance envelope, not its centre.
    x, y = -18.886, 21.856
    walk = scene.objects['site-west-walk-grid-1-2']
    for i in range(-6, 7):
        for j in range(-10, 11):
            if math.isfinite(
                lit_surface(walk, *frame.xy(x + i * 0.155, y + j * 0.145))
            ):
                raise ValueError('Monolith intrudes on the north walk')
    monolith(stone, x, y, 2.423)
    for i in range(6):
        u, v = x - 0.785, y + 0.825 - i * 0.292
        shrub(
            green, u, v, ground(*frame.xy(u, v)) - 0.042, 0.232, 0.279, lime=i % 2 == 0
        )
    trees = planting(frame, stone, green, lights, sample)
    steps(stone, lights, green, spec['recessedStairEntry'], b['elevation'])
    yield (
        'materials-east',
        '东门 · 景石、花池、格栅与踏步',
        frame.place(stone),
        'buildings',
        {'GXU_CourtTrees': trees},
    )
    yield (
        'materials-planting',
        '下层小径 · 修剪绿篱与苏铁',
        frame.place(green),
        'vegetation',
        {},
    )
    yield (
        'materials-lights',
        '台地组灯与格栅雨棚灯带',
        frame.place(lights),
        'buildings',
        {},
    )
