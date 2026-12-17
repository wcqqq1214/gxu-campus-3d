"""Visible space behind the library north doors, in the library's metre frame.

The opening and six individual panes follow the libraryNorthDoor2026 tender.
Depth, light spacing, trim and notice frames are illustrative, based on the
group photograph published by the College of Foreign Languages in July 2022.
"""

from geometry import Mesh
from library_north_steps import INNER_LIFT

WALL = 27.25
BACK = 20.42
JAMB = 5.18


def open_wall(body, start, z, cx):
    """Lift just the one closing face of the central reading block."""
    count = 0
    for face in body.f[start:]:
        if len(face) != 4:
            continue
        a, b = (body.v[i] for i in face[:2])
        if (
            min(a[1], b[1]) < 26
            or min(a[0], b[0]) >= cx - JAMB
            or max(a[0], b[0]) <= cx + JAMB
        ):
            continue
        count += 1
        for i in face[:2]:
            x, y, _ = body.v[i]
            body.v[i] = (x, y, z + 5.32)
    if count != 1:
        raise ValueError('Library central entrance no longer meets its opening')


def vestibule(spec, z, C, detail):
    m = Mesh()
    cx = spec['centerX']
    floor = z + spec['landingHeight'] + INNER_LIFT
    trim, metal, frame, pane, light = [
        C[k]
        for k in (
            'libraryColumn',
            'metal',
            'libraryMullion',
            'libraryDoorPane',
            'libraryReadingLamp',
        )
    ]
    stone, slab, glass = C['libraryAshlar'], C['libraryLanding'], C['libraryRibbon']

    def block(u, y, h, w, d, t, mat):
        m.box(cx + u, y, floor + h, w, d, t, mat)

    def sheet(u, y, h, w, t, mat):
        pts = [
            (cx + u + dx, y, floor + h + dh)
            for dx, dh in ((-w / 2, 0), (-w / 2, t), (w / 2, t), (w / 2, 0))
        ]
        m.face(pts, mat)

    # Recess through the stone facing, the curtain wall and the mapped shell.
    block(0, 27.08, 4.092, 25.52, 0.28, 1.616, stone)
    for s in (-1, 1):
        block(s * (JAMB + 13.44) / 2, 27.06, 0.59, 13.44 - JAMB, 0.32, 5.42, stone)
        block(s * 4.42, 27.226, 1.63, 1.54, 0.098, 3.26, glass)
        block(s * 4.42, 27.30, 2.48, 1.54, 0.055, 0.056, frame)
        block(s * 4.42, 27.30, 1.61, 0.053, 0.058, 3.22, frame)
        block(s * 3.48, WALL + 0.14, 1.275, 0.36, 0.40, 2.55, trim)
        block(s * 5.11, (WALL + BACK) / 2, 1.66, 0.16, WALL - BACK, 3.32, stone)
    block(0, WALL + 0.14, 2.73, 7.32, 0.40, 0.36, trim)
    block(0, WALL + 0.37, 2.40, 6.60, 0.20, 0.30, metal)
    block(0, 27.24, 3.10, 7.32, 0.11, 0.38, glass)
    # No opaque backing behind the six 1 by 2.25 metre clear leaves.
    block(0, 27.35, 0.013, 6.60, 0.31, 0.026, metal)
    for j in range(6):
        u = (j - 2.5) * 1.10
        y = WALL + (0.154 if j in (2, 3) else 0.074)
        sheet(u, y, 0, 1, 2.25, pane)
        for s in (-1, 1):
            block(u + s * 0.525, y, 1.125, 0.05, 0.083, 2.25, frame)
        for h in (0.074, 2.204):
            block(u, y, h, 1, 0.058, 0.091, metal)
        if detail:
            for h in (1.021, 1.112):
                block(u, y + 0.006, h, 1.0, 0.011, 0.021, trim)
            if j in (0, 5):
                x = cx + u
                m.line(
                    (x, y + 0.109, floor + 0.85),
                    (x, y + 0.109, floor + 1.45),
                    0.024,
                    metal,
                    8,
                )
                for h in (0.895, 1.405):
                    m.line((x, y, floor + h), (x, y + 0.11, floor + h), 0.019, metal, 8)
    # Inner glass line and ceiling baffles give the entry real parallax.
    block(0, 23.735, -0.085, 10.36, 6.63, 0.17, slab)
    block(0, 23.87, 3.36, 10.36, 6.78, 0.16, trim)
    block(0, BACK, 1.64, 10.36, 0.19, 3.28, glass)
    for i in range(-4, 5):
        block(i * 1.19, BACK + 0.112, 1.64, 0.052, 0.13, 3.28, frame)
    for y in (21.98, 24.12, 26.32):
        for x in (-3.23, 0, 3.23):
            block(x, y, 3.25, 1.72, 0.29, 0.066, light)
    if detail:
        block(0, WALL + 0.511, 2.46, 0.25, 0.13, 0.095, C['dark'])
        block(0, WALL + 0.579, 2.46, 0.108, 0.02, 0.041, glass)
        for s in (-1, 1):
            block(s * 4.52, 23.76, 0.50, 0.82, 5.03, 1.0, frame)
            block(s * 4.52, 23.76, 1.037, 0.89, 5.12, 0.074, trim)
            for i in range(5):
                block(s * 4.09, 21.75 + i, 0.495, 0.047, 0.945, 0.925, stone)
    return m
