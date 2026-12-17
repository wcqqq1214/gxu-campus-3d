"""South teaching colonnade and the two entrances on Yanshan Road."""

import math
from functools import cache

from campus_parking import parked_car
from court_garden import shrub, solid_step, trough
from court_surfaces import Deck, Frame, grid, rail, stations, tree_square
from entrance_paving import Approach
from geometry import Mesh
from journalism_corner import corner
from journalism_garden import inner


def teaching_wing(scene, frame, z, ground):
    # The 48 and 58 cm landings already exist behind the end column groups.
    # Fill just the centre (below their two corners) rather than covering them.
    ledge = Mesh()
    lo, hi = -29.125, 20.81
    tread = z + 0.10
    ledge.box((lo + hi) / 2, 1.542, tread - 0.262, hi - lo, 3.115, 0.524, 'c3bfb4')
    ledge.box((lo + hi) / 2, 2.984, tread + 0.144, hi - lo, 0.211, 0.29, '999488')
    for i in range(1, 41):
        ledge.box(
            lo + (hi - lo) * i / 41, 1.438, tread + 0.003, 0.012, 2.91, 0.007, '948f82'
        )
    for v in (0.91, 1.86, 2.79):
        ledge.box((lo + hi) / 2, v, tread + 0.003, hi - lo, 0.012, 0.007, '9c988a')
    for x, sign, h in ((lo, 1, 0.48), (hi, -1, 0.38)):
        for i in range(2):
            solid_step(
                ledge,
                x + sign * (0.148 + 0.295 * i),
                1.425,
                tread + h * (2 - i) / 3,
                2.88,
                0.305,
                0.554,
                'a09c91',
                -sign * math.pi * 0.5,
            )
    # Carry the walk all the way to the measured, slightly skew road edge.
    curb = Approach(frame.x, frame.n, frame.angle, scene.objects['roads'], 1.36, 4.2)
    road = Mesh()
    xs = stations(-41.81, 41.81, 0.514)
    ys = [0, 0.19, 0.36, 0.49, 0.68, 0.85, 0.96, 1]

    def level(u, t):
        d, h = curb.kerb(u)
        v = -d * t
        f = z + 0.022 if u > -26 else z + 0.022 - max(0, -26 - u) * 0.042
        return u, v, max(f * (1 - t) + (h + 0.032) * t, ground(*frame.xy(u, v)) + 0.055)

    prev = None
    for t in ys:
        row = [level(x, t) for x in xs]
        if prev:
            for a, b, c, d in zip(prev, prev[1:], row, row[1:]):
                color = (
                    'c4bba9'
                    if t == 1
                    else (
                        'aa8472'
                        if t == 0.19
                        else 'bcb6a8'
                        if round(a[0] * 2) % 3
                        else 'c0b9ac'
                    )
                )
                road.face([a, c, d], color)
                road.face([a, d, b], color)
        prev = row
    deck = Deck(road)
    trees = []
    plants = Mesh()
    for i, u in enumerate((-31.65, -21.52, -11.28, -1.53, 8.26, 18.21)):
        v = -1.973
        h = (
            max(
                deck.height(u + dx, v + dy)
                for dx in (-0.56, 0.56)
                for dy in (-0.56, 0.56)
            )
            + 0.062
        )
        seat = tree_square(ledge, u, v, h, 1.174, 0.36)
        trees.append(
            frame.tree(u, v, 6.67 + i % 3 * 0.47, 1 if i in (0, 2, 5) else 0, seat)
        )
    for i in range(5):
        u = 23.05 + 3.98 * i
        h = deck.height(u, -0.973)
        # The street view shows a low dark green hedge outside the existing
        # raised landing and metal rail, with clear pavement along its length.
        trough(
            ledge, plants, u, -0.993, h, 3.974, 1.016, 0.188, deep=0.255, accent=False
        )
    # West return below the existing second flight at the edge of the road.
    for i in range(7):
        solid_step(
            ledge,
            -38.55,
            -0.159 - 0.312 * i,
            z + 0.58 - 0.156 * (i + 1),
            4.68,
            0.316,
            1.636,
            '96968d',
            math.pi,
        )
    for u in (-40.739, -36.37):
        rail(ledge, (u, 0.055, z + 0.58), (u, -2.029, z - 0.506), step=0.91)
    rail(ledge, (-36.08, 0.145, z + 0.58), (-29.228, 0.145, z + 0.58))
    yield 'south', '新闻教学翼 · 南侧门前步道', frame.place(road), 'roads', {}
    yield (
        'arcade',
        '新闻教学翼 · 柱廊铺石与西梯',
        frame.place(ledge),
        'buildings',
        {'GXU_CourtTrees': trees},
    )
    yield 'south-hedge', '新闻教学翼 · 沿街绿篱', frame.place(plants), 'vegetation', {}


def east_entrance(scene, b, frame, z):
    # Six stone spheres close the corner seen in the southeast approach
    # photograph. Their feet follow the imported road ramp, not the DEM.
    block = next(
        o for o in scene.objects if o.get('landmark') == 'huicui' and o.type == 'MESH'
    )
    entry = b['architecture']['eastStairEntry']
    east, south = entry['east'], entry['south']

    def height(x, y):
        ok, p, _, idx = block.ray_cast((*frame.xy(x, y), z + 1.67), (0, 0, -1))
        if (
            not ok
            or block.data.materials[block.data.polygons[idx].material_index].name
            != 'path'
        ):
            raise ValueError(('Expected news entrance apron', block.name, x, y))
        return p.z

    stone = Mesh()
    for i in range(6):
        x = east + 6.66
        y = south - 0.241 + i * 1.085
        h = height(x, y)
        stone.cylinder(x, y, h + 0.032, 0.198, 0.111, 'a4a49c', 16, 0.166)
        stone.cylinder(x, y, h + 0.094, 0.175, 0.06, 'cac7bc', 16, 0.146)
        stone.ellipsoid(x, y, h + 0.262, 0.196, 0.196, 0.196, 'dfddce', 16, 9)
    # Inlaid strips keep the access lane to the right of the row open.
    for direction in (-1, 1):
        previous = None
        for u in stations(east + 1.37, east + 6.155, 0.32):
            v = south + 2.66 + direction * 2.98
            row = [(u, d, height(u, d) + 0.011) for d in (v - 0.042, v + 0.042)]
            if previous:
                stone.face([previous[0], row[0], row[1], previous[1]], 'debb59')
            previous = row
    for i in range(14):
        u = east - 0.62 - 0.3 * (i + 1)
        v = (south + 5.5 + entry['north']) * 0.5
        stone.box(
            u + 0.252, v, z + (i + 1) * 0.16 + 0.006, 0.027, 2.69, 0.013, '89887f'
        )
    yield (
        'east-stone',
        '新闻教学翼 · 东入口石墩与踏面',
        frame.place(stone),
        'buildings',
        {},
    )


def side_colonnade(scene, frame, z, ground, rear, entry):
    # Continue through the open passage beneath the existing glazed link.
    # The northwest corner of this pavement is kept out of the stair niche.
    pave = Mesh()

    @cache
    def walk(u, v):
        for name in (
            'site-mainwalk--1--2',
            'site-west-walk-grid-2-1',
            'site-west-walk-grid-2-2',
        ):
            ok, p, _, _ = scene.objects[name].ray_cast(
                (*frame.xy(u, v), z + 4), (0, 0, -1)
            )
            if ok:
                return p.z
        return None

    @cache
    def end(v):
        lo, hi = 47.17, 51.31
        if walk(lo, v) is not None or walk(hi, v) is None:
            raise ValueError(('Missing east walk', v, walk(lo, v), walk(hi, v)))
        for _ in range(16):
            mid = (lo + hi) * 0.5
            if walk(mid, v) is None:
                lo = mid
            else:
                hi = mid
        return hi + 0.024, walk(hi + 0.024, v)

    # The recessed glazed facade is hardstanding in the 209° photograph.
    # The pavement stops at the measured north edge of the existing ramp.
    # The two sides have different grades. Carry the small raised end course
    # up to the sidewalk without bridging a gap over the turf.
    threshold = entry['south'] + 12.60
    building = next(
        o for o in scene.objects if o.type == 'MESH' and o.get('landmark') == 'huicui'
    )

    def sill(u):
        ok, p, _, i = building.ray_cast(
            (*frame.xy(u, threshold - 0.012), z + 1.48), (0, 0, -1)
        )
        if (
            not ok
            or building.data.materials[building.data.polygons[i].material_index].name
            != 'path'
        ):
            raise ValueError(('News ramp missing', u))
        return p.z

    # Keep the transverse walk flush with the first tread and the return
    # below the fully glazed east frontage.
    def approach(start, v):
        u, h = end(max(v, -15.842))
        for k in range(15):
            t = k / 14
            x = start + (u - start) * t
            level = z + (0.068 if start < 42 else 0.078)
            y = max(level * (1 - t) + (h + 0.016) * t, ground(*frame.xy(x, v)) + 0.045)
            if v < threshold + 1.766:
                mix = (v - threshold) / 1.766
                y = max(sill(x) * (1 - mix) + mix * y, ground(*frame.xy(x, v)) + 0.024)
            yield x, v, y

    planting = Mesh()
    base = Mesh()
    trees = []

    def return_walk(start, ys):
        prev = None
        for j, v in enumerate(ys):
            row = list(approach(start, v))
            if prev:
                for i, (a, b, c, d) in enumerate(zip(prev, prev[1:], row, row[1:])):
                    color = (
                        'ab7764'
                        if i in (2, 12)
                        else ('bfb7a5' if (i + j) % 3 else 'c6bfac')
                    )
                    pave.face([a, b, d], color)
                    pave.face([a, d, c], color)
                    if j in (1, len(ys) - 1):
                        p, q = (a, b) if j == 1 else (d, c)
                        base.face(
                            [p, (*p[:2], p[2] - 0.64), (*q[:2], q[2] - 0.64), q],
                            '989383',
                        )
            prev = row

    grid(
        pave,
        stations(16.82, 41.82, 0.81),
        stations(rear - 4.91, rear - 0.03, 0.475),
        lambda x, y: z + 0.069,
        lambda x, y: 'b4ac9f' if int(x + y) % 2 else 'bbb5a7',
    )
    # Recessed first riser is 560 mm behind the outside column face.
    grid(
        pave,
        stations(41.205, 41.82, 0.31),
        stations(rear - 0.03, 16.884, 0.39),
        lambda x, y: z + 0.068,
        lambda x, y: 'beb7a9',
    )
    for i in range(14):
        base.box(
            41.81 - 0.597 - i * 0.304,
            rear + 2.72,
            z + 0.1795 + i * 0.17,
            0.028,
            3.065,
            0.011,
            '8d887e',
        )
    return_walk(
        41.82,
        [
            threshold,
            -16.057,
            -15.842,
            *stations(-15.452, rear - 4.91, 0.437),
            *stations(rear - 4.91, 16.884, 0.437)[1:],
        ],
    )
    return_walk(42.85, stations(16.884, 27.901, 0.437))
    deck = Deck(pave)
    for i, v in enumerate((8.26, 18.082, 26.51, -14.014, 1.596)):
        x = 47.567
        h = (
            max(
                deck.height(x + du, v + dv)
                for du in (-0.56, 0.56)
                for dv in (-0.56, 0.56)
            )
            + 0.072
        )
        seat = tree_square(base, x, v, h, 1.227)
        trees.append(frame.tree(x, v, 7.12 + i * 0.45, i % 2, seat))
    for v in (-13.41, -9.18, -4.95, -0.72, 3.51):
        x = 42.747
        for i in range(5):
            y = v + 0.772 * (i - 2)
            h = deck.height(x, y)
            shrub(planting, x, y, h - 0.031, 0.49, 0.73 + 0.047 * (i % 3))
    # Scooters are parked nose in, leaving a pedestrian strip between
    # the two door thresholds and the tree line.
    bikes = []
    for v0, spacing, kinds in (
        (9.739, 0.958, (3, 3, 4, 3, 1, 3, 3, 4)),
        (19.563, 1.054, (3, 4, 3, 2, 3, 3)),
    ):
        for i, kind in enumerate(kinds):
            v = v0 + i * spacing + 0.028 * math.sin(i * 4.7)
            u = 47.51 + 0.139 * math.cos(v * 3.45)
            theta = math.pi + 0.115 + 0.093 * math.sin(2.23 * i)
            bikes.append(deck.parking(frame, u, v, theta, kind))

    cars = Mesh()
    seats = []
    for i, (u, v, tint) in enumerate(
        ((45.969, -10.439, 'ink'), (46.012, -6.693, 'blue'))
    ):
        angle = math.pi * (0.48 + i * 0.024)
        parked_car(cars, seats, deck.height, u, v, angle, tint, hatch=i == 1)
        for dy in (-0.756, 0.756):
            base.box(
                44.298,
                v + dy,
                deck.height(44.298, v + dy) + 0.04,
                0.153,
                0.631,
                0.127,
                '686668',
            )
            base.box(
                44.298,
                v + dy,
                deck.height(44.298, v + dy) + 0.106,
                0.155,
                0.235,
                0.025,
                'dec174',
            )
    world = [[[*frame.xy(u, v), h] for u, v, h in car] for car in seats]
    yield (
        'news-cars',
        '雁山路 · 连廊窗下停放车辆',
        frame.place(cars),
        'roads',
        {'GXU_CarSeats': world},
    )
    yield (
        'passage',
        '雁山路 · 架空通道与台阶外铺地',
        frame.place(pave),
        'roads',
        {'GXU_Parking': {'cycles': bikes, 'island': []}},
    )
    yield (
        'passage-beds',
        '雁山路 · 侧廊树穴和铺地收边',
        frame.place(base),
        'buildings',
        {'GXU_CourtTrees': trees},
    )
    yield (
        'east-hedge',
        '雁山路 · 新闻教学翼东侧绿篱',
        frame.place(planting),
        'vegetation',
        {},
    )


def journalism(scene, b, ground):
    style = b['architecture']
    frame = Frame(*style['origin'], style['angle'])
    x, n = frame.xy(0, style['bounds'][1])
    z = b['elevation']
    yield from teaching_wing(scene, Frame(x, n, frame.angle), z, ground)
    yield from east_entrance(scene, b, frame, z)
    yield from corner(
        scene, frame, z, style['eastStairEntry'], style['bounds'][1], ground
    )
    rear = sum(abs(y) for _, y in style['footprint'][1][:-1]) / 4
    yield from side_colonnade(scene, frame, z, ground, rear, style['eastStairEntry'])
    yield from inner(frame, ground, rear, z, style['eastStairEntry'])
