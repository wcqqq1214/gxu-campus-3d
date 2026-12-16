"""六教内庭。平面沿楼体实墙和天井环线，分格、廊深、种植为估算。"""

import math

from geometry import Mesh
from sixth_planting import court_beds

# Seven visible risers at the south portico. The surveyed-model tile
# surface at the stair centre is 85 mm above the shell datum. Riser and
# going are estimates from the 2017 oblique photograph, not a site survey.
SOUTH_APRON = 0.085
SOUTH_RISERS = 7
LANDING = SOUTH_APRON + SOUTH_RISERS * 0.15
APRON_LEVELS = {'south': SOUTH_APRON, 'north': 0.345, 'west': 0.35, 'east': 0.059}
SOFFIT = 5.2


def _panel(mesh, x, depth, bottom, width, height, material):
    # Local +Y faces the open space on both the ground shell and upper inner rings.
    left, right = x - width / 2, x + width / 2
    mesh.face(
        [
            (left, depth, bottom),
            (left, depth, bottom + height),
            (right, depth, bottom + height),
            (right, depth, bottom),
        ],
        material,
    )


def _court_wall(wall, length, h, C, detail):
    stone, cream = C['sixthLimestone'], C['gateStone']
    frame, glass = C['sixthBronze'], C['sixthGlazing']
    gallery = length > 14
    bays = round(length / 4)
    span = length / bays
    rise = (h - SOFFIT) / 5
    # Deep walks along the long sides. The narrow returns have flush stair glazing.
    ledge = 1.16 if gallery else 0.24
    for f in range(5):
        base = SOFFIT + rise * f
        if gallery or detail:
            wall.box(0, ledge / 2, base + 0.1, length, ledge + 0.08, 0.32, stone)
        else:
            _panel(wall, 0, 0.08, base, length, 0.29, cream)
        if detail:
            wall.box(0, ledge, base + 0.28, length, 0.14, 0.09, cream)
        for i in range(bays):
            x = (i + 0.5) * span - length / 2
            width = span - 0.76
            sill = base + (0.4 if gallery else 0.82)
            height = base + rise - 0.47 - sill
            if detail:
                _panel(wall, x, 0.034, sill - 0.095, width + 0.2, height + 0.19, frame)
            _panel(wall, x, 0.064, sill, width, height, glass)
            if detail:
                _panel(
                    wall,
                    x,
                    0.078,
                    sill + height - 0.64,
                    width,
                    0.64,
                    C['sixthFanlight'],
                )
                _panel(wall, x, 0.093, sill, 0.082, height, frame)
                _panel(wall, x, 0.095, sill + height - 0.68, width, 0.07, frame)
        if gallery:
            if detail:
                wall.box(0, 1.08, base + 0.59, length, 0.16, 0.57, cream)
                wall.box(0, 1.08, base + 1.32, length, 0.085, 0.085, C['metal'])
                wall.box(0, 1.08, base + 1.09, length, 0.045, 0.045, C['metal'])
                for j in range(1, 2 * bays, 2):
                    wall.box(
                        j * span / 2 - length / 2,
                        1.08,
                        base + 1.08,
                        0.06,
                        0.06,
                        0.48,
                        C['metal'],
                    )
            else:
                _panel(wall, 0, 1.16, base + 0.24, length, 0.65, cream)
    if gallery:
        for i in range(bays + 1):
            x = (i - bays / 2) * span
            wall.box(x, 0.92, (h + SOFFIT) / 2, 0.46, 0.67, h - SOFFIT, stone)
    wall.box(0, ledge / 2, h - 0.08, length, ledge + 0.22, 0.28, cream)
    wall.box(0, 0.11, h + 0.28, length, 0.32, 0.48, stone)
    if detail:
        wall.box(0, 0.11, h + 0.55, length + 0.12, 0.49, 0.11, cream)


def _lobby_wall(wall, length, passage, C, detail):
    granite, stone = C['sixthGranite'], C['sixthLimestone']
    frame, glass = C['sixthBronze'], C['sixthGlazing']
    bays = max(1, round(length / 4))
    span = length / bays
    _panel(wall, 0, 0.02, LANDING, length, SOFFIT - LANDING, stone)
    if not detail:
        _panel(wall, 0, 0.08, LANDING, length, 0.54, granite)
        _panel(wall, 0, 0.08, 4.68, length, 0.52, C['gateStone'])
        for i in range(bays):
            x = (i + 0.5 - bays / 2) * span
            _panel(
                wall, x, 0.16, LANDING + 0.54, span - 0.94, 4.38 - LANDING - 0.54, glass
            )
        return
    wall.box(0, 0.06, LANDING + 0.26, length, 0.15, 0.54, granite)
    wall.box(0, 0.18, 4.96, length, 0.42, 0.52, stone)
    for i in range(bays + 1):
        x = (i - bays / 2) * span
        wall.box(x, 0.16, (LANDING + 4.82) / 2, 0.52, 0.48, 4.88 - LANDING, granite)
        wall.box(x, 0.18, 4.63, 0.62, 0.55, 0.17, C['gateStone'])
        wall.box(x, 0.18, LANDING + 0.17, 0.61, 0.55, 0.4, frame)
        for course in range(1, 5):
            _panel(wall, x, 0.409, 1.1 + course * 0.69, 0.52, 0.016, frame)
    for i in range(bays):
        x = (i + 0.5 - bays / 2) * span
        door = (passage and i in (0, bays - 1)) or (
            not passage and bays > 1 and i == (bays - 1) // 2
        )
        width = span - 1.04
        sill = LANDING if door else LANDING + 0.77
        top = 4.38
        wall.box(
            x, 0.096, (sill + top) / 2, width + 0.19, 0.14, top - sill + 0.15, frame
        )
        _panel(wall, x, 0.18, sill + 0.09, width, top - sill - 0.09, glass)
        _panel(wall, x, 0.192, 3.37, width, top - 3.37, C['sixthFanlight'])
        wall.box(x, 0.2, 3.37, width + 0.08, 0.085, 0.11, frame)
        wall.box(x, 0.2, (sill + top) / 2, 0.085, 0.08, top - sill, frame)
        if door:
            _panel(wall, x, 0.196, LANDING + 1.41, width, 0.085, C['metal'])
            for side in (-1, 1):
                wall.box(
                    x + side * 0.16, 0.25, LANDING + 1.13, 0.048, 0.14, 0.71, C['metal']
                )
            wall.box(x, 0.2, LANDING + 0.18, width, 0.1, 0.28, granite)
        else:
            wall.box(x, 0.18, sill - 0.06, width + 0.29, 0.38, 0.12, C['gateStone'])


def _walls(mesh, e, z, h, C, detail):
    ground, upper = e['parts']
    for high, rings, name in [
        (
            False,
            [p[0] for p in ground['polygons']],
            '四向门厅与院内首层 · 柱廊、门窗和勒脚',
        ),
        (True, upper['polygons'][0][1:], '三庭 · 五层回廊、端窗及女儿墙'),
    ]:
        group = Mesh()
        for ring in rings:
            for a, b in zip(ring, ring[1:]):
                x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                length = math.dist(a, b)
                if length < 1.5 or abs(x) > 56 or abs(y) > 29:
                    continue
                wall = Mesh()
                if high:
                    _court_wall(wall, length, h, C, detail)
                else:
                    _lobby_wall(wall, length, abs(x) > 40 or abs(y) > 14, C, detail)
                wall.rotate_z(0, 0, math.atan2(b[1] - a[1], b[0] - a[0]))
                wall.v = [(x + u, y + v, z + w) for u, v, w in wall.v]
                group.extend(wall)
        mesh.add_part(name, group)


def _floor(mesh, z, C):
    floor = Mesh()

    # Butt-jointed paving, extending under the walls. The cross aisle is open to both portals.
    def pave(x0, x1, y0, y1, dark=False):
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        floor.face(
            [(x, y, z + LANDING) for x, y in pts],
            C['sixthTileblue' if dark else 'sixthTilepale'],
            [(x / 8, y / 8) for x, y in pts],
        )

    pave(-2.76, 2.76, -29.966, 29.966)
    for sign in (-1, 1):
        for left, right, dark in [(2.76, 3.15, True), (3.15, 7.1, False)]:
            pave(*sorted((sign * left, sign * right)), -29.966, 29.966, dark)
        pave(*sorted((sign * 7.1, sign * 10.7)), -8.3, 7.9)
        west, east = (-57.116, -29.9) if sign < 0 else (30.5, 57.116)
        pave(west, east, -2.1, 2.1)
        for side in (-1, 1):
            pave(west, east, *sorted((side * 2.1, side * 2.46)), True)
            pave(west, east, *sorted((side * 2.46, side * 3.55)))
            x0, x1 = (-39.4, east) if sign < 0 else (west, 40)
            pave(x0, x1, *sorted((side * 3.55, side * 8.45)))
    mesh.add_part('三庭与四门通铺 · 双道嵌边', floor)


def _soffits(mesh, z, C, detail):
    ceiling = Mesh()
    for side in (-1, 1):
        for i in range(5):
            offset = 13 + i * 4.18
            ceiling.box(0, side * offset, z + 4.98, 14.1, 0.48, 0.5, C['gateStone'])
            ceiling.box(
                side * (39.48 + i * 4.32), 0, z + 4.98, 0.48, 7.1, 0.5, C['gateStone']
            )
            if detail and i < 4:
                for x in (-2.1, 2.1):
                    ceiling.box(
                        x,
                        side * (offset + 2.09),
                        z + 5.15,
                        0.42,
                        1.39,
                        0.12,
                        C['white'],
                    )
                ceiling.box(
                    side * (41.64 + i * 4.32), 0, z + 5.15, 1.39, 0.42, 0.12, C['white']
                )
        # The first transverse beam carries the neck of the central court.
        for x in (-4.2, 4.2):
            ceiling.box(
                x, side * 21.64, z + 5.01, 0.42, 16.85, 0.42, C['sixthLimestone']
            )
            # The south portal already has its own recessed pair.
            for y in (13.72, 21.36) if side < 0 else (13.72, 21.36, 29.55):
                ceiling.box(x, side * y, z + 2.87, 0.8, 0.82, 4.32, C['sixthGranite'])
                if detail:
                    ceiling.box(x, side * y, z + 4.72, 1.02, 1.04, 0.22, C['gateStone'])
                    ceiling.box(
                        x, side * y, z + 1.01, 0.92, 0.94, 0.56, C['sixthBronze']
                    )
                    for course in range(1, 5):
                        ceiling.box(
                            x,
                            side * y,
                            z + 1.29 + course * 0.68,
                            0.823,
                            0.843,
                            0.018,
                            C['sixthBronze'],
                        )
    mesh.add_part('门厅 · 承梁、柱头及灯槽', ceiling)


def courts(mesh, e, z, h, C, detail):
    _floor(mesh, z, C)
    court_beds(mesh, z + LANDING, C, detail)
    _walls(mesh, e, z, h, C, detail)
    _soffits(mesh, z, C, detail)
