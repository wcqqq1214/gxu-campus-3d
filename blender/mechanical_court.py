"""South square and west path outside the Mechanical College.

The school collection and 2019 street imagery show an asphalt entrance strip
in red paving, a rounded bed and a concrete forecourt shared with the training
centre. Preserve the existing grade-fitted central apron and both road edges.
The plaza joints, plants, parked cycles and well placements are approximate.
"""

import math

from court_garden import hedge, seed, traffic_cone, trough
from court_surfaces import Deck, Frame, lit_surface, panel, stations, tree_square
from entrance_paving import Approach
from geometry import Mesh
from mechanical_college import (
    BUILDING_ID,
    DOOR_FLOOR,
    SOUTH,
    SOUTH_DOOR,
    STEP_FOOT,
    WEST_DOOR,
)
from mechanical_front import front
from third_lane import concrete, patch

WORLD = Frame(0, 0, 0)
X0 = -283.545
TURN = -286.609
VERGE = 'paving-campus-verge-m1-m3'
RED = ('a9675a', 'b07362', 'a86c5e', 'a76d62', 'a96959', 'b37969')


def mix(a, b, t):
    return a + (b - a) * t


def west_level(n, z):
    lo, hi = WEST_DOOR
    return z + DOOR_FLOOR + max(0, n - hi) * 0.0153 - max(0, lo - n) * 0.013


def paths(scene, z, ground, trim):
    road = scene.objects['roads']
    apron = scene.objects['site-terrain-west-mechanical-apron']
    verge = scene.objects[VERGE]
    west = Approach(X0, 0, -math.pi / 2, road, 0.9, 4.16)
    south = Approach(0, SOUTH, 0, road, 0.27, 16.43)
    pad = Mesh()

    def crossing(t, n):
        d, h = west.kerb(-n)
        x = X0 - (1 - t) * d
        return (
            x,
            n,
            max(
                mix(h + 0.014, west_level(n, z), t),
                ground(x, n) + 0.041,
                lit_surface(verge, x, n) + 0.031,
            ),
        )

    def brick(i, j, a, c):
        u = (a[1] + c[1]) * 0.5
        if WEST_DOOR[0] < u < WEST_DOOR[1]:
            return ('4c4d50', '515050', '4f4d4e')[(i * 2 + j) % 3]
        if i == 0 or abs(u + 1015) < 1.683:
            return 'd7c8ae'
        return RED[(3 * i + 5 * j + i * j) % len(RED)]

    lo, hi = WEST_DOOR
    ns = (
        stations(SOUTH, lo - 0.115, 0.293)
        + stations(lo, hi, 0.78)
        + stations(hi + 0.115, -1005.147, 0.293)
    )
    ts = [0, 0.052] + stations(0.161, 1, 0.111)
    panel(pad, trim, ts, ns, crossing, brick)

    def face_level(x):
        if x < X0:
            return crossing((x - TURN) / (X0 - TURN), SOUTH)[2]
        if x < -273.95:
            return mix(west_level(SOUTH, z), z, (x - X0) / (-273.95 - X0))
        return max(z - 0.0169 * (x + 262.75), z - 0.199)

    def point(x, t):
        d, h = south.kerb(x)
        y = SOUTH - d * (1 - t)
        edge = h + 0.026
        if x < X0:
            # The two kerb lines meet at an oblique angle.
            stop = max(-1041.8, y)
            offset, level = west.kerb(-stop)
            w = max(TURN, X0 - offset) if y < -1041.8 else X0 - offset
            u = (x - TURN) / (X0 - TURN)
            x = mix(w, X0, u)
            if u <= 1e-4:
                return x, y, mix(h + 0.026, level + 0.014, min(1, t * 6))
            edge = mix(level + 0.014, edge, u)
        top = mix(edge, face_level(x), t)
        border = min(-262.76, max(-273.94, x))
        if abs(x - border) < 0.82:
            seat = lit_surface(
                apron,
                border,
                min(STEP_FOOT - 0.009, max(y, SOUTH - south.kerb(border)[0] + 0.034)),
            )
            if math.isfinite(seat):
                top = mix(seat, top, min(1, (abs(x - border) - 0.01) / 0.81))
        return x, y, max(top, ground(x, y) + 0.019, lit_surface(verge, x, y) + 0.019)

    def slab(i, j, a, c):
        if j == 0:
            return '988f80'
        if a[0] < -284.751 and c[1] > -1029.124:
            return RED[(i * 7 + j) % len(RED)]
        return concrete(a[0], c[1])

    xs = [mix(TURN, X0, t) for t in ts] + stations(X0, -273.95, 0.691)[1:]
    for cols, count in [
        (xs, 22),
        (stations(-262.75, -248.934, 0.615), 11),
        (stations(-248.934, -239.9, 0.615), 11),
    ]:
        panel(pad, trim, cols, [0, 0.036] + stations(0.097, 1, 1 / count), point, slab)

    # Cycle bay behind the east edge of the low extension. No new pavement
    # beyond the tree beside the existing road.
    def parking_top(x, n):
        base = point(x, 1)[2]
        return max(ground(x, n) + 0.051, base + 0.017 * (n - SOUTH))

    patch(
        pad,
        trim,
        stations(-248.934, -239.9, 0.615),
        stations(SOUTH, -1019.932, 0.803),
        parking_top,
    )

    # Narrow paved strip under the tall classroom windows. Keep the
    # planted strip in front of it and the existing roadside trees.
    def lane_level(x, n):
        ground_z = max(ground(x, n) + 0.048, lit_surface(verge, x, n) + 0.027)
        if x + 239.9 < 2.0:
            return mix(parking_top(-239.9, n), ground_z, (x + 239.9) / 2)
        return ground_z

    patch(
        pad,
        trim,
        stations(-239.9, -184.09, 0.918),
        stations(-1021.94, -1019.932, 0.506),
        lane_level,
    )
    return pad


def turn_bed(trim, plants, z):
    """Corner coping follows both straight walls and the quarter-round plinth."""
    center = (-281.53, -1024.982)

    def vertex(t, d, h):
        return (
            center[0] - (2.047 + d) * math.cos(t),
            center[1] - (2.515 + d) * math.sin(t),
            z + 0.967 - 0.097 * t + h,
        )

    angles = stations(0, math.pi / 2, math.pi / 24)
    for a, b in zip(angles, angles[1:]):
        for h, lo, hi, finish in [
            (-0.103, -0.034, 1.021, '5b503b'),
            (0, 0.883, 1.058, 'd7c9ad'),
        ]:
            trim.face(
                [
                    vertex(a, lo, h),
                    vertex(a, hi, h),
                    vertex(b, hi, h),
                    vertex(b, lo, h),
                ],
                finish,
            )
        for deep, h, bottom, finish in [
            (1.01, -0.094, -0.851, '98896f'),
            (1.058, 0, -0.105, 'c6b799'),
        ]:
            trim.face(
                [
                    vertex(a, deep, bottom),
                    vertex(b, deep, bottom),
                    vertex(b, deep, h),
                    vertex(a, deep, h),
                ],
                finish,
            )
    hedge(
        plants, [vertex(t, 0.478, -0.089) for t in angles], 0.712, 0.392, flowers=True
    )


def garden(trim, plants, deck, z):
    for a, b, level in [(-1013.325, -1005.416, 1.08), (-1025.019, -1016.675, 0.966)]:
        trough(
            trim,
            plants,
            -284.077,
            (a + b) / 2,
            z + level - 0.36,
            b - a,
            1.02,
            0.36,
            math.pi / 2,
            deep=0.65,
            accent=True,
        )
    turn_bed(trim, plants, z)
    for a, b, level in [(-281.596, -274.013, 0.815), (-262.674, -252.173, 0.58)]:
        trough(
            trim,
            plants,
            (a + b) / 2,
            -1028.017,
            z + level - 0.51,
            b - a,
            1.08,
            0.51,
            deep=0.59,
            accent=True,
        )
    # Soil wells and marker plaques are located beside the early and late
    # sections of the drive, outside both circulation routes.
    roots = []
    for x, n, h, w in [
        (-285.295, -1031.457, 14.2, 1.56),
        (-249.864, -1028.756, 11.7, 1.54),
    ]:
        top = (
            max(
                deck.height(x + u * w, n + v * w)
                for u in (-0.5, 0.5)
                for v in (-0.5, 0.5)
            )
            + 0.082
        )
        seat = tree_square(trim, x, n, top, w, 0.549)
        roots.append(WORLD.tree(x, n, h, 0, seat))
    for x, y, angle, h in [
        (-278.092, -1028.394, 0, 0.831),
        (-284.386, -1020.221, -math.pi / 2, 0.968),
    ]:
        trim.cylinder(x, y, z + h + 0.126, 0.022, 0.481, '9c988e', 7)
        trim.box(x, y, z + h + 0.366, 0.526, 0.045, 0.349, '305077', angle)
        for side in (-1, 1):
            trim.box(
                x + math.sin(angle) * 0.024,
                y - math.cos(angle) * 0.024,
                z + h + 0.367 + side * 0.047,
                0.324 if side == 1 else 0.18,
                0.009,
                0.022,
                'b4b9b0',
                angle,
            )
    for x, n in [
        (-281.79, -1029.132),
        (-262.459, -1029.204),
        (-258.463, -1029.258),
        (-256.863, -1029.209),
    ]:
        traffic_cone(trim, x, n, deck.height(x, n), amber=True)
    return roots


def drain(m, scene):
    apron = scene.objects['site-terrain-west-mechanical-apron']
    for j in range(18):
        x = SOUTH_DOOR + (j - 8.5) * 0.614
        y = STEP_FOOT - 0.186
        h = lit_surface(apron, x, y)
        m.box(x, y, h + 0.003, 0.606, 0.304, 0.019, '69665e')
        for k in range(8):
            m.box(x + (k - 3.5) * 0.072, y, h + 0.016, 0.039, 0.236, 0.009, '393b3b')


def score_lines(m, scene, deck):
    """Cut joints on the two banks and follow the centre apron triangles."""
    apron = scene.objects['site-terrain-west-mechanical-apron']
    # Keep the original poured grade readable through the joints.
    for x in (-271.14, -268.35, -265.56):
        edge = Approach(x, SOUTH, 0, scene.objects['roads'], 1.17, 11.12)
        ns = stations(SOUTH - edge.kerb(0)[0] + 0.059, STEP_FOOT - 0.357, 0.353)
        for n, v in zip(ns, ns[1:]):
            corners = [
                (x + d, t, lit_surface(apron, x + d, t) + 0.016)
                for d, t in [(-0.011, n), (0.011, n), (0.011, v), (-0.011, v)]
            ]
            if all(math.isfinite(z) for _, _, z in corners):
                m.face(corners, '969183')
    for x in (
        -281.181,
        -278.565,
        -275.916,
        -260.33,
        -257.677,
        -254.936,
        -252.213,
        -249.469,
    ):
        road = Approach(x, SOUTH, 0, scene.objects['roads'], 1.196, 15.661)
        deck.stripe(
            m, (x, SOUTH - road.kerb(0)[0] + 0.113), (x, -1028.491), 0.022, 'a8a191'
        )
    for x0, x1, n in [
        (-284.904, -274.02, -1034.074),
        (-284.894, -274.02, -1031.38),
        (-262.686, -249.08, -1030.778),
    ]:
        deck.stripe(m, (x0, n), (x1, n), 0.021, 'a8a393')


def hedge_row(plants, ground):
    for i, (x0, x1, n) in enumerate(
        [
            (-237.861, -231.883, -1022.971),
            (-229.726, -225.552, -1022.722),
            (-224.001, -214.403, -1022.646),
            (-211.843, -203.771, -1022.893),
            (-200.035, -189.016, -1022.705),
        ]
    ):
        hedge(
            plants,
            [(x, n, ground(x, n) + 0.029) for x in stations(x0, x1, 0.77)],
            1.044,
            0.569,
            flowers=i % 2 == 1,
            lime=i == 1,
        )


def cycles(deck, trim):
    rng = seed(-246, -1024)
    result = []
    for y, x0, count in [
        (-1022.095, -247.661, 7),
        (-1025.417, -247.611, 8),
        (-1029.666, -255.056, 4),
    ]:
        for j in range(count):
            x = x0 + 0.974 * j
            if j == 4:
                continue
            a = math.pi / 2 + rng.uniform(-0.133, 0.177)
            if rng.random() < 0.423:
                a += math.pi
            result.append(
                deck.parking(
                    WORLD,
                    x + rng.uniform(-0.062, 0.058),
                    y + rng.uniform(-0.137, 0.137),
                    a,
                    rng.choice((0, 1, 1, 2, 3, 4)),
                )
            )
        for k in (-1, 1):
            deck.stripe(
                trim,
                (x0 - 0.423, y + k * 0.958),
                (x0 + count * 0.974 - 0.405, y + k * 0.958),
                0.049,
                'dfd8bc',
            )
    return result


def mechanical(scene, b, ground):
    from campus_fitments import building_datum

    if b['id'] != BUILDING_ID or math.dist(b['center'], (-216.25, -1014.31)) > 0.05:
        raise ValueError(
            'Review the mechanical college footprint before moving the door thresholds'
        )
    z = building_datum(b)
    yield from front(z)
    trim, plants = Mesh(), Mesh()
    walk = paths(scene, z, ground, trim)
    deck = Deck(walk)
    roots = garden(trim, plants, deck, z)
    drain(trim, scene)
    score_lines(trim, scene, deck)
    hedge_row(plants, ground)
    parking = cycles(deck, trim)
    yield (
        'mech-walk',
        '机械学院 · 转角铺地、西门缓坡与非机动车停车区',
        walk,
        'roads',
        {'GXU_Parking': {'cycles': parking, 'island': []}},
    )
    yield (
        'mech-curb',
        '机械学院 · 排水槽、花池压顶与树池',
        trim,
        'roads',
        {'GXU_CourtTrees': roots},
    )
    yield 'mech-hedge', '机械学院 · 沿街转角花带', plants, 'vegetation', {}
