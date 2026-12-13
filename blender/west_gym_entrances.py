"""South entrance of way/699156920, in the stadium shell's world axes (metres)."""

from geometry import MATERIALS

SOUTH_CURTAIN = 'westGymSouthCurtain'


def _profile(m, left, right, outline, material):
    """Extrude a counterclockwise YZ section in +X."""
    west = [(left, y, z) for y, z in outline]
    east = [(right, y, z) for y, z in outline]
    m.face(west[::-1], material)
    m.face(east, material)
    for i, p in enumerate(west):
        j = (i + 1) % len(west)
        m.face([p, west[j], east[j], east[i]], material)


def _forecourt(m, x, z, C):
    # The asphalt/curb mesh sits about 0.41 m above terrain. The south
    # seam follows the exported curb on its uninterrupted western section.
    # Rectangular forecourt with beds along the street and a short paved neck.
    # Split the wide rows at the neck endpoints so the curb return has no T seam.
    offsets = (-27, -12, 4, 27)
    rows = [
        [(x + u, -431, z - 0.39 + 0.0059 * (u + 12)) for u in offsets],
        [(x + u, -418, z - 0.10) for u in offsets],
        [(x + u, -412, z + 0.06) for u in offsets],
        [(x + u, -394, z + 0.06) for u in offsets],
    ]
    curb = [(x - 12, -438.332, z - 0.516), (x + 4, -437.852, z - 0.422)]
    sections = [(curb, rows[0][1:3])]
    sections.extend(zip(rows, rows[1:]))
    for a, b in sections:
        for i in range(len(a) - 1):
            m.face([a[i], a[i + 1], b[i + 1]], C['path'])
            m.face([a[i], b[i + 1], b[i]], C['path'])
    border = (
        [row[0] for row in rows[::-1]]
        + [rows[0][1]]
        + curb
        + [rows[0][2]]
        + [row[-1] for row in rows]
        + rows[-1][-2:0:-1]
    )
    for a, b in zip(border, border[1:] + border[:1]):
        m.face([(a[0], a[1], z - 1.15), (b[0], b[1], z - 1.15), b, a], C['stone'])
    for left, right in ((-26, -12.5), (4.5, 26)):
        cx, width = x + (left + right) / 2, right - left
        m.box(cx, -429.3, z - 0.16, width, 2.1, 0.70, C['paleRoof'])
        m.box(cx, -429.3, z + 0.25, width - 0.46, 1.63, 0.22, C['green'])


def add_entrances(m, l, b, z, C, detail):
    """Append both LODs' approach, raised gallery, doors and planted stair cheeks."""
    x = l['center'][0]
    wall, landing, toe = -394.0, -400.8, -411.3
    top, base = z + 4.26, z + 0.06
    stone = C['gymCladding']
    # Give the steps their own Draco primitive. Sharing the roof primitive
    # would quantize millimetre-scale stair edges over the entire building.
    if 'gymTread' not in C:
        finish = MATERIALS[C['paleRoof']].copy()
        finish.name = 'gymTread'
        C['gymTread'] = len(MATERIALS)
        MATERIALS.append(finish)
    tread = C['gymTread']
    _forecourt(m, x, z, C)

    # Elevated gallery also shelters the ground level. Columns continue into soil.
    m.box(
        x,
        (wall + 0.10 + landing) / 2,
        top - 0.30,
        54,
        wall + 0.10 - landing,
        0.60,
        stone,
    )
    for offset in (-24, -16, -8, 0, 8, 16, 24):
        m.box(
            x + offset,
            landing + 1,
            (z - 0.55 + top - 0.6) / 2,
            0.70,
            0.85,
            top - 0.6 - (z - 0.55),
            stone,
        )
    for sign in (-1, 1):
        m.box(x + sign * 20.75, landing + 0.14, top + 0.44, 12.5, 0.28, 0.88, stone)
        m.box(
            x + sign * 26.86,
            (wall + landing) / 2,
            top + 0.44,
            0.28,
            wall - landing,
            0.88,
            stone,
        )

    # Both LODs use the same walking surface at every tread.
    count = 28
    # Seat the last tread just inside the gallery. Separately quantized
    # material edges can otherwise open a slit at their butt joint.
    profile = [
        (toe, base - 0.22),
        (landing + 0.012, base - 0.22),
        (landing + 0.012, top - 0.002),
        (landing, top),
    ]
    for i in range(count, 0, -1):
        y = toe + (landing - toe) * (i - 1) / count
        # A 30 mm batter on each 150 mm riser gives both Draco grids a
        # continuous surface at nosings, including the approach to the first.
        profile.append((y + 0.03, base + (top - base) * i / count))
        profile.append((y, base + (top - base) * (i - 1) / count))
    _profile(m, x - 14.5, x + 14.5, profile, tread)

    # Splayed-in-perspective in the street photograph, parallel in the aerial.
    for offset in (-14.15, -4.72, 4.72, 14.15):
        side = [
            (toe, base),
            (landing, top - 0.03),
            (landing, top + 0.80),
            (toe, base + 0.80),
        ]
        _profile(m, x + offset - 0.54, x + offset + 0.54, side, stone)
        planted = [(toe + 0.2, base + 0.84), (landing - 0.2, top + 0.68)]
        segments = 26 if detail else 2
        for i in range(segments, -1, -1):
            t = i / segments
            y = toe + 0.2 + (landing - toe - 0.4) * t
            crown = (0.04, 0.16, 0.07, 0.21, 0.14)[i % 5]
            planted.append((y, base + 1.05 + (top - base - 0.13) * t + crown))
        _profile(m, x + offset - 0.40, x + offset + 0.40, planted, C['green'])

    # Four leaves between projecting sidelights in each of the three stair bays.
    for i in range(-3, 4):
        cx = x + i * 7.8
        if abs(i) <= 1:
            _portal(m, cx, wall, top, C, detail)
            continue
        m.box(cx, wall - 0.14, top + 1.57, 7.8, 0.22, 3.14, C[SOUTH_CURTAIN])
        if detail:
            for k in (-1.5, -0.5, 0.5, 1.5):
                m.box(
                    cx + k * 1.56,
                    wall - 0.31,
                    top + 1.57,
                    0.07,
                    0.15,
                    3.14,
                    C['gymSpandrel'],
                )
        # Ground-floor glazing behind the gallery, visible outside the stair.
        m.box(cx, wall - 0.09, z + 1.86, 7.8, 0.20, 3.6, C['gymSidePane'])
        if detail:
            m.box(cx, wall - 0.28, z + 2.76, 7.8, 0.2, 0.12, C['metal'])
            for k in range(-2, 3):
                m.box(
                    cx + 1.56 * k,
                    wall - 0.23,
                    z + 1.86,
                    0.09,
                    0.12,
                    3.6,
                    C['gymSpandrel'],
                )

    # Slim cap rails on the solid returns beside the planting troughs.
    if detail:
        for sign in (-1, 1):
            for i in range(7):
                m.box(
                    x + sign * (14.6 + i * 2.03),
                    landing + 0.14,
                    top + 0.96,
                    0.05,
                    0.05,
                    0.19,
                    C['metal'],
                )
            m.box(
                x + sign * 20.75,
                landing + 0.14,
                top + 1.06,
                12.5,
                0.075,
                0.07,
                C['metal'],
            )


def _portal(m, cx, wall, top, C, detail):
    def frame(u, projection, h, width, depth, height, finish):
        m.box(cx + u, wall - projection, top + h, width, depth, height, C[finish])

    frame(0, 0.08, 1.17, 4.8, 0.18, 2.34, 'gymSidePane')
    frame(0, 0.30, 2.79, 7.8, 0.15, 0.70, SOUTH_CURTAIN)
    frame(0, 0.54, 2.39, 7.8, 1.1, 0.14, 'gymSpandrel')
    frame(0, 1.08, 2.41, 7.8, 0.12, 0.09, 'metal')
    for sign in (-1, 1):
        frame(sign * 3.15, 0.44, 1.16, 1.5, 0.18, 2.32, SOUTH_CURTAIN)
        frame(sign * 2.4, 0.38, 1.16, 0.16, 0.76, 2.32, 'metal')
    if detail:
        frame(0, 0.22, 0.10, 4.8, 0.13, 0.20, 'metal')
        for k in range(-2, 3):
            frame(k * 1.2, 0.44, 2.79, 0.08, 0.16, 0.70, 'gymSpandrel')
        for k in (-1, 0, 1):
            frame(k * 1.2, 0.21, 1.21, 0.08, 0.12, 2.22, 'metal')
        for u in (-1.2, 1.2):
            for offset in (-0.14, 0.14):
                frame(u + offset, 0.35, 1.18, 0.05, 0.055, 0.88, 'paleRoof')
                for h in (0.8, 1.56):
                    frame(u + offset, 0.25, h, 0.05, 0.2, 0.05, 'metal')
