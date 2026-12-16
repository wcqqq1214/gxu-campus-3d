"""West stadium, between the athletics field and Rongjiang Road.

GXU's campus film (1294/28211, 7–13s), the sports college's venue
gallery (1166/2372), and 2019 panoramas 09007200121903051258485349B,
…58247779B and …58292189B. Keep the surveyed curb, central landing,
stair silhouette and ten openings made by west_gym_apron. Dimensions
of the secondary beds, lights and street furniture are estimates.
"""

import json
import math

from campus_parking import parked_car
from court_garden import hedge, shrub, solid_step
from court_surfaces import Deck, Frame, existing_deck, panel, stations
from geometry import Mesh
from second_lane import stone_ball
from west_gym_apron import PROFILE

WORLD = Frame(0, 0, 0)
BAYS = (-14.15, -4.72, 4.72, 14.15)
STONE = ('c1bcae', 'c3bfb1', 'bdbbad', 'c1bcb2', 'c0bcb0', 'c4bfb3')
BORDER = ('a7a69d', 'aaa7a0', 'a5a39b')


def plaza(c, paving, stone):
    """Two shallow flights split around the central street tree. The 28
    existing risers at the top of the court remain in the original shell.
    """

    def slab(u, n):
        return c + u, n, 3.126 + 0.00246 * (n + 431.61)

    def finish(i, j, a, b):
        edge = min(abs(abs(a[0] - c) - u) for u in (4.72, 14.15, 26.46))
        group = BORDER if edge < 0.19 or j in (5, 23) else STONE
        return group[(31 * i + j * j + 17 * i * j + 3 * j) % len(group)]

    # One continuous stone mat. The shorter tongue meets the upper nosings.
    split = (-27.024, -12.026, 4.026, 27.024)
    for i, (a, b) in enumerate(zip(split, split[1:])):
        us = stations(a, b, 0.986)
        ns = stations(-431.018, -411.283, 0.718)
        if i == 1:
            ns.insert(0, -431.61)
        panel(
            paving,
            stone,
            us,
            ns,
            slab,
            lambda col, row, a, b: finish(col, row - int(i == 1), a, b),
            depth=0.599,
        )

    # Tooling joints in the square are independent from its structural
    # panels. Keep even courses all the way across the central approach.
    def grout(x0, x1, y0, y1, tint):
        paving.face(
            [
                (x + c, n, slab(x, n)[2] + 0.009)
                for x, n in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
            ],
            tint,
        )

    for j, n in enumerate(stations(-431.018, -411.283, 0.718)[1:-1], 1):
        grout(-27, 27, n - 0.006, n + 0.006, '999689' if j % 4 else '8b887d')
    for i, u in enumerate(stations(-27, 27, 1.006)[1:-1], 1):
        grout(u - 0.006, u + 0.006, -431.014, -411.292, '969386' if i % 3 else '898679')

    for a, b in [(-12.01, -5.18), (-2.82, 4.01)]:
        mid = c + (a + b) / 2
        datum = 2.641 + 0.0059 * (mid - c + 12) + 0.025
        for j in range(3):
            z = datum + (3.126 - datum) * (j + 1) / 3
            solid_step(
                stone,
                mid,
                -432.594 + 0.396 * j,
                z,
                b - a,
                0.398,
                0.292,
                '9d9990',
                math.pi,
            )
        for x in (c + a + 0.115, c + b - 0.115):
            for j in range(3):
                h = 3.213 - (2 - j) * 0.103
                stone.box(
                    x, -432.594 + 0.396 * j, h - 0.291, 0.225, 0.395, 0.58, 'afa997'
                )
                stone.box(x, -432.594 + 0.396 * j, h, 0.244, 0.393, 0.049, 'cdc6b7')

    # Seal the short returns against the turf below the original throat.
    for side in (-1, 1):
        edge = c - 4 + side * 8.138
        stone.box(edge, -431.705, 2.579, 0.214, 1.376, 1.055, 'b8ae9f')
        stone.box(edge, -431.705, 3.123, 0.253, 1.376, 0.061, 'c7c0b1')
    return Deck.on_walk(paving)


def street_trees(c, stone, plants, roots):
    # The shell already supplies the long bases and their green beds.
    # Set a coping and a fine cap of soil above that material. The island
    # between the flights is deeper and has a new plinth of its own.
    for x, y, w, d, stems in [
        (c - 19.25, -429.3, 13.5, 2.10, [(-1.25, 9.19, 0)]),
        (c - 4.0, -430.55, 2.371, 4.613, [(0, 11.87, 1)]),
        (
            c + 15.25,
            -429.3,
            21.5,
            2.10,
            [(-7.7, 9.76, 1), (2.84, 8.64, 0), (8.86, 7.79, 1)],
        ),
    ]:
        if d > 3:
            stone.box(x, y, 2.998, w, d, 0.96, 'aea695')
        top = 3.515
        stone.box(x, y, top - 0.042, w - 0.28, d - 0.28, 0.08, '736548')
        for s in (-1, 1):
            u = x + s * (w - 0.177) * 0.5
            v = y + s * (d - 0.177) * 0.5
            stone.box(u, y, 3.419, 0.173, d - 0.352, 0.273, 'afa998')
            stone.box(u, y, 3.567, 0.209, d - 0.377, 0.071, 'c9c4b5')
            stone.box(x, v, 3.419, w, 0.177, 0.283, 'a9a18f')
            xs = stations(x - w / 2 - 0.02, x + w / 2 + 0.02, 1.43)
            for a, b in zip(xs, xs[1:]):
                stone.box((a + b) / 2, v, 3.567, b - a - 0.009, 0.203, 0.071, 'c9c4b5')

        for dx, h, kind in stems:
            roots.append(WORLD.tree(x + dx, y, h, kind, top - 0.002))
        if d > 3:
            for sign in (-1, 1):
                shrub(
                    plants,
                    x + sign * 0.278,
                    y + sign * 1.414,
                    top,
                    0.61,
                    0.558,
                    lime=sign == 1,
                )
                shrub(plants, x - sign * 0.593, y + sign * 0.907, top, 0.401, 0.416)
            continue
        for s in (-1, 1):
            hedge(
                plants,
                [
                    (x - w / 2 + 0.323, y + s * 0.446, top),
                    (x + w / 2 - 0.323, y + s * 0.446, top),
                ],
                0.761,
                0.428 + s * 0.059,
                lime=s < 0,
            )
        for i in range(round(w / 1.36)):
            dx = -w / 2 + 0.839 + i * 1.347
            if all(abs(dx - p[0]) > 0.724 for p in stems) and dx < w / 2 - 0.602:
                shrub(
                    plants,
                    x + dx,
                    y + 0.038,
                    top + 0.023,
                    0.605,
                    0.558 + 0.133 * (i % 2),
                )


def globe_standard(m, lights, x, n, h):
    """Warm metal collar, six curved branches and one higher opal globe."""
    iron, brass = '323637', 'ae9062'
    m.cylinder(x, n, h + 0.069, 0.238, 0.15, '88857c', 12, 0.212)
    m.cylinder(x, n, h + 0.494, 0.157, 0.764, iron, 12, 0.106)
    m.cylinder(x, n, h + 2.36, 0.089, 3.107, iron, 10, 0.061)
    m.cylinder(x, n, h + 4.329, 0.072, 0.967, 'c2b69e', 10, 0.048)
    m.cylinder(x, n, h + 3.751, 0.127, 0.496, brass, 9, 0.165)
    for u, r in [
        (0.184, 0.179),
        (0.836, 0.127),
        (0.922, 0.101),
        (3.484, 0.125),
        (3.813, 0.166),
        (4.027, 0.181),
        (4.692, 0.107),
    ]:
        m.cylinder(x, n, h + u, r, 0.057, 'd7c59b', 12)
    for i in range(7):
        a = math.tau * i / 6 + 0.23

        def p(rise, reach):
            return x + reach * math.cos(a), n + reach * math.sin(a), h + rise

        if i == 6:
            e, v, z = p(5.56, 0)
            m.cylinder(x, n, h + 5.146, 0.041, 0.886, 'b4a381', 8)
            r = 0.191
        else:
            e, v, z = p(4.646, 0.856)
            arm = [
                p(3.974, 0.115),
                p(3.976, 0.285),
                p(4.194, 0.379),
                p(4.266, 0.499),
                p(4.183, 0.663),
                p(4.249, 0.838),
                p(4.613, 0.856),
            ]
            for start, end in zip(arm, arm[1:]):
                m.line(start, end, 0.032, 'b8a989', 6)
            m.line(p(4.392, 0.851), p(4.597, 0.57), 0.019, brass, 5)
            m.line(p(4.597, 0.57), p(4.77, 0.089), 0.019, brass, 5)
            r = 0.158
        m.cylinder(e, v, z, 0.062, 0.136, brass, 9, 0.111)
        ring = None
        for j in range(7):
            t = 0.295 + j * (math.pi - 0.365) / 6
            pts = [
                (
                    e + r * math.sin(t) * math.cos(k * math.pi / 5),
                    v + r * math.sin(t) * math.sin(k * math.pi / 5),
                    z + 0.038 + r * (1 - math.cos(t)),
                )
                for k in range(10)
            ]
            if ring:
                for k in range(10):
                    lights.face([ring[k - 1], ring[k], pts[k], pts[k - 1]], 'fff5dd')
            ring = pts
        lights.face(ring, 'fffaf1')


def flights(c, deck, metal, plants, lights):
    for u in BAYS:
        x = c + u
        # Match the pitch of the original YZ profiles. The two LODs keep
        # identical stone cheeks but have differently sampled green tops.
        for side in (-1, 1):
            e = x + side * 0.485
            metal.line((e, -411.307, 3.979), (e, -400.806, 8.178), 0.075, '909992', 7)
            metal.line((e, -411.306, 4.039), (e, -400.812, 8.238), 0.043, 'b9c7c4', 7)
        hedge(
            plants, [(x, -411.086, 4.067), (x, -401.01, 8.081)], 0.888, 0.404, lime=True
        )
        for i in range(5):
            n = -410.583 + i * 2.177 + 0.121 * math.sin(i + x)
            z = 4.159 + 0.4 * (n + 411.1)
            shrub(
                plants,
                x + 0.035 * math.cos(u + i),
                n,
                z,
                0.472,
                0.628,
                lime=(i + int(abs(u))) % 3 == 0,
            )
        if abs(u) > 10:
            n = -412.63
            globe_standard(metal, lights, x, n, deck.height(x, n))
    # A narrow rebated band just below each nosing gives the risers
    # definition in level, head-on views. Back off from both cheeks.
    for a, b in zip(BAYS, BAYS[1:]):
        x0 = c + a + 0.548
        x1 = c + b - 0.548
        for j in range(28):
            n = -411.3 + 0.375 * j
            z = 3.15 + 0.15 * (j + 1)
            metal.face(
                [
                    (x0, n + 0.014, z - 0.039),
                    (x1, n + 0.014, z - 0.039),
                    (x1, n + 0.019, z - 0.011),
                    (x0, n + 0.019, z - 0.011),
                ],
                '89897e',
            )
            metal.face(
                [
                    (x0, n + 0.066, z + 0.007),
                    (x1, n + 0.066, z + 0.007),
                    (x1, n + 0.098, z + 0.007),
                    (x0, n + 0.098, z + 0.007),
                ],
                '94988b',
            )
    # Warm fittings under the three existing steel hoods. Push strips on
    # the doors are interrupted at the mullions, clear of the handles.
    for j in (-1, 0, 1):
        x = c + 7.8 * j
        for i in (-1.5, -0.5, 0.5, 1.5):
            u = x + 1.2 * i
            metal.box(u, -394.193, 8.748, 1.127, 0.036, 0.076, '799694')
            metal.box(u, -394.197, 8.811, 1.125, 0.038, 0.015, 'a2bab4')
            metal.box(u, -394.201, 9.515, 0.156, 0.047, 0.057, 'b0b6af')
        for s in (-1, 1):
            u = x + s * 1.532
            metal.box(u, -394.721, 9.658, 0.976, 0.184, 0.066, '495055')
            lights.box(u, -394.721, 9.61, 0.918, 0.128, 0.038, 'fbe9c9')
        metal.box(x, -394.852, 7.363, 4.743, 1.09, 0.032, '69716c')
        for i in range(13):
            metal.box(x, -395.338 + 0.081 * i, 7.386, 4.722, 0.025, 0.016, '858c80')


def west(gym, stone, plants, roots, paving, cars, tires, metal, lights):
    # Reuse the inclined mesh triangles for the wells rather than projecting
    # crowns onto the coarser terrain. The old soil is 85 mm below the walk.
    soil = existing_deck(gym, {'green'})
    apron = existing_deck(gym, {'gymPavers'})
    wells = json.loads(PROFILE.read_text())['treeWellsEN']
    for i, (x, n) in enumerate(wells):

        def bed(e, y):
            return e, y, soil.height(e, y) + 0.034

        us = stations(x - 0.626, x + 0.626, 0.43)
        ns = stations(n - 0.693, n + 0.693, 0.47)
        for j, (u, v) in enumerate(zip(us, us[1:])):
            for k, (a, b) in enumerate(zip(ns, ns[1:])):
                tint = ('665538', '6e5d3f', '655338')[(j + 2 * k) % 3]
                stone.face([bed(u, a), bed(v, a), bed(v, b)], tint)
                stone.face([bed(u, a), bed(v, b), bed(u, b)], tint)
        roots.append(
            WORLD.tree(
                x,
                n,
                (7.56, 8.33, 9.19, 8.04, 7.85, 7.69, 7.54, 6.91, 8.77, 7.94)[i],
                i % 2,
                bed(x, n)[2],
            )
        )
        for sign in (-1, 1):
            y = n + 0.463 * sign
            u = x + 0.324 * sign
            shrub(
                plants,
                u,
                y,
                bed(u, y)[2],
                0.264,
                0.321 + 0.049 * (i % 3),
                lime=i % 4 == 0,
            )

    # The six surveyed balls already cast in the shell stop at n=-358.
    # Continue to the southern return and leave both stair and tree gaps.
    for i in range(15):
        n = -359.93 - i * 2.12
        x = -133.061 + (-359.93 - n) * 0.012
        if min(abs(n - v) for _, v in wells) < 1.142:
            continue
        stone_ball(stone, x, n, apron.height(x, n) - 0.008)
    for n in [-344.514, -342.819, -339.104, -337.311, -333.474, -331.51]:
        x = -133.816 - (n + 346.405) * 0.028
        stone_ball(stone, x, n, apron.height(x, n) - 0.007)

    # Inlaid drain gratings on the street side of the line of balls.
    for n in (-388.7, -373.21, -361.18, -348.087, -330.27, -296.52, -272.31):
        x = -134.895

        def cell(u, v, a, b, lift, c):
            pts = [
                (x + i, n + j, apron.height(x + i, n + j) + lift)
                for i, j in ((u, a), (v, a), (v, b), (u, b))
            ]
            metal.face(pts[:3], c)
            metal.face([pts[0], pts[2], pts[3]], c)

        cell(-0.273, 0.273, -0.471, 0.471, 0.016, '535448')
        cell(-0.24, 0.24, -0.429, 0.429, 0.026, '30322b')
        for j in range(12):
            a = -0.418 + j * 0.072
            cell(-0.244, 0.244, a, a + 0.041, 0.036, '757264')

    # Resurface only the two small, differently inclined parking aprons.
    # A bay falls across the three-strip transition before the west doors.
    for a, b, lo, hi in [
        (-136.55, -131.614, -355.712, -353.027),
        (-130.882, -127.82, -387.216, -381.63),
    ]:

        def point(u, v):
            return u, v, apron.height(u, v) + 0.028

        def color(i, j, a, b):
            return ('b3ad9c', 'aea897', 'b0ac9d', 'b4ad9c')[(i + 3 * j) % 4]

        panel(
            paving,
            stone,
            stations(a, b, 0.684),
            stations(lo, hi, 0.731),
            point,
            color,
            depth=0.091,
        )
    drive = Deck(paving)
    parked_car(cars, tires, drive.height, -134.092, -354.39, 1.581, 'ink')
    parked_car(cars, tires, drive.height, -129.447, -384.455, -0.122, 'ink', hatch=True)
    for n in (-353.37, -356.015, -358.19):
        metal.box(-129.341, n, 7.679, 0.214, 0.947, 0.078, '676961')
        lights.box(-129.341, n, 7.629, 0.158, 0.888, 0.034, 'fff1d2')


def gym_court(scene, b, ground):
    gym = scene.objects[b['name']]
    c = b['center'][0]
    paving, stone, metal, plants, lights = Mesh(), Mesh(), Mesh(), Mesh(), Mesh()
    parking, cars = Mesh(), Mesh()
    roots, tires = [], []
    deck = plaza(c, paving, stone)
    street_trees(c, stone, plants, roots)
    flights(c, deck, metal, plants, lights)
    west(gym, stone, plants, roots, parking, cars, tires, metal, lights)
    yield 'gym-plaza', '南向主入口石铺广场', paving, 'roads', {}
    yield (
        'gym-stone',
        '临街短梯、西廊石球与两侧树池',
        stone,
        'roads',
        {'GXU_CourtTrees': roots},
    )
    yield 'gym-plants', '阶间绿篱及路缘灌木', plants, 'vegetation', {}
    yield 'gym-entry', '灯架、前廊及西侧排水', metal, 'buildings', {}
    yield 'gym-lights', '阶下球灯与门灯', lights, 'buildings', {}
    yield 'gym-west', '西廊路侧停车铺面', parking, 'roads', {}
    yield 'gym-cars', '西门球墩旁及转角车辆', cars, 'roads', {'GXU_CarSeats': tires}
