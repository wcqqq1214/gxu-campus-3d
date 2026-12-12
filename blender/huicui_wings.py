"""Huicui long elevations. Each wing faces local +Y, with its loggia at -X."""

import math

from geometry import Mesh


def panel(m, x, y, h, w, height, mat):
    a, b, lo, hi = x - w / 2, x + w / 2, h - height / 2, h + height / 2
    m.face([(b, y, lo), (a, y, lo), (a, y, hi), (b, y, hi)], mat)


def window(m, c, detail, x, y, h, w, height, cols, rows, light=False):
    """Dark recess, glazing and separate horizontal/vertical metal profiles."""
    sash = c['huiSash']
    glass = c['metal'] if light else c['huiDiningGlass']
    if not detail:
        panel(m, x, y + 0.04, h, w, height, glass)
        return
    panel(m, x, y + 0.025, h, w + 0.105, height + 0.12, sash)
    panel(m, x, y + 0.045, h, w, height, glass)
    if cols == 3 and height < 3:
        # Translucent-looking curtain bands below the transom visible at the lobby.
        bottom = h - height / 2
        curtain = c['huiAluminium'] if light else c['metal']
        fraction = rows[0] if len(rows) == 2 else 0.44
        panel(
            m,
            x,
            y + 0.052,
            bottom + height * fraction / 2,
            w - 0.04,
            height * fraction,
            curtain,
        )
        for j in range(1, 12):
            if j % 4:
                panel(
                    m,
                    x + w * (j / 12 - 0.5),
                    y + 0.056,
                    bottom + height * fraction / 2,
                    0.019,
                    height * fraction,
                    c['huiSoffit'],
                )
        if len(rows) == 2 and round(x) in (-30, -14, 2, 22, 30):
            a, b = x - w / 6 + 0.024, x + w / 6 - 0.024
            lo, hi = bottom + height * rows[0], bottom + height * rows[1]
            pane = [
                (b, y + 0.34, lo),
                (a, y + 0.34, lo),
                (a, y + 0.095, hi),
                (b, y + 0.095, hi),
            ]
            m.face(pane, c['huiMirror'])
            for u, v in zip(pane, pane[1:] + pane[:1]):
                m.line(u, v, 0.027, sash, 5)
    for i in range(1, cols):
        m.box(x + w * (i / cols - 0.5), y + 0.063, h, 0.053, 0.051, height, sash)
    for f in rows:
        panel(m, x, y + 0.092, h + height * (f - 0.5), w, 0.063, sash)
    m.box(x, y + 0.068, h - height / 2 - 0.045, w + 0.13, 0.16, 0.065, sash)


def stone_grid(m, c, x, y, w, lo, hi, cols, rows):
    for i in range(1, cols):
        panel(
            m, x + w * (i / cols - 0.5), y, (lo + hi) / 2, 0.019, hi - lo, c['huiJoint']
        )
    for i in range(1, rows):
        panel(m, x, y + 0.005, lo + (hi - lo) * i / rows, w, 0.019, c['huiJoint'])


def wing_front(c, detail, north, half, front, rear):
    m = Mesh()
    pink, trim, facing = c['pink'], c['huicuiTrim'], c['huiLimestone']
    mid = (front + rear) / 2
    depth = front - rear
    # The upper block projects beyond the square windows, but stops a full
    # bay short of the outer colonnade (lawn view and 338 degree street view).
    m.box(0, mid, 12.425, 2 * half, depth, 8.55, pink)
    stop = -36.1
    upper = front + 1.12
    end = half + 1.4
    span = end - stop
    centre = (stop + end) / 2
    m.box(centre, (upper + rear) / 2, 20.625, span, upper - rear, 7.85, pink)
    m.box(0, mid, 27.435, 2 * half, depth, 5.77, pink)
    for h, out, thick, mat in [
        (8.63, 0.19, 1.02, facing),
        (12.55, 0.31, 0.13, trim),
        (12.76, 0.17, 0.29, c['huicuiWall']),
        (12.97, 0.33, 0.14, trim),
        (16.57, 1.72, 0.33, trim),
        (24.50, 1.8, 0.32, trim),
    ]:
        m.box(0, front + out / 2 - 0.04, h, 2 * half + 0.5, out + 0.08, thick, mat)
    m.box(centre, upper + 0.30, 16.95, span + 0.14, 0.76, 0.46, c['huicuiWall'])
    m.box(centre, upper + 0.30, 24.48, span + 0.14, 0.8, 0.36, trim)
    for i in range(18):
        x = -34 + 4 * i
        for h, rows in [(10.86, (0.46,)), (14.58, (0.20, 0.59))]:
            window(m, c, detail, x, front, h, 2.32, 2.82, 3, rows, i % 5 == 2)
        if detail and i:
            for h in (10.86, 14.58):
                m.box(x - 2, front + 0.046, h, 1.52, 0.114, 3.34, pink)
                panel(m, x - 2, front + 0.108, h, 0.03, 3.34, c['huicuiWall'])
    # Paired slit windows beside the pale end pier.
    for x in () if north else (-37.8, -36.35):
        for h in (10.86, 14.58):
            window(m, c, detail, x, front, h, 0.65, 2.77, 1, (0.5,))
    for sign in (-1, 1):
        w = half - (38.68 if sign < 0 and not north else 36)
        x = sign * (half - w / 2)
        m.box(x, front + 0.105, 12.42, w, 0.22, 8.53, facing)
        if detail:
            stone_grid(m, c, x, front + 0.222, w, 8.17, 16.68, round(w / 1.5), 5)
    if detail:
        stone_grid(m, c, 0, front + 0.196, 72, 8.15, 9.12, 45, 1)

    pitch = span / 60
    for i in range(61):
        x = stop + i * pitch
        m.box(x, upper + 0.31, 20.79, 0.145, 0.68, 7.17, pink)
        if i == 60:
            continue
        # The eastern end has slimmer grouped openings and blind intervals.
        if i in (52, 55) or (not north and i in (2, 5, 8)):
            continue
        w = 0.62 if i >= 49 or (not north and i < 10) else 0.83
        for h in (19.02, 22.91):
            window(
                m,
                c,
                detail,
                x + pitch / 2,
                upper,
                h,
                w,
                2.03,
                1,
                (0.5,),
                (h < 20 and 26 <= i <= 42) or i % 8 == 1,
            )
    if not north:
        for i in range(19):
            window(m, c, detail, -36 + i * 4, front, 27.16, 2.26, 3.13, 2, (0.23, 0.64))
        m.box(0, front + 0.12, 28.96, 2 * half, 0.33, 0.13, trim)
    # White overhanging cap and the reveal under the open corner.
    overhang = 0.03 if north else 1.3
    m.box(
        0,
        mid + (overhang - 1.28) / 2,
        30.26,
        2 * half + 2.9,
        depth + overhang + 1.28,
        0.27,
        trim,
    )
    m.box(-39, mid, 16.72, 6.1, depth + 0.2, 0.24, trim)
    m.box(-39, mid, 24.47, 6.2, depth + 0.2, 0.24, trim)
    return m


def loggia(c, detail, half, front, rear):
    """The three exposed round posts line the end, not the long elevation."""
    m = Mesh()
    x = -half + 0.91
    for y in (front - 0.82, (front + rear) / 2, rear + 0.88):
        m.cylinder(x, y, 20.59, 0.445, 7.69, c['huicuiTrim'], 20 if detail else 10)
        m.box(-38.83, y, 24.16, 5.7, 0.33, 0.46, c['huiLimestone'])
    m.box(x, (rear + front) / 2, 24.13, 0.53, front - rear, 0.45, c['huicuiTrim'])
    for a, b in [
        ((-36.05, front - 0.22), (-half + 0.24, front - 0.22)),
        ((-half + 0.24, front - 0.22), (-half + 0.24, rear + 0.22)),
        ((-half + 0.24, rear + 0.22), (-36.05, rear + 0.22)),
    ]:
        n = round((abs(b[0] - a[0]) + abs(b[1] - a[1])) / 1.6)
        for i in range(n):
            m.box(
                a[0] + (b[0] - a[0]) * i / n,
                a[1] + (b[1] - a[1]) * i / n,
                17.32,
                0.061,
                0.061,
                1,
                c['huicuiFrame'],
            )
        for dy in (0.17, 0.34, 0.51, 0.68, 0.85, 1.02) if detail else (0.5, 1.02):
            m.line(
                (*a, 16.84 + dy),
                (*b, 16.84 + dy),
                0.024 if dy < 1 else 0.043,
                c['huicuiFrame'],
                5,
            )
    return m


def end_wall(c, detail, half, front, rear, open_end):
    """Return wall drawn in elevation and rotated onto the short side."""
    m = Mesh()
    width = front - rear
    facing = c['huiLimestone']
    trim = c['huicuiTrim']
    for h, reach, t in [
        (8.63, 0.26, 1),
        (12.59, 0.37, 0.14),
        (12.98, 0.37, 0.14),
        (16.56, 1.77, 0.33),
        (24.51, 1.78, 0.31),
    ]:
        m.box(0, half + reach / 2 - 0.025, h, width + 0.32, reach + 0.05, t, trim)
    sign = 1 if open_end else -1
    m.box(sign * (width / 2 - 2.29), half + 0.105, 12.44, 4.61, 0.27, 8.47, facing)
    if detail:
        stone_grid(
            m, c, sign * (width / 2 - 2.29), half + 0.248, 4.61, 8.21, 16.64, 3, 5
        )
    for i in range(3):
        for h in (10.86, 14.58):
            window(
                m, c, detail, sign * (2.83 - 4.3 * i), half, h, 2.3, 2.79, 3, (0.45,)
            )
    plane = 36.1 if open_end else half + 1.4
    if not open_end:
        m.box(-0.56, plane + 0.055, 20.61, width + 1.12, 0.12, 7.78, facing)
        if detail:
            stone_grid(m, c, -0.56, plane + 0.125, width + 1.12, 16.75, 24.42, 13, 5)
        m.box(-0.56, plane + 0.1, 16.91, width + 1.12, 0.32, 0.39, c['huicuiWall'])
    for h in (19.05, 22.84):
        window(
            m,
            c,
            detail,
            -1,
            plane + (0.13 if not open_end else 0),
            h,
            1.67,
            2.56,
            2,
            (0.42,),
        )
    for i in range(4):
        window(m, c, detail, -6 + i * 4, half, 27.15, 2.21, 3.1, 2, (0.24, 0.62))
    m.box(-sign * (width / 2 - 1.1), half + 0.1, 27.49, 2.2, 0.24, 5.87, facing)
    m.box(0, half + 0.13, 28.94, width, 0.31, 0.12, trim)
    m.rotate_z(0, 0, sign * math.pi / 2)
    m.v = [(x, y + (front + rear) / 2, h) for x, y, h in m.v]
    return m
