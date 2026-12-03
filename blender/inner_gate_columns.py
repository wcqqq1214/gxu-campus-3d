"""Build the two tall piers at the south entrance of Yucai Plaza.

Reference images use original pixels, x increasing to the right. In the 1269×950
2022 university photograph (https://fls.gxu.edu.cn/info/1205/4151.htm), the two
front fascia spans are x=400..494 and 776..870. The separation of their face
midpoints is 376 px, corresponding to the 8.68 m mapped inner-pier spacing.
The front shaft spans at y=514/520 are 418..477 and 789..851. These measurements
support 2.18 m coping and 1.40 m shaft widths, with roughly ±2 px edge uncertainty.

Baidu S03 (2014-05-13, panorama 050072000014051308461762267) shows the stepped
neck, two tiers of leaf relief, square fascia and central boss. The side returns
give a depth estimate; carving on hidden faces is simplified by repetition.
S02 (050072000014051308462439567) and S01 (050072000014051308503045167)
supply the frontal and oblique check views. The height and plinth come from
the existing memorial-column branch. No imagery or textures are embedded.
"""

from math import cos, pi, sin, tau

from geometry import Mesh


def inner_column(b, z, colors, detail):
    m = Mesh()
    cx, cy = b['center']
    x0, y0, x1, y1 = b['bounds']
    w, d = x1 - x0, y1 - y0
    h = b['height']
    stone, trim = colors['gateStone'], colors['gateTrim']

    # The two photographed front cornices and shafts are on the same column row.
    # Their widths are approximately 94/376 and 61/373 of the 8.68 m inner span.
    eave = 2.18
    shaft = 1.40
    top = h + 0.43
    m.box(cx, cy, z + 0.25, w + 0.35, d + 0.35, 0.5, trim)
    m.box(cx, cy, z + h * 0.1, w, d, 0.22, trim)

    def point(u, outward, height, side):
        x, y = ((u, -outward), (outward, u), (-u, outward), (-outward, -u))[side]
        return cx + x, cy + y, z + height

    def course(levels, mat):
        # Small clipped corners leave a continuous return on the square coping.
        rings = []
        for height, width in levels:
            r = width / 2
            a = r - min(0.026, width / 15)
            rings.append(
                [
                    (cx + x, cy + y, z + height)
                    for x, y in [
                        (-a, -r),
                        (a, -r),
                        (r, -a),
                        (r, a),
                        (a, r),
                        (-a, r),
                        (-r, a),
                        (-r, -a),
                    ]
                ]
            )
        m.face(rings[0][::-1], mat)
        for lo, hi in zip(rings, rings[1:]):
            for i in range(8):
                j = (i + 1) % 8
                m.face([lo[i], lo[j], hi[j], hi[i]], mat)
        m.face(rings[-1], mat)

    # Preserve the original lower stonework under the flower pots.
    bottom = h * 0.1 + 0.11
    neck = h * 0.755
    if detail:
        # The channels are recessed into each face; their lips stay within the shaft.
        for side in range(4):
            radius = shaft / 2
            profile = [(-radius, radius)]
            for i in range(9):
                u = (i - 4) * shaft * 0.096
                profile += [
                    (u - 0.023, radius),
                    (u - 0.012, radius - 0.013),
                    (u + 0.012, radius - 0.013),
                    (u + 0.023, radius),
                ]
            profile.append((radius, radius))
            for (a, r), (b1, s) in zip(profile, profile[1:]):
                m.face(
                    [
                        point(a, r, bottom, side),
                        point(b1, s, bottom, side),
                        point(b1, s, neck, side),
                        point(a, r, neck, side),
                    ],
                    stone,
                )
    else:
        m.box(cx, cy, z + (neck + bottom) / 2, shaft, shaft, neck - bottom, stone)
    course(
        [
            (neck - 0.02, shaft),
            (neck + 0.025, 1.46),
            (neck + 0.083, 1.46),
            (neck + 0.136, 1.57),
            (neck + 0.196, 1.57),
        ],
        trim,
    )
    # Flared bell, shadow line below the abacus, and a continuous square fascia.
    course(
        [
            (neck + 0.196, 1.44),
            (neck + 0.42, 1.49),
            (top - 0.68, 1.76),
            (top - 0.58, 1.94),
        ],
        stone,
    )
    course(
        [
            (top - 0.59, 1.90),
            (top - 0.53, 1.99),
            (top - 0.46, 2.02),
            (top - 0.405, eave),
            (top - 0.305, eave),
        ],
        trim,
    )

    def leaf(side, u, base, height, width, radius, flare):
        # A continuous folded blade, with a projecting central rib and scalloped edges.
        sections = []
        for t, breadth in [
            (0, 0.12),
            (0.18, 0.44),
            (0.32, 0.37),
            (0.46, 0.78),
            (0.55, 0.59),
            (0.70, 1),
            (0.78, 0.79),
            (0.87, 0.88),
            (1, 0.10),
        ]:
            r = radius + flare * t
            protrusion = 0.035 + 0.105 * sin(pi * t / 2)
            sections.append(
                [
                    point(
                        u + s * width * breadth,
                        r + k * protrusion,
                        base + t * height,
                        side,
                    )
                    for s, k in [(-1, 0), (-0.47, 0.48), (0, 1), (0.47, 0.48), (1, 0)]
                ]
            )
        for low, high in zip(sections, sections[1:]):
            for i in range(4):
                m.face([low[i], low[i + 1], high[i + 1], high[i]], trim)
        # Close the tip where it curls out from the bell.
        m.face(
            sections[-1] + [point(u, radius + flare - 0.035, base + height, side)], trim
        )

    if detail:
        for side in range(4):
            for u in (-0.58, 0, 0.58):
                leaf(side, u, neck + 0.28, 0.71, 0.255, 0.725, 0.18)
            for u in (-0.31, 0.31):
                leaf(side, u, neck + 0.205, 0.42, 0.22, 0.719, 0.118)
    course([(top - 0.305, eave), (top - 0.14, 0.51)], stone)
    # Small centred, lobed stone finial replaces the long ridge. Same finished height.
    count = 24 if detail else 12
    rings = []
    for height, radius in [
        (top - 0.145, 0.241),
        (top - 0.112, 0.230),
        (top - 0.065, 0.192),
        (top - 0.022, 0.108),
    ]:
        rings.append(
            [
                (
                    cx + radius * (1 + 0.065 * cos(6 * a)) * cos(a),
                    cy + radius * (1 + 0.065 * cos(6 * a)) * sin(a),
                    z + height,
                )
                for a in (tau * i / count for i in range(count))
            ]
        )
    for i in range(count):
        j = (i + 1) % count
        for lo, hi in zip(rings, rings[1:]):
            m.face([lo[i], lo[j], hi[j], hi[i]], stone)
        m.face([rings[-1][i], rings[-1][j], (cx, cy, z + top)], stone)
    return m
