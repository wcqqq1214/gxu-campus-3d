"""Southern court of the network centre, beside the computing college.

The seats and three splayed flights already belong to the tower. Their
mitres are shared by the stone inlays, flower pots and the fan of paving.
"""

import math

from court_garden import hedge, planter, shrub, traffic_cone
from court_surfaces import Deck, Frame, lit_surface, skirt, stations, tree_square
from entrance_paving import Approach
from geometry import Mesh


def network(scene, b, ground):
    assert b['id'] == 'way/759132929'
    rim, greens, court = Mesh(), Mesh(), Mesh()
    left, a, bend, right = b['polygons'][0][0][7:11][::-1]
    z = b['elevation']
    segments = [(left, a), (a, bend), (bend, right)]

    def toe(x):
        for (u, s), (v, t) in segments:
            if x <= v + 0.00001:
                return s + (t - s) * (x - u) / (v - u) - 7.65
        raise ValueError(x)

    # Retain the mature tree beside the western flight, with a square opening
    # in the paving at its actual trunk. The street pole stays on its verge.
    existing = (-267.8, -720.8)
    well = (-252.66, -724.14)
    r = 0.821
    road = Approach(0, -716, 0, scene.objects['roads'], 8, 15)
    verge = scene.objects['paving-campus-verge-m1-m3']
    xlines = [
        left[0],
        existing[0] - r,
        existing[0] + r,
        a[0],
        bend[0],
        well[0] - r,
        well[0] + r,
        right[0] - 1.461,
        right[0],
    ]
    ylines = [well[1] - r, well[1] + r, existing[1] - r, existing[1] + r]
    xx = []
    for x0, x1 in zip(xlines, xlines[1:]):
        xx += stations(x0, x1, 0.672)[:-1]
    xx.append(xlines[-1])

    def row(x):
        dist, end = road.kerb(x)
        y0 = -716 - dist
        y1 = toe(x) + 0.009
        k = y1 - y0
        points = []
        # Keep the same split count across the three changes in stair angle.
        bands = [y0, *ylines, y1 - 1.09, y1]
        for i, (s, t) in enumerate(zip(bands, bands[1:])):
            n = (7, 4, 4, 4, 5, 2)[i]
            for j in range(n):
                y = s + (t - s) * j / n
                h = max(
                    end + 0.02 + (z - 0.027 - end) * (y - y0) / k,
                    lit_surface(verge, x, y) + 0.022,
                    ground(x, y) + 0.039,
                )
                points.append((x, y, h))
        points.append((x, y1, z + 0.006))
        return points

    grid = [row(x) for x in xx]
    last = len(grid) - 2
    for i, (before, after) in enumerate(zip(grid, grid[1:])):
        for j, (p, q, c, d) in enumerate(zip(before, after, before[1:], after[1:])):
            x, y = (p[0] + q[0]) / 2, (p[1] + c[1]) / 2
            if (x > right[0] - 1.461 and y < ylines[1]) or any(
                abs(x - u) < r and abs(y - v) < r for u, v in (existing, well)
            ):
                continue
            tint = ('bfb29e', 'beb19d', 'c1b4a0', 'beaf9b')[(i // 3 + j // 4) % 4]
            if j >= 24:
                tint = 'd0c4af'
            if i in (0, last):
                tint = 'ada18e'
            court.face([p, q, d], tint)
            court.face([p, d, c], tint)
    index = xx.index(xlines[-2])
    for line in (
        grid[0][::-1],
        grid[-1][11:],
        grid[index][:12],
        [line[11] for line in grid[index:]],
    ):
        skirt(rim, line, 0.53)

    # Four narrow copings leave the original trunk and its lawn visible.
    for k in range(4):
        angle = k * math.pi / 2
        rim.box(
            existing[0] + 0.79 * math.cos(angle),
            existing[1] + 0.79 * math.sin(angle),
            z - 0.026,
            0.162,
            1.47,
            0.224,
            'c4bda9',
            angle,
        )
    for i in range(9):
        t = math.tau * i / 9
        shrub(
            greens,
            existing[0] + 0.532 * math.cos(t),
            existing[1] + 0.532 * math.sin(t),
            z - 0.089,
            0.206,
            0.208,
        )
    seat = tree_square(rim, *well, z + 0.016, 1.737, 0.60)
    trees = [Frame(0, 0, 0).tree(*well, 9.2, 0, seat)]
    deck = Deck(court)
    for x, amber in ((-263.78, False), (-254.61, True)):
        y = toe(x) - 1.28
        traffic_cone(rim, x, y, deck.height(x, y), amber=amber)
    # The repeated pot groups sit behind the nosings of the top landing.
    for i, x in enumerate(
        (-268.62, -267.09, -265.65, -264.08, -253.88, -252.51, -251.26, -249.76)
    ):
        planter(
            rim,
            greens,
            x,
            toe(x) + 2.698,
            z + 1.2,
            (0.94, 1.047, 1.183, 0.917)[i % 4],
            tall=i % 3 != 1,
            lime=i % 2 == 1,
        )
    for (x, _), (u, _) in segments:
        for j in range(8):
            y0, y1 = toe(x) + 0.31 * j, toe(u) + 0.31 * j
            h = z + 0.15 * (j + 1)
            for v in (0.038, 0.079):
                rim.face(
                    [
                        (x, y0 + v, h + 0.008),
                        (u, y1 + v, h + 0.008),
                        (u, y1 + v + 0.019, h + 0.008),
                        (x, y0 + v + 0.019, h + 0.008),
                    ],
                    '827664',
                )
            for k in range(1, 5):
                xi = x + (u - x) * k / 5
                rim.box(
                    xi,
                    toe(xi) + 0.31 * j + 0.194,
                    h + 0.006,
                    0.012,
                    0.216,
                    0.011,
                    'a19986',
                )
    for x0, x1, n in ((-271.67, -270.704, -716.72), (-246.87, -241.18, -715.84)):
        hedge(
            greens,
            [(x0, n, ground(x0, n)), (x1, n, ground(x1, n))],
            1.074,
            0.645,
            lime=True,
            flowers=True,
        )
    yield 'network-walk', '网络中心南阶 · 三折铺地与树洞', court, 'roads', {}
    yield (
        'network-details',
        '树池、踏步与门廊盆器',
        rim,
        'buildings',
        {'GXU_CourtTrees': trees},
    )
    yield 'network-foliage', '南廊观叶植物与绿篱', greens, 'vegetation', {}
