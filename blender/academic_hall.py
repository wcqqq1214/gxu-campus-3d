"""Agricultural research campus, south lecture hall. Coordinates in metres.

The 2026 anniversary photograph shows two low doors behind flanking stairs,
a tall rounded curtain wall and a thin disk with exposed radial trusses.
The survey fixes the ground footprint and the paired door axis. Glazing
curvature, heights, stairs and frame spacing are photographic estimates.
"""

import math

from geometry import Mesh
from humanities_facades import finish
from roof_dome import add_roof_dome

CAP = (160.5, 534.8)
RADIUS = 29.3


def curtain(x, y, z, height, steel, glass, shadow, detail):
    """The upper drum is inscribed in the width of the surveyed lower hall."""
    m = Mesh()
    count = 64

    def at(i, h, d=0.0):
        a = math.tau * i / count
        return x + (25.54 + d) * math.sin(a), y - (18.96 + d) * math.cos(a), z + h

    base = 5.86
    top = height - 1.36
    levels = [base + (top - base) * j / 5 for j in range(6)]
    for i in range(count):
        for j, (a, b) in enumerate(zip(levels, levels[1:])):
            m.face([at(i, a), at(i + 1, a), at(i + 1, b), at(i, b)], glass)
            m.line(at(i, a, 0.062), at(i + 1, a, 0.062), 0.083, steel)
            if detail:
                # Flush smoke-grey vision strips behind the horizontal caps.
                m.face(
                    [
                        at(i, a + 0.077, 0.033),
                        at(i + 1, a + 0.077, 0.033),
                        at(i + 1, a + 0.35, 0.033),
                        at(i, a + 0.35, 0.033),
                    ],
                    shadow,
                )
                if not j % 2:
                    m.line(
                        at(i, a + 0.19, 0.033),
                        at(i + 1, a + 0.19, 0.033),
                        0.024,
                        steel,
                        4,
                    )
        m.line(
            at(i, base - 0.04, 0.047),
            at(i, top, 0.047),
            0.083 if i % 4 == 0 else 0.042,
            steel,
            6,
        )
        # Shadow gap inside the upper crown and the ceiling behind the glass.
        m.face([at(i, top), at(i + 1, top), at(i + 1, height), at(i, height)], shadow)
        m.face(
            [at(i, base), at(i, base, -3.6), at(i + 1, base, -3.6), at(i + 1, base)],
            shadow,
        )
        m.line(at(i, base, 0.12), at(i + 1, base, 0.12), 0.133, steel)
        if i % 4 == 0:
            m.line(at(i, top, 0.053), at(i, height - 0.12, 0.053), 0.089, steel)
            if i not in (0, 4, 60):
                m.line(at(i, base, -0.26), at(i, -0.45, -0.26), 0.21, steel)
    return m


def canopy(h, z, C, detail, shade, trim, soffit):
    m = Mesh()
    x, y = CAP
    add_roof_dome(
        m,
        {
            'center': CAP,
            'radius': RADIUS,
            'baseHeight': h,
            'drumHeight': 0.46,
            'rise': 1.68,
        },
        z,
        C['paleRoof'],
        segments=96 if detail else 48,
    )

    def p(i, r, dz):
        angle = math.tau * i / 48
        return (x + r * math.sin(angle), y - r * math.cos(angle), z + h + dz)

    for i in range(48):
        # Two concentric chord rows connected by exposed diagonal rods.
        a, b = i, i + 1
        m.face(
            [
                p(a, RADIUS, -0.042),
                p(a, 12, -0.042),
                p(b, 12, -0.042),
                p(b, RADIUS, -0.042),
            ],
            soffit,
        )
        m.face(
            [
                p(a, RADIUS + 0.084, -0.09),
                p(b, RADIUS + 0.084, -0.09),
                p(b, RADIUS + 0.084, 0.484),
                p(a, RADIUS + 0.084, 0.484),
            ],
            trim,
        )
        for r, d in [(29.02, -0.16), (26.8, -1.15), (23.35, -1.49)]:
            m.line(p(a, r, d), p(b, r, d), 0.108, shade)
        m.line(p(a, 29.02, -0.16), p(a, 26.8, -1.15), 0.095, shade)
        m.line(p(a, 26.8, -1.15), p(a, 18, -0.28), 0.108, shade)
        if detail:
            for t in [a, b]:
                m.line(p(a + 0.5, 26.8, -1.15), p(t, 29.02, -0.16), 0.059, trim)
                m.line(p(a + 0.5, 26.8, -1.15), p(t, 23.35, -0.15), 0.063, shade)
            m.line(p(a, 23.35, -1.49), p(a, 23.35, -0.08), 0.058, trim)
    return m


def stair_pair(x, y, z, C, detail):
    m = Mesh()
    steel = C['metal']
    for sign in (-1, 1):

        def point(u, v, h):
            return x + sign * (3.76 + u), y - 2.75 + v, z + h

        count = 30

        def step(j):
            return j * 0.305 + (1.38 if j >= count // 2 else 0), 0.37 + j * 0.178

        for j in range(count):
            u, a = step(j)
            v, b = step(j + 1)
            m.box(*point((u + v) / 2, 0, b - 0.15), v - u, 2.17, 0.3, C['white'])
            if detail:
                m.box(*point(u + 0.03, 0, b), 0.07, 2.175, 0.017, steel)
        length, high = step(count)
        # Straight flights with a resting platform on either side of the doors.
        for v in (-1.04, 1.04):
            for first, last in ((0, 15), (15, 30)):
                a, h = step(first)
                b, k = step(last)
                if last == 15:
                    b -= 1.38
                m.line(point(a, v, h - 0.16), point(b, v, k - 0.16), 0.155, C['white'])
                m.line(point(a, v, h + 1.11), point(b, v, k + 1.11), 0.042, steel)
                if detail:
                    for j in range(first, last + 1):
                        u, t = step(j)
                        if j == 15 and last == 15:
                            u -= 1.38
                        m.line(point(u, v, t), point(u, v, t + 1.11), 0.024, steel, 5)
            w, h = step(15)
            m.line(point(w - 1.38, v, h + 1.11), point(w, v, h + 1.11), 0.041, steel)
        for j in (0, 14, 29):
            u, h = step(j)
            m.box(*point(u + 0.16, 0, (h - 0.16) / 2), 0.28, 1.73, h + 0.19, C['stone'])
        # Upper landing returns into the side of the cylindrical lobby.
        m.box(*point(length + 1.0, 2.72, high - 0.195), 2.14, 7.62, 0.39, C['white'])
        m.box(*point(length + 1.67, 0, high / 2), 0.46, 0.58, high, C['metal'])
        for dy in (-1.04, 0, 1.05, 2.1, 3.15, 4.2, 5.25):
            m.line(
                point(length + 2, dy, high),
                point(length + 2, dy, high + 1.08),
                0.036,
                steel,
            )
        for a, b in [
            ((length, -1.04), (length + 2, -1.04)),
            ((length + 2, -1.04), (length + 2, 5.25)),
        ]:
            m.line(point(*a, high + 1.08), point(*b, high + 1.08), 0.045, steel)
    return m


def hall(building, datum, C, detail, front):
    from college_facades import attach, wall_frame

    body, doors = Mesh(), Mesh()
    h = building['form']['height']
    x, y = building['form']['entrances'][0]['center']
    ring = building['polygons'][0][0]
    glass = finish(C, 'agriFoyerGlass', (0.112, 0.183, 0.236), 0.23, 0.33)
    steel = finish(C, 'agriMullion', (0.178, 0.221, 0.235), 0.53, 0.38)
    dark = finish(C, 'agriCharcoal', (0.051, 0.066, 0.081), 0.66, 0.18)
    soffit = finish(C, 'agriSoffit', (0.027, 0.039, 0.056), 0.77)
    for i in range(len(ring) - 1):
        axis = wall_frame(ring, i)
        wall = Mesh()
        w = axis[3]
        if i == 8:
            front(wall, w, 5.9, C, detail)
            for s in (-1, 1):
                u = 1.65 * s
                for d in (-0.811, 0.811):
                    wall.box(u + d, -0.145, 1.387, 0.07, 0.132, 2.23, steel)
                wall.box(u, -0.145, 2.466, 1.7, 0.132, 0.076, steel)
                for v in (-0.079, 0.079):
                    wall.box(u + v, -0.172, 1.292, 0.032, 0.049, 0.52, steel)
            attach(doors, wall, axis, datum)
        else:
            wall.box(
                0, -0.038, 2.827, w, 0.102, 6.21, C['white'] if i in (7, 9) else glass
            )
            if i not in (7, 9):
                for j in range(round(w / 2.25)):
                    wall.box(
                        -w * 0.5 + j * w / round(w / 2.25),
                        -0.116,
                        2.827,
                        0.073,
                        0.103,
                        6.21,
                        steel,
                    )
            attach(body, wall, axis, datum)
    # The original threshold, skirt and mapped lower corners remain in place.
    body.box(x, y + 0.043, -0.189 + datum, 10.03, 0.15, 0.922, C['stone'])
    m = Mesh()
    m.add_part('01_报告厅首层', body)
    m.add_part('02_南面双门', doors)
    m.add_part('03_双向阶梯', stair_pair(x, y, datum, C, detail))
    m.add_part('04_弧形幕墙', curtain(x, y + 16, datum, h, steel, glass, dark, detail))
    m.add_part('05_圆形挑檐与桁架', canopy(h, datum, C, detail, dark, steel, soffit))
    return m
