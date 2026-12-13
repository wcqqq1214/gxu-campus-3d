"""Surveyed west lawn neighbours. Mesh coordinates use metres, east/north/up."""

import math

from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from geometry import Mesh, tile_material
from humanities_facades import finish
from south_gate import inscription

ACTIVITY = 'way/1502721915'
CLUB = 'way/759096575'
IDS = (ACTIVITY, CLUB)


def finishes(colors, near):
    shades = {
        'Tile': (0.74, 0.72, 0.66),
        'Plaster': (0.72, 0.75, 0.69),
        'Reveal': (0.47, 0.47, 0.43),
        'Glass': (0.085, 0.128, 0.17),
        'Curtain': (0.34, 0.36, 0.345),
        'Frame': (0.31, 0.32, 0.31),
        'ClubFrame': (0.105, 0.10, 0.09),
        'Roof': (0.21, 0.208, 0.185),
        'RoofDark': (0.10, 0.116, 0.116),
        'Stone': (0.40, 0.386, 0.345),
        'Terracotta': (0.46, 0.21, 0.11),
        'Gold': (0.56, 0.36, 0.10),
        'Screen': (0.053, 0.023, 0.025),
        'Led': (0.62, 0.037, 0.017),
        'Door': (0.14, 0.10, 0.08),
    }
    palette = {
        key: finish(
            colors, 'WestLawn' + key, rgb, 0.42 if key in ('Glass', 'Curtain') else 0.79
        )
        for key, rgb in shades.items()
    }
    if near:
        tile_material(
            colors, 'WestLawnCeramic', 'physics-wall-ceramic.png', shades['Tile']
        )
        palette['Tile'] = colors['WestLawnCeramic']
    return palette


def mounted(building, label, part, origin, angle=0):
    part.rotate_z(0, 0, angle)
    part.v = [(x + origin[0], y + origin[1], h) for x, y, h in part.v]
    building.add_part(label, part)


def face(mesh, left, right, low, high, depth, mat):
    if right > left and high > low:
        mesh.face(
            [
                (left, depth, low),
                (right, depth, low),
                (right, depth, high),
                (left, depth, high),
            ],
            mat,
        )


def deck(mesh, outline, height, mat, down=False):
    verts = [Vector((x, y, height)) for x, y in outline]
    for tri in tessellate_polygon([verts]):
        a, b, c = (verts[i] for i in tri)
        if ((b - a).cross(c - a).z < 0) != down:
            b, c = c, b
        mesh.face([tuple(a), tuple(b), tuple(c)], mat)


def glass(
    m, left, right, low, high, p, near, *, bars=False, depth=0, lights=2, club=False
):
    """Recessed pane with reveal and frame. Parent leaves this rectangle open."""
    rim, back = 0.065, depth + 0.12
    frame = p['ClubFrame'] if club else p['Frame']
    face(m, left, right, low, high, back, p['Curtain'] if club else p['Glass'])
    for x in (left, right):
        m.face(
            [(x, depth, low), (x, back, low), (x, back, high), (x, depth, high)],
            p['Reveal'],
        )
    for h in (low, high):
        m.face(
            [(left, depth, h), (right, depth, h), (right, back, h), (left, back, h)],
            p['Reveal'],
        )
    for x in (left + rim / 2, right - rim / 2):
        face(m, x - rim / 2, x + rim / 2, low, high, depth + 0.018, frame)
    for h in (low, high - rim):
        face(m, left + rim, right - rim, h, h + rim, depth + 0.018, frame)
    for i in range(1, lights):
        x = left + (right - left) * i / lights
        face(m, x - 0.025, x + 0.025, low + rim, high - rim, depth + 0.041, frame)
    cross = low + (high - low) * 0.73
    face(m, left + rim, right - rim, cross - 0.025, cross + 0.025, depth + 0.034, frame)
    if near and bars:
        n = max(4, round((right - left) / 0.16))
        for i in range(1, n):
            x = left + (right - left) * i / n
            face(m, x - 0.014, x + 0.014, low, high, depth - 0.039, p['Frame'])
        face(m, left, right, low + 0.58, low + 0.61, depth - 0.045, p['Frame'])


def window_row(m, width, base, top, windows, sill, head, p, near, wall=None, **style):
    """Cut the window apertures out of the continuous wall."""
    wall = wall or p['Tile']
    face(m, 0, width, base, sill, 0, wall)
    face(m, 0, width, head, top, 0, wall)
    edge = 0
    for left, right in windows:
        face(m, edge, left, sill, head, 0, wall)
        glass(m, left, right, sill, head, p, near, **style)
        edge = right
    face(m, edge, width, sill, head, 0, wall)


def activity_front(p, near):
    m = Mesh()
    width = 19.75
    # Measured east-to-west in 195-degree street view; five wide top lights.
    bays = [
        (0.65, 3.78),
        (4.12, 7.23),
        (7.60, 10.69),
        (11.05, 14.13),
        (14.53, 17.62),
        (18.03, 19.35),
    ]
    window_row(
        m,
        width,
        -0.65,
        3.44,
        [(1.00, 2.55), *bays[1:]],
        0.82,
        2.69,
        p,
        near,
        bars=True,
        lights=3,
    )
    for level in (1, 2):
        floor = 0.14 + 3.3 * level
        openings = bays[1:]
        window_row(
            m,
            3.86,
            floor,
            floor + 3.3,
            [(1.0, 2.55)],
            floor + 0.77,
            floor + 2.58,
            p,
            near,
            bars=near,
        )
        face(m, 3.86, width, floor, floor + 1.03, 0, p['Tile'])
        face(m, 3.86, width, floor + 2.98, floor + 3.3, 0, p['Tile'])
        edge = 3.86
        for left, right in openings:
            face(m, edge, left, floor + 1.03, floor + 2.98, 0, p['Tile'])
            edge = right
            for side in (left, right):
                m.face(
                    [
                        (side, 0, floor + 1.03),
                        (side, 0.27, floor + 1.03),
                        (side, 0.27, floor + 2.98),
                        (side, 0, floor + 2.98),
                    ],
                    p['Reveal'],
                )
            # The balcony front and piers mask the rear door/window pair.
            face(m, left, right, floor, floor + 3.3, 1.40, p['Reveal'])
            door_w = min(0.87, (right - left) * 0.33)
            face(
                m,
                left + 0.09,
                left + 0.09 + door_w,
                floor + 0.04,
                floor + 2.34,
                1.36,
                p['Door'],
            )
            glass(
                m,
                left + door_w + 0.21,
                right - 0.08,
                floor + 0.88,
                floor + 2.36,
                p,
                near,
                depth=1.20,
            )
        face(m, edge, width, floor + 1.03, floor + 2.98, 0, p['Tile'])
        m.box(
            (width + 3.86) / 2, 0.73, floor + 0.02, width - 3.86, 1.44, 0.12, p['Stone']
        )
        m.box(
            (width + 3.86) / 2,
            0.75,
            floor + 3.03,
            width - 3.86,
            1.46,
            0.10,
            p['Reveal'],
        )
        m.box(
            (width + 3.86) / 2,
            0.135,
            floor + 1.045,
            width - 3.86,
            0.27,
            0.03,
            p['Tile'],
        )
    window_row(m, width, 10.04, 13.56, bays, 10.71, 12.74, p, near, lights=3)
    if near:
        for x, h in ((0.49, 6.86), (4.12, 10.10), (17.45, 10.12)):
            m.box(x, -0.24, h, 0.75, 0.45, 0.54, p['Stone'])
            face(m, x - 0.29, x + 0.29, h - 0.19, h + 0.19, -0.477, p['Frame'])
            for j in range(4):
                face(
                    m,
                    x - 0.25,
                    x + 0.25,
                    h - 0.14 + j * 0.085,
                    h - 0.125 + j * 0.085,
                    -0.49,
                    p['Reveal'],
                )
    return m


def activity_entry(p, near):
    m = Mesh()
    w = 6.33
    face(m, 0, 1.07, -0.65, 3.66, 0, p['Tile'])
    face(m, 5.32, w, -0.65, 3.66, 0, p['Tile'])
    face(m, 1.07, 5.32, 2.68, 3.66, 0, p['Tile'])
    for x in (1.07, 5.32):
        m.face(
            [(x, 0, 0.38), (x, 0.91, 0.38), (x, 0.91, 2.68), (x, 0, 2.68)], p['Reveal']
        )
    m.box(3.195, 0.47, 2.70, 4.25, 0.94, 0.08, p['Reveal'])
    face(m, 1.07, 5.32, 0.32, 2.69, 0.90, p['Door'])
    face(m, 1.10, 5.29, 1.98, 2.66, 0.13, p['Screen'])
    if near:
        for row in range(3):
            for i in range(11 - row * 2):
                x = 2.07 + 0.164 * i
                face(
                    m,
                    x,
                    x + 0.093,
                    2.09 + row * 0.15,
                    2.15 + row * 0.15,
                    0.103,
                    p['Led'],
                )
        for i in range(13):
            x = 1.12 + 0.312 * i
            for dx in (0, 0.14):
                m.line(
                    (x + dx, 0.63, 0.39),
                    (x + 0.14 - dx, 0.63, 1.98),
                    0.017,
                    p['Frame'],
                    4,
                )
        m.extend(
            inscription(
                '离退休教职工活动中心',
                w / 2,
                -0.022,
                3.23,
                6.03,
                0.53,
                p['Gold'],
                False,
                flat=True,
                curve_resolution=2,
            )
        )
    for j in range(4):
        lo = 3.66 + j * 3.18
        window_row(
            m,
            w,
            lo,
            lo + 3.18,
            [(0.89, 2.32), (3.93, 5.32)],
            lo + 0.47,
            lo + 2.48,
            p,
            near,
            bars=j < 2,
        )
    for i in range(3):
        depth = 1.54 - i * 0.34
        m.box(
            3.18,
            (0.9 - depth) / 2,
            0.07 + i * 0.14,
            4.36,
            depth + 0.9,
            0.14,
            p['Stone'],
        )
    # Right of the entrance when viewed from the north.
    ramp = [
        (5.38, -1.52, 0.42),
        (6.90, -1.52, 0.02),
        (6.90, 0.0, 0.02),
        (5.38, 0.0, 0.42),
    ]
    m.face(ramp, p['Stone'])
    m.face([ramp[0], (5.38, -1.52, 0), (6.9, -1.52, 0), ramp[1]], p['Stone'])
    return m


def activity(p, near):
    m = Mesh()
    w, d, total, stem = 26.08, 8.78, 15.55, 6.33
    mounted(m, '北主翼四层及内廊', activity_front(p, near), (w, d), math.pi)
    mounted(m, '北门凸段及折叠门', activity_entry(p, near), (stem, total), math.pi)
    south = Mesh()
    for j in range(4):
        lo = 0.14 + j * 3.3
        wins = [(1.07 + i * 4.19, 2.80 + i * 4.19) for i in range(6)]
        window_row(
            south,
            w,
            lo if j else -0.65,
            lo + 3.3 if j < 3 else 13.56,
            wins,
            lo + 0.69,
            lo + 2.31,
            p,
            near,
            bars=near and j == 0,
        )
    mounted(m, '南墙六列窗', south, (0, 0))
    west = Mesh()
    for j in range(4):
        lo = 0.14 + j * 3.3
        window_row(
            west,
            total,
            lo if j else -0.65,
            lo + 3.3 if j < 3 else 13.56,
            [(4.23, 5.57)],
            lo + 0.88,
            lo + 2.44,
            p,
            near,
        )
    window_row(west, 6.77, 13.56, 16.38, [(4.23, 5.57)], 13.88, 15.72, p, near)
    mounted(m, '西山墙窄窗', west, (0, total), -math.pi / 2)
    east = Mesh()
    face(east, 0, d, -0.65, 13.56, 0, p['Tile'])
    mounted(m, '东山墙', east, (w, 0), math.pi / 2)
    ret = Mesh()
    face(ret, 0, total - d, -0.65, 16.38, 0, p['Tile'])
    mounted(m, '东侧回折墙', ret, (stem, d), math.pi / 2)
    cap = Mesh()
    face(cap, 4.24, stem, 13.56, 16.38, 0, p['Tile'])
    mounted(m, '高屋面南收口', cap, (0, d))
    roof = Mesh()
    deck(roof, [(4.24, 0), (w, 0), (w, d), (4.24, d)], 13.56, p['Roof'])
    deck(roof, [(0, d), (stem, d), (stem, total), (0, total)], 16.38, p['Roof'])
    stair_roof_return(roof, p['Tile'], p['Roof'])
    for x, y, ww, dd, h in [
        ((w + 4.24) / 2, 0.08, w - 4.24, 0.16, 13.56),
        (w - 0.08, d / 2, 0.16, d - 0.32, 13.56),
        ((stem + w) / 2, d - 0.08, w - stem, 0.16, 13.56),
        (0.08, d / 2, 0.16, d - 0.32, 16.38),
        (stem / 2, total - 0.08, stem, 0.16, 16.38),
        (0.08, (d + total) / 2, 0.16, total - d - 0.32, 16.38),
        (stem - 0.08, (d + total) / 2, 0.16, total - d - 0.32, 16.38),
        ((stem + 4.24) / 2, d + 0.08, stem - 4.24, 0.16, 16.38),
    ]:
        roof.box(x, y, h + 0.135, ww, dd, 0.27, p['Tile'], bottom=False)
    roof.box(14.2, 4.46, 13.67, 10.42, 6.83, 0.22, p['RoofDark'], bottom=False)
    if near:
        for i in range(1, 9):
            roof.box(
                8.99 + i * 1.16,
                4.46,
                13.792,
                0.045,
                6.83,
                0.024,
                p['Frame'],
                bottom=False,
            )
    for x, y, base, h in (
        (4.2, 10.4, 16.38, 3.75),
        (1.98, 13.0, 16.38, 2.40),
        (13.1, 8.35, 13.56, 1.47),
    ):
        roof.cylinder(x, y, base + h / 2, 0.062, h, p['Frame'], 8)
        roof.box(x + 0.17, y, base + h - 0.53, 0.20, 0.12, 0.91, p['Stone'])
    m.add_part('高低平屋面及竖杆', roof)
    return m


def club_outline():
    # Clockwise quarter arcs are avoided: walk CCW with outside to the right.
    points = [(2.35, 3.0), (2.35, 1.05)]

    def corner(cx, cy, start, end):
        for i in range(1, 6):
            a = math.radians(start + (end - start) * i / 5)
            points.append((cx + 1.05 * math.cos(a), cy + 1.05 * math.sin(a)))

    corner(3.4, 1.05, 180, 270)
    points.extend(
        [
            (14.17, 0),
            (14.17, 4.35),
            (30.14, 4.35),
            (30.14, 15.77),
            (9.42, 15.77),
            (9.42, 17.62),
            (1.05, 17.62),
        ]
    )
    corner(1.05, 16.57, 90, 180)
    points.extend([(0, 4.05)])
    corner(1.05, 4.05, 180, 270)
    return points


def walls(m, points, lo, hi, mat):
    for a, b in zip(points, points[1:] + points[:1]):
        m.face([(*a, lo), (*b, lo), (*b, hi), (*a, hi)], mat)


def tier(m, a, b, low, high, mat):
    m.face([(*a, low), (*b, low), (*b, high), (*a, high)], mat)


def club_stair(p):
    m = Mesh()
    # Paired outward climbs in the 2014 south view; returns occupy the inner lane.
    for x0, x1, y0, y1, z0, z1 in [
        (21.8, 15.2, 2.95, 4.27, 0.14, 2.90),
        (15.2, 21.8, 1.63, 2.95, 2.90, 5.27),
        (21.8, 15.2, 2.95, 4.27, 5.27, 7.40),
        (15.2, 21.8, 1.63, 2.95, 7.40, 9.66),
    ]:
        n = 15
        step = (x1 - x0) / n
        for i in range(n):
            x = x0 + step * i
            low = z0 + (z1 - z0) * i / n
            hi = low + (z1 - z0) / n
            m.face(
                [(x, y0, hi), (x + step, y0, hi), (x + step, y1, hi), (x, y1, hi)],
                p['Stone'],
            )
            m.face([(x, y0, low), (x, y1, low), (x, y1, hi), (x, y0, hi)], p['Plaster'])
        for y in (y0, y1):
            m.face(
                [
                    (x0, y, z0 - 0.17),
                    (x1, y, z1 - 0.17),
                    (x1, y, z1 + 0.86),
                    (x0, y, z0 + 0.86),
                ],
                p['Plaster'],
            )
        m.face(
            [
                (x0, y0, z0 - 0.17),
                (x0, y1, z0 - 0.17),
                (x1, y1, z1 - 0.17),
                (x1, y0, z1 - 0.17),
            ],
            p['Plaster'],
        )
    for x, y, z, w, d in [
        (14.22, 2.55, 2.90, 1.96, 3.45),
        (22.39, 3.03, 5.27, 1.18, 2.80),
        (14.68, 2.95, 7.40, 1.04, 2.64),
        (22.39, 3.08, 9.66, 1.18, 2.90),
    ]:
        m.box(x, y, z - 0.085, w, d, 0.17, p['Plaster'])
    return m


def club_north_front(p, near):
    """Terracotta north ground storey with dark multi-light windows and a pale plinth.

    Bay positions are read off the 2019 street view from Tonghe Road (photo-estimated,
    about a metre of bearing uncertainty); the west block's north wall is blank there.
    """
    m = Mesh()
    bays = [(11.3, 13.7), (16.0, 17.6), (18.1, 20.4), (20.7, 22.9), (24.6, 26.0)]
    # window_row consumes the openings left to right, so mirror the bays in order.
    for origin, width, windows in (
        ((28.88, 14.89), 20.06, [(28.88 - b, 28.88 - a) for a, b in reversed(bays)]),
        ((8.82, 16.63), 7.72, []),
    ):
        row = Mesh()
        face(row, 0, width, -0.70, 0.42, 0, p['Plaster'])
        window_row(
            row,
            width,
            0.42,
            5.27,
            windows,
            0.42,
            2.67,
            p,
            near,
            wall=p['Terracotta'],
            club=True,
            depth=-0.16,
            lights=3,
        )
        mounted(m, '北底层墙', row, origin, math.pi)
    return m


def club(p, near):
    m = Mesh()
    ring = club_outline()
    upper = Mesh()
    deck(upper, ring, 5.27, p['Reveal'], down=True)
    deck(upper, ring, 9.66, p['Roof'])
    for a, b in zip(ring, ring[1:] + ring[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        # The visible west corners and south/east glazing wrap the upper volume.
        glazed = (
            a[1] < 4.36
            and b[1] < 4.36
            or a[0] < 2.36
            and b[0] < 2.36
            or a[0] > 30
            and b[0] > 30
            or a[1] >= 15.76
            and b[1] >= 15.76
            or max(a[0], b[0]) <= 1.06
        )
        if glazed:
            tier(upper, a, b, 5.27, 5.93, p['Plaster'])
            tier(upper, a, b, 5.93, 8.35, p['Curtain'])
            tier(upper, a, b, 8.35, 9.66, p['Plaster'])
            frame = Mesh()
            for z in (5.94, 7.38, 7.93, 8.30):
                face(frame, 0, length, z, z + 0.044, -0.035, p['ClubFrame'])
            # One frame per straight light, with continuous curved corner glazing.
            count = max(1, round(length / 0.84))
            for i in range(count):
                x = length * i / count
                face(
                    frame, x, min(length, x + 0.052), 5.93, 8.35, -0.051, p['ClubFrame']
                )
            if abs(a[1] - 15.77) < 0.01 and abs(b[1] - 15.77) < 0.01:
                # North main wing, four distinguishable dark casements in 2014.
                for x in (2.0, 6.1, 10.2, 14.3):
                    face(frame, x, x + 1.80, 6.02, 7.85, -0.059, p['Glass'])
                    face(frame, x + 0.86, x + 0.91, 6.02, 7.85, -0.071, p['ClubFrame'])
            mounted(upper, '窗格', frame, a, math.atan2(dy, dx))
        else:
            tier(upper, a, b, 5.27, 9.66, p['Plaster'])
    m.add_part('错台平屋面与绕角长窗', upper)
    lower = Mesh()
    # The roof projects over the ground storey. South stair and landing remain open.
    ground = [
        (2.1, 4.12),
        (3.55, 4.12),
        (3.55, 1.52),
        (13.24, 1.52),
        (13.24, 5.67),
        (28.88, 5.67),
        (28.88, 14.89),
        (8.82, 14.89),
        (8.82, 16.63),
        (1.10, 16.63),
        (1.10, 4.12),
    ]
    for a, b in zip(ground, ground[1:] + ground[:1]):
        # The two north-facing walls are built by club_north_front.
        if min(a[1], b[1]) < 14.8 or a[0] == b[0]:
            tier(lower, a, b, -0.70, 5.27, p['Plaster'])
    m.add_part('北底层墙', club_north_front(p, near))
    pane = Mesh()
    glass(pane, 0.90, 7.75, 0.42, 2.67, p, near, club=True, depth=-0.16, lights=7)
    mounted(lower, '西窗', pane, (1.10, 15.6), -math.pi / 2)
    for x in (4.2, 12.9):
        lower.box(x, 0.42, 2.54, 0.32, 0.36, 5.46, p['Plaster'])
    for x in (16.0, 22.6, 29.5):
        lower.box(x, 4.70, 2.50, 0.42, 0.48, 5.54, p['Plaster'])
    for x, y, width in [(7.0, 1.52, 3.05), (24.95, 5.67, 3.3)]:
        entry = Mesh()
        face(entry, 0, width, 0.26, 2.67, -0.055, p['Door'])
        glass(entry, 0.13, width - 0.13, 0.38, 2.49, p, near, club=True, depth=-0.21)
        mounted(lower, '南下层门口', entry, (x, y))
    lower.box(8.27, 0.77, 2.92, 10.98, 1.47, 0.22, p['Plaster'])
    lower.box(8.27, 0.14, 3.48, 10.98, 0.20, 0.91, p['Plaster'])
    m.add_part('退入底层及南平台', lower)
    m.add_part('南侧露天折返梯', club_stair(p))
    roof = Mesh()
    roof.box(26.7, 10.3, 10.34, 4.45, 8.78, 1.36, p['Plaster'], bottom=False)
    # The cover overhangs the penthouse by about a metre in the 2019 south-east view.
    roof.box(26.7, 10.3, 11.10, 6.45, 10.78, 0.16, p['RoofDark'])
    vent = Mesh()
    for x in (0.4, 2.75):
        face(vent, x, x + 0.70, 10.10, 10.82, -0.03, p['Frame'])
    mounted(roof, '屋顶小间窗', vent, (24.475, 5.91))
    # A low perimeter rail above the pale coping: seen on the north wing in 2014 and on
    # the west and south-west parapets in the institute's own aerial photo. Only the east
    # wing's south edge, where the stair's top landing meets the roof, is left open; the
    # east side is taken as continuous but is not directly evidenced.
    for a, b in zip(ring, ring[1:] + ring[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        segment = Mesh()
        segment.box(
            length / 2, 0.06, 9.70, length, 0.12, 0.08, p['Plaster'], bottom=False
        )
        if abs(a[1] - 4.35) > 0.01 or abs(b[1] - 4.35) > 0.01:
            segment.box(length / 2, 0.08, 9.98, length, 0.032, 0.038, p['Frame'])
            for i in range(max(1, math.ceil(length / 1.95))):
                x = length * i / max(1, math.ceil(length / 1.95))
                segment.box(x, 0.08, 9.87, 0.038, 0.032, 0.26, p['Frame'])
        mounted(roof, '屋沿', segment, a, math.atan2(dy, dx))
    # West portion of the southern frontage has a projecting flat roof lip.
    roof.box(8.55, 0.35, 9.76, 10.65, 1.52, 0.20, p['Plaster'])
    m.add_part('东端有檐屋顶小间', roof)
    return m


def stair_roof_return(m, wall, roof):
    strip = [(0, 0), (4.24, 0), (4.24, 8.78), (0, 8.78)]
    for i in (0, 1, 3):
        tier(m, strip[i], strip[(i + 1) % 4], 13.56, 16.38, wall)
    deck(m, strip, 16.38, roof)


def far_activity(wall, shade):
    m = Mesh()
    # Large openings and stepped silhouette, sharing the release palette.
    front = Mesh()
    width = 19.75
    for lo, hi in ((-0.65, 4.47), (6.42, 7.77), (9.72, 13.56)):
        face(front, 0, width, lo, hi, 0, wall)
    for lo in (4.47, 7.77):
        for left, right in (
            (0, 4.12),
            (7.23, 7.60),
            (10.69, 11.05),
            (14.13, 14.53),
            (17.62, 18.03),
            (19.35, width),
        ):
            face(front, left, right, lo, lo + 1.95, 0, wall)
        face(front, 4.12, width, lo, lo + 1.95, 1.42, shade)
    for x in (0.65, 4.12, 7.60, 11.05, 14.53, 18.03):
        width = min(3.03, 19.4 - x)
        face(front, x, x + width, 10.71, 12.74, -0.036, shade)
        face(front, x, x + width, 0.82, 2.69, -0.036, shade)
    mounted(m, '北侧敞廊', front, (26.08, 8.78), math.pi)
    ring = [(0, 0), (26.08, 0), (26.08, 8.78), (6.33, 8.78), (6.33, 15.55), (0, 15.55)]
    for i in (0, 1, 3, 4, 5):
        tier(m, ring[i], ring[(i + 1) % 6], -0.65, 13.56, wall)
    deck(m, [(4.24, 0), (26.08, 0), (26.08, 8.78), (4.24, 8.78)], 13.56, shade)
    cap = [(0, 8.78), (6.33, 8.78), (6.33, 15.55), (0, 15.55)]
    for i in (1, 2, 3):
        tier(m, cap[i], cap[(i + 1) % 4], 13.56, 16.38, wall)
    tier(m, (4.24, 8.78), cap[1], 13.56, 16.38, wall)
    stair_roof_return(m, wall, shade)
    deck(m, cap, 16.38, shade)
    entry = Mesh()
    for j in range(4):
        for x in (0.89, 3.93):
            face(entry, x, x + 1.39, 4.13 + j * 3.18, 6.14 + j * 3.18, -0.033, shade)
    face(entry, 1.07, 5.32, 0.37, 2.68, -0.035, shade)
    mounted(m, '北端入口', entry, (6.33, 15.55), math.pi)
    south = Mesh()
    for j in range(4):
        for i in range(6):
            x = 1.07 + i * 4.19
            face(south, x, x + 1.73, 0.83 + j * 3.3, 2.45 + j * 3.3, -0.04, shade)
    mounted(m, '南窗', south, (0, 0))
    return m


def far_club(wall, shade):
    m = Mesh()
    ring = [
        (2.35, 3),
        (2.35, 0.80),
        (3.15, 0),
        (14.17, 0),
        (14.17, 4.35),
        (30.14, 4.35),
        (30.14, 15.77),
        (9.42, 15.77),
        (9.42, 17.62),
        (0.80, 17.62),
        (0, 16.82),
        (0, 3.7),
    ]
    deck(m, ring, 9.66, shade)
    for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
        if i in (0, 1, 2, 4, 5, 6, 8, 9, 10, 11):
            tier(m, a, b, 5.27, 5.93, wall)
            tier(m, a, b, 5.93, 8.35, shade)
            tier(m, a, b, 8.35, 9.66, wall)
        else:
            tier(m, a, b, 5.27, 9.66, wall)
    deck(m, ring, 5.27, wall, down=True)
    walls(
        m,
        [
            (1.1, 4.1),
            (3.55, 4.1),
            (3.55, 1.52),
            (13.24, 1.52),
            (13.24, 5.67),
            (28.88, 5.67),
            (28.88, 14.89),
            (8.82, 14.89),
            (8.82, 16.63),
            (1.1, 16.63),
        ],
        -0.7,
        5.27,
        wall,
    )
    m.box(26.7, 10.3, 10.38, 4.45, 8.78, 1.44, wall, bottom=False)
    return m


def activity_height(h):
    # Section 1-1, room floor ±0.000, exterior −0.450 (Nanning 2026-11-25).
    # Preserve the photographed entrance steps and map each storey separately.
    levels = [
        (0, 0),
        (0.42, 0.45),
        (3.44, 3.95),
        (6.74, 7.45),
        (10.04, 11.05),
        (13.56, 14.75),
        (16.38, 18.95),
    ]
    for (a, b), (c, d) in zip(levels, levels[1:]):
        if h <= c:
            return b + (h - a) * (d - b) / (c - a)
    return 18.95 + h - 16.38


def build(building, z, colors, detail):
    is_activity = building['id'] == ACTIVITY
    if detail:
        palette = finishes(colors, True)
        mesh = activity(palette, True) if is_activity else club(palette, True)
    else:
        builder = far_activity if is_activity else far_club
        mesh = builder(colors['white'], colors['glass'])
    if is_activity:
        # SW -> SE follows the mapped main wing, just over one degree north of east.
        angle = math.atan2(0.46, 26.08)
        origin = (-397.41, -481.30)

        # Register the permit plan to the OSM south edge. The two sheet axes
        # measure 496 and 221 pixels, at 19.2 px/m against its 2.95 m scale.
        def plan(x, y, h):
            east = (
                x * 5.32 / 6.33
                if x <= 6.33
                else 5.32 + (x - 6.33) * (25.90 - 5.32) / 19.75
            )
            north = y * 9.60 / 8.78 if y <= 8.78 else 9.60 + (y - 8.78) * (2.10 / 6.77)
            if y > 15.55:  # Entrance steps and ramp project beyond the survey wall.
                north = 11.70 + y - 15.55
            return east, north, activity_height(h)

        mesh.v = [plan(x, y, h) for x, y, h in mesh.v]
    else:
        angle = math.atan2(-0.03, 11.83)
        origin = (-431.70, -507.75)
    mesh.rotate_z(0, 0, angle)
    mesh.v = [(x + origin[0], y + origin[1], h + z) for x, y, h in mesh.v]
    return mesh
