"""Electrical engineering building, south street front and flanking stair galleries."""

import math

from college_details import ellipse, pane, shell
from geometry import Mesh

BUILDING_ID = 'way/759096561'


def electrical_college(b, z, C, detail):
    m = shell(b, z, 33, C['gateTrim'], C['paleRoof'])
    # The retained east shell soffit is above the street by up to a metre.
    # Continue only the exposed three wall segments down to their bedding.
    ring = b['polygons'][0][0]
    ne, se = ring[:2]
    for a, c in (
        (ne, se),
        (se, (-315.0, se[1] + 0.011)),
        ((-315.0, ne[1] + 0.011), ne),
    ):
        m.face(
            [(*a, z - 0.5), (*c, z - 0.5), (*c, z - 2.55), (*a, z - 2.55)],
            C['bridgeConcrete'],
        )
    f = Mesh()
    south_front(f, z, C, detail)
    for x, east in ((-361.4, False), (-314.35, True)):
        entrance(f, x, z, C, detail, east)
    m.add_part('南廊、双门厅与院名', f)
    f = Mesh()
    # Round stair windows face outwards on both end towers.
    for x, nx in ((-307.45, 1), (-368.22, -1)):
        if nx > 0:
            # Two street views show a continuous grey course on the round foot.
            # Keep the original 32-sided perimeter and roof level. The apron
            # meets the visible east side below the old cylinder bottom.
            rings = [
                [
                    (
                        x + 2.46 * math.cos(i * math.tau / 32),
                        -821.94 + 2.46 * math.sin(i * math.tau / 32),
                        h,
                    )
                    for i in range(32)
                ]
                for h in (z - 2.55, z - 1.30, z + 33.26)
            ]
            for low, high, finish in zip(
                rings, rings[1:], ('bridgeConcrete', 'gateTrim')
            ):
                for i in range(32):
                    j = (i + 1) % 32
                    m.face([low[i], low[j], high[j], high[i]], C[finish])
            m.face(rings[-1], C['gateTrim'])
            m.face(rings[0][::-1], C['bridgeConcrete'])
        else:
            m.cylinder(x, -821.94, z + 16.63, 2.46, 33.26, C['gateTrim'], 32)
        # Straight solid return between the rounded nose and the gallery.
        # In the south street photograph the bright uprights run roof to pavement.
        m.box(x - nx * 1.92, -823.1, z + 16.56, 3.82, 2.58, 33.12, C['gateTrim'])
        for k in range(8):
            h = z + 4.56 + k * 3.47
            ellipse(f, x + nx * 2.47, -821.94, h, 1.16, 1.48, (nx, 0), C['metal'])
            ellipse(f, x + nx * 2.50, -821.94, h, 0.93, 1.23, (nx, 0), C['dark'])
            if detail:
                m.box(x + nx * 2.52, -821.94, h, 0.09, 0.07, 1.18, C['metal'])
                m.box(x + nx * 2.52, -821.94, h + 0.25, 0.09, 0.89, 0.055, C['metal'])
    for wall, n in ((-306.42, 1), (-369.32, -1)):
        stair_gallery(f, wall, n, z, C, detail)
    north_wall(f, ne, ring[3], z, C, detail)
    m.add_part('端塔圆窗、外廊与北墙', f)
    f = Mesh()
    # The projecting run spans x = -352.20 to -323.36.
    for x, width in ((-353.625, 2.85), (-321.03, 4.66)):
        m.box(x, -824.93, z + 29.74, width, 1.58, 0.22, C['gateStone'])
        pane(
            f, x, -824.32, z + 31.66, width - 1.03, 1.84, (0, -1), C, detail, C['dark']
        )
    # In the frontal street view the middle seven top bays stand forward
    # of both end bays. Each has a soffit, side cheeks and a solid sill.
    for j in range(3, 10):
        x = -362.5 + j * 4.12
        m.box(x - 1.99, -825.9, z + 31.33, 0.29, 3.24, 3.36, C['gateTrim'])
        m.box(x, -825.9, z + 29.85, 4.12, 3.24, 0.39, C['gateTrim'])
        m.box(x, -827.39, z + 30.42, 4.12, 0.27, 1.18, C['gateTrim'])
        m.box(x, -825.9, z + 33.06, 4.12, 3.24, 0.34, C['gateTrim'])
        if detail:
            for dx in (-0.89, 0.89):
                f.box(x + dx, -827.11, z + 31.96, 0.082, 0.11, 1.78, C['metal'])
        pane(f, x, -826.88, z + 31.96, 3.48, 1.77, (0, -1), C, detail, C['tenGlass'])
    m.box(-323.50, -825.9, z + 31.33, 0.29, 3.24, 3.36, C['gateTrim'])
    m.add_part('顶层挑窗', f)
    return m


# Eleven centres projected from the second storey, one behind the palm.
# Street 1° shows the same twelve columns through the eighth gallery.
AXES = (
    -353.58,
    -350.40,
    -347.27,
    -344.16,
    -341.11,
    -338.11,
    -335.11,
    -332.17,
    -329.25,
    -326.29,
    -323.40,
    -320.60,
)
LEFT, RIGHT = -355.05, -318.70


def south_front(m, z, C, detail):
    mid, span = (LEFT + RIGHT) / 2, RIGHT - LEFT
    ends = [LEFT, *((a + b) / 2 for a, b in zip(AXES, AXES[1:])), RIGHT]
    m.box(mid, -824.32, z + 0.06, span, 0.33, 0.94, C['bridgeConcrete'])
    for level in range(9):
        floor = z + level * 3.3
        if level:
            m.box(mid, -824.93, floor + 0.04, span, 1.58, 0.22, C['gateStone'])
            # Short metal panels between full-depth fins. The street view
            # supersedes the earlier solid parapets in the university photo.
            m.box(mid, -825.66, floor + 1.12, span, 0.11, 0.09, C['dark'])
            m.box(mid, -825.66, floor + 0.24, span, 0.13, 0.19, C['gateTrim'])
            count = 7 if detail else 3
            for j in range(count):
                m.box(
                    mid,
                    -825.66,
                    floor + 0.33 + (j + 0.5) * 0.75 / count,
                    span,
                    0.085,
                    0.065 if detail else 0.13,
                    C['libraryMullion'],
                )
            for x in ends:
                m.box(x, -824.92, floor + 1.65, 0.19, 1.57, 3.3, C['gateTrim'])
        for i, x in enumerate(AXES):
            h = floor + (2.13 if level else 1.88)
            glass = (
                C['residenceGlass']
                if (i, level) in ((1, 2), (5, 1), (6, 1), (10, 1), (11, 1), (2, 5))
                else C['dark']
            )
            pane(m, x, -824.32, h, 1.58, 1.83, (0, -1), C, detail, glass)
            if not detail:
                continue
            if level:
                m.box(x, -825.67, floor + 0.68, 0.063, 0.11, 0.85, C['dark'])
            else:
                for j in range(-5, 6):
                    m.box(x + j * 0.14, -824.60, h, 0.023, 0.04, 1.82, C['metal'])
                for dh in (-0.43, 0.21, 0.59):
                    m.box(x, -824.56, h + dh, 1.58, 0.15, 0.033, C['metal'])
    if detail:
        # Condensers between barred windows and behind the gallery screens.
        positions = (
            (1, 2, 3, 6, 8, 9),
            (2, 4, 6, 9),
            (1, 3, 7, 10),
            (2, 5, 8),
            (4, 9),
            (1, 7),
            (3, 10),
            (5,),
            (8,),
        )
        for level, bays in enumerate(positions):
            for i in bays:
                x = ends[i] + (0.56 if level else 0)
                h = z + 3.3 * level + (0.97 if level else 2.13)
                m.box(x, -824.49, h, 0.84, 0.53, 0.57, C['gateStone'])
                ellipse(
                    m, x - 0.1, -824.77, h, 0.45, 0.45, (0, -1), C['residencePodium']
                )
                for j in (-1, 0, 1):
                    m.box(x - 0.1, -824.78, h + j * 0.11, 0.46, 0.07, 0.024, C['metal'])


def entrance(m, x, z, C, detail, east):
    # The western threshold and two noses belong to electrical_forecourt.
    base = z + (0 if east else 0.29)
    outer = -309.90 if east else -365.85
    inner = RIGHT if east else LEFT
    width = abs(inner - outer)
    canopy = (outer + inner) / 2
    m.box(canopy, -825.43, z + 3.53, width, 2.82, 0.30, C['gateStone'])
    m.box(canopy, -826.78, z + 4.01, width, 0.26, 1.16, C['white'])
    m.box(x, -824.37, z + 1.66, 7.3, 0.37, 3.37, C['libraryMullion'])
    m.box(x, -824.58, base + 1.40, 4.64, 0.30, 2.8, C['wood'])
    m.box(x, -824.75, base + 1.26, 4.08, 0.14, 2.52, C['dark'])
    for side in (-1, 1):
        m.box(x + side * 3.77, -825.03, z + 1.58, 0.38, 1.78, 3.62, C['gateTrim'])
        pane(
            m,
            x + side * 2.94,
            -824.53,
            base + 1.29,
            1.06,
            2.55,
            (0, -1),
            C,
            detail,
            C['glass'],
        )
    # Continuous darker stair fronts above each porch.
    for level in range(1, 10):
        floor = z + 3.3 * level
        m.box(x, -824.44, floor + 0.61, 7.1, 0.58, 1.22, C['bridgeConcrete'])
        glass = C['residenceGlass'] if level == 1 else C['dark']
        pane(m, x, -824.34, floor + 2.12, 6.68, 1.78, (0, -1), C, detail, glass)
        if detail:
            for dx in (-2.2, -1.1, 1.1, 2.2):
                m.box(x + dx, -824.56, floor + 2.12, 0.06, 0.08, 1.76, C['metal'])
    if east:
        m.box(canopy, -826.94, z + 4.02, 8.28, 0.10, 0.91, C['dark'])
        m.box(canopy, -827.01, z + 4.02, 8.07, 0.06, 0.75, C['gateRed'])
    if detail:
        from south_gate import inscription

        for j in range(-2, 3):
            m.box(x + j * 1.01, -824.84, base + 1.26, 0.069, 0.08, 2.52, C['metal'])
            if not east:
                m.box(
                    canopy + j * width / 6,
                    -826.92,
                    z + 4.01,
                    0.028,
                    0.045,
                    1.13,
                    C['gateJoint'],
                )
        m.box(x, -824.85, base + 2.09, 4.08, 0.09, 0.065, C['metal'])
        for dx in (-0.14, 0.14):
            m.box(x + dx, -824.94, base + 1.08, 0.046, 0.17, 0.61, C['white'])
        for dx in (-2.78, 0, 2.78):
            m.box(x + dx, -826.70, z + 5.02, 0.053, 0.06, 1.12, C['metal'])
        m.box(x, -826.76, z + 5.15, 6.13, 0.09, 0.052, C['metal'])
        m.extend(
            inscription(
                '电气工程学院',
                x,
                -826.82,
                z + 5.15,
                6.0,
                0.94,
                C['dark'],
                False,
                flat=True,
                curve_resolution=1,
            )
        )


def stair_gallery(m, wall, n, z, C, detail):
    # Both 281° and 58° show solid grey fronts. Four small openings
    # belong to the inset wall, with a glazed enclosure only at the top.
    def box(offset, y, h, depth, width, height, mat):
        m.box(wall + n * offset, y, z + h, depth, width, height, C[mat])

    # Bring the stair wall past the ordinary side window frames (0.32 m).
    if n > 0:
        box(0.23, -812.38, -1.50, 0.78, 14.20, 2.10, 'bridgeConcrete')
    box(0.18, -812.38, 16.25, 0.60, 14.20, 33.5, 'gateTrim')
    box(0.46, -806.83, 16.27, 0.30, 3.06, 33.54, 'gateTrim')
    for level in range(1, 10):
        floor = level * 3.3
        box(0.95, -813.5, floor - 0.06, 2.04, 10, 0.23, 'gateStone')
        box(1.84, -813.5, floor + 0.55, 0.24, 10, 1.11, 'bridgeConcrete')
        for y in (-818.39, -808.61):
            box(1.08, y, floor + 0.54, 1.40, 0.22, 1.09, 'bridgeConcrete')
        if level == 9:
            box(1.84, -813.5, 31.54, 0.19, 9.97, 1.63, 'residenceGlass')
            for y in (-818.43, -808.57):
                box(1.11, y, 31.54, 1.44, 0.14, 1.63, 'glass')
            for j in range(8):
                box(1.95, -818.4 + j * 1.4, 31.54, 0.11, 0.08, 1.66, 'metal')
            box(1.02, -813.5, 32.87, 2.27, 10.53, 1.05, 'gateTrim')
        else:
            for y, w, h in (
                (-817, 1.76, 2.49),
                (-814.38, 1.02, 1.68),
                (-812.3, 0.96, 0.76),
                (-810.1, 1.1, 1.75),
            ):
                box(0.51, y, floor + 2.51 - h / 2, 0.12, w, h, 'dark')
                if detail:
                    box(0.59, y, floor + 2.51 - h, 0.25, w + 0.15, 0.09, 'gateStone')
                    box(0.59, y, floor + 2.12, 0.07, w, 0.05, 'metal')

    # Historical kiosks show a striped awning to the east, a boxed
    # fascia on the west. Keep only the fixed storefronts and covers.
    box(0.56, -813.5, 1.31, 0.22, 9.8, 2.76, 'dark')
    for j in range(5):
        box(0.71, -817.38 + 1.94 * j, 1.33, 0.13, 1.84, 2.55, 'glass')
    box(0.79, -813.5, 2.21, 0.10, 9.76, 0.09, 'metal')
    for y in (-818.22, -808.78):
        box(1.08, y, 1.37, 1.4, 0.46, 3.55, 'gateStone')
    if n < 0:
        box(1.21, -813.5, 2.79, 1.52, 9.94, 0.71, 'stone')
        box(1.99, -813.5, 2.52, 0.07, 9.92, 0.09, 'gateRed')
    else:
        count = 40 if detail else 1
        for j in range(count):
            a = -818.3 + j * 9.6 / count
            b = a + 9.6 / count
            finish = 'stone' if j % 2 else 'red'
            points = [
                (wall + 0.62, a, z + 2.96),
                (wall + 2.61, a, z + 2.55),
                (wall + 2.61, b, z + 2.55),
                (wall + 0.62, b, z + 2.96),
            ]
            m.face(points, C[finish])
            box(2.61, (a + b) / 2, 2.47, 0.06, b - a, 0.17, finish)


def north_wall(m, ne, nw, z, C, detail):
    # No clear rear photograph. Keep ordinary_building's fifteen axes
    # and follow the surveyed edge for the sill and parapet lines.
    angle = math.atan2(ne[1] - nw[1], ne[0] - nw[0])
    length = math.dist(ne, nw)
    x, y = (ne[0] + nw[0]) / 2, (ne[1] + nw[1]) / 2
    m.box(x, y - 0.11, z + 33.10, length, 0.52, 0.31, C['gateTrim'], angle)
    m.box(x, y, z + 0.03, length, 0.23, 0.84, C['bridgeConcrete'], angle)
    if detail:
        for i in range(15):
            t = (i + 0.5) / 15
            x = nw[0] + (ne[0] - nw[0]) * t
            y = nw[1] + (ne[1] - nw[1]) * t
            for level in range(10):
                h = z + level * 3.3
                m.box(x, y + 0.17, h + 0.86, 2.51, 0.49, 0.15, C['gateStone'], angle)
                m.box(x, y + 0.26, h + 2.31, 2.10, 0.055, 0.055, C['white'], angle)
