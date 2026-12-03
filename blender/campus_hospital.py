"""East campus hospital. Metric frame follows the mapped west wall, north to south."""

import math
from pathlib import Path

from geometry import Mesh, tile_material
from humanities_facades import finish
from south_gate import inscription

FEATURE = 'way/759170267'
MODEL_ID = 'gxu-campus-hospital'
SIGN_FONT = Path(__file__).parent / 'fonts/GXUHospitalSign.ttf'
SPAN = 32.38
WEST_DEPTH = 13.584
NOTCH = 18.655
HALL_END = 41.745
DEPTH = 51.15
PARAPET = 12.45
HALL = 5.05
FLOOR = 0.83


def frame(building):
    ring = building['polygons'][0][0]
    # Find the mapped western end even when the ring starts at another corner.
    origin = min(ring, key=lambda p: p[0])
    south = min(ring, key=lambda p: p[1])
    angle = math.atan2(south[1] - origin[1], south[0] - origin[0])
    c, s = math.cos(angle), math.sin(angle)

    def world(u, v):
        return origin[0] + c * u - s * v, origin[1] + s * u + c * v

    return world


def finishes(colors, detail):
    palette = {
        'wall': (0.80, 0.655, 0.53),
        'belt': (0.61, 0.385, 0.34),
        'soffit': (0.61, 0.57, 0.49),
        'roof': (0.213, 0.216, 0.205),
        'frame': (0.64, 0.67, 0.66),
        'glass': (0.17, 0.235, 0.255),
        'upperGlass': (0.32, 0.41, 0.49),
        'door': (0.068, 0.103, 0.113),
        'red': (0.52, 0.024, 0.034),
        'white': (0.92, 0.90, 0.85),
        'stone': (0.34, 0.30, 0.25),
        'step': (0.48, 0.46, 0.42),
        'parking': (0.30, 0.265, 0.22),
        'foliage': (0.113, 0.196, 0.073),
        'ac': (0.73, 0.70, 0.64),
        'grille': (0.275, 0.29, 0.28),
    }
    mats = {}
    for key, rgb in palette.items():
        name = f'{MODEL_ID}-{key}'
        mats[key] = finish(colors, name, rgb, 0.4 if 'glass' in key.lower() else 0.78)
    if detail:
        tile = f'{MODEL_ID}-porcelain'
        tile_material(colors, tile, 'campus-hospital-tile.png', palette['wall'])
        mats['wall'] = colors[tile]
        name = f'{MODEL_ID}-stone-courses'
        tile_material(colors, name, 'materials-retaining-stone.jpg', palette['stone'])
        mats['stone'] = colors[name]
    mats['paving'] = mats['step']
    if detail:
        name = f'{MODEL_ID}-approach-slabs'
        tile_material(colors, name, 'campus-hospital-paving.png', palette['step'])
        mats['paving'] = colors[name]
    return mats


def pane(
    m,
    x,
    y,
    bottom,
    width,
    height,
    mats,
    detail,
    *,
    panes=2,
    bars=False,
    door=False,
    upper=False,
):
    # Back glass sits in a shallow reveal. A continuous headlight spans the sashes.
    glass = mats['door' if door else 'upperGlass' if upper else 'glass']
    m.box(x, y + 0.075, bottom + height / 2, width, 0.035, height, glass)
    thick = 0.045 if not door else 0.068
    for end in (0, 1):
        m.box(
            x,
            y + 0.03,
            bottom + end * height,
            width + thick,
            0.11,
            thick,
            mats['frame'],
        )
        m.box(
            x + (end - 0.5) * width,
            y + 0.03,
            bottom + height / 2,
            thick,
            0.11,
            height,
            mats['frame'],
        )
    if detail or door:
        rail = 0.70 if door else 0.74
        transom = 1 - rail
        m.box(
            x,
            y + 0.048,
            bottom + (1 - transom / 2) * height,
            width - 0.05,
            0.008,
            height * transom - 0.03,
            mats['door' if upper else 'glass'],
        )
        for idx in range(1, panes):
            m.box(
                x + width * (idx / panes - 0.5),
                y + 0.036,
                bottom + height / 2,
                thick,
                0.06,
                height,
                mats['frame'],
            )
        m.box(x, y + 0.035, bottom + rail * height, width, 0.07, thick, mats['frame'])
    if detail and bars:
        for idx in range(1, 12):
            m.box(
                x + width * (idx / 12 - 0.5),
                y - 0.029,
                bottom + height / 2,
                0.018,
                0.025,
                height,
                mats['frame'],
            )
        m.box(x, y - 0.025, bottom + height * 0.37, width, 0.03, 0.022, mats['frame'])


def window_row(m, left, right, y, sill, height, openings, mats, detail, *, top=False):
    edge = left
    for x, width in openings:
        start = x - width / 2
        m.box(
            (edge + start) / 2,
            y + 0.12,
            sill + height / 2,
            start - edge,
            0.24,
            height,
            mats['wall'],
        )
        pane(m, x, y, sill, width, height, mats, detail, bars=not top, upper=top)
        edge = x + width / 2
    m.box(
        (edge + right) / 2,
        y + 0.12,
        sill + height / 2,
        right - edge,
        0.24,
        height,
        mats['wall'],
    )


def fascia(m, x, y, z, width, mats, depth):
    m.box(x, y, z, width, depth, 0.145, mats['wall'])
    m.box(x, y - depth / 2 - 0.012, z + 0.038, width, 0.025, 0.065, mats['belt'])


def equipment(m, x, y, z, mats):
    m.box(x, y - 0.18, z, 0.76, 0.37, 0.54, mats['ac'])
    for i in range(5):
        m.box(
            x - 0.14,
            y - 0.375,
            z - 0.15 + i * 0.075,
            0.34,
            0.012,
            0.028,
            mats['grille'],
        )


def cross(m, x, y, z, size, mats):
    disk = mats['red']
    mark = mats['white']
    corners = [
        (
            x
            + size
            * (0.45 + 0.065 * math.cos(i * math.tau / 6))
            * math.cos(i * math.tau / 24),
            y,
            z
            + size
            * (0.45 + 0.065 * math.cos(i * math.tau / 6))
            * math.sin(i * math.tau / 24),
        )
        for i in range(24)
    ]
    m.face(corners, disk)
    m.box(x, y - 0.02, z, size * 0.65, 0.032, size * 0.25, mark)
    m.box(x, y - 0.041, z, size * 0.25, 0.024, size * 0.65, mark)


def slope(m, x, y, width, run, high, low, mat):
    """Top descends outward, towards negative y. Bury side walls below grade."""
    l, r = x - width / 2, x + width / 2
    end = y - run
    top = [(l, end, low), (r, end, low), (r, y, high), (l, y, high)]
    m.face(top, mat)
    for a, b in zip(top, top[1:] + top[:1]):
        m.face([(a[0], a[1], low - 0.46), (b[0], b[1], low - 0.46), b, a], mat)


def stairs(m, x, width, y, run, high, low, count, mat):
    for i in range(count):
        level = high - (high - low) * (i + 1) / (count + 1)
        bottom = low - 0.4
        m.box(
            x,
            y - (i + 0.5) * run / count,
            (bottom + level) / 2,
            width,
            run / count,
            level - bottom,
            mat,
        )


def west_front(m, mats, detail, ground):
    left, right = 3.85, SPAN - 3.85
    for x in (left / 2, SPAN - left / 2):
        m.box(x, 0.15, (PARAPET - 1.5) / 2, left, 0.3, PARAPET + 1.5, mats['wall'])
        for z in (3.76, 7.35, 10.96):
            m.box(x, -0.012, z, left, 0.032, 0.13, mats['belt'])
    width = right - left
    center = SPAN / 2
    pitch = 2.64
    xs = [center + i * pitch for i in range(-4, 5)]
    back = 0.30
    sill1, sill2, sill3 = 1.55, 5.22, 8.80
    # Ground-floor sill and head stop either side of the three door bays.
    opening = 7.60
    for sign in (-1, 1):
        x = center + sign * (width + opening) / 4
        w = (width - opening) / 2
        m.box(x, back + 0.12, (sill1 - 1.5) / 2, w, 0.24, sill1 + 1.5, mats['wall'])
        m.box(x, back + 0.105, 0.17, w, 0.28, 1.40, mats['stone'])
        edge = (
            (left, center - opening / 2) if sign < 0 else (center + opening / 2, right)
        )
        windows = xs[:3] if sign < 0 else xs[-3:]
        window_row(
            m, *edge, back, sill1, 1.73, [(s, 1.74) for s in windows], mats, detail
        )
        m.box(x, back + 0.12, 3.52, w, 0.24, 0.48, mats['wall'])
    for x in (left / 2, SPAN - left / 2):
        m.box(x, -0.014, 0.17, left, 0.04, 1.4, mats['stone'])
    for i in (-1, 0, 1):
        x = center + i * opening / 3
        pane(m, x, 0.18, FLOOR, opening / 3 - 0.22, 2.93, mats, detail, door=True)
    for i in range(4):
        m.box(
            center + opening * (i / 3 - 0.5),
            0.20,
            (3.77 + FLOOR) / 2,
            0.23,
            0.32,
            3.77 - FLOOR,
            mats['wall'],
        )
    top = 3.76
    for sill, height in ((sill2, 1.69), (sill3, 1.64)):
        m.box(
            center, back + 0.12, (top + sill) / 2, width, 0.24, sill - top, mats['wall']
        )
        window_row(
            m,
            left,
            right,
            back,
            sill,
            height,
            [(x, 1.70) for x in xs],
            mats,
            detail,
            top=sill == sill3,
        )
        top = sill + height
    m.box(
        center,
        back + 0.12,
        (top + PARAPET) / 2,
        width,
        0.24,
        PARAPET - top,
        mats['wall'],
    )
    m.box(
        center, 0.16, (10.92 + PARAPET) / 2, width, 0.32, PARAPET - 10.92, mats['wall']
    )
    for z in (3.73, 7.30, 10.91):
        fascia(m, center, 0.025, z, width, mats, 0.65)
    # The outer two lettering boards flank the circular medical emblem on a thin rack.
    fascia(m, center, -1.31, 3.81, 9.6, mats, 3.25)
    for dx in (-2.0, 0, 2.0):
        if detail:
            for s in (-0.34, 0.34):
                m.line(
                    (center + dx + s, -2.25, 3.88),
                    (center + dx + s * 0.84, -2.56, 4.68),
                    0.029,
                    mats['grille'],
                )
        if dx:
            m.box(center + dx, -2.57, 4.71, 0.78, 0.06, 0.82, mats['white'])
            m.extend(
                inscription(
                    '医' if dx < 0 else '院',
                    center + dx,
                    -2.618,
                    4.72,
                    0.72,
                    0.72,
                    mats['red'],
                    False,
                    flat=True,
                    font_path=SIGN_FONT,
                    curve_resolution=2,
                )
            )
        else:
            m.box(center, -2.57, 4.73, 0.86, 0.054, 0.86, mats['white'])
            cross(m, center, -2.616, 4.73, 0.84, mats)
    foot = ground(center, -4.15)
    m.box(center, -1.06, (FLOOR - 0.75) / 2, 10.45, 2.75, FLOOR + 0.75, mats['step'])
    for side in (-1, 1):
        stairs(
            m, center + side * 3.42, 3.52, -2.435, 1.55, FLOOR, foot, 5, mats['step']
        )
        m.box(center + side * 5.28, -1.98, 0.33, 0.28, 4.29, 1.58, mats['step'])
    slope(
        m,
        center,
        -2.435,
        3.32,
        2.35,
        FLOOR + 0.002,
        ground(center, -4.785) - 0.035,
        mats['step'],
    )
    if detail:
        for dx in (-5.04, -1.70, 1.70, 5.04):
            for yy, zz in [(-2.28, FLOOR), (-4.05, foot)]:
                m.line(
                    (center + dx, yy, zz),
                    (center + dx, yy, zz + 0.86),
                    0.04,
                    mats['frame'],
                )
            m.line(
                (center + dx, -2.28, FLOOR + 0.86),
                (center + dx, -4.05, foot + 0.86),
                0.044,
                mats['frame'],
            )
        for x in (22.85, 23.54):
            m.line((x, -0.07, 3.89), (x, -0.07, 10.83), 0.061, mats['white'])
        for dx in (-4.12, -1.38, 1.38, 4.12):
            m.box(center + dx, -1.29, 3.64, 0.20, 2.98, 0.22, mats['soffit'])
        for x, z in [
            (8.8, 2.35),
            (23.0, 1.55),
            (23.0, 2.16),
            (25.75, 1.60),
            (26.85, 4.14),
            (26.85, 4.73),
            (27.74, 4.15),
            (12.55, 7.68),
            (27.48, 7.68),
        ]:
            equipment(m, x, back - (0.14 if z > 3.7 else 0), z, mats)


def north_front(mats, detail, ground):
    # Local x runs east to west (viewer right), y south. Rotate into the building frame.
    m = Mesh()

    def at(x, y):
        return ground(y, -x)

    for left, right, top in [(-WEST_DEPTH, 0, PARAPET), (-HALL_END, -WEST_DEPTH, HALL)]:
        w = right - left
        mid = (left + right) / 2
        m.box(mid, 0.21, (top - 1.5) / 2, w, 0.42, top + 1.5, mats['wall'])
        plinth_top = 1.30 if top == PARAPET else 0.93
        plinth_bottom = -0.69
        m.box(
            mid,
            -0.014,
            (plinth_top + plinth_bottom) / 2,
            w,
            0.04,
            plinth_top - plinth_bottom,
            mats['stone'],
        )
        for z in (3.76, 7.35, 10.96):
            if z < top:
                m.box(mid, -0.012, z, w, 0.032, 0.16, mats['belt'])
    # Frames lie proud of the tiled end wall; guard bars are confined to visible storeys.
    for lev, sill in enumerate((1.48, 5.16, 8.77)):
        for pos in (2.75, 5.63, 8.53, 11.40):
            pane(
                m,
                -pos,
                -0.115,
                sill,
                1.26,
                1.89,
                mats,
                detail,
                bars=lev < 2,
                upper=lev == 2,
            )
    cross(m, -12.53, -0.12, 8.00, 0.78, mats)
    for letter, z in [('医', 7.00), ('院', 6.03)]:
        m.extend(
            inscription(
                letter,
                -12.53,
                -0.14,
                z,
                0.77,
                0.75,
                mats['red'],
                False,
                flat=True,
                font_path=SIGN_FONT,
                curve_resolution=2,
            )
        )
    ctr = -27.40
    for pos in (16.10, 20.70, 23.45, 32.65, 36.0, 39.2):
        pane(m, -pos, -0.115, 1.43, 1.22, 1.82, mats, detail, bars=True)
    pane(m, ctr, -0.125, FLOOR, 4.60, 2.63, mats, detail, panes=4, door=True)
    pane(m, -18.28, -0.12, FLOOR, 1.06, 2.03, mats, detail, door=True)
    fascia(m, ctr, -0.70, 3.92, 5.68, mats, 1.84)
    m.box(ctr, -0.90, (FLOOR - 0.85) / 2, 5.55, 1.80, FLOOR + 0.85, mats['step'])
    outer = -4.52
    foot = at(ctr, outer)
    stairs(m, ctr, 3.28, -1.8, 2.72, FLOOR, foot, 9, mats['step'])
    for sign in (-1, 1):
        slope(
            m, ctr + sign * 2.23, -1.80, 1.18, 2.72, FLOOR, foot - 0.025, mats['step']
        )
    # Auxiliary doorway and a railed return ramp running along the north wall.
    m.box(-18.28, -1.64, (FLOOR - 0.9) / 2, 1.86, 3.28, FLOOR + 0.9, mats['step'])
    run = 7.66
    ramp = Mesh()
    toe = at(-17.35 + run, -2.46) - 0.025
    slope(ramp, 0, 0, 1.63, run, FLOOR, toe, mats['step'])
    for side in (-0.77, 0.77):
        for height in (0.14, 0.74, 0.94):
            ramp.line(
                (side, 0, FLOOR + height),
                (side, -run, toe + height),
                0.032,
                mats['frame'],
            )
        if detail:
            for i in range(1, 46):
                f = i / 46
                z = FLOOR + f * (toe - FLOOR)
                ramp.line(
                    (side, -run * f, z + 0.14),
                    (side, -run * f, z + 0.74),
                    0.013,
                    mats['frame'],
                )
        for i in range(8):
            f = i / 7
            z = FLOOR + f * (toe - FLOOR)
            ramp.line(
                (side, -run * f, z), (side, -run * f, z + 0.94), 0.025, mats['frame']
            )
    ramp.v = [(-17.35 - y, -2.46 + x, z) for x, y, z in ramp.v]
    m.extend(ramp)
    # Follow both edges around the turn to the threshold, leaving the door clear.
    for a, b in [
        ((-17.35, -3.23), (-19.16, -3.23)),
        ((-19.16, -3.23), (-19.16, -0.22)),
        ((-17.35, -1.69), (-17.35, -0.22)),
    ]:
        for h in (0.14, 0.74, 0.94):
            m.line((*a, FLOOR + h), (*b, FLOOR + h), 0.032, mats['frame'])
        posts = math.ceil(math.dist(a, b) / 1.1)
        for i in range(posts + 1):
            x, y = (a[k] + (b[k] - a[k]) * i / posts for k in (0, 1))
            m.line((x, y, FLOOR), (x, y, FLOOR + 0.94), 0.025, mats['frame'])
        if detail:
            divisions = math.ceil(math.dist(a, b) / 0.17)
            for i in range(1, divisions):
                x, y = (a[k] + (b[k] - a[k]) * i / divisions for k in (0, 1))
                m.line((x, y, FLOOR + 0.14), (x, y, FLOOR + 0.74), 0.013, mats['frame'])
    if detail:
        for x, z in [
            (-1.75, 1.78),
            (-1.75, 2.38),
            (-4.52, 1.84),
            (-4.52, 2.44),
            (-14.65, 1.67),
            (-14.65, 2.27),
            (-34.36, 2.96),
        ]:
            equipment(m, x, -0.015, z, mats)
    m.v = [(y, -x, z) for x, y, z in m.v]
    return m


def build(building, colors, detail, elevation):
    if building['id'] != FEATURE:
        raise ValueError('Unexpected campus hospital footprint')
    mats = finishes(colors, detail)
    world = frame(building)
    datum = elevation(*world(SPAN / 2, -4.15))

    def ground(u, v):
        return elevation(*world(u, v)) - datum

    m = Mesh()
    # Upper roof is L-shaped. The north entrance fills the step at one storey.
    outline = [
        (0, 0),
        (SPAN, 0),
        (SPAN, DEPTH),
        (NOTCH, DEPTH),
        (NOTCH, WEST_DEPTH),
        (0, WEST_DEPTH),
    ]
    for a, b, bottom, top in [
        ((SPAN, 0), (SPAN, DEPTH), -1.8, PARAPET),
        ((SPAN, DEPTH), (NOTCH, DEPTH), -1.8, PARAPET),
        ((NOTCH, DEPTH), (NOTCH, HALL_END), -1.8, PARAPET),
        ((NOTCH, HALL_END), (NOTCH, WEST_DEPTH), HALL - 0.32, PARAPET),
        ((NOTCH, WEST_DEPTH), (0, WEST_DEPTH), HALL - 0.32, PARAPET),
        ((NOTCH, HALL_END), (0, HALL_END), -1.8, HALL),
    ]:
        m.face([(*a, bottom), (*b, bottom), (*b, top), (*a, top)], mats['wall'])
    # Abutting roof fields share boundaries; rims are narrow upstands above them.
    for u0, u1, v0, v1, top in [
        (0, SPAN, 0, WEST_DEPTH, PARAPET),
        (NOTCH, SPAN, WEST_DEPTH, DEPTH, PARAPET),
        (0, NOTCH, WEST_DEPTH, HALL_END, HALL),
    ]:
        m.face(
            [
                (u0, v0, top - 0.32),
                (u1, v0, top - 0.32),
                (u1, v1, top - 0.32),
                (u0, v1, top - 0.32),
            ],
            mats['roof'],
        )

    def coping(a, b, top):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        ix, iy = -0.20 * dy / length, 0.20 * dx / length
        aa, bb = (a[0] + ix, a[1] + iy), (b[0] + ix, b[1] + iy)
        m.face([(*a, top), (*b, top), (*bb, top), (*aa, top)], mats['wall'])
        m.face(
            [(*bb, top - 0.32), (*aa, top - 0.32), (*aa, top), (*bb, top)], mats['wall']
        )

    for a, b in zip(outline, outline[1:] + outline[:1]):
        # North and west walls already have a solid top return.
        if not (a[0] == b[0] == 0 or a[1] == b[1] == 0):
            coping(a, b, PARAPET)
    coping((NOTCH, HALL_END), (0, HALL_END), HALL)
    west_front(m, mats, detail, ground)
    m.extend(north_front(mats, detail, ground))

    # The photograph defines the pedestrian axis and flanking parking surfaces.
    # The two side strips end inside the observed courts, before the tree trunks.
    def plaza_point(column, row):
        v = -3.98 - row / 14 * 10.2
        u = SPAN / 2 + (column / 16 - 0.5) * (10.8 - 1.3 * row / 14)
        return u, v, ground(u, v) + 0.045

    for i in range(-6, 22):
        finish_id = mats['paving' if 0 <= i < 16 else 'parking']
        for j in range(14):
            a, b = plaza_point(i, j), plaza_point(i + 1, j)
            c, d = plaza_point(i + 1, j + 1), plaza_point(i, j + 1)
            m.face([a, d, c], finish_id)
            m.face([a, c, b], finish_id)
            if j == 13 or i == -6 or i == 21:
                for s, t in (
                    ([(d, c)] if j == 13 else [])
                    + ([(a, d)] if i == -6 else [])
                    + ([(c, b)] if i == 21 else [])
                ):
                    m.face(
                        [s, (s[0], s[1], s[2] - 0.16), (t[0], t[1], t[2] - 0.16), t],
                        finish_id,
                    )
    # Low trimmed beds seen on both sides of the entrance. No individual tree inferred.
    for left, right in [(1.0, 10.42), (21.97, 31.43)]:
        for i in range(6):
            a = left + (right - left) * i / 6
            b = left + (right - left) * (i + 1) / 6
            x = (a + b) / 2
            z = ground(x, -1.68)
            m.box(x, -1.58, z + 0.07, b - a, 1.62, 0.30, mats['stone'])
            m.box(x, -1.56, z + 0.27, b - a - 0.018, 1.41, 0.27, mats['foliage'])
            if detail:
                for j in range(3):
                    m.ellipsoid(
                        a + (j + 0.5) * (b - a) / 3,
                        -1.58,
                        z + 0.39,
                        0.39,
                        0.71,
                        0.20 + (i + j) % 3 * 0.04,
                        mats['foliage'],
                        8,
                        4,
                    )
    m.v = [(*world(u, v), z + datum) for u, v, z in m.v]
    return m


def survey_fields(building, datum, bounds):
    """Derived campus fields for the same OSM feature in the streaming manifest."""
    world = frame(building)
    origin = world(0, 0)
    entries = []
    for label, u, v, outward, width in [
        ('hospital-west', SPAN / 2, 0.18, world(0, -1), 7.60),
        ('hospital-north', 0.125, 27.40, world(-1, 0), 4.60),
    ]:
        angle = math.degrees(math.atan2(outward[0] - origin[0], outward[1] - origin[1]))
        entries.append(
            dict(
                id=label,
                polygon=0,
                center=[round(c, 4) for c in world(u, v)],
                bearing=round(angle % 360, 3),
                width=width,
                primary=label == 'hospital-west',
                status='estimated',
            )
        )
    return dict(
        height=PARAPET,
        elevation=round(datum, 3),
        modelBounds=bounds,
        form=dict(height=PARAPET, entrances=entries),
    )
