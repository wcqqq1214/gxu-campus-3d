"""Steps, path and planting between the Arts annexe and Biyun Lake.

The campus photo from the lake (art.gxu.edu.cn/info/1338/4615.htm)
shows two palms, a tall narrow crown to the right of the galleries and
low hedging. Access widths, plant positions and path colours are inferred
from the model's existing gallery door, north landing and lakeside footpath.
"""

import math
from functools import lru_cache

from arts_elevations import axes
from court_garden import hedge, leaf_cluster, planter, seed
from court_surfaces import Deck, Frame, lit_surface, panel, stations, tree_square
from geometry import Mesh


def path_to_water(
    scene,
    frame,
    ground,
    paving,
    trim,
    *,
    left,
    right,
    start,
    level,
    near,
    far,
    spread=0,
):
    """Find the first path across each section. Fit the last course into it."""
    road = scene.objects['roads']
    grass = scene.objects['paving-campus-verge-1-m1']
    walk = Mesh()
    shades = ('b5ab99', 'aea490', 'b7ad9c', 'afa795', 'b3a99a')
    us = stations(left, right, 0.289)

    @lru_cache(maxsize=256)
    def edge(x):
        def height(t):
            return lit_surface(road, *frame.xy(x, t), {'path'})

        a = near
        while a < far and not math.isfinite(height(a)):
            a += 0.195
        if a >= far or a == near:
            raise ValueError(('Biyun footpath', frame.xy(x, a), near, far))
        b = a
        a -= 0.195
        for _ in range(13):
            mid = (a + b) * 0.5
            if math.isfinite(height(mid)):
                b = mid
            else:
                a = mid
        return b + 0.04, height(b + 0.04)

    def at(u, t):
        end, h = edge(u)
        y = start + t * (end - start)
        x, n = frame.xy(u, y)
        # In the lower lawns, keep the approach only slightly raised.
        target = level + (h + 0.024 - level) * t - spread * math.sin(math.pi * t)
        return (
            u,
            y,
            max(
                target,
                ground(x, n) + 0.063,
                lit_surface(grass, x, n) + 0.04,
                lit_surface(road, x, n) + 0.017,
            ),
        )

    def stone(i, j, a, c):
        if i == 0 or i == len(us) - 2:
            return '9a8776'
        return shades[(i // 2 + 3 * j // 2) % len(shades)]

    ts = stations(0, 1, 0.355 / (far - start))
    panel(walk, trim, us, ts, at, stone, depth=0.923)

    # Each joint follows a shared grid edge. Interpolate its two sides
    # directly instead of cutting the same walk triangles thousands of times.
    def joint(a, b):
        x, y, z = a
        u, v, w = b
        r = 0.007 / math.hypot(u - x, v - y)
        dx, dy = (y - v) * r, (u - x) * r
        trim.face(
            [
                (x - dx, y - dy, z + 0.007),
                (u - dx, v - dy, w + 0.007),
                (u + dx, v + dy, w + 0.007),
                (x + dx, y + dy, z + 0.007),
            ],
            '968b7e',
        )

    for u in us[1:-1:2]:
        for a, b in zip(ts, ts[1:]):
            joint(at(u, a), at(u, b))
    for t in ts[2:-2:2]:
        for a, b in zip(us, us[1:]):
            joint(at(a, t), at(b, t))
    surface = Deck(walk)
    paving.extend(walk)
    return surface


def north(scene, b, ground, paving, trim, plants):
    # The existing north landing has two 150 mm treads and ends 1.9 m
    # from the jambs. The sloping path comes up to the outer riser.
    door = b['form']['entrances'][0]
    f = Frame(*door['center'], -math.radians(door['bearing']))
    top = b['elevation'] + 0.22
    walk, curb, garden = Mesh(), Mesh(), Mesh()
    deck = path_to_water(
        scene,
        f,
        ground,
        walk,
        curb,
        left=-1.895,
        right=1.895,
        start=1.893,
        level=top - 0.302,
        near=13,
        far=21,
        spread=0.141,
    )
    for d, w, z in ((1.45, 3.403, top), (1.9, 3.807, top - 0.15)):
        curb.box(0, d + 0.008, z - 0.013, w, 0.037, 0.031, 'dbc8b1')
        for x in stations(-w * 0.5 + 0.029, w * 0.5 - 0.029, 0.538):
            curb.box(x, d + 0.011, z - 0.079, 0.011, 0.022, 0.091, '72695c')
    for side in (-1, 1):
        x = side * 1.456
        planter(
            curb, garden, x, 2.52, deck.height(x, 2.52) - 0.006, 0.974, tall=side > 0
        )
        for a, b0 in ((3.315, 7.776), (8.678, 12.161)):
            row = [
                (2.476 * side, y, ground(*f.xy(2.476 * side, y)) - 0.056)
                for y in stations(a, b0, 0.478)
            ]
            hedge(garden, row, 0.855, 0.671, flowers=a > 6)
    paving.extend(f.place(walk))
    trim.extend(f.place(curb))
    plants.extend(f.place(garden))


def lake_steps(scene, b, frame, ground, paving, trim):
    z = b['elevation']
    corridor = b['form']['facades'][0]['rule']['openCorridor']
    door = next(q for q in corridor['openings'] if q['kind'] == 'door')
    centre = door['t'] * math.dist(*b['polygons'][0][0][:2])
    xs = stations(centre - 1.112, centre + 1.112, 0.283)
    for lo, hi, h in ((0.031, 0.618, z + 0.016), (0.618, 0.966, z + 0.171)):
        panel(
            paving,
            trim,
            xs,
            [lo, hi],
            lambda u, v: (u, v, h),
            lambda i, *_: 'b4aa99' if i % 3 else 'b9ad97',
            depth=0.639,
        )
        trim.box(centre, hi + 0.003, h + 0.127, 2.24, 0.029, 0.048, 'dcc9af')
    path_to_water(
        scene,
        frame,
        ground,
        paving,
        trim,
        left=xs[0],
        right=xs[-1],
        start=0.966,
        level=z + 0.326,
        near=1.084,
        far=3.2,
    )
    for j in range(28):
        trim.box(
            centre + (j - 13.5) * 0.074, 0.385, z + 0.02, 0.055, 0.149, 0.013, '62645e'
        )
    for x in (xs[0] - 0.056, xs[-1] + 0.056):
        trim.box(x, 0.534, z + 0.106, 0.126, 0.91, 0.428, 'ae9d83')
        trim.box(x, 0.531, z + 0.336, 0.146, 0.973, 0.056, 'd1bfa6')


def tall_tree(wood, foliage, x, y, z):
    """The single tiered, narrow evergreen rising above the gallery roof."""
    rng = seed(x, y)
    height = 19.861
    wood.cylinder(
        x, y, z + height * 0.5 - 0.048, 0.244, height + 0.142, '64513a', 11, 0.053
    )
    for j in range(16):
        t = j / 16
        reach = (1 - t**2) * 2.374 + 0.142
        h = z + 3.142 + 16.241 * t
        for i in range(6):
            a = math.tau * i / 6 + j * 0.526 + rng.uniform(-0.164, 0.164)
            u, v = math.cos(a), math.sin(a)
            r = reach * rng.uniform(0.764, 1.155)
            droop = (1 - t) * 0.926
            knee = (x + u * r * 0.651, y + v * r * 0.651, h - droop * 0.92)
            tip = (x + u * r, y + v * r, h - droop * 0.777 + 0.24)
            wood.line((x, y, h), knee, 0.064 * (1 - t * 0.682), '554c39', 5)
            wood.line(knee, tip, 0.036 * (1 - t * 0.684), '625641', 5)
            leaf_cluster(foliage, *knee, max(0.284, 0.87 - 0.46 * t), 0.632)
            leaf_cluster(foliage, *tip, max(0.193, 0.677 - 0.32 * t), 0.485)
    leaf_cluster(foliage, x, y, z + height - 0.289, 0.517, 0.846)


def garden(scene, f, ground, trim, leaves, wood):
    from court_garden import cycad

    verge = scene.objects['paving-campus-verge-1-m1']

    def seat(u, v):
        x, y = f.xy(u, v)
        return max(ground(x, y), lit_surface(verge, x, y))

    roots = []
    for u, v, h, kind in [
        (6.619, 2.857, 9.426, 2),
        (12.911, 3.052, 10.437, 2),
        (-5.216, -11.814, 10.731, 1),
        (-8.572, -21.79, 10.36, 0),
        (19.358, -6.82, 8.1, 0),
        (30.486, -6.485, 8.378, 0),
        (33.742, -12.166, 7.59, 1),
    ]:
        top = (
            max(seat(u + a, v + b) for a in (-0.59, 0, 0.59) for b in (-0.59, 0, 0.59))
            + 0.114
        )
        level = tree_square(trim, u, v, top, 1.214, 0.694)
        roots.append(f.tree(u, v, h, kind, level))
    x, y = -4.433, -6.841
    tall_tree(wood, leaves, x, y, seat(x, y))

    def bed(a, b, w, h, *, lime=False, flowers=False, burgundy=False):
        path = []
        for t in stations(0, 1, 0.449 / math.dist(a, b)):
            u = a[0] + t * (b[0] - a[0])
            v = a[1] + t * (b[1] - a[1])
            path.append((u, v, seat(u, v) - 0.073))
        hedge(leaves, path, w, h, lime=lime, flowers=flowers, burgundy=burgundy)

    # The low run leaves the gallery door, both palm shafts and the
    # crossing to the opening under the external stair unobstructed.
    bed((4.432, 1.034), (14.143, 1.071), 1.008, 0.81, lime=True)
    bed((8.223, 2.76), (11.417, 3.259), 0.932, 0.693, flowers=True)
    bed((14.621, 3.799), (20.46, 4.065), 1.07, 0.913, burgundy=True)
    bed((16.156, 2.658), (16.271, -5.162), 1.149, 0.947, lime=True)
    bed((16.312, -8.113), (16.32, -11.689), 1.058, 0.827)
    bed((21.823, -10.773), (21.823, -4.683), 1.023, 0.716, lime=True)
    bed((21.823, -3.84), (21.823, 4.41), 1.041, 0.93, flowers=True)
    bed((26.622, -11.891), (26.622, -3.56), 0.881, 0.81, flowers=True)
    bed((26.622, -2.754), (26.622, 3.705), 0.866, 0.812, lime=True)
    bed((-1.396, -10.457), (-1.396, -3.483), 1.28, 0.979)
    bed((-2.13, -10.566), (-2.13, -4.728), 0.843, 0.643, flowers=True)
    bed((-3.313, -3.986), (-10.876, -11.392), 1.286, 0.979, lime=True)
    bed((-1.464, -21.068), (-1.464, -28.856), 1.194, 0.841, flowers=True)
    for u, v, s in [
        (11.293, 2.117, 0.584),
        (17.946, 2.797, 1.063),
        (19.012, 2.859, 0.821),
        (20.044, -10.437, 1.224),
        (30.856, -3.156, 1.28),
        (-4.81, -8.72, 0.838),
    ]:
        cycad(leaves, u, v, seat(u, v) - 0.011, s)
    return roots


def lakeside(scene, b, ground, plants, wood):
    f, _ = axes(b['form']['facades'][0])
    apron, trim, hedges, stem = Mesh(), Mesh(), Mesh(), Mesh()
    roots = garden(scene, f, ground, trim, hedges, stem)
    wood.extend(f.place(stem))
    lake_steps(scene, b, f, ground, apron, trim)
    # Garden walk east of the open stair. The sculpted stair-to-courtyard
    # link on the opposite side stays untouched.
    deck = path_to_water(
        scene,
        f,
        ground,
        apron,
        trim,
        left=22.613,
        right=25.887,
        start=-14.574,
        level=3.871,
        near=3.254,
        far=8.486,
        spread=0.211,
    )
    for x in (22.978, 25.501):
        planter(
            trim,
            hedges,
            x,
            -12.949,
            deck.height(x, -12.949) - 0.016,
            1.025,
            tall=x > 24,
        )
    shore = f.place(apron)
    fixed = f.place(trim)
    plants.extend(f.place(hedges))
    north(scene, b, ground, shore, fixed, plants)
    yield 'arts-walk', '湖边台阶、花园小径与附楼北门', shore, 'roads', {}
    yield (
        'arts-bank',
        '通道石边、台阶与棕榈树池',
        fixed,
        'roads',
        {'GXU_CourtTrees': roots},
    )
