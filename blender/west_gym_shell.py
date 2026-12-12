"""West-campus competition hall and north pool, OSM way/699156920.

World metres, X east and Y north. Dimensions are scaled to the mapped outline,
the 2021 GXU exterior film and north-up imagery. The entrance module supplies
the south stair, gallery and door assemblies against the closed south wall.
"""

import math

from geometry import Mesh, material
from west_gym_entrances import SOUTH_CURTAIN
from west_gym_sides import Elevation, hall_north, hall_side, pool_sides, side_finishes


def _ring(x, y, half_x, half_y, z):
    return [
        (x + i * half_x, y + j * half_y, z)
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]


def _join(mesh, lower, upper, finish):
    for i in range(4):
        j = (i + 1) % 4
        mesh.face([lower[i], lower[j], upper[j], upper[i]], finish)


def _roof_panel(
    mesh,
    x,
    y,
    z,
    radial,
    offset,
    sign,
    transverse,
    inner,
    outer,
    width,
    lift,
    finish,
    colors,
):
    points = []
    for scale, delta in (
        (inner, -width),
        (outer, -width),
        (outer, width),
        (inner, width),
    ):
        v = sign * radial * scale
        u = offset + delta
        h = 21.38 + (0.84 - scale) * (22.66 - 21.38) / 0.24
        dx, dy = (v, u) if transverse else (u, v)
        points.append((x + dx, y + dy, z + h))
    if (sign == 1) != transverse:
        points.reverse()
    base = [(a, b, c - 0.09) for a, b, c in points]
    top = [(a, b, c + lift) for a, b, c in points]
    mesh.face(base[::-1], finish)
    _join(mesh, base, top, colors['gymSpandrel'] if lift > 0.2 else colors['metal'])
    mesh.face(top, finish)


def _roof(mesh, x, y, z, colors, detail):
    # Rolled eave, broad border, and low hipped field. Matching rectangular
    # sections preserve the diagonal seams visible in the orthophoto.
    sections = [
        (1, 19.85),
        (1, 20.5),
        (0.85, 21.43),
        (0.84, 21.38),
        (0.60, 22.66),
        (0.33, 23.55),
        (0.08, 24),
    ]
    eave = _ring(x, y, 46.54, 50, z + sections[0][1])
    lower = eave
    # Recess the soffit behind a folded outer edge and an intermediate joint.
    for inset, h, finish in (
        (0.23, 19.85, 'metal'),
        (0.23, 19.93, 'slate'),
        (3.28, 19.93, 'metal'),
        (3.35, 19.93, 'slate'),
    ):
        inner = _ring(x, y, 46.54 - inset, 50 - inset, z + h)
        _join(mesh, inner, lower, colors[finish])
        lower = inner
    mesh.face(lower[::-1], colors['metal'])
    lower = eave
    for scale, height in sections[1:]:
        upper = _ring(x, y, 46.54 * scale, 50 * scale, z + height)
        finish = 'metal' if scale in (1, 0.84) else 'paleRoof'
        _join(mesh, lower, upper, colors[finish])
        lower = upper
    mesh.face(lower, colors['paleRoof'])

    # Raised hips and the recessed perimeter joint are the strongest lines
    # of the roof in the north-up image. Keep them legible at campus scale.
    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):

        def ridge(scale, height):
            return (
                x + i * 46.54 * scale,
                y + j * 50 * scale,
                z + min(23.90, height + 0.03),
            )

        for a, b in zip(sections[1:], sections[2:]):
            mesh.line(ridge(*a), ridge(*b), 0.10, colors['metal'], 4)
    if detail:
        # Underside panel joints stay in the exposed seven-metre overhang.
        for sign in (-1, 1):
            for i in range(-31, 32):
                u = x + i * 1.46
                v = y + sign * 49.77
                w = v - sign * 7.0
                mesh.face(
                    [
                        (u - 0.023, v, z + 19.90),
                        (u + 0.023, v, z + 19.90),
                        (u + 0.023, w, z + 19.90),
                        (u - 0.023, w, z + 19.90),
                    ][::sign],
                    colors['slate'],
                )
            for i in range(-29, 30):
                v = y + i * 1.46
                u = x + sign * 46.31
                w = u - sign * 7.0
                mesh.face(
                    [
                        (u, v - 0.023, z + 19.90),
                        (u, v + 0.023, z + 19.90),
                        (w, v + 0.023, z + 19.90),
                        (w, v - 0.023, z + 19.90),
                    ][::-sign],
                    colors['slate'],
                )

    # Four banks of short radial strips end at a row of raised pale caps.
    # Their footprints line up with the pitched surface throughout the slope.
    for transverse in (False, True):
        radial = 46.54 if transverse else 50
        across = 50 if transverse else 46.54
        for sign in (-1, 1):
            for i in range(-6, 7):
                offset = i * across * 0.075
                if detail:
                    _roof_panel(
                        mesh,
                        x,
                        y,
                        z,
                        radial,
                        offset,
                        sign,
                        transverse,
                        0.618,
                        0.833,
                        0.33,
                        0.085,
                        colors['metal'],
                        colors,
                    )
                _roof_panel(
                    mesh,
                    x,
                    y,
                    z,
                    radial,
                    offset,
                    sign,
                    transverse,
                    0.59,
                    0.622,
                    0.77,
                    0.29,
                    colors['white'],
                    colors,
                )
            if detail:
                for i in range(-3, 4):
                    u, v = i * 6.6, sign * radial * 0.485
                    dx, dy = (v, u) if transverse else (u, v)
                    height = 22.66 + (0.60 - 0.485) * (0.89 / 0.27)
                    mesh.cylinder(
                        x + dx,
                        y + dy,
                        z + height + 0.09,
                        0.57,
                        0.41,
                        colors['slate'],
                        10,
                    )
                    mesh.cylinder(
                        x + dx,
                        y + dy,
                        z + height + 0.32,
                        0.70,
                        0.12,
                        colors['white'],
                        10,
                    )


def _south_front(mesh, x, y, z, colors, detail):
    # South10 gives seven bays between the two solid jambs. The oblique
    # 00:12 shot separates the round shafts, blade rack and fine inner screen.
    south = y - 43

    def band(u, projection, h, width, depth, height, finish):
        mesh.box(x + u, south - projection, z + h, width, depth, height, colors[finish])

    pitch = 7.8
    span = pitch * 7
    band(0, 0.13, 12.73, span, 0.24, 10.54, SOUTH_CURTAIN)
    band(0, 0.27, 16.08, span, 0.08, 3.96, 'gymSidePane')
    band(0, 0.31, 7.50, span, 0.28, 0.24, 'gymSpandrel')
    band(0, 1.04, 18.08, span + 2.76, 2.26, 0.86, 'gymCladding')
    for i in range(6):
        u = (i - 2.5) * pitch
        mesh.cylinder(
            x + u,
            south - 1.27,
            z + 9.32,
            0.72,
            10.16,
            colors['stone'],
            16 if detail else 10,
        )
        if detail:
            for h in (7.50, 10.85, 14.12):
                mesh.line(
                    (x + u, south - 1.27, z + h - 0.03),
                    (x + u, south - 1.27, z + h + 0.03),
                    0.74,
                    colors['metal'],
                    16,
                )
    for end in (-1, 1):
        band(end * 27.98, 1.03, 9.10, 1.36, 2.18, 18.72, 'gymCladding')
        # Full-height blue returns flank the solid corner pylons.
        band(end * 34.08, 0.11, 9.74, 10.96, 0.25, 20.10, 'gymSidePane')
        band(end * 36.0, 1.18, 9.24, 6.72, 2.46, 19.32, 'gymCladding')
        if detail:
            for u in (30.0, 31.32):
                band(end * u, 0.29, 9.74, 0.08, 0.14, 20.1, 'gymSpandrel')
            for h in (4.26, 7.5, 10.85, 14.12, 17.65):
                band(end * 30.65, 0.32, h, 4, 0.20, 0.10, 'metal')
        for i in range(3):
            band(end * 36.0, 1.45, 18.62 + i * 0.46, 8.6, 3.05, 0.15, 'metal')
    for i in range(4):
        band(0, 1.46, 14.26 + i * 0.79, span, 1.94, 0.16, 'metal')
    for i in range(-6, 7, 1 if detail else 2):
        band(i * pitch / 2, 1.97, 15.91, 0.10, 0.18, 3.59, 'metal')
    if detail:
        for i in range(-17, 18):
            band(i * pitch / 5, 0.33, 12.62, 0.066, 0.08, 10.02, 'gymSpandrel')
        for h in (9.88, 12.22, 14.12, 16.43):
            band(0, 0.36, h, span, 0.08, 0.065, 'gymSpandrel')
        for i in range(11):
            band(0, 0.46, 11.76 + i * 0.23, span, 0.17, 0.062, 'metal')
        # Small condenser boxes sit on the beam, below the overhanging roof.
        for u in (-26.6, -21.5, -19.0, -12.5, -10.8, -4.1, 3.6, 11.6, 18.1, 21.2, 26.6):
            band(u, 1.53, 19.02, 1.24, 0.67, 1.04, 'white')
            mesh.face(
                [
                    (
                        x + u - 0.13 + 0.38 * math.cos(i * math.tau / 12),
                        south - 1.89,
                        z + 19.02 + 0.38 * math.sin(i * math.tau / 12),
                    )
                    for i in range(12)
                ],
                colors['slate'],
            )


def _pool_east_openings(mesh, wall, y, z, colors, detail):
    """Photo-scaled east wall openings, visible in GXU's 00:07 aerial."""
    # Thin stone cladding forms actual reveals against the closed pool wall.
    # Y increases northwards (screen right). The last pane meets the edge
    # of the observed section; the obscured bays retain their v4 geometry.
    sill, head = 0.85, 11.35
    spans = (
        (-18.9, -18.30, 6.00, 'dark'),
        (-15.0, -14.40, 6.00, 'dark'),
        (-11.1, -10.50, 1.65, 'dark'),
        (-9.65, -1.30, 1.15, 'glass'),
        (-0.55, 3.40, 1.15, 'glass'),
    )

    def panel(start, end, bottom, top, depth, finish):
        mesh.box(
            wall + depth / 2 - 0.015,
            y + (start + end) / 2,
            z + (bottom + top) / 2,
            depth,
            end - start,
            top - bottom,
            colors[finish],
        )

    edge = -20.40
    for start, end, bottom, finish in spans:
        # The continuous substrate also closes the wall below every sill.
        panel(edge, start, sill, head, 0.24, 'stone')
        panel(start, end, sill, bottom, 0.24, 'stone')
        panel(start, end, 10.75, head, 0.24, 'stone')
        panel(
            start,
            end,
            bottom,
            10.75,
            0.065,
            'gymSidePane' if finish == 'glass' else 'gymSpandrel',
        )
        if finish == 'dark':
            panel(start, end, 8.37, 8.98, 0.24, 'stone')
        elif detail:
            panel(start, end, 6.00, 6.09, 0.11, 'metal')
            count = round((end - start) / 1.55)
            for i in range(1, count):
                u = start + i * (end - start) / count
                panel(u - 0.035, u + 0.035, bottom, 10.75, 0.13, 'metal')
        edge = end
    panel(edge, 3.60, sill, head, 0.24, 'stone')


def _pool(mesh, z, colors, detail):
    # Low north wing offset towards the west; continuous roof rises in tiers.
    x, y = -104.5, -277
    mesh.box(x, y, z + 5.84, 41.3, 62.5, 12.68, colors['stone'])
    lower = _ring(x, y, 22.5, 32, z + 11.96)
    mesh.face(lower[::-1], colors['metal'])
    for rx, ry, h, finish in (
        (22.5, 32, 12.3, 'paleRoof'),
        (18, 28, 12.8, 'paleRoof'),
        (18, 28, 13.56, 'gymSpandrel'),
        (18.42, 28.42, 13.56, 'paleRoof'),
        (18.42, 28.42, 13.70, 'paleRoof'),
        (14.8, 25, 13.75, 'paleRoof'),
        (10, 25, 14.43, 'paleRoof'),
        (2, 25, 14.85, 'paleRoof'),
    ):
        upper = _ring(x, y, rx, ry, z + h)
        _join(mesh, lower, upper, colors[finish])
        lower = upper
    mesh.face(lower, colors['paleRoof'])
    # The narrow shadow course and overhanging cap read separately in the aerial.
    for sign in (-1, 1):
        side = Elevation(mesh, colors, x + sign * 20.65, y, z, sign)
        side.panel(-31.25, 31.25, 10.84, 11.12, 0, 1.32, 'metal')
        side.panel(-31.25, 31.25, 11.12, 11.96, 0, 0.59, 'gymSpandrel')
        if detail:
            for i in range(-6, 7):
                side.panel(
                    4 * i - 0.06, 4 * i + 0.06, 12.8, 13.56, -2.68, -2.48, 'metal'
                )
    if detail:
        # Shallow transverse seams on the pitched barrel above the pool.
        section = (
            (-14.8, 13.75),
            (-10, 14.43),
            (-2, 14.85),
            (2, 14.85),
            (10, 14.43),
            (14.8, 13.75),
        )
        for i in range(-9, 10):
            rib = [(x + u, y + i * 2.6, z + h) for u, h in section]
            for start, end in zip(rib, rib[1:]):
                mesh.line(start, end, 0.047, colors['metal'], 4)
    east = Elevation(mesh, colors, x + 20.65, y, z, 1)
    for i in (-3, 1, 2, 3):
        u = i * 8
        for edge in (u - 3.58, u + 3.58):
            east.panel(edge - 0.18, edge + 0.18, 4.0, 10.84, 0, 0.64, 'gymCladding')
        east.panel(u - 3.4, u + 3.4, 3.94, 4.15, 0, 0.72, 'metal')
        east.panel(u - 3.4, u + 3.4, 9.45, 10.84, 0, 0.49, 'gymCladding')
        if detail:
            east.panel(u - 3.4, u + 3.4, 6.0, 6.1, 0.14, 0.34, 'metal')
        east.glazing(u - 3.4, u + 3.4, 4.15, 9.45, 0.16, detail, 4)
    _pool_east_openings(mesh, x + 20.65, y, z, colors, detail)
    pool_sides(mesh, colors, x, y, z, detail)


def _main_walls(mesh, x, y, z, colors):
    # Subdivide the backing wall itself so the entrance doors sit flush on
    # glazing at landing level. The reserved mounting plane stays continuous.
    low, high = z - 0.50, z + 19.96
    floor = _ring(x, y, 39.54, 43, low)
    boundary = []
    for a, b in zip(floor, floor[1:] + floor[:1]):
        for t in (0, 0.13, 0.87):
            boundary.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), low))
    mesh.face(boundary[::-1], colors['stone'])
    mesh.face([(a, b, high) for a, b, _ in boundary], colors['stone'])
    for i, (a, b) in enumerate(zip(floor, floor[1:] + floor[:1])):
        for u, v in ((0, 0.13), (0.13, 0.87), (0.87, 1)):

            def at(t, h):
                return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), h)

            for h0, h1, finish in (
                (low, z + 4.26, 'stone'),
                (z + 4.26, z + 7.6, 'glass'),
                (z + 7.6, z + 18.5, 'stone'),
                (z + 18.5, high, 'dark'),
            ):
                color = finish if u == 0.13 and i < 2 else 'stone'
                mesh.face([at(u, h0), at(v, h0), at(v, h1), at(u, h1)], colors[color])


def stadium_shell(l, b, z, C, detail):
    """Generate the enclosed shell at the shared south-entry datum."""
    if SOUTH_CURTAIN not in C:
        C[SOUTH_CURTAIN] = material(SOUTH_CURTAIN, (0.085, 0.37, 0.54), 0.29, 0.24)
    mesh = Mesh()
    x, y = l['center']
    # The plinth extends below the lowest adjacent terrain sample.
    side_finishes(C)
    _main_walls(mesh, x, y, z, C)
    _roof(mesh, x, y, z, C, detail)
    _pool(mesh, z, C, detail)
    _south_front(mesh, x, y, z, C, detail)
    hall_north(mesh, C, x, y, z, detail)
    for sign in (-1, 1):
        hall_side(mesh, C, x, y, z, sign, detail)
    return mesh
