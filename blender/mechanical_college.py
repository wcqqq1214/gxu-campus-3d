"""Mechanical college: south entrance and stepped volumes from exterior views.

The six-storey west end, south sign wall and two-sided entrance canopy are
constrained by the university photograph and geolocated street views. Heights,
transition positions and details obscured by trees are approximate.
"""

import math
from pathlib import Path

from building_finishes import rgb
from college_details import flight, pane
from geometry import Mesh
from humanities_facades import finish

BUILDING_ID = 'way/759079683'
# Ortho imagery (Google z21, Esri z19, AMap z18) shows the west block's roof
# resurfaced bright warm white while the east wings stayed dark blue-grey.
# Both are the measured imagery means.
WEST_ROOF = ('mechWestRoof', rgb('#cbbeb0'), 0.62)
EAST_ROOF = ('mechEastRoof', rgb('#393b47'), 0.8)
# Mean navy of the entrance characters sampled from me-art4325-03.jpg.
SIGN_BLUE = ('mechSignBlue', (0.016, 0.030, 0.070), 0.5)


WEST = -281.52
GALLERY_END = -276.27
WEST_DOOR = (-1016.548, -1013.452)
SOUTH = -1027.48
SIGN_Y = -1027.728
SOUTH_DOOR = -268.35
STEP_FOOT = -1029.105
DOOR_FLOOR = 0.667
REVEAL = 3.636
WEST_WINDOWS = (
    -1023.63,
    -1021.24,
    -1019.412,
    -1017.64,
    -1012.39,
    -1010.63,
    -1008.58,
    -1006.466,
)
SOUTH_WINDOWS = (-279.1, -276.5, -274.84, -261.8, -259.1, -256.4, -253.7, -251.0)


def west_block(body, z, east, south, north, height, wall, white, dark, stone):
    """Leave the recess open through the wall, including at campus scale."""
    x = WEST
    outer = [(x, south), (east, south), (east, north), (x, north)]
    bed = z - 0.5
    roof = z + height
    body.face([(*p, bed) for p in outer[::-1]], wall)
    body.face([(*p, roof) for p in outer], wall)
    for a, b in zip(outer, outer[1:]):
        body.face([(*a, bed), (*b, bed), (*b, roof), (*a, roof)], wall)
    lo, hi = WEST_DOOR
    sill = z + DOOR_FLOOR
    head = z + 3.175
    back = WEST + REVEAL
    for u, v, a, b, x0, finish_id in [
        (south, lo, bed, roof, x, wall),
        (hi, north, bed, roof, x, wall),
        (lo, hi, bed, sill, x, wall),
        (lo, hi, head, roof, x, wall),
        (lo, hi, sill, head, back, dark),
    ]:
        body.face([(x0, v, a), (x0, u, a), (x0, u, b), (x0, v, b)], finish_id)
    for y, d in [(lo, 1), (hi, -1)]:
        body.face(
            [(x, y, sill), (x, y, head), (back, y, head), (back, y, sill)][::d], wall
        )
    for top, d, finish_id in [(sill, 1, stone), (head, -1, white)]:
        body.face(
            [(x, lo, top), (back, lo, top), (back, hi, top), (x, hi, top)][::d],
            finish_id,
        )


def balustrade(m, a, b, level, metal, detail):
    """The west street view shows slender bars and an open gap over the slab."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    angle = math.atan2(dy, dx)
    length = math.hypot(dx, dy)
    for h, d, w in [(1.079, 0.063, 0.064), (0.291, 0.041, 0.043)]:
        m.box(
            a[0] + dx / 2, a[1] + dy / 2, level + h, length + 0.026, d, w, metal, angle
        )
    bays = math.ceil(length / 1.57)
    pitch = 10 if detail else 1
    for j in range(pitch * bays):
        t = j / (pitch * bays)
        major = j % pitch == 0
        h = 0.956 if major else 0.771
        d = 0.053 if major else 0.024
        m.box(
            a[0] + dx * t,
            a[1] + dy * t,
            level + 1.064 - h / 2,
            d,
            d,
            h,
            metal,
            angle,
            bottom=False,
        )


def corner_hall(m, facade, z, C, detail):
    """Narrow glazed bays in the limestone facing under the returning canopy."""
    front = C['gateStone']
    for x0, x1 in [(-281.53, -273.96), (-262.74, -248.934)]:
        m.box((x0 + x1) / 2, SOUTH + 1.282, z + 1.854, x1 - x0, 2.564, 3.86, front)
    for x in SOUTH_WINDOWS:
        pane(facade, x, SOUTH, z + 2.057, 0.909, 2.814, (0, -1), C, detail)
    lo, hi = WEST_DOOR
    for a, b in [(-1024.982, lo), (hi, -1005.147)]:
        m.box(-282.527, (a + b) / 2, z + 1.846, 2.04, b - a, 3.875, front)
    for y in WEST_WINDOWS:
        pane(facade, -283.551, y, z + 2.113, 0.851, 2.786, (-1, 0), C, detail)
    m.box(-282.531, -1015, z + 3.46, 2.071, hi - lo, 0.578, C['dark'])
    m.box(-282.542, -1015, z + DOOR_FLOOR - 0.363, 2.044, hi - lo, 0.726, front)
    # Return the stone around the corner without closing the west passage.
    corner = (-281.53, -1024.982)
    for j in range(12):
        arc = [
            (
                corner[0] - 2.017 * math.cos(i * math.pi / 24),
                corner[1] - 2.498 * math.sin(i * math.pi / 24),
            )
            for i in (j, j + 1)
        ]
        m.face(
            [
                (*arc[0], z - 0.25),
                (*arc[1], z - 0.25),
                (*arc[1], z + 3.804),
                (*arc[0], z + 3.804),
            ],
            front,
        )
        m.face(
            [(*corner, z + 3.804), (*arc[0], z + 3.804), (*arc[1], z + 3.804)], front
        )


def mechanical_college(b, z, C, detail):
    if abs(b['bounds'][0] + 281.54) > 1 or abs(b['bounds'][1] + 1024.99) > 1:
        raise ValueError('Mechanical footprint changed; recheck photo anchors')
    m, body, roof, facade = Mesh(), Mesh(), Mesh(), Mesh()
    wall, white, glass, dark, pink = (
        C[k] for k in ('tenTrim', 'white', 'tenGlass', 'dark', 'pink')
    )
    west_roof = finish(C, *WEST_ROOF)
    east_roof = finish(C, *EAST_ROOF)
    # Mapped west block and progressively narrower east wings; heights are photo estimates.
    for x0, x1, y0, y1, height, cap in [
        (WEST, -261.35, -1024.97, -1003.39, 22.2, west_roof),
        (-261.35, -246.61, -1024.97, -1019.96, 4.06, east_roof),
        (-261.35, -184.07, -1019.96, -1003.43, 18.7, east_roof),
        (-184.07, -150.97, -1019.99, -1008.68, 18.7, east_roof),
    ]:
        if x0 == WEST:
            west_block(body, z, x1, y0, y1, height, wall, white, dark, C['gateStone'])
        else:
            body.box(
                (x0 + x1) / 2,
                (y0 + y1) / 2,
                z + (height - 0.5) / 2,
                x1 - x0,
                y1 - y0,
                height + 0.5,
                wall,
            )
        roof.box(
            (x0 + x1) / 2,
            (y0 + y1) / 2,
            z + height + 0.15,
            x1 - x0,
            y1 - y0,
            0.3,
            cap,
        )
    # Five upper rows over the ground level on the photographed south facade.
    for x0, x1, y, rows, height in [
        (-280.8, -266.64, -1025, 5, 22.2),
        (-261.32, -151.5, -1020.02, 4, 18.7),
    ]:
        n = max(1, round((x1 - x0) / 3.6))
        for floor in range(rows):
            level = z + 5.6 + floor * 3.35
            for j in range(n):
                x = x0 + (j + 0.5) * (x1 - x0) / n
                facade.box(x, y - 0.09, level, 2.25, 0.12, 1.7, glass)
                body.box(x, y - 0.07, level - 1.15, 2.25, 0.14, 0.5, pink)
                if detail:
                    facade.box(x, y - 0.17, level, 0.06, 0.08, 1.7, white)
                    facade.box(x, y - 0.17, level, 2.25, 0.08, 0.055, white)
                    if x0 < -280:
                        for dx in (-0.82, -0.54, -0.27, 0.27, 0.54, 0.82):
                            facade.box(
                                x + dx,
                                y - 0.22,
                                level,
                                0.035,
                                0.045,
                                1.69,
                                C['courtMetal'],
                            )
            # The horizontal joints stop at the sides of the uninterrupted
            # white name pier in the university's full-resolution front photo.
            body.box(
                (x0 + x1) / 2,
                y - 0.13,
                z + 4 + floor * 3.35,
                x1 - x0,
                0.28,
                0.16,
                white,
            )
    # The sign pier is on the south elevation, not on the west end.
    # The three geolocated name-pier rays intersect x=-265 to -263. The
    # lower canopy continues farther east than the six-storey street wall.
    body.box(-264, -1025.08, z + 13.1, 5.31, 0.17, 18.2, white)
    if detail:
        from south_gate import inscription

        for i, char in enumerate('机械工程学院'):
            body.extend(
                inscription(
                    char,
                    -264,
                    -1025.19,
                    z + 18 - i * 1.8,
                    1.2,
                    1.25,
                    C['timeLetter'],
                    True,
                    flat=True,
                    curve_resolution=2,
                )
            )
    # Corner canopy returns around the west elevation. The primary door faces south.
    body.box(-265, -1026.45, z + 4.0, 32.5, 3.1, 0.42, wall)
    body.box(-282.85, -1015, z + 4.0, 2.7, 19.8, 0.42, wall)
    corner = (-281.40, -1024.92)
    for j in range(12):
        angles = [math.pi + j * math.pi / 24, math.pi + (j + 1) * math.pi / 24]
        arc = [
            (corner[0] + 2.83 * math.cos(a), corner[1] + 3.05 * math.sin(a))
            for a in angles
        ]
        for h in (3.79, 4.21):
            body.face([(x, y, z + h) for x, y in (corner, *arc)], wall)
        body.face(
            [
                (*arc[0], z + 3.79),
                (*arc[1], z + 3.79),
                (*arc[1], z + 4.21),
                (*arc[0], z + 4.21),
            ],
            wall,
        )
    x_door = SOUTH_DOOR
    facade.box(x_door, -1025.13, z + 2.03, 9.12, 0.12, 3.16, dark)
    for dx in (-3.32, -1.10, 1.10, 3.32):
        facade.box(x_door + dx, -1025.23, z + 1.78, 2.07, 0.11, 2.44, C['tenGlass'])
        facade.box(
            x_door + dx, -1025.23, z + 3.31, 2.07, 0.11, 0.44, C['libraryMullion']
        )
    # The street view shows broad shallow steps and a second horizontal sign.
    body.box(x_door, -1026.51, z + 0.26, 11.2, 3.03, 0.52, C['gateStone'])
    flight(body, x_door, -1028.025, z, 11.2, 3, 0.36, 0.52 / 3, C['gateStone'])
    body.box(x_door, -1027.99, z + 4.05, 15.2, 0.26, 0.52, C['gateStone'])
    corner_hall(body, facade, z, C, detail)
    if detail:
        # The 2023 and 2025 university photographs show navy 3D characters
        # at the canopy lip, letter-spaced over 1.8 times
        # the column spacing, with the English line spanning the same width.
        # Sizes are scaled to this model's canopy, so they are photo estimates.
        sign_blue = finish(C, *SIGN_BLUE)
        font = Path(__file__).parent / 'fonts/GXUEngineeringSans.ttf'
        lettering = [
            (char, x_door + (i - 2.5) * 1.655, 5.337, 0.967, 0.945)
            for i, char in enumerate('机械工程学院')
        ]
        lettering.append(
            ('SCHOOL OF MECHANICAL ENGINEERING', x_door, 4.594, 10.08, 0.419)
        )
        for text, x, level, w, h in lettering:
            body.extend(
                inscription(
                    text,
                    x,
                    SIGN_Y,
                    z + level,
                    w,
                    h,
                    sign_blue,
                    False,
                    font_path=font,
                    curve_resolution=2,
                    outline=(0.017 if len(text) == 1 else 0.008, C['gateStone']),
                )
            )
    for x in (x_door - 2.8, x_door + 2.8):
        body.cylinder(x, -1027.18, z + 2.13, 0.36, 3.27, C['libraryStone'], 16)
        body.cylinder(x, -1027.18, z + 0.58, 0.42, 0.14, C['libraryStone'], 16)
    # The horizontal glass strip above the west door sits back from the casing.
    facade.box(-283.615, -1015, z + 3.466, 0.091, 2.97, 0.424, glass)
    for floor in range(5):
        for y in (-1022, -1018.7, -1015.4, -1012.1, -1008.8, -1005.5):
            facade.box(-281.62, y, z + 5.6 + floor * 3.35, 0.12, 1.9, 1.7, glass)
    # Street view 5 looks east at the west entrance and stacked open galleries.
    # The 2019 corner views and the university photograph show the galleries
    # returning round the south-west corner over the first south bay, so the
    # slabs run to y=-1026.40 and a 1.43 m deep return reaches x=-276.20.
    for floor in range(5):
        level = z + 4.13 + floor * 3.35
        body.box(-282.23, -1017.225, level, 1.5, 18.35, 0.22, white)
        body.box(-278.84, -1025.685, level, 5.28, 1.43, 0.22, white)
        corners = [
            (-281.525, -1008.16),
            (-282.9, -1008.16),
            (-282.9, -1026.33),
            (GALLERY_END, -1026.33),
            (GALLERY_END, -1024.98),
        ]
        for a, b in zip(corners, corners[1:]):
            balustrade(
                facade, a, b, level, C['metal' if detail else 'libraryMullion'], detail
            )
    # Street view 5271949B looks north at the south elevation and shows the
    # same cantilevered slabs continuing east across the window band to the
    # name pier, without the west galleries' parapets. The lowest level is the
    # entrance canopy, so only the four upper slabs are added here.
    for floor in range(1, 5):
        body.box(-271.43, -1025.685, z + 4.13 + floor * 3.35, 9.54, 1.43, 0.22, white)
    m.add_part('01_主体轮廓', body)
    m.add_part('02_屋面', roof)
    m.add_part('机械学院窗格与入口', facade)
    return m
