"""South reading-room porch. The 2019 south and southwest views in
library-exterior-evidence.json show a recessed glazed hall and rubblestone
returns, with the last pair of columns down at court level. The widths of
the two returns and the rail detail are estimates in the mapped local frame.
"""

import math

from geometry import Mesh
from library_north_steps import stone_flight

CENTRE = 1.8
BASE = 1.44
DOOR_HALF = 2.43
HEAD = 4.32
TOE = -45.30
RISERS = 12
RUN = 0.395
EDGE = TOE + (RISERS - 1) * RUN
PIER = -38.77
HALF = 14.77
CHEEK = 1.10
COLUMNS = (-19.0, -14.2, -9.39, -4.59, 4.59, 9.39, 14.2, 19.0)


def column_row(mesh, front, z, C, detail):
    face = front - 4.7
    shaft, cap = C['libraryColumn'], C['libraryLimestone']
    for offset in COLUMNS:
        x = CENTRE + offset
        foot = z + (0 if abs(offset) > 18 else BASE)
        top = z + 10.28
        mesh.cylinder(
            x,
            face,
            (top + foot) / 2,
            0.579,
            top - foot,
            shaft,
            24 if detail else 12,
            topr=0.493,
        )
        for level, r, h in ((foot + 0.095, 0.741, 0.19), (top - 0.09, 0.679, 0.18)):
            mesh.cylinder(x, face, level, r, h, cap, 20 if detail else 10)
        if detail:
            mesh.cylinder(x, face, foot + 0.232, 0.712, 0.086, cap, 22, topr=0.625)
            mesh.cylinder(x, face, top - 0.225, 0.547, 0.09, cap, 22, topr=0.654)
    for offset in (-16.6, -11.79, -6.99, -2.29, 2.29, 6.99, 11.79, 16.6):
        x = CENTRE + offset
        if detail:
            mesh.cylinder(x, face + 0.135, z + 10.262, 0.168, 0.04, C['libraryMullion'])
        mesh.cylinder(
            x, face + 0.135, z + 10.237, 0.119, 0.017, C['libraryReadingLamp'], 10
        )


def _cladding(m, a, b, h, z, mat, detail):
    """Shallow staggered blocks on a solid plinth between the pilasters."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    width = math.hypot(dx, dy)
    angle = math.atan2(dy, dx)
    for i in range(6):
        first = 0.435 if i % 2 else 0
        bounds = [0.0]
        if first and first < width - 0.22:
            bounds.append(first)
        if detail:
            while width - bounds[-1] > 1.115:
                bounds.append(bounds[-1] + 0.826)
        bounds.append(width)
        for j, (u, v) in enumerate(zip(bounds, bounds[1:])):
            distance = (u + v) / 2 / width
            m.box(
                a[0] + dx * distance,
                a[1] + dy * distance,
                z + h * (i + 0.5) / 6,
                v - u - 0.013,
                0.098 + (i + 2 * j) % 3 * 0.018,
                h / 6 - 0.014,
                mat,
                angle,
            )


def south_steps(cx, front, z, C, detail):
    m = Mesh()
    slab, stone, cap, metal = (
        C['libraryTread'],
        C['libraryCourtStone'],
        C['libraryLimestone'],
        C['metal'],
    )
    # The top tread continues under the column bases. In the central bay
    # the slab ends along the actual south wall edge in south_shell().
    flight = Mesh()
    stone_flight(
        flight, cx, z, -TOE, RISERS, RUN, BASE / RISERS, 2 * HALF, slab, cap, detail
    )
    flight.rotate_z(cx, 0, math.pi)
    m.extend(flight)
    end = HALF + CHEEK
    # The central panel between the riser and the mapped sill is generated
    # with the shell. The side panels meet the two tapered piers.
    for s in (-1, 1):

        def base(x0, x1, a, b, top, mat):
            m.box(
                cx + s * (x0 + x1) / 2,
                (a + b) / 2,
                z + (top - 1.17) / 2,
                x1 - x0,
                b - a,
                top + 1.17,
                mat,
            )

        base(9.5, end, EDGE, PIER, BASE, slab)
        base(HALF, end, TOE, EDGE, BASE, stone)
        base(end, 22, TOE, front, 0, slab)
        x = cx + s * end
        _cladding(m, (x, PIER), (x, TOE), BASE, z, cap, detail)
        _cladding(m, (cx + s * HALF, TOE), (x, TOE), BASE, z, cap, detail)
        _cladding(m, (x, PIER), (cx + s * 19.57, PIER), BASE + 0.57, z, cap, detail)
        m.box(
            cx + s * (HALF + CHEEK / 2),
            (TOE + EDGE) / 2,
            z + BASE + 0.055,
            CHEEK + 0.076,
            EDGE - TOE + 0.065,
            0.11,
            cap,
        )
        m.box(
            cx + s * (end + 19.56) / 2,
            PIER - 0.064,
            z + BASE + 0.59,
            19.56 - end,
            0.17,
            0.065,
            cap,
        )
        # The short stainless returns run along the side landings. The
        # central bay remains clear in the frontal elevation.
        a, b = PIER - 0.08, TOE + 0.09
        u = x - s * 0.155
        for height in (0.35, 0.89):
            m.line((u, a, z + BASE + height), (u, b, z + BASE + height), 0.031, metal)
        count = math.ceil((a - b) / 1.36)
        for i in range(count + 1):
            v = a + (b - a) * i / count
            m.line((u, v, z + BASE), (u, v, z + BASE + 0.89), 0.031, metal)
            if detail:
                m.cylinder(u, v, z + BASE + 0.902, 0.043, 0.053, metal, 8)
                m.cylinder(
                    u,
                    v,
                    z + BASE + (0.121 if v < EDGE else 0.011),
                    0.077,
                    0.03,
                    metal,
                    10,
                )
                if i < count:
                    low = z + BASE + 0.37
                    high = z + BASE + 0.87
                    mid = v + (b - a) / count * 0.5
                    for d in (-0.286, 0.286):
                        m.line(
                            (u, mid, low), (u, mid + d, (low + high) / 2), 0.014, metal
                        )
                        m.line(
                            (u, mid, high), (u, mid + d, (low + high) / 2), 0.014, metal
                        )
    return m


def hall_floor(m, plane, lo, hi, depth, z, C):
    # The OSM edge is slightly skewed. Use both of its actual endpoints,
    # instead of ending the landing on the nominal canopy axis at -35.25.
    a, b = sorted([plane(t, 0, BASE) for t in (lo, hi)])
    xa, xb = a[0], b[0]
    m.face([(xa, EDGE, z + BASE), (xb, EDGE, z + BASE), b, a], C['libraryTread'])
    # Join the skewed inner threshold to the level floor behind the glass.
    a, b = sorted([plane(t, depth, BASE) for t in (lo, hi)])
    m.face([a, b, (xb, -26.44, z + BASE), (xa, -26.44, z + BASE)], C['libraryLanding'])


def south_doors(doors, frames, cx, front, z, C, detail):
    face = front + 3.46
    steel, frame = C['metal'], C['libraryMullion']
    glass, light = C['libraryDoorPane'], C['libraryReadingLamp']
    floor = z + BASE

    def panel(u, y, h, w, d, t, mat):
        frames.box(cx + u, y, floor + h, w, d, t, mat)

    span = DOOR_HALF * 2
    leaf = span / 4
    for j in range(4):
        x = cx + (j - 1.5) * leaf
        y = face - (0.067 if j in (1, 2) else 0)
        doors.face(
            [
                (x + w, y, floor + level)
                for w, level in (
                    (-leaf / 2, 0),
                    (leaf / 2, 0),
                    (leaf / 2, 2.88),
                    (-leaf / 2, 2.88),
                )
            ],
            glass,
        )
        for h in (0.094, 2.81):
            panel(x - cx, y, h, leaf, 0.083, 0.135, steel)
        for s in (-1, 1):
            panel(x - cx + s * (leaf / 2 - 0.027), y, 1.44, 0.054, 0.091, 2.88, frame)
        if detail:
            panel(x - cx, y - 0.014, 1.051, leaf, 0.026, 0.045, C['libraryColumn'])
            hand = x + (-1 if j % 2 == 0 else 1) * leaf * 0.36
            frames.line(
                (hand, y - 0.113, floor + 0.853),
                (hand, y - 0.113, floor + 1.59),
                0.026,
                steel,
                8,
            )
            for h in (0.92, 1.52):
                frames.line(
                    (hand, y, floor + h), (hand, y - 0.119, floor + h), 0.018, steel
                )
    panel(0, face - 0.048, 2.984, span + 0.47, 0.34, 0.224, C['libraryColumn'])
    for s in (-1, 1):
        panel(
            s * (DOOR_HALF + 0.103),
            face - 0.047,
            1.44,
            0.207,
            0.307,
            2.88,
            C['libraryColumn'],
        )
        panel(s * 2.53, face + 2.6, 1.61, 0.18, 5.43, 3.22, C['libraryAshlar'])
    # Only build the visible depth of the side bays. Real offsets separate
    # the ceiling light, mullions, counters and dark interior from the pane.
    panel(0, face + 5.55, 4.52, 19.16, 0.27, 9.04, frame)
    panel(0, face + 2.82, 8.91, 19, 5.53, 0.14, C['libraryColumn'])
    for s in (-1, 1):
        panel(s * 9.59, face + 2.82, 4.5, 0.18, 5.43, 9, frame)
        panel(s * 6.08, face + 2.20, 0.51, 5.17, 0.89, 1.02, frame)
        panel(s * 6.08, face + 2.20, 1.046, 5.27, 0.98, 0.052, C['libraryAshlar'])
        panel(s * 6.04, face + 2.76, 4.64, 6.98, 4.87, 0.202, C['libraryColumn'])
        for k in range(4):
            x = s * (3.49 + 1.591 * k)
            panel(x, face + 4.60, 4.34, 0.16, 0.38, 8.68, C['libraryColumn'])
            for h1 in (4.51, 8.81):
                panel(x, face + 2.23, h1, 0.164, 2.78, 0.048, light)
            if detail:
                panel(x, face + 1.74, 0.58, 1.053, 0.063, 0.77, C['wood'])
        if detail:
            for u in (3.18, 5.96, 8.74):
                panel(s * u, face + 0.42, 5.22, 0.052, 0.057, 1.02, steel)
            panel(s * 6.00, face + 0.42, 5.72, 5.68, 0.063, 0.064, steel)
    panel(0, face + 2.57, 3.2, 5.08, 5.41, 0.19, C['libraryColumn'])
    panel(0, face + 5.24, 1.61, 5.08, 0.19, 3.22, C['libraryRibbon'])
    for i in (-1, 0, 1):
        panel(i * 1.25, face + 5.134, 1.52, 0.062, 0.078, 3.04, frame)
    for i in (0.625, 2.6, 4.61):
        panel(0, face + i, 3.077, 2.7, 0.23, 0.061, light)
