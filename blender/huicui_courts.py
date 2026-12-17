"""Huicui across the lawn, including the Journalism teaching wing.

The canopy, column spacing and floor noses belong to huicui_front / arcade.
Only site work is added here. Placement and counts inferred from exterior
photos are approximate. Heights follow the project's sloped road mesh.
"""

import math
from functools import cache

from court_garden import seed, shrub, solid_step, trough
from court_surfaces import Deck, Frame, grid, rail, stations, tree_square
from geometry import Mesh
from huicui_throat import north_drive, return_caps
from journalism_court import journalism

EDGE = 9.18
LIP = 3.99
LOBBY = 18.4
FACADE = 41.81
GOLD = 'e5ba58'
IVORY = 'dddacf'


def north_deck(scene, frame, z, ground):
    road = scene.objects['roads']
    strip = scene.objects['paving-campus-verge-m1-m2']

    def level(obj, u, d):
        ok, p, _, _ = obj.ray_cast((*frame.xy(u, d), 24), (0, 0, -1))
        return p.z if ok else -100

    @cache
    def edge(u):
        h = level(road, u, EDGE)
        if h < 0:
            raise ValueError(('Missing north drive', u, h))
        return h + 0.015

    @cache
    def shoulder(u):
        h = level(road, u, 5.16)
        if h < 0:
            raise ValueError(('Unconnected parking', u, h))
        return max(h + 0.075, ground(*frame.xy(u, 1.77)) + 0.051)

    def surface(u, d):
        side = min(1, max(0, (abs(u) - LOBBY) / 6.26))
        finish = edge(u)
        t = max(0, (d - LIP) / (EDGE - LIP))
        # The existing sloping granite apron is steeper than the driveway
        # at its west end. Cover it past the return and taper to the road.
        apron = max(
            z + 0.226 + (finish - (z + 0.226)) * t,
            z + 0.226 - 0.65 * max(0, d - LIP) / (7.25 - LIP)
            if d <= 7.25
            else z - 0.424 + (finish - (z - 0.424)) * (d - 7.25) / (EDGE - 7.25),
        )
        wing = shoulder(u) + (finish - shoulder(u)) * max(0, (d - 2.21) / (EDGE - 2.21))
        return max(
            apron + (wing - apron) * side,
            level(road, u, d) + 0.014,
            ground(*frame.xy(u, d)) + 0.044,
            level(strip, u, d) + 0.023,
        )

    paved = Mesh()
    xs = stations(-FACADE, -LOBBY, 0.43)
    mid = stations(-LOBBY, LOBBY, 0.46)
    east = stations(LOBBY, FACADE, 0.43)
    outer = stations(LIP, 7.25, 0.28) + stations(7.25, EDGE, 0.27)[1:]

    def color(u, d):
        if abs(u) > LOBBY and d < 1.7:
            return 'b9b6ac' if abs(u) % 1.64 < 0.82 else 'c0bcb2'
        return None

    front = xs + mid[1:] + east[1:]
    grid(paved, front, outer, surface, color)
    north_drive(paved, frame, road, ground, front, EDGE, surface)
    sides = stations(0.18, LIP, 0.28)
    for wing in (xs, east):
        grid(paved, wing, sides, surface, color)
    # Material below the paving closes both ends against the grass bank.
    sides_trim = Mesh()
    return_caps(sides_trim)
    for u in (-FACADE, FACADE):
        ds = sides + outer[1:]
        for d0, d1 in zip(ds, ds[1:]):
            a = (u, d0, surface(u, d0))
            b = (u, d1, surface(u, d1))
            skirt = [
                a,
                (u, d0, ground(*frame.xy(u, d0)) - 0.05),
                (u, d1, ground(*frame.xy(u, d1)) - 0.05),
                b,
            ]
            sides_trim.face(skirt if u > 0 else skirt[::-1], '898479')
    return paved, sides_trim


def crosshatch(deck, paint):
    # The forecourt photo shows yellow diamonds clear of the bottom step.
    w = 8.84
    near, far = 4.31, 8.68
    for d in (near, far):
        deck.stripe(paint, (-w, d), (w, d), 0.129, GOLD)
    for x in (-w, w):
        deck.stripe(paint, (x, near + 0.064), (x, far - 0.064), 0.125, GOLD)
    for direction in (-1, 1):
        for i in range(-4, 5):
            x = i * (2 * w / 7)
            lo = max(near + 0.065, near + (far - near) / 2 - w + 0.064 - x)
            hi = min(far - 0.065, near + (far - near) / 2 + w - 0.064 - x)
            if hi <= lo:
                continue
            a = (direction * (x + lo - (near + far) * 0.5), lo)
            b = (direction * (x + hi - (near + far) * 0.5), hi)
            deck.stripe(paint, a, b, 0.101, GOLD, 0.012 if direction < 0 else 0.016)


def parking(frame, deck, paint):
    rows = []
    for sign in (-1, 1):
        center = -31.19 if sign < 0 else 30.4
        for i in range(-3, 4):
            u = center + i * 1.09
            deck.stripe(paint, (u, 1.84), (u, 4.32), 0.048, IVORY)
        # Trim the wall-side edge of the stripe to clear the stone joint at
        # 1.813 m. Preserve the upper edge and all wheel and post positions.
        deck.stripe(
            paint, (center - 3.27, 1.8445), (center + 3.27, 1.8445), 0.056, IVORY
        )
        for i in range(6):
            if (i, sign) in [(1, -1), (4, 1)]:
                continue
            u = center + (i - 2.5) * 1.09 + 0.028 * math.sin(i * 1.9)
            d = 3.06 + 0.065 * math.cos(i * 4.12)
            angle = (0.5 if i != 3 else -0.5) * math.pi + 0.072 * math.cos(
                i * 4.2 + sign
            )
            rows.append(deck.parking(frame, u, d, angle, (3, 4, 0, 3, 2, 4)[i]))
    return rows


def entrance_stonework(steps, deck, z):
    # The two flat risers belong to the north lobby. Set only their narrow
    # non-slip bands and granite joints on the actual upper planes.
    top = z + 0.58
    for out, h in ((3.8, top), (3.99, z + 0.39)):
        for offset in (0.029, 0.084):
            steps.box(0, out - offset, h + 0.005, 36.79, 0.021, 0.011, '7e7c70')
        for i in range(-11, 12):
            steps.box(i * 1.55, out - 0.044, h + 0.008, 0.012, 0.167, 0.009, '8a867d')
    # Continuous landing from the hotel to the shops and two local flights
    # on each side. Avoid an open void under the shop arcade on the low side.
    for side in (-1, 1):
        x = (FACADE + LOBBY) * side / 2
        width = FACADE - LOBBY
        steps.box(x, 0.375, top - 1.207, width, 0.76, 2.378, 'a9a496')
        steps.box(x, 0.388, top - 0.035, width, 0.78, 0.07, 'cdc9bf')
        for i in range(16):
            steps.box(
                side * (LOBBY + (i + 0.5) * width / 16),
                0.38,
                top + 0.003,
                0.015,
                0.76,
                0.009,
                '908c81',
            )
    flights = ((-38.79, 3.21, 8), (-23.49, 4.41, 5), (23.32, 4.26, 3), (37.47, 4.07, 2))
    for x, w, count in flights:
        depth = 0.314
        stop = 0.76 + depth * count
        foot = deck.height(x, stop)
        rise = (top - foot) / (count + 1)
        for i in range(count):
            d = 0.76 + depth * (i + 0.5)
            solid_step(steps, x, d, top - rise * (i + 1), w, depth, 2.14, 'a8a89e')
        if count <= 2:
            continue
        for sign in (-1, 1):
            u = x + sign * (w * 0.5 - 0.119)
            rail(
                steps, (u, 0.59, top), (u, stop - 0.119, top - rise * count), step=0.95
            )
    for a, b in (
        (-37.103, -25.813),
        (-21.186, -18.57),
        (18.57, 21.12),
        (25.62, 35.34),
        (39.61, 41.65),
    ):
        rail(steps, (a, 0.651, top), (b, 0.651, top))


def lobby_trough(stone, leaves, center, z):
    """Grey stone slabs, bamboo shoots and a strip of fine leaves below the culms."""
    surf = ('727372', '7c7e7e', '707372', '838484')
    for j in range(4):
        u = center + (j - 1.5) * 1.62
        stone.box(u, -3.225, z + 0.772, 1.607, 0.053, 0.326, surf[j])
        stone.box(u, -3.23, z + 0.963, 1.612, 0.098, 0.049, '989993')
    for end in (-3.24, 3.24):
        stone.box(center + end, -3.472, z + 0.785, 0.042, 0.55, 0.37, '747777')
    stone.box(center, -3.231, z + 0.602, 6.477, 0.046, 0.038, '454743')
    rng = seed(center, z + 1)
    for j in range(50):
        u = center - 3.10 + j * 0.127 + rng.uniform(-0.042, 0.042)
        v = rng.uniform(-3.45, -3.301)
        base = (u, v, z + 0.999)
        for k in range(7):
            a = k * 2.4 + rng.random() * 0.72
            reach = rng.uniform(0.089, 0.231)
            dx, dy = math.cos(a) * reach, math.sin(a) * reach
            h = rng.uniform(0.1, 0.224)
            # The blade bends over the lip. Only the upper half projects
            # beyond the soil, with a narrow keel catching the sidelight.
            left = (u + dx * 0.5 - dy * 0.156, v + dy * 0.5 + dx * 0.156, z + 1 + h)
            right = (u + dx * 0.5 + dy * 0.156, v + dy * 0.5 - dx * 0.156, z + 1 + h)
            tip = (u + dx, v + dy, z + 1 + h * rng.uniform(0.31, 1.33))
            leaves.face(
                [base, right, tip, left],
                rng.choice(('677e3a', '61723a', 'a2b64b', '91ad47', '859738')),
            )


def shoot(leaves, rng, x, y, h, dx, dy):
    # A second branch at a node, pointing to the outside of the trough.
    tip = (x + dx, y + dy, h + 0.132)
    leaves.line((x, y, h), tip, 0.005, '949457', 3)
    for j in range(5):
        t = 0.174 * (1 + j)
        a, b, c = x + dx * t, y + dy * t, h + 0.132 * t
        length = rng.uniform(0.139, 0.23)
        d = math.copysign(length, dx) * (0.37 if j % 2 else 1.0)
        e = rng.uniform(0.035, 0.131)
        rise = rng.uniform(-0.168, 0.091)
        top = (a + d * 0.45, b + e * 0.6, c + 0.037 + rise * 0.44)
        low = (a + d * 0.45, b + e * 0.4, c - 0.019 + rise * 0.44)
        face = [(a, b, c), top, (a + d, b + e, c + rise), low]
        leaves.face(
            face if d > 0 else face[::-1],
            rng.choice(('59692c', '707637', '8a9540', '8c9c4d', '617938')),
        )


def lobby_jambs(stone, z):
    """Sliding door rail and bronze-to-stone interfaces visible from the drive."""
    for side in (-1, 1):
        x = side * 3.917
        stone.box(x, -3.738, z + 2.948, 0.208, 0.041, 4.692, '383938')
        for h in (1.761, 2.944, 4.129):
            stone.box(x, -3.713, z + h, 0.215, 0.019, 0.012, '848072')
        stone.box(x, -3.721, z + 0.675, 0.239, 0.058, 0.159, '817a68')
        stone.box(side * 3.768, -3.73, z + 2.107, 0.023, 0.049, 2.894, 'a89672')
        # The automatic doors are stacked, leaving a clear opening to
        # the round light behind them. Keep the sill below the leaves.
        for edge in (0.97, 2.747):
            stone.box(side * edge, -3.8, z + 2.099, 0.012, 0.019, 2.854, '484439')
        stone.box(side * 1.865, -3.82, z + 3.493, 1.823, 0.084, 0.072, '545551')
        stone.box(side * 1.865, -3.808, z + 0.683, 1.82, 0.071, 0.017, 'c0b292')
        # Annular transition under the canopy, visible from below.
        for h, rad, depth, color in (
            (5.456, 0.552, 0.027, '9b9584'),
            (5.488, 0.573, 0.04, 'c9bda3'),
            (0.956, 0.548, 0.037, 'bab49f'),
        ):
            stone.cylinder(side * 4.32, -1.79, z + h, rad, depth, color, 32)
    for h, color in ((3.901, '9c9481'), (3.537, '807864')):
        stone.box(0, -3.827, z + h, 7.479, 0.034, 0.017, color)
    stone.box(0, -3.778, z + 0.622, 7.05, 0.014, 0.012, '5c5b51')
    # A small plate on the outer reveal. No invented lettering.
    stone.box(-4.304, -3.753, z + 2.146, 0.334, 0.041, 0.16, 'c8b79f')
    stone.box(-4.304, -3.727, z + 2.146, 0.306, 0.016, 0.108, '9c452b')


def lobby(stone, planting, z):
    """Finish the actual bamboo troughs attached to the opaque side glazing."""
    lobby_jambs(stone, z)
    for side in (-1, 1):
        center = side * 7.36
        lobby_trough(stone, planting, center, z)
        stone.box(center, -3.446, z + 0.992, 6.42, 0.33, 0.019, '443728')
        rng = seed(center, z)
        buds = seed(center, z + 2)
        # Reuse the centre lines of huicui_front.lobby_side_glazing. Each
        # branch grows from a stem and each lanceolate leaf from a node.
        for i in range(28):
            v = i * 2.39996
            stem = center - 3.14 + i * 0.233
            h = 1.48 + 0.83 * (1 + math.cos(v * 0.59))
            lean = 0.24 * math.sin(v)
            y = -3.48 + 0.105 * math.cos(v)
            for j in range(5):
                t = 0.44 + 0.13 * j
                x = stem + lean * t
                level = z + 0.98 + h * t
                dx = (-1 if (i + j) % 2 else 1) * rng.uniform(0.18, 0.42)
                dy = rng.uniform(0.068, 0.217)
                if j in (0, 2, 3, 4) and 4.78 < abs(x) < 10.29:
                    shoot(planting, buds, x, y, level, -dx * 0.81, dy * 0.69)
                end = (x + dx, y + dy, level + 0.222)
                planting.line((x, y, level), end, 0.006, '77793a', 3)
                for k in range(4):
                    p = (k + 1) * 0.234
                    a, b, c = x + dx * p, y + dy * p, level + 0.222 * p
                    span = rng.uniform(0.121, 0.242) * (-1 if dx < 0 else 1)
                    rise = rng.uniform(-0.159, 0.185)
                    f = 0.104 * (-1 if k % 2 else 1)
                    bottom = (a, b, c)
                    tip = (a + span, b + f, c + rise)
                    q = (a + span * 0.5, b + f * 0.4, c + rise * 0.5 + 0.059)
                    r = (a + span * 0.33, b + f * 0.42 + 0.03, c + rise * 0.42 - 0.016)
                    points = [bottom, q, tip, r]
                    planting.face(
                        points if span > 0 else points[::-1],
                        rng.choice(('52602a', '6f812d', '8c9a40', '9caa4e', '65833a')),
                    )
        # Circular feet and annular brass rings above the polished plinths.
        stone.cylinder(side * 4.32, -1.79, z + 0.792, 0.553, 0.037, 'beb79f', 28)
        stone.cylinder(side * 4.32, -1.79, z + 5.54, 0.604, 0.077, 'a7a394', 28)
        for j in range(4):
            x = side * (1.172 * j + 0.572)
            stone.box(x, -3.788, z + 0.599, 1.163, 0.11, 0.036, '918878')
    # A single brushed bin beside the right hand column appears in the
    # straight-on lobby image. It sits clear of the sliding leaves.
    stone.cylinder(-4.985, -1.115, z + 1.022, 0.174, 0.878, '898375', 16, 0.181)
    stone.cylinder(-4.985, -1.115, z + 0.621, 0.184, 0.078, '494a43', 16)
    stone.cylinder(-4.985, -1.115, z + 1.465, 0.188, 0.037, 'bab6a3', 16)
    stone.cylinder(-4.985, -1.115, z + 1.485, 0.131, 0.012, '303735', 16)
    stone.box(-4.985, -0.938, z + 1.282, 0.206, 0.023, 0.155, '252b28')


def north(scene, frame, z, ground):
    pavement, stone = north_deck(scene, frame, z, ground)
    deck = Deck(pavement)
    paint = Mesh()
    planting = Mesh()
    lobby(stone, planting, z)
    crosshatch(deck, paint)
    bikes = parking(frame, deck, paint)
    entrance_stonework(stone, deck, z)
    trees = []
    # Two breaks in the tree line correspond to the two columns framing
    # the lobby. Plant well away from the glass wall on the other bays.
    for i, u in enumerate((-35.69, -26.92, -19.72, 19.92, 26.47, 34.42, 40.72)):
        d = 3.54
        top = (
            max(
                deck.height(u + du, d + dv)
                for du in (-0.54, 0.54)
                for dv in (-0.54, 0.54)
            )
            + 0.095
        )
        h = tree_square(stone, u, d, top, 1.19, 0.52)
        trees.append(
            frame.tree(u, d, (8.3, 9.5, 7.6, 9, 8.2, 9.7, 8.3)[i], int(i in (2, 6)), h)
        )
        for j in range(4):
            angle = j * math.pi / 2 + 0.785
            shrub(
                planting,
                u + 0.48 * math.cos(angle),
                d + 0.48 * math.sin(angle),
                h - 0.014,
                0.196,
                0.208,
                lime=i % 2 == 0,
            )
    for side in (-1, 1):
        # Dwarf clipped shrubs at the ends of the step only. Preserve the
        # canopy, business door lines and access on either side of the lobby.
        trough(
            stone, planting, side * 16.21, 3.02, z + 0.58, 3.66, 1.12, 0.372, deep=0.16
        )
    # Use the complete deck to seat the steps, paint and wheels above.
    # Only the driveway uses the street's asphalt texture. Keep the two
    # narrow strips of stone with the adjacent steps, at their original levels.
    asphalt = Mesh()
    for face, tint in zip(pavement.f, pavement.m, strict=True):
        target = asphalt if tint is None else stone
        target.face([pavement.v[i] for i in face], tint)
    yield (
        'dropoff',
        '主入口落客区与两翼非机动车位',
        frame.place(asphalt),
        'roads',
        {'GXU_Parking': {'cycles': bikes, 'island': []}},
    )
    yield 'lines', '雨棚前禁停网格和车位漆线', frame.place(paint), 'roads', {}
    yield (
        'plaza',
        '柱廊侧梯、护栏与树池',
        frame.place(stone),
        'buildings',
        {'GXU_CourtTrees': trees},
    )
    yield 'garden', '入口低篱', frame.place(planting), 'vegetation', {}


def courts(scene, b, ground):
    a = b['architecture']
    frame = Frame(*a['origin'], a['angle'])
    x, n = frame.xy(0, a['bounds'][3])
    yield from north(scene, Frame(x, n, a['angle']), b['elevation'], ground)
    yield from journalism(scene, b, ground)
