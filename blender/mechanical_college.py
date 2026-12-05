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
        (-281.52, -261.35, -1024.97, -1003.39, 22.2, west_roof),
        (-261.35, -246.61, -1024.97, -1019.96, 4.06, east_roof),
        (-261.35, -184.07, -1019.96, -1003.43, 18.7, east_roof),
        (-184.07, -150.97, -1019.99, -1008.68, 18.7, east_roof),
    ]:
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
    x_door = -268.35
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
    for x in (-279.1, -276.5, -274.4, -261.8, -259.1, -256.4, -253.7, -251.0):
        pane(facade, x, -1025.0, z + 1.91, 0.98, 2.85, (0, -1), C, detail)
    if detail:
        # The 2023 and 2025 university photographs show navy 3D characters
        # mounted on the wall above the canopy, letter-spaced over 1.8 times
        # the column spacing, with the English line spanning the same width.
        # Sizes are scaled to this model's canopy, so they are photo estimates.
        sign_blue = finish(C, *SIGN_BLUE)
        for i, char in enumerate('机械工程学院'):
            body.extend(
                inscription(
                    char,
                    x_door + (i - 2.5) * 1.69,
                    -1025.30,
                    z + 5.50,
                    1.0,
                    1.0,
                    sign_blue,
                    True,
                    flat=True,
                    curve_resolution=2,
                    stroke_offset=0.03,
                )
            )
        # MaShanZheng is the only bundled CJK face, so the characters are
        # thickened towards the photograph's bold sans-serif weight. The Latin
        # line needs three pieces: GXUShawSign covers every letter but M, and
        # GXUOfficeSouthSign supplies that one. Each piece is placed at its ink
        # centre inside the full string, whose ink spans x 0.0441..20.3908 and
        # y -0.0147..0.9113 in font units.
        shaw = Path(__file__).parent / 'fonts/GXUShawSign.ttf'
        south = Path(__file__).parent / 'fonts/GXUOfficeSouthSign.ttf'
        scale = 10.0 / 20.3466
        for text, font, cx, cy, w, h in [
            ('SCHOOL OF', shaw, 3.02625, 0.38865, 5.9643, 0.8067),
            ('M', south, 6.5757, 0.39435, 0.6980, 0.7887),
            ('ECHANICAL ENGINEERING', shaw, 13.76685, 0.38865, 13.2479, 0.8067),
        ]:
            body.extend(
                inscription(
                    text,
                    x_door + (cx - 10.21745) * scale,
                    -1025.30,
                    z + 4.64 + (cy - 0.4483) * scale,
                    w * scale,
                    h * scale,
                    sign_blue,
                    True,
                    flat=True,
                    curve_resolution=2,
                    font_path=font,
                )
            )
    for x in (x_door - 2.8, x_door + 2.8):
        body.cylinder(x, -1027.18, z + 2.13, 0.36, 3.27, C['libraryStone'], 16)
        body.cylinder(x, -1027.18, z + 0.58, 0.42, 0.14, C['libraryStone'], 16)
    # The university photograph and the 2019 street views show a square-pier
    # colonnade under the south canopy, matching the west frontage's posts.
    for x in (-280.4, -276.9, -273.4, -262.4, -258.9, -255.4, -251.9):
        body.box(x, -1027.3, z + 1.95, 0.4, 0.4, 3.9, white)
    facade.box(-281.63, -1015, z + 1.75, 0.12, 5.0, 3.0, dark)
    for y in (-1022, -1018.5, -1011.5, -1008):
        body.box(-283.3, y, z + 1.95, 0.4, 0.4, 3.9, white)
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
        body.box(-282.93, -1017.225, level + 0.49, 0.14, 18.35, 0.79, wall)
        body.box(-282.23, -1008.16, level + 0.49, 1.45, 0.14, 0.79, wall)
        body.box(-279.59, -1025.685, level, 6.78, 1.43, 0.22, white)
        body.box(-279.59, -1026.33, level + 0.49, 6.78, 0.14, 0.79, wall)
        body.box(-276.27, -1025.685, level + 0.49, 0.14, 1.43, 0.79, wall)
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
