"""North avenue and narrow east lane beside the Eleventh Teaching Building."""

import math

from court_garden import hedge, seed, shrub
from court_surfaces import Deck, Frame, flush_grille, lit_surface, panel, rail, stations
from eleven_classrooms import LANDING, edge_frame, portals
from eleven_front import facade
from entrance_paving import Approach
from geometry import Mesh
from teaching_lane import outside_unit
from third_lane import patch

TREADS = ('b5b0a6', 'bdb8ad', 'b9b5aa')


def front_flights(m, u, h, deck):
    """Five and six treads along the wall lead to one common door landing.
    Count the final rise onto that landing on both sides.
    """
    half = 1.587
    v = 1.594
    m.box(u, v / 2, h - 0.719, 2 * half, v, 1.362, 'a69280')
    m.box(u, v / 2, h - 0.04, 2 * half + 0.006, v + 0.076, 0.081, 'b9ad9f')
    for sign, count in ((-1, 6), (1, 7)):
        run = (count - 1) * 0.308
        end = u + sign * (half + run)
        toe = max(deck.height(end, t) for t in (0.056, 0.79, 1.577))
        rise = (h - toe) / count
        if not 0.126 < rise < 0.192:
            raise ValueError(('Check Teaching Eleven side entry', end, rise))
        for j in range(count - 1):
            left = u + sign * (half + j * 0.308)
            high = h - (j + 1) * rise
            a = left + sign * 0.154
            m.box(a, v / 2, high - 0.693, 0.309, v, 1.386, TREADS[j % 3])
            m.box(
                a + sign * 0.132, v / 2, high - 0.016, 0.069, v + 0.006, 0.047, '89877e'
            )
        rail(
            m,
            (u + sign * half, v - 0.068, h),
            (end - sign * 0.15, v - 0.068, toe + rise),
            step=2.1,
        )
    rail(
        m, (u - half + 0.016, v - 0.068, h), (u + half - 0.016, v - 0.068, h), step=1.21
    )


def east(scene, b, ground, curb, h):
    frame, length = edge_frame(b, 7)
    road = Approach(
        frame.x, frame.n, frame.angle + math.pi, scene.objects['roads'], 0.21, 4.2
    )
    verge = scene.objects['paving-campus-verge-1-m1']
    walk = Mesh()
    local = Mesh()

    def point(u, t):
        v, lip = road.kerb(-u)
        x, n = frame.xy(u, t * v)
        z = max(
            ground(x, n) + 0.036,
            lit_surface(verge, x, n) + 0.029,
            lip + 0.019 + 0.063 * (1 - t),
        )
        return u, v * t, z

    def finish(i, j, *_):
        return ('b8ad9d', 'b3a695', 'bbaf9d', 'baad99')[(i + 3 * j) % 4]

    panel(
        walk,
        local,
        stations(-4.78, length, 0.314),
        stations(0, 1, 0.165),
        point,
        finish,
    )
    deck = Deck(walk)
    u = portals(b)[7]['t'] * length
    front_flights(local, u, h, deck)
    cycles = []
    rng = seed(h, u)
    for start, types in ((0.257, (3, 1, 4, 2)), (11.976, (0, 3, 2, 1))):
        for i, kind in enumerate(types):
            a = start + 0.977 * i
            v = 0.926 + (rng.random() - 0.5) * 0.089
            cycles.append(
                deck.parking(frame, a, v, 1.028 + rng.uniform(-0.143, 0.125), kind)
            )
    curb.extend(frame.place(local))
    return frame.place(walk), cycles


def west_flight(m, frame, u, h, level):
    """Broad steps with a separate push strip between the two runs."""
    base = Mesh()
    # Keep the pedestrian through route on the outer half of the pavement.
    count = 11
    depth = 0.287
    start = 0.783
    end = start + depth * (count - 1)
    high = max(level(u + t, end) for t in (-1.73, 0, 1.73))
    rise = (h - high) / count
    if not 0.159 < rise < 0.196:
        raise ValueError(('North pavement', high, rise))
    base.box(u, start / 2, h - 1.202, 3.543, start, 2.4, 'ab9c87')
    base.box(u, start / 2, h - 0.041, 3.552, start + 0.008, 0.082, 'c5c0b3')
    for j in range(1, count):
        v = start + (j - 0.5) * depth
        z = h - rise * j
        for sign in (-1, 1):
            a = u + sign * 1.032
            base.box(a, v, z - 1.183, 1.357, depth + 0.002, 2.366, TREADS[j % 3])
            base.box(a, v + 0.13, z - 0.012, 1.362, 0.053, 0.037, '8e8a80')
    # A thin nosing on each cheek and the smooth sloping strip in the middle.
    for v, w, delta, color in (
        (0, 0.713, 0.012, '948979'),
        (-1.74, 0.117, 0.049, 'e1ddcb'),
        (1.74, 0.117, 0.049, 'e1ddcb'),
    ):
        a, c = u + v - w / 2, u + v + w / 2
        p, q = start, end + 0.182
        top, low = h + delta, high + delta
        base.face([(a, p, top), (c, p, top), (c, q, low), (a, q, low)], color)
        for x, o in ((a, -1), (c, 1)):
            base.face(
                [(x, p, top), (x, p, low - 0.834), (x, q, low - 0.834), (x, q, low)][
                    ::o
                ],
                '868577',
            )
        base.face(
            [(a, q, low), (c, q, low), (c, q, low - 0.834), (a, q, low - 0.834)],
            '908978',
        )
    outside_unit(base, 0.549, 0.41, h + 2.138, 1)
    outside_unit(base, 0.549, 0.41, h + 1.488, 1)
    m.extend(frame.place(base))


def north(scene, b, ground, curb, plant, h):
    frame, length = edge_frame(b, 6)
    walk = scene.objects['site-mainwalk-0--1']
    apron = Mesh()
    stone, garden = Mesh(), Mesh()

    def road(u, v):
        z = lit_surface(walk, *frame.xy(u, v))
        if not math.isfinite(z):
            raise ValueError(('Missing avenue', u, v))
        return z

    def level(u, v):
        x, n = frame.xy(u, v)
        return max(
            ground(x, n) + 0.046,
            lit_surface(walk, x, n) + 0.02,
            road(min(u, 31.49), 3.21) + 0.022,
        )

    u = length * portals(b)[6]['t']
    west_flight(curb, frame, u, h, road)
    patch(
        apron,
        stone,
        stations(0, length, 0.422),
        stations(0, 2.963, 0.34),
        level,
        lambda u, v: ('ad8b71', 'ae8975', 'b38e77')[round(u * 4 + v * 7) % 3],
    )
    # Complete the corner between the last full verge tile and the lane.
    patch(
        apron,
        stone,
        stations(32.016, length, 0.22),
        stations(2.963, 4.78, 0.293),
        level,
        lambda *_: 'ab8c76',
    )

    # Granite courses over a planted bed. Follow the fall of the old
    # sidewalk instead of levelling the complete run to the highest door.
    xs = stations(4.588, 31.928, 0.643)

    def soil(u):
        return level(u, 2.171) + 0.452

    for a, c in zip(xs, xs[1:]):
        b0 = soil(a)
        b1 = soil(c)
        stone.box(
            (a + c) / 2, 1.139, (b0 + b1) / 2 - 0.346, c - a, 1.825, 0.67, '63583e'
        )
        for j in range(3):
            k = (j + round(a * 7)) % 4
            stone.box(
                (a + c) / 2,
                2.101,
                (b0 + b1) / 2 - 0.362 + j * 0.174,
                c - a - 0.008,
                0.213,
                0.163,
                ('848474', '8e8d7f', '858677', '949385')[k],
            )
        stone.box(
            (a + c) / 2,
            2.101,
            (b0 + b1) / 2 + 0.099,
            c - a - 0.004,
            0.258,
            0.073,
            'a09d8c',
        )
    for t in (xs[0], xs[-1]):
        stone.box(t, 1.129, soil(t) - 0.25, 0.138, 2.18, 0.731, '929183')
        stone.box(t, 1.129, soil(t) + 0.119, 0.196, 2.18, 0.075, 'a6a292')
    hedge(garden, [(t, 1.676, soil(t) - 0.044) for t in xs[1:-1]], 0.688, 0.533)
    rng = seed(u, h)
    for j, a in enumerate(stations(5.8, 31.234, 1.17)):
        if abs(a - 30.4) < 0.69:
            continue
        v = 1.09 + rng.uniform(-0.15, 0.26)
        shrub(
            garden,
            a,
            v,
            soil(a) - 0.047,
            rng.uniform(0.463, 0.705),
            rng.uniform(0.616, 1.008),
            lime=j % 4 == 1,
        )
    roots = []
    for t, v, height, kind in [
        (0.42, 4.72, 10.71, 0),
        (8.07, 4.87, 11.34, 0),
        (13.28, 4.95, 10.57, 1),
        (17.884, 4.97, 11.58, 0),
        (24.204, 4.881, 10.173, 1),
        (29.43, 4.89, 11.86, 0),
    ]:
        seat = flush_grille(stone, t, v, road, 0.504)
        roots.append(frame.tree(t, v, height, kind, seat))
    deck = Deck(apron)
    parked = []
    for t, a in ((8.69, 0.049), (16.3, -0.08), (26.38, 0.024)):
        parked.append(deck.parking(frame, t, 2.634, a, rng.randrange(3)))
    curb.extend(frame.place(stone))
    plant.extend(frame.place(garden))
    return frame.place(apron), parked, roots


def opposite(scene, ground, curb, plants):
    """The entrance lane ends at a planted shoulder opposite the east stairs."""
    frame = Frame(464.65, -239.49, 0.179)
    road = Approach(frame.x, frame.n, frame.angle, scene.objects['roads'], 1.34, 8.62)
    pad, lip, leaves = Mesh(), Mesh(), Mesh()

    lane = Approach(
        frame.x, frame.n, frame.angle - math.pi / 2, scene.objects['roads'], 0.21, 3.1
    )
    # Join both sides of the bend. Extrapolate the last few centimetres
    # past the end of the side street where the two road meshes meet.
    d0, h0 = lane.kerb(6.3)
    d1, h1 = lane.kerb(1.589)

    def point(a, t):
        d, h = road.kerb(max(-1.26, a))
        v = -d + (d - 1.589) * t
        bend = (6.3 + v) / (6.3 - 1.589)
        end = -d0 + (d0 - d1) * bend
        u = a if a >= 0 else -a * end
        x, n = frame.xy(u, v)
        # Fade the raised parking court into the lane instead of exposing
        # a tall end face above a sliver of grass at the road junction.
        crest = h + 0.031 + (5.247 - h - 0.031) * t
        corner = h0 + (h1 - h0) * bend + 0.025
        seat = corner + min(1, (u - end) / 2.975) * (crest - corner)
        return u, v, max(ground(x, n) + 0.061, seat)

    def color(i, j, *_):
        return ('aea195', 'b4a89b', 'b7ac9e', 'ad9f91')[(i * 3 + j) % 4]

    panel(
        pad,
        lip,
        stations(-1, 0, 0.18)[:-1] + stations(0, 12.44, 0.279),
        stations(0, 1, 0.052),
        point,
        color,
        depth=0.99,
    )
    deck = Deck(pad)
    parked = []
    rng = seed(frame.x, frame.n)
    for j, kind in enumerate((3, 1, 3, 0, 2, 3, 4, 1, 3)):
        u = 1.876 + j * 1.203
        parked.append(
            deck.parking(
                frame,
                u,
                -3.344 + rng.uniform(-0.137, 0.136),
                0.626 + rng.uniform(-0.049, 0.042),
                kind,
            )
        )
    lip.box(6.34, -1.499, 4.981, 12.26, 0.21, 0.802, '8d8d7a')
    lip.box(6.34, -1.499, 5.388, 12.28, 0.251, 0.073, 'b5b29b')
    lip.box(6.34, -0.82, 5.266, 12.12, 1.212, 0.146, '705d46')
    for u in (0.259, 12.39):
        lip.box(u, -0.851, 5.01, 0.191, 1.297, 0.78, '979782')
    hedge(
        leaves,
        [(0.667, -0.961, 5.284), (11.911, -0.961, 5.284)],
        0.741,
        0.481,
        lime=True,
    )
    for j in range(11):
        shrub(leaves, 0.877 + 1.047 * j, -0.628, 5.272, 0.406, rng.uniform(0.49, 0.971))
    curb.extend(frame.place(lip))
    plants.extend(frame.place(leaves))
    return frame.place(pad), parked


def eleven(scene, b, ground):
    z = b['elevation']
    if b['levels'] != 4 or set(portals(b)) != {6, 7}:
        raise ValueError('Recheck Teaching Eleven stair portals')
    # Only the two porches and low fittings receive the pavement light.
    # Keep the upper-storey window guards and vertical louvres unlit.
    trim, lights, curb = facade(b, z)
    leaves = Mesh()
    pad, parking = east(scene, b, ground, curb, z + LANDING)
    west, cycles, trees = north(scene, b, ground, curb, leaves, z + LANDING)
    pad.extend(west)
    opposite_walk, other = opposite(scene, ground, curb, leaves)
    pad.extend(opposite_walk)
    parking.extend(other)
    yield 'eleven-frame', '窗栅、竖向格栅与石基', trim, 'buildings', {}
    yield 'eleven-lights', '两处雨篷灯', lights, 'buildings', {}
    yield (
        'eleven-walk',
        '东巷和北侧人行道',
        pad,
        'roads',
        {'GXU_Parking': {'cycles': parking + cycles, 'island': []}},
    )
    yield (
        'eleven-steps',
        '两处门廊、北门推坡、东门双梯和树池',
        curb,
        'buildings',
        {'GXU_CourtTrees': trees},
    )
    yield 'eleven-garden', '北侧种植台', leaves, 'vegetation', {}
