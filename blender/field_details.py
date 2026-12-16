"""Track details from the west grandstand and east courts aerial photographs.

D-sectors follow the existing straight/curve joins, including each field's own
rotation. Lamp count on the west straight is visible in the overhead image.
Tower heights, lights and the small jumping beds are schematic, not survey data.
"""

import math

from geometry import Mesh
from sports import band, oval, strip


def tower(m, x, y, z):
    angle = math.atan2(-y, -x)
    c, s = math.cos(angle), math.sin(angle)

    def pos(dx, dy, h):
        return x + dx * c - dy * s, y + dx * s + dy * c, z + h

    def box(dx, dy, h, w, d, t, finish):
        m.box(*pos(dx, dy, h), w, d, t, finish, angle)

    steel = '939d9e'
    box(0, 0, -0.39, 1.14, 1.14, 1.42, 'b4afa4')
    m.cylinder(*pos(0, 0, 0.415), 0.47, 0.21, '657377', 12)
    m.cylinder(*pos(0, 0, 10.55), 0.29, 20.1, 'cbd1cb', 12, 0.151)
    box(-0.06, 0, 1.63, 0.61, 0.47, 1.11, '939d98')
    for i in range(8):
        a = i * math.pi / 4
        m.cylinder(
            *pos(0.38 * math.cos(a), 0.38 * math.sin(a), 0.534), 0.05, 0.07, '505b5c', 6
        )
    for height in (5.9, 11.75, 17.65):
        m.cylinder(*pos(0, 0, height), 0.335 - 0.007 * height, 0.155, steel, 10)
    for u in (-1.44, 1.44):
        box(0.0, u, 19.89, 0.112, 0.125, 2.05, steel)
        m.line(pos(0, 0, 17.09), pos(0, u, 18.95), 0.068, steel, 6)
    for row in range(3):
        h = 19.16 + 0.69 * row
        box(0.14, 0, h, 0.145, 4.21, 0.14, '747f81')
        for i in range(-2, 3):
            y0 = i * 0.814
            # Each projector faces inwards with its bright face tilted down.
            box(0.33, y0, h, 0.36, 0.69, 0.47, '576468')
            for span, z0, span_z, lens in [
                (0.695, 0.47, 0.547, 'c4cbcb'),
                (0.59, 0.38, 0.568, 'f9f5dd'),
            ]:
                corners = [
                    pos(span_z + dz * 0.37, y0 + dy, h + dz)
                    for dy, dz in [
                        (-span / 2, -z0 / 2),
                        (span / 2, -z0 / 2),
                        (span / 2, z0 / 2),
                        (-span / 2, z0 / 2),
                    ]
                ]
                m.face(corners, lens)


def field_details(field):
    m = Mesh()
    x, y = field['center']
    c, s = math.cos(field['rotation']), math.sin(field['rotation'])
    z = field['elevation'] + 0.46
    r = field['outerRadius'] - field['laneCount'] * field['laneWidth']
    h = field['straightHalfLength']
    west = field['id'] == 'west-track'
    end = field['pitchLength'] / 2 + 2.28
    a = math.asin((end - h) / (r - 0.17))
    for side in (-1, 1):
        # Red synthetic run-off areas end behind the net, not on the white line.
        loop = [
            (
                side * (r - 0.17) * math.cos(t),
                side * (h + (r - 0.17) * math.sin(t)),
                z + 0.023,
            )
            for t in (a + (math.pi - 2 * a) * k / 72 for k in range(73))
        ]
        center = (0, side * (end + 4), z + 0.023)
        for k, p in enumerate(loop):
            m.face(
                [center, p, loop[(k + 1) % len(loop)]], 'bf5a46' if west else 'bc6653'
            )
        for j in (-1, 1):
            tower(m, side * (field['outerRadius'] + 2.25), j * 49, z)
        # Narrow, contrasting gutters bordering lane one, broken at the straights.
        strip(
            m,
            [(side * (r - 0.18), -h), (side * (r - 0.18), h)],
            z + 0.026,
            0.214,
            '776f62',
        )
        for j in range(-30, 30):
            m.box(
                side * (r - 0.133),
                1.5 * j + 0.75,
                z + 0.056,
                0.125,
                1.474,
                0.088,
                'e6e4d5',
            )
        for j in range(-12, 13):
            m.box(side * (r - 0.247), 3.56 * j, z + 0.036, 0.105, 0.32, 0.046, '344240')
            for i in (-1, 0, 1):
                m.box(
                    side * (r - 0.247),
                    3.56 * j + i * 0.08,
                    z + 0.064,
                    0.103,
                    0.026,
                    0.017,
                    '929696',
                )
        # Stagger dashes through the outer half of the bend.
        for lane in range(field['laneCount']):
            t = 0.29 + lane * 0.123

            def lane_point(dr):
                rad = r + (lane + dr) * field['laneWidth']
                return side * rad * math.cos(t), side * (h + rad * math.sin(t))

            strip(m, [lane_point(0.12), lane_point(0.88)], z + 0.04, 0.095, 'eee9d9')
    band(m, oval(r - 0.093, h), oval(r - 0.025, h), z + 0.048, 'e8e6d8')
    for side in [-1, 1]:
        # Small grass islands in the southern D, clear of the goal return.
        shape = [
            (side * u, -v, z + 0.043)
            for u, v in [
                (4.12, end + 1.02),
                (22.3, end + 1.02),
                (21.8, end + 2.0),
                (7.75, end + 11.59),
                (5.55, end + 8.68),
            ]
        ]
        m.face(shape if side < 0 else shape[::-1], '526d3b' if west else '788e47')
    # Padded landing bed visible at the north end of the aerial images.
    m.box(0, end + 3.29, z + 0.22, 6.48, 3.88, 0.38, '546761' if west else '4379a8')
    for i in range(4):
        m.box(
            1.572 * (i - 1.5),
            end + 3.29,
            z + 0.47,
            1.54,
            3.80,
            0.21,
            'b5c3bf' if west else '459bcb',
        )
    for i in (-1, 1):
        m.cylinder(i * 3.2, end + 1.57, z + 1.15, 0.052, 2.3, 'd7d6c7', 8)
        m.cylinder(i * 3.2, end + 1.57, z + 0.15, 0.201, 0.25, '6c7774', 8)
    m.v = [(x + c * u - s * v, y + s * u + c * v, t) for u, v, t in m.v]
    return m
