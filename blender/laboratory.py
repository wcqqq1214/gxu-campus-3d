"""GXU comprehensive laboratory, relation/11970474. Local dimensions in metres.

South gallery 18800, GXU electrical 1501, FLS 4151, BV18T411X7PP 00:08,
00:58, 01:30. North and ends from 2019 panoramas 0900720012190305
(1332040679B, 1017016419B, 1334010599B). Roof plan from 2025 imagery.
The two stair heights follow campus grading, not surveyed dimensions.
"""

from math import ceil

from geometry import Mesh, material

FINISHES = {
    'shell': (0.72, 0.605, 0.54),
    'ashlar': (0.4, 0.326, 0.258),
    'trim': (0.87, 0.832, 0.738),
    'soffit': (0.51, 0.49, 0.455),
    'glass': (0.079, 0.119, 0.15),
    'sky': (0.17, 0.24, 0.296),
    'frame': (0.44, 0.45, 0.435),
    'shadow': (0.037, 0.046, 0.055),
    'granite': (0.365, 0.373, 0.375),
    'roof': (0.247, 0.232, 0.207),
}
SIDES = (-1, 1)


# Both the building and the separately streamed furnishings use this datum.
PLATFORM = 1.8
OPENING = 12.85
DECK = 21.35
PILLARS = (15.76, 23.64, 31.52, 39.4)
NORTH_RISERS = 21
NORTH_TREAD = 0.39


def gallery_lines(depth):
    eave = depth * 0.35 + 3.1
    return eave, eave + 1.6


def laboratory(l, b, z, C, detail=True):
    xmin, ymin, xmax, ymax = l['bounds']
    x, y = (xmin + xmax) / 2, (ymin + ymax) / 2
    w, d = xmax - xmin, ymax - ymin
    for name, rgb in FINISHES.items():
        key = 'laboratory_' + name
        if key not in C:
            C[key] = material(key, rgb, 0.29 if name in ('glass', 'sky') else 0.78)
    wall, stone, trim, shade, glass, sky, frame, dark, granite, roof = (
        C['laboratory_' + name] for name in FINISHES
    )
    m = Mesh()
    floor = PLATFORM
    eave, stair = gallery_lines(d)
    half = w * 0.145
    end = w / 2
    opening = OPENING
    deck = DECK

    def group(name):
        first = m.parts[-1][2] if m.parts else 0
        m.parts.append((name, first, len(m.v)))

    def block(u, v, width, depth, lo, hi, mat=wall):
        m.box(u, v, (lo + hi) / 2, width, depth, hi - lo, mat)

    def facade(
        s,
        plane,
        low,
        high,
        left,
        right,
        axes,
        rows,
        width=2.26,
        height=2.28,
        *,
        transverse=False,
        bars=False,
        finish=wall,
    ):
        """Clad a backing wall, folding each opening back to its sash."""
        recess = 0.25
        flip = (s > 0) != transverse

        def point(u, t, h):
            a = s * (plane + t)
            return (a, u, h) if transverse else (u, a, h)

        def panel(a, b, bottom, top, t, color):
            p = [
                point(u, t, h)
                for u, h in ((a, bottom), (b, bottom), (b, top), (a, top))
            ]
            m.face(p[::-1] if flip else p, color)

        def reveal(a, b, bottom, top):
            corners = [(a, bottom), (b, bottom), (b, top), (a, top)]
            for i, (u, h) in enumerate(corners):
                v, k = corners[(i + 1) % 4]
                p = [
                    point(u, 0, h),
                    point(v, 0, k),
                    point(v, -recess, k),
                    point(u, -recess, h),
                ]
                m.face(p[::-1] if flip else p, dark if i == 2 else shade)

        sill = low
        for row, center in enumerate(rows):
            bottom, top = center - height / 2, center + height / 2
            panel(left, right, sill, bottom, 0, finish)
            cursor = left
            for i, axis in enumerate(axes):
                a, b = axis - width / 2, axis + width / 2
                panel(cursor, a, bottom, top, 0, finish)
                reveal(a, b, bottom, top)
                pane = sky if (i * 7 + row * 3) % 11 in (0, 4, 8) else glass
                panel(a, b, bottom, top, -recess, pane)
                if detail:
                    r = -recess + 0.037
                    transom = top - height * 0.24
                    for u in (a + 0.039, b - 0.039):
                        panel(u - 0.038, u + 0.038, bottom, top, r, frame)
                    for t in (bottom + 0.041, transom, top - 0.041):
                        panel(a, b, t - 0.04, t + 0.04, r + 0.012, frame)
                    for shift in (-0.21, 0.21) if width > 2 else (0,):
                        mid = axis + shift * width
                        panel(mid - 0.033, mid + 0.033, bottom, top, r, frame)
                    if bars and row == 0:
                        for j in range(1, 10):
                            u = a + j * width / 10
                            panel(u - 0.018, u + 0.018, bottom, top, -0.06, frame)
                        panel(a, b, center - 0.032, center + 0.032, -0.048, frame)
                cursor = b
            panel(cursor, right, bottom, top, 0, finish)
            sill = top
        panel(left, right, sill, high, 0, finish)

    def tier(u, span, depth, low, high, axes, rows, **kwargs):
        a, b = u - span / 2, u + span / 2
        block(u, 0, span, 2 * depth - 0.6, low, high)
        for s in SIDES:
            facade(s, depth, low, high, a, b, axes, rows, **kwargs)
            for edge in (a, b):
                pts = [
                    (edge, s * v, h)
                    for v, h in (
                        (depth - 0.3, low),
                        (depth, low),
                        (depth, high),
                        (depth - 0.3, high),
                    )
                ]
                m.face(pts if (edge == b) == (s > 0) else pts[::-1], wall)

    def cornice(u, span, depth, h, spread, rise, fascia=0.4):
        # Outward splay, a narrow drip shadow and a light fascia.
        def ring(a, b, t):
            return [
                (u + i * a, j * b, t) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ]

        small = ring(span / 2, depth / 2, h)
        m.face(small[::-1], shade)
        wide = ring(span / 2 + spread, depth / 2 + spread, h + rise)
        for i in range(4):
            j = (i + 1) % 4
            m.face([small[i], small[j], wide[j], wide[i]], shade)
        block(
            u, 0, span + 2 * spread, depth + 2 * spread, h + rise, h + rise + 0.13, roof
        )
        block(
            u,
            0,
            span + 2 * spread + 0.16,
            depth + 2 * spread + 0.16,
            h + rise + 0.13,
            h + rise + 0.13 + fascia,
            trim,
        )

    def ribbon(u, span, depth, lo, hi, bays):
        block(u, 0, span, depth, lo, hi, glass)
        for s in SIDES:
            for i in range(bays + 1):
                block(
                    u + span * (i / bays - 0.5), s * depth / 2, 0.11, 0.2, lo, hi, frame
                )
            if detail:
                block(u, s * depth / 2, span, 0.15, hi - 0.53, hi - 0.46, frame)

    # Paired five-storey legs. The opening remains clear through both porticos.
    for s in SIDES:
        tier(
            s * (opening + 40) / 2,
            40 - opening,
            18.95,
            floor,
            deck,
            sorted(s * (14.74 + 3.87 * i) for i in range(7)),
            [3.74 + 3.86 * i for i in range(5)],
            bars=True,
        )
        for j in SIDES:
            for i in range(1, 7):
                block(s * (12.805 + i * 3.87), j * 19, 0.56, 0.25, floor, deck)
        # Opposite dark display boards, inner doors and narrow return windows.
        for j in SIDES:
            block(s * (opening - 0.09), j * 10.65, 0.22, 8.2, 3.32, 6.82, frame)
            block(s * (opening - 0.22), j * 10.65, 0.09, 7.96, 3.46, 6.68, dark)
            for k in range(4):
                zz = 7.65 + k * 3.65
                block(
                    s * (opening - 0.03),
                    j * 4.1,
                    0.1,
                    1.02,
                    zz - 0.87,
                    zz + 0.87,
                    glass,
                )
        block(s * (opening - 0.03), 0, 0.14, 5.7, floor, 5.43, glass)
        for i in range(-3, 4):
            block(s * (opening - 0.12), i * 0.92, 0.13, 0.085, floor, 5.43, frame)
        block(s * (opening - 0.12), 0, 0.16, 5.7, 4.67, 4.78, frame)
    block(0, 0, 80.1, 37.98, deck, 22.12, shade)
    group('穿楼门厅与五层柱后立面')

    for s in SIDES:
        # Lower outer wings: four punched rows, then a recessed loggia.
        wing = s * 47.5
        axes = sorted(s * (41.88 + 3.75 * i) for i in range(4))
        tier(
            wing,
            15,
            19.22,
            floor,
            17.53,
            axes,
            [3.74 + 3.86 * i for i in range(4)],
            bars=True,
        )
        tier(wing, 15, 17.54, 17.53, 21.38, axes, [19.37])
        # The fifth bay extends past the shoulder onto the first setback.
        gallery = s * 49.5
        for j in SIDES:
            block(gallery, j * 19.84, 19.0, 4.7, 17.3, 17.58, trim)
            block(gallery, j * 19.92, 19.0, 4.86, 21.38, 22.08, trim)
            block(s * 56.99, j * 15.31, 3.98, 4.38, 17.33, 17.58, trim)
            block(s * 56.99, j * 15.3, 3.98, 4.4, 21.38, 22.08, trim)
            for i in range(6):
                u = s * (40.45 + 3.62 * i)
                block(u, j * 21.34, 0.68, 0.92, 17.58, 21.38)
                block(u, j * 21.34, 1.02, 1.15, 17.58, 18.18, trim)
                block(u, j * 21.34, 0.95, 1.06, 21.03, 21.38, trim)
            block(gallery, j * 21.36, 18.3, 0.15, 18.35, 18.46, frame)
            if detail:
                for i in range(56):
                    block(
                        gallery - 9.075 + i * 0.33,
                        j * 21.36,
                        0.04,
                        0.05,
                        17.58,
                        18.35,
                        frame,
                    )
        block(wing, 0, 15, 34.98, 21.38, 22.12)
        # Deep two-storey opening and a strip of glass below the shoulder roof.
        block(wing, 0, 15, 34.8, 22.12, 29.9)
        for j in SIDES:
            for side in SIDES:
                block(wing + side * 5.66, j * 18.21, 3.68, 1.65, 22.12, 29.9)
            block(wing, j * 17.45, 7.64, 0.22, 22.12, 28.75, glass)
            for i in range(-4, 5):
                block(wing + i * 0.93, j * 17.62, 0.1, 0.18, 22.12, 28.75, frame)
            block(wing, j * 18.16, 7.64, 1.8, 24.83, 25.44, trim)
            block(wing, j * 18.16, 7.64, 1.8, 28.75, 29.9)
        ribbon(wing, 14.93, 37.8, 29.9, 32.2, 10)
        cornice(wing, 15, 38, 32.2, 1.12, 1.17)
        # Two successive plan setbacks at each gable.
        tier(
            s * 58.35,
            6.7,
            13.12,
            1.8,
            29.85,
            sorted((s * 56.78, s * 60.1)),
            [3.77 + 3.94 * i for i in range(7)],
            width=1.94,
        )
        tier(
            s * (61.7 + end) / 2,
            end - 61.7,
            10.32,
            1.8,
            29.85,
            sorted((s * 63.86, s * 67.75)),
            [3.77 + 3.94 * i for i in range(7)],
        )
        block(s * 63.24, 0, 15.97, 21.75, 29.85, 30.35, trim)
        block(s * 58.3, 0, 7.81, 27.2, 29.85, 30.3, trim)
        group(('东' if s > 0 else '西') + '翼退台与凹廊')

    # Three fields of six axial bays. Taller jambs frame all three rows.
    axes = [c + (i - 2.5) * 3.9 for c in (-27.1, 0, 27.1) for i in range(6)]
    tier(0, 80, 20.64, 22.12, 32.2, axes, [23.81, 27.23, 30.65], height=1.97)
    for j in SIDES:
        for c in (-27.1, 0, 27.1):
            for i in range(-3, 4):
                u = c + i * 3.9
                block(u, j * 20.8, 0.82, 0.5, 22.12, 32.2)
                block(u, j * 20.91, 1.26, 0.56, 31.6, 32.2, trim)
        block(0, j * 21.28, 81.35, 3.76, 21.48, 22.21, trim)
    cornice(0, 80.1, 41.35, 32.2, 1.24, 1.37)
    group('上跨连廊三组六开间')

    upper = [
        c + (i - (n - 1) / 2) * 3.96
        for c, n in ((-26, 5), (0, 6), (26, 5))
        for i in range(n)
    ]
    tier(0, 79.5, 13.15, 34.1, 38.04, upper, [35.89], width=2.87, height=2.66)
    for j in SIDES:
        for u in upper:
            for s in SIDES:
                block(u + s * 1.65, j * 13.34, 0.35, 0.5, 34.1, 37.25, trim)
            block(u, j * 13.35, 3.7, 0.66, 37.22, 37.65, trim)
        block(0, j * 13.25, 78.6, 0.4, 37.65, 38.04, trim)
    ribbon(0, 79.6, 24.2, 38.04, 39.96, 41)
    cornice(0, 79.75, 24.4, 39.96, 2.28, 1.68, 1.29)
    top = 43.06
    slab = top + 0.16
    block(0, 0, 84, 28.7, top, slab, roof)
    for s in SIDES:
        block(0, s * 14.23, 84, 0.3, slab, slab + 0.26, trim)
        block(s * 41.85, 0, 0.3, 28.16, slab, slab + 0.26, trim)
        block(s * 17.9, 4.6, 9.6, 7.1, slab, slab + 0.32, shade)
        block(s * 17.9, 4.6, 6.1, 5.2, slab + 0.32, slab + 1.5)
        block(s * 17.9, 4.6, 6.5, 5.65, slab + 1.5, slab + 1.73, trim)
        for k in range(4):
            block(
                s * 17.9,
                2.0,
                4.12,
                0.13,
                slab + 0.58 + k * 0.17,
                slab + 0.67 + k * 0.17,
                roof,
            )
    block(0, 4.6, 24.8, 6.58, slab, slab + 0.38, shade)
    for i in range(4):
        u = (i - 1.5) * 3.65
        m.cylinder(u, 4.6, slab + 0.92, 1.54, 1.08, trim, 16)
        m.cylinder(u, 4.6, slab + 1.5, 1.32, 0.08, dark, 16)
    if detail:
        for i in range(-7, 8):
            block(i * 5.2, -6.43, 0.056, 14.8, slab, slab + 0.048, shade)
        for v in (-10, -5, 0, 9.6):
            block(0, v, 82.4, 0.07, slab, slab + 0.065, shade)
    group('顶层窗套、折檐与屋面机组')

    for j in SIDES:
        v = j * eave
        block(0, v, 81.1, 2.14, 20.12, 20.6, trim)
        block(0, v, 82.14, 2.68, 21.3, 21.48, shade)
        for i in range(-5, 6):
            block(i * 7.88, v, 0.82, 1.96, 20.6, 21.3, wall)
        for s in SIDES:
            for offset in PILLARS:
                u = s * offset
                n = 28 if detail else 12
                for lo, hi, r, r2, mat in (
                    (floor, 2.08, 1.03, 1.01, shade),
                    (2.08, 3.1, 0.94, 0.94, wall),
                    (3.1, 3.3, 1.01, 0.98, trim),
                    (3.3, 19.13, 0.84, 0.73, wall),
                    (19.13, 19.3, 0.84, 0.85, trim),
                    (19.3, 19.77, 0.75, 0.98, wall),
                    (19.77, 19.98, 1.05, 1.05, trim),
                ):
                    m.cylinder(u, v, (lo + hi) / 2, r, hi - lo, mat, n, topr=r2)
                block(u, v, 2.14, 2.14, 19.98, 20.12, wall)
                block(u, j * 20.55, 0.86, 3.78, 20.28, 21.35, shade)
        group(('北' if j > 0 else '南') + '八柱廊与透空双梁')

    block(0, 0, 110, 38.5, -1.9, 1.52, stone)
    block(0, 0, 110, 38.5, 1.52, floor, granite)
    for s in SIDES:
        block(s * 58.35, 0, 6.7, 26.24, -1.15, floor, stone)
        block(s * (61.7 + end) / 2, 0, end - 61.7, 20.64, -1.15, floor, stone)
    for j in SIDES:
        block(0, j * (19.25 + stair) / 2, 83.7, stair - 19.25, -1.9, 1.52, stone)
        block(0, j * (19.25 + stair) / 2, 83.82, stair - 19.25, 1.52, floor, granite)
    # The stair inlay is owned by yucai-plaza. Keep the exact tread positions.
    for start, count, run, lo, hi in (
        (stair + 9, 4, 3.2, 0, 0.6),
        (stair + 4.8, 8, 4.8, 0.6, 1.8),
    ):
        tread = run / count
        for i in range(count):
            block(
                0,
                -start + (i + 0.5) * tread,
                2 * half,
                tread,
                -1.08,
                lo + (hi - lo) * (i + 1) / count,
                granite,
            )
    block(0, -stair - 5.3, 2 * half, 1, -1.08, 0.6, granite)
    for i in range(NORTH_RISERS):
        block(
            0,
            stair + (i + 0.5) * NORTH_TREAD,
            2 * half,
            NORTH_TREAD,
            -1.96,
            floor - 0.158 * i,
            granite,
        )
    group('基座与贯通平台、南北踏步')

    def slope(a, b, width, lo, hi, mat):
        u, v, h = a
        r, t, k = b
        start = len(m.v)
        block(
            (u + r) / 2,
            (v + t) / 2,
            abs(r - u) or width,
            abs(t - v) or width,
            lo,
            hi,
            mat,
        )
        for i in range(start, len(m.v)):
            xx, yy, zz = m.v[i]
            f = (xx - u) / (r - u) if r != u else (yy - v) / (t - v)
            m.v[i] = (xx, yy, zz + h + f * (k - h))

    def rail(a, b):
        u, v, h = a
        r, t, k = b
        n = ceil((abs(r - u) + abs(t - v)) / 1.9)
        slope(a, b, 0.28, -0.14, 0.2, trim)
        slope(a, b, 0.17, 0.79, 0.93, trim)
        for i in range(n + 1):
            f = i / n
            x0, y0, z0 = u + f * (r - u), v + f * (t - v), h + f * (k - h)
            block(x0, y0, 0.24, 0.24, z0 + 0.1, z0 + 1.04, trim)
            if detail:
                block(x0, y0, 0.29, 0.29, z0 + 1.04, z0 + 1.14, trim)
                if i < n:
                    for q in (0.25, 0.5, 0.75):
                        a1, b1, c1 = (
                            x0 + q * (r - u) / n,
                            y0 + q * (t - v) / n,
                            z0 + q * (k - h) / n,
                        )
                        block(a1, b1, 0.083, 0.083, c1 + 0.18, c1 + 0.81, trim)

    for s in SIDES:
        for j in SIDES:
            u = s * (half - 0.07)
            rail(
                (s * (half + 0.22), j * (stair - 0.19), floor),
                (s * 41.58, j * (stair - 0.19), floor),
            )
            # Side stairs descend along the wall, under the outer loggia.
            count = 15 if j < 0 else 21
            for i in range(count):
                block(
                    s * (41.85 + 0.195 + i * 0.39),
                    j * 21.6,
                    0.39,
                    4.7,
                    -1.96,
                    floor - 0.158 * i,
                    granite,
                )
            rail(
                (s * 41.85, j * 23.82, floor),
                (s * (41.85 + count * 0.39), j * 23.82, floor - count * 0.158),
            )
            if j > 0:
                rail((u, stair, floor), (u, stair + NORTH_RISERS * NORTH_TREAD, -1.52))
            else:
                rail((u, -stair, floor), (u, -stair - 4.8, 0.6))
                slope(
                    (u, -stair - 4.8, 0.6),
                    (u, -stair - 5.8, 0.6),
                    0.18,
                    0.79,
                    0.93,
                    trim,
                )
                rail((u, -stair - 5.8, 0.6), (u, -stair - 9, 0))
        group(('东' if s > 0 else '西') + '白石栏板和侧梯')

    def masonry(s, plane, start, stop, lo, rows, transverse=False):
        if not detail:
            return
        for row in range(rows):
            h = lo + row * 0.48
            a = start
            while a < stop - 0.03:
                b = min(stop, a + (0.74 if row % 2 and a == start else 1.48))
                pts = [
                    (u, s * (plane + 0.037), v)
                    for u, v in (
                        (a + 0.018, h),
                        (b - 0.018, h),
                        (b - 0.018, h + 0.434),
                        (a + 0.018, h + 0.434),
                    )
                ]
                if transverse:
                    pts = [(v, u, h) for u, v, h in pts]
                m.face(pts[::-1] if (s > 0) != transverse else pts, shade)
                a = b

    for s in SIDES:
        # Basement openings under the north balustrade.
        for j in SIDES:
            masonry(j, stair, *sorted((s * half, s * 41.8)), -1.4, 6)
            if j > 0:
                for t in (24.5, 28.4, 32.3, 36.2, 40.1):
                    block(s * t, stair + 0.07, 1.54, 0.16, -0.94, 1.2, wall)
                    block(s * t, stair + 0.15, 1.31, 0.08, -0.81, 1.08, dark)
                    if detail:
                        for i in range(-3, 4):
                            block(
                                s * t + i * 0.157,
                                stair + 0.21,
                                0.044,
                                0.046,
                                -0.81,
                                1.08,
                                frame,
                            )
    group('石基与北面格窗')

    for s in SIDES:
        # Both end walls have a stone basement entrance, not a blank west wall.
        block(s * (end + 0.08), 0, 0.2, 20.68, -1, 4.42, stone)
        masonry(s, end + 0.18, -10.32, 10.32, -0.38, 10, True)
        block(s * (end + 0.17), 0, 0.49, 20.87, 4.42, 4.72, wall)
        facade(
            s,
            end + 0.31,
            4.72,
            29.84,
            -10.32,
            10.32,
            (-2.85, 0, 2.85),
            [6.65 + i * 3.85 for i in range(6)],
            1.56,
            2.27,
            transverse=True,
            bars=True,
        )
        if detail:
            for row in range(1, 35):
                h = 4.72 + row * 0.71
                for j in SIDES:
                    block(s * (end + 0.315), j * 7.31, 0.019, 5.99, h, h + 0.018, shade)
        for t in (-4.13, -1.43, 1.43, 4.13):
            block(s * (end + 0.36), t, 0.29, 0.39, 4.72, 25.8)
        block(s * (end + 0.18), 0, 0.73, 20.8, 25.75, 26.07, trim)
        for j in SIDES:
            for a in (3.34, 5.34):
                block(s * (end + 0.23), a * j, 0.18, 1.68, 1.25, 3.58, wall)
                block(s * (end + 0.34), a * j, 0.09, 1.36, 1.48, 3.34, dark)
                if detail:
                    for i in range(-4, 5):
                        block(
                            s * (end + 0.42),
                            a * j + i * 0.145,
                            0.05,
                            0.044,
                            1.48,
                            3.34,
                            frame,
                        )
                    block(s * (end + 0.42), a * j, 0.06, 1.37, 2.5, 2.56, frame)
        block(s * (end + 0.26), 0, 0.23, 2.64, 0.92, 3.74, dark)
        for a in (-1.25, 0, 1.25):
            block(s * (end + 0.42), a, 0.1, 0.085, 0.92, 3.74, frame)
        block(s * (end + 0.44), 0, 0.1, 2.6, 3.05, 3.14, frame)
        block(s * (end + 1.1), 0, 2.2, 4.65, 3.9, 4.32, trim)
        block(s * (end + 1.1), 0, 2.31, 4.83, 4.32, 4.6, stone)
        for i in range(7):
            block(
                s * (end + 0.43 + i * 0.35),
                0,
                0.35,
                3.74,
                -0.64,
                0.97 - i * 0.16,
                granite,
            )
        for j in SIDES:
            a, b = (s * (end + 0.24), j * 2, 1.08), (s * (end + 2.71), j * 2, 0.15)
            slope(a, b, 0.34, -1.6, 0.18, shade)
            slope(a, b, 0.42, 0.18, 0.29, granite)
        group(('东' if s > 0 else '西') + '端门厅与格栅')
    m.v = [(x + u, y + v, z + h) for u, v, h in m.v]
    return m
