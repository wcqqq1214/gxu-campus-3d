"""Huixue Hall from GXU's official film, built photos and the SCAD project drawings.

Dimensions are a proportional reconstruction within the mapped footprint, not a survey.
The west entry faces the lawn pavilion in BV1GX4y1B7JG at 00:43–50.
Local front is -Y, rotated onto east.
"""

import math

from building_finishes import rgb
from geometry import Mesh, material, tile_material
from south_gate import inscription


def huixue(l, b, z, C, detail=True):
    for name, color, roughness, metallic in [
        ('huixueRoof', '#75868c', 0.72, 0.18),
        ('huixueBronze', '#50332e', 0.45, 0.35),
        ('huixueFascia', '#9b323b', 0.55, 0.17),
    ]:
        if name not in C:
            C[name] = material(name, rgb(color), roughness, metallic)
    tile_material(C, 'dongPorcelain', 'dong-porcelain.png', (0.74, 0.74, 0.71))
    panel, bronze, red = C['dongPorcelain'], C['huixueBronze'], C['huixueFascia']
    metal = C['metal']
    m = Mesh()
    xmin, ymin, xmax, ymax = l['bounds']
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    w, d = ymax - ymin, xmax - xmin
    front = -d * 0.46
    back = d * 0.44
    half = w * 0.47
    wall, trim, glass = C['stone'], C['white'], C['glass']
    dark, roof, wood = C['dark'], C['huixueRoof'], C['wood']

    def box(x, y, zz, width, depth, height, mat):
        m.box(cx + x, cy + y, z + zz, width, depth, height, mat)

    def face(points, mat):
        m.face([(cx + xx, cy + yy, z + zz) for xx, yy, zz in points], mat)

    def front_panel(x, y, h, width, height, finish):
        left, right = x - width / 2, x + width / 2
        low, high = h - height / 2, h + height / 2
        face(
            [(left, y, low), (right, y, low), (right, y, high), (left, y, high)], finish
        )

    def beam(p, q, radius, mat):
        def point(x, y, h):
            return cx + x, cy + y, z + h

        m.line(point(*p), point(*q), radius, mat, 4)

    def column(x, y, base, angle=0):
        # The sharp front arris broadens towards the gallery. At the head it
        # meets a continuous folded soffit rather than a row of isolated caps.
        c, s = math.cos(angle), math.sin(angle)
        profile = [
            (-0.9, -0.14),
            (-0.23, -1),
            (0.23, -1),
            (0.9, -0.14),
            (0.9, 1.15),
            (-0.9, 1.15),
        ]
        foot = [(x + u * c - v * s, y + u * s + v * c, base) for u, v in profile]
        head = [(u, v, 17.7) for u, v, _ in foot]
        for i in range(6):
            face([foot[i - 1], foot[i], head[i], head[i - 1]], panel)

    def soffit(x, y, span, angle=0):
        # Section visible between piers at 00:12. The inner drip is vertical.
        c, s = math.cos(angle), math.sin(angle)

        def edge(u):
            return [
                (x + u * c - v * s, y + u * s + v * c, h)
                for v, h in [
                    (0, 17.7),
                    (1.62, 16.42),
                    (1.62, 15.98),
                    (2.02, 15.98),
                    (2.02, 17.7),
                ]
            ]

        left, right = edge(-span / 2), edge(span / 2)
        for i in range(4):
            face([left[i], left[i + 1], right[i + 1], right[i]], panel)
        face(left[::-1], panel)
        face(right, panel)

    # A raised podium carries open perimeter galleries. The 2021 official
    # aerial shows open light wells behind both front colonnades.
    podium = 3.0
    gallery = 4.0
    opening = w * 0.215
    portal = w * 0.395
    recess = 4.2
    hall_front = front + 15
    # Built long-side photos show the high platform ending before the rear.
    # Keep the central plinth, but expose the low rear gallery and its stair.
    platform_end = front + (back - front) * 0.64
    rear_wall = back - gallery
    hall_half = half - gallery
    deck_half = half + 3.5
    # One continuous deck and riser avoid the former superimposed front faces.
    box(
        0, (front + platform_end) / 2, 1.5, 2 * deck_half, platform_end - front, 3, dark
    )
    box(
        0,
        (front + platform_end) / 2,
        3.04,
        2 * deck_half,
        platform_end - front,
        0.08,
        trim,
    )
    box(
        0,
        (platform_end + rear_wall) / 2,
        1.5,
        2 * hall_half,
        rear_wall - platform_end,
        3,
        wall,
    )
    for side in [-1, 1]:
        box(
            side * (hall_half + deck_half) / 2,
            (platform_end + back) / 2,
            0.1,
            deck_half - hall_half,
            back - platform_end,
            0.2,
            C['path'],
        )
    box(0, (rear_wall + back) / 2, 0.1, 2 * hall_half, gallery, 0.2, C['path'])
    box(
        0,
        (hall_front + rear_wall) / 2,
        12.1,
        2 * hall_half,
        rear_wall - hall_front,
        18.2,
        wall,
    )
    # Lobby core is narrower than the flanking courts; do not fill the wells.
    box(
        0,
        (front + recess + hall_front) / 2,
        10.8,
        portal - 1,
        hall_front - front - recess,
        15.6,
        trim,
    )
    # Stop the wing lintels at the two sandstone shoulders. The canopy
    # must read as a separate roof all the way up to its upper pitch.
    wing_end = portal / 2 + 3.2
    for side in [-1, 1]:
        x = side * (wing_end + half) / 2
        box(x, front + 1, 18.7, half - wing_end, 2, 2, panel)
        box(side * (wing_end + 0.75), front + 2.55, 18.7, 1.5, 1.1, 2, panel)
        soffit(x, front, half - wing_end)
        box(
            side * (half - 1),
            (front + 2 + back) / 2,
            18.7,
            2,
            back - front - 2,
            2,
            panel,
        )
        soffit(side * half, (front + back) / 2, back - front - 4, side * math.pi / 2)
        box(side * (half - 3), (front + back) / 2, 18, 2, back - front - 4, 0.25, trim)
        # Keep the calibrated 6 mm west beam joints after opening the rear gallery.
        inner = hall_half + 0.006
        outer = half - 2
        box(side * (inner + outer) / 2, back - 1, 18.7, outer - inner, 2, 2, panel)
        # Inner parapets return around the open sky courts (GXU 00:08.5).
        box(
            x - side * 0.25,
            front + 2.12,
            19.24,
            half - wing_end - 3.5,
            0.24,
            0.9,
            metal,
        )
        box(
            side * (half - 2.12),
            (front + back) / 2,
            19.24,
            0.24,
            back - front - 4.48,
            0.9,
            metal,
        )
    m.parts.append(('台基与回廊檐梁', 0, len(m.v)))

    # The west FPV pass shows eight openings on either side of a broad
    # solid panel. The windows belong to the recessed wall behind the piers.
    entry_half = 7.6
    west_pitch = (half - 1 - entry_half) / 8
    box(0, back - 1, 18.7, 2 * hall_half, 2, 2, panel)
    soffit(0, back, 2 * hall_half, math.pi)
    box(0, back - 3, 18, 2 * hall_half, 2, 0.25, trim)
    box(0, rear_wall + 0.014, 8.89, 2 * hall_half, 0.028, 17.38, panel)
    box(0, back - 1.45, 11.8, 2 * entry_half, 2, 11.8, panel)
    for side in [-1, 1]:
        for i in range(8):
            xx = side * (entry_half + i * west_pitch)
            column(xx, back - 1, 0.2, math.pi)
            if i == 7:
                continue  # clear corner where the west and side galleries meet
            xx += side * west_pitch / 2
            for h in (2.2, 6.55, 10.9, 15.25):
                box(xx, rear_wall + 0.06, h, 2.16, 0.12, 2.65, glass)
                if detail:
                    box(xx, rear_wall + 0.15, h, 0.105, 0.08, 2.65, dark)
                    box(xx, rear_wall + 0.16, h + 0.62, 2.16, 0.1, 0.11, dark)
                    box(xx, rear_wall + 0.13, h - 1.36, 2.36, 0.3, 0.12, trim)
    # The low pitched canopy sits below the blank panel, just beyond
    # the outer column line. The vestibule and steps remain inside the site.
    canopy = entry_half + 0.7
    box(0, back - 1.9, 5.65, 2 * entry_half, 3.6, 0.56, dark)
    for side in [-1, 1]:
        box(side * 6.45, back - 2.1, 2.86, 1.3, 3.74, 5.32, panel)
    box(0, rear_wall + 0.13, 3, 11.6, 0.26, 4.94, dark)
    for i in range(-3, 4):
        xx = i * 1.49
        box(xx, rear_wall + 0.32, 2.94, 1.36, 0.13, 4.4, glass)
        box(xx, rear_wall + 0.42, 4.18, 1.36, 0.08, 0.12, metal)
        if detail:
            box(xx, rear_wall + 0.42, 2.44, 0.08, 0.08, 3.4, metal)
    box(0, back + 0.75, 0.1, 11.6, 1.5, 0.2, wall)
    for i in range(4):
        depth = 5.5 - i * 0.44
        box(0, rear_wall + depth / 2, 0.27 + 0.14 * i, 11.6, depth, 0.14, wall)
    box(0, back + 1.28, 5.76, 2 * canopy, 3.56, 0.26, dark)
    box(0, back + 3.16, 5.74, 2 * canopy, 0.2, 0.41, red)
    face(
        [
            (-canopy, back - 0.5, 6.68),
            (canopy, back - 0.5, 6.68),
            (canopy, back + 3.26, 5.96),
            (-canopy, back + 3.26, 5.96),
        ],
        roof,
    )
    for side in [-1, 1]:
        edge = [
            (side * canopy, back - 0.5, 5.89),
            (side * canopy, back + 3.26, 5.89),
            (side * canopy, back + 3.26, 5.96),
            (side * canopy, back - 0.5, 6.68),
        ]
        face(edge if side > 0 else edge[::-1], dark)
    if detail:
        for i in range(-10, 11):
            xx = i * canopy / 10
            beam((xx, back - 0.5, 6.7), (xx, back + 3.26, 5.98), 0.045, metal)
    m.parts.append(('西廊与雨棚入口', m.parts[-1][2], len(m.v)))

    # Broad shallow auditorium roof with a rear raised stage volume.
    # The 00:08.5 official aerial constrains its extent, slope and front setback.
    roof_half = w * 0.445
    rf = hall_front - 3
    rb = back + 1
    top_half = w * 0.24
    tf = back - 27
    tb = back - 7
    lower = [
        (-roof_half, rf, 22.0),
        (roof_half, rf, 22.0),
        (roof_half, rb, 22.0),
        (-roof_half, rb, 22.0),
    ]
    upper = [
        (-top_half, tf, 25),
        (top_half, tf, 25),
        (top_half, tb, 25),
        (-top_half, tb, 25),
    ]
    # Inlaid sheet joints on the broad front pitch share edges with the
    # roof skin, so they cast no fine shadows when zoomed out.
    if detail:

        def slope_end(x):
            t = min(1, (roof_half - abs(x)) / (roof_half - top_half))
            return (x, rf + t * (tf - rf), 22 + 3 * t)

        cuts = [-roof_half, -top_half, top_half, roof_half]
        for i in range(-9, 10):
            center = i * roof_half / 10
            cuts.extend((center - 0.058, center + 0.058))
        cuts.sort()
        for x0, x1 in zip(cuts, cuts[1:]):
            sheet = [(x0, rf, 22), (x1, rf, 22)]
            if x1 < roof_half:
                sheet.append(slope_end(x1))
            if x0 > -roof_half:
                sheet.append(slope_end(x0))
            face(sheet, metal if x1 - x0 < 0.12 else roof)
    for i in range(1 if detail else 0, 4):
        j = (i + 1) % 4
        face([lower[i], lower[j], upper[j], upper[i]], roof)
    # A shallow dark gutter and the regularly spaced links across it are
    # visible between the hip and the raised stage enclosure at 00:10.8.
    face(upper, dark)
    rim_half = top_half - 2.55
    rim_front = tf + 3.3
    rim_back = tb - 1
    rim_y = (rim_front + rim_back) / 2
    rim_depth = rim_back - rim_front
    box(0, rim_y, 25.17, 2 * rim_half, rim_depth, 0.34, dark)
    box(0, rim_y, 25.41, 2 * rim_half - 1.2, rim_depth - 1.2, 0.14, wall)
    for side in [-1, 1]:
        box(side * (rim_half - 0.3), rim_y, 25.89, 0.6, rim_depth, 1.1, dark)
        box(side * (rim_half - 0.3), rim_y, 26.45, 0.71, rim_depth + 0.14, 0.15, wall)
        yy = rim_y + side * (rim_depth - 0.6) / 2
        box(0, yy, 25.89, 2 * rim_half - 1.2, 0.6, 1.1, dark)
        box(0, yy, 26.45, 2 * rim_half - 1.31, 0.71, 0.15, wall)
    if detail:
        for i in range(-5, 6):
            box(i * rim_half / 5, tf + 1.65, 25.08, 0.14, 3.3, 0.16, metal)
        for side in [-1, 1]:
            for i in range(5):
                box(
                    side * (rim_half + 1.275),
                    rim_front + i * rim_depth / 4,
                    25.08,
                    2.55,
                    0.14,
                    0.16,
                    metal,
                )
        box(rim_half - 4, rim_y, 25.85, 3.5, 2.1, 0.8, trim)
    # Continuous deep fascia, capped hips and an open web under the cantilever.
    # Large fields stay smooth: fine seam rods here alias at map zoom.
    for i in range(4):
        beam(lower[i], upper[i], 0.115, dark)
    for yy in (rf + 0.48, rb - 0.48):
        box(0, yy, 21.45, 2 * roof_half, 0.96, 1.1, dark)
    for side in [-1, 1]:
        box(
            side * (roof_half - 0.48),
            (rf + rb) / 2,
            21.45,
            0.96,
            rb - rf - 1.92,
            1.1,
            dark,
        )
    box(0, (rf + rb) / 2, 21.35, 2 * roof_half - 1.92, rb - rf - 1.92, 0.32, dark)
    if detail:
        for yy, direction in [(rf, 1), (rb, -1)]:
            box(0, yy + direction * 2.2, 20.42, 2 * hall_half, 0.16, 0.16, metal)
            for i in range(32):
                x = hall_half * (i / 16 - 1)
                for step in (0, 1):
                    beam(
                        (x + step * hall_half / 16, yy + direction, 21.2),
                        (x + hall_half / 32, yy + direction * 2.2, 20.42),
                        0.083,
                        metal,
                    )
    m.parts.append(('剧场屋盖与桁架', m.parts[-1][2], len(m.v)))

    # The 2020 engineering-consultant front photo resolves the steep upper
    # entry pitch rising above the main front eave. This is a proportional
    # reconstruction, not acceptance of either disputed total-height figure.
    ef = front - 1.4
    mid = front + 6
    rear = rf + 1
    a = portal / 2 + 1.5
    narrow = portal * 0.335

    # In the low angle shot the sky shows through the upper aluminium
    # screen. Only the distant mesh substitutes a solid field for the fins.
    def screen(y0, h0, y1, h1, bottom, top):
        if not detail:
            face(
                [(-bottom, y0, h0), (bottom, y0, h0), (top, y1, h1), (-top, y1, h1)],
                roof,
            )
        ribs = 5 if bottom > top else 4
        for i in range(-ribs, ribs + 1):
            xx = narrow * i / 5
            beam((xx, y0, h0), (xx, y1, h1), 0.12, metal)
        if detail:
            n = math.ceil(bottom * 60 / narrow)
            for i in range(1 - n, n):
                if i % 12 == 0 and abs(i) <= 60:
                    continue
                xx = narrow * i / 60
                t = 1 if abs(xx) <= top else (bottom - abs(xx)) / (bottom - top)
                beam(
                    (xx, y0, h0),
                    (xx, y0 + t * (y1 - y0), h0 + t * (h1 - h0)),
                    0.079,
                    roof,
                )
            for t in (0.25, 0.5, 0.75):
                span = 2 * (bottom + t * (top - bottom))
                box(
                    0,
                    y0 + t * (y1 - y0),
                    h0 + t * (h1 - h0) - 0.1,
                    span,
                    0.13,
                    0.13,
                    dark,
                )
        for side in [-1, 1]:
            beam((side * bottom, y0, h0), (side * top, y1, h1), 0.18, dark)
        box(0, y1, h1, 2 * top + 0.28, 0.26, 0.24, dark)

    screen(ef, 18.2, mid, 20, a, narrow)
    screen(mid, 20, rear, 24.2, narrow, narrow)
    for i in range(-5, 6):
        box(i * narrow / 5, rear, 23.1, 0.15, 0.16, 2.2, dark)
    box(0, mid, 19.3, 2 * narrow, 0.22, 1.4, dark)
    box(0, ef, 17.93, 2 * a, 0.44, 0.52, red)
    box(0, ef, 18.23, 2 * a + 0.18, 0.56, 0.16, dark)
    # The pale blocks are set behind both louvered corners. Their flat
    # terraces stop either side of the sloped lattice.
    pier = (portal - opening) / 2 - 2.25
    jamb = opening / 2 + pier
    for side in [-1, 1]:
        box(
            side * (opening / 2 + pier / 2),
            front + recess / 2,
            10.54,
            pier,
            recess,
            14.92,
            panel,
        )
        shoulder = wing_end - narrow
        xx = side * (narrow + shoulder / 2)
        box(xx, front + 9, 10.55, shoulder, 12, 15.1, wall)
        box(xx, front + 10.5, 19.6, shoulder, 9, 3, wall)
        # Step the shoulder around the sloping screen instead of piercing it.
        box(side * (wing_end - 1.67), front + 4.5, 19.6, 3.34, 3, 3, wall)
        box(xx, front + 6.1, 21.24, shoulder - 0.4, 0.2, 0.28, wall)
        box(side * (wing_end - 1.77), front + 3.1, 21.24, 3.14, 0.2, 0.28, wall)
        box(side * (wing_end - 0.1), front + 9.1, 21.24, 0.2, 11.8, 0.28, wall)
        # Return the horizontal blades along the exposed outer cheek.
        lx = side * (jamb + 1.13)
        box(lx, front + 1.55, 10.45, 2.24, 2.92, 14.9, dark)
        count = 64 if detail else 28
        for i in range(count):
            h = 3.18 + i * 14.55 / (count - 1)
            thickness = 0.086 if detail else 0.19
            box(lx, front - 0.025, h, 2.28, 0.33, thickness, metal)
            box(side * (jamb + 2.27), front + 1.59, h, 0.28, 2.9, thickness, metal)
        beam(
            (side * a, ef, 17.98),
            (side * (portal / 2 + 0.15), front + 3, 17.98),
            0.18,
            red,
        )
    box(0, front + recess / 2, 16.55, opening, recess, 2.5, bronze)
    box(0, front - 0.29, 16.35, opening + 1.8, 0.63, 2.76, wood)
    if detail:
        for i in range(-45, 46):
            box(
                i * (opening + 1.6) / 90, front - 0.65, 16.35, 0.072, 0.14, 2.72, bronze
            )
    for dx, glyph in [(-2.88, '堂'), (0, '学'), (2.88, '汇')]:
        m.extend(
            inscription(
                glyph,
                cx + dx,
                cy + front - 0.76,
                z + 16.35,
                1.69,
                1.69,
                trim,
                detail,
                curve_resolution=5 if detail else 2,
            )
        )
    m.parts.append(('东门双坡格栅与题字', m.parts[-1][2], len(m.v)))

    # Seven paired bronze doors and the geometric transoms above them
    # (00:12–14). Fine inlays use a single outward face per strip.
    door_y = front + recess - 0.12
    box(0, door_y, 9.3, opening, 0.16, 12.6, bronze)

    def inlay(xx, h, width, height, finish):
        front_panel(xx, door_y - 0.245, h, width, height, finish)

    bw = opening / 7
    for i in range(-3, 4):
        xx = i * bw
        box(xx, door_y - 0.115, 12.52, bw - 0.24, 0.12, 4.88, glass)
        box(xx, door_y - 0.17, 9.34, bw - 0.18, 0.16, 1.28, wood)
        box(xx, door_y - 0.16, 12.52, bw - 0.18, 0.14, 0.16, bronze)
        for side in [-1, 1]:
            leaf = xx + side * bw * 0.23
            box(leaf, door_y - 0.115, 5.88, bw * 0.415, 0.12, 5.38, wood)
            box(leaf, door_y - 0.186, 5.88, 0.79, 0.07, 4.78, bronze)
            if detail:
                # Inset rectangular returns on the fourteen leaves.
                for sign in [-1, 1]:
                    inlay(leaf + sign * 0.32, 5.88, 0.05, 4.42, wood)
                    inlay(leaf, 5.88 + sign * 2.21, 0.69, 0.05, wood)
                    inlay(leaf + sign * 0.16, 5.88 + sign * 0.54, 0.055, 2.9, wood)
                    inlay(leaf + sign * 0.065, 5.88 + sign * 1.99, 0.15, 0.055, wood)
                box(leaf - side * 0.39, door_y - 0.27, 5.05, 0.06, 0.18, 1.25, metal)
            box(
                xx + side * bw * 0.245, door_y - 0.18, 12.52, 0.068, 0.095, 4.88, bronze
            )
        if detail:
            # Repeating mirrored key pattern within each transom.
            for row in range(4):
                h = 10.69 + row * 1.22
                box(xx, door_y - 0.19, h, bw - 0.22, 0.08, 0.065, bronze)
                for k in range(4):
                    gx = xx + (k - 1.5) * bw * 0.245
                    flip = 1 if (row + k) % 2 else -1
                    inlay(gx, h, 0.06, 1.22, bronze)
                    for sign in [-1, 1]:
                        inlay(
                            gx + sign * 0.14,
                            h + sign * flip * 0.27,
                            0.28,
                            0.058,
                            bronze,
                        )
                        inlay(
                            gx + sign * 0.25, h + sign * flip * 0.44, 0.06, 0.34, bronze
                        )
    for i in range(8):
        box(
            (i - 3.5) * (opening - 0.18) / 7,
            door_y - 0.21,
            9.25,
            0.18,
            0.24,
            12.4,
            wood,
        )
    m.parts.append(('七开间仿铜门与回纹窗', m.parts[-1][2], len(m.v)))

    # Five open column bays per front wing, with splayed heads. Their dark
    # gaps are gallery voids, not giant panes of glass (2023 FPV at 00:15).
    inner = portal / 2 + 3.4
    wing = half - 1 - inner
    pitch = wing / 5
    for side in [-1, 1]:
        for i in range(6):
            xx = side * (inner + i * pitch)
            column(xx, front + 1, podium)
        # Three spaced window rows seen through the courts at 00:13.8.
        for i in range(4):  # outer bay looks along the open side gallery
            xx = side * (inner + (i + 0.5) * pitch)
            for zz in (5.1, 9.3, 13.5):
                box(xx, hall_front - 0.07, zz, 2.36, 0.14, 3.04, glass)
                if detail:
                    box(xx, hall_front - 0.17, zz, 0.11, 0.08, 3.04, dark)
                    box(xx, hall_front - 0.17, zz + 0.74, 2.36, 0.09, 0.1, dark)
    # Long side columns and windows are not one repeated glass curtain wall.
    # SCAD's built side photograph resolves 26 bays; the 2022 walk shows solid
    # walls with separate floor windows in the rear portion.
    side_pitch = (back - front - 2) / 26
    for side in [-1, 1]:
        for i in range(1, 27):  # the front corner is already in the front colonnade
            yy = front + 1 + i * side_pitch
            base = podium if yy < platform_end else 0.2
            column(side * (half - 1), yy, base, side * math.pi / 2)
        for i in range(26):
            yy = front + 1 + (i + 0.5) * side_pitch
            if yy < hall_front + 1 or yy > rear_wall - 1:
                continue
            wide = yy < front + (back - front) * 0.57
            width, height = (2.35, 2.9) if wide else (1.05, 2.55)
            for zz in (5.1, 9.3, 13.5):
                box(side * (hall_half + 0.04), yy, zz, 0.08, width, height, glass)
                box(side * (hall_half + 0.11), yy, zz, 0.08, width, 0.10, dark)
                if detail:
                    box(
                        side * (hall_half + 0.09),
                        yy,
                        zz - height / 2 - 0.05,
                        0.24,
                        width + 0.18,
                        0.12,
                        trim,
                    )
                    if wide:
                        for offset in (-0.59, 0.59):
                            box(
                                side * (hall_half + 0.13),
                                yy + offset,
                                zz,
                                0.08,
                                0.09,
                                height,
                                dark,
                            )
        # Slit windows along the raised plinth.
        n = 46
        for i in range(n):
            yy = front + 3 + (platform_end - front - 6) * (i + 0.5) / n
            box(side * (half + 3.55), yy, 1.50, 0.10, 0.48, 1.55, glass)
        rail_x = side * (half + 3.25)
        for zz in [3.65, 4.1]:
            box(
                rail_x,
                (front + platform_end) / 2,
                zz,
                0.06,
                platform_end - front,
                0.06,
                metal,
            )
        for i in range(18):
            yy = front + i * (platform_end - front) / 17
            box(rail_x, yy, 3.57, 0.07, 0.07, 1.14, metal)
        # Rear-to-front flight onto the side platform, seen in the long-side
        # aerial and at 01:05 in BV1Y841147kG. Solid risers reach the floor.
        stair_center = side * (half + 1.8)
        for i in range(18):
            h = 0.2 + (18 - i) * 2.8 / 18
            box(stair_center, platform_end + 0.25 + i * 0.5, h / 2, 3.2, 0.5, h, wall)
        for offset in [-1.5, 1.5]:
            for i in range(7):
                yy = platform_end + i * 9 / 6
                level = 3 - 2.8 * i / 6
                box(stair_center + offset, yy, level + 0.55, 0.08, 0.08, 1.1, metal)
            for h in (0.55, 1.1):
                beam(
                    (stair_center + offset, platform_end, 3 + h),
                    (stair_center + offset, platform_end + 9, 0.2 + h),
                    0.055,
                    metal,
                )
    m.parts.append(('折角柱廊与侧楼梯', m.parts[-1][2], len(m.v)))

    # The east apron drops 0.124 m beneath the first three treads and
    # planter toes, and up to 0.143 m beneath the projecting wing corners.
    def footing(x, y, width, length, top, mat):
        bottom = -0.20
        box(x, y, (top + bottom) / 2, width, length, top - bottom, mat)

    # Keep the measured two-flight stair and its level middle landing.
    stair_w = portal + 3
    depth = 12
    for i in range(20):
        start = front - depth + i * 0.5 + (2 if i >= 10 else 0)
        length = 2.5 if i == 9 else 0.5
        height = (i + 1) * podium / 20
        if i < 3:
            footing(0, start + length / 2, stair_w, length, height, wall)
        else:
            box(0, start + length / 2, height / 2, stair_w, length, height, wall)
        if detail:
            box(0, start - 0.02, height - 0.021, stair_w, 0.04, 0.042, trim)
    box(0, front - depth - 1, -0.04, 2 * half + 1, 4, 0.22, C['path'])
    # The wing terraces project past the colonnade. Short returns close
    # the railings against the raised planters flanking the flights.
    for side in [-1, 1]:
        outer = stair_w / 2 + 3.5
        span = deck_half - stair_w / 2
        x = side * (deck_half - span / 2)
        footing(x, front - 1.65, span, 3.3, podium, dark)
        if detail:
            # Large, stagger-free plinth slabs on both sides of the stair.
            width = (span - 3.5) / 14
            for row in range(4):
                h = 0.375 + 0.75 * row
                for i in range(14):
                    xx = side * (outer + (i + 0.5) * width)
                    front_panel(xx, front - 3.331, h, width - 0.032, 0.72, roof)
                for i in (-1, 1):
                    front_panel(
                        side * (outer - 1.75 + i * 0.875),
                        front - 11.631,
                        h,
                        1.71,
                        0.72,
                        roof,
                    )
        box(x, front - 1.65, 3.04, span, 3.3, 0.08, trim)
        start = stair_w / 2 + 0.15
        rail_end = deck_half - 0.25
        for h in (3.35, 4.1):
            box(x, front - 3.08, h, span - 0.3, 0.07, 0.075, metal)
            box(side * rail_end, front - 1.54, h, 0.07, 3.08, 0.075, metal)
        for i in range(17):
            box(
                side * (start + (rail_end - start) * i / 16),
                front - 3.08,
                3.59,
                0.07,
                0.07,
                1.04,
                metal,
            )
        # Stone rims with a sunken planted strip, clear of the stair landing.
        xx = side * (outer - 1.75)
        footing(xx, front - 7.45, 3.5, 8.3, podium, dark)
        box(xx, front - 7.45, 3.01, 2.98, 7.78, 0.1, C['green'])
        for sign in [-1, 1]:
            box(xx + sign * 1.62, front - 7.45, 3.13, 0.26, 8.3, 0.26, wall)
            box(xx, front - 7.45 + sign * 4.02, 3.13, 2.98, 0.26, 0.26, wall)
    m.parts.append(('东阶与两翼平台', m.parts[-1][2], len(m.v)))
    m.rotate_z(cx, cy, math.pi / 2)
    return m
