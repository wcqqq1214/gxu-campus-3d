"""College elevations registered to their mapped walls and documented viewpoints."""

import math

from campus_offices.faculty import animal as reproduction_institute
from geometry import Mesh

MEDICINE = 'way/759096577'
SPORTS_WING = 'way/948683813'
LIFE = 'relation/12874251'
LAB = 'relation/20369638'
HALL = 'way/1502723420'
EAST_GYM = 'way/759193120'
REPRODUCTION_INSTITUTE = 'way/880036336'


def wall_frame(ring, edge):
    """Return midpoint and tangent. Local -Y always faces the street."""
    a, b = ring[edge : edge + 2]
    if sum(p[0] * q[1] - p[1] * q[0] for p, q in zip(ring, ring[1:])) < 0:
        a, b = b, a
    return (
        (a[0] + b[0]) / 2,
        (a[1] + b[1]) / 2,
        math.atan2(b[1] - a[1], b[0] - a[0]),
        math.dist(a, b),
    )


def attach(mesh, wall, frame, z):
    x, y, angle, _ = frame
    wall.rotate_z(0, 0, angle)
    wall.v = [(x + u, y + v, z + h) for u, v, h in wall.v]
    mesh.extend(wall)


def pane(m, x, h, w, height, C, detail, *, bars=False):
    m.box(x, -0.075, h, w, 0.12, height, C['glass'])
    if detail:
        for i in range(-2, 3) if bars else (0,):
            m.box(x + i * w / 6, -0.155, h, 0.045, 0.06, height, C['metal'])
        for i in (-1, 0, 1):
            m.box(x, -0.155, h + i * height / 4, w, 0.06, 0.045, C['metal'])


def medicine(b, z, C, detail):
    """North barred court, south access gallery and the hipped T junction."""
    m = Mesh()
    ring = b['polygons'][0][0]
    tile, iron = C['Office tile'], C['fenceIron']
    cream = C['Office cream']
    # civic.structures already supplies the main hip. Continue its ridge to
    # the cross wing and weather the exposed edges with a projecting fascia.
    ridge = z + 12.65
    eave = z + 9.96
    for y in (-486.84, -476.26):
        m.box(534.55, y, z + 9.81, 31.55, 0.57, 0.32, cream)
        m.box(534.55, y, z + 9.995, 31.68, 0.66, 0.10, tile)
    m.line((522.55, -481.55, ridge), (546.62, -481.55, ridge), 0.116, tile, 8)
    for x, top in ((519.05, 522.55), (550.12, 546.62)):
        for y in (-486.84, -476.26):
            m.line((x, y, eave), (top, -481.55, ridge), 0.085, tile, 6)
    hip = Mesh()
    hip.roof(555.34, -479.46, eave - 0.045, 23.34, 11.16, 2.59, tile)
    hip.rotate_z(555.34, -479.46, math.pi / 2)
    m.extend(hip)
    m.line((555.34, -485.55, z + 12.50), (555.34, -473.37, z + 12.50), 0.12, tile, 8)
    for y, peak in ((-491.13, -485.53), (-467.79, -473.39)):
        for x in (549.76, 560.92):
            m.line((x, y, eave - 0.045), (555.34, peak, z + 12.50), 0.084, tile, 6)
    m.roof(562.65, -486.70, z + 9.928, 4.82, 8.78, 1.24, tile)
    for edge in (0, 2, 4, 5, 6, 7, 8, 9):
        fr = wall_frame(ring, edge)
        local = Mesh()
        width = fr[3]
        # A deeper fascia on the gable returns laps the long eaves.
        end_wall = edge in (5, 7, 9)
        local.box(0, -0.12, 9.75, width + 0.41, 0.52, 0.35 if end_wall else 0.31, cream)
        local.box(
            0,
            -0.091,
            0.20,
            width - 0.022,
            0.20,
            0.51 if end_wall else 0.48,
            C['Office base'],
        )
        count = max(1, int(width / 4))
        for j in range(count):
            x = width * ((j + 0.5) / count - 0.5)
            for floor in range(3):
                h = (floor + 0.56) * 3.3
                local.box(x, -0.146, h - 0.954, 2.37, 0.36, 0.125, C['Office stone'])
                for dh in (-0.24, 0.49):
                    local.face(
                        [
                            (x + u, -0.29, h + dh + v)
                            for u, v in (
                                (-1.05, 0),
                                (1.05, 0),
                                (1.05, 0.045),
                                (-1.05, 0.045),
                            )
                        ],
                        C['metal'],
                    )
                if detail:
                    for n in (-3, -2, -1, 1, 2, 3):
                        u = x + 0.263 * n
                        local.face(
                            [
                                (u + du, -0.312, h + dv)
                                for du, dv in (
                                    (-0.014, -0.91),
                                    (0.014, -0.91),
                                    (0.014, 0.91),
                                    (-0.014, 0.91),
                                )
                            ],
                            C['metal'],
                        )
        attach(m, local, fr, z)

    # The measured central three stacks are supplied afterwards by civic.
    # Its cut removes the continuous host face, including both end bays.
    def north(a, c, lo, hi, y, mat):
        m.face([(c, y, z + lo), (a, y, z + lo), (a, y, z + hi), (c, y, z + hi)], mat)

    north(519.035, 550.18, -0.5, 9.91, -476.35, cream)
    for left, right in ((519.035, 527.81), (538.82, 550.18)):
        north(left, right, -0.15, 0.46, -476.014, C['Office base'])
    for x in (521.18, 525.05, 541.07, 545.12, 548.68):
        for k in range(3):
            mid = 1.99 + 3.18 * k
            lo, hi = mid - 0.82, mid + 0.82
            north(x - 0.82, x + 0.82, lo, hi, -476.19, C['Office opening'])
            for side in (-1, 1):
                m.box(x + side * 0.867, -476.19, z + mid, 0.094, 0.34, 1.67, cream)
            north(
                x - 0.81,
                x + 0.81,
                hi - 0.45,
                hi - 0.39,
                -476.104,
                C['Office frame'],
            )
            north(x - 0.034, x + 0.034, lo, hi, -476.109, C['Office frame'])
            y = -475.99
            m.box(x, y - 0.087, z + lo - 0.059, 1.86, 0.39, 0.116, C['Office stone'])
            for j in range(1, 10 if detail else 5):
                u = x - 0.82 + 1.64 * j / (10 if detail else 5)
                north(u - 0.014, u + 0.014, lo, hi, y, C['metal'])
            for h in (lo + 0.52, lo + 1.05):
                north(x - 0.82, x + 0.82, h, h + 0.032, y + 0.012, C['metal'])
    # The north photograph shows pairs either side of vertical drain lines.
    for x, floors in ((523.07, (0,)), (543.08, (0, 1))):
        y = -475.93
        m.cylinder(x, y, z + 4.93, 0.066, 9.45, C['gateStone'], 8)
        for floor in floors:
            h = z + 1.31 + 3.18 * floor
            for s in (-1, 1):
                u = x + s * 0.536
                m.box(u, y + 0.04, h, 0.77, 0.55, 0.56, C['paleRoof'])
                if detail:
                    m.line((u, y + 0.29, h), (u, y + 0.344, h), 0.207, C['metal'], 10)
                    m.line((u, y + 0.335, h), (u, y + 0.36, h), 0.067, cream, 8)

    # South photograph: single dark doors between barred windows at the
    # rear of the gallery. Retain the ordinary seven window centres.
    fr = wall_frame(ring, 1)
    wall = Mesh()
    L = fr[3]
    for k in range(3):
        h = 3.3 * k
        wall.box(0, -1.02, h + 0.063, L + 0.28, 2.14, 0.20, C['gateStone'])
        wall.box(0, -2.025, h - 0.033, L + 0.37, 0.27, 0.27, cream)
        for j in range(7):
            u = (j - 3) * L / 7
            wall.box(u, -0.183, h + 0.916, 2.34, 0.426, 0.11, C['Office stone'])
            for n in range(-3, 4):
                x = u + n * 0.26
                wall.face(
                    [
                        (x + du, -0.288, h + dh)
                        for du, dh in (
                            (-0.018, 0.96),
                            (0.018, 0.96),
                            (0.018, 2.73),
                            (-0.018, 2.73),
                        )
                    ],
                    C['metal'],
                )
            x = u - 1.64
            wall.box(x, -0.051, h + 1.373, 0.91, 0.135, 2.42, C['Office door'])
            for side in (-1, 1):
                wall.box(
                    x + side * 0.49,
                    -0.079,
                    h + 1.378,
                    0.074,
                    0.235,
                    2.46,
                    C['gateTrim'],
                )
            wall.box(x, -0.13, h + 2.22, 0.93, 0.053, 0.074, iron)
            if detail:
                wall.box(x + 0.31, -0.16, h + 1.18, 0.15, 0.08, 0.05, C['metal'])
        if k:
            for dh in (0.34, 0.58, 0.82, 1.06):
                wall.box(0, -2.057, h + dh, L - 0.23, 0.064, 0.061, iron)
            for j in range(14):
                wall.box(
                    (j - 6.5) * L / 14, -2.023, h + 0.615, 0.052, 0.072, 0.94, iron
                )
    for j in range(8):
        wall.box((j - 3.5) * L / 7, -1.913, 4.72, 0.414, 0.396, 10.42, cream)
    wall.box(0, -1.17, 9.815, L + 0.74, 2.53, 0.29, cream)
    wall.box(0, -2.34, 10.027, L + 0.83, 0.31, 0.15, tile)
    wall.face(
        [
            (-L / 2 - 0.37, -2.41, 10.09),
            (L / 2 + 0.37, -2.41, 10.09),
            (L / 2 + 0.37, -0.08, 10.31),
            (-L / 2 - 0.37, -0.08, 10.31),
        ],
        tile,
    )
    attach(m, wall, fr, z)
    return m


def sports_wing_shell(body, ring, z, depth, height, wall, roof):
    # Four-sided footprint. Leave the east face free down to grade for both doors.
    body.face([(x, y, z + height) for x, y in reversed(ring[:-1])], roof)
    for edge, (a, b) in enumerate(zip(ring, ring[1:])):
        top = z if edge == 1 else z + height
        body.face([(*b, z - depth), (*a, z - depth), (*a, top), (*b, top)], wall)


def sports_sash(wall, x, width, sill, head, C, detail):
    """Paired top-hung lights and fine horizontal grilles seen from the east."""
    h = head - sill
    half = width / 2
    wall.box(x, 0.20, (head + sill) / 2, width, 0.04, h, C['dark'])
    wall.box(x, 0.11, (head + sill) / 2, 0.055, 0.07, h, C['metal'])
    foot = sill + h * 0.24
    hinge = sill + h * 0.64
    for level in (foot, hinge):
        wall.box(x, 0.09, level, width, 0.065, 0.064, C['metal'])
    # Two awning sashes tilt out from their upper hinges.
    for mid in (x - half / 2, x + half / 2):
        left, right = mid - half / 2 + 0.026, mid + half / 2 - 0.026
        wall.face(
            [
                (left, -0.21, foot),
                (right, -0.21, foot),
                (right, 0.08, hinge),
                (left, 0.08, hinge),
            ],
            C['glass'],
        )
        wall.box(mid, -0.21, foot, right - left, 0.055, 0.058, C['metal'])
        if detail:
            for u in (left, right):
                wall.line((u, -0.21, foot), (u, 0.08, hinge), 0.022, C['metal'], 4)
    if detail:
        for n in range(1, 18):
            t = n / 18
            y = -0.24 + 0.29 * (t - 0.24) / 0.40 if 0.24 < t < 0.64 else 0.08
            wall.box(x, y, sill + t * h, width, 0.026, 0.026, C['metal'])


def sports_wing(b, z, C, detail):
    ring = b['polygons'][0][0]
    m = Mesh()
    frame = wall_frame(ring, 1)
    wall = Mesh()
    length = frame[3]
    bay = length / 6
    width = bay * 0.50
    plinth = 3.18
    sill, lower_head, upper_sill, head = 1.43, 4.28, 4.60, 7.40

    def panel(left, right, bottom, top, material):
        wall.face(
            [(left, 0, bottom), (right, 0, bottom), (right, 0, top), (left, 0, top)],
            material,
        )

    def reveal(left, right, bottom, top, depth, finish):
        # Jambs, threshold and soffit run back to the glazing plane.
        front = [(left, 0, bottom), (right, 0, bottom), (right, 0, top), (left, 0, top)]
        back = [(u, depth, h) for u, _, h in front]
        for i in range(4):
            j = (i + 1) % 4
            wall.face([front[i], front[j], back[j], back[i]], finish)

    for i in range(6):
        x = (i - 2.5) * bay
        left, right = x - width / 2, x + width / 2
        for a, e in ((x - bay / 2, left), (right, x + bay / 2)):
            panel(a, e, 0, plinth, C['pink'])
            panel(a, e, plinth, 8.6, C['white'])
        panel(left, right, head, 8.6, C['white'])
        reveal(left, right, upper_sill, head, 0.20, C['white'])
        sports_sash(wall, x, width, upper_sill, head, C, detail)
        # Narrow jambs tie both window banks together around the light cross-band.
        jamb_bottom = upper_sill if i in (0, 4) else sill
        for u in (left - 0.045, right + 0.045):
            wall.box(
                u,
                -0.025,
                (head + jamb_bottom) / 2,
                0.09,
                0.07,
                head - jamb_bottom,
                C['white'],
            )
        wall.box(x, -0.055, upper_sill - 0.035, width + 0.18, 0.13, 0.07, C['white'])

        if i in (0, 4):
            door_height, recess = 2.77, 0.46
            door_width = 2.59  # Estimated clear width of both mapped openings.
            dl, dr = x - door_width / 2, x + door_width / 2
            panel(left, dl, 0, door_height, C['pink'])
            panel(dr, right, 0, door_height, C['pink'])
            panel(left, right, door_height, plinth, C['pink'])
            panel(left, right, plinth, upper_sill, C['white'])
            reveal(dl, dr, 0, door_height, recess, C['pink'])
            wall.box(
                x,
                recess + 0.025,
                door_height / 2,
                door_width,
                0.05,
                door_height,
                C['dark'],
            )
            for offset in (-0.46, 0, 0.46):
                wall.box(
                    x + offset * door_width / 2,
                    recess - 0.04,
                    1.06,
                    0.055,
                    0.07,
                    2.12,
                    C['metal'],
                )
            wall.box(x, recess - 0.04, 2.12, door_width, 0.07, 0.075, C['metal'])
            wall.box(x, -0.58, 3.37, 4.16, 1.20, 0.27, C['paleRoof'])
        else:
            panel(left, right, 0, sill, C['pink'])
            panel(left, right, lower_head, upper_sill, C['white'])
            reveal(left, right, sill, lower_head, 0.20, C['pink'])
            sports_sash(wall, x, width, sill, lower_head, C, detail)
            # Projecting sill narrows below the opening in both oblique views.
            w = width / 2 + 0.11
            wall.face(
                [
                    (x - w + 0.27, -0.19, sill - 0.48),
                    (x + w - 0.27, -0.19, sill - 0.48),
                    (x + w, -0.48, sill),
                    (x - w, -0.48, sill),
                ],
                C['pink'],
            )
            for sign in (-1, 1):
                u = x + sign * w
                wall.face(
                    [
                        (u - sign * 0.27, 0, sill - 0.48),
                        (u - sign * 0.27, -0.19, sill - 0.48),
                        (u, -0.48, sill),
                        (u, 0, sill),
                    ],
                    C['pink'],
                )
            wall.face(
                [
                    (x - w + 0.27, 0, sill - 0.48),
                    (x + w - 0.27, 0, sill - 0.48),
                    (x + w - 0.27, -0.19, sill - 0.48),
                    (x - w + 0.27, -0.19, sill - 0.48),
                ],
                C['pink'],
            )
            wall.box(x, -0.23, sill, w * 2, 0.50, 0.055, C['pink'])
        if i < 5:
            u = x + bay / 2
            wall.face(
                [
                    (u, -0.065, 4.04),
                    (u + 0.70, -0.065, 4.74),
                    (u, -0.065, 5.44),
                    (u - 0.70, -0.065, 4.74),
                ],
                C['red'],
            )
    wall.box(0, -0.36, 8.39, length + 0.4, 0.76, 0.40, C['white'])
    wall.v = [(x, y, h * b['form']['height'] / 8.6) for x, y, h in wall.v]
    attach(m, wall, frame, z)
    # The north end is blind and carries a round red medallion high on the wall.
    frame = wall_frame(ring, 0)
    end = Mesh()
    end_plinth = plinth * b['form']['height'] / 8.6
    end.box(0, -0.03, end_plinth / 2, frame[3], 0.06, end_plinth, C['pink'])
    disk = [
        (
            0.62 * math.cos(i * math.tau / 24),
            -0.095,
            6.03 + 0.62 * math.sin(i * math.tau / 24),
        )
        for i in range(24)
    ]
    roof_height = b['form']['height']
    end.face(
        [(x, y, roof_height + 1.32 + (h - 6.03) * 1.25) for x, y, h in disk], C['red']
    )
    attach(m, end, frame, z)
    a, c, d, e = ring[:4]
    near_peak = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, z + roof_height + 1.6)
    far_peak = ((d[0] + e[0]) / 2, (d[1] + e[1]) / 2, z + roof_height + 1.6)
    a, c, d, e = [(x, y, z + roof_height) for x, y in (a, c, d, e)]
    m.face([a, c, near_peak], C['white'])
    m.face([e, far_peak, d], C['white'])
    m.face([a, near_peak, far_peak, e], C['paleRoof'])
    m.face([near_peak, c, d, far_peak], C['paleRoof'])
    return m


def life_sciences(b, z, C, detail):
    from life_sciences import elevations

    return elevations(b, z, C, detail)


def experiment_center(b, z, C, detail):
    """Continuous strip glazing follows the three curved and straight elevations."""
    m = Mesh()
    for face in b['form']['facades']:
        if face['part'].endswith('-link'):
            continue
        a, q = face['start'], face['end']
        length = math.dist(a, q)
        if length < 0.32:
            continue
        nx, ny = face['normal']
        cx, cy = (a[0] + q[0]) / 2, (a[1] + q[1]) / 2
        angle = math.atan2(q[1] - a[1], q[0] - a[0])
        floor = 0
        for height in face['floorHeights']:
            if floor >= face.get('minimumHeight', 0):
                h = floor + height * 0.52
                m.box(
                    cx + nx * 0.08,
                    cy + ny * 0.08,
                    z + h,
                    length - 0.10,
                    0.15,
                    height * 0.55,
                    C['residenceGlass'],
                    angle,
                )
                if detail:
                    bays = max(1, round(length / 2.6))
                    for j in range(bays):
                        t = (j + 0.5) / bays
                        m.box(
                            a[0] + (q[0] - a[0]) * t + nx * 0.17,
                            a[1] + (q[1] - a[1]) * t + ny * 0.17,
                            z + h,
                            0.055,
                            0.08,
                            height * 0.55,
                            C['metal'],
                            angle,
                        )
            floor += height
    return m


def lecture_hall(b, z, C, detail):
    m = Mesh()
    ring = b['polygons'][0][0]
    height = b['form']['height']
    for edge in range(len(ring) - 1):
        frame = wall_frame(ring, edge)
        wall = Mesh()
        length = frame[3]
        # The south forecourt photograph shows a pale lower wall around the
        # paired doors. The glass and its mullions continue above this bay.
        sill = 5.9 if edge in (7, 8, 9) else 0.275
        head = height - 0.275
        wall.box(
            0, -0.08, (sill + head) / 2, length, 0.16, head - sill, C['residenceGlass']
        )
        if edge in (7, 9):
            wall.box(0, -0.08, sill / 2, length, 0.16, sill, C['white'])
        if edge == 8:
            hall_south_doors(wall, length, sill, C, detail)
        if detail:
            bays = max(1, round(length / 2.15))
            for j in range(bays):
                wall.box(
                    ((j + 0.5) / bays - 0.5) * length,
                    -0.17,
                    (sill + head) / 2,
                    0.11,
                    0.14,
                    head - sill,
                    C['metal'],
                )
        attach(m, wall, frame, z)
    # The contractor's design perspective shows one shallow convex cap with
    # a thin rim. Keep the previous estimated span and overall height.
    from roof_dome import add_roof_dome

    add_roof_dome(
        m,
        {
            'center': (160.5, 534.8),
            'radius': 29.3,
            'baseHeight': height,
            'drumHeight': 0.22,
            'rise': 1.68,
        },
        z,
        C['paleRoof'],
        segments=96 if detail else 48,
    )
    return m


def hall_south_doors(wall, width, sill, C, detail):
    """Recess the two visible south doors behind the face of the pale surround."""
    threshold = 0.30
    head = threshold + 2.15
    half = width / 2
    for left, right in ((-half, -2.45), (-0.85, 0.85), (2.45, half)):
        wall.box(
            (left + right) / 2, -0.21, head / 2, right - left, 0.42, head, C['white']
        )
    wall.box(0, -0.21, (head + sill) / 2, width, 0.42, sill - head, C['white'])
    for center in (-1.65, 1.65):
        wall.box(
            center,
            -0.055,
            (head + threshold) / 2,
            1.60,
            0.10,
            head - threshold,
            C['glass'],
        )
        if detail:
            wall.box(
                center,
                -0.125,
                (head + threshold) / 2,
                0.045,
                0.045,
                head - threshold,
                C['metal'],
            )
    # The threshold meets the existing exported terrain at its south edge.
    # These three elevations are model tie-ins, not a survey of the forecourt.
    stations = ((-half, 0.272), (0, 0.281), (half, 0.281))
    for (left, outer_left), (right, outer_right) in zip(stations, stations[1:]):
        front_left = (left, -1.34, outer_left)
        front_right = (right, -1.34, outer_right)
        back_left = (left, 0, threshold)
        back_right = (right, 0, threshold)
        wall.face([front_left, front_right, back_right], C['stone'])
        wall.face([front_left, back_right, back_left], C['stone'])


def agriculture_east_approach(wall, x, C):
    """East doorway, brick walk and flush shoulder at Gujiang Road."""
    from geometry import tile_material

    tile_material(
        C, 'studentTowerMasonry', 'tower-cafe-brick.png', (0.37, 0.145, 0.075)
    )
    for sign in (-1, 1):
        wall.box(x + sign * 1.54, -0.57, 0.225, 0.23, 1.04, 0.45, C['residencePodium'])

    def point(u, depth, lift=0):
        # Match the two existing road crossfalls, including the outer curb bevel.
        road = 0.414 + 0.025 * min(u, 1.05) + 0.010 * max(0, u - 1.05)
        fraction = max(0, min(1, (depth - 1.02) / 7.15))
        top = 0.074 + (road + 0.007 - 0.074) * fraction
        if depth >= 8.30:
            bevel = 0.411 + 0.033 * u - 0.212 * (depth - 8.43)
            top = min(road + 0.001, bevel) + 0.007
        if depth >= 8.475:
            top = min(0.405 + 0.033 * u, 0.43 + 0.011 * u) + 0.002
        # Allow for the two quantized meshes where the shoulder crosses the curb.
        top += 0.004 * max(0, min(1, (depth - 8.17) / 0.13))
        return (x + u, -depth, top + lift)

    def strip(depth0, depth1, left0, right0, left1, right1, material, lift=0):
        a, b = point(left0, depth0, lift), point(right0, depth0, lift)
        c, d = point(left1, depth1, lift), point(right1, depth1, lift)
        for tri in ([a, c, d], [a, d, b]):
            uv = None
            if material == 'studentTowerMasonry':
                uv = [((u - x) / 0.84, v / 0.80) for u, v, _ in tri]
            wall.face(tri, C[material], uvs=uv)

    def riser(a, b, reverse=False):
        if reverse:
            a, b = b, a
        wall.face([b, a, (*a[:2], -0.10), (*b[:2], -0.10)], C['gateJoint'])

    # Image-space picks are the brick returns, not the painted line on the road.
    # Positions are relative to the door axis; the opening drifts to the south.
    rows = (
        (1.02, -1.67, 1.67),
        (3.60, -2.50, 0.20),
        (5.55, -2.62, -0.16),
        (6.30, -2.73, -0.25),
        (6.52, -2.82, -0.26),
        (6.65, -2.92, -0.24),
        (6.75, -3.05, -0.20),
    )
    for a, b in ((-4.85, -1.67), (1.67, 4.85)):
        strip(0.12, 1.02, a, b, a, b, 'gateJoint')
    for (v0, l0, r0), (v1, l1, r1) in zip(rows, rows[1:]):
        strip(v0, v1, l0, r0, l1, r1, 'bridgeConcrete')
        for sign, a, b, pit in [
            (-1, l0, l1, (-4.20, -3.15)),
            (1, r0, r1, (0.70, 1.80)),
        ]:
            outer = sign * 4.85
            if v0 < 3.60:
                strip(
                    v0,
                    v1,
                    min(outer, a),
                    max(outer, a),
                    min(outer, b),
                    max(outer, b),
                    'gateJoint',
                )
                continue
            lip0, lip1 = a + sign * 0.14, b + sign * 0.14
            strip(
                v0,
                v1,
                min(a, lip0),
                max(a, lip0),
                min(b, lip1),
                max(b, lip1),
                'gateJoint',
                0.12,
            )
            left0, right0 = sorted((outer, lip0))
            left1, right1 = sorted((outer, lip1))
            spans = [(left0, right0, left1, right1)]
            if 5.55 <= v0 < 6.52:
                spans = [
                    (left0, pit[0], left1, pit[0]),
                    (pit[1], right0, pit[1], right1),
                ]
                for side in pit:
                    riser(point(side, v0, 0.12), point(side, v1, 0.12), side == pit[0])
                if v0 == 5.55:
                    riser(point(pit[0], v0, 0.12), point(pit[1], v0, 0.12))
                if v1 == 6.52:
                    riser(point(pit[1], v1, 0.12), point(pit[0], v1, 0.12))
            for limits in spans:
                strip(v0, v1, *limits, 'studentTowerMasonry', 0.12)
            riser(point(a, v0, 0.12), point(b, v1, 0.12), sign < 0)
            riser(point(outer, v1, 0.12), point(outer, v0, 0.12), sign < 0)
            if v0 == 3.60:
                riser(point(outer, v0, 0.12), point(a, v0, 0.12), sign < 0)
            if v1 == 6.75:
                riser(point(b, v1, 0.12), point(outer, v1, 0.12), sign < 0)

    # Beyond the photographed curb, the road shoulder stays flush all the
    # way to the mapped asphalt. Sample the change of plane across its width.
    lateral = (-4.85, -3.05, -2.30, -1.15, -0.20, 0, 0.575, 1.05, 2.30, 4.85)
    depths = (6.75, 8.17, 8.30, 8.36, 8.40, 8.44, 8.475)
    for v0, v1 in zip(depths, depths[1:]):
        for a, b in zip(lateral, lateral[1:]):
            strip(v0, v1, a, b, a, b, 'asphalt')
        for side in (lateral[0], lateral[-1]):
            riser(point(side, v0), point(side, v1), side > 0)


def agriculture_wings(m, b, z, C, detail):
    ring = b['polygons'][0][0]
    form = b['form']
    entries = {e['id']: e for e in form['entrances']}
    # Older prepared data has no side-door anchors.
    if 'east-wing-door' not in entries or 'west-north-door' not in entries:
        return
    from agr_facades import condenser, sash, strip, tile

    for key, edge in [('east-wing-door', 4), ('west-north-door', 15)]:
        side = Mesh()
        frame = wall_frame(ring, edge)
        width = frame[3]
        wall_height = next(f['height'] for f in form['facades'] if f['edge'] == edge)
        # These end and side walls show small square tiles, clearly visible on
        # the sunlit west gable. Keep the UV scale independent of the wall size.
        tile(side, -width / 2, width / 2, 1.04, wall_height, C, -0.055)
        door = entries[key]
        x = (0.5 - door['t']) * width
        for sign in (-1, 1):
            side.box(x + sign * 0.42, -0.17, 1.49, 0.83, 0.07, 2.20, C['dark'])
        east_door = key == 'east-wing-door'
        if east_door:
            agriculture_east_approach(side, x, C)
        for step in range(3):
            h = 0.39 - step * ((0.39 - 0.074) / 3 if east_door else 0.13)
            side.box(
                x,
                -0.28 - 0.30 * step,
                h / 2,
                door['width'] + 0.45,
                0.34,
                h,
                C['gateJoint' if east_door else 'stone'],
            )
        # The dark stone plinth stops at the actual doorway.
        for left, right in (
            (-width / 2, x - door['width'] / 2),
            (x + door['width'] / 2, width / 2),
        ):
            side.box(
                (left + right) / 2,
                -0.055,
                0.52,
                right - left,
                0.10,
                1.04,
                C['collegePlinthStone'],
            )
            if detail:
                for course in (0.34, 0.68):
                    strip(
                        side,
                        (left + right) / 2,
                        -0.122,
                        course,
                        right - left,
                        0.025,
                        C['slate'],
                    )
                for row in range(3):
                    offset = 0.38 if row % 2 else 0.76
                    while left + offset < right:
                        strip(
                            side,
                            left + offset,
                            -0.122,
                            0.17 + row * 0.34,
                            0.022,
                            0.31,
                            C['slate'],
                        )
                        offset += 0.76
        if key == 'east-wing-door':
            # The southernmost bay is a stair landing above the door. The east
            # elevation then repeats narrow paired sashes between projecting piers.
            spacing = 3.13
            for bay in range(15):
                center = x + spacing * bay
                if center + 1.36 >= width / 2:
                    break
                for storey in range(5):
                    if bay == 0 and storey == 0:
                        continue
                    height = 3.3 * storey + 1.89
                    sash(
                        side,
                        center,
                        -0.17,
                        height,
                        2.44,
                        1.63,
                        2,
                        C,
                        detail,
                        bars=storey < 2,
                    )
                    side.box(center, -0.21, height + 0.88, 2.70, 0.44, 0.13, C['stone'])
                    if detail and bay % 3 == 1 and storey in (1, 2):
                        condenser(side, center + 0.56, -0.25, height - 1.20, C)
                side.box(center + 1.46, -0.12, 8.05, 0.27, 0.25, 16.10, C['stone'])
        else:
            # The north end of the west wing has blank returns on either side
            # of four stacked landings. The highest slab is near the roof line.
            center = 1.25
            span = 6.40
            depth = 1.55
            for level in (1, 2, 3, 4):
                h = level * 3.3
                side.box(center, -depth / 2, h - 0.14, span, depth, 0.28, C['stone'])
                if level < 4:
                    side.box(
                        center - 0.98, -0.07, h + 1.13, 1.42, 0.14, 2.26, C['dark']
                    )
                    side.box(
                        center + 1.41, -0.07, h + 1.48, 1.06, 0.14, 1.38, C['glass']
                    )
                for rail in (0.36, 0.63, 0.92):
                    side.box(center, -depth, h + rail, span, 0.055, 0.052, C['metal'])
                    for sign in (-1, 1):
                        side.box(
                            center + sign * span / 2,
                            -depth / 2,
                            h + rail,
                            0.055,
                            depth,
                            0.052,
                            C['metal'],
                        )
                for post in range(5):
                    side.box(
                        center + (post / 4 - 0.5) * span,
                        -depth,
                        h + 0.47,
                        0.064,
                        0.064,
                        0.94,
                        C['dark'],
                    )
        attach(m, side, frame, z)


def agriculture(b, z, C, detail):
    from agr_facades import agriculture_portal, agriculture_range
    from geometry import material

    if 'collegePlinthStone' not in C:
        C['collegePlinthStone'] = material(
            'collegePlinthStone', (0.25, 0.21, 0.16), 0.92
        )

    m = Mesh()
    ring = b['polygons'][0][0]
    front = agriculture_portal(b['form']['entrances'][0], C, detail)
    attach(m, front, wall_frame(ring, 9), z)
    # The west roof falls twice in the anniversary aerial. Represent the dark
    # waterproof surface on the intermediate range and the two low terrace covers.
    west = next((p for p in b['form']['parts'] if p['id'] == 'west-four-storeys'), None)
    if west:
        for poly, triangles in zip(west['polygons'], west['triangles']):
            pts = [v for ring in poly for v in ring[:-1]]
            for a in range(0, len(triangles), 3):
                m.face(
                    [
                        (*pts[n], z + west['height'] + 0.035)
                        for n in triangles[a : a + 3]
                    ],
                    C['dark'],
                )
        terrace = next(p for p in b['form']['parts'] if p['id'] == 'west-front-terrace')
        cover = Mesh()
        face = wall_frame(terrace['polygons'][0][0], 0)
        for at, depth in ((-4.8, 3.4), (4.9, 4.1)):
            cover.box(
                at, depth, terrace['height'] + 0.74, 1.95, 1.5, 1.4, C['paleRoof']
            )
            cover.box(at, depth, terrace['height'] + 1.5, 2.16, 1.7, 0.14, C['dark'])
        attach(m, cover, face, z)
    agriculture_wings(m, b, z, C, detail)
    for edge in (7, 11):
        frame = wall_frame(ring, edge)
        attach(m, agriculture_range(frame[3], edge == 7, C, detail), frame, z)
    return m


def animal_science(b, z, C, detail):
    from agr_facades import animal_core, animal_gallery

    m = Mesh()
    ring = b['polygons'][0][0]
    for f in b['form']['facades']:
        if f['ring'] == 0 and f['edge'] in (1, 9, 11):
            frame = wall_frame(ring, f['edge'])
            if f['edge'] == 11:
                front = animal_core(frame[3], f['rule']['windowGrid'], C, detail)
            else:
                front = animal_gallery(frame[3], f, C, detail)
            attach(m, front, frame, z)
    return m


def forestry(b, z, C, detail):
    from agr_facades import forestry_front
    from forestry_wings import add_wings

    m = Mesh()
    entry = b['form']['entrances'][0]
    _, _, angle, width = wall_frame(b['polygons'][0][0], 5)
    front = forestry_front(entry, width, C, detail)
    attach(m, front, (*entry['center'], angle, width), z)
    add_wings(m, b['polygons'][0], z, C, detail)
    return m


def mathematics(b, z, C, detail):
    from math_college import mathematics as build

    return build(b, z, C, detail)


def east_gym(b, z, C, detail):
    """Long elevations have portholes below a clerestory; the south door has a swept canopy."""
    m = Mesh()
    from humanities_facades import finish

    cladding = finish(C, 'eastGymSlateTile', (0.147, 0.154, 0.180), 0.85)
    shades = finish(C, 'eastGymRoseShades', (0.26, 0.15, 0.14), 0.78)
    ring = b['polygons'][0][0]
    height = b['form']['height']
    for edge in (0, 2):
        wall = Mesh()
        frame = wall_frame(ring, edge)
        length = frame[3]
        wall.box(0, -0.04, 6.1, length, 0.08, 12.2, cladding)
        for i in range(14):
            x = (i - 6.5) * length / 14
            if abs(x) > 7.5:
                for h in (1.9, 5.6, 9.4):
                    pane(wall, x, h, 5.2, 1.8, C, detail)
                    if detail:
                        # Three clear slots divide the four blades above the south windows.
                        blades = 4 if edge == 2 else 3
                        for row in range(blades):
                            wall.box(
                                x,
                                -0.24,
                                h + 0.84 + row * 0.23,
                                5.55,
                                0.46,
                                0.14,
                                shades,
                            )
                    else:
                        wall.box(x, -0.21, h + 1.12, 5.55, 0.42, 0.42, shades)
            points = [
                (
                    x + 0.92 * math.cos(t * math.tau / 24),
                    -0.11,
                    14.1 + 0.92 * math.sin(t * math.tau / 24),
                )
                for t in range(24)
            ]
            wall.face(points, C['glass'])
            if detail:
                wall.box(x, -0.14, 14.1, 1.82, 0.06, 0.07, C['metal'])
                wall.box(x, -0.14, 14.1, 0.07, 0.06, 1.82, C['metal'])
            pane(wall, x, height - 1.15, length / 14 - 0.24, 1.95, C, detail)
        wall.box(0, -0.70, height + 0.12, length + 1.7, 2.0, 0.38, C['paleRoof'])
        if edge == 2:
            top = 9.78
            span = 9.0

            def soffit(x):
                return 8.0 + 1.6 * (x / span) ** 2

            for x in (-7.25, 7.25):
                wall.box(x, -0.29, height / 2, 2.6, 0.58, height, cladding)
                column = x * 0.76
                shaft = soffit(column)
                wall.cylinder(column, -3.05, shaft / 2, 0.5, shaft, C['pink'], 20)
            for x in (-3.7, 0, 3.7):
                pane(wall, x, 1.85, 3.65, 3.64, C, detail)
                pane(wall, x, 5.8, 3.65, 3.9, C, detail)
            for i in range(4):
                wall.box(
                    0,
                    -1.1 - i * 0.35,
                    0.30 - i * 0.075,
                    13.8,
                    2.2 + i * 0.70,
                    0.60 - i * 0.15,
                    C['stone'],
                )
            # The upper rim is straight. The soffit rises towards the outer tips.
            for j in range(16):
                a = -span + j * span / 8
                c = a + span / 8
                ha, hc = soffit(a), soffit(c)
                wall.face(
                    [(a, -4.5, ha), (c, -4.5, hc), (c, -4.5, top), (a, -4.5, top)],
                    C['white'],
                )
                wall.face(
                    [(a, 0, ha), (c, 0, hc), (c, -4.5, hc), (a, -4.5, ha)], C['white']
                )
            wall.face(
                [
                    (-span, -4.5, top),
                    (span, -4.5, top),
                    (span, 0, top),
                    (-span, 0, top),
                ],
                C['white'],
            )
            for x in (-span, span):
                end = [
                    (x, -4.5, soffit(x)),
                    (x, 0, soffit(x)),
                    (x, 0, top),
                    (x, -4.5, top),
                ]
                wall.face(end if x > 0 else end[::-1], C['white'])
        attach(m, wall, frame, z)
    return m


BUILDERS = {
    MEDICINE: medicine,
    SPORTS_WING: sports_wing,
    LIFE: life_sciences,
    LAB: experiment_center,
    HALL: lecture_hall,
    'way/759185166': agriculture,
    'relation/11564704': animal_science,
    'relation/11564703': forestry,
    'way/759129516': mathematics,
    EAST_GYM: east_gym,
    REPRODUCTION_INSTITUTE: reproduction_institute,
}
PHOTO_EDGES = {
    'way/759185166': {7, 11},
    'relation/11564704': {1, 9, 11},
    'relation/11564703': set(range(8)),
    MEDICINE: {3},
    SPORTS_WING: {0, 1},
    LIFE: set(range(17)),
    'way/759129516': {1, 3, 4, 5, 7, 10, 11},
    EAST_GYM: {0, 2},
    REPRODUCTION_INSTITUTE: {2, 7, 8},
}
