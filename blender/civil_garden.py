"""School of Civil Engineering and Architecture, southeast entry.

Retain the mapped oval, red sidewalk, angular roof and walk-through
portal. The school photographs position the low sign within the oval,
the two recently planted saplings, east path and the rock at the corner.
Paving widths, planting locations and parking arrangement are estimates.
"""

import math

from arts_garden import bough
from civil_portico import portico
from civil_sculpture import civil_sign, rock
from court_garden import leaf_cluster, point, seed
from court_surfaces import Deck, Frame, lit_surface, panel, stations
from geometry import Mesh


def sapling(wood, leaves, ground, x, n, scale):
    """Slender trunk in three angled bamboo braces with bound forked tops."""
    z = ground(x, n)
    rng = seed(x, n)

    def at(a, r, h):
        return *point(x, n, a, r * scale, 0), z + h * scale

    bough(
        wood,
        [
            at(0, 0, -0.138),
            at(0, 0, 1.94),
            at(0, 0, 2.43),
            at(0, 0.086, 3.6),
            at(1.9, 0.191, 4.88),
            at(1.75, 0.235, 5.922),
        ],
        [scale * r for r in (0.164, 0.109, 0.107, 0.091, 0.076, 0.028)],
        '685443',
        9,
    )
    wood.cylinder(x, n, z + 2.108 * scale, 0.154 * scale, 0.298 * scale, '493934', 12)
    for i in range(3):
        a = i * math.tau / 3 + 0.221
        fx, fy = at(a, 1.09, 0)[:2]
        foot = fx, fy, ground(fx, fy) - 0.071
        top = at(a, 0.08, 2.308)
        wood.line(foot, top, 0.048 * scale, 'a68659', 7)
        for t in (0.16, 0.38, 0.61, 0.84):
            wood.line(
                *(
                    tuple(v + (w - v) * s for v, w in zip(foot, top, strict=True))
                    for s in (t - 0.004, t + 0.005)
                ),
                0.055 * scale,
                '755a40',
            )
    for t in (2.002, 2.08, 2.164):
        wood.cylinder(x, n, z + t * scale, 0.249 * scale, 0.039 * scale, '746852', 12)
    for i in range(10):
        a = i * 2.399 + 0.088
        h = 2.292 + 0.246 * i
        rad = rng.uniform(0.647, 1.034)
        # Follow the centreline of the leaning upper stem.
        lo, hi = (
            (at(0, 0, 2.43), at(0, 0.086, 3.6))
            if h < 3.6
            else (at(0, 0.086, 3.6), at(1.9, 0.191, 4.88))
        )
        r = max(0, (z + h * scale - lo[2]) / (hi[2] - lo[2]))
        foot = tuple(a + (b - a) * r for a, b in zip(lo, hi, strict=True))
        elbow = at(a, 0.441 * rad, h + 0.489)
        end = at(a, rad, h + 1.245)
        bough(
            wood,
            [foot, elbow, end],
            [scale * r for r in (0.065, 0.042, 0.019)],
            '66523d',
            6,
        )
        for j in (1, -1):
            tip = at(a + j * 0.343, rad * 1.088, h + 1.523 + j * 0.275)
            wood.line(end, tip, 0.018 * scale, '736046')
            leaf_cluster(
                leaves,
                *tip,
                rng.uniform(0.374, 0.711) * scale,
                rng.uniform(0.5, 0.866) * scale,
            )
    for i in range(4):
        leaf_cluster(leaves, *at(i * 1.602, 0.414, 6.036), scale * 0.806, scale * 0.874)


def east_path(scene, ground, site, trim):
    """Meet the ellipse, its north spur and the two east sidewalk openings.

    The 281 and 299 degree street views place a narrower diagonal across
    the broad middle path. Use the very same vertices at the oblique joints.
    """
    path = scene.objects['site-civil-main-front-connection']
    sidewalk = scene.objects['site-west-walk-grid-1-2']
    start = site['center'][0] + site['radii'][0]
    end = -465.328
    centre, skew, half = -470.22, 0.751, 0.732

    def axis(x):
        return site['center'][1] + 0.126 * (x - start)

    def middle(x, v):
        n = axis(x) + v
        a = lit_surface(path, start, axis(start) + v, {'path'})
        b = lit_surface(sidewalk, end, axis(end) + v)
        if not math.isfinite(a + b):
            raise ValueError(('Civil garden junction', v, a, b))
        plane = a + (b - a) * (x - start) / (end - start)
        return (
            x,
            n,
            max(
                ground(x, n) + 0.101,
                plane,
                lit_surface(path, x, n),
                lit_surface(sidewalk, x, n),
            )
            + 0.017,
        )

    walkway = Mesh()
    colors = ('c3beb1', 'c8c4b8', 'c5c2b6', 'c6c1b7', 'c2bdb1')

    def tile(i, j, *_):
        return colors[(i * 3 + j + i // 3) % 5] if j in (1, 2) else 'a79f92'

    branch = [-0.552, -0.448, 0, 0.448, 0.552]
    joins = {s: [centre + (v - s * half) / skew for v in branch] for s in (-1, 1)}
    north, south = joins[1], joins[-1]
    xs = (
        stations(start, north[0], 0.489)[:-1]
        + north
        + stations(north[-1], south[0], 0.489)[1:-1]
        + south
        + stations(south[-1], end, 0.489)[1:]
    )
    panel(walkway, trim, xs, [-half, -0.632, 0, 0.632, half], middle, tile, depth=0.572)

    for side, to, boundary in ((1, -478.609, path), (-1, end, sidewalk)):

        def oblique(t, v):
            join = centre + (v - side * half) / skew
            if t == 0:
                return middle(join, side * half)
            x = join + t * (to - join)
            n = axis(x) + skew * (centre - x) + v
            entry = middle(join, side * half)[2]
            exit_h = lit_surface(boundary, to, axis(to) + skew * (centre - to) + v)
            if not math.isfinite(exit_h):
                raise ValueError(('Missing Civil diagonal landing', to, v))
            plane = entry + t * (exit_h + 0.017 - entry)
            return (
                x,
                n,
                max(plane, ground(x, n) + 0.118, lit_surface(boundary, x, n) + 0.017),
            )

        ts = stations(0, 1, 0.079 if side > 0 else 0.113)
        # Reverse one set of stations so both legs face the sun.
        panel(
            walkway,
            trim,
            ts if side < 0 else ts[::-1],
            branch,
            oblique,
            tile,
            depth=0.572,
        )
    return walkway


def apron(ground, frame, level, trim):
    """A shallow stone threshold, meeting the road without a flight of stairs."""
    local = Mesh()
    palette = ('bab4a8', 'b9b4a9', 'beb9af', 'b7b4ab', 'bcb8ae', 'c0bab1')

    def tint(i, j, a, b):
        return palette[(i + j * 3 + i // 4 + j * i) % 6]

    def p(u, v):
        # At the mouth the drive crosses the original thin slab. Lift
        # the finish just above the asphalt, extending the joints westward.
        x, n = frame.xy(u, v)
        h = level + 0.153 + 0.0041 * v
        if u < -13.27:
            h -= (-13.27 - u) * 0.0051
        return u, v, max(ground(x, n) + 0.043, h)

    def tile(x0, x1, y0, y1):
        panel(
            local,
            trim,
            stations(x0, x1, 0.625),
            stations(y0, y1, 0.483),
            p,
            tint,
            depth=0.385,
        )

    tile(-19.62, -13.03, -2.488, 0.012)
    tile(-13.03, 0.028, -2.488, -0.302)
    tile(0.028, 2.74, -2.488, 4.644)
    deck = Deck(local)
    for i in range(1, 5):
        v = -0.302 - 2.186 * i / 5
        deck.stripe(trim, (-12.926, v), (2.74, v), 0.013, '8d897e', 0.006)
    for u in stations(-13.03, 0.028, 0.625):
        deck.stripe(trim, (u, -2.46), (u, -0.46), 0.012, '938f85', 0.006)
    for v in (-2.398, -2.343):
        deck.stripe(trim, (-19.61, v), (2.74, v), 0.022, '807e76')
    cycles = []
    for j in range(6):
        yaw = math.pi / 2 + (math.pi if j in (1, 4) else 0) + (j % 3 - 1) * 0.152
        cycles.append(
            deck.parking(
                frame,
                -19.018 + j * 1.016,
                -1.019 - (j % 2) * 0.092,
                yaw,
                (4, 1, 2, 3, 0, 1)[j],
            )
        )
    return local, cycles


def ground_details(trim, ground):
    # Two inspection lids on the grass near the intersecting walks.
    # Lay the inserts in the actual slope, with a narrow metal surround.
    for x, n, angle in ((-467.57, -851.7, -0.043), (-471.82, -862.9, 0.042)):

        def p(u, v, h):
            a, b = point(x, n, angle, u, v)
            return a, b, ground(a, b) + h

        coords = [(-0.416, -0.358), (0.416, -0.358), (0.416, 0.358), (-0.416, 0.358)]
        for i, (u, v) in enumerate(coords):
            a, b = coords[i - 1]
            trim.face(
                [p(a, b, -0.09), p(u, v, -0.09), p(u, v, 0.024), p(a, b, 0.024)],
                '6c6653',
            )
            trim.face(
                [
                    p(a, b, 0.024),
                    p(u, v, 0.024),
                    p(u * 0.893, v * 0.888, 0.027),
                    p(a * 0.893, b * 0.888, 0.027),
                ],
                '9c927d',
            )
        trim.face([p(u * 0.893, v * 0.888, 0.027) for u, v in coords], '958d7b')
        for a in (-1, 1):
            trim.line(
                p(a * 0.276, -0.053, 0.03), p(a * 0.276, 0.053, 0.03), 0.013, '544d41'
            )
    # Small green lawn marker, shaped like a tree.
    x, n = -481.824, -862.626
    z = ground(x, n)
    trim.cylinder(x, n, z + 0.199, 0.019, 0.62, '25432e', 7)
    trim.box(x, n, z + 0.429, 0.456, 0.033, 0.168, '2d6547', 0.14)
    trim.face(
        [
            (*point(x, n, 0.14, u, 0), z + h)
            for u, h in ((-0.181, 0.48), (0.181, 0.48), (0, 0.764))
        ],
        '307250',
    )
    trim.box(x, n, z + 0.466, 0.32, 0.043, 0.014, 'bbbc7c', 0.14)


def civil(scene, b, ground, site):
    entry = next(e for e in b['form']['entrances'] if e['id'] == 'southeast-main')
    frame = Frame(*entry['flushEntrance']['returnGlazing']['corner'], 0)
    trim, metal, lights, plants = Mesh(), Mesh(), Mesh(), Mesh()
    # Use the graded datum of this building. Its centre height sampled
    # on the coarse DEM alone is 2.88 m above the corrected forecourt.
    level = b['elevation']
    apron_mesh, cycles = apron(ground, frame, level, trim)
    portico(frame, level, ground, trim, metal, lights, plants)
    yield (
        'civil-apron',
        '檐下石板与西侧停车带',
        frame.place(apron_mesh),
        'roads',
        {'GXU_Parking': {'cycles': cycles, 'island': []}},
    )
    yield 'civil-entry', '玻璃门、拉手、门牌与铝框', frame.place(metal), 'buildings', {}
    yield 'civil-lights', '雨篷嵌灯', frame.place(lights), 'buildings', {}
    yield (
        'civil-stone',
        '浅黄石材、柱脚、檐边与铺装拼缝',
        frame.place(trim),
        'buildings',
        {},
    )
    verge = Mesh()
    path = east_path(scene, ground, site, verge)
    yield 'civil-walk', '草坪环路与东侧交叉小径', path, 'roads', {}
    yield 'civil-sign', '草坪立体字', civil_sign(ground, site), 'buildings', {}
    verge.extend(rock(ground))
    ground_details(verge, ground)
    yield 'civil-rock', '景石、铭牌、井盖与小径边缘', verge, 'roads', {}
    wood = Mesh()
    for x, n, scale in ((-488.937, -861.997, 0.964), (-475.831, -860.871, 1.084)):
        sapling(wood, plants, ground, x, n, scale)
    yield 'civil-wood', '草坪乔木与三角竹撑', wood, 'vegetation', {}
    yield 'civil-plants', '门前小乔木和绿篱', plants, 'vegetation', {}
