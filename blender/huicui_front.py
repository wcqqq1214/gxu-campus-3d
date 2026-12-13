"""Photographed dining-floor windows and the north hotel lobby of Huicui."""

import math

from mathutils.geometry import delaunay_2d_cdt

from geometry import MATERIALS, Mesh, material
from huicui_wings import panel


def finishes(colors):
    for name, rgb, rough, metal in (
        ('huiShopBlue', (0.045, 0.105, 0.235), 0.44, 0.1),
        ('huiPeach', (0.73, 0.55, 0.46), 0.84, 0),
        ('huiSkyGlass', (0.215, 0.305, 0.365), 0.23, 0.28),
        ('huiMirror', (0.105, 0.145, 0.14), 0.14, 0.51),
        ('huiBamboo', (0.20, 0.26, 0.065), 0.73, 0),
        ('huiLimestone', (0.66, 0.61, 0.50), 0.74, 0),
        ('huiJoint', (0.32, 0.30, 0.26), 0.77, 0),
        ('huiDiningGlass', (0.085, 0.14, 0.18), 0.18, 0.38),
        ('huiSash', (0.064, 0.078, 0.083), 0.40, 0.38),
        ('huiAluminium', (0.38, 0.41, 0.43), 0.37, 0.4),
        ('huiSoffit', (0.29, 0.30, 0.30), 0.54, 0.23),
        ('huiPortal', (0.055, 0.059, 0.06), 0.29, 0.31),
        ('huiColumn', (0.76, 0.67, 0.48), 0.60, 0),
        ('huiGranite', (0.54, 0.51, 0.46), 0.28, 0.08),
        ('huiRiser', (0.38, 0.35, 0.32), 0.54, 0.03),
        ('huiTimber', (0.37, 0.17, 0.09), 0.47, 0.05),
        ('huiLobbyLight', (0.95, 0.79, 0.55), 0.46, 0.03),
        ('huiEtch', (0.57, 0.60, 0.58), 0.44, 0.20),
    ):
        if name not in colors:
            colors[name] = material(name, rgb, rough, metal)
    light = MATERIALS[colors['huiLobbyLight']].node_tree.nodes['Principled BSDF']
    light.inputs['Emission Color'].default_value = (0.96, 0.65, 0.32, 1)
    light.inputs['Emission Strength'].default_value = 0.45
    if 'huiDoorGlass' not in colors:
        idx = material('huiDoorGlass', (0.34, 0.40, 0.37), 0.13, 0.25)
        colors['huiDoorGlass'] = idx
        mat = MATERIALS[idx]
        mat.diffuse_color = (0.34, 0.40, 0.37, 0.18)
        mat.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.18


def dining_windows(north, yn, z, colors, detail):
    c = colors
    # Coordinates run from east to west as seen from the lawn. Between the end
    # lights the sixteen larger openings share a regular four-metre pitch.
    bays = [(34.03, 1.54)]
    bays.extend((30.02 - 3.969 * i, 2.35) for i in range(8))
    bays.extend((-1.76 - 4.018 * i, 2.41) for i in range(8))
    bays.extend([(-35.09, 0.75), (-36.69, 0.75)])
    # Pale fascia and end returns frame a recessed, warmer row of piers.
    for lo, hi in ((24.55, 25.20), (28.81, 31.1)):
        north.box(
            0, yn + 0.092, z + (hi + lo) / 2, 83.63, 0.20, hi - lo, c['huiLimestone']
        )
    for a, b in [(-41.815, -32.03), (35.15, 41.815)]:
        north.box(
            (a + b) / 2, yn + 0.022, z + 27.005, b - a, 0.105, 3.61, c['huiLimestone']
        )
    for left, right in zip(bays[:16], bays[1:17]):
        a, b = right[0] + right[1] / 2 + 0.085, left[0] - left[1] / 2 - 0.085
        north.box((a + b) / 2, yn + 0.052, z + 27.005, b - a, 0.12, 3.61, c['huiPeach'])
    for x, w in bays:
        lo, hi = 25.23, 28.78
        h = hi - lo
        for end in (-1, 1):
            north.box(
                x + end * (w / 2 + 0.020),
                yn + 0.105,
                z + (hi + lo) / 2,
                0.065,
                0.095,
                h + 0.10,
                c['huiSash'],
            )
        north.box(x, yn + 0.100, z + (hi + lo) / 2, w, 0.052, h, c['huiDiningGlass'])
        # Sky in the paired upper lights, darker panes below the transom.
        panel(north, x, yn + 0.135, z + 28.37, w, 0.79, c['huiSkyGlass'])
        if w > 1.8:
            panel(north, x, yn + 0.139, z + 27.56, w, 0.76, c['huicuiFrame'])
            north.box(x, yn + 0.152, z + (hi + lo) / 2, 0.067, 0.076, h, c['huiSash'])
        for v in (lo, hi, lo + h * 0.54, lo + h * 0.77):
            north.box(x, yn + 0.148, z + v, w + 0.05, 0.065, 0.052, c['huiSash'])
        if detail and w > 1.8:
            for dx in (-w / 6, w / 6):
                north.box(
                    x + dx, yn + 0.15, z + 26.18, 0.046, 0.047, 1.87, c['huiSash']
                )
            north.box(x, yn + 0.157, z + 25.89, w, 0.047, 0.052, c['huiSash'])
            for i in range(1, 12):
                north.box(
                    x + w * (i / 12 - 0.5),
                    yn + 0.161,
                    z + 25.55,
                    0.026,
                    0.036,
                    0.59,
                    c['huiAluminium'],
                )
        if detail and x in (bays[0][0], bays[2][0], bays[7][0], bays[14][0]):
            # Bottom edge of the open awning sash tilts toward the lawn.
            a, b = x - w / 2 + 0.06, x - 0.03 if w > 1.8 else x + w / 2 - 0.06
            corners = [
                (a, yn + 0.34, z + 26.05),
                (b, yn + 0.34, z + 26.05),
                (b, yn + 0.16, z + 27.14),
                (a, yn + 0.16, z + 27.14),
            ]
            north.face(corners[::-1], c['huiSkyGlass'])
            for a0, b0 in zip(corners, corners[1:] + corners[:1]):
                north.line(a0, b0, 0.024, c['huiSash'])
    if detail:
        # Continue the stone coursing down both solid ends without crossing
        # the narrow west lights. Thin joints need only their outward faces.
        joint = c['huiJoint']
        for j in range(1, 52):
            x = -41.815 + j * 1.61
            for lo, hi in ((24.66, 25.20), (28.83, 31.10)):
                panel(north, x, yn + 0.204, z + (lo + hi) / 2, 0.023, hi - lo, joint)
            if x > 35.15 or x < -37.15 or -34.6 < x < -32.03:
                panel(north, x, yn + 0.085, z + 27.005, 0.023, 3.61, joint)
        panel(north, 0, yn + 0.209, z + 30.01, 83.61, 0.026, joint)
        for a, b in (
            (-41.815, -37.14),
            (-36.25, -35.53),
            (-34.65, -32.03),
            (35.15, 41.815),
        ):
            for h in (26.40, 27.61):
                panel(north, (a + b) / 2, yn + 0.09, z + h, b - a, 0.025, joint)
        for h in (25.19, 28.84):
            north.box(0, yn + 0.198, z + h, 83.64, 0.13, 0.057, c['huiLimestone'])


def hotel_sign(g, y, z, c, detail):
    """Raised strokes on the nine-panel fascia, viewed from the lawn."""
    # The custom 荟萃楼 mark has a diamond base, three separators and stacked
    # Latin letters. Coordinates use the close-up's 120-unit cap height.
    vertices, strokes = [], []

    def stroke(points, radius=5):
        for (x0, h0), (x1, h1) in zip(points, points[1:]):
            angle = math.atan2(h1 - h0, x1 - x0)
            start = len(vertices)
            for x, h, a in ((x1, h1, angle), (x0, h0, angle + math.pi)):
                for i in range(-2, 3):
                    t = a + i * math.pi / 4
                    vertices.append(
                        (x + radius * math.cos(t), h + radius * math.sin(t))
                    )
            strokes.append(list(range(start, len(vertices))))

    for mid in (102, 230):
        for d in (-1, 1):
            stroke([(mid + 15 * d, 54), (mid + 15 * d, 73)])
            stroke([(mid + 15 * d, 63), (mid + 31 * d, 63)])
    for x in (165, 282, 416):
        stroke([(x, 59), (x, 158)], 3)
    stroke([(69, 109), (69, 103), (102, 75), (136, 103), (136, 109)])
    stroke([(84, 103), (121, 103)])
    stroke([(74, 119), (131, 119)])
    stroke([(96, 122), (79, 149), (103, 164), (125, 149), (109, 122)])
    for h in (85, 124):
        stroke([(198, h), (262, h)])
    for x in (211, 250):
        stroke([(x - 13, 108), (x, 97), (x + 13, 108)])
    stroke([(230, 115), (230, 164)])
    stroke([(330, 54), (330, 164)])
    stroke([(317, 63), (339, 63)])
    stroke([(339, 76), (318, 76), (318, 151)])
    stroke([(373, 54), (373, 114)])
    stroke(
        [
            (350, 94),
            (372, 78),
            (372, 62),
            (359, 62),
            (359, 104),
            (385, 104),
            (385, 62),
            (373, 62),
        ]
    )
    stroke([(362, 104), (393, 77)])
    stroke([(351, 129), (398, 129)])
    stroke([(372, 128), (362, 150), (385, 165)])
    stroke([(376, 128), (385, 150), (360, 165)])
    # HUI / CUI / LOU
    latin = {
        'H': [[(0, 0), (0, 18)], [(0, 9), (14, 9)], [(14, 0), (14, 18)]],
        'U': [[(0, 0), (0, 14), (4, 18), (11, 18), (15, 14), (15, 0)]],
        'I': [[(7, 0), (7, 18)]],
        'C': [[(14, 0), (4, 0), (0, 5), (0, 14), (4, 18), (14, 18)]],
        'L': [[(0, 0), (0, 18), (14, 18)]],
        'O': [
            [
                (4, 0),
                (11, 0),
                (15, 4),
                (15, 14),
                (11, 18),
                (4, 18),
                (0, 14),
                (0, 4),
                (4, 0),
            ]
        ],
    }
    for row, name in enumerate(('HUI', 'CUI', 'LOU')):
        for col, letter in enumerate(name):
            for path in latin[letter]:
                stroke([(450 + col * 27 + x, 66 + row * 30 + h) for x, h in path], 3)

    # Unite overlapping strokes before extruding. Only the exposed contour
    # has a dark return, including the inside of each counter.
    pts, _, faces, _, _, owners = delaunay_2d_cdt(vertices, [], strokes, 0, 0.15, True)

    def point(i, depth):
        x, h = pts[i]
        return -2.36 - (x - 100) * 0.00495, y + depth, z + (110 - h) * 0.005

    outline = set()
    for face, owners_here in zip(faces, owners):
        if not owners_here:
            continue
        g.face([point(i, 0.069) for i in reversed(face)], c['white'])
        if detail:
            for i, j in zip(face, face[1:] + face[:1]):
                if (j, i) in outline:
                    outline.remove((j, i))
                else:
                    outline.add((i, j))
    for i, j in sorted(outline):
        g.face(
            [point(j, 0.069), point(j, 0), point(i, 0), point(i, 0.069)], c['huiPortal']
        )


def hotel_lobby(yn, z, c, detail):
    g = Mesh()

    def box(x, out, level, width, depth, height, finish):
        g.box(x, yn + out, z + level, width, depth, height, c[finish])

    # The paired round supports are behind the front lip, partway back to the doors.
    width, front, back, soffit, fascia = 11.48, 2.61, -4.20, 5.57, 0.99
    middle = (front + back) / 2
    for y in (front, back):
        box(0, y, soffit + fascia / 2, width, 0.08, fascia, 'huiAluminium')
    for x in (-width / 2, width / 2):
        box(x, middle, soffit + fascia / 2, 0.08, front - back, fascia, 'huiAluminium')
    box(0, middle, soffit + 0.06, width, front - back, 0.12, 'huiSoffit')
    box(
        0,
        middle,
        soffit + fascia + 0.025,
        width + 0.13,
        front - back + 0.13,
        0.07,
        'huiAluminium',
    )
    box(0, front + 0.092, soffit + 0.025, width + 0.19, 0.19, 0.085, 'huiAluminium')
    box(
        0,
        front + 0.084,
        soffit + fascia + 0.032,
        width + 0.21,
        0.22,
        0.10,
        'huiAluminium',
    )
    for x in (-4.32, 4.32):
        g.cylinder(
            x,
            yn - 1.79,
            z + (soffit + 0.58) / 2,
            0.532,
            soffit - 0.58,
            c['huiColumn'],
            32 if detail else 16,
        )
        g.cylinder(
            x, yn - 1.79, z + 0.68, 0.655, 0.20, c['huiGranite'], 28 if detail else 12
        )
    if detail:
        for j in range(1, 9):
            x = -width / 2 + width * j / 9
            box(
                x, front + 0.045, soffit + fascia / 2, 0.016, 0.016, fascia, 'huiPortal'
            )
            for offset in (0.025, fascia + 0.032):
                box(x, front + 0.194, soffit + offset, 0.014, 0.022, 0.09, 'huiPortal')
            box(x, middle, soffit - 0.006, 0.016, front - back, 0.014, 'huiPortal')
        for j in range(1, 5):
            box(
                0,
                back + (front - back) * j / 5,
                soffit - 0.006,
                width,
                0.016,
                0.014,
                'huiPortal',
            )
        for x in (-4.15, -2.1, 0, 2.1, 4.15):
            for y in (-3.46, -2.18, -0.66, 1.91):
                if abs(x) > 4 and y == -2.18:
                    continue
                g.cylinder(
                    x, yn + y, z + soffit - 0.018, 0.082, 0.032, c['huiAluminium'], 12
                )
                g.cylinder(
                    x, yn + y, z + soffit - 0.035, 0.052, 0.012, c['huiLobbyLight'], 12
                )
    box(0, -0.01, 7.34, 9.2, 0.18, 1.56, 'huiTimber')
    box(0, -4.06, 7.28, 8.16, 0.16, 1.55, 'huiMirror')
    if detail:
        for j in range(80):
            box(-4.54 + j * 0.115, 0.115, 7.34, 0.043, 0.095, 1.55, 'huiTimber')
    # Four folded links form the white emblem centred above the canopy.
    points = [
        (0.44, -0.44),
        (0.74, -0.14),
        (0.74, 0.44),
        (0.18, 0.44),
        (-0.18, 0.08),
        (-0.18, -0.18),
    ]
    for _ in range(4):
        pts = [(x, yn + 0.216, z + 7.34 + h) for x, h in points]
        for a, b in zip(pts, pts[1:]):
            g.line(a, b, 0.064, c['white'], 6)
        points = [(-h, x) for x, h in points]
    hotel_sign(g, yn + front + 0.039, z + 6.05, c, detail)

    # Fixed sidelights and two partially open sliding leaves below a glazed transom.
    half, low, head, bar = 3.78, 0.58, 5.31, 3.73
    for x in (-half - 0.135, half + 0.135):
        box(x, -4.02, (head + low) / 2, 0.30, 0.54, head - low, 'huiPortal')
    box(0, -4.02, 5.46, 8.10, 0.32, 0.30, 'huiPortal')
    box(0, -4.02, bar, 2 * half, 0.29, 0.36, 'huicuiFrame')
    # Three heavy mullions with half-width lights at both jambs.
    box(0, -4.04, 4.61, 2 * half, 0.05, 1.40, 'huiDoorGlass')
    for x in (-2.52, 0, 2.52):
        box(x, -3.98, 4.61, 0.24, 0.17, 1.41, 'huiPortal')
        box(x, -3.87, 4.03, 0.245, 0.08, 0.24, 'huiAluminium')
    if detail:
        for h in (3.55, 3.91):
            box(0, -3.86, h, 2 * half, 0.045, 0.035, 'huiPortal')
        for side in (-1, 1):
            box(side * 3.71, -3.97, 2.07, 0.14, 0.19, 2.98, 'huiPortal')
            box(side * 4.29, -3.92, 3.06, 0.48, 0.29, 4.96, 'huiSoffit')
            for h in (1.82, 3.06, 4.30):
                box(side * 4.29, -3.76, h, 0.47, 0.025, 0.015, 'huiPortal')
    for sign in (-1, 1):
        for outer, inner, out in ((half, 2.16, -4.01), (2.78, 0.95, -3.88)):
            x = sign * (outer + inner) / 2
            box(
                x,
                out,
                (bar + low) / 2,
                outer - inner,
                0.052,
                bar - low - 0.16,
                'huiDoorGlass',
            )
            for edge in (inner, outer):
                box(
                    sign * edge,
                    out + 0.045,
                    (bar + low) / 2,
                    0.035,
                    0.063,
                    bar - low - 0.14,
                    'huiAluminium',
                )
            box(x, out + 0.05, 1.99, outer - inner, 0.02, 0.18, 'huiEtch')
            if detail:
                box(x, out + 0.04, 0.635, outer - inner, 0.07, 0.105, 'huiAluminium')
                for n in (-1, 0, 1):
                    box(x + n * 0.50, out + 0.07, 1.99, 0.08, 0.016, 0.081, 'huiSoffit')
    if detail:
        box(0, -3.32, 0.591, 7.06, 1.26, 0.022, 'huiPortal')
        box(0, -3.82, 3.73, 0.22, 0.14, 0.107, 'huiPortal')
        box(0, -3.74, 3.71, 0.075, 0.04, 0.048, 'huiLobbyLight')
        for x in (-3.02, 3.02):
            for h in (1.15, 2.12):
                box(x, -3.88, h, 0.045, 0.22, 0.045, 'huiAluminium')
            box(x, -3.76, 1.635, 0.05, 0.049, 1.02, 'huiAluminium')
        for x in (-4.32, 4.32):
            for h, r in ((0.795, 0.62), (0.86, 0.59), (0.91, 0.56)):
                g.cylinder(x, yn - 1.79, z + h, r, 0.048, c['huiGranite'], 28)
    box(0, -6.1, 0.55, 8.10, 4.15, 0.055, 'huiGranite')
    # Only the shallow vista through the open leaves is visible in the photo.
    box(0, -6.1, 5.29, 8.10, 4.15, 0.10, 'huiGranite')
    box(0, -7.92, 2.91, 8.10, 0.075, 4.66, 'huiTimber')
    box(0, -7.8, 2.91, 1.94, 0.14, 4.66, 'huiLimestone')
    for side in (-1, 1):
        box(side * 1.3, -7.82, 2.88, 0.55, 0.10, 4.56, 'huiLobbyLight')
        box(side * 2.8, -7.81, 2.9, 1.93, 0.14, 4.58, 'huiMirror')
        if detail:
            box(side * 2.26, -5.99, 5.22, 0.068, 3.87, 0.06, 'huiLobbyLight')
            for h in (1.18, 2.06, 2.94, 3.82, 4.70):
                box(side * 1.3, -7.74, h, 0.55, 0.044, 0.036, 'huiTimber')
                box(side * 2.8, -7.7, h, 1.84, 0.085, 0.052, 'huiAluminium')
    if detail:
        box(0, -7.69, 3.76, 1.69, 0.12, 1.79, 'huiPortal')
        box(0, -7.61, 3.76, 1.54, 0.06, 1.64, 'huiSkyGlass')
        # Slender light boxes down both sides of the lobby.
        for side in (-1, 1):
            box(side * 3.96, -6.05, 2.91, 0.20, 3.66, 4.64, 'huiTimber')
            for i in range(3):
                box(side * 3.84, -4.94 - i, 2.94, 0.06, 0.80, 3.72, 'huiLimestone')
                box(side * 3.79, -4.52 - i, 2.94, 0.05, 0.065, 3.72, 'huiLobbyLight')
            for i in range(7):
                panel(
                    g,
                    side * (1.09 + i * 0.07),
                    yn - 7.756,
                    z + 2.85,
                    0.014,
                    4.46,
                    c['huiRiser'],
                )
        # Round illuminated niche and low console on the centre line.
        for radius, out, mat in (
            (0.74, -7.68, 'huiTimber'),
            (0.59, -7.64, 'huiLobbyLight'),
        ):
            g.face(
                [
                    (
                        radius * math.cos(i * math.pi / 16),
                        yn + out,
                        z + 1.92 - radius * math.sin(i * math.pi / 16),
                    )
                    for i in range(32)
                ],
                c[mat],
            )
        box(0, -7.16, 1.28, 1.72, 0.47, 0.085, 'huiPortal')
        for x in (-0.71, 0.71):
            box(x, -7.16, 0.91, 0.09, 0.38, 0.68, 'huiTimber')
        g.cylinder(0, yn - 7.16, z + 1.46, 0.18, 0.3, c['huiPortal'], 12, 0.10)
        for x, h, r in ((-0.17, 1.92, 0.18), (0.18, 2.06, 0.13), (0.02, 2.22, 0.16)):
            g.line(
                (0, yn - 7.16, z + 1.59), (x, yn - 7.16, z + h), 0.018, c['huiTimber']
            )
            g.cylinder(x, yn - 7.16, z + h, r, 0.09, c['huiBamboo'], 8, r * 0.55)
        # Polished slab joints continue from the mat towards the step nosings.
        for i in range(-11, 12):
            box(i * 1.55, 0.10, 0.582, 0.012, 7.22, 0.008, 'huiRiser')
        for i in range(-3, 4):
            box(0, i * 0.94, 0.586, 36.76, 0.012, 0.006, 'huiRiser')
    # Shallow broad treads across the forecourt, with a sloping outer apron meeting the DEM.
    for out, base, top, finish in [
        (3.99, -1.22, 0.39, 'huiRiser'),
        (3.80, 0.39, 0.58, 'huiGranite'),
    ]:
        box(0, out / 2, (top + base) / 2, 36.8, out, top - base, finish)
        box(0, out + 0.012, top - 0.025, 36.83, 0.08, 0.042, 'huiGranite')
    for side in (-1, 1):
        x = side * 18.4
        end = [
            (x, yn + 3.99, z + 0.20),
            (x, yn + 3.99, z - 1.22),
            (x, yn + 7.25, z - 0.45),
        ]
        g.face(end if side > 0 else end[::-1], c['huiRiser'])
    g.face(
        [
            (-18.4, yn + 7.25, z - 0.45),
            (-18.4, yn + 3.99, z + 0.20),
            (18.4, yn + 3.99, z + 0.20),
            (18.4, yn + 7.25, z - 0.45),
        ],
        c['huiRiser'],
    )
    return g


def lobby_side_glazing(arcade, yn, z, c, detail):
    for side in (-1, 1):
        x = side * 7.36
        # The broad display windows extend to the sides of the portal beneath
        # one continuous metal transom. The planted troughs stand in front of them.
        arcade.box(x, yn - 3.90, z + 4.26, 6.60, 0.085, 7.36, c['huiMirror'])
        panel(arcade, x, yn - 3.84, z + 6.91, 6.48, 1.93, c['huiSkyGlass'])
        panel(arcade, x, yn - 3.84, z + 4.84, 6.48, 1.18, c['huiSkyGlass'])
        panel(arcade, x, yn - 3.84, z + 1.20, 6.48, 0.43, c['huiPortal'])
        arcade.box(x, yn - 3.73, z + 5.68, 6.79, 0.25, 0.54, c['huiAluminium'])
        if not detail:
            continue
        for dx in (-2.43, 0.81):
            panel(
                arcade,
                x + side * dx,
                yn - 3.835,
                z + 2.83,
                1.60,
                2.80,
                c['huicuiFrame'],
            )
        for dx in (-3.24, -1.62, 0, 1.62, 3.24):
            arcade.box(x + dx, yn - 3.81, z + 4.25, 0.035, 0.065, 7.36, c['huiSash'])
            panel(arcade, x + dx, yn - 3.59, z + 5.68, 0.019, 0.54, c['huiSash'])
        for h in (1.42, 4.24, 5.39, 7.31):
            panel(arcade, x, yn - 3.77, z + h, 6.46, 0.036, c['huiSash'])
        for dx in (-2.43, -0.81, 0.81, 2.43):
            panel(arcade, x + dx, yn - 3.248, z + 0.77, 1.60, 0.35, c['huicuiFrame'])
        arcade.box(x, yn - 3.50, z + 0.96, 6.49, 0.49, 0.065, c['huiAluminium'])
        arcade.box(x, yn - 3.50, z + 0.78, 6.48, 0.48, 0.40, c['huiPortal'])
        for i in range(28):
            v = i * 2.39996
            stem = x - 3.14 + i * 0.233
            h = 1.48 + 0.83 * (1 + math.cos(v * 0.59))
            lean = 0.24 * math.sin(v)
            yy = yn - 3.48 + 0.105 * math.cos(v)
            arcade.line(
                (stem, yy, z + 0.98),
                (stem + lean, yy, z + 0.98 + h),
                0.014,
                c['huiBamboo'],
                5,
            )
            for j in range(4):
                t = 0.55 + j * 0.15
                a = stem + lean * t
                zz = z + 0.98 + h * t
                d = (-1 if (i + j) % 2 else 1) * (0.21 + 0.08 * math.cos(v + j))
                arcade.face(
                    [
                        (a, yy, zz),
                        (a + d * 0.55, yy + 0.026, zz + 0.12),
                        (a + d, yy + 0.045, zz + 0.07),
                        (a + d * 0.52, yy + 0.014, zz + 0.045),
                    ],
                    c['huiBamboo'],
                )
