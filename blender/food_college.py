"""Light industry and food engineering. GXU gallery 4, project p.38 and street views."""

from math import pi

from chemical_college import condenser, light
from college_details import ellipse
from geometry import Mesh, tile_material
from humanities_facades import finish
from south_gate import inscription

BUILDING_ID = 'way/759080588'
CENTRE = -1105.0
EAST = (1, 0)
NORTH = (0, 1)
SOUTH = (0, -1)


def finishes(colors, detail):
    C = dict(
        colors,
        tile=colors['tenWall'],
        base=colors['huicuiWall'],
        band=colors['gateJoint'],
        sash=colors['huicuiFrame'],
    )
    if detail:
        tile_material(
            colors, 'foodTile', 'library-east-blush.png', (0.59, 0.39, 0.31), 0.84
        )
        C['tile'] = colors['foodTile']
        C['base'] = finish(colors, 'foodPlinth', (0.305, 0.213, 0.18), 0.88)
        C['band'] = finish(colors, 'foodTaupe', (0.35, 0.299, 0.276), 0.85)
        C['sash'] = finish(colors, 'foodSmoke', (0.093, 0.119, 0.132), 0.28, 0.25)
    return C


def shell(m, z, C):
    # Keep the front of the five-storey wing clear of the recessed east lobby.
    # The grade along the long south wall drops to 0.88 m below datum.
    for left, right, south, north, foot, h in [
        (-659, -607.03, -1123.96, -1101.44, -1.0, 20.6),
        (-607.03, -593.96, -1120.21, -1101.44, -0.55, 17),
        (-593.96, -571.08, -1120.21, -1109.53, -0.5, 17),
        (-593.96, -572.42, -1109.53, -1100.47, -0.5, 19.1),
        (-593.96, -571.94, -1100.47, -1088.47, -0.5, 19.1),
    ]:
        x, y = (left + right) / 2, (south + north) / 2
        w, d = right - left, north - south
        m.box(x, y, z + (foot + 3.66) / 2, w, d, 3.66 - foot, C['base'])
        m.box(x, y, z + (h + 3.66) / 2, w, d, h - 3.66, C['tile'])
        m.box(x, y, z + h + 0.1, w, d, 0.2, C['gateStone'])


def long_wing(m, z, C, detail):
    # 045° shows a striped blind gable behind the shed. The hidden north
    # bays follow the visible south rhythm, with the lower connecting wing.
    for k in range(6):
        h = z + 1.96 + 3.4 * k
        for y, normal in [(-1123.96, SOUTH), (-1101.44, NORTH)]:
            for j in range(13):
                x = -657 + 4 * j
                light(m, x, y, h, 2.18, 1.96, normal, C, detail, panes=3, bars=k < 2)
            m.box(
                -633.015, y + normal[1] * 0.024, h + 1.23, 51.97, 0.066, 0.18, C['band']
            )
        m.box(-659.025, -1112.70, h + 1.23, 0.07, 22.52, 0.18, C['band'])
        m.box(-607.01, -1122.085, h + 1.23, 0.06, 3.75, 0.18, C['band'])
        if k < 5:
            for x in (-604.95, -600.62, -596.29):
                light(
                    m, x, -1101.44, h, 2.18, 1.96, NORTH, C, detail, panes=3, bars=k < 2
                )
        for y in (-1098.9, -1094.96, -1091.02):
            light(
                m,
                -593.96,
                y,
                z + 1.82 + 3.11 * k,
                1.95,
                1.82,
                (-1, 0),
                C,
                detail,
                panes=3,
            )
    if detail:
        for x, k in [
            (-655, 2),
            (-651, 4),
            (-639, 2),
            (-631, 3),
            (-619, 1),
            (-615, 4),
            (-617, 2),
            (-609, 5),
        ]:
            condenser(m, x, -1123.96, z + 0.51 + 3.4 * k, -1, C)
        for x, foot in [
            (-658.65, -0.35),
            (-647, -0.25),
            (-635, -0.64),
            (-623, -0.84),
            (-611, -0.94),
            (-607.36, -0.80),
        ]:
            m.cylinder(
                x,
                -1124.02,
                z + (20.55 + foot) / 2,
                0.067,
                20.55 - foot,
                C['gateTrim'],
                8,
            )
        for x in (-658.6, -607.48):
            m.cylinder(x, -1101.38, z + 10.28, 0.07, 20.56, C['gateTrim'], 8)
        m.cylinder(-659.06, -1123.11, z + 10.15, 0.064, 20.94, C['white'], 8)


def south(m, z, C, detail):
    # 331°: six wide bays, slab eyebrows, a raised comb with narrow lights
    # and a dark stair strip. The enclosures' return depths are estimates.
    m.box(-601.9, -1118.25, z + 18.54, 10.26, 3.92, 3.08, C['tile'])
    for k in range(5):
        h = z + 1.95 + 3.26 * k
        for j in range(6):
            light(
                m,
                -594.73 + j * 4.26,
                -1120.21,
                h,
                2.58,
                1.99,
                SOUTH,
                C,
                detail,
                panes=4,
                bars=k < 2,
            )
        m.box(-583.93, -1120.53, h + 1.29, 25.7, 0.72, 0.34, C['tile'])
        m.box(-583.93, -1120.27, h - 1.03, 25.7, 0.14, 0.17, C['band'])
    for i in range(7):
        x = -606.88 + i * 1.67
        foot = -0.59 + 0.065 * i
        m.box(x, -1120.62, z + (20.84 + foot) / 2, 0.23, 0.91, 20.84 - foot, C['tile'])
        if i == 3:
            m.box(x + 0.835, -1120.68, z + 9.88, 1.42, 0.98, 20.56, C['huicuiFrame'])
        if i < 6:
            for k in range(6):
                light(
                    m,
                    x + 0.835,
                    -1121.17 if i == 3 else -1120.21,
                    z + 1.88 + k * 3.26,
                    1.06 if i == 3 else 0.78,
                    2.86 if i == 3 else 1.89,
                    SOUTH,
                    C,
                    detail,
                    glass=C['residenceGlass'] if i == 3 else C['sash'],
                )
    m.box(-582.8, -1117.12, z + 18.57, 17.6, 4.45, 2.94, C['white'])
    m.box(-582.8, -1117.12, z + 20.13, 18.04, 4.85, 0.2, C['libraryStone'])
    for x in (-588.92, -582.8, -576.68):
        light(m, x, -1119.345, z + 18.59, 2.25, 1.44, SOUTH, C, detail, panes=3)
    if detail:
        for x in (-596.51, -571.35):
            m.cylinder(x, -1120.27, z + 8.49, 0.064, 17.26, C['gateTrim'], 8)
        for i in range(18):
            m.box(
                -596.45 + i * 1.48,
                -1120.19,
                z + 17.52,
                0.045,
                0.045,
                0.92,
                C['huicuiFrame'],
            )
        for h in (17.55, 17.97):
            m.box(-583.87, -1120.19, z + h, 25.21, 0.045, 0.045, C['huicuiFrame'])
        # Fix each unit to a pier between adjacent windows.
        for k, piers in enumerate(((1, 4), (1, 3, 4), (2, 3), (2,), (0,))):
            for j in piers:
                condenser(m, -592.60 + 4.26 * j, -1120.21, z + 2.46 + 3.26 * k, -1, C)


def courtyard(m, z, C, detail):
    # North court at 186°: six punched top windows, four continuous rows,
    # small grille panels on both margins and barred ground-floor lights.
    x, y = -582.95, -1088.47
    for j in range(6):
        dx = (j - 2.5) * 3.55
        light(m, x + dx, y, z + 17.44, 1.94, 2.13, NORTH, C, detail, panes=3)
        light(
            m,
            x + dx,
            y,
            z + 1.96,
            1.85 if j in (1, 2, 3, 4) else 1.06,
            1.95,
            NORTH,
            C,
            detail,
            bars=True,
        )
    for k in range(4):
        h = z + 5.04 + k * 3.10
        light(
            m,
            x,
            y,
            h,
            14.22,
            2.07,
            NORTH,
            C,
            detail,
            panes=20,
            bars=k == 0,
            glass=C['tenGlass'] if k else C['sash'],
        )
        m.box(x, y + 0.11, h - 1.14, 14.35, 0.31, 0.20, C['tile'])
        for side in (-1, 1):
            u = x + side * 9.11
            light(m, u, y, h, 0.86, 0.86, NORTH, C, detail)
            if detail:
                for s in (-1, 1):
                    m.line(
                        (u - 0.42, y + 0.16, h - 0.42 * s),
                        (u + 0.42, y + 0.16, h + 0.42 * s),
                        0.032,
                        C['gateStone'],
                        4,
                    )
    for side in (-1, 1):
        m.box(x + side * 7.34, y + 0.14, z + 9.71, 0.37, 0.37, 12.1, C['tile'])
    m.box(x, y + 0.19, z + 15.78, 22.02, 0.47, 0.28, C['band'])
    if detail:
        for dx, k in [
            (-3.55, 0),
            (3.55, 0),
            (-3.8, 2),
            (-1.8, 2),
            (1.7, 2),
            (4, 3),
            (-0.4, 4),
            (8, 4),
        ]:
            condenser(m, x + dx, y, z + 3.38 + 3.10 * k, 1, C)


def lettering(m, text, x, h, width, height, mat):
    # A flat face keeps the narrow sign strokes clean at building scale.
    letters = inscription(
        text, x, CENTRE, h, width, height, mat, False, flat=True, curve_resolution=2
    )
    letters.rotate_z(x, CENTRE, pi / 2)
    m.extend(letters)


def tower(m, z, C, detail):
    y = CENTRE
    m.box(-571.39, y, z + 10.38, 2.06, 7.54, 12.98, C['tile'])
    for side in (-1, 1):
        m.box(-570.77, y + side * 4.81, z + 10.52, 3.36, 2.14, 13.08, C['band'])
    curtains = ((1, 2, 5), (1, 2, 4, 5, 6), (0, 1, 4, 5), (1, 2, 5))
    for k in range(4):
        h = z + 3.77 + 3.26 * k
        m.box(-570.78, y, h + 0.08, 3.34, 7.54, 0.18, C['gateStone'])
        m.box(-569.23, y, h + 0.68, 0.28, 7.48, 1.30, C['tile'])
        m.box(-569.07, y, h + 0.65, 0.07, 7.48, 0.16, C['band'])
        light(m, -570.36, y, h + 2.03, 7.52, 2.09, EAST, C, False)
        light(m, -571.94, -1093.35, h + 1.60, 1.41, 1.65, EAST, C, detail)
        for x, cy, w in [(-571.08, -1115.54, 9.34), (-571.94, -1093.79, 10.64)]:
            m.box(x + 0.03, cy, h + 0.75, 0.09, w, 0.40 if k == 3 else 0.16, C['band'])
        if detail:
            for j in range(9):
                m.box(
                    -570.22,
                    y + (j - 4) * 0.94,
                    h + 2.17,
                    0.085,
                    0.061,
                    1.88,
                    C['white'],
                )
            m.box(-570.19, y, h + 2.84, 0.09, 7.52, 0.064, C['white'])
            for j in curtains[k]:
                m.box(
                    -570.25,
                    y + (j - 3.5) * 0.94,
                    h + 1.91,
                    0.017,
                    0.81,
                    1.42,
                    C['residenceGlass'] if k == 2 else C['pink'],
                )
            for dy in (-1.91, 1.91):
                m.box(-569.79, y + dy, h + 3.12, 1.38, 0.16, 0.23, C['gateStone'])
    m.box(-571.05, y, z + 18.55, 4.32, 11.82, 3.42, C['tile'])
    m.box(-568.86, y, z + 17.05, 0.10, 11.82, 0.36, C['band'])
    for h, d, w in [(20.29, 4.65, 12.03), (20.62, 5, 12.38)]:
        m.box(-571.05, y, z + h, d, w, 0.25, C['gateStone'])
        m.box(-571.05, y, z + h - 0.14, d - 0.11, w - 0.12, 0.09, C['huicuiFrame'])
    for u in (y - 3.5, y, y + 3.5):
        h = z + 18.55
        m.box(-568.84, u, h, 0.20, 1.76, 1.76, C['band'])
        m.box(-568.72, u, h, 0.12, 1.5, 1.5, C['dark'])
        ellipse(m, -568.63, u, h, 1.26, 1.26, EAST, C['gateTrim'])
        ellipse(m, -568.61, u, h, 1.07, 1.07, EAST, C['huicuiFrame'])
        if detail:
            for s in (-1, 1):
                m.line(
                    (-568.58, u - 0.72, h - s * 0.72),
                    (-568.58, u + 0.72, h + s * 0.72),
                    0.032,
                    C['gateTrim'],
                    4,
                )
            m.box(-568.59, u, h, 0.045, 0.056, 1.47, C['metal'])
    if detail:
        for i in range(9):
            m.box(
                -568.89,
                y + (i - 4) * 1.23,
                z + 21.15,
                0.055,
                0.063,
                0.95,
                C['huicuiFrame'],
            )
        lettering(
            m,
            '轻 工 与 食 品 工 程 学 院',
            -568.83,
            z + 21.38,
            11.15,
            1.02,
            C['gateRed'],
        )


def porch_floor(m, z, stone):
    # Heights above datum fitted to the terrain under the original slab.
    # Keep the threshold level and turn up the paving around the north post.
    xs = (-572.40, -570.25, -568.60, -567.00, -565.77, -564.96)
    rows = [
        [(x, y, z + h) for x, h in zip(xs, heights)]
        for y, heights in [
            (-1112.32, (0.135, 0.135, 0.135, 0.15, 0.18, 0.43)),
            (-1111.00, (0.135, 0.135, 0.135, 0.135, 0.16, 0.28)),
            (-1102.00, (0.135, 0.135, 0.135, 0.135, 0.16, 0.24)),
            (-1100.00, (0.135, 0.135, 0.16, 0.36, 0.43, 0.46)),
            (-1098.90, (0.135, 0.135, 0.34, 0.67, 0.68, 0.70)),
            (-1097.68, (0.135, 0.135, 0.42, 0.71, 0.72, 0.73)),
        ]
    ]
    for south, north in zip(rows, rows[1:]):
        for a, b, c, d in zip(south, south[1:], north[1:], north):
            m.face([a, b, c], stone)
            m.face([a, c, d], stone)
    rim = (
        rows[0]
        + [r[-1] for r in rows[1:]]
        + rows[-1][-2::-1]
        + [r[0] for r in rows[-2::-1]]
    )
    for a, b in zip(rim, rim[1:]):
        lo, hi = (*a[:2], z - 0.115), (*b[:2], z - 0.115)
        m.face([lo, hi, b, a], stone)
        m.face([hi, lo, (-568.68, CENTRE, z - 0.115)], stone)


def porch(m, z, C, detail):
    # 262° and 325° show the open sides between the front posts and the
    # plaque walls. The bilingual fascia sits below the two projecting lips.
    y = CENTRE
    porch_floor(m, z, C['gateStone'])
    for h, depth, width, height, mat in [
        (3.90, 7.44, 15.65, 0.72, 'huicuiWall'),
        (4.32, 7.71, 15.92, 0.16, 'band'),
        (4.51, 7.88, 16.13, 0.24, 'tile'),
        (4.67, 8.05, 16.33, 0.12, 'band'),
    ]:
        m.box(-568.68, y, z + h, depth, width, height, C[mat])
    for side in (-1, 1):
        u = y + side * 4.92
        m.box(-565.94, u, z + 1.83, 0.74, 0.75, 3.50, C['huicuiWall'])
        cap = 0.94 if side > 0 else 0.635
        m.box(-565.94, u, z + (cap + 0.125) / 2, 0.84, 0.83, cap - 0.125, C['gateTrim'])
        m.box(-571.73, u, z + 1.84, 1.45, 1.06, 3.51, C['base'])
        if detail:
            m.cylinder(
                -571.88 if side > 0 else -571.02,
                y + side * 6.04,
                z + 1.84,
                0.075,
                3.68,
                C['gateTrim'],
                8,
            )
            for k in range(3):
                m.box(
                    -570.97,
                    u,
                    z + 1.55 + k * 0.45,
                    0.095,
                    0.73,
                    0.31,
                    C['stoneWarm'] if side < 0 else C['gateStone'],
                )
            m.box(-567.9, y + side * 2.32, z + 3.516, 0.59, 0.59, 0.067, C['white'])
    m.box(-565.54, y + 4.92, z + 2.08, 0.08, 0.48, 2.13, C['base'])
    m.box(-572.32, y, z + 1.82, 0.25, 8.93, 3.44, C['dark'])
    for j in range(6):
        u = y + (j - 2.5) * 1.46
        m.box(-572.15, u, z + 1.41, 0.105, 1.38, 2.40, C['sash'])
        m.box(-572.14, u, z + 3.03, 0.11, 1.38, 0.64, C['huicuiFrame'])
        if detail:
            m.box(
                -572.065,
                u + (-1 if j % 2 else 1) * 0.57,
                z + 1.36,
                0.085,
                0.038,
                0.74,
                C['metal'],
            )
            m.box(-572.07, u, z + 0.32, 0.07, 1.39, 0.19, C['huicuiFrame'])
    m.box(-571.91, -1093.5, z + 1.53, 0.13, 0.65, 0.36, C['dark'])
    if detail:
        for x, cy, w in [(-571.08, -1116.53, 7.36), (-571.94, -1092.76, 8.58)]:
            for k in range(1, 12):
                m.box(x + 0.008, cy, z + 0.30 * k, 0.023, w, 0.018, C['band'])
        for x, cy, h in [(-571.02, -1111.04, 17.08), (-571.88, -1098.96, 19.23)]:
            m.cylinder(x, cy, z + (h + 4.7) / 2, 0.071, h - 4.7, C['gateTrim'], 8)
        lettering(m, '轻工与食品工程学院', -564.927, z + 3.99, 6, 0.39, C['dark'])
        lettering(
            m,
            'SCHOOL OF LIGHT INDUSTRY AND FOOD ENGINEERING',
            -564.927,
            z + 3.68,
            6,
            0.134,
            C['dark'],
        )


def food_college(b, z, C, detail):
    C = finishes(C, detail)
    m = Mesh()
    shell(m, z, C)
    for label, build in [
        ('西翼与长立面', long_wing),
        ('南侧挑檐与楼梯间', south),
        ('北院连续窗与花格', courtyard),
        ('东门凹廊与塔冠', tower),
        ('东门雨篷与门厅', porch),
    ]:
        part = Mesh()
        build(part, z, C, detail)
        m.add_part(label, part)
    return m
