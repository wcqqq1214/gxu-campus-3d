"""Two surveyed buildings immediately east of the library. Local metres, ENU."""

import math
from pathlib import Path

import bpy

from geometry import MATERIALS, Mesh
from humanities_facades import finish

RECT = 'way/759140885'
STEPPED = 'way/880036336'
IDS = (RECT, STEPPED)


def panel(m, left, right, bottom, top, depth, mat):
    if right > left and top > bottom:
        m.face(
            [
                (left, depth, bottom),
                (right, depth, bottom),
                (right, depth, top),
                (left, depth, top),
            ],
            mat,
        )


def mount(target, name, part, origin, angle):
    part.rotate_z(0, 0, angle)
    part.v = [(x + origin[0], y + origin[1], h) for x, y, h in part.v]
    target.add_part(name, part)


def paint(colors):
    finishes = {
        'Mint': (0.285, 0.414, 0.262),
        'MintLight': (0.517, 0.586, 0.473),
        'Ivory': (0.73, 0.717, 0.65),
        'Cocoa': (0.20, 0.133, 0.106),
        'Glass': (0.102, 0.139, 0.143),
        'Silver': (0.47, 0.49, 0.46),
        'Roof': (0.125, 0.127, 0.116),
        'SheetRoof': (0.123, 0.141, 0.121),
        'EastRoof': (0.115, 0.114, 0.097),
        'Blush': (0.55, 0.374, 0.318),
        'Border': (0.305, 0.226, 0.205),
        'Sheet': (0.69, 0.65, 0.505),
        'Louver': (0.139, 0.172, 0.143),
        'Joint': (0.26, 0.246, 0.211),
    }
    return {
        k: finish(
            colors,
            'LibraryEast' + k,
            rgb,
            0.40 if k == 'Glass' else 0.80,
            0.16 if k == 'Silver' else 0,
        )
        for k, rgb in finishes.items()
    }


def tile(colors, palette):
    key = 'LibraryEastBlushTile'
    if key not in colors:
        index = finish(colors, key, (0.55, 0.374, 0.318), 0.78)
        mat = MATERIALS[index]
        path = Path(__file__).parent / 'textures' / 'library-east-blush.png'
        tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(path), check_existing=True)
        tex.image.pack()
        mat.node_tree.links.new(
            tex.outputs['Color'],
            mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'],
        )
    palette['Blush'] = colors[key]


def casement(m, x, sill, width, height, p, near, *, rim=False, bars=True, metal=None):
    """Return and glazing sit behind the lip of the metal sash or tile surround."""
    outer = p['Border'] if rim else p['Silver']
    lip = 0.125 if rim else 0.055
    front = -0.15 if rim else -0.092
    left, right, top = x - width / 2, x + width / 2, sill + height
    for u in (left - lip / 2, right + lip / 2):
        m.box(u, front / 2, sill + height / 2, lip, -front, height + 2 * lip, outer)
    for h in (sill - lip / 2, top + lip / 2):
        m.box(x, front / 2, h, width, -front, lip, outer)
    panel(m, left, right, sill, top, -0.018, p['Glass'] if metal is None else metal)
    if near:
        panel(m, x - 0.026, x + 0.026, sill, top, -0.066, p['Silver'])
        panel(
            m,
            left,
            right,
            top - height * 0.31 - 0.024,
            top - height * 0.31 + 0.024,
            -0.069,
            p['Silver'],
        )
        if bars:
            count = max(4, round(width / 0.19))
            for j in range(1, count):
                u = left + width * j / count
                panel(m, u - 0.012, u + 0.012, sill, top, front - 0.008, p['Silver'])
            panel(
                m,
                left,
                right,
                sill + height * 0.47,
                sill + height * 0.47 + 0.025,
                front - 0.009,
                p['Silver'],
            )
    else:
        panel(m, x - 0.029, x + 0.029, sill, top, -0.067, p['Silver'])


def fin_band(m, left, right, height, depth, thick, mat):
    m.box(
        (left + right) / 2, -depth / 2 + 0.01, height, right - left, depth, thick, mat
    )


def green_long(length, p, near):
    m = Mesh()
    left, right = -length / 2, length / 2
    a, b = left + 2.0, right - 1.95
    # Two recessed window fields between continuous end piers.
    for l, r in ((left, a), (b, right)):
        panel(m, l, r, -0.68, 7.52, 0, p['Mint'])
    for low, high in ((-0.68, 0.91), (3.02, 4.25), (6.34, 7.52)):
        panel(m, a, b, low, high, 0, p['Mint'])
    for low, high in ((0.91, 3.02), (4.25, 6.34)):
        panel(m, a, b, low, high, 0.24, p['Mint'])
        for x in (a, b):
            m.face(
                [(x, 0, low), (x, 0.24, low), (x, 0.24, high), (x, 0, high)], p['Mint']
            )
        for h in (low, high):
            m.face([(a, 0, h), (b, 0, h), (b, 0.24, h), (a, 0.24, h)], p['Mint'])
    for height in (1.0, 4.34):
        count = 6
        pitch = (b - a) / count
        w = pitch * 0.51
        for i in range(count):
            x = a + (i + 0.5) * pitch
            sash = Mesh()
            casement(sash, x, height, w, 1.95, p, near)
            sash.v = [(u, v + 0.24, h) for u, v, h in sash.v]
            m.extend(sash)
        # The inter-window spandrels have three short projecting horizontal blades.
        for i in range(1, count):
            x = a + i * pitch
            for k in range(3):
                m.box(
                    x,
                    0.02,
                    height + 0.24 + k * 0.66,
                    (pitch - w) * 0.94,
                    0.46,
                    0.115,
                    p['MintLight'],
                )
        fin_band(m, a - 0.08, b + 0.08, height - 0.06, 0.20, 0.115, p['Cocoa'])
    fin_band(m, a - 0.35, b + 0.35, 3.64, 0.68, 0.30, p['MintLight'])
    fin_band(m, a - 0.15, b + 0.15, 6.73, 0.34, 0.19, p['Mint'])
    for side in (-1, 1):
        for i in range(4):
            u = side * (length / 2 - 0.52 - i * 0.31)
            m.box(u, -0.14, 4.54, 0.115, 0.28, 4.72, p['Ivory'])
    return m


def curved_front(left, right, projection, radius):
    """Walk the return, quarter circle, fronts, quarter circle, return."""
    points = [(left, 0.04)]
    for cx, start in ((left + radius, math.pi), (right - radius, 1.5 * math.pi)):
        if start > math.pi:
            span = right - left - 2 * radius
            points.extend(
                (left + radius + span * i / 24, -projection) for i in range(1, 24)
            )
        for j in range(9):
            angle = start + j * math.pi / 16
            points.append(
                (
                    cx + radius * math.cos(angle),
                    -projection + radius + radius * math.sin(angle),
                )
            )
    return points + [(right, 0.04)]


def stair_end(p, near):
    m = Mesh()
    path = curved_front(-4.22, 6.55, 2.42, 1.10)

    def levels(u):
        ramp = max(0, min(1, (u - 1.13) / 3.58))
        return (3.54 if u <= 1.13 else 1.48 + 1.66 * ramp, 7.18 - 1.37 * ramp)

    for i, ((u, v), (x, y)) in enumerate(zip(path, path[1:])):
        a, h = levels(u)
        b, k = levels(x)
        if u <= 1.13 < x:
            # The landing wall steps down at the beginning of the ascending flight.
            if x - 1.13 > 1.13 - u:
                a = 1.48
            else:
                b = 3.54

        def strip(lo1, lo2, hi1, hi2, mat):
            m.face([(u, v, lo1), (x, y, lo2), (x, y, hi2), (u, v, hi1)], mat)

        if not (-2.80 < (u + x) / 2 < -0.35 and v < -2.35):
            strip(-0.68, -0.68, a, b, p['Ivory'])
        else:
            strip(2.46, 2.46, a, b, p['Ivory'])
        entry = (u + x) / 2 < 1.12
        stripe = p['Cocoa'] if i % 2 else p['Ivory']
        if entry:
            strip(a, b, 4.67, 4.67, stripe)
            strip(4.67, 4.67, h - 0.60, k - 0.60, p['Glass'])
        strip(h - 0.60, k - 0.60, h, k, stripe)
        m.face([(u, v, h), (x, y, k), (x, 0.08, k), (u, 0.08, h)], p['Roof'])
        # Stair grille opens onto the actual flight. A coarser rail survives at campus scale.
        z0, z1 = (4.67, 4.67) if entry else (a, b)
        subdivisions = 3 if near and not entry else 1
        for j in range(subdivisions):
            t = j / subdivisions
            s = min(
                1,
                t
                + (0.05 if entry or not near else 0.025)
                / max(0.05, math.hypot(x - u, y - v)),
            )

            def at(f, z):
                return (u + (x - u) * f, v + (y - v) * f - 0.014, z)

            low = z0 + (z1 - z0) * t
            m.face(
                [
                    at(t, low),
                    at(s, low),
                    at(s, h + (k - h) * s - 0.58),
                    at(t, h + (k - h) * t - 0.58),
                ],
                p['Silver'],
            )
        for hh in (6.08,) if entry else (3.51, 4.43, 5.22):
            if min(h, k) - 0.6 > hh and hh > max(z0, z1):
                m.face(
                    [
                        (u, v - 0.02, hh),
                        (x, y - 0.02, hh),
                        (x, y - 0.02, hh + 0.045),
                        (u, v - 0.02, hh + 0.045),
                    ],
                    p['Silver'],
                )
    # Dark reveal and door under the upper landing, with a ribbed threshold apron.
    m.box(-1.54, -2.06, 1.22, 2.68, 0.10, 2.53, p['Cocoa'])
    panel(m, -2.48, -0.60, 0.09, 2.11, -2.13, p['Joint'])
    panel(m, -1.57, -1.52, 0.09, 2.11, -2.14, p['Cocoa'])
    fin_band(m, -2.93, -0.14, 2.65, 2.74, 0.115, p['Ivory'])
    # At this end the installed grade stands 0.10–0.11 m above the footprint datum.
    ramp = [
        (-2.74, -3.28, 0.104),
        (-0.30, -3.28, 0.104),
        (-0.30, -2.14, 0.245),
        (-2.74, -2.14, 0.245),
    ]
    m.face(ramp, p['Joint'])
    for a, b in zip(ramp, ramp[1:] + ramp[:1]):
        m.face([(a[0], a[1], -0.33), (b[0], b[1], -0.33), b, a], p['Joint'])
    for i in range(17):
        u = 1.0 + i * 0.225
        m.box(u, -1.58, 0.72 + i * 0.105, 0.226, 1.45, 0.16, p['Joint'])
    return m


def east_balcony(p, near):
    m = Mesh()
    path = curved_front(-5.95, 5.63, 2.55, 1.68)
    for i, ((u, v), (x, y)) in enumerate(zip(path, path[1:])):

        def strip(a, b, mat):
            m.face([(u, v, a), (x, y, a), (x, y, b), (u, v, b)], mat)

        door = 1.20 < (u + x) / 2 < 3.25
        strip(-0.68, -0.16 if door else 0.83, p['Mint'])
        if door:
            setback = 0.145
            m.face(
                [
                    (u, v + setback, -0.16),
                    (x, y + setback, -0.16),
                    (x, y + setback, 2.83),
                    (u, v + setback, 2.83),
                ],
                p['Glass'],
            )
        else:
            strip(0.83, 2.83, p['Glass'])
        strip(2.83, 3.36, p['Mint'])
        strip(3.36, 3.59, p['Cocoa'])
        strip(3.59, 4.12, p['MintLight'])
        strip(4.12, 4.27, p['Ivory'])
        depth = max(0.10, math.dist((u, v), (x, y)))
        width = (0.048 if near else 0.08) / depth
        if i % 2 == 0:
            m.face(
                [
                    (u, v - 0.012, 0.80),
                    (u + (x - u) * width, v + (y - v) * width - 0.012, 0.80),
                    (u + (x - u) * width, v + (y - v) * width - 0.012, 2.85),
                    (u, v - 0.012, 2.85),
                ],
                p['Ivory'],
            )
        m.face(
            [
                (u, v - 0.022, 2.32),
                (x, y - 0.022, 2.32),
                (x, y - 0.022, 2.38),
                (u, v - 0.022, 2.38),
            ],
            p['Ivory'],
        )
        m.face(
            [(u, v, 4.27), (x, y, 4.27), (x, y + 0.14, 4.27), (u, v + 0.14, 4.27)],
            p['Ivory'],
        )
        m.face(
            [(u, v, 3.69), (x, y, 3.69), (x, 0.07, 3.69), (u, 0.07, 3.69)], p['Roof']
        )
    # Paired entrance leaves, wide white jambs and transom visible in the road view.
    for u in (1.23, 2.20, 3.18):
        m.box(u, -2.49, 1.22, 0.085, 0.18, 2.76, p['Ivory'])
    m.box(2.2, -2.52, -0.32, 2.10, 0.38, 0.34, p['Joint'])
    for h in (2.27, 2.76):
        m.box(2.20, -2.49, h, 2.04, 0.18, 0.075, p['Ivory'])
    # Substantial masonry piers separate the two broad window groups from the entrance.
    for u, width in ((-3.34, 0.32), (-0.98, 0.40), (1.05, 0.43), (3.45, 0.34)):
        m.box(u, -2.51, 1.80, width, 0.22, 2.12, p['Ivory'])
    for a, b in ((-3.14, -1.20), (-0.76, 0.82)):
        m.box((a + b) / 2, -2.53, 0.88, b - a, 0.26, 0.11, p['MintLight'])
    panel(m, 2.28, 3.08, -0.16, 2.22, -2.43, p['Louver'])
    if near:
        for u in (-2.84, -2.55, -2.26, -1.97, -1.68, -0.45, -0.16, 0.13, 0.42, 0.71):
            panel(m, u - 0.014, u + 0.014, 0.92, 2.80, -2.575, p['Silver'])
    panel(m, -4.33, 4.33, 4.36, 6.43, -0.034, p['Glass'])
    for x in (-4.45, 0, 4.45):
        m.box(x, -1.45, 5.12, 0.085, 0.085, 2.92, p['Joint'])
    m.box(0, -1.05, 6.57, 9.25, 2.18, 0.12, p['Joint'])
    if near:
        for u in range(-4, 5, 2):
            m.line((u, -1.49, 5.92), (u + 1.62, -1.49, 6.52), 0.034, p['Joint'])
    return m


def oriented_outline(points, stepped_plan):
    """Clockwise from the westernmost corner or the northernmost re-entrant knee."""
    ring = list(points)
    if ring[0] == ring[-1]:
        ring.pop()
    if sum(x * v - u * y for (x, y), (u, v) in zip(ring, ring[1:] + ring[:1])) > 0:
        ring.reverse()
    if stepped_plan:
        inward = []
        for i, (x, y) in enumerate(ring):
            ax, ay = ring[i - 1]
            bx, by = ring[(i + 1) % len(ring)]
            if (x - ax) * (by - y) - (y - ay) * (bx - x) > 0:
                inward.append(i)
        first = max(inward, key=lambda i: (ring[i][1], -ring[i][0]))
    else:
        first = min(range(len(ring)), key=lambda i: (ring[i][0], -ring[i][1]))
    return ring[first:] + ring[:first]


def rectangle(ring, p, near):
    length = math.dist(ring[0], ring[1])
    width = math.dist(ring[1], ring[2])
    a = length / 2
    d = width / 2
    out = Mesh()
    for name, y, angle in [('南', -d, 0), ('北', d, math.pi)]:
        mount(
            out, name + '面双层横板与窗列', green_long(length, p, near), (0, y), angle
        )
    for name, x, angle in [('西', -a, -math.pi / 2), ('东', a, math.pi / 2)]:
        m = Mesh()
        panel(m, -d, d, -0.68, 7.52, 0, p['Mint'])
        for i in range(6):
            u = -d + (i + 0.5) * width / 6
            panel(m, u - 0.16, u + 0.16, -0.64, 7.52, -0.014, p['MintLight'])
        mount(out, name + '端绿墙', m, (x, 0), angle)
    m = Mesh()
    m.face([(-a, -d, 7.32), (a, -d, 7.32), (a, d, 7.32), (-a, d, 7.32)], p['Roof'])
    for y in (-d + 0.072, d - 0.072):
        m.box(0, y, 7.405, length, 0.144, 0.23, p['Mint'])
    for x in (-a + 0.072, a - 0.072):
        m.box(x, 0, 7.405, 0.144, width - 0.288, 0.23, p['Mint'])
    out.add_part('平屋面及女儿墙', m)
    mount(out, '西端弧梯与入口', stair_end(p, near), (-a, 0), -math.pi / 2)
    mount(out, '东端弧窗平台与轻棚', east_balcony(p, near), (a, 0), math.pi / 2)
    theta = math.atan2(ring[1][1] - ring[0][1], ring[1][0] - ring[0][0])
    center = ((ring[0][0] + ring[2][0]) / 2, (ring[0][1] + ring[2][1]) / 2)
    return out, center, theta


def cooling_unit(m, x, z, p, near, front=0.37):
    box_width, box_height = 0.80, 0.54
    m.box(x, -front / 2 - 0.035, z, box_width, front, box_height, p['MintLight'])
    if near:
        cx, depth = x + 0.10, -front - 0.041
        disk = [
            (
                cx + 0.186 * math.cos(i * math.tau / 14),
                depth,
                z + 0.186 * math.sin(i * math.tau / 14),
            )
            for i in range(14)
        ]
        m.face(disk, p['Joint'])
        for i in range(-2, 3):
            span = math.sqrt(0.186**2 - (i * 0.059) ** 2)
            panel(
                m,
                cx - span,
                cx + span,
                z + i * 0.059 - 0.009,
                z + i * 0.059 + 0.009,
                depth - 0.014,
                p['Silver'],
            )


def upper_sheet(wall, length, p, near, positions, roof_height):
    l, r = -length / 2, length / 2
    panel(wall, l, r, 6.61, roof_height, -0.06, p['Sheet'])
    fin_band(wall, l - 0.04, r + 0.04, 6.66, 0.54, 0.17, p['Border'])
    fin_band(wall, l - 0.05, r + 0.05, roof_height - 0.03, 0.18, 0.095, p['Cocoa'])
    if near:
        for j in range(1, round(length / 0.24)):
            x = l + j * 0.24
            panel(
                wall,
                x - 0.009,
                x + 0.009,
                6.77,
                roof_height - 0.10,
                -0.072,
                p['MintLight'],
            )
    for x in positions:
        lft, rgt = x - 0.67, x + 0.67
        panel(wall, lft, rgt, 7.88, 9.02, -0.084, p['Glass'])
        # Top-hinged awnings project at their bottom edge.
        wall.face(
            [
                (lft, -0.47, 8.01),
                (rgt, -0.47, 8.01),
                (rgt, -0.107, 8.98),
                (lft, -0.107, 8.98),
            ],
            p['Louver'],
        )
        for u in [lft, x, rgt] if near else [x]:
            wall.face(
                [
                    (u - 0.020, -0.478, 8.01),
                    (u + 0.020, -0.478, 8.01),
                    (u + 0.020, -0.115, 8.98),
                    (u - 0.020, -0.115, 8.98),
                ],
                p['Joint'],
            )
        if near:
            for j in range(1, 10):
                u = lft + j * (rgt - lft) / 10
                wall.face(
                    [
                        (u - 0.012, -0.478, 8.03),
                        (u + 0.012, -0.478, 8.03),
                        (u + 0.012, -0.12, 8.95),
                        (u - 0.012, -0.12, 8.95),
                    ],
                    p['Joint'],
                )
        panel(wall, lft - 0.04, rgt + 0.04, 8.98, 9.045, -0.12, p['Border'])


def institute_wall(edge, length, p, near, top):
    m = Mesh()
    l, r = -length / 2, length / 2
    panel(m, l, r, -0.69, top, 0, p['Blush'])
    panel(m, l, r, -0.69, 0.66, -0.019, p['Border'])
    if edge in (6, 7, 8, 9):
        windows = (
            [l + length * t for t in (0.38, 0.54, 0.70, 0.86)]
            if edge == 7
            else [0]
            if edge == 6
            else []
        )
        upper_sheet(m, length, p, near, windows, top)
        if edge in (7, 9):
            # The long metal-clad wing has six small openings in each of its two tile levels.
            pitch = (length - 1.28) / 6
            for i in range(6):
                x = l + 0.64 + (i + 0.5) * pitch
                for h in (0.96, 4.07):
                    casement(m, x, h, 1.22, 1.64, p, near)
            for h in (2.49, 3.16, 5.64, 6.23):
                fin_band(
                    m,
                    l + 0.66,
                    r - 0.66,
                    h,
                    0.62 if h in (3.16, 6.23) else 0.37,
                    0.115,
                    p['Border'],
                )
            for x in (l + 0.57, r - 0.57):
                m.box(x, -0.21, 3.72, 0.24, 0.42, 5.75, p['Blush'])
            if edge == 7:
                for t, z in (
                    (0.10, 3.52),
                    (0.45, 3.53),
                    (0.67, 3.53),
                    (0.82, 3.53),
                    (0.72, 4.42),
                    (0.49, 6.96),
                ):
                    cooling_unit(m, l + length * t, z, p, near)
        if edge == 8:
            casement(m, -0.46, 0.10, 2.27, 2.50, p, near, metal=p['Cocoa'])
            m.box(-0.46, -0.18, -0.11, 2.52, 0.42, 0.39, p['Border'])
            m.box(-0.46, -0.82, 2.83, 3.58, 1.65, 0.19, p['Border'])
            for u in (-3.62, -0.50, 2.62):
                casement(m, u, 4.31, 1.38, 1.30, p, near)
            fin_band(m, l + 0.67, r - 0.65, 4.16, 0.63, 0.16, p['Border'])
            cooling_unit(m, 2.4, 4.47, p, near)
        if edge == 6:
            for h in (1.24, 4.45):
                casement(m, 0, h, 1.03, 1.22, p, near)
        return m
    # The front offset and the end wings share continuous tile courses and deep surrounds.
    for h in (3.26, 6.57, 9.61):
        panel(m, l, r, h - 0.085, h + 0.085, -0.026, p['Border'])
    if edge == 2:
        centers = [(length * 0.07, 1.50, 2.02)]
    elif edge == 5:
        centers = [(l + length * 0.23, 0.70, 0.93), (l + length * 0.70, 1.04, 1.96)]
    elif edge in (0, 4):
        centers = [(0, 1.0 if length < 4 else 1.42, 1.84)]
    else:
        count = 3 if edge == 3 else 4
        centers = [
            (l + (i + 0.5) * length / count, 1.62 if i == 0 else 2.01, 2.04)
            for i in range(count)
        ]
    for x, w, h in centers:
        for j in range(3):
            if edge == 1 and x == centers[-1][0] and j == 0:
                # 2016 north station shows paired metal leaves in the westernmost bay.
                panel(m, x - 1.01, x + 1.01, -0.02, 2.65, -0.07, p['Border'])
                for side in (-1, 1):
                    u = x + side * 0.46
                    panel(m, u - 0.44, u + 0.44, 0.10, 2.36, -0.102, p['Joint'])
                    panel(m, u - 0.23, u + 0.23, 1.05, 2.18, -0.117, p['Glass'])
                m.box(x, -0.14, 0.11, 2.51, 0.37, 0.17, p['Border'])
                m.box(x, -0.21, 2.74, 2.54, 0.46, 0.13, p['Blush'])
                continue
            casement(
                m, x, 0.76 + j * 3.21 + (2.04 - h) * 0.61, w, h, p, near, rim=w > 1
            )
    if edge in (1, 3, 5):
        fin_band(m, l - 0.07, r + 0.07, 9.58, 0.44, 0.27, p['Blush'])
    if edge in (1, 3):
        for x, h in ((l + length * 0.31, 0.55), (l + length * 0.63, 4.05)):
            cooling_unit(m, x, h, p, near)
    return m


def stepped(ring, p, near):
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon

    origin = ring[8]
    angle = math.atan2(ring[2][1] - ring[1][1], ring[2][0] - ring[1][0])
    c, s = math.cos(angle), math.sin(angle)
    points = [
        (
            (x - origin[0]) * c + (y - origin[1]) * s,
            -(x - origin[0]) * s + (y - origin[1]) * c,
        )
        for x, y in ring
    ]
    facade_names = (
        '东北翼西返',
        '东北翼北面',
        '端部单列窗',
        '后退三层长面',
        '接头侧返',
        '窄窗双列接头',
        '金属翼东返',
        '临路金属窗翼',
        '西端雨篷门',
        '北侧金属翼',
    )
    out = Mesh()
    for idx in range(len(points)):
        a, b0 = points[(idx + 1) % len(points)], points[idx]  # OSM ring is clockwise
        mid = ((a[0] + b0[0]) / 2, (a[1] + b0[1]) / 2)
        mat_height = 10.06 if idx >= 6 else (10.24 if idx in (4, 5) else 10.03)
        wall = institute_wall(idx, math.dist(a, b0), p, near, mat_height)
        mount(out, facade_names[idx], wall, mid, math.atan2(b0[1] - a[1], b0[0] - a[0]))
    roof = Mesh()
    for west, indices in [(True, (0, 6, 7, 8, 9)), (False, (0, 1, 2, 3, 4, 5, 6))]:
        poly = [points[i] for i in reversed(indices)]

        def z(y):
            return 10.02 - 0.016 * y if west else 9.73

        vs = [Vector((x, y, 0)) for x, y in poly]
        for tri in tessellate_polygon([vs]):
            roof.face(
                [(poly[i][0], poly[i][1], z(poly[i][1])) for i in tri],
                p['SheetRoof'] if west else p['EastRoof'],
            )
        for a, b0 in zip(poly, poly[1:] + poly[:1]):
            dx, dy = b0[0] - a[0], b0[1] - a[1]
            length = math.hypot(dx, dy)
            nx, ny = -dy / length, dx / length
            stepped_head = (a, b0) in ((points[5], points[4]), (points[6], points[5]))
            head = 10.06 if west else (10.24 if stepped_head else 10.03)
            outer = [(a[0], a[1], head), (b0[0], b0[1], head)]
            inner = [(x + nx * 0.12, y + ny * 0.12, h) for x, y, h in outer]
            roof.face([*outer, *reversed(inner)], p['Joint'] if west else p['Blush'])
            roof.face(
                [
                    inner[1],
                    inner[0],
                    (inner[0][0], inner[0][1], z(a[1]) - 0.02),
                    (inner[1][0], inner[1][1], z(b0[1]) - 0.02),
                ],
                p['Joint'],
            )
    out.add_part('错位双屋面与金属压顶', roof)
    notch = Mesh()
    notch.box(21.18, 3.01, 0.76, 1.19, 0.82, 2.83, p['MintLight'])
    panel(notch, 20.70, 21.65, 0.06, 1.97, 2.59, p['Louver'])
    notch.box(21.16, 2.94, 2.18, 1.58, 1.16, 0.11, p['Joint'])
    out.add_part('退台连接处低门与雨篷', notch)
    return out, origin, angle


def build(b, z, colors, detail):
    p = paint(colors)
    ring = oriented_outline(b['polygons'][0][0], b['id'] == STEPPED)
    if b['id'] == STEPPED:
        if detail:
            tile(colors, p)
        mesh, origin, angle = stepped(ring, p, detail)
    else:
        mesh, origin, angle = rectangle(ring, p, detail)
    mesh.rotate_z(0, 0, angle)
    mesh.v = [(x + origin[0], y + origin[1], h + z) for x, y, h in mesh.v]
    return mesh
