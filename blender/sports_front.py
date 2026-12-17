"""Sports college and the adjoining, separately mapped training hall.

Street stations sportsCorner and sportsSouthWindows locate the porch,
plinth and bike racks. sportsEastStreet and sportsWingDoor308 show the
palm group and two concrete approaches separated by turf along the east.
Coping, grades, positions of loose objects and planted species are inferred.
"""

import math

from campus_parking import parked_car
from college_facades import wall_frame
from court_garden import planter, seed, shrub, traffic_cone
from court_surfaces import Deck, Frame, lit_surface, panel, stations, tree_square
from geometry import Mesh

WORLD = Frame(0, 0, 0)
PAVERS = ('bc9a86', 'bc9e8a', 'b99783', 'ba9989', 'bd9b87')
CAST = ('b6afa1', 'b3ad9d', 'b7b0a4', 'b2ae9f')
DRIVE = ('9f9c93', '9b9a92', '9d9c94', '9e9d94', 'a39e94')


def forecourt(scene, ring, ground, stone):
    walk = scene.objects['site-mainwalk--1--1']
    slab = Mesh()
    # Join the south walk on the building side of its back curb. The
    # northern edge turns along the diagonal entrance to the parking bay.
    a, b, c = ring[1:4]
    edge_x = (-185.98, -171.67, b[0], a[0], -159.96, -154.12, -151.16)
    back = (
        -440.672,
        -440.572,
        b[1] + 0.064,
        a[1] + 0.064,
        -434.428,
        -434.428,
        -437.421,
    )
    for j, (x0, x1) in enumerate(zip(edge_x, edge_x[1:])):
        xs = stations(x0, x1, 0.572)
        ys = stations(0, 1, 0.084)

        def line(x):
            south = -444.15 + (0.006 if x < -171.67 else 0.2539) * (x + 171.67) - 0.097
            cap = lit_surface(walk, x, south)
            if not 1 < cap < 2:
                raise ValueError(('Check sports sidewalk alignment', x, south, cap))
            north = back[j] + (back[j + 1] - back[j]) * (x - x0) / (x1 - x0)
            sill = 1.105 + max(0, x + 165.94) * 0.0106
            return south, cap + 0.018, north, max(sill, ground(x, north) + 0.036)

        lines = {x: line(x) for x in xs}

        def at(x, t):
            south, z, north, h = lines[x]
            n = south + t * (north - south)
            return x, n, max(z + t * (h - z), ground(x, n) + 0.026)

        def finish(i, k, p, q):
            group = PAVERS if j < 2 else CAST if j == 2 else DRIVE
            if j < 2 and k in (1, 10):
                return 'a38271'
            return group[(i * 13 + k * 7 + i * k) % len(group)]

        panel(slab, stone, xs, ys, at, finish, depth=0.523)
    return slab, Deck(slab)


def parking(deck, stone, cars, roots):
    for x, n, h in [(-178.406, -443.297, 9.433), (-169.272, -442.642, 10.61)]:
        level = deck.height(x, n)
        top = tree_square(stone, x, n, level + 0.121, 1.257, 0.388)
        roots.append(WORLD.tree(x, n, h, 0, top))

    rng = seed(-160.81, -436.28)
    cycles = []
    for x, n, k in [
        (-184.91, -441.968, 5),
        (-175.342, -441.924, 4),
        (-168.017, -441.743, 2),
    ]:
        for i in range(k):
            cycles.append(
                deck.parking(
                    WORLD,
                    x + i * 0.96,
                    n + rng.uniform(-0.076, 0.053),
                    rng.choice([1.57, 4.712]) + rng.uniform(-0.067, 0.119),
                    rng.randrange(5),
                )
            )
    seats = []
    parked_car(cars, seats, deck.height, -156.573, -437.824, -1.563, 'silver')
    return cycles, seats


def porch(frame, z, stone, metal, plants, lights):
    entry, leaves, edges, light = Mesh(), Mesh(), Mesh(), Mesh()
    # Existing bronze doors are set well behind the cream returns. Keep
    # the centre line free and mount the name board under the right pier.
    for side in (-1, 1):
        entry.box(1.38 * side, 1.382, z + 1.166, 0.069, 0.041, 2.238, '909593')
        entry.box(1.38 * side, 1.359, z + 1.178, 0.019, 0.023, 2.223, 'b4b6ad')
        for i in range(6):
            u = side * (1.452 + 0.136 * i)
            for h in (0.42, 1.22, 1.94):
                for sign in (-1, 1):
                    entry.line(
                        (u, 1.218, z + h - 0.201 * sign),
                        (u + side * 0.132, 1.217, z + h + 0.201 * sign),
                        0.011,
                        '93948b',
                        5,
                    )
        entry.box(side * 0.682, 1.487, z + 1.304, 1.248, 0.05, 0.091, '91a9a4')
        entry.box(side * 0.682, 1.483, z + 1.371, 1.248, 0.045, 0.017, 'b4c5bf')
        for h in (0.153, 2.293):
            entry.box(side * 0.682, 1.418, z + h, 1.293, 0.04, 0.053, '9b9f98')
        # Dark stone skirts in the same corner bays seen from the south.
        edges.box(side * 2.99, -0.056, z - 0.092, 1.302, 0.143, 0.513, '565456')
        edges.box(side * 2.99, -0.069, z + 0.179, 1.313, 0.186, 0.044, '888178')
        entry.cylinder(side * 1.172, 0.636, z + 2.911, 0.167, 0.067, '60605b', 12)
        light.cylinder(side * 1.172, 0.636, z + 2.876, 0.14, 0.019, 'ffeac4', 12)
    # A folded notice board and glazed planter, set on the porch floor.
    planter(edges, leaves, -1.864, 0.356, z + 0.043, 1.111, tall=True)
    for u in (1.583, 2.127):
        entry.line((u, -0.298, z + 0.039), (u, 0.086, z + 1.161), 0.021, '795a37', 6)
        entry.line((u, 0.411, z + 0.039), (u, 0.086, z + 1.161), 0.021, '725333', 6)

    def board(u, v, a, b, depth, col):
        entry.face(
            [
                (x, 0.086 + (y - 1.161) * 0.342 - depth, z + y)
                for x, y in ((u, a), (v, a), (v, b), (u, b))
            ],
            col,
        )

    board(1.491, 2.229, 0.266, 1.161, 0.023, 'b38149')
    board(1.527, 2.193, 0.302, 1.125, 0.038, 'a13727')
    board(1.605, 2.114, 1.008, 1.041, 0.047, 'e4c28c')
    for i in range(5):
        h = 0.879 - 0.086 * i
        board(1.604, 1.929 + 0.125 * math.cos(i * 2.8), h, h + 0.019, 0.046, 'd5a468')
    # Protect the leading edges of the two original stone steps.
    for y, h, w in ((-0.465, 0.04, 4.632), (-0.819, -0.095, 4.752)):
        for i in (0, 1):
            edges.box(
                0, y + 0.052 + 0.038 * i, z + h + 0.006, w, 0.021, 0.014, '85867e'
            )
    for part, src in [
        (stone, edges),
        (metal, entry),
        (plants, leaves),
        (lights, light),
    ]:
        part.extend(frame.place(src))


def palms(ground, stone, plants, roots):
    for j, (x, n, h) in enumerate(
        [
            (-158.168, -426.184, 6.31),
            (-154.885, -423.16, 11.79),
            (-151.521, -426.251, 12.567),
            (-151.112, -420.355, 10.415),
        ]
    ):
        z = ground(x, n)
        stone.cylinder(x, n, z - 0.042, 0.719, 0.253, '797158', 14, 0.625)
        stone.cylinder(x, n, z + 0.075, 0.553, 0.058, '63533d', 13)
        roots.append(WORLD.tree(x, n, h, 2, z + 0.104))
        for i in range(3):
            a = (i + 0.41 * j) * math.tau / 3
            shrub(
                plants,
                x + 0.375 * math.cos(a),
                n + 0.375 * math.sin(a),
                z + 0.094,
                0.216,
                0.246 + 0.084 * (i % 2),
                lime=(j + i) % 2 == 0,
            )
    # Thin grass curb under the existing sports sculpture. The twin rings
    # and the bronze sweep already belong to the source building.
    border = Frame(-156.0, -431.0, math.radians(52))
    for i in range(13):
        a = math.tau * i / 13
        x, n = border.xy(1.51 * math.cos(a), 1.164 * math.sin(a))
        shrub(
            plants,
            x,
            n,
            ground(x, n) - 0.016,
            0.383,
            0.379 + 0.064 * math.cos(a),
            lime=i % 5 == 0,
        )


def training(scene, wing, slab, stone, metal, lights):
    path = scene.objects['site-road-west-rongjiang-sports']
    x, n, a, length = wall_frame(wing['polygons'][0][0], 1)
    frame = Frame(x, n, a)
    z = wing['elevation']
    for j in (0, 4):
        u = (j - 2.5) * length / 6
        e, y = frame.xy(u, 0)
        # The doors stand below the Rongjiang walk. Align the outer lip
        # with the actual pavers, accounting for the northward grade.
        ns = stations(y - 1.784, y + 1.784, 0.507)
        edge = -147.585
        heights = {v: lit_surface(path, edge, v, {'westWalkRedBond'}) for v in ns}

        def point(q, v):
            t = max(0, min(1, (q - e) / (edge - e)))
            h = z + 0.017 + (heights[v] - z + 0.004) * t
            return q, v, h

        panel(
            slab,
            stone,
            stations(e - 0.425, edge, 0.569),
            ns,
            point,
            lambda i, k, a, b: CAST[(i * 3 + k * k) % 4],
            depth=0.573,
        )
        # Stone arrises and three relief joints laid on the actual slope.
        # Keeping the strips off the road mesh also keeps the red brick UVs.
        for frac in (0.253, 0.524, 0.798):
            q = e + frac * (edge - e)
            for va, vb in zip(ns, ns[1:]):
                corners = [
                    point(u, v)
                    for u, v in (
                        (q - 0.009, va),
                        (q + 0.009, va),
                        (q + 0.009, vb),
                        (q - 0.009, vb),
                    )
                ]
                stone.face([(x, n, h + 0.009) for x, n, h in corners], '858277')
        for v, side in ((ns[0], 1), (ns[-1], -1)):
            for qa, qb in zip((e, e + 2.16, e + 4.19), (e + 2.16, e + 4.19, edge)):
                x1, y1, h1 = point(qa, v)
                x2, y2, h2 = point(qb, v)
                stone.face(
                    [
                        (x1, y1, h1 + 0.009),
                        (x2, y2, h2 + 0.009),
                        (x2, y2 + 0.096 * side, h2 + 0.009),
                        (x1, y1 + 0.096 * side, h1 + 0.009),
                    ][::side],
                    '96917e',
                )
        # Ribbed rain brow, a narrow light, pulls, bottom rails and jambs.
        m, l = Mesh(), Mesh()
        for side in (-1, 1):
            m.box(u + 1.257 * side, 0.376, z + 1.365, 0.071, 0.117, 2.729, '87857b')
            m.box(u + 0.127 * side, 0.287, z + 1.109, 0.036, 0.054, 0.751, 'cec8b4')
            for level in (0.76, 1.465):
                m.box(u + 0.127 * side, 0.361, z + level, 0.035, 0.179, 0.041, 'a7a696')
            m.box(u + 0.645 * side, 0.381, z + 0.126, 1.191, 0.063, 0.159, '696a61')
        m.box(u, 0.332, z + 2.141, 2.589, 0.088, 0.044, '9d9d95')
        m.box(u, 0.413, z + 1.20, 2.462, 0.022, 0.081, '719090')
        for i in range(6):
            m.box(u, -0.093 - 0.178 * i, z + 3.231, 3.982, 0.018, 0.022, 'b2aca1')
        m.box(u, -1.18, z + 3.358, 4.176, 0.071, 0.116, '8e8981')
        m.box(u, -0.606, z + 3.231, 1.272, 0.228, 0.097, '77756f')
        l.box(u, -0.606, z + 3.172, 1.154, 0.147, 0.034, 'fff1d2')
        metal.extend(frame.place(m))
        lights.extend(frame.place(l))


def sports(scene, b, ground, *, wing):
    ring = b['polygons'][0][0]
    frame = Frame(*wall_frame(ring, 1)[:3])
    stone, cars, plants, lights, metal = Mesh(), Mesh(), Mesh(), Mesh(), Mesh()
    slab, deck = forecourt(scene, ring, ground, stone)
    roots = []
    cycles, seats = parking(deck, stone, cars, roots)
    porch(frame, b['elevation'], stone, metal, plants, lights)
    palms(ground, stone, plants, roots)
    training(scene, wing, slab, stone, metal, lights)
    # Leave the diagonal view across the junction open. The paired panels
    # hang between the southern trees, clear of their projected canopies.
    x, n = -174.287, -446.465
    h = lit_surface(scene.objects['site-mainwalk--1--1'], x, n)
    posts = [[x, n, round(h, 5), -1.571, 2]]
    x, n = -170.716, -443.656
    traffic_cone(stone, x, n, deck.height(x, n))
    yield (
        'sports-walk',
        '转角院坪、训练馆两处接坡',
        slab,
        'roads',
        {'GXU_Parking': dict(cycles=cycles, island=[]), 'GXU_LampSeats': posts},
    )
    yield 'sports-stone', '树池、门槛及台基', stone, 'roads', {'GXU_CourtTrees': roots}
    yield 'sports-entry', '斜门双扇与训练馆雨篷', metal, 'buildings', {}
    yield 'sports-cars', '雕塑前侧方停车', cars, 'roads', {'GXU_CarSeats': seats}
    yield 'sports-plants', '雕塑绿缘、树下及门厅种植', plants, 'vegetation', {}
    yield 'sports-lights', '斜门和两处训练馆门灯', lights, 'buildings', {}
