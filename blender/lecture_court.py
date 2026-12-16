"""South apron of the Agriculture, Forestry and Animal Science lecture hall.

The university's anniversary photograph shows the broad entrance, pale stone,
low beds, crossing and a folded gate. Extents, grades and planting are inferred
between the existing kerb, both recorded trees and the original two door sills.
"""

import math
from functools import lru_cache

from court_garden import hedge, seed, shrub
from court_surfaces import Deck, panel, stations, tree_square
from entrance_paving import Approach
from geometry import Mesh
from south_gate_site import clip_edge

HALL = 'way/1502723420'
WELLS = ((149.7, 515.4), (178.5, 509.6))
STONE = ('c3bfb5', 'bdbbb4', 'bfbdb5', 'c4c2ba', 'c9c7bf', 'c4c1b8')
ROAD = ('676c6a', '656b6a', '696d6d', '686c6b', '676b69')
SEAM = 507.5


def apron(scene, ground, x, n, z, trim):
    """Rolled drive meeting a single graded stone surface, including the two wings."""
    top = n - 1.34
    drive = Approach(x, top, 0, scene.objects['roads'], 21, 29)
    pad = Mesh()

    @lru_cache(None)
    def edge(u):
        d, h = drive.kerb(u - x)
        return top - d, h

    def seat(u, v):
        h = ground(u, v) + 0.047
        if v < 505.4:
            end, lip = edge(u)
            t = (505.4 - v) / (505.4 - end)
            h = max(h, (ground(u, 505.4) + 0.047) * (1 - t) + (lip + 0.016) * t)
        if v > 520.15:
            # Match the two distinct outer landing heights at the south doors.
            lip = z + 0.281 + 0.0018 * max(-5, min(0, u - x))
            # Interpolate from the first fixed station, not a moving point
            # under the ramp, to avoid a dip in front of the left-hand tread.
            start = ground(u, 520.15) + 0.047
            h = start + (lip + 0.006 - start) * (v - 520.15) / (top - 520.15)
        return u, v, h

    # Modular stone and flush seams. Clip the perimeter modules instead of
    # stretching them with the flare around the two lowered planting strips.
    outlines = [
        (501.65, 142.6, 176.7),
        (502.67, 141.3, 178.1),
        (503.44, 138.7, 180.8),
        (503.86, 132.15, 187.27),
        (504.94, 129.64, 189.78),
        (506.7, 127.73, 191.69),
        (509.5, 126.68, 192.74),
        (515.4, 126.68, 192.74),
        (517.05, 127.83, 191.59),
        (518.33, 130.88, 188.54),
        (518.77, 153.1, 166.31),
        (520.14, 154.45, 164.96),
        (top, x - 5.03, x + 5.03),
    ]
    xs = sorted(
        {
            *stations(126.62, 192.8, 1.04),
            142.6,
            176.7,
            x - 5.03,
            x + 5.03,
            x - 4.2,
            x - 3.97,
            x + 3.97,
            x + 4.2,
            *(u + d for u, _ in WELLS for d in (-0.89, 0.89)),
        }
    )
    breaks = [
        SEAM,
        SEAM + 0.27,
        SEAM + 0.62,
        513.11,
        513.33,
        517.72,
        *(v + d for _, v in WELLS for d in (-0.89, 0.89)),
    ]
    for k, ((a, p, q), (b, r, s)) in enumerate(zip(outlines, outlines[1:])):
        ys = sorted({*stations(a, b, 0.91), *(v for v in breaks if a < v < b)})
        for j, (v, w) in enumerate(zip(ys, ys[1:])):
            for i, (u, t) in enumerate(zip(xs, xs[1:])):
                if t <= min(p, r) or u >= max(q, s):
                    continue
                mid = (u + t) / 2
                if any(
                    abs(mid - c) < 0.89 and abs((v + w) / 2 - f) < 0.89
                    for c, f in WELLS
                ):
                    continue
                poly = clip_edge(
                    [(u, v), (t, v), (t, w), (u, w)], (p, a), (r, b), False
                )
                poly = clip_edge(poly, (q, a), (s, b), True) if poly else []
                pts = [
                    seat(*c)
                    for c, d in zip(poly, poly[1:] + poly[:1])
                    if math.dist(c, d) > 0.0002
                ]
                if len(pts) < 3:
                    continue
                palette = ROAD if v < SEAM else STONE
                tint = palette[(j * 7 + i * 5 + k + i * j) % len(palette)]
                if (
                    SEAM <= v < SEAM + 0.27
                    or 513.11 <= v < 513.33
                    or (v > SEAM and 3.97 < abs(mid - x) < 4.20)
                ):
                    tint = '898881'
                for f, g in zip(pts, pts[1:] + pts[:1]):
                    x0, y0 = (f[0] + g[0]) / 2, (f[1] + g[1]) / 2
                    frac = (y0 - a) / (b - a)
                    if (
                        min(abs(x0 - p - (r - p) * frac), abs(x0 - q - (s - q) * frac))
                        < 0.0005
                    ):
                        trim.face(
                            [f, (*f[:2], f[2] - 0.76), (*g[:2], g[2] - 0.76), g],
                            '908f86',
                        )
                        tint = 'a4a399' if v >= SEAM else '93958d'
                for f, g in zip(pts[1:], pts[2:]):
                    pad.face([pts[0], f, g], tint)

    def toe(u, t):
        return seat(u, 501.65 + (1 - t) * (edge(u)[0] - 501.65))

    panel(
        pad,
        trim,
        [u for u in xs if 142.6 <= u <= 176.7],
        stations(0, 1, 1 / 7),
        toe,
        lambda i, j, *_: ROAD[(i + j * 3) % len(ROAD)],
    )
    return pad, Deck(pad)


def crossing(scene, deck, x, trim):
    """Align the zebra with the existing T, retaining the actual road crossfall."""
    paint = Mesh()
    road = scene.objects['roads']

    def survey(u, v):
        hit = road.ray_cast((u, v, 8), (0, 0, -1))[1]
        if hit is None:
            raise ValueError(('Crossing outside road', u, v))
        return (u, v, hit.z + 0.016)

    for i in range(6):
        u = 149.98 + i * 0.805
        prev = None
        for v in stations(492.19, 496.54, 0.312):
            a, b = survey(u, v), survey(u + 0.406, v)
            if prev:
                paint.face([*prev, b, a], 'f0eddc')
            prev = a, b
        deck.stripe(trim, (u + 0.203, 497.07), (u + 0.203, 500.26), 0.406, 'ebe9da')
    for sign in (-1, 1):
        for i in range(4):
            d = 6.55 + 2.84 * i
            deck.stripe(
                trim,
                (x + sign * d, 506.73),
                (x + sign * (d + 1.65), 506.73),
                0.115,
                'edece2',
            )
    return paint


def lecture(scene, building, ground):
    from lecture_front import entry, gallery

    x, n = building['form']['entrances'][0]['center']
    z = building['elevation']
    edges, metal, leaves, lights = Mesh(), Mesh(), Mesh(), Mesh()
    pad, deck = apron(scene, ground, x, n, z, edges)
    crossing_mesh = crossing(scene, deck, x, edges)
    for u, v in WELLS:
        top = (
            max(
                deck.height(u + dx, v + dy)
                for dx in (-0.918, 0.918)
                for dy in (-0.918, 0.918)
            )
            + 0.036
        )
        tree_square(edges, u, v, top, 1.78, opening=0.347)
    gardens(deck, ground, x, edges, metal, leaves, lights)
    entry(x, n, z, building['form']['height'], metal, edges, lights)
    inner = gallery(x, n, z, building['form']['height'], lights)
    yield 'research/lecture-gallery', '幕墙内廊与环梁（外观示意）', inner, 'buildings'
    yield 'approach/lecture', '报告厅前场', pad, 'roads'
    yield 'markings/lecture', '报告厅南横道', crossing_mesh, 'roads'
    yield 'research/lecture-stone', '门廊、种植池与石材收边', edges, 'roads'
    yield 'research/lecture-frame', '门扇、檐口与楼梯金属构件', metal, 'buildings'
    yield 'research/lecture-garden', '报告厅两侧绿篱', leaves, 'vegetation'
    yield 'research/lecture-lights', '檐口与庭灯', lights, 'buildings'


def standard(m, light, x, n, z):
    """Slim column lights at the ends of the planted banks."""
    m.cylinder(x, n, z + 0.086, 0.184, 0.266, '505b5d', 10, 0.162)
    m.cylinder(x, n, z + 2.24, 0.083, 4.29, '647378', 9, 0.061)
    m.cylinder(x, n, z + 4.421, 0.185, 0.128, '36444a', 10, 0.206)
    m.cylinder(x, n, z + 5.061, 0.243, 0.077, '36444a', 10, 0.184)
    light.cylinder(x, n, z + 4.755, 0.156, 0.548, 'fff1cf', 10, 0.193)
    for i in range(4):
        a = i * math.pi / 2 + 0.17
        m.line(
            (x + 0.164 * math.cos(a), n + 0.164 * math.sin(a), z + 4.467),
            (x + 0.203 * math.cos(a), n + 0.203 * math.sin(a), z + 5.045),
            0.018,
            '36444a',
            5,
        )


def folded_gate(m, deck, x, n):
    """Short parked stack to the side of the drive, clear of the crossing."""
    for i in range(12):
        u = x + 0.263 * i
        a = deck.height(u, n)
        for v in (-0.171, 0.171):
            m.line((u, n + v, a + 0.121), (u, n + v, a + 1.362), 0.029, '879494')
            if i:
                h = deck.height(u - 0.263, n)
                for k in (0, 1):
                    for j in (0, 1):
                        m.line(
                            (u, n + v * 1.165, a + 0.233 + 0.51 * (k + j)),
                            (u - 0.263, n + v * 1.165, h + 0.233 + 0.51 * (k + 1 - j)),
                            0.019,
                            'b3b7b1',
                            4,
                        )
        m.line((u, n - 0.172, a + 1.358), (u, n + 0.172, a + 1.358), 0.034, 'afbab9')
        m.box(u, n, a + 0.179, 0.056, 0.426, 0.077, '4d595c')
        if not i % 2:
            for v in (-0.17, 0.17):
                m.line(
                    (u, n + v - 0.031, a + 0.09),
                    (u, n + v + 0.031, a + 0.09),
                    0.096,
                    '384343',
                    10,
                )
    m.box(
        x - 0.132, n, deck.height(x - 0.132, n) + 0.692, 0.258, 0.489, 1.311, '6d7d81'
    )
    m.box(
        x - 0.132,
        n - 0.258,
        deck.height(x - 0.132, n) + 1.156,
        0.233,
        0.051,
        0.217,
        '353f46',
    )


def gardens(deck, ground, x, edges, metal, leaves, lights):
    rng = seed(x, 509.0)
    for u, v in WELLS:
        h = ground(u, v)
        # Three braces meet an open collar around the original trunk.
        for i in range(3):
            a = math.pi / 2 + i * math.tau / 3
            c, s = math.cos(a), math.sin(a)
            metal.line(
                (u + 0.741 * c, v + 0.741 * s, h - 0.021),
                (u + 0.342 * c, v + 0.342 * s, h + 2.23),
                0.046,
                '9f7853',
                7,
            )
        for i in range(12):

            def knot(k):
                t = math.pi / 2 + k * math.tau / 12
                return u + 0.342 * math.cos(t), v + 0.342 * math.sin(t), h + 2.2

            metal.line(knot(i), knot(i + 1), 0.043, '5b584a', 6)
        for i in range(8):
            a = i * math.pi / 4
            shrub(
                leaves,
                u + 0.572 * math.sin(a),
                v + 0.572 * math.cos(a),
                h + 0.051,
                0.261,
                0.262,
                lime=True,
            )
    for side in (-1, 1):
        for delta in (5.48, 7.3, 9.12, 10.94, 12.76, 14.58, 16.4):
            u = x + side * delta
            v = 508.15
            h = deck.height(u, v)
            edges.cylinder(u, v, h + 0.052, 0.195, 0.134, '747573', 10, 0.179)
            metal.cylinder(u, v, h + 0.386, 0.105, 0.57, '51585b', 10, 0.088)
            metal.cylinder(u, v, h + 0.627, 0.096, 0.06, 'cecbbd', 10)
            metal.cylinder(u, v, h + 0.706, 0.096, 0.077, '697578', 10, 0.076)
        for d, v in ((25.92, 509.15), (15.47, 518.074)):
            u = x + side * d
            standard(metal, lights, u, v, deck.height(u, v))
        for a, b, v, depth in (
            (5.08, 15.04, 519.168, 0.93),
            (16.21, 24.56, 519.94, 1.08),
            (19.109, 28.084, 502.25, 1.58),
        ):
            path = []
            for d in stations(a, b, 0.549):
                u = x + side * d
                path.append((u, v, ground(u, v)))
            hedge(leaves, path, depth, 0.776, burgundy=v < 510)
            for f, g in zip(path, path[1:]):
                offset = depth / 2 + 0.094
                t = -offset if v > 510 else offset
                u = (f[0] + g[0]) * 0.5
                h = ground(u, v + t)
                edges.box(
                    u,
                    v + t,
                    h + 0.017,
                    abs(f[0] - g[0]) + 0.004,
                    0.167,
                    0.276,
                    'b0aca4',
                )
            for d in stations(a + 0.435, b - 0.435, 1.42):
                u = x + d * side
                w = v + math.copysign(depth * 0.725, v - 511)
                shrub(
                    leaves,
                    u,
                    w,
                    ground(u, w) - 0.018,
                    rng.uniform(0.58, 0.79),
                    rng.uniform(0.74, 1.161),
                    lime=v < 510,
                )
    folded_gate(metal, deck, 171.69, 498.64)
