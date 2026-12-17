"""The computing arcade, research wing, and grass-grid parking on the north.

The campus gallery shows the paving, bicycles and line of palms, viewed from
the opposite side of the lane. Keep the current road and its drains intact.
Planting quantities, bikes and parked cars are indicative.
"""

import math

from campus_parking import parked_car
from computer_site import CENTER_X, COURT_Z, NORTH, TOE, WIDTH
from court_garden import cycad, hedge, shrub, trough
from court_surfaces import (
    Deck,
    Frame,
    existing_deck,
    lit_surface,
    skirt,
    stations,
    tree_square,
)
from entrance_paving import Approach
from geometry import Mesh


def parking(scene, ground, trim, cars):
    street = Approach(0, -721, 0, scene.objects['roads'], 4, 9)
    verge = scene.objects['paving-campus-verge-m1-m3']
    bays, seats = Mesh(), []
    # Leave gaps for the avenue trees and the two installed streetlights.
    for west, count, fill in (
        (-246.48, 3, [(0, 'ink', False, 3.19), (2, 'pearl', False, 3.116)]),
        (-225.83, 2, [(0, 'blue', True, 0.037)]),
    ):
        width = 2.778 * count
        length = 5.256
        lot = Mesh()

        def surface(x, t):
            d, h = street.kerb(x)
            y = -721 - d + t
            # The back edge falls away east of the nearby shade tree. Form
            # one gentle crossfall before returning the grass down the kerb.
            z = max(
                h + 0.024 + 0.006 * t,
                ground(x, y) + 0.056,
                lit_surface(verge, x, y) + 0.041,
            )
            return x, y, z

        xs = stations(west, west + width, 0.48)
        ts = stations(0, length, 0.434)
        for a, b in zip(xs, xs[1:]):
            for t, f in zip(ts, ts[1:]):
                quad = [(a, t), (b, t), (b, f), (a, f)]
                for face in ((0, 1, 2), (0, 2, 3)):
                    coords = [quad[i] for i in face]
                    lot.face(
                        [surface(*pt) for pt in coords],
                        'entryGrassPaver',
                        [
                            (0.196 + 0.605 * t / length, 0.24 + (x - west) / 18.17)
                            for x, t in coords
                        ],
                    )
        # Mesh.extend remaps any generated UV indices into the combined object.
        bays.extend(lot)
        deck = Deck(lot)
        outline = [surface(xs[-1], t) for t in ts]
        outline.extend(surface(x, length) for x in reversed(xs[:-1]))
        outline.extend(surface(west, t) for t in reversed(ts[:-1]))
        skirt(trim, outline, 0.807)
        for a, b in zip(outline, outline[1:]):
            x, n, z = [(u + v) / 2 for u, v in zip(a, b, strict=True)]
            angle = math.atan2(b[1] - a[1], b[0] - a[0])
            trim.box(
                x,
                n,
                z + 0.023,
                math.dist(a[:2], b[:2]) - 0.006,
                0.122,
                0.149,
                'c4c2b3',
                angle,
            )
        for i, color, hatch, heading in fill:
            x, n, _ = surface(west + 2.778 * (i + 0.5), 2.625)
            parked_car(cars, seats, deck.height, x, n, heading, color, hatch=hatch)
    yield 'computing-pavers', '校道北侧 · 两段植草砖停车坪', bays, 'roads', {}
    yield (
        'computing-cars',
        '校道北侧 · 停放车辆',
        cars,
        'roads',
        {'GXU_CarSeats': seats},
    )


def bike_court(scene):
    apron = existing_deck(scene.objects['site-computer-north'], {'path'})
    paved, detail = Mesh(), Mesh()
    groups = [(-233.702, 7), (-216.176, 8)]
    for start, count in groups:
        end = start + count * 1.081
        front, back = TOE + 0.73, TOE + 3.284
        apron.stripe(
            paved,
            (start, (front + back) / 2),
            (end, (front + back) / 2),
            back - front,
            '827e74',
            0.026,
        )
    deck = Deck(paved)
    frame = Frame(0, 0, 0)
    cycles = []
    for start, count in groups:
        a, b = TOE + 0.795, TOE + 3.22
        for i in range(count + 1):
            x = start + 1.081 * i
            if i < count and i not in ((2, 5) if count == 7 else (1, 4)):
                v = (a + b) / 2 + 0.111 * math.cos(i + count)
                angle = (0.5 if i % 4 else -0.5) * math.pi + 0.092 * math.sin(x * 3.668)
                cycles.append(
                    deck.parking(
                        frame, x + 0.552, v, angle, (3, 2, 4, 0, 3, 1, 4, 0)[i]
                    )
                )
            if i == 0 or i == count:
                x += 0.036 if i == 0 else -0.036
            deck.stripe(detail, (x, a), (x, b), 0.058, 'e1deca')
        for v in (a, b):
            deck.stripe(
                detail,
                (start + 0.065, v),
                (start + count * 1.081 - 0.065, v),
                0.061,
                'dfdbc5',
            )
    # Double stone edgings lead towards the asymmetric main doors.
    for x in (-225.17, -218.58):
        for sign, w in ((1, 0.164), (-1, 0.048)):
            q = x + sign * 0.084
            apron.stripe(detail, (q, TOE + 0.108), (q, -733.984), w, '99978b', 0.017)
    yield (
        'computing-bikes',
        '门廊两侧 · 非机动车停放区',
        paved,
        'roads',
        {'GXU_Parking': {'cycles': cycles, 'island': []}},
    )
    yield 'computing-inlays', '车位分隔线与门厅石带', detail, 'roads', {}


def sidewalks(scene, ground, trim):
    """A shaded western walk bends to the lane. The east walk reaches the bridge road."""
    apron = scene.objects['site-computer-north']
    verges = scene.objects['paving-campus-verge-m1-m3']
    street = scene.objects['roads']
    west, east = CENTER_X - WIDTH / 2, CENTER_X + WIDTH / 2
    a, b, c = -261.03, -257.68, -740.76
    walk = Mesh()
    first = Approach(0, c, math.pi, street, 5.3, 11)
    end = Approach(-195, 0, math.pi / 2, street, 2, 11)

    def west_height(x, n):
        t = max(0, min(1, (x + 241) / (west + 241)))
        threshold = lit_surface(apron, west + 0.005, n)
        h = ground(x, n) + 0.075
        return (1 - t) * h + t * (threshold + 0.022)

    def middle(x, t):
        d, z = first.kerb(-x)
        y = c + d * t
        z = (1 - t) * west_height(x, c) + t * (z + 0.019)
        return x, y, max(z, lit_surface(verges, x, y) + 0.016, ground(x, y) + 0.051)

    def side(t, n):
        d, z = end.kerb(n)
        x = east - 0.014 + t * (-195 + d - east + 0.014)
        h = lit_surface(apron, east - 0.009, n) + 0.021
        # Carry the paved grade across the steep grass shoulder. The eastern
        # end crosses a bank on the inside of the bridge road.
        return (
            x,
            n,
            max(
                h + (z + 0.019 - h) * t,
                ground(x, n) + 0.04,
                lit_surface(verges, x, n) + 0.016,
            ),
        )

    def path(us, vs, fn, edges):
        rows = [[fn(u, v) for u in us] for v in vs]
        for j, (old, new) in enumerate(zip(rows, rows[1:])):
            for i, (p, q, r, s) in enumerate(zip(old, old[1:], new, new[1:])):
                tint = ('bdb8a9', 'c6c1b3', 'c4bfb3', 'c1bbad')[
                    (3 * i + 2 * j + i * j) % 4
                ]
                if (
                    's' in edges
                    and j == 0
                    or 'n' in edges
                    and j == len(rows) - 2
                    or 'w' in edges
                    and i == 0
                    or 'e' in edges
                    and i == len(old) - 2
                ):
                    tint = 'a6a194'
                walk.face([p, q, s], tint)
                walk.face([p, s, r], tint)
        for key, line in [
            ('s', rows[0]),
            ('n', rows[-1][::-1]),
            ('w', [r[0] for r in rows[::-1]]),
            ('e', [r[-1] for r in rows]),
        ]:
            if key in edges:
                skirt(trim, line, 0.88)

    xx = stations(a, b, 0.58)
    yy = stations(-743.18, c, 0.54)

    def cross(x, y):
        return x, y, west_height(x, y)

    path(xx, yy, cross, 'sw')
    path(stations(b, west + 0.013, 0.58), yy, cross, 'sn')
    path(xx, stations(0, 1, 0.068), middle, 'we')
    path(stations(0, 1, 0.024), stations(-745.51, -742.87, 0.47), side, 'sn')
    return walk


def side_beds(ground, trim, leaves):
    """A palm row at the research wing and clipped hedges below the tall pink pier."""
    trees = []

    def border(line, width, height, lime=False, flowers=False):
        path = []
        for a, b in zip(line, line[1:]):
            for t in stations(0, 1, 1 / math.dist(a, b))[:-1]:
                x, y = (p * (1 - t) + q * t for p, q in zip(a, b))
                path.append((x, y, ground(x, y) - 0.025))
        path.append((*line[-1], ground(*line[-1]) - 0.025))
        hedge(leaves, path, width, height, lime=lime, flowers=flowers)

    border(
        [(-256.94, -744.27), (-240.06, -744.27), (-239.14, -744.8), (-239.14, -747)],
        0.94,
        0.742,
        flowers=True,
    )
    border([(-256.94, -745.08), (-241.1, -745.08)], 0.728, 0.53, True)
    border([(-256.73, -739.88), (-239.59, -739.88)], 0.803, 0.54, True)
    border([(-247.3, -737.01), (-250.55, -737.01), (-250.55, -738.15)], 0.94, 0.704)
    border(
        [
            (-205.45, -746.39),
            (-195.88, -746.39),
            (-195.61, -746.73),
            (-195.62, -748.29),
        ],
        0.92,
        0.698,
        flowers=True,
    )
    border([(-204.11, -747.282), (-196.7, -747.282)], 0.742, 0.43, True)
    border(
        [(-199.91, -741.95), (-196.1, -741.95), (-195.36, -741.16), (-195.36, -734.84)],
        0.72,
        0.579,
        True,
    )
    for i, (x, y, h, kind) in enumerate(
        [
            (-254.63, -746.53, 11.2, 2),
            (-249.15, -746.53, 10.4, 2),
            (-243.31, -746.53, 11, 2),
            (-255.09, -737.6, 8.1, 1),
            (-246.71, -738.49, 8.7, 2),
            (-240.15, -735.65, 11.3, 2),
            (-202.13, -748.392, 7.1, 1),
            (-197.08, -737.82, 8.3, 0),
            (-202.35, -740.71, 7.8, 1),
        ]
    ):
        z = (
            max(ground(x + u, y + v) for u in (-0.62, 0.62) for v in (-0.62, 0.62))
            + 0.086
        )
        seat = tree_square(trim, x, y, z, 1.256)
        trees.append([round(f, 5) for f in (x, y, h, kind, seat)])
        for j in range(4):
            dx, dy = (-0.33 if j % 2 else 0.33), (-0.33 if j < 2 else 0.33)
            shrub(leaves, x + dx, y + dy, seat - 0.008, 0.191, 0.23, lime=i % 2 == 1)
    for i, (x, y) in enumerate(
        [(-205.02, -747.66), (-198.46, -748.31), (-241.19, -746.35), (-251.81, -746.32)]
    ):
        cycad(leaves, x, y, ground(x, y) - 0.031, 1.48 + i * 0.066)
    return trees


def colonnade(trim, foliage, light):
    """Recessed sill, lobby threshold, four limestone drums, and soffit lights."""
    z = COURT_Z + 0.7
    mid = CENTER_X - 1.325
    for x in (-232.57, -224.55, -216.54, -208.52):
        for h, r, d, tone in (
            (0.085, 0.518, 0.033, 'b6ab96'),
            (0.225, 0.49, 0.023, '998e7c'),
            (0.33, 0.454, 0.028, 'd7cdb6'),
            (3.088, 0.485, 0.047, 'c5bda9'),
        ):
            trim.cylinder(x, NORTH + 3.06, z + h, r, d, tone, 20)
        for i in range(20):
            a = (i + 0.5) * math.tau / 20
            trim.box(
                x + 0.425 * math.cos(a),
                NORTH + 3.06 + 0.425 * math.sin(a),
                z + 1.712,
                0.011,
                0.011,
                2.701,
                'acaa9e',
                a,
            )
    for i in range(4):
        y = TOE - 0.34 * i
        h = z - 0.175 * i
        for d in (0.044, 0.089):
            trim.box(CENTER_X, y - d, h + 0.004, WIDTH - 0.019, 0.014, 0.008, '868377')
        for j in range(-10, 11):
            trim.box(
                CENTER_X + j * 1.296, y - 0.2, h + 0.004, 0.008, 0.227, 0.008, 'a4a299'
            )
    for i in range(-15, 16):
        trim.box(
            CENTER_X + i * 0.862, NORTH + 1.489, z + 0.005, 0.011, 2.94, 0.01, '767168'
        )
    for i in range(1, 4):
        trim.box(
            CENTER_X,
            NORTH + i * 0.722,
            z + 0.006,
            WIDTH - 0.012,
            0.013,
            0.009,
            '767168',
        )
    # The existing door sits behind the four-column facade.
    for sign in (-1, 1):
        trim.box(
            mid + sign * 2.347, NORTH - 0.962, z + 0.098, 1.44, 0.085, 0.173, '696e6f'
        )
        for h in (0.989, 1.046):
            trim.box(
                mid + sign * 1.556, NORTH - 0.961, z + h, 2.684, 0.013, 0.023, 'aeafa3'
            )
        trim.box(
            mid + sign * 3.103, NORTH - 0.423, z + 1.522, 0.049, 1.034, 3.053, '868476'
        )
        for h in (0.131, 1.994, 2.523):
            trim.box(
                mid + sign * 1.019, NORTH - 0.97, z + h, 0.066, 0.133, 0.157, '8d8b82'
            )
        trough(
            trim,
            foliage,
            mid + sign * 4.247,
            NORTH + 1.008,
            z,
            1.411,
            0.899,
            0.416,
            deep=0.145,
        )
    # Keep the bronze sill under the inscriptions, clear of the letter faces.
    trim.box(CENTER_X, NORTH + 3.586, COURT_Z + 4.105, 14.881, 0.053, 0.028, '916d37')
    for x in (-234, -230, -226, -222, -218, -214, -210):
        trim.box(x, NORTH + 1.69, COURT_Z + 3.907, 0.47, 0.47, 0.054, '686960')
        light.box(x, NORTH + 1.69, COURT_Z + 3.876, 0.369, 0.369, 0.026, 'fff3cc')
    for x in (-232, -229.8, -227.6, -217.8, -210.5):
        for h in (2.199, 3.081):
            trim.box(x, NORTH + 0.087, COURT_Z + h, 0.242, 0.035, 0.014, '83622e')


def computing(scene, b, ground):
    assert b['id'] == 'way/759129514'
    trim, cars, foliage, light = Mesh(), Mesh(), Mesh(), Mesh()
    yield from parking(scene, ground, trim, cars)
    yield from bike_court(scene)
    yield (
        'computing-walks',
        '计算机学院与研究所 · 两翼树下步道',
        sidewalks(scene, ground, trim),
        'roads',
        {},
    )
    trees = side_beds(ground, trim, foliage)
    colonnade(trim, foliage, light)
    yield 'computing-beds', '北门及研究所 · 棕榈、花境及条篱', foliage, 'vegetation', {}
    yield (
        'computing-entrance',
        '北门 · 石材收边、门廊和树池',
        trim,
        'buildings',
        {'GXU_CourtTrees': trees},
    )
    yield 'computing-lights', '北门 · 檐下方灯', light, 'buildings', {}
