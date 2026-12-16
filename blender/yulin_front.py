"""Humanities and Law entrance hardware and the stone figure by the east drive.

The silhouette, folded sleeves and rose-coloured plinth follow GXU's
college gallery, photographs of the two entrances and OSM node 8186079487.
No inferred inscription is added. This is an exterior, schematic sculpture.
"""

import math

from court_surfaces import Frame
from geometry import Mesh
from teaching_lane import outside_unit


def portals(building, trim, metal, lights):
    level = building['elevation']
    for index, along in ((2, 0.655), (6, 0.305)):
        facet = next(
            f
            for f in building['form']['facades']
            if not f['ring'] and f['edge'] == index
        )
        a, b = facet['start'], facet['end']
        x, n = (s + along * (t - s) for s, t in zip(a, b))
        basis = Frame(x, n, math.atan2(a[1] - b[1], a[0] - b[0]))
        m, l, tread = Mesh(), Mesh(), Mesh()

        def piece(u, v, z, w, d, h, finish):
            m.box(u, v, level + z, w, d, h, finish)

        # Recessed dark fascia, fanlights, bronze stiles, push bars and
        # projecting D-shaped pulls. The photo shows two pairs of leaves.
        piece(0, 1.021, 3.031, 4.764, 0.098, 0.117, '544941')
        piece(0, 1.037, 2.589, 4.744, 0.072, 0.058, 'a89371')
        pitch = 4.75 / 4
        for j in range(5):
            u = (j - 2) * pitch
            piece(u, 1.029, 1.649, 0.058, 0.083, 2.648, '867258')
            piece(u - 0.017, 0.983, 1.649, 0.012, 0.014, 2.647, 'bca881')
        for j in range(4):
            u = (j - 1.5) * pitch
            piece(u, 1.012, 1.369, pitch - 0.062, 0.053, 0.118, 'd3cbb7')
            piece(u, 1.006, 0.39, pitch - 0.061, 0.048, 0.146, '776d62')
            piece(u, 0.976, 0.456, pitch - 0.074, 0.021, 0.018, 'bdb5a3')
            pull = u + (0.454 if j % 2 == 0 else -0.454)
            for h in (1.107, 1.636):
                m.line(
                    (pull, 1.048, level + h),
                    (pull, 0.918, level + h),
                    0.013,
                    'ac926e',
                    7,
                )
            m.line(
                (pull, 0.921, level + 1.073),
                (pull, 0.921, level + 1.667),
                0.018,
                'dbc59e',
                8,
            )
        for sign in (-1, 1):
            # Subtle joints on the graphite-clad end piers.
            u = 2.805 * sign
            for i in range(1, 7):
                piece(u, -0.009, i * 0.45, 0.832, 0.022, 0.012, '4e4e4a')
                piece(sign * 2.374, 0.555, i * 0.45, 0.024, 1.10, 0.012, '505453')
            piece(u, 0.59, 3.092, 0.838, 1.16, 0.048, '504e45')
            piece(1.15 * sign, 0.547, 3.077, 1.776, 0.263, 0.073, '777672')
            l.box(1.15 * sign, 0.547, level + 3.024, 1.685, 0.203, 0.038, 'ffedcd')
        piece(0, 0.516, 3.125, 4.79, 1.101, 0.032, 'cac3b7')
        # Retain the original stone core. The lower east course is
        # thicker to show a full nosing above the uphill crossfall.
        for lo, hi, top in (
            (-0.073, 1.024, 0.304),
            (-0.433, -0.073, 0.185 if index == 2 else 0.163),
        ):
            for j in range(6):
                u = (j - 2.5) * 0.967
                tread.box(
                    u,
                    (lo + hi) / 2,
                    level + top - 0.036,
                    0.961,
                    hi - lo,
                    0.072,
                    'c6c2bb' if j % 3 else 'b9b8b0',
                )
                tread.box(
                    u, lo - 0.004, level + top - 0.046, 0.957, 0.013, 0.024, '908e86'
                )
                for v in (lo + 0.065, lo + 0.104):
                    tread.box(u, v, level + top + 0.004, 0.951, 0.017, 0.01, '7b7e77')
        for u, count in (
            ((-4.345, 2), (9.87, 1)) if index == 6 else ((5.31, 1), (15.375, 2))
        ):
            for k in range(count):
                outside_unit(m, u, 0.766, level + 0.443 + 0.589 * k)
        trim.extend(basis.place(tread))
        metal.extend(basis.place(m))
        lights.extend(basis.place(l))


def statue(m, deck):
    # OSM 8186079487, projected in the same local frame as the hall.
    x, n = -52.319, -817.4005
    z = max(deck.height(x + u, n + v) for u in (-0.873, 0.873) for v in (-0.798, 0.798))
    for w, d, base, top, tint in (
        (1.849, 1.69, -0.173, 0.104, '856e68'),
        (1.752, 1.592, 0.104, 1.577, 'a4897c'),
        (1.782, 1.622, 1.577, 1.619, 'b19a88'),
        (1.785, 1.63, 1.619, 1.753, '393d3a'),
        (1.81, 1.647, 1.753, 1.798, '555651'),
    ):
        m.box(x, n, z + (base + top) / 2, w, d, top - base, tint)
    # Dark carved stone with a stepped hem and a broad mass at the cuffs.
    dark, shade, mid, edge = '343a36', '424743', '4c504a', '60625a'
    z += 1.798

    def pt(u, v, h):
        return x + u, n + v, z + h

    def form(profile, color, sides=16, fold=0):
        prev = None
        for u, v, h, w, d in profile:
            ring = []
            for k in range(sides):
                t = math.tau * k / sides
                r = 1 + fold * (math.sin(t * 5 + h) + 0.37 * math.cos(t * 7 - h))
                ring.append(pt(u + w * r * math.cos(t), v + d * r * math.sin(t), h))
            if prev:
                for j in range(sides):
                    m.face([prev[j - 1], prev[j], ring[j], ring[j - 1]], color)
            else:
                m.face(ring[::-1], color)
            prev = ring
        m.face(prev, color)

    form(
        [
            (0, 0, 0, 0.64, 0.53),
            (0, 0, 0.076, 0.625, 0.514),
            (0, 0, 0.136, 0.518, 0.418),
        ],
        shade,
        17,
        0.044,
    )
    form(
        [
            (0, 0, 0.098, 0.461, 0.375),
            (0, 0, 0.23, 0.477, 0.351),
            (-0.021, 0.009, 0.573, 0.362, 0.31),
            (0, 0.012, 0.986, 0.34, 0.284),
            (0, 0, 1.26, 0.332, 0.315),
            (0, -0.008, 1.71, 0.427, 0.259),
            (0, -0.03, 1.86, 0.299, 0.215),
            (0, -0.05, 1.972, 0.137, 0.133),
        ],
        shade,
        23,
        0.081,
    )
    for s in (-1, 1):
        form(
            [
                (s * 0.177, -0.257, 0.121, 0.134, 0.229),
                (s * 0.177, -0.247, 0.202, 0.115, 0.223),
                (s * 0.177, -0.201, 0.276, 0.089, 0.114),
            ],
            dark,
            10,
        )
        form(
            [
                (s * 0.312, -0.17, 0.946, 0.095, 0.118),
                (s * 0.31, -0.222, 1.061, 0.15, 0.213),
                (s * 0.303, -0.253, 1.249, 0.199, 0.288),
                (s * 0.264, -0.222, 1.46, 0.233, 0.351),
                (s * 0.32, -0.094, 1.61, 0.144, 0.242),
                (s * 0.33, -0.016, 1.768, 0.107, 0.147),
                (s * 0.3, 0.005, 1.805, 0.038, 0.076),
            ],
            mid,
            17,
            0.077,
        )
        form(
            [
                (s * 0.205, -0.424, 1.206, 0.152, 0.095),
                (s * 0.148, -0.474, 1.357, 0.158, 0.12),
                (s * 0.088, -0.483, 1.544, 0.118, 0.107),
                (s * 0.046, -0.478, 1.611, 0.087, 0.073),
            ],
            shade,
            12,
            0.047,
        )
        m.line(
            pt(s * 0.168, -0.184, 1.926), pt(-s * 0.14, -0.318, 1.547), 0.037, mid, 7
        )
        for k in range(3):
            m.line(
                pt(s * (0.084 + 0.091 * k), -0.263 + 0.049 * k, 0.926),
                pt(s * (0.094 + 0.123 * k), -0.352 + 0.041 * k, 0.198 + 0.03 * k),
                0.023,
                mid,
                6,
            )
    form(
        [
            (0, -0.085, 1.825, 0.112, 0.107),
            (0, -0.089, 1.96, 0.124, 0.131),
            (0, -0.085, 2.091, 0.168, 0.173),
            (0, -0.058, 2.191, 0.164, 0.156),
            (0, -0.04, 2.284, 0.129, 0.139),
            (0, -0.016, 2.312, 0.071, 0.099),
        ],
        mid,
    )
    form(
        [
            (0, -0.3, 1.555, 0.044, 0.04),
            (0, -0.282, 1.733, 0.109, 0.097),
            (0, -0.231, 1.942, 0.139, 0.11),
            (0, -0.19, 2.036, 0.129, 0.067),
        ],
        dark,
        15,
        0.085,
    )
    form(
        [
            (0, -0.256, 2.055, 0.024, 0.035),
            (0, -0.239, 2.115, 0.033, 0.033),
            (0, -0.206, 2.166, 0.017, 0.016),
        ],
        edge,
        7,
    )
    form(
        [
            (0, -0.018, 2.207, 0.178, 0.181),
            (0, 0.007, 2.325, 0.135, 0.157),
            (0, 0.07, 2.382, 0.095, 0.099),
            (0, 0.073, 2.444, 0.065, 0.074),
        ],
        dark,
    )
