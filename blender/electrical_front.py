"""Street-facing pieces for the electrical college, preserving the two old sills."""

import math

from court_garden import planter
from electrical_college import AXES
from geometry import Mesh


def face(panes, x, n, h, w, height, tint):
    panes.face(
        [
            (x + u * w, n, h + v * height)
            for u, v in [(-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5)]
        ],
        tint,
    )


def lantern(m, lights, silk, x, n, z):
    m.cylinder(x, n, z + 3.258, 0.022, 0.265, '72654e', 6)
    silk.ellipsoid(x, n, z + 2.878, 0.321, 0.321, 0.259, 'a72118', 16, 7)
    for i in range(10):
        a = i * math.tau / 10
        pts = [
            (
                x + 0.327 * math.cos(a) * math.cos(t),
                n + 0.327 * math.sin(a) * math.cos(t),
                z + 2.878 + 0.263 * math.sin(t),
            )
            for t in (-1.162, -0.57, 0, 0.57, 1.162)
        ]
        for p, q in zip(pts, pts[1:]):
            m.line(p, q, 0.008, 'd1562a', 4)
    for h in (2.643, 3.12):
        m.cylinder(x, n, z + h, 0.151, 0.065, 'd49843', 10)
        lights.cylinder(x, n, z + h, 0.157, 0.031, 'ec973c', 10)
    m.cylinder(x, n, z + 2.516, 0.017, 0.227, '883318', 6)
    m.cylinder(x, n, z + 2.347, 0.047, 0.231, 'bc3221', 9, 0.016)


def entrances(m, glass, lights, silk, z):
    for x, east in ((-361.4, False), (-314.35, True)):
        sill = z + (0 if east else 0.29)
        # One glass face behind the four existing rails so the transoms,
        # both leaves and their sidelights respond to the same sky.
        face(glass, x, -824.841, sill + 1.265, 4.067, 2.502, '3b5a64')
        for h in (0.073, 2.474):
            m.box(x, -824.858, sill + h, 4.106, 0.071, 0.106, '766f5f')
        for dx in (-1.52, -0.5, 0.5, 1.52):
            m.box(x + dx, -824.896, sill + 0.112, 0.923, 0.029, 0.021, 'c4bca1')
        for sign in (-1, 1):
            m.box(
                x + sign * 2.149, -824.734, sill + 1.364, 0.187, 0.068, 2.614, '674432'
            )
            for h in (0.302, 1.85):
                m.box(
                    x + sign * 0.934, -824.891, sill + h, 0.086, 0.077, 0.157, '938678'
                )
            lantern(m, lights, silk, x + sign * 2.832, -826.133, z)
            for i in range(2):
                u = x + sign * (0.869 + i * 1.975)
                m.cylinder(u, -825.625, z + 3.369, 0.119, 0.041, '665741', 12)
                lights.cylinder(u, -825.625, z + 3.341, 0.097, 0.019, 'fff0d4', 12)
        for dx in (-1.309, 0, 1.309):
            m.box(x + dx, -825.478, z + 3.368, 0.021, 2.307, 0.031, 'a39780')
        # A brushed aluminium rail picks up the undersides of the free
        # letters against the dark stair glass.
        if not east:
            m.box(x + 0.128, -826.754, z + 4.682, 6.52, 0.152, 0.072, '858377')
            for j in range(6):
                m.box(
                    x + (j - 2.5) * 1.014,
                    -826.764,
                    z + 4.942,
                    0.055,
                    0.078,
                    0.48,
                    '6e726a',
                )
        # Dark stair landings above the projecting rain cover. The first
        # row uses the base file's own residenceGlass.
        for k in range(2, 10):
            face(glass, x, -824.559, z + 3.3 * k + 2.12, 6.674, 1.767, '537079')


def units(m, glass, z):
    # Retain the original casings and add the coils, clips and drains
    # in the interstices between the original twelve barred windows.
    for i in (1, 2, 3, 6, 8, 9):
        x = (AXES[i - 1] + AXES[i]) / 2
        h = z + 2.13
        for dx in (-0.312, 0.312):
            m.box(x + dx, -824.479, h - 0.32, 0.057, 0.619, 0.086, '726c5f')
            m.box(x + dx, -824.237, h - 0.45, 0.068, 0.099, 0.443, '736d60')
            m.line(
                (x + dx, -824.265, h - 0.605),
                (x + dx, -824.736, h - 0.328),
                0.026,
                '807c72',
                5,
            )
        # The grille is in front of the retained circular fan insert.
        for radius in (0.078, 0.121, 0.17, 0.209):
            ring = [
                (
                    x - 0.1 + radius * math.cos(j * math.tau / 16),
                    -824.824,
                    h + radius * math.sin(j * math.tau / 16),
                )
                for j in range(16)
            ]
            for a, b in zip(ring, ring[1:] + ring[:1]):
                m.line(a, b, 0.008, 'a8a99e', 4)
        m.line((x - 0.1, -824.783, h), (x - 0.1, -824.84, h), 0.049, '949485', 10)
        for j in range(6):
            m.box(
                x + 0.269,
                -824.775,
                h + (j - 2.5) * 0.056,
                0.149,
                0.025,
                0.021,
                '929487',
            )
        p = [
            (x + 0.395, -824.618, h - 0.117),
            (x + 0.54, -824.614, h - 0.148),
            (x + 0.598, -824.574, h - 0.292),
            (x + 0.598, -824.544, z + 0.127),
        ]
        for a, b in zip(p, p[1:]):
            m.line(a, b, 0.028, 'd2cbb5', 6)
        for dh in (0.779, 1.591):
            m.box(x + 0.598, -824.38, z + dh, 0.087, 0.429, 0.038, '938e7f')

    # The inboard aluminium rails are visible above the metal screens,
    # especially in the shallow view along the south service lane.
    for j in range(9):
        for i, x in enumerate(AXES):
            h = z + 3.3 * j + (2.13 if j else 1.88)
            if (i, j) not in ((1, 2), (5, 1), (6, 1), (10, 1), (11, 1), (2, 5)):
                tone = ('5f7479', '506774', '55717c', '516773', '476373')[
                    (i + j * 7 + i * j) % 5
                ]
                face(glass, x, -824.541, h, 1.564, 1.814, tone)
            if j:
                for dx in (-0.786, 0.786):
                    m.box(x + dx, -824.54, h, 0.043, 0.089, 1.816, 'adae9f')
                m.box(x, -824.604, h - 0.926, 1.746, 0.29, 0.068, 'cac8b9')


def gallery(m, lights, z):
    from entry_hardware import Span

    # The dark red display over the south-east porch sits behind smoked
    # panels. Keep the source's red backing, without inventing a message.
    x = (-309.90 - 318.70) / 2
    m.box(x, -827.049, z + 4.02, 8.114, 0.042, 0.789, '3f171c')
    for j in range(10):
        m.box(x + (j - 4.5) * 0.81, -827.074, z + 4.02, 0.797, 0.016, 0.736, '69262a')
    for j in range(11):
        m.box(x, -827.085, z + 4.02 + (j - 5) * 0.064, 8.081, 0.012, 0.023, '411c22')

    # Timber-framed ends to the glazed bays. Both faces open to the
    # pavement. Keep the original striped folding cover on the east.
    for wall, sign in ((-306.42, 1), (-369.32, -1)):
        face = wall + sign * 0.775
        ends = ((face, -813.5 - sign * 4.9), (face, -813.5 + sign * 4.9))
        run = Span(m, *ends)
        lamp = Span(lights, *ends)
        base = z + (0.192 if sign == 1 else 0.028)
        for j in range(5):
            u = (j - 2) * 1.94
            for p in (-0.931, 0, 0.931):
                run.box(u + p, 0.022, z + 1.251, 0.062, 0.079, 2.388, '65554a')
            run.box(u, 0.051, base + 0.096, 1.92, 0.092, 0.193, '5b5047')
            run.box(u, 0.055, z + 2.214, 1.928, 0.098, 0.074, '8d7863')
            if j in (1, 3):
                for dx in (-0.126, 0.126):
                    run.pull(u + dx, 0.043, z + 1.215, length=0.564, finish='dcceb1')
                run.box(u, 0.057, z + 1.694, 0.287, 0.051, 0.149, '9c4031')
            else:
                run.box(u, 0.051, base + 0.78, 1.879, 0.057, 0.056, '86725a')
                run.box(u + 0.41, 0.074, base + 1.356, 0.412, 0.014, 0.54, 'd0c5ae')
                run.box(u + 0.41, 0.085, base + 1.529, 0.37, 0.013, 0.074, '6d8587')
                for line in range(4):
                    run.box(
                        u + 0.404,
                        0.086,
                        base + 1.397 - line * 0.069,
                        0.284,
                        0.012,
                        0.022,
                        '918e81',
                    )
        for u in (-4.139, 0, 4.139):
            if sign == 1:
                m.line(
                    run.xyz(u, 0.02, z + 2.046),
                    run.xyz(u, 1.749, z + 2.564),
                    0.031,
                    '756554',
                    6,
                )
                m.line(
                    run.xyz(u, 0.02, z + 2.784),
                    run.xyz(u, 1.749, z + 2.564),
                    0.029,
                    '756554',
                    6,
                )
            h = z + (2.685 if sign == 1 else 2.404)
            run.box(u, 0.582, h + 0.048, 0.678, 0.182, 0.155, 'b8ae98')
            lamp.box(u, 0.582, h - 0.038, 0.536, 0.129, 0.032, 'ffe6af')


def fixtures(z, trim, plants, deck):
    m, glass, lights = Mesh(), Mesh(), Mesh()
    silk = Mesh()
    entrances(m, glass, lights, silk, z)
    gallery(m, lights, z)
    yield 'electric-lanterns', '门厅灯笼罩', silk, 'buildings', {}
    units(m, glass, z)
    for x in (-366.73, -356.348, -318.892, -309.608):
        n = -825.376
        h = z - 0.012 if x < -355 else deck.height(x, n)
        planter(trim, plants, x, n, h, 1.04, lime=True)
    for x in (-371.258, -372.293):
        n = -840.316
        h = deck.height(x, n)
        trim.cylinder(x, n, h + 0.073, 0.189, 0.161, '938977', 12, 0.146)
        trim.ellipsoid(x, n, h + 0.254, 0.167, 0.167, 0.159, 'aaa694', 12, 5)
    yield 'electric-entry', '雨篷、门厅、窗台与机架', m, 'buildings', {}
    yield 'electric/glass', '南廊与两端梯厅玻璃', glass, 'buildings', {}
    yield 'electric-lights', '门前灯笼与顶灯', lights, 'buildings', {}
