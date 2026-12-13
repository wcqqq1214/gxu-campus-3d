"""Civil college, looking south from inside the red-roofed north wing."""

import math

from civil_elevations import Elevation
from geometry import Mesh


def cut_wall(mesh, lining, axis, plane, center, width, floor, head):
    """Split the catalogue's vertical quads, including both sides of shared walls."""
    along = 1 - axis
    lo, hi = center - width / 2, center + width / 2
    for i in reversed(range(len(mesh.f))):
        face = mesh.f[i]
        a = mesh.v[face[0]]
        if abs(a[axis] - plane) > 0.05 or len(face) != 4:
            continue
        b, c, d = (mesh.v[k] for k in face[1:])
        # Corridor returns start along the header, extrusions along the sill.
        if a[2] > c[2]:
            a, b, c, d = c, d, a, b
        if (
            a[2] >= floor
            or abs(b[axis] - plane) > 0.05
            or c[2] < head
            or min(a[along], b[along]) > lo
            or max(a[along], b[along]) < hi
        ):
            continue
        mat = mesh.m.pop(i)
        mesh.f.pop(i)

        def at(t, h):
            f = (t - a[along]) / (b[along] - a[along])
            return (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]), h)

        left, right = (lo, hi) if a[along] < b[along] else (hi, lo)
        lining.face([a, at(left, a[2]), at(left, d[2]), d], mat)
        lining.face([at(right, b[2]), b, c, at(right, c[2])], mat)
        for bottom, top in ((a[2], floor), (head, c[2])):
            lining.face(
                [at(left, bottom), at(right, bottom), at(right, top), at(left, top)],
                mat,
            )


def lobby(shell, m, b, z, C):
    cx, cy = b['form']['entrances'][0]['flushEntrance']['returnGlazing']['corner']
    x = cx - 6.23
    # Retain the original pier spacing and transom, opening the central bay.
    for i in reversed(range(len(shell.f))):
        face = shell.f[i]
        if abs(shell.v[face[0]][0] - x) >= 1.68:
            continue
        pts = [shell.v[k] for k in face]
        if all(
            abs(a - x) < 1.68 and cy - 0.46 < y < cy and h < z + 6.88 for a, y, h in pts
        ):
            if max(p[2] for p in pts) < z + 2.66:
                shell.f.pop(i)
                shell.m.pop(i)
            else:
                for k, (a, y, h) in zip(face, pts):
                    if h < z + 2.63:
                        shell.v[k] = (a, y, z + 2.63)
    back = -489.4
    cut_wall(shell, m, 1, cy, x, 3.2, z + 0.1, z + 2.64)
    cut_wall(shell, m, 1, -824.27, back, 3.2, z + 0.1, z + 2.9)
    # A short straight vestibule at either end, with a diagonal middle run.
    path = [(x, cy - 0.54), (x, -836.6), (back, -826), (back, -824.30)]
    for (a, y), (b1, v) in zip(path, path[1:]):
        for h, finish in ((0.1, 'gateStone'), (2.9, 'white')):
            pts = [
                (a - 1.6, y, z + h),
                (a + 1.6, y, z + h),
                (b1 + 1.6, v, z + h),
                (b1 - 1.6, v, z + h),
            ]
            if y < cy and h > 1:
                pts[:2] = [(u, cy, k) for u, v, k in pts[:2]]
            m.face(pts if h < 1 else pts[::-1], C[finish])
        for side in (-1, 1):
            for low, high, finish in (
                (0.1, 0.27, 'huicuiFrame'),
                (0.27, 1.05, 'huicuiWall'),
                (1.05, 2.9, 'white'),
            ):
                pts = [
                    (u + side * 1.6, w, z + h)
                    for u, w, h in (
                        (a, y, low),
                        (b1, v, low),
                        (b1, v, high),
                        (a, y, high),
                    )
                ]
                m.face(pts if side < 0 else pts[::-1], C[finish])
    # Inset doors along the long stretch, with dark transom lights.
    length = math.hypot(back - x, 10.6)
    angle = math.atan2(10.6, back - x)
    for t, side in ((0.28, 1), (0.72, -1)):
        u = x + (back - x) * t + side * 1.6
        v = -836.6 + t * 10.6
        for depth, h, width, height, finish in (
            (0.025, 1.39, 1.76, 2.58, 'gateTrim'),
            (0.065, 1.25, 1.58, 2.3, 'wood'),
            (0.065, 2.51, 1.58, 0.18, 'shadeGlass'),
            (0.11, 1.68, 1.27, 0.92, 'glass'),
            (0.15, 1.28, 0.045, 2.28, 'huicuiFrame'),
        ):
            m.box(
                u - side * depth * 10.6 / length,
                v + side * depth * (back - x) / length,
                z + h,
                width,
                0.06,
                height,
                C[finish],
                angle,
            )
    for side in (-1, 1):
        m.box(x + side * 1.55, cy + 0.5, z + 1.37, 0.08, 1.58, 2.54, C['shadeGlass'])
        m.box(x + side * 1.47, cy + 1.16, z + 1.34, 0.1, 0.06, 0.66, C['metal'])
    for i in range(5):
        t = (i + 0.5) / 5
        m.box(
            x + (back - x) * t,
            -836.6 + 10.6 * t,
            z + 2.86,
            1.25,
            0.34,
            0.09,
            C['gateTrim'],
        )
    # Wrap the slightly oblique court opening. Both jambs lap the corridor
    # lining and the wall cut, leaving 3.12 m clear between the stone faces.
    for side in (-1, 1):
        m.box(back + side * 1.68, -824.24, z + 1.50, 0.24, 0.32, 2.80, C['gateTrim'])
    m.box(back, -824.19, z + 3.01, 3.65, 0.23, 0.31, C['gateTrim'])


def inner_wing(w):
    part = w.facade['part']
    south = part == 'south-main'
    north = part == 'north-rear'
    # The narrowed west link exposes another 11.4 m of the north wall.
    span = 37.34 if north else w.length
    bays = 10 if north else 5
    step = span / bays
    height = 3.6 if north or part == 'east-connector' else 3.3
    levels = 1 if south else int(w.facade['levels'])
    last = 4 if south else bays
    if not south:
        w.box(span / 2, height * levels - 0.14, 0.14, span, 0.26, 0.36, 'gateTrim')
    for i in range(last):
        s = step * (i + 0.5)
        door = i in ((0, 3) if south else (2, 7) if north else (2,))
        if door:
            w.box(s, 1.46, 0.064, 2.17, 2.77, 0.16, 'huicuiFrame')
            w.box(s, 1.31, 0.16, 1.94, 2.46, 0.085, 'wood')
            for side in (-1, 1):
                w.strip(s + side * 0.48, 1.76, 0.215, 0.72, 1.15, 'shadeGlass')
                if w.detail:
                    w.box(s + side * 0.11, 1.28, 0.266, 0.044, 0.51, 0.12, 'metal')
            w.strip(s, 1.33, 0.228, 0.044, 2.44, 'dark')
            w.strip(s, 2.68, 0.17, 1.97, 0.22, 'glass')
        for level in range(int(door), levels):
            h = height * level
            w.light(s, h + 1.76, step * 0.61, 1.8, 3, 9 if not level else 0)
            if level and north:
                w.hood(s, h + 2.79, step * 0.71)
        if not south and i % 3 == 1:
            w.unit(s + step * 0.37, height + 2.95)
    # Ground-level shaded walk, edged by square piers. Keep the western
    # lawn open between the two short returns.
    length = 29.6 if north else span
    # End the side walks under the cross-beams, not through their soffits.
    start = 2.28 if part == 'east-connector' else 0
    end = length - 2.28 if part == 'east-connector' else length
    out = 2.06
    w.box((start + end) / 2, 3.01, 1.12, end - start, 0.2, 2.32, 'gateTrim')
    w.box((start + end) / 2, 2.86, out, end - start, 0.26, 0.32, 'stoneWarm')
    for i in range(1, round(length / step) + 1):
        s = i * step - 0.18
        if s > end or (south and i == 5):
            continue
        w.box(s, 1.45, out, 0.34, 2.9, 0.34, 'white')
        w.box(s, 0.37, out, 0.42, 0.58, 0.42, 'huicuiWall')
        if w.detail:
            w.box(s, 2.65, out, 0.5, 0.18, 0.51, 'gateStone')
            w.box(s, 2.81, 1.04, 0.21, 0.24, 2.12, 'white')
            w.box(s - step / 2, 2.88, 1.02, 1.1, 0.09, 0.27, 'white')
    if not south:
        w.pipe(step + 0.16, height * levels - 0.24)


def planting(m, x, y, z, C, detail):
    # Two crowns visible against the folded gallery in the north oblique.
    m.box(x, y, z + 0.22, 6.4, 5.2, 0.32, C['stoneWarm'])
    m.box(x, y, z + 0.39, 5.96, 4.75, 0.11, C['leaf'])
    for side in (-1, 1):
        m.box(x, y + side * 2.53, z + 0.44, 6.62, 0.51, 0.15, C['gateStone'])
    m.cylinder(x, y, z + 1.74, 0.26, 3, C['bark'], 10, topr=0.17)
    for i in range(7):
        a = math.tau * i / 7 + x
        dx, dy = 1.63 * math.cos(a), 1.44 * math.sin(a)
        h = 4.18 + (i % 3) * 0.57 + 0.42 * math.cos(a * 2)
        m.line((x, y, z + 2.05 + i * 0.16), (x + dx, y + dy, z + h), 0.115, C['bark'])
        m.ellipsoid(
            x + dx,
            y + dy,
            z + h + 0.48,
            1.95,
            1.79,
            1.72,
            C['leaf2' if i % 3 else 'leaf'],
            8,
            4,
        )
        if detail:
            m.ellipsoid(
                x + dx * 1.25,
                y + dy * 1.18,
                z + 0.67,
                0.98,
                0.62,
                0.48,
                C['leaf2'],
                7,
                3,
            )
    m.ellipsoid(x, y, z + 6.15, 2.64, 2.4, 1.89, C['leaf'], 9, 5)


def civil_court(shell, b, z, C, detail):
    m = Mesh()
    lobby(shell, m, b, z, C)
    terrace(m, b['form']['terracedStairs'], z, C, detail)
    for f in b['form']['facades']:
        if f.get('ring') == 1 and math.dist(f['start'], f['end']) > 1:
            inner_wing(Elevation(m, f, z, C, detail))
    # Paved eastern court and a lower lawn along the west walk.
    for x, width in ((-500.1, 28.04), (-522.14, 2.84)):
        m.box(x, -815.36, z - 0.09, width, 17.88, 0.38, C['stoneCool'])
    for y in (-823.025, -807.65):
        m.box(-517.42, y, z - 0.11, 6.60, 2.46, 0.42, C['stoneCool'])
    # Run the existing turf (+1 mm) between the cross paths. The two long
    # margins sit 5 cm below the walk and 4.9 cm above the centre lawn.
    for side in (-1, 1):
        m.box(-517.42 + side * 2.70, -815.34, z - 0.015, 1.20, 12.92, 0.13, C['leaf2'])
    for x in (-510.3, -495.7):
        planting(m, x, -815.35, z, C, detail)
    if detail:
        for i in range(17):
            m.box(-500.1, -823.4 + i, z + 0.108, 27.87, 0.022, 0.018, C['gateJoint'])
        for i in range(27):
            m.box(-513.6 + i, -815.36, z + 0.11, 0.022, 17.68, 0.022, C['gateJoint'])
        for y in (-821.69, -809.03):
            m.box(-500.1, y, z + 0.12, 27.82, 0.21, 0.05, C['huicuiFrame'])
            for i in range(106):
                a = -513.8 + 0.26 * i
                m.face(
                    [
                        (a + dx, y + dy, z + 0.16)
                        for dx, dy in (
                            (0, -0.09),
                            (0.045, -0.09),
                            (0.045, 0.09),
                            (0, 0.09),
                        )
                    ],
                    C['metal'],
                )
    return m


def terrace(m, s, z, C, detail):
    # East photo: pale stone stair cheeks with a planted edge on the lower landing.
    def at(offset, d, h):
        return (
            *[
                a + u * offset + n * d
                for a, u, n in zip(s['center'], s['tangent'], s['normal'])
            ],
            z + h,
        )

    for offset, width, start, end, top, base in (
        (
            0,
            s['width'],
            s['terraceFront'],
            s['front'],
            s['intermediateHeight'],
            s['baseHeight'],
        ),
        (
            s['upperOffset'],
            s['upperWidth'],
            s['landingDepth'],
            s['upperFront'],
            s['landingHeight'],
            s['intermediateHeight'],
        ),
    ):
        for side in (-1, 1):
            u = offset + side * (width / 2 - 0.12)
            for d, h in ((start, top), (end, base + 0.18)):
                m.cylinder(*at(u, d, h + 0.39), 0.052, 0.88, C['courtMetal'], 8)
            m.line(
                at(u, start, top + 0.83), at(u, end, base + 1.01), 0.062, C['metal'], 8
            )
            if detail:
                for i in range(1, 9):
                    t = i / 9
                    m.cylinder(
                        *at(
                            u,
                            start + (end - start) * t,
                            top + (base + 0.18 - top) * t + 0.35,
                        ),
                        0.023,
                        0.96,
                        C['courtMetal'],
                        6,
                    )
    for u in (1.3, 4.05):
        m.box(*at(u, 3.36, 1.86), 0.79, 2.68, 0.48, C['gateStone'])
        m.box(*at(u, 3.36, 2.12), 0.66, 2.54, 0.14, C['leaf'])
        if detail:
            for i in range(6):
                m.ellipsoid(
                    *at(u + 0.4 * i - 1, 3.36, 2.23),
                    0.31,
                    0.32,
                    0.23 + 0.06 * (i % 3),
                    C['leaf2'],
                    7,
                    3,
                )
