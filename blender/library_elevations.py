"""Courtyard library elevations, using the mapped part-local metre frame."""

import math

from geometry import MATERIALS, Mesh, material
from library_north_steps import BACK_ROW, FRONT_ROW, INNER_LIFT
from library_side_gallery import side_gallery
from library_south_entry import BASE, CENTRE, DOOR_HALF, HEAD, hall_floor


def finishes(colors):
    # The side wings carry small pink-beige tiles. The entrance piers are
    # clad in larger, lighter panels. Neither uses a photograph as texture.
    for name, color, roughness, metallic in (
        ('libraryAshlar', (0.661, 0.565, 0.466), 0.72, 0.025),
        ('libraryColumn', (0.784, 0.700, 0.570), 0.46, 0.03),
        ('libraryRail', (0.041, 0.128, 0.087), 0.57, 0.28),
        ('libraryTread', (0.501, 0.473, 0.426), 0.74, 0.03),
        ('libraryLanding', (0.378, 0.385, 0.383), 0.52, 0.05),
        ('libraryLimestone', (0.655, 0.555, 0.426), 0.63, 0.02),
        ('libraryTile', (0.56, 0.407, 0.361), 0.82, 0.02),
        ('libraryNorthGlazing', (0.235, 0.525, 0.545), 0.28, 0.15),
        ('libraryNorthPane', (0.198, 0.442, 0.458), 0.31, 0.18),
        ('libraryCourtShutter', (0.22, 0.235, 0.158), 0.72, 0.18),
        ('libraryCourtPaving', (0.43, 0.39, 0.33), 0.90, 0.0),
        ('libraryPavingJoint', (0.30, 0.27, 0.23), 0.93, 0.0),
        ('libraryPavingKerb', (0.31, 0.31, 0.30), 0.88, 0.0),
        ('libraryPavingIron', (0.16, 0.16, 0.16), 0.70, 0.30),
        ('libraryDriveConcrete', (0.52, 0.42, 0.27), 0.92, 0.0),
        ('libraryPavingConcrete', (0.52, 0.42, 0.27), 0.92, 0.0),
        ('libraryForecourtPaving', (0.43, 0.39, 0.33), 0.90, 0.0),
        ('libraryCourtStone', (0.43, 0.33, 0.23), 0.91, 0.0),
        ('libraryRibbon', (0.105, 0.225, 0.236), 0.28, 0.30),
        ('libraryLobbyGlass', (0.019, 0.049, 0.051), 0.21, 0.25),
        ('libraryInlay', (0.40, 0.374, 0.418), 0.8, 0.04),
        ('libraryReadingLamp', (0.84, 0.78, 0.63), 0.39, 0.06),
        ('libraryDoorPane', (0.047, 0.166, 0.175), 0.19, 0.21),
        ('librarySkylight', (0.48, 0.72, 0.73), 0.23, 0.10),
    ):
        if name not in colors:
            colors[name] = material(name, color, roughness, metallic)
            if name in {'librarySkylight', 'libraryDoorPane'}:
                alpha = 0.43 if name == 'librarySkylight' else 0.36
                mat = MATERIALS[colors[name]]
                mat.diffuse_color = (*color, alpha)
                mat.node_tree.nodes.get('Principled BSDF').inputs[
                    'Alpha'
                ].default_value = alpha
    return colors


def _north_panel(mesh, x, y, h, width, height, mat):
    """Outward face for inlays on opaque backing, in the library's +Y frame."""
    mesh.face(
        [
            (x + u * width, y, h + v * height)
            for u, v in ((-0.5, -0.5), (-0.5, 0.5), (0.5, 0.5), (0.5, -0.5))
        ],
        mat,
    )


def _north_lights(mesh, x, y, z, w, h, C, detail):
    # Pink tile separates a large central light from eight smaller ones.
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            _north_panel(
                mesh,
                x + i * w * 0.41,
                y,
                z + j * h * 0.42,
                w * (0.18 if i else 0.46),
                h * (0.16 if j else 0.39),
                C['libraryNorthPane'] if j else C['libraryGlass'],
            )
    if detail:
        mesh.box(x, y + 0.018, z, 0.048, 0.065, h * 0.39, C['libraryMullion'])


def north_screen(windows, frames, cx, z, C, detail):
    """Approx. 40 glass bays and six groups above in the 2024 library panorama."""
    trim, metal = C['libraryTrim'], C['libraryMullion']
    windows.box(cx, 27.02, z + 17, 24.8, 0.18, 13, C['libraryNorthGlazing'])
    # Darker sill bands are visible behind the continuous vertical grid.
    for level in (12.15, 16.08, 19.05, 22.90):
        _north_panel(windows, cx, 27.13, z + level, 24.8, 0.92, C['libraryNorthPane'])
    for i in range(-20, 21):
        x = cx + i * 0.62
        if detail:
            windows.box(x, 27.17, z + 17, 0.042, 0.13, 13, metal)
        else:
            _north_panel(windows, x, 27.21, z + 17, 0.055, 13, metal)
    for level in range(11, 24):
        _north_panel(windows, cx, 27.16, z + level, 24.8, 0.049, metal)
    # The outer legs continue to the canopy. The inner pair stop at the
    # lower rail. Each leaf covers 13 panes with a four-pane gap between.
    for side in (-1, 1):
        x = cx + side * 8.5 * 0.62
        frames.box(cx + side * 14.5 * 0.62, 27.28, z + 15.32, 0.58, 0.40, 9.74, trim)
        frames.box(cx + side * 2.5 * 0.62, 27.28, z + 17.92, 0.58, 0.40, 4.54, trim)
        for level in (15.96, 17.92, 19.88):
            frames.box(x, 27.28, z + level, 6.86, 0.40, 0.62, trim)
    if detail:
        for level in (12.1, 16.0, 19.94):
            for j in range(4):
                frames.box(
                    cx,
                    27.25,
                    z + level + (j - 1.5) * 0.31,
                    24.7,
                    0.065,
                    0.053,
                    C['metal'],
                )
    for i in range(6):
        _north_lights(
            frames, cx + (i - 2.5) * 3.15, 26.925, z + 25.13, 2.61, 1.74, C, detail
        )
    # Short paired ribs below the open roof. The outer clusters have two
    # extra blades each and meet the returns of the taller wing cornices.
    frames.box(cx, 26.52, z + 30.73, 25.5, 3.05, 0.54, trim)
    frames.box(cx, 26.67, z + 31.09, 26.0, 3.72, 0.18, trim)
    for i in range(-3, 4):
        x = cx + i * 3.34
        frames.box(x, 26.44, z + 29.10, 0.61, 1.87, 2.76, C['libraryStone'])
        offsets = (-0.60, -0.20, 0.20, 0.60) if abs(i) == 3 else (-0.20, 0.20)
        for dx in offsets:
            frames.box(x + dx, 27.41, z + 29.0, 0.32, 0.56, 2.99, trim)


def tapered_piers(cx, face, z, C, north, detail):
    mesh = Mesh()
    stone, trim = C['libraryAshlar'], C['libraryTrim']
    inner, foot, head, depth, top = (
        (12.15, 22.65, 19.50, 4.6, 22.25) if north else (9.5, 19.75, 17.6, 3.52, 24.35)
    )
    outward = 1 if north else -1
    for side in (-1, 1):

        def corners(width, level):
            x0, x1 = sorted([cx + side * inner, cx + side * width])
            y0, y1 = sorted([face - outward * 0.20, face + outward * depth])
            return [
                (x0, y0, z + level),
                (x1, y0, z + level),
                (x1, y1, z + level),
                (x0, y1, z + level),
            ]

        low, high = corners(foot, 0), corners(head, top)
        mesh.face(low[::-1], stone)
        mesh.face(high, stone)
        for i in range(4):
            mesh.face([low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]], stone)
        x = cx + side * (inner + head) / 2
        width = head - inner
        front = face + outward * depth
        crown_height = 4.7 if north else 2.5
        mesh.box(
            x,
            face + outward * depth / 2,
            z + top + crown_height / 2,
            width,
            depth,
            crown_height,
            C['libraryTile'] if north else stone,
        )
        if north:
            # The grille sits against the inner corner. The outer part of
            # the crown carries the three slit windows of the reading wing.
            _north_lights(
                mesh, cx + side * 13.96, front + 0.035, z + 25.0, 2.70, 2.47, C, detail
            )
            for level in (3.75, 7.35):
                for offset in (15.45, 20.30):
                    _north_panel(
                        mesh,
                        cx + side * offset,
                        front + 0.02,
                        z + level,
                        1.12,
                        2.25,
                        C['libraryRibbon'],
                    )
                    if detail:
                        _north_panel(
                            mesh,
                            cx + side * offset,
                            front + 0.04,
                            z + level + 0.37,
                            1.12,
                            0.06,
                            C['libraryMullion'],
                        )
            if detail:
                for level in (12.76, 17.05, 21.34):
                    for y in (33.26, 35.84):
                        xx = cx + side * (inner - 0.035)
                        mesh.box(xx, y, z + level, 0.09, 0.89, 1.96, C['libraryRibbon'])
                        mesh.box(
                            xx - side * 0.06,
                            y,
                            z + level + 0.4,
                            0.065,
                            0.90,
                            0.065,
                            C['libraryMullion'],
                        )
        else:
            for col in range(3):
                xx = x + (col - 1) * width / 3.35
                for row in range(2):
                    mesh.box(
                        xx,
                        front + outward * 0.025,
                        z + top + (row + 0.55) * crown_height / 2,
                        width * 0.21,
                        0.09,
                        crown_height * 0.32,
                        C['libraryRibbon'],
                    )
            # Thin flared lid, with a real underside at the side and rear.
            lid = top + crown_height
            for level, extra, height in (
                (0.13, 0.9, 0.26),
                (0.44, 3.7, 0.36),
                (0.72, 6.1, 0.20),
            ):
                mesh.box(
                    x,
                    face + outward * depth / 2,
                    z + lid + level,
                    width + extra,
                    depth + extra,
                    height,
                    trim,
                )
        if north:
            # Three square bosses below the pierced attic in the frontal view.
            for j in (-1, 0, 1):
                xx, h = x + j * 1.9, z + top - 0.76
                if detail:
                    rim = [
                        (xx + u, front - 0.01, h + v)
                        for u, v in (
                            (-0.28, -0.28),
                            (-0.28, 0.28),
                            (0.28, 0.28),
                            (0.28, -0.28),
                        )
                    ]
                    for i in range(4):
                        mesh.face([rim[i - 1], rim[i], (xx, front + 0.21, h)], trim)
                else:
                    _north_panel(mesh, xx, front + 0.03, h, 0.56, 0.56, trim)
        elif detail:
            for j in range(3):
                mesh.box(
                    x + (j - 1) * 1.7,
                    front + outward * 0.05,
                    z + top - 0.7,
                    0.55,
                    0.13,
                    0.56,
                    trim,
                )
    return mesh


def north_crowns(cx, z, C, detail):
    mesh = Mesh()
    trim, stone, glass = C['libraryTrim'], C['libraryStone'], C['libraryNorthGlazing']
    roof = 27.2
    for side in (-1, 1):
        x = cx + side * 25.4
        back = 35.89 if side < 0 else 36.82
        # Continuous bearing course cantilevers from the mapped structural roof.
        for y in (26.4, 36.5):
            mesh.box(x, y - 0.48, z + roof - 0.27, 25.0, 2.32, 0.54, stone)
            for dx in (-11.6, -5.8, 0, 5.8, 11.6):
                mesh.box(x + dx, y, z + roof + 0.88, 0.58, 0.66, 1.76, trim)
        # The 2025 overhead shows open cells behind the broad perimeter coping.
        for edge in (-1, 1):
            mesh.box(x, 33.4 + edge * 6.60, z + roof + 1.89, 27.2, 2.25, 0.34, stone)
            mesh.box(x, 33.4 + edge * 6.60, z + roof + 2.13, 28.0, 2.8, 0.20, trim)
            mesh.box(x + edge * 12.9, 33.4, z + roof + 2.02, 2.2, 12.2, 0.38, trim)
        for dx in (-8.3, -4.15, 0, 4.15, 8.3):
            mesh.box(x + dx, 33.4, z + roof + 1.98, 0.43, 12.5, 0.37, trim)
        mesh.box(x, 33.4, z + roof + 1.98, 25.0, 0.40, 0.37, trim)
        # The wing steps back from the pier on the west. Return the three
        # narrow bands over that step, right up to the corner grille.
        inner, joint, outer = 15.75, 21.20, 37.70
        for start, end, front in ((inner, joint, 37.25), (joint, outer, back + 0.43)):
            mid = cx + side * (start + end) / 2
            width = end - start
            if start == inner:
                mesh.box(
                    mid,
                    (front + back) / 2 - 0.09,
                    z + 24.47,
                    width,
                    front - back - 0.18,
                    4.44,
                    C['libraryTile'],
                )
            for i in range(3):
                h = z + 23.6 + 1.14 * i
                mesh.box(mid, (front + back) / 2, h, width, front - back, 0.65, glass)
                mesh.box(
                    mid,
                    (front + back) / 2 + 0.14,
                    h - 0.52,
                    width,
                    front - back + 0.31,
                    0.30,
                    stone,
                )
                for j in range(1, round(width / 1.65)):
                    xx = cx + side * (end - j * 1.65)
                    if detail:
                        mesh.box(
                            xx, front + 0.03, h, 0.075, 0.09, 0.66, C['libraryMullion']
                        )
                    else:
                        _north_panel(
                            mesh, xx, front + 0.075, h, 0.11, 0.66, C['libraryMullion']
                        )
    return mesh


def _north_hall(m, cx, z, C, detail):
    """Wrap the two projecting reading rooms around the recessed glazed doors."""
    stone, frame = C['libraryAshlar'], C['libraryMullion']
    dark, glass = C['libraryMullion'], C['libraryRibbon']

    def bars(x, y, width, bottom, top, count, side=0):
        # The opaque glazing provides the backing. Only the exposed faces of
        # the glazing bars are needed, including on the inward-facing returns.
        def strip(u, v, low, high, offset):
            points = []
            for t, h in ((u, low), (u, high), (v, high), (v, low)):
                if side:
                    points.append((x - side * offset, y + side * t, z + h))
                else:
                    points.append((x + t, y + offset, z + h))
            m.face(points, dark)

        r = 0.032 if detail else 0.051
        for i in range(1, count):
            t = width * (i / count - 0.5)
            strip(t - r, t + r, bottom, top, 0.015)
        for f in (0.42, 0.72):
            h = bottom + f * (top - bottom)
            strip(-width / 2, width / 2, h - r, h + r, 0.028)

    # Back wall. The dark sidelights and fanlight surround the 6.60 m door
    # specified separately; stop the clerestory bars at the stone spandrel.
    m.box(cx, 27.06, z + 8.31, 24.75, 0.32, 2.62, glass)
    bars(cx, 27.22, 11.45, 7, 9.62, 12)
    for side in (-1, 1):
        x = cx + side * 8.8
        # Stone sill, continuous lintel and ceiling return. Recess both
        # panes behind the outer faces, leaving a solid corner downstairs.
        for low, high in ((1.20, 2.80), (5.54, 7.0)):
            m.box(x, 28.64, z + (low + high) / 2, 6.15, 2.84, high - low, stone)
        # The clerestory returns into the lightwell without a solid lid.
        m.box(x, 29.91, z + 9.50, 6.15, 0.30, 0.30, stone)
        for offset in (-2.8, 2.8):
            m.box(x + offset, 29.79, z + 4.17, 0.55, 0.54, 2.74, stone)
        for low, high, width, panes in ((2.80, 5.54, 5.05, 5), (7.0, 9.35, 5.85, 6)):
            mid = z + (low + high) / 2
            m.box(x, 29.85, mid, 5.85, 0.12, high - low, glass)
            m.box(x - side * 2.90, 28.505, mid, 0.05, 2.57, high - low, glass)
            bars(x, 29.91, width, low, high, panes)
            bars(x - side * 2.925, 28.565, 2.69, low, high, 3, side)
            if detail:
                m.box(x, 29.94, z + low + 0.035, width, 0.14, 0.07, frame)
                m.box(x - side * 2.88, 28.565, z + low + 0.035, 0.16, 2.69, 0.07, frame)
        m.box(cx + side * 5.52, 27.68, z + 5.41, 0.71, 0.92, 8.42, stone)
    if detail:
        # Keep the thin joints in the spandrel in the shadow of the lintel.
        for row in range(3):
            joints = [-5.18, *(i * 0.74 for i in range(-6 + row % 2, 7, 2)), 5.18]
            for left, right in zip(joints, joints[1:]):
                m.box(
                    cx + (left + right) / 2,
                    27.22,
                    z + 5.65 + 0.54 * row,
                    right - left - 0.014,
                    0.042,
                    0.526,
                    stone,
                )


def _north_column(m, x, y, z, C, detail, foot):
    # Revolve a continuous stone profile. The mouldings share rings with
    # the shaft instead of closing every short drum with two hidden caps.
    profile = [(foot, 0.79), (foot + 0.115, 0.79), (foot + 0.16, 0.73)]
    if detail:
        profile += [
            (foot + 0.20, 0.68),
            (foot + 0.28, 0.68),
            (foot + 0.32, 0.74),
            (foot + 0.38, 0.74),
        ]
    profile.append((foot + 0.38, 0.57))
    shaft = len(profile)
    profile.append((9.38, 0.49))
    if detail:
        profile += [(9.38, 0.56), (9.435, 0.56), (9.495, 0.62)]
    profile += [(9.50, 0.68), (9.62, 0.68)]
    count = 20 if detail else 10
    circle = [
        (math.cos(i * math.tau / count), math.sin(i * math.tau / count))
        for i in range(count)
    ]
    previous = None
    for index, (h, r) in enumerate(profile):
        ring = [(x + u * r, y + v * r, z + h) for u, v in circle]
        if previous:
            finish = C['libraryColumn'] if index == shaft else C['libraryLimestone']
            for i in range(count):
                m.face(
                    [previous[i - 1], previous[i], ring[i], ring[i - 1]],
                    finish,
                )
        else:
            m.face(ring[::-1], C['libraryStone'])
        previous = ring


def north_portico(spec, z, C, detail):
    """North entrance, as seen from the plaza and under the 2022 skylight."""
    m = Mesh()
    stone, trim = C['libraryAshlar'], C['libraryTrim']
    cx = spec['centerX']
    ground = spec['landingHeight']
    upper = ground + INNER_LIFT
    _north_hall(m, cx, z, C, detail)
    m.box(cx, 37.80, z + 10.04, 44.4, 2.45, 0.85, stone)
    m.box(cx, 27.61, z + 10.04, 25.4, 1.15, 0.85, trim)
    for side in (-1, 1):
        m.box(cx + side * 15.9, 32.6, z + 10.03, 12.4, 9.2, 0.82, stone)
        m.box(cx + side * 9.95, 32.6, z + 9.74, 0.45, 8.7, 0.64, trim)
        # The 2020 elevation shows three projecting courses at either end.
        x = cx + side * 19.92
        m.box(x, 37.94, z + 10.67, 4.42, 2.38, 0.56, C['libraryCourtStone'])
        for j in range(3):
            m.box(x, 37.95, z + 9.995 + j * 0.411, 4.66, 2.76, 0.35, stone)
        for i in range(1, 5):
            _north_column(
                m,
                cx + side * i * 4.48,
                FRONT_ROW,
                z,
                C,
                detail,
                ground if i < 3 else upper,
            )
        _north_column(m, cx + side * 4.48, BACK_ROW, z, C, detail, upper)
    m.box(cx, BACK_ROW, z + 9.95, 19.7, 1.40, 0.68, trim)
    # Downlights are spaced within the clear bays, below the two beams.
    for y, seat in ((37.8, 9.615), (BACK_ROW, 9.61)):
        for offset in (-11.2, -6.72, -2.24, 2.24, 6.72, 11.2):
            if abs(offset) > 9 and y == BACK_ROW:
                continue
            if detail:
                m.cylinder(
                    cx + offset,
                    y,
                    z + seat - 0.018,
                    0.162,
                    0.048,
                    C['libraryMullion'],
                    12,
                )
            m.cylinder(
                cx + offset,
                y,
                z + seat - 0.046,
                0.121,
                0.017,
                C['libraryReadingLamp'],
                10 if detail else 6,
            )
    for j in range(13):
        x = cx - 9.6 + j * 1.6
        m.box(x, 32.45, z + 10.17, 0.11, 8.45, 0.23, C['libraryMullion'])
    m.box(cx, 32.45, z + 10.28, 19.2, 8.43, 0.06, C['librarySkylight'])
    for y in (29.1, 32.4, 36.3):
        m.box(cx, y, z + 10.15, 19.7, 0.16, 0.30, trim)
    if detail:
        for side in (-1, 1):
            for j in range(7):
                m.box(
                    cx + side * 11.17,
                    28.65 + 1.23 * j,
                    z + 9.50,
                    2.02,
                    0.24,
                    0.28,
                    trim,
                )
        for j in range(-23, 24):
            m.box(cx + j * 0.74, 39.03, z + 10.07, 0.724, 0.044, 0.755, stone)
    return m


def wing_wall(a, b, length, angle, nx, ny, h, floors, z, C, detail, kind):
    """Reading-room ribbons, pierced middle bays, or the two-storey entrance base."""
    mesh = Mesh()
    # Order from the outside end of the wing towards the building center.
    if abs(a[0]) < abs(b[0]):
        a, b = b, a
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    tile, stone, glass, trim = (
        C[k] for k in ('libraryTile', 'libraryStone', 'libraryRibbon', 'libraryTrim')
    )
    bright = C['libraryNorthGlazing'] if kind.startswith('north') else glass

    def box(t, out, level, w, depth, height, mat):
        # The flush inlays have no side faces in either LOD.
        flat = depth == 0 or (not detail and depth <= 0.24)
        # The +X footprint sits 0.885 m farther forward than its opposite.
        # Return only its last window bay behind the battered pier. Keep
        # the existing grid axes and a solid exposed jamb at the step.
        if kind == 'north-front' and a[0] > 0:
            pier_foot_x = -0.55 + 22.65
            joint = (pier_foot_x - a[0]) / dx
            left, right = t - w / 2, t + w / 2
            if right > joint:
                if left < joint:
                    emit_box(
                        (left + joint) / 2,
                        out,
                        level,
                        joint - left,
                        depth,
                        height,
                        mat,
                        flat,
                    )
                start = max(left, joint)
                emit_box(
                    (start + right) / 2,
                    out * 0.20,
                    level,
                    right - start,
                    depth * 0.20,
                    height,
                    mat,
                    flat,
                )
                return
        emit_box(t, out, level, w, depth, height, mat, flat)

    def emit_box(t, out, level, w, depth, height, mat, flat):
        if flat:
            # A pane/engraving on an opaque backing only needs its outward face.
            centre = (
                a[0] + dx * t + nx * (out + depth / 2),
                a[1] + dy * t + ny * (out + depth / 2),
            )
            verts = [
                (
                    centre[0] + dx * j * w / 2,
                    centre[1] + dy * j * w / 2,
                    z + level + k * height / 2,
                )
                for j, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ]
            mesh.face(verts if dy * nx - dx * ny > 0 else verts[::-1], mat)
            return
        mesh.box(
            a[0] + dx * t + nx * out,
            a[1] + dy * t + ny * out,
            z + level,
            w,
            depth,
            height,
            mat,
            angle,
        )

    def ribbon(left, right, floor, pitch, mat, out):
        width = right - left
        mid = (left + right) / 2
        height = (0.53 if kind == 'south-front' else 0.56) * pitch
        box(mid, out, floor + pitch * 0.64, width, 0.12, height, mat)
        if detail or north:
            count = max(1, round(width / (1.30 if detail else 1.65)))
            if north and mat == bright:
                # Distinct adjacent panes and their transoms remain visible on the
                # frontal wings in both the gallery and the completed-work view.
                for j in range(1, count, 4):
                    box(
                        left + (j + 0.5) * width / count,
                        out + 0.073,
                        floor + pitch * 0.64,
                        width / count - 0.11,
                        0.036,
                        height,
                        C['libraryNorthPane'],
                    )
            frame = 0.072 if detail else 0.115
            for j in range(1, count):
                box(
                    left + width * j / count,
                    out + 0.125,
                    floor + pitch * 0.64,
                    frame,
                    0.08,
                    height,
                    C['libraryMullion'],
                )
            box(
                mid,
                out + 0.129,
                floor + pitch * 0.79,
                width,
                0.065,
                frame,
                C['libraryMullion'],
            )

    def lattice(left, right, base, pitch, count, out):
        unit = (right - left) / count
        for j in range(count):
            t = left + (j + 0.5) * unit
            # A large central light is surrounded by shallow apertures. Solid
            # tile remains between the groups even in the distant model.
            clear = 0.40 * unit
            box(t, out, base + 0.62 * pitch, clear, 0.14, 0.29 * pitch, bright)
            for side in (-1, 1):
                for row in (0.47, 0.68, 0.88):
                    box(
                        t + side * unit * 0.33,
                        out,
                        base + row * pitch,
                        0.13 * unit,
                        0.14,
                        0.12 * pitch,
                        bright,
                    )
            if detail:
                for row in (0.38, 0.88):
                    box(t, out, base + row * pitch, clear, 0.14, 0.105 * pitch, bright)
                box(
                    t,
                    out + 0.10,
                    base + 0.62 * pitch,
                    0.065,
                    0.08,
                    0.29 * pitch,
                    C['libraryMullion'],
                )

    pitch = h / floors
    if kind == 'north-front':
        length -= 6.65
    north = kind.startswith('north')
    flank = kind.endswith('pierced')
    # At the south porticoes two storeys share a shadowed glazed rear wall.
    base_h = (1 if north else 2) * pitch
    if flank:
        court_gallery = north and ny < -0.99 and a[1] < 1
        landing = 0.0
        if court_gallery:
            platform, landing = side_gallery(a, b, length, angle, nx, ny, z, C, detail)
            mesh.extend(platform)
        if north or ny > 0:
            box(length / 2, 0.14, base_h / 2, length - 0.12, 0.20, base_h, stone)
            ribbon(0.06 * length, 0.94 * length, 0, base_h, glass, 0.31)
        for i in range(4):
            t = (i + 0.55) * length / 4.15
            if court_gallery:
                t = 0.9 + i * (length - 2.6) / 3
            mesh.cylinder(
                a[0] + dx * t + nx * 1.35,
                a[1] + dy * t + ny * 1.35,
                z + (base_h + landing) / 2,
                0.48,
                base_h - landing,
                stone,
                20 if detail else 10,
            )
        box(length / 2, 0.78, base_h + 0.03, length, 1.85, 0.46, tile)
    else:
        box(length / 2, 0.15, base_h / 2, length, 0.24, base_h, stone)
        for f in range(1 if north else 2):
            for j in range(max(2, round(length / 3.1))):
                count = max(2, round(length / 3.1))
                box(
                    (j + 0.5) * length / count,
                    0.34,
                    (f + 0.52) * pitch,
                    1.0,
                    0.12,
                    0.49 * pitch,
                    glass,
                )
    for f in range(1 if north else 2, floors):
        floor = f * pitch
        if kind in ('north-front', 'north-turn') and f == floors - 1:
            if kind == 'north-turn':
                for i in range(3):
                    box(length / 2, 0.30, 23.6 + 1.14 * i, length, 0.40, 0.65, bright)
                    box(length / 2, 0.42, 23.08 + 1.14 * i, length, 0.66, 0.30, stone)
            continue
        # The solid projecting slab returns on the exposed end of each ribbon.
        out = 1.55 if flank else 0.65
        box(length / 2, out / 2, floor + pitch * 0.50, length, out, pitch, tile)
        if flank:
            if f == (1 if north else 2):
                lattice(length * 0.04, length * 0.96, floor, pitch, 5, out + 0.075)
            else:
                split = length * (0.30 if f >= floors - 5 else 0.46)
                ribbon(0, split, floor, pitch, bright, out + 0.075)
                end = length if f >= floors - 5 else length * 0.83
                lattice(
                    split,
                    end,
                    floor,
                    pitch,
                    max(2, round((end - split) / 3.1)),
                    out + 0.075,
                )
                if end < length:
                    ribbon(end, length, floor, pitch, bright, out + 0.075)
        else:
            ribbon(
                0,
                length,
                floor,
                pitch,
                C['libraryLobbyGlass'] if not north and f < 5 else bright,
                out + 0.075,
            )
        # On the north-front ribbons the pale fret turns the corner and
        # repeats under each reading-room window (Hualan oblique photograph).
        fret = kind in ('north-front', 'north-turn')
        band = floor + 0.24 * pitch
        box(
            length / 2,
            out + 0.07,
            band,
            length,
            0.18,
            0.57 if fret else 0.32,
            C['libraryInlay'],
        )
        if detail:
            units = max(1, round(length / (1.83 if fret else 2.45)))
            unit = length / units
            for j in range(units):
                t = (j + 0.5) * unit
                if not fret:
                    box(t, out + 0.172, band, unit * 0.78, 0.035, 0.065, tile)
                    continue
                for y in (-0.20, 0.20):
                    box(t, out + 0.18, band + y, unit - 0.08, 0, 0.068, trim)
                for side in (-1, 1):
                    box(
                        t + side * (unit / 2 - 0.074),
                        out + 0.18,
                        band,
                        0.068,
                        0,
                        0.332,
                        trim,
                    )
                box(t, out + 0.18, band, unit - 0.49, 0, 0.068, trim)
    return mesh


def end_door(a, b, length, angle, nx, ny, z, C, detail):
    """The small canopy on the low wall, visible on both ends from the west aerial."""
    m = Mesh()
    x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2

    def block(out, level, w, dep, h, mat):
        m.box(x + nx * out, y + ny * out, z + level, w, dep, h, mat, angle)

    block(0.40, 1.67, 2.0, 0.30, 3.08, C['libraryLobbyGlass'])
    block(0.55, 3.27, 2.52, 0.48, 0.20, C['libraryStone'])
    block(1.05, 4.12, 7.4, 2.16, 0.22, C['libraryStone'])
    block(1.07, 4.27, 7.65, 2.26, 0.10, C['libraryTrim'])
    for sign in (-1, 1):
        dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        m.box(
            x + sign * 2.75 * dx + nx * 0.45,
            y + sign * 2.75 * dy + ny * 0.45,
            z + 4.68,
            0.24,
            0.44,
            0.86,
            C['libraryTrim'],
            angle,
        )
    if nx > 0.99:
        # E-road shows warm double doors in a dark recess and a thin
        # stepped soffit. Keep the existing canopy and doorway stations.
        for sign in (-1, 1):

            def jamb(t, out, h, width, depth, height, mat):
                m.box(
                    x + sign * t * dx + nx * out,
                    y + sign * t * dy + ny * out,
                    z + h,
                    width,
                    depth,
                    height,
                    C[mat],
                    angle,
                )

            jamb(0.455, 0.585, 1.43, 0.884, 0.097, 2.57, 'wood')
            jamb(0.961, 0.53, 1.65, 0.115, 0.34, 3.16, 'libraryLimestone')
            jamb(0.102, 0.683, 1.45, 0.046, 0.13, 0.51, 'metal')
            jamb(2.87, 1.01, 3.89, 0.25, 1.98, 0.27, 'libraryStone')
            if detail:
                jamb(0.445, 0.642, 1.46, 0.032, 0.03, 2.43, 'libraryMullion')
        block(0.59, 2.75, 1.84, 0.17, 0.105, C['libraryMullion'])
        block(1.22, 3.98, 7.19, 1.61, 0.093, C['libraryLimestone'])
    return m


def west_roof_lanterns(z, C, detail):
    m = Mesh()
    # Two axes on the outer row and one inset toward the main roof.
    for x, y in ((-54.7, 6.2), (-54.7, 14.6), (-47.1, 7.6)):
        m.cylinder(x, y, z + 27.57, 2.25, 0.72, C['libraryStone'], 20 if detail else 12)
        base = z + 27.93
        sectors = 20 if detail else 12
        for ring in range(4):

            def point(j, r):
                lat = r * math.pi / 8
                ang = 2 * math.pi * j / sectors
                return (
                    x + 2.25 * math.cos(lat) * math.cos(ang),
                    y + 2.25 * math.cos(lat) * math.sin(ang),
                    base + 1.48 * math.sin(lat),
                )

            for j in range(sectors):
                coords = [point(j, ring), point(j + 1, ring), point(j + 1, ring + 1)]
                if ring < 3:
                    coords.append(point(j, ring + 1))
                m.face(coords, C['libraryTrim'])
    return m


def south_shell(part, z, colors):
    """Open three double-height pockets in actual mesh walls, retaining the footprint."""
    m = Mesh()
    tile, stone, soffit, glass = (
        colors[k]
        for k in ('libraryTile', 'libraryStone', 'libraryTrim', 'libraryLobbyGlass')
    )
    h = part['height']
    for poly, indices in zip(part['polygons'], part['triangles']):
        flat = [p for ring in poly for p in ring[:-1]]
        for j in range(0, len(indices), 3):
            m.face([(*flat[k], z + h) for k in indices[j : j + 3]], colors['paleRoof'])
        for ring in poly:
            for a, b in zip(ring, ring[1:]):
                x0, y0 = a
                x1, y1 = b
                mid_y = (y0 + y1) / 2
                main = mid_y < -35 and abs(x1 - x0) > 60
                side = -28.1 < mid_y < -27.3 and abs(x1 - x0) > 17

                def plane(t, depth, level):
                    return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + depth, z + level)

                def quad(start, end, low, high, depth, mat):
                    m.face(
                        [
                            plane(start, depth, low),
                            plane(end, depth, low),
                            plane(end, depth, high),
                            plane(start, depth, high),
                        ],
                        mat,
                    )

                if not (main or side):
                    quad(0, 1, 0, h, 0, tile)
                    continue
                lo, hi = (
                    sorted(((x - x0) / (x1 - x0) for x in (-7.7, 11.3)))
                    if main
                    else (0.07, 0.93)
                )
                sill, lintel, depth = (BASE, 10.4, 3.6) if main else (0.72, 8.73, 3.05)
                quad(0, lo, 0, h, 0, tile)
                quad(hi, 1, 0, h, 0, tile)
                quad(lo, hi, 0, sill, 0, stone)
                quad(lo, hi, lintel, h, 0, tile)
                if main:
                    left, right = sorted(
                        (CENTRE + s * DOOR_HALF - x0) / (x1 - x0) for s in (-1, 1)
                    )
                    pane = colors['libraryDoorPane']
                    quad(lo, left, sill, lintel, depth, pane)
                    quad(right, hi, sill, lintel, depth, pane)
                    quad(left, right, HEAD, lintel, depth, pane)
                    hall_floor(m, plane, lo, hi, depth, z, colors)
                else:
                    quad(lo, hi, sill, lintel, depth, glass)
                for level, mat in (
                    (sill, colors['libraryTread'] if main else stone),
                    (lintel, soffit),
                ):
                    face = [
                        plane(lo, 0, level),
                        plane(hi, 0, level),
                        plane(hi, depth, level),
                        plane(lo, depth, level),
                    ]
                    m.face(face if (x1 > x0) == (level == sill) else face[::-1], mat)
                for t in (lo, hi):
                    jamb = [
                        plane(t, 0, sill),
                        plane(t, depth, sill),
                        plane(t, depth, lintel),
                        plane(t, 0, lintel),
                    ]
                    m.face(jamb if (x1 > x0) == (t == lo) else jamb[::-1], stone)
                width = abs(x1 - x0) * (hi - lo)
                for i in range(1, max(2, round(width / 1.65))):
                    t = lo + (hi - lo) * i / max(2, round(width / 1.65))
                    x, y, _ = plane(t, depth - 0.07, sill)
                    low = HEAD if main and abs(x - CENTRE) < DOOR_HALF else sill
                    m.box(
                        x,
                        y,
                        z + (low + lintel) / 2,
                        0.07,
                        0.08,
                        lintel - low,
                        colors['libraryMullion'],
                    )
                for f in (0.335, 0.64, 0.85) if main else (0.15, 0.64, 0.85):
                    x, y, _ = plane((lo + hi) / 2, depth - 0.06, sill)
                    m.box(
                        x,
                        y,
                        z + sill + (lintel - sill) * f,
                        width,
                        0.08,
                        0.08,
                        colors['libraryMullion'],
                    )
    return m
