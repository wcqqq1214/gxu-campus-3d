"""Close-range stonework along Tonghe Road, including the stadium stair approaches."""

import math

from court_garden import hedge, shrub
from court_surfaces import Deck, Frame, lit_surface, stations
from gym_approach import (
    BEDS,
    GAPS,
    PIT_BACK,
    PIT_FRONT,
    PITS,
    RISE,
    SOIL,
    TREAD,
    kerb,
    lower,
    point,
    rows,
    toe,
)

WORLD = Frame(0, 0, 0)
GRANITE = ('b8b6ae', 'b2b0a9', 'b6b4ad', 'b9b6ad', 'b4b2ac', 'b9b7b0', 'b3b1aa')
WALK = ('aba79f', 'b2ada3', 'b3ada3', 'b5b0a6', 'b0aba0')
DARK = ('93918d', '918e87', '96938d', '999992')
# Allow for the stone facing in front of the coarse shell. A height offset
# alone cannot separate vertical walls, stair risers or the kerb.
FACING = 0.018
LAWN_ROW = (
    -130.65,
    -119.33,
    -108.68,
    -98.68,
    -88.47,
    -77.7,
    -68.74,
    -56.14,
    -50.14,
    -43.65,
)


def stonework(c, paving, stone):
    """Lay mortared slabs on the same control sections as the coarse shell."""
    for name, a, b in rows():
        size = {'foot': 0.62, 'base': 0.62, 'head': 0.79, 'court': 1.06, 'wing': 1.49}[
            name
        ]
        us = stations(a, b, size)
        count = {'foot': 5, 'base': 2, 'head': 3, 'court': 24, 'wing': 14}[name]

        def p(u, r):
            n, z = point(u, r / count, name)
            if name == 'foot' and r == 0:
                n -= FACING
            return c + u, n, z

        for i, (u, v) in enumerate(zip(us, us[1:])):
            for j in range(count):
                group = WALK if name in ('foot', 'base') else GRANITE
                if (
                    (name == 'foot' and j == 0)
                    or (name == 'court' and j in (1, 21))
                    or (name == 'head' and j == 0)
                ):
                    group = DARK
                tint = group[
                    (17 * i + 61 * j + 13 * i * j + int(abs(51 * a))) % len(group)
                ]
                l, r, s, t = p(u, j), p(v, j), p(v, j + 1), p(u, j + 1)
                paving.face([l, r, s], tint)
                paving.face([l, s, t], tint)
                if j == 0 and name == 'foot':
                    stone.face(
                        [(x, n, z - 0.23) for x, n, z in [l, r]] + [r, l], '8c8881'
                    )
                # Recess the border courses optically, keep the top walkable.
                if name == 'court' and (i == 0 or i % 5 == 0):
                    stone.face(
                        [
                            (x + dx, n, z + 0.008)
                            for (x, n, z), dx in [
                                (l, 0),
                                (l, 0.017),
                                (t, 0.017),
                                (t, 0),
                            ]
                        ],
                        '797976',
                    )
            if name in ('court', 'foot'):
                for j in range(1, count):
                    y = j + 0.023
                    stone.face(
                        [
                            (x, n, z + 0.008)
                            for x, n, z in [p(u, j), p(v, j), p(v, y), p(u, y)]
                        ],
                        '95918a',
                    )
    for a, b in GAPS:
        us = stations(a, b, 1.19)
        for j in range(3):

            def at(u, v, dz=0):
                n = toe(u) + TREAD * j - FACING + v
                return c + u, n, lower(u) + (j + 1) * RISE + dz

            depth = TREAD + 0.001 + (FACING if j == 2 else 0)
            for i, (u, v) in enumerate(zip(us, us[1:])):
                stone.face(
                    [
                        at(u, 0, -RISE - 0.01),
                        at(v, 0, -RISE - 0.01),
                        at(v, 0),
                        at(u, 0),
                    ],
                    ('7c7b75', '85847d', '86857d')[(i + 2 * j) % 3],
                )
                stone.face(
                    [at(u, 0), at(v, 0), at(v, depth), at(u, depth)],
                    ('a9a8a0', 'b2b0a8', 'aeaca2')[(3 * j + i) % 3],
                )
                stone.face(
                    [
                        at(u, 0.046, 0.007),
                        at(v, 0.046, 0.007),
                        at(v, 0.078, 0.007),
                        at(u, 0.078, 0.007),
                    ],
                    '797975',
                )
                stone.face(
                    [
                        at(u, -0.007, -0.036),
                        at(v, -0.007, -0.036),
                        at(v, -0.007),
                        at(u, -0.007),
                    ],
                    'bab8ae',
                )
    return Deck.on_walk(paving)


def islands(c, stone, plants, roots):
    """Maintain three discrete soil beds and two longer end returns."""
    for k, (a, b) in enumerate(BEDS):

        def p(u, v, h):
            return c + u, toe(u) + v, lower(u) + h

        def cap(left, right, front, back, h, color):
            stone.face(
                [
                    p(left, front, h),
                    p(right, front, h),
                    p(right, back, h),
                    p(left, back, h),
                ],
                color,
            )

        def lip(a, b, front, back):
            cap(a, b, front, back, 0.614, 'a8a79e')
            corners = [(a, front), (b, front), (b, back), (a, back)]
            for o, t in zip(corners, corners[1:] + corners[:1]):
                stone.face(
                    [p(*o, -0.11), p(*t, -0.11), p(*t, 0.556), p(*o, 0.556)], '888783'
                )
                stone.face(
                    [p(*o, 0.556), p(*t, 0.556), p(*t, 0.614), p(*o, 0.614)], 'b5b3aa'
                )

        front, back = PIT_FRONT - FACING, PIT_BACK + FACING
        lip(a - FACING, a + 0.188, front, back)
        lip(b - 0.188, b + FACING, front, back)
        for start, end in ((front, PIT_FRONT + 0.188), (PIT_BACK - 0.188, back)):
            xs = stations(a + 0.188, b - 0.188, 1.35)
            for left, right in zip(xs, xs[1:]):
                lip(left, right, start, end)
        soil = stations(a + 0.188, b - 0.188, 0.5)
        for i, (left, right) in enumerate(zip(soil, soil[1:])):
            cap(
                left,
                right,
                PIT_FRONT + 0.188,
                PIT_BACK - 0.188,
                SOIL,
                ('6e8143', '6a7942', '78884d', '627840')[(3 * i + k) % 4],
            )
        u = (a + b) / 2
        if (a, b) in PITS:
            # The west pit surrounds tree 521. Preserve the original trunk.
            if (a, b) != PITS[0]:
                roots.append(
                    WORLD.tree(
                        *p(u, 1.07, SOIL)[:2],
                        9.87 if k == 2 else 9.29,
                        0,
                        lower(u) + SOIL,
                    )
                )
            for i in range(12):
                sign = 1 if i % 2 else -1
                x, n, z = p(
                    u + sign * (0.75 + 0.15 * math.sin(i + u)),
                    PIT_FRONT + 0.48 + 0.30 * i,
                    0.481,
                )
                shrub(
                    plants,
                    x,
                    n,
                    z,
                    0.248,
                    0.12 + math.sin(i + u) * 0.026,
                    lime=i % 3 == 0,
                )
            continue
        for u, height in (
            [(a + 3.4, 10.07), (b - 1.29, 9.13)]
            if k == 0
            else [(a + 1.38, 12.17), (b - 2.25, 9.92)]
        ):
            x, n, z = p(u, 1.25, SOIL)
            roots.append(WORLD.tree(x, n, height, 0, z))
        for j, v in enumerate((-0.23, 0.96, 2.4)):
            hedge(
                plants,
                [p(a + 0.61, v, 0.485), p(b - 0.61, v, 0.485)],
                1.12,
                0.514 + 0.071 * j,
                lime=j == 0,
            )
        # Dark red planting at the east end nearest the underpass.
        if k:
            hedge(
                plants,
                [p(b - 5.61, 0.46, 0.764), p(b - 0.61, 0.46, 0.764)],
                1.35,
                0.826,
                burgundy=True,
            )
        for i, u in enumerate(stations(a + 0.46, b - 0.46, 1.02)):
            x, n, z = p(u, 2.02 + 0.34 * math.sin(i), 0.497)
            shrub(plants, x, n, z, 0.7, 0.679 + 0.12 * math.cos(i * 4), lime=i % 3 == 1)


def shade(scene, stone, roots):
    # The avenue is set well back from the brick walk. Ground it on the
    # actual grass surface, which is higher than the bare terrain here.
    for i, x in enumerate(LAWN_ROW):
        n = -453.09 + 0.0295 * (x + 85.46) + 0.31 * math.cos(i * 4.18)
        h = lit_surface(scene.objects['green'], x, n, {'green'})
        if not math.isfinite(h):
            raise ValueError(('Tree outside the grass court', x, n))
        # Narrow rings of exposed earth at the whitewashed trunks.
        rim = []
        for j in range(14):
            angle = math.tau * j / 14
            radius = 0.72 + 0.086 * math.cos(3 * angle + i) + 0.04 * math.sin(5 * angle)
            e, v = x + radius * math.cos(angle), n + radius * math.sin(angle)
            rim.append(
                (e, v, lit_surface(scene.objects['green'], e, v, {'green'}) + 0.022)
            )
        h += 0.032
        for a, b in zip(rim, rim[1:] + rim[:1]):
            stone.face([(x, n, h), a, b], ('60583d', '655d40', '69613e')[i % 3])
        roots.append(
            WORLD.tree(
                x,
                n,
                (10.05, 9.58, 10.32, 9.83, 9.19, 9.38, 10.04, 10.87, 9.77, 10.18)[i],
                0,
                h,
            )
        )


def tonghe(scene, paving):
    """Concrete bays and narrow, faded lane lines in front of the south steps.

    Clip to both existing road meshes. The bridge approach takes over part
    way through a slab, with a separate camber on each side of the join.
    """
    from south_gate_site import clip_edge
    from terrain_overlay import winding

    # Four short courses across the road, finished together in each bay.
    origin = -442.0

    def edge(x, s):
        return (x, origin + 0.0295 * (x + 85.46) + s)

    for name in ('roads', 'infra-approach-chongzuo-bridge'):
        mesh = scene.objects[name].data
        # The older yellow dashes replace cut-outs in the road surface.
        # They carry the same grade and must be included under the new paint.
        surface = {
            i
            for i, material in enumerate(mesh.materials)
            if material and material.name in {'asphalt', 'roadYellow', 'roadWhite'}
        }
        if not surface:
            raise ValueError(('Missing asphalt', name))
        triangles = []
        for face in mesh.loop_triangles:
            if face.material_index not in surface:
                continue
            points = [mesh.vertices[i].co[:] for i in face.vertices]
            if max(p[1] for p in points) < -448 or min(p[1] for p in points) > -437:
                continue
            xmin, xmax = min(p[0] for p in points), max(p[0] for p in points)
            if xmin < -59.1 and xmax > -134.2 and winding(points) > 1e-6:
                triangles.append((xmin, xmax, points))
        if not triangles:
            raise ValueError(('No road panels', name))

        def ribbon(a, b, lo, hi, lift, tint):
            box = [edge(a, lo), edge(b, lo), edge(b, hi), edge(a, hi)]
            for xmin, xmax, face in triangles:
                if a >= xmax or b <= xmin:
                    continue
                for p, q in zip(box, box[1:] + box[:1]):
                    face = clip_edge(face, p, q, True)
                    if len(face) < 3:
                        break
                for l, r in zip(face[1:], face[2:]):
                    tri = [face[0], l, r]
                    if winding(tri) > 1e-5:
                        paving.face([(x, n, z + lift) for x, n, z in tri], tint)

        for i in range(16):
            a, b = -134.2 + i * 4.69, -134.2 + (i + 1) * 4.69
            for j in range(4):
                swatches = ('938c83', '958d84', '908a82', '938d85', '988f87')
                ribbon(
                    a,
                    b,
                    -4.04 + 2.02 * j,
                    -2.02 + 2.02 * j,
                    0.028,
                    swatches[(i * 3 + j + 2 * i * j) % 5],
                )
            ribbon(a, a + 0.024, -4.04, 4.04, 0.037, '79736c')
        ribbon(-132.15, -59.24, -0.059, 0.059, 0.046, 'dfb765')
        for side in (-2.29, 2.29):
            for i in range(12):
                a = -130.7 + 6 * i
                ribbon(a, a + 1.98, side - 0.054, side + 0.054, 0.046, 'd0cabe')


def east_walk(c, deck):
    """Return to the red brick path below the eastern hedge."""

    # The two loose bikes in the street view sit on the path itself.
    def corners(u):
        n, _ = kerb(u)
        return (c + u, n + 0.39), (c + u, toe(u) + PIT_FRONT - 0.23)

    a, b = corners(26.32)
    d, e = corners(31.54)
    panel = deck.patch.cut([a, d, e, b], lambda *_: 'a67064', 0.024, convex=True)
    apron = Deck(panel)
    cycles = [
        apron.parking(WORLD, c + 27.58, -435.51, 0.56, 2),
        apron.parking(WORLD, c + 30.12, -435.35, 2.94, 3),
    ]
    return (
        'gym-bikes',
        '东端红砖步道与单车',
        panel,
        'roads',
        {'GXU_Parking': {'cycles': cycles, 'island': []}},
    )


def posts(c, deck, metal, lights):
    for u in (-17.11, 17.36):
        x, n = c + u, kerb(u)[0] + 0.519
        h = deck.height(x, n)
        metal.cylinder(x, n, h + 0.108, 0.183, 0.212, '7c8179', 10)
        metal.cylinder(x, n, h + 3.216, 0.084, 6.42, 'c1c4be', 9, 0.048)
        for s in (-1, 1):
            a = x + s * 0.096
            b = x + s * 0.49
            metal.line(
                (x, n, h + 5.94), (x + s * 0.916, n, h + 6.33), 0.038, 'ccd0c9', 6
            )
            metal.box(x + s * 0.916, n, h + 6.323, 0.533, 0.219, 0.168, 'abb1a8')
            lights.box(x + s * 0.916, n, h + 6.234, 0.384, 0.183, 0.04, 'fff0d4')
            for z in (2.12, 3.986):
                metal.line((x, n, h + z), (b + s * 0.051, n, h + z), 0.022, '999b90', 6)
            metal.box(
                (a + b) / 2,
                n,
                h + 3.046,
                abs(b - a),
                0.029,
                1.79,
                '374e77' if s < 0 else '9b4537',
            )
