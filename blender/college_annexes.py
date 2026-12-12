"""Street-view detail for laboratory buildings in the engineering precinct."""

from chemical_college import condenser, finishes, light
from college_details import flight, pane, shell
from geometry import Mesh
from teaching_two_three import ramp

LIGHTNING = 'way/759079684'
INORGANIC = 'way/759080586'
ENERGY = 'way/759079682'


def lightning_lab(b, z, C, detail):
    m = shell(b, z, 11.6, C['huicuiWall'], C['paleRoof'])
    f = Mesh()
    for x in (-145.49, -140.23, -134.88):
        for k in range(4):
            if abs(x + 140.23) < 1 and k < 2:
                continue
            h = z + 1.61 + k * 2.73
            pane(f, x, -981.58, h, 2.82, 1.90, (0, 1), C, detail)
            if detail:
                for dx in (-0.9, -0.45, 0.45, 0.9):
                    f.box(x + dx, -981.32, h, 0.047, 0.046, 1.88, C['metal'])
    for px in (-147.92, -142.87, -137.63, -132.1):
        m.box(px, -981.44, z + 5.78, 0.46, 0.43, 11.56, C['wallStone'])
    m.box(-140.22, -981.45, z + 2.76, 4.8, 0.27, 5.48, C['wood'])
    m.box(-140.22, -981.26, z + 2.76, 0.09, 0.10, 5.43, C['metal'])
    m.box(-140.22, -981.24, z + 3.68, 4.70, 0.09, 0.12, C['dark'])
    m.box(-140.22, -980.53, z + 5.68, 5.93, 2.3, 0.34, C['libraryStone'])
    # Metal verticals and a low continuous sill visible on the east/west
    # sides are left to the generic rows where trees hide their exact run.
    m.add_part('防雷实验室北侧工业门与高窗', f)
    return m


_CHEMISTRY_FLOORS = (0.45, 4.45, 8.25, 12.05, 15.85, 19.65)


def _chemistry_porch(f, z, C, detail):
    # Four piers on 3.6 m centres (建施 3). The north panorama shows a
    # central ramp splitting the stairs and two courses of stone facing.
    x, front = -523, -1060.25
    stone = C['pier']
    f.box(x, -1061.65, z + 0.125, 13.2, 2.8, 0.65, stone)
    for side in (-1, 1):
        flight(f, x + side * 3.8, front, z, 5.6, 3, 0.34, 0.15, stone, north=True)
    # The existing drive rises towards the toe, 0.26 m above datum at y=-1058.
    ramp(f, (x, front, z + 0.45), (x, -1057.87, z + 0.26), 2, 0.58, stone)
    for i in range(4):
        f.box(x + (i - 1.5) * 3.6, -1060.86, z + 2.05, 0.68, 0.74, 3.2, stone)
    f.box(x, -1061.64, z + 3.83, 13.2, 3.12, 0.36, C['libraryStone'])
    f.box(x, -1060.22, z + 4.42, 13.2, 0.32, 1.54, stone)
    for side in (-1, 1):
        f.box(x + side * 6.45, -1061.84, z + 4.60, 0.30, 2.92, 1.18, stone)
        light(
            f,
            x + side * 3.6,
            -1062.98,
            z + 2.49,
            2.18,
            2.1,
            (0, 1),
            C,
            detail,
            bars=True,
        )
    light(
        f,
        x,
        -1062.98,
        z + 1.98,
        2.98,
        3.06,
        (0, 1),
        C,
        detail,
        panes=4,
        glass=C['dark'],
    )
    if detail:
        for row in range(2):
            for i in range(14):
                f.box(
                    x + (i - 6.5) * 13.2 / 14,
                    -1060.04,
                    z + 4.035 + row * 0.77,
                    0.917,
                    0.075,
                    0.744,
                    C['stoneWarm'],
                )
        for dx in (-0.12, 0.12):
            f.box(x + dx, -1062.78, z + 1.55, 0.045, 0.13, 0.55, C['gateStone'])
        # Notice board and two small jamb plaques. Lettering is illegible.
        f.box(x + 3.6, -1062.68, z + 1.91, 2.36, 0.11, 0.94, C['stoneCool'])
        f.box(x + 3.6, -1062.61, z + 2.28, 2.29, 0.05, 0.14, C['shadeGlass'])
        for dx in (-1.9, 1.9):
            f.box(x + dx, -1062.83, z + 1.98, 0.44, 0.17, 0.74, C['stoneWarm'])


def _chemistry_front(f, z, C, detail):
    _chemistry_porch(f, z, C, detail)
    tile = C['tile']
    # North wall steps back twice. The central screen begins above level 2.
    wings = (
        (-569.33, -535.17, -1068.23, 9),
        (-535.17, -528.4, -1062.98, 2),
        (-517.6, -507.36, -1062.99, 3),
        (-507.36, -499.04, -1067.19, 2),
    )
    for west, east, y, n in wings:
        width = east - west
        cx = (west + east) / 2
        f.box(cx, y + 0.03, z + 0.35, width, 0.18, 1.52, C['base'])
        for k, floor in enumerate(_CHEMISTRY_FLOORS):
            for j in range(n):
                x = west + (j + 0.5) * width / n
                light(
                    f, x, y, z + floor + 1.98, 2.08, 2.08, (0, 1), C, detail, bars=k < 2
                )
                if detail and (2 * j + 3 * k + n) % 7 in (0, 1, 3):
                    condenser(f, x + 1.14, y, z + floor + 0.69, 1, C)
            if k:
                f.box(
                    cx,
                    y + 0.27,
                    z + floor - 0.18,
                    width,
                    0.77,
                    0.36 if k == 1 else 0.69,
                    tile,
                )
        if detail:
            f.box(west + 0.27, y + 0.08, z + 11.85, 0.11, 0.24, 22.1, C['gateStone'])
    for dx in (-5.4, -1.8, 1.8, 5.4):
        f.box(-523 + dx, -1062.65, z + 6.31, 0.51, 0.89, 3.88, tile)
    for dx in (-3.6, 0, 3.6):
        light(
            f, -523 + dx, -1062.98, z + 6.51, 2.15, 2.16, (0, 1), C, detail, bars=True
        )
    for i in range(7):
        f.box(-528.4 + i * 1.8, -1062.32, z + 15.85, 0.18, 1.56, 15.2, tile)
    for k, floor in enumerate(_CHEMISTRY_FLOORS[2:]):
        h = z + floor
        f.box(-523, -1062.30, h, 10.98, 1.62, 0.19, tile)
        for j in range(6):
            x = -527.5 + 1.8 * j
            light(f, x, -1062.98, h + 2.15, 1.52, 2.37, (0, 1), C, detail)
            f.box(x, -1062.84, h + 0.49, 1.62, 0.36, 0.84, tile)
            if detail and (k, j) in ((0, 1), (0, 2), (0, 5), (2, 0), (3, 4)):
                condenser(f, x, -1062.66, h + 0.49, 1, C)
    f.box(-523, -1062.3, z + 23.53, 10.98, 1.62, 0.22, tile)


def _chemistry_returns(f, z, C, detail):
    # Sheet 7 covers only the five-window infill. Follow the stepped footprint
    # for the adjacent rooms and the recessed stair on sheet 3.
    for k, floor in enumerate(_CHEMISTRY_FLOORS):
        h = z + floor
        for j in range(5):
            light(
                f,
                -542.0 + (j - 2) * 2.92,
                -1085.98,
                h + 2.07,
                1.80,
                2.34,
                (0, -1),
                C,
                detail,
                panes=3,
                bars=k < 2,
            )
        for x0, x1, y, n in (
            (-565.77, -551, -1085.96, 4),
            (-522.62, -502.31, -1084.49, 6),
        ):
            for j in range(n):
                light(
                    f,
                    x0 + (j + 0.5) * (x1 - x0) / n,
                    y,
                    h + 2,
                    2.02,
                    2.07,
                    (0, -1),
                    C,
                    detail,
                    bars=k < 2,
                )
            if k:
                f.box((x0 + x1) / 2, y - 0.21, h - 0.18, x1 - x0, 0.56, 0.41, C['tile'])
        light(f, -526.16, -1079.79, h + 1.78, 3.85, 2.52, (0, -1), C, detail, panes=4)
        light(f, -531.54, -1079.79, h + 2.15, 1.37, 1.78, (0, -1), C, detail)
        # West stair and two narrow end lights. The southeast flank is blind.
        light(f, -569.35, -1081.51, h + 1.53, 2.80, 2.33, (-1, 0), C, detail, panes=3)
        for y in (-1070.45, -1073.86):
            light(f, -569.35, y, h + 2.22, 0.80, 1.70, (-1, 0), C, detail, panes=1)
        for y in (-1068.26, -1071.54, -1073.42):
            light(f, -499.04, y, h + 1.97, 1.15, 1.89, (1, 0), C, detail, bars=k < 2)
        light(
            f,
            -499.04,
            -1069.79,
            h + 1.45,
            1.06,
            2.64,
            (1, 0),
            C,
            detail,
            panes=1,
            glass=C['dark'],
        )
        if k:
            f.box(-498.30, -1071.10, h, 1.71, 7.8, 0.21, C['gateTrim'])
            f.box(-497.55, -1071.10, h + 0.56, 0.21, 7.8, 0.91, C['tile'])
            for y in (-1074.89, -1067.31):
                f.box(-498.40, y, h + 0.56, 1.49, 0.21, 0.91, C['tile'])
    for x, y, w in (
        (-549.49, -1085.97, 32.57),
        (-512.46, -1084.50, 20.30),
        (-527.91, -1079.79, 10.59),
    ):
        f.box(x, y - 0.04, z + 0.35, w, 0.18, 1.52, C['base'])


def inorganic_lab(b, z, C, detail):
    # The construction section gives 0.45 m outside-to-floor difference,
    # 4 m first storey, five at 3.8 m, deck +23.00, parapet +24.40.
    C = finishes(C, detail)
    m = shell(b, z, 23.45, C['tile'], C['paleRoof'])
    import math

    ring = b['polygons'][0][0]
    for a, c in zip(ring, ring[1:]):
        length = math.dist(a, c)
        m.box(
            (a[0] + c[0]) / 2,
            (a[1] + c[1]) / 2,
            z + 24.15,
            length,
            0.22,
            1.4,
            C['tile'],
            math.atan2(c[1] - a[1], c[0] - a[0]),
        )
    # In the mirrored plan, axis 1 is at the east. The lift and fan house
    # straddle the connector between the two roofs, not the whole seventh floor.
    m.box(-527.85, -1072.22, z + 25.18, 10.72, 12.85, 3.46, C['tile'])
    m.box(-527.85, -1072.22, z + 27.02, 11.04, 13.15, 0.24, C['paleRoof'])
    for x, y, w, d in ((-509.8, -1074.2, 7.4, 2.0), (-555.3, -1072.8, 4.8, 2.6)):
        m.box(x, y, z + 24.43, w, d, 1.96, C['libraryStone'])
    for x, y, w in (
        (-514.9, -1074.0, 9.6),
        (-505.8, -1071.7, 7.2),
        (-548.5, -1073.3, 8.5),
        (-548.9, -1076.0, 7.3),
    ):
        m.box(x, y, z + 24.20, w, 0.72, 1.50, C['gateStone'])
    f = Mesh()
    _chemistry_front(f, z, C, detail)
    m.add_part('化工二号楼北门及深窗格', f)
    sides = Mesh()
    _chemistry_returns(sides, z, C, detail)
    m.add_part('化工二号楼南窗与端廊', sides)
    return m


def energy_center(b, z, C, detail):
    """Campus map locates the centre between the language building and mechanical.
    Use the older street views for the two/three-storey height break only."""
    m = Mesh()
    f = Mesh()
    # West gallery block and lower eastern red-tile wing overlap at the party wall.
    m.box(-262.93, -974.65, z + 5.05, 39.1, 13.51, 10.90, C['tenWall'])
    m.box(-224.49, -974.65, z + 3.43, 37.8, 13.51, 7.66, C['pink'])
    m.box(-199.81, -976.63, z + 3.43, 12.86, 9.67, 7.66, C['pink'])
    m.box(-262.93, -974.65, z + 10.60, 39.9, 14.25, 0.28, C['gateTrim'])
    for x, y, w, d in (
        (-224.47, -974.64, 38.3, 14.2),
        (-199.81, -976.64, 13.48, 10.42),
    ):
        m.roof(x, y, z + 7.26, w, d, 1.75, C['red'])
    for k in range(3):
        h = z + 1.76 + 3.47 * k
        m.box(-262.93, -967.01, h - 1.72, 38.8, 2.08, 0.19, C['gateStone'])
        for j in range(7):
            x = -279.8 + 5.64 * j
            m.box(x, -966.35, h, 0.56, 0.64, 3.46, C['red'])
            pane(f, x + 1.95, -967.89, h, 2.6, 1.67, (0, 1), C, detail)
            if k:
                m.box(x + 2.80, -966.36, h - 0.78, 5.5, 0.15, 0.15, C['white'])
                for n in range(9):
                    m.cylinder(
                        x + 0.58 + n * 0.56, -966.36, h - 1.17, 0.10, 0.7, C['white'], 6
                    )
        for j in range(10):
            pane(f, -280.4 + j * 3.84, -981.48, h, 1.80, 1.6, (0, -1), C, detail)
    for j in range(9):
        for k in range(2):
            pane(
                f,
                -241.27 + j * 4.08,
                -967.92,
                z + 1.68 + k * 3.55,
                1.6,
                1.68,
                (0, 1),
                C,
                detail,
            )
    for k in range(2):
        for j in range(12):
            pane(
                f,
                -241.1 + j * 4.02,
                -981.48,
                z + 1.68 + k * 3.55,
                1.65,
                1.68,
                (0, -1),
                C,
                False,
            )
        for y in (-971.6, -975.35, -979.0):
            pane(f, -282.49, y, z + 1.68 + k * 3.55, 1.62, 1.68, (-1, 0), C, False)
    for px in (-202.9, -198.0):
        pane(f, px, -971.78, z + 5.25, 1.28, 1.67, (0, 1), C, detail)
    f.box(-199.9, -971.69, z + 1.52, 1.62, 0.16, 2.93, C['wood'])
    m.box(-199.9, -971.22, z + 3.17, 2.81, 1.24, 0.20, C['libraryStone'])
    m.add_part('红楼外廊与东翼', f)
    return m


FOOD_ANNEX = 'way/759080587'
ELECTRIC_CENTER = 'relation/20510975'
ENVIRONMENT = 'way/759170251'


def _annex_hall(f, z, C, detail):
    # The two open red leaves are visible below the glazed return in the
    # 231 degree view. The reveal depth behind them is estimated.
    y = -1069.75
    f.box(-598.94, y, z - 0.12, 3.56, 5.46, 0.58, C['libraryStone'])
    f.box(-596.91, y, z - 0.07, 0.50, 5.46, 0.32, C['gateStone'])
    light(
        f, -600.47, y, z + 1.72, 3.62, 3.10, (1, 0), C, detail, panes=4, glass=C['dark']
    )
    for side in (-1, 1):
        f.box(-599.58, y + side * 2.02, z + 1.82, 1.79, 0.46, 3.32, C['gateTrim'])
        f.box(
            -599.09,
            y + side * 1.76,
            z + 1.48,
            1.37,
            0.115,
            2.62,
            C['gateRed'],
            -side * 0.18,
        )
        if detail:
            f.box(-598.53, y + side * 1.60, z + 1.39, 0.06, 0.22, 0.37, C['metal'])
            f.box(-598.62, y + side * 2.10, z + 1.94, 0.13, 0.30, 0.43, C['stoneWarm'])
    f.box(-598.54, y, z + 3.45, 1.16, 5.37, 0.24, C['gateTrim'])
    # Spandrels turn the corner and leave the south end of the landing open.
    for k in (1, 2, 3):
        h = z + 3.63 * k
        f.box(-598.54, -1069.35, h + 0.34, 1.16, 6.46, 0.80, C['tile'])
        light(
            f,
            -598.10,
            -1069.35,
            h + 1.99,
            5.78,
            2.50,
            (1, 0),
            C,
            detail,
            panes=4,
            glass=C['tenGlass'],
        )
        for side in (-1, 1):
            light(
                f,
                -598.49,
                -1069.35 + side * 2.77,
                h + 1.99,
                0.78,
                2.50,
                (0, side),
                C,
                detail,
                panes=1,
                glass=C['tenGlass'],
            )
            f.box(
                -598.04, -1069.35 + side * 2.87, h + 1.99, 0.18, 0.18, 2.50, C['metal']
            )
        if k == 3:
            f.box(-598.48, -1069.35, h + 3.53, 1.33, 6.59, 0.58, C['tile'])
        else:
            f.box(-598.48, -1069.35, h + 3.405, 1.33, 6.59, 0.33, C['tile'])
        if k > 1:
            light(
                f, -598.87, -1074.58, h + 1.64, 4.22, 2.15, (1, 0), C, detail, panes=4
            )


def food_annex(b, z, C, detail):
    """Former inorganic building. The entrance faces the lane to the east."""
    C = finishes(C, detail)
    m = Mesh()
    f = Mesh()
    tile = C['tile']

    # Stop the ground storey short at the east entrance. Keep the tall
    # return separate from the two-storey tip, including their roof slabs.
    def block(west, east, south, north, lo, hi, mat):
        m.box(
            (west + east) / 2,
            (south + north) / 2,
            z + (lo + hi) / 2,
            east - west,
            north - south,
            hi - lo,
            mat,
        )

    block(-652.52, -632.79, -1081.56, -1065.15, -0.5, 14.8, tile)
    block(-632.79, -600.47, -1083.68, -1065.18, -0.5, 14.8, tile)
    for south, north, lo in (
        (-1083.68, -1072.40, -0.5),
        (-1072.40, -1067.10, 3.35),
        (-1067.10, -1065.18, -0.5),
    ):
        block(-600.47, -598.87, south, north, lo, 14.8, tile)
    block(-652.96, -632.79, -1081.97, -1064.65, 14.8, 15.04, C['gateStone'])
    block(-632.79, -598.40, -1084.11, -1064.65, 14.8, 15.04, C['gateStone'])
    block(-598.87, -593.19, -1083.69, -1076.78, -0.5, 13.62, tile)
    block(-598.87, -593.06, -1083.82, -1076.61, 13.62, 13.84, C['libraryStone'])
    block(-593.19, -590.18, -1083.69, -1076.78, -0.5, 7.2, tile)
    block(-593.19, -589.98, -1083.89, -1076.58, 7.2, 7.44, C['gateStone'])
    _annex_hall(f, z, C, detail)
    m.add_part('轻工副楼东门厅与转角窗', f)
    f = Mesh()
    # Vertical piers, barred lower windows and a continuous stone foot in
    # the northern views. Rear and west bay counts follow the footprint.
    for j in range(15):
        x = -652.24 + j * 53.1 / 14
        f.box(x, -1065.05, z + 7.84, 0.48, 0.47, 13.92, tile)
        if detail and j in (1, 6, 9, 14):
            f.box(x - 0.26, -1064.91, z + 7.72, 0.11, 0.14, 14.16, C['gateStone'])
    for west, east, y, ny, n in (
        (-652.52, -598.87, -1065.15, 1, 14),
        (-652.52, -632.79, -1081.56, -1, 5),
        (-632.79, -598.87, -1083.68, -1, 9),
    ):
        f.box(
            (west + east) / 2,
            y + 0.05 * ny,
            z + 0.24,
            east - west,
            0.21,
            1.36,
            C['base'],
        )
        for k in range(4):
            h = z + 1.95 + k * 3.63
            for j in range(n):
                x = west + (j + 0.5) * (east - west) / n
                light(
                    f,
                    x,
                    y,
                    h,
                    2.09 if ny > 0 else 2.43,
                    1.93,
                    (0, ny),
                    C,
                    detail,
                    bars=k < 2,
                )
                if detail and k and (j + 3 * k) % 5 in (0, 2):
                    condenser(f, x + 0.76, y, h - 1.36, ny, C)
            if ny < 0 and k:
                f.box(
                    (west + east) / 2,
                    y - 0.14,
                    h - 1.76,
                    east - west,
                    0.44,
                    0.19,
                    C['gateStone'],
                )
    for k in range(4):
        h = z + 1.97 + k * 3.63
        for y in (-1078.62, -1075.1, -1067.78):
            light(f, -652.52, y, h, 1.72, 1.86, (-1, 0), C, detail, bars=k < 2)
        light(f, -652.52, -1071.41, h + 0.37, 0.85, 1.19, (-1, 0), C, detail, panes=1)
    # Joint triangulated at (-593.16,-1078.23) in low-0 and low-1.
    for height in (9.13, 12.23):
        light(f, -593.19, -1077.53, z + height, 1.44, 2.17, (1, 0), C, detail, panes=2)
        light(f, -596.03, -1083.69, z + height, 4.35, 2.17, (0, -1), C, detail, panes=4)
    for x in (-597.1, -594.39):
        for k in range(2):
            light(
                f,
                x,
                -1076.78,
                z + 1.83 + k * 3.52,
                2.13,
                1.72,
                (0, 1),
                C,
                detail,
                bars=k == 0,
            )
    for k in range(2):
        light(
            f,
            -596.14,
            -1083.69,
            z + 1.83 + k * 3.52,
            3.94,
            1.73,
            (0, -1),
            C,
            detail,
            panes=4,
            bars=k == 0,
        )
    f.box(-596.03, -1076.74, z + 0.27, 5.68, 0.22, 1.23, C['base'])
    light(f, -590.18, -1081.03, z + 1.48, 4.94, 2.57, (1, 0), C, detail, panes=5)
    light(f, -591.66, -1076.78, z + 1.48, 2.91, 2.57, (0, 1), C, detail, panes=3)
    f.box(-590.06, -1081.03, z + 2.88, 0.54, 5.15, 0.18, C['libraryStone'])
    f.box(-591.64, -1076.69, z + 2.88, 3.12, 0.46, 0.18, C['libraryStone'])
    light(f, -590.18, -1077.47, z + 4.83, 0.67, 1.24, (1, 0), C, detail, panes=1)
    m.add_part('原无机楼窗列与东南低翼', f)
    return m


def electric_center(b, z, C, detail):
    """Rounded west head of the eastern experimental centre; the court stays open."""
    import math

    m = shell(b, z, 21.20, C['tenWall'], C['paleRoof'])
    f = Mesh()
    ring = b['polygons'][0][0]
    for i, (a, c) in enumerate(zip(ring, ring[1:])):
        if i not in (*range(0, 11), 16, 17):
            continue
        dx, dy = c[0] - a[0], c[1] - a[1]
        length = math.hypot(dx, dy)
        nx, ny = -dy / length, dx / length
        x, y = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
        angle = math.atan2(dy, dx)
        if i in (7, 8, 9, 10):
            for k in range(6):
                for j in range(3):
                    t = (j + 0.5) / 3
                    pane(
                        f,
                        a[0] + t * dx,
                        a[1] + t * dy,
                        z + 1.84 + k * 3.43,
                        1.64,
                        1.36,
                        (nx, ny),
                        C,
                        detail,
                    )
            continue
        # Continuous greenish glazing and white slab edges along the mapped arc.
        for k in range(1, 6):
            h = z + 1.87 + k * 3.42
            f.box(
                x + nx * 0.10,
                y + ny * 0.10,
                h,
                length + 0.03,
                0.22,
                2.82,
                C['residenceGlass'],
                angle,
            )
            m.box(
                x + nx * 0.26,
                y + ny * 0.26,
                h - 1.48,
                length + 0.35,
                0.64,
                0.39,
                C['gateTrim'],
                angle,
            )
            if detail:
                for t in (0.25, 0.75):
                    f.box(
                        a[0] + dx * t + nx * 0.25,
                        a[1] + dy * t + ny * 0.25,
                        h,
                        0.065,
                        0.06,
                        2.82,
                        C['metal'],
                        angle,
                    )
        m.box(
            x + nx * 0.18,
            y + ny * 0.18,
            z + 21.28,
            length + 0.28,
            0.48,
            0.23,
            C['gateTrim'],
            angle,
        )
    # The 108° and 82° close views show the lowest curved window bank behind
    # vertical blinds and a two-level open metal frame over the northern lane.
    for i in (0, 1, 2, 3, 4, 5, 6, 16, 17):
        a, c = ring[i], ring[i + 1]
        dx, dy = c[0] - a[0], c[1] - a[1]
        length = math.hypot(dx, dy)
        nx, ny = -dy / length, dx / length
        angle = math.atan2(dy, dx)
        x, y = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
        m.box(
            x + nx * 0.14,
            y + ny * 0.14,
            z + 2.0,
            length,
            0.31,
            2.9,
            C['huicuiWall'],
            angle,
        )
        if detail:
            for j in range(max(2, round(length / 0.26))):
                t = (j + 0.5) / max(2, round(length / 0.26))
                f.box(
                    a[0] + dx * t + nx * 0.32,
                    a[1] + dy * t + ny * 0.32,
                    z + 2.0,
                    0.048,
                    0.07,
                    2.9,
                    C['gateJoint'],
                    angle,
                )
    # Street geometry locates the frame just north of the junction between
    # the curved end and straight flank. Post spacing and overhang are estimates.
    front_posts = [(626.6, -621.1), (624.8, -614.1), (637.4, -610.4)]
    for x, y in front_posts:
        m.cylinder(x, y, z + 4.75, 0.28, 9.50, C['courtMetal'], 16)

    def beam(a, c, h):
        dx, dy = c[0] - a[0], c[1] - a[1]
        m.box(
            (a[0] + c[0]) / 2,
            (a[1] + c[1]) / 2,
            z + h,
            math.hypot(dx, dy),
            0.38,
            0.52,
            C['courtMetal'],
            math.atan2(dy, dx),
        )

    for h in (3.83, 7.28):
        beam(front_posts[0], front_posts[1], h)
        beam(front_posts[1], front_posts[2], h)
        beam(front_posts[2], (640.7, -617.8), h)
    beam(front_posts[1], (639.2, -618.6), 7.28)
    m.add_part('新东园实验中心弧形层带', f)
    return m


def environment_center(b, z, C, detail):
    """Long lab aligned to the rotated street grid; two independently located doors."""
    import math

    m = shell(b, z, 25.1, C['tenWall'], C['paleRoof'])
    f = Mesh()
    r = b['polygons'][0][0]
    a, e = r[3], r[0]
    dx, dy = e[0] - a[0], e[1] - a[1]
    angle = math.atan2(dy, dx)
    length = math.hypot(dx, dy)
    depth = math.dist(r[2], r[3])

    # Build in the local street frame (+Y toward the north frontage).
    def box(s, t, h, w, d, ht, mat):
        f.box(a[0] + s, a[1] + t, z + h, w, d, ht, C[mat])

    for k in range(7):
        h = 1.91 + 3.56 * k
        for j in range(24):
            s = (j + 0.5) * length / 24
            for side in (1, -1):
                t = 0 if side == 1 else -depth
                door = 55 if side == 1 else 54
                if k == 0 and abs(s - door) < 7:
                    continue
                pane(f, a[0] + s, a[1] + t, z + h, 2.82, 1.93, (0, side), C, detail)
        for side in (1, -1):
            box(
                length / 2,
                (0.16 if side == 1 else -depth - 0.16),
                h - 1.24,
                length,
                0.45,
                0.19,
                'libraryStone',
            )
    for j in range(13):
        box(1.5 + j * (length - 3) / 12, 0.22, 14.2, 0.46, 0.66, 21.3, 'libraryStone')
    for side, s, t, width in ((1, 55, 0, 14.2), (-1, 54, -depth, 13.3)):
        box(s, t + side * 1.32, 3.93, width, 3.13, 0.55, 'gateStone')
        box(s, t + side * 1.22, 0.25, width, 2.55, 0.50, 'gateStone')
        for px in (s - width * 0.41, s + width * 0.41):
            box(px, t + side * 2.55, 2.06, 0.68, 0.75, 3.2, 'libraryStone')
        pane(f, a[0] + s, a[1] + t, z + 1.94, 4.1, 2.83, (0, side), C, detail)
        flight(
            f,
            a[0] + s,
            a[1] + t + side * 2.495,
            z,
            width,
            3,
            0.32,
            0.50 / 3,
            C['gateStone'],
            north=side == 1,
        )
    # The north porch has a deep fascia, open upper lights and two plaque
    # piers. Visible rectangles are represented without inventing unit names.
    box(55, 2.70, 4.32, 14.3, 0.53, 1.06, 'libraryStone')
    box(55, 2.70, 5.54, 6.9, 0.51, 0.29, 'gateStone')
    for shift in (-3.28, -1.03, 1.03, 3.28):
        box(55 + shift, 2.70, 5.02, 0.28, 0.46, 0.9, 'gateStone')
    for shift in (-5.73, 5.73):
        box(55 + shift, 2.64, 2.08, 1.60, 0.81, 2.83, 'huicuiFrame')
        for j in range(2):
            for k in range(4):
                box(
                    55 + shift + (j - 0.5) * 0.65,
                    3.065,
                    2.89 - k * 0.38,
                    0.60,
                    0.05,
                    0.30,
                    'timeLetter',
                )
    # The open west-end stair is visible from both the northern and southern lanes.
    for k in range(6):
        for half in (0, 1):
            base = k * 3.56 + half * 1.78
            x = a[0] - 2.5 - half * 1.6
            for j in range(11):
                t = -depth * 0.5 + (j - 5) * 0.32 * (1 if half == 0 else -1)
                f.box(
                    x,
                    a[1] + t,
                    z + base + (j + 1) * 1.78 / 11,
                    1.56,
                    0.34,
                    0.20,
                    C['gateStone'],
                )
            t = -depth * 0.5 + (1.94 if half == 0 else -1.94)
            box(-3.14, t, base + 1.78, 6.55, 1.0, 0.24, 'gateStone')
            box(
                -3.14,
                t + (0.45 if half == 0 else -0.45),
                base + 2.20,
                6.55,
                0.14,
                0.77,
                'tenWall',
            )
    box(55, -depth / 2, 25.86, 10.1, 7.1, 1.52, 'libraryStone')
    box(55, -depth / 2, 26.75, 12.5, 9.4, 0.26, 'gateTrim')
    f.rotate_z(a[0], a[1], angle)
    m.add_part('环境楼双面门廊与西端楼梯', f)
    return m
