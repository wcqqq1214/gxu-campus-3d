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
    """Six floors around the mapped light court. The steel frame faces the lane."""
    import math

    from campus_offices.masonry import Wall

    m = Mesh()
    ring, court = b['polygons'][0]
    flat = ring[:-1] + court[:-1]
    indices = b['roofTriangles'][0]
    roof = Mesh()
    for i in range(0, len(indices), 3):
        roof.face([(*flat[k], z + 21.20) for k in indices[i : i + 3]], C['paleRoof'])
    body, lights, frame = Mesh(), Mesh(), Mesh()
    palette = dict(C, reveal=C['gateRecess'], alloy=C['metal'])

    def wall(mesh, a, c):
        length = math.dist(a, c)
        normal = ((a[1] - c[1]) / length, (c[0] - a[0]) / length)
        return Wall(mesh, c, a, normal, z, palette)

    # Both loops keep the solid on their right. The unobserved windows are
    # supplied by the ordinary builder; only their floor edges are added here.
    for loop in (ring, court):
        for i, (a, c) in enumerate(zip(loop, loop[1:])):
            w = wall(body, a, c)
            L = w.length
            if loop is ring and i not in range(7, 16):
                continue
            if loop is court or i >= 11:
                w.panel(0, L, -0.5, 21.2, 0, 'tenWall')
                if L > 6:
                    for h in (3.52, 14.09):
                        w.box(L / 2, -0.095, h, L - 0.50, 0.25, 0.18, 'gateTrim')
                if loop is ring and i == 14:
                    # Deep bays over the shopfront strip, with the existing lower glazing behind.
                    for j in range(14):
                        w.box(L * j / 13, -0.23, 3.53, 0.34, 0.51, 7.18, 'wallStone')
                    # A dark tiled base, closely spaced green lights and
                    # condensers are visible through the southern street trees.
                    w.box(L / 2, -0.344, 3.35, L - 0.12, 0.69, 0.78, 'fenceIron')
                    for j in range(13):
                        x = L * (j + 0.5) / 13
                        w.panel(x - 1.87, x + 1.87, 4.01, 6.12, -0.357, 'tenGlass')
                        for u in (x - 1.17, x, x + 1.17):
                            w.panel(u - 0.034, u + 0.034, 4.01, 6.12, -0.404, 'tenTrim')
                        w.panel(x - 1.87, x + 1.87, 5.78, 5.87, -0.423, 'tenTrim')
                        if j in (1, 4, 8, 11):
                            w.panel(x - 1.40, x + 1.40, 0.18, 2.90, -0.33, 'dark')
                            w.box(x, -0.37, 1.545, 0.08, 0.13, 2.78, 'metal')
                            w.box(x, -0.63, 0.087, 3.13, 1.32, 0.21, 'gateStone')
                        if j in (2, 3, 6, 7, 8, 11):
                            w.box(x, -0.424, 7.64, 0.91, 0.62, 0.63, 'gateStone')
                            if detail:
                                lights.line(
                                    w.point(x, -0.715, 7.64),
                                    w.point(x, -0.765, 7.64),
                                    0.217,
                                    C['metal'],
                                    10,
                                )
                    w.box(L / 2, -0.77, 3.49, L + 0.25, 1.64, 0.26, 'gateStone')
                    w.box(L / 2, -0.29, 7.09, L + 0.19, 0.72, 0.31, 'gateTrim')
            w.m = roof
            # Alternate cap and return depths where parapets meet.
            w.box(
                L / 2, 0.10, 21.49, L - 0.015, 0.23, 0.59 if i % 2 else 0.635, 'tenTrim'
            )

    # Butt-jointed radial slabs. Interpolate along the surveyed arc rather
    # than extending rectangular floor plates through one another at the seams.
    nodes = [ring[k] for k in (16, 17, 0, 1, 2, 3, 4, 5, 6, 7)]

    def outward(a, c):
        d = math.dist(a, c)
        return ((a[1] - c[1]) / d, (c[0] - a[0]) / d)

    normals = [outward(a, c) for a, c in zip(nodes, nodes[1:])]
    profiles = []
    for i, p in enumerate(nodes):
        left, right = normals[max(0, i - 1)], normals[min(i, len(normals) - 1)]
        scale = 1 + sum(x * y for x, y in zip(left, right))
        profiles.append((p, tuple((x + y) / scale for x, y in zip(left, right))))

    for i, (a, c) in enumerate(zip(nodes, nodes[1:])):

        def pt(t, d, h):
            return tuple(
                sum(
                    weight * (p[j] + d * n[j])
                    for weight, (p, n) in zip((1 - t, t), profiles[i : i + 2])
                )
                for j in (0, 1)
            ) + (z + h,)

        def band(mesh, low, high, d, finish, back=None):
            l, r, u, v = pt(1, d, low), pt(0, d, low), pt(0, d, high), pt(1, d, high)
            mesh.face([l, r, u, v], C[finish])
            if back is None:
                return
            ll, rr, uu, vv = (
                pt(1, back, low),
                pt(0, back, low),
                pt(0, back, high),
                pt(1, back, high),
            )
            mesh.face([ll, rr, r, l], C['gateRecess'])
            mesh.face([v, u, uu, vv], C[finish])
            if mesh is roof:
                mesh.face([rr, ll, vv, uu], C[finish])
            if i == 0:
                mesh.face([r, rr, uu, u], C[finish])
            if i == len(nodes) - 2:
                mesh.face([ll, l, v, vv], C[finish])

        band(body, -0.5, 21.2, 0, 'gateTrim')
        band(body, -0.12, 0.62, 0.19, 'gateStone', -0.015)
        for k in range(6):
            base = 3.46 * k
            sill, head = base + (0.62 if k == 0 else 0.41), base + 3.34
            # Pale closed blinds at grade. More transparent strips behind the
            # first curved landing, with partly drawn curtains higher up.
            band(lights, sill, head, 0.11, 'wallStone' if k == 0 else 'residenceGlass')
            panes = round(math.dist(a, c) / 1.15)
            for j in range(panes):
                l, r = j / panes, (j + 1) / panes
                if k > 1 and (i + j + 2 * k) % 5 != 0:
                    t = l + (r - l) * (0.96 if (i + j) % 3 else 0.66)
                    lights.face(
                        [
                            pt(t, 0.13, sill),
                            pt(l, 0.13, sill),
                            pt(l, 0.13, head),
                            pt(t, 0.13, head),
                        ],
                        C['tenTrim' if j % 2 else 'gateStone'],
                    )
                if detail or k == 1:
                    lights.face(
                        [
                            pt(l + 0.014, 0.153, sill),
                            pt(l, 0.153, sill),
                            pt(l, 0.153, head),
                            pt(l + 0.014, 0.153, head),
                        ],
                        C['courtMetal'],
                    )
                if detail and k == 0:
                    for n in range(1, 6):
                        t = l + (r - l) * n / 6
                        lights.face(
                            [
                                pt(t + 0.011, 0.146, sill),
                                pt(t, 0.143, sill),
                                pt(t, 0.143, head),
                                pt(t + 0.011, 0.146, head),
                            ],
                            C['gateJoint'],
                        )
            if k == 1:
                band(lights, sill + 0.81, sill + 0.88, 0.18, 'tenTrim')
                for j in range(panes * 3):
                    t = (j + 0.5) / (panes * 3)
                    lights.face(
                        [
                            pt(t + 0.012, 0.17, sill),
                            pt(t, 0.17, sill),
                            pt(t, 0.17, sill + 0.81),
                            pt(t + 0.012, 0.17, sill + 0.81),
                        ],
                        C['tenTrim'],
                    )
            band(body, head, base + 3.87, 0.21, 'gateTrim', -0.012)
            band(body, head + 0.04, head + 0.24, 0.58, 'tenTrim', 0.21)
        band(roof, 21.173, 21.78, 0.16, 'tenTrim', -0.16)
        band(roof, 22.30, 22.49, 0.32, 'metal', -0.14)
        roof.box(*pt(0.5, 0.035, 22.03), 0.10, 0.12, 0.59, C['metal'])

    # 128 degree view: two perforated end screens bracket a glazed middle
    # section. The dark opening under its central span is set back from the piers.
    for i in range(7, 11):
        a, c = ring[i : i + 2]
        w = wall(lights, a, c)
        L = w.length
        w.panel(0, L, -0.5, 0, 0, 'tenWall')
        for k in range(6):
            base = k * 3.46
            top = base + 3.46 if k < 5 else 21.2
            holes = []
            if i in (7, 10) and 0 < k < 5:
                # Six columns, three small square lights vertically per storey.
                for j in range(3):
                    lo = base + j * 1.12
                    for col in range(6):
                        x = L * (0.215 + 0.114 * col)
                        holes.append(
                            (x - 0.38, x + 0.38, lo + 0.18, lo + 0.89, 0.16, 'dark', 1)
                        )
                    w.row(lo, top if j == 2 else lo + 1.12, holes, 'tenWall')
                    holes = []
                continue
            if i in (7, 10) and k == 0:
                for t in (0.34, 0.66):
                    x = L * t
                    holes.append((x - 1.17, x + 1.17, 0.31, 3.12, 0.20, 'dark', 2))
                    for j in range(1, 10 if detail else 5):
                        h = 0.31 + 2.81 * j / (10 if detail else 5)
                        w.panel(x - 1.17, x + 1.17, h - 0.03, h + 0.03, 0.054, 'metal')
            else:
                for j in range(3):
                    x = L * (j + 0.5) / 3
                    half = L / 6 - 0.19
                    entry = i == 9 and j == 2 and not k
                    sill = base + (0.10 if entry else 0.58)
                    head = base + (2.18 if k == 4 else 3.04)
                    recess = 2.16 if entry else 0.22
                    holes.append(
                        (
                            x - half,
                            x + half,
                            sill,
                            head,
                            recess,
                            'dark' if entry else 'tenGlass',
                            1,
                        )
                    )
                    for bar in range(1, 6 if detail else 4):
                        u = x - half + 2 * half * bar / (6 if detail else 4)
                        w.panel(
                            u - 0.034, u + 0.034, sill, head, recess - 0.048, 'tenTrim'
                        )
                    w.panel(
                        x - half,
                        x + half,
                        head - 0.73,
                        head - 0.65,
                        recess - 0.075,
                        'gateTrim',
                    )
                    if entry:
                        w.box(x, -0.49, 0.035, half * 2 + 0.41, 1.18, 0.17, 'gateStone')
                        for side in (-1, 1):
                            w.box(
                                x + side * 0.19, 2.02, 1.25, 0.04, 0.12, 0.64, 'metal'
                            )
            w.row(base, top, holes, 'tenWall')
            if i in (8, 9) and k in (1, 2, 3, 4):
                w.box(L / 2, -0.28, base + 0.08, L - 0.04, 0.65, 0.29, 'metal')
        w.m = roof
        w.box(L / 2, 0.07, 22.395, L - 0.025, 0.31, 0.165, 'metal')
        for j in range(4):
            w.box(L * (j + 0.5) / 4, 0.063, 22.03, 0.12, 0.14, 0.60, 'courtMetal')

    # The two tiers turn back onto the drum. Braces lie across the top
    # opening, not in the walking route below it.
    posts = [(626.6, -621.1), (624.8, -614.1), (637.4, -610.4)]
    for x, y in posts:
        frame.cylinder(x, y, z + 4.75, 0.30, 9.5, C['metal'], 12)
        for j, h in enumerate((0.71, 1.02, 1.32)):
            frame.cylinder(
                x, y, z + h, 0.312, 0.105, C['gateRed' if j != 1 else 'wallStone'], 12
            )

    def beam(a, c, h, width=0.4):
        frame.box(
            (a[0] + c[0]) / 2,
            (a[1] + c[1]) / 2,
            z + h,
            math.dist(a, c),
            width,
            0.58 if a == posts[1] else 0.55,
            C['metal'],
            math.atan2(c[1] - a[1], c[0] - a[0]),
        )

    for h in (3.83, 7.28):
        for a, c in zip(posts, posts[1:] + [(640.7, -618.22)]):
            beam(a, c, h)
    beam(posts[1], (639.2, -618.6), 7.25, 0.31)
    beam(posts[2], (628.4, -622.28), 7.20, 0.34)
    # Keep the transverse dividers on the roof north of both court notches.
    for j in range(5):
        x, y = 635.45 + 10.2 * j, -630.4 + 0.212 * j
        roof.box(x, y, z + 21.335, 0.19, 7.08, 0.30, C['tenTrim'], 0.0208)
    for y in (-633.92, -626.85):
        roof.box(655.86, y + 0.42, z + 21.36, 41, 0.19, 0.38, C['gateTrim'], 0.0208)
    m.add_part('外墙、弧形出檐与内院层带', body)
    m.add_part('圆端幕墙、方孔窗及北门廊', lights)
    m.add_part('北巷双层钢架与斜撑', frame)
    m.add_part('天井屋面与架空压顶', roof)
    return m


def environment_center(b, z, C, detail):
    """Gallery 17 and the two lanes show seven storeys under an openwork crown."""
    import math

    r = b['polygons'][0][0]
    a, e = r[3], r[0]
    length, depth = math.dist(a, e), math.dist(r[2], a)
    angle = math.atan2(e[1] - a[1], e[0] - a[0])
    body = Mesh()
    body.add_part('七层主体', shell(b, z, 25.1, C['tenWall'], C['paleRoof']))
    storey = 3.34
    pitch = (length - 1.0) / 16

    def install(name, part):
        part.rotate_z(0, 0, angle)
        part.v = [(x + a[0], y + a[1], h + z) for x, y, h in part.v]
        body.add_part(name, part)

    # In each lane the horizontal coordinate runs west to east. Keep the
    # distinct door stations, including the south entrance's offset from a pier.
    def frontage(side, station):
        wall, porch = Mesh(), Mesh()
        north = side == 1

        def y(out):
            return out if north else -depth - out

        def block(m, x, out, h, w, d, ht, key):
            m.box(x, y(out), h, w, d, ht, C[key])

        def light(m, x, out, h, w, ht, key):
            l, r = x + side * w / 2, x - side * w / 2
            m.face(
                [
                    (l, y(out), h - ht / 2),
                    (r, y(out), h - ht / 2),
                    (r, y(out), h + ht / 2),
                    (l, y(out), h + ht / 2),
                ],
                C[key],
            )

        # Plinth, cantilever over the narrower ground floor and paired roof struts.
        block(wall, length / 2, 0.054, 0.25, length, 0.14, 1.42, 'libraryStone')
        for h in (0.30, 0.64, 0.97):
            light(wall, length / 2, 0.14, h, length, 0.043, 'gateJoint')
        block(wall, length / 2, 0.34, 3.51, length, 0.76, 0.30, 'tenWall')
        block(wall, length / 2, 0.53, 23.29, length, 1.11, 0.27, 'libraryStone')
        for j in range(17):
            x = 0.5 + j * pitch
            block(wall, x, 0.47, 14.07, 0.72, 1.01, 21.48, 'tenWall')
            if detail:
                light(wall, x - 0.25, 1.0, 14.08, 0.085, 21.28, 'gateTrim')
            if j % 2 == 0 and j != 8:
                block(wall, x, 0.12, 1.57, 0.83, 0.30, 3.83, 'libraryStone')
            if j == 16:
                continue
            mid = x + pitch / 2
            for offset in (-0.24, 0.24):
                block(wall, mid + offset, 0.59, 24.09, 0.19, 0.66, 1.40, 'tenWall')
            # A full pair of lights per bay. The two central bays have
            # narrower vertical sections just above the entrance canopies.
            for k in range(7):
                ground = k == 0
                if ground and abs(mid - station) < pitch + 1:
                    continue
                h = 2.03 + k * storey
                width = 2.06 if ground else 2.77
                height = 1.65 if ground else 1.92
                gap = 1.58 if ground else 1.46
                if not ground:
                    block(
                        wall, mid, 0.26, h - 1.06, pitch - 0.68, 0.58, 0.18, 'tenWall'
                    )
                    light(wall, mid, 0.56, h - 1.03, pitch - 0.76, 0.085, 'metal')
                for sign in (-1, 1):
                    sx = mid + sign * gap
                    narrow = j in (7, 8) and sign == (1 if j == 7 else -1)
                    w = 1.43 if narrow else width
                    light(wall, sx, 0.041, h, w + 0.12, height + 0.13, 'gateTrim')
                    light(
                        wall, sx, 0.066, h, w, height, 'tenGlass' if k else 'shadeGlass'
                    )
                    light(wall, sx, 0.092, h, 0.068, height, 'gateTrim')
                    if detail:
                        light(wall, sx, 0.119, h + 0.48, w, 0.055, 'metal')
                        bars = 8 if k < 2 else 4
                        for q in range(1, bars):
                            if 2 * q != bars:
                                light(
                                    wall,
                                    sx + w * (q / bars - 0.5),
                                    0.143,
                                    h,
                                    0.036,
                                    height,
                                    'gateTrim',
                                )
                if (
                    k >= 2
                    and (3 * j + 5 * k + side) % 7 in (0, 1, 2)
                    and j not in (7, 8)
                ):
                    sx = mid + (0.96 if j % 2 else -1.2)
                    block(wall, sx, 0.29, h - 1.46, 0.87, 0.60, 0.59, 'gateTrim')
                    light(wall, sx + 0.10, 0.61, h - 1.46, 0.52, 0.43, 'huicuiFrame')
                    if detail:
                        for dh in (-0.12, 0, 0.12):
                            light(
                                wall,
                                sx + 0.10,
                                0.635,
                                h - 1.46 + dh,
                                0.53,
                                0.036,
                                'metal',
                            )

        block(
            porch, station, 1.32, 3.93, 14.2 if north else 13.3, 3.13, 0.55, 'gateStone'
        )
        block(
            porch, station, 1.24, 0.19, 14.2 if north else 13.3, 2.62, 0.62, 'gateStone'
        )
        for j in range(3):
            top = (3 - j) * 0.50 / 3
            block(
                porch,
                station,
                2.71 + j * 0.32,
                top / 2 - 0.18,
                8.9 if north else 6.8,
                0.32,
                top + 0.36,
                'gateStone',
            )
        # Metal doors, fixed sidelights, frame and high transom behind the piers.
        block(porch, station, 0.19, 1.95, 4.3, 0.42, 2.94, 'libraryStone')
        light(porch, station, 0.426, 1.95, 4.06, 2.79, 'shadeGlass')
        for off in (-1.95, -0.97, 0, 0.97, 1.95):
            light(porch, station + off, 0.456, 1.95, 0.08, 2.8, 'gateTrim')
        light(porch, station, 0.48, 2.56, 4.09, 0.085, 'gateTrim')
        for off in (-0.48, 0.48):
            light(porch, station + off, 0.451, 1.04, 0.87, 0.91, 'metal')
            block(
                porch, station + off * 0.36, 0.50, 1.81, 0.048, 0.14, 0.48, 'gateTrim'
            )
        for off in (-4.16, 4.16):
            light(porch, station + off, 0.05, 2.06, 1.44, 1.68, 'glass')
            for j in range(-3, 4):
                light(
                    porch, station + off + j * 0.19, 0.09, 2.06, 0.045, 1.68, 'gateTrim'
                )
        if north:
            # Three pairs of pendant ribs span the slit above the deep fascia.
            block(porch, station, 2.70, 4.32, 14.3, 0.53, 1.06, 'libraryStone')
            block(porch, station, 2.70, 5.54, 8.95, 1.07, 0.29, 'gateStone')
            for shift in (-3.1, 0, 3.1):
                for d in (-0.23, 0.23):
                    block(
                        porch,
                        station + shift + d,
                        2.97,
                        4.95,
                        0.23,
                        0.34,
                        1.11,
                        'gateTrim',
                    )
            for sign in (-1, 1):
                sx = station + sign * 5.49
                block(porch, sx, 2.26, 2.08, 1.24, 0.83, 3.24, 'gateStone')
                block(porch, sx, 2.32, 2.12, 2.03, 0.86, 2.35, 'huicuiFrame')
                for j in (-1, 0, 1):
                    light(porch, sx + 0.54 * j, 2.78, 2.11, 0.46, 2.03, 'gateTrim')
                for j in range(4):
                    light(
                        porch,
                        sx + sign * 1.43,
                        2.79,
                        2.95 - j * 0.39,
                        0.86,
                        0.31,
                        'timeLetter',
                    )
                block(
                    porch, sx + sign * 1.42, 2.39, 2.24, 0.94, 0.73, 1.99, 'huicuiFrame'
                )
        else:
            for shift in (-5.8, -3.25, 3.25, 5.8):
                block(porch, station + shift, 2.28, 2.07, 0.59, 0.64, 3.22, 'gateStone')
        install('北路挑窗与双肋' if north else '南院窗列与石基', wall)
        install('北门挑檐与双柱' if north else '南门四柱雨篷', porch)

    frontage(1, 55)
    frontage(-1, 54)

    # The eastern reverse view also shows a switchback. Landings run
    # through to the end wall, leaving the existing end-window rows behind.
    def stair(sign):
        m = Mesh()

        def x(u):
            return -u if sign < 0 else length + u

        t = -depth / 2
        # The solid return backs the doors and wraps round the north corner
        # on the east stair. The original opening grid remains on the flanks.
        m.box(x(0.16), t - 2.32, 12.22, 0.43, 3.42, 25.26, C['tenWall'])
        if sign > 0:
            m.box(
                x(0.14),
                t + depth / 4,
                12.21,
                0.49,
                depth / 2 + 0.06,
                25.30,
                C['tenWall'],
            )
        m.box(x(0.17), t, 0.23, 0.54, depth + 0.16, 1.4, C['libraryStone'])
        # Installed terrain rises from +0.15 to +0.94 at the west stair;
        # the east landing meets a much lower shoulder (+0.13 to +0.29).
        landing = 1.035 if sign < 0 else 0.46
        m.box(
            x(2.11),
            t - 2.34,
            (landing - 0.54) / 2,
            4.17,
            1.43,
            landing + 0.08,
            C['libraryStone'],
        )
        for j in range(4 if sign < 0 else 1):
            top = landing - (j + 1) * 0.148
            m.box(
                x(2.61),
                t - 3.2 - j * 0.32,
                (top - 0.2) / 2,
                2.02,
                0.32,
                top + 0.2,
                C['gateStone'],
            )
        for k in range(7):
            base = 0.46 + k * storey if k else landing
            rise = (0.46 + (k + 1) * storey - base) / 2
            m.box(x(2.07), t - 2.33, base - 0.13, 4.24, 1.42, 0.26, C['gateStone'])
            m.box(x(0.44), t - 2.32, base + 1.27, 0.24, 1.36, 2.6, C['libraryStone'])
            m.box(x(0.59), t - 2.31, base + 1.16, 0.10, 1.15, 2.32, C['shadeGlass'])
            if k == 6:
                break
            m.box(
                x(2.09),
                t + 2.33,
                base + rise - 0.13,
                4.20,
                1.42,
                0.26,
                C['gateStone'],
            )
            for half in (0, 1):
                start = base + half * rise
                direction = 1 - 2 * half
                u = 1.83 + half * 1.56

                def point(at, offset, lift):
                    return (
                        x(u + offset),
                        t + direction * (at - 0.5) * 3.24,
                        start + at * rise + lift,
                    )

                # Sloping soffit, solid tiled cheek and contrasting inset stripe.
                m.face(
                    [
                        point(0, -0.76, -0.27),
                        point(1, -0.76, -0.27),
                        point(1, 0.76, -0.27),
                        point(0, 0.76, -0.27),
                    ],
                    C['libraryStone'],
                )
                steps = 10 if detail else 1
                for j in range(steps):
                    lo, hi = j / steps, (j + 1) / steps
                    lift = rise / steps if detail else 0
                    m.face(
                        [
                            point(lo, -0.76, lift),
                            point(lo, 0.76, lift),
                            point(hi, 0.76, 0),
                            point(hi, -0.76, 0),
                        ],
                        C['gateStone'],
                    )
                    if detail:
                        m.face(
                            [
                                point(lo, -0.76, 0),
                                point(lo, 0.76, 0),
                                point(lo, 0.76, lift),
                                point(lo, -0.76, lift),
                            ],
                            C['libraryStone'],
                        )
                for side in (-1, 1):
                    r = side * 0.76
                    for lo, hi, mat in (
                        (-0.27, 0.19, 'tenWall'),
                        (0.19, 0.30, 'metal'),
                        (0.30, 0.58, 'tenWall'),
                        (0.97, 1.04, 'huicuiFrame'),
                    ):
                        m.face(
                            [
                                point(0, r, lo),
                                point(1, r, lo),
                                point(1, r, hi),
                                point(0, r, hi),
                            ],
                            C[mat],
                        )
                    count = 13 if detail else 5
                    for j in range(count):
                        lo = j / count
                        m.face(
                            [
                                point(lo, r, 0.58),
                                point(lo + 0.014, r, 0.58),
                                point(lo + 0.014, r, 0.97),
                                point(lo, r, 0.97),
                            ],
                            C['metal'],
                        )
                end = t + direction * 2.99
                m.box(
                    x(2.57),
                    end,
                    start + rise + 0.28,
                    3.21,
                    0.13,
                    0.63,
                    C['tenWall'],
                )
                m.box(
                    x(2.57),
                    end,
                    start + rise + 0.99,
                    3.22,
                    0.14,
                    0.085,
                    C['metal'],
                )
                h = start + rise
                for j in range(8):
                    px = x(1.08 + j * 0.43)
                    m.face(
                        [
                            (px - 0.025, end, h + 0.57),
                            (px + 0.025, end, h + 0.57),
                            (px + 0.025, end, h + 0.99),
                            (px - 0.025, end, h + 0.99),
                        ],
                        C['metal'],
                    )
                m.box(
                    x(4.15),
                    t + direction * 2.3,
                    h + 0.27,
                    0.10,
                    1.33,
                    0.6,
                    C['tenWall'],
                )
                m.box(
                    x(4.15),
                    t + direction * 2.3,
                    h + 0.995,
                    0.11,
                    1.34,
                    0.07,
                    C['metal'],
                )
                for j in range(4):
                    v = t + direction * (1.72 + j * 0.37)
                    m.face(
                        [
                            (x(4.15), v - 0.025, h + 0.55),
                            (x(4.15), v + 0.025, h + 0.55),
                            (x(4.15), v + 0.025, h + 0.99),
                            (x(4.15), v - 0.025, h + 0.99),
                        ],
                        C['metal'],
                    )
        install('东端回折外梯' if sign > 0 else '西端回折外梯', m)

    stair(-1)
    stair(1)
    crown = Mesh()
    crown.box(
        length / 2, -depth / 2, 24.94, length + 2.2, depth + 3.08, 0.28, C['gateTrim']
    )
    crown.box(55, -depth / 2, 25.86, 8.75, 4.28, 1.52, C['libraryStone'])
    for sign in (-1, 1):
        for j in range(-3, 4):
            crown.box(
                55 + j * 1.76,
                -depth / 2 + sign * 3.77,
                25.84,
                0.36,
                0.42,
                1.63,
                C['tenWall'],
            )
        crown.box(
            55, -depth / 2 + sign * 3.82, 25.31, 10.95, 0.49, 0.23, C['libraryStone']
        )
    crown.box(55, -depth / 2, 26.75, 12.5, 9.4, 0.26, C['gateTrim'])
    install('出挑长檐与柱列顶冠', crown)
    return body
