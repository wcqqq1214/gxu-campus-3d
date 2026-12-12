"""Chemistry main building. Gallery 23 and panoramas on both sides of the court."""

from math import pi

from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from college_details import flight
from geometry import Mesh, tile_material
from humanities_facades import finish
from south_gate import inscription

BUILDING_ID = 'way/759090371'


def finishes(colors, detail):
    C = dict(
        colors,
        tile=colors['tenWall'],
        base=colors['huicuiWall'],
        sash=colors['glass'],
        pier=colors['stone'],
    )
    if detail:
        tile_material(
            colors, 'chemTile', 'library-east-blush.png', (0.55, 0.374, 0.318), 0.78
        )
        tile_material(
            colors,
            'chemAshlar',
            'materials-retaining-stone.jpg',
            (0.34, 0.30, 0.25),
            0.92,
        )
        C['tile'] = colors['chemTile']
        C['base'] = colors['chemAshlar']
        C['sash'] = finish(colors, 'chemLabGlass', (0.109, 0.132, 0.143), 0.26, 0.23)
        C['pier'] = finish(colors, 'chemPorchStone', (0.49, 0.343, 0.227), 0.78)
    return C


def light(
    mesh, x, y, h, w, height, normal, C, detail, *, panes=2, bars=False, glass=None
):
    """Single-sided lights on solid walls. Sills are solid to catch the reveals."""
    nx, ny = normal

    def plate(u, v, d, width, ht, mat):
        corners = [
            (
                x + nx * d - ny * (u + i * width),
                y + ny * d + nx * (u + i * width),
                h + v + j * ht,
            )
            for i, j in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))
        ]
        mesh.face(corners, mat)
        return corners

    front = plate(0, 0, 0.085, w, height, C['sash'] if glass is None else glass)
    if not detail:
        return
    # Close the gap between each frame and the slightly skewed surveyed wall.
    back = [(u - nx * 0.24, v - ny * 0.24, up) for u, v, up in front]
    for i in range(4):
        j = (i + 1) % 4
        mesh.face([front[i], back[i], back[j], front[j]], C['huicuiFrame'])
    for i in range(panes + 1):
        plate(w * (i / panes - 0.5), 0, 0.116, 0.052, height, C['metal'])
    if height > 1:
        plate(0, height * 0.23, 0.138, w, 0.062, C['metal'])
        mesh.box(
            x + nx * 0.113,
            y + ny * 0.113,
            h - height / 2 - 0.04,
            w + 0.12 if ny else 0.29,
            0.29 if ny else w + 0.12,
            0.08,
            C['gateJoint'],
        )
    if bars:
        n = round(w / 0.17)
        for i in range(1, n):
            plate(w * (i / n - 0.5), 0, 0.163, 0.028, height, C['huicuiFrame'])


def condenser(m, x, y, h, normal, C):
    m.box(x, y + normal * 0.23, h, 0.86, 0.46, 0.57, C['gateStone'])
    m.box(x, y + normal * 0.23, h - 0.33, 0.94, 0.58, 0.08, C['huicuiFrame'])
    for i in range(5):
        height = h + 0.078 * (i - 2)
        m.face(
            [
                (x - 0.10 + normal * u, y + normal * 0.48, height + v)
                for u, v in (
                    (0.26, -0.017),
                    (-0.26, -0.017),
                    (-0.26, 0.017),
                    (0.26, 0.017),
                )
            ],
            C['huicuiFrame'],
        )


def main_shell(b, z, C):
    # On the 2004 extension plan the westernmost strip belongs to the
    # six-storey annex. End the earlier building at its shared wall.
    ring = b['polygons'][0][0]
    shoulder = ring[11]
    if abs(shoulder[0] + 601.27) > 0.6 or abs(shoulder[1] + 1020.14) > 0.6:
        raise ValueError('Recheck chemistry annex against the west courtyard return')
    outline = [*ring[:8], (shoulder[0], ring[8][1]), *ring[11:-1]]
    outline.reverse()  # Mesh.extrude expects an anticlockwise outer wall.
    triangles = tessellate_polygon([[Vector((x, y, 0)) for x, y in outline]])
    body = Mesh()
    body.extrude(
        [[outline + [outline[0]]]],
        [[index for tri in triangles for index in tri]],
        z - 0.5,
        17.8,
        C['tile'],
        C['paleRoof'],
    )
    return body


def west_annex(z, C, detail):
    """Building 1 annex, sheets 建施01/02 plus the north and south street ends."""
    part = Mesh()
    west, east = -611.64, -601.27
    south, north = -1039.02, -1011.62
    corridor = west + 1.50
    cx, cy = (corridor + east) / 2, (north + south) / 2
    datum = z + 0.32
    # Section 1-1: six staggered floors, roof at +18.90, old building at +18.80.
    part.box(cx, cy, datum + 9.2, east - corridor, north - south, 19.4, C['tile'])
    part.box(
        (east + west) / 2,
        cy,
        datum + 18.97,
        east - west + 0.80,
        north - south + 0.80,
        0.22,
        C['gateTrim'],
    )
    for base, top in zip((0, 3, 6.1, 9.2, 12.4, 15.6), (3, 6.1, 9.2, 12.4, 15.6, 18.9)):
        h = datum + base
        storey = top - base
        part.box(west + 0.75, cy, h + 0.06, 1.50, north - south, 0.14, C['gateStone'])
        # Corridor openings are backed by the doors and small lights in 建施02.
        for y in (-1036.3, -1030.7, -1024.8, -1015.2):
            light(
                part,
                corridor,
                y,
                h + 1.14,
                1.62,
                2.22,
                (-1, 0),
                C,
                detail,
                glass=C['tenGlass'],
            )
        for y in (-1034.3, -1032.4, -1028.4, -1026.7, -1022.6, -1017.3):
            light(part, corridor, y, h + 1.84, 0.84, 0.61, (-1, 0), C, detail)
        if base:
            part.box(west + 0.10, cy, h + 0.55, 0.20, north - south, 0.90, C['tile'])
        for y in (south + 0.16, north - 0.16):
            part.box(west + 0.80, y, h + storey / 2, 1.60, 0.32, storey, C['tile'])
        # 建施02 splits the broad south light on the second storey only.
        for y, ny in ((north, 1), (south, -1)):
            face = y + ny * 0.14
            part.box(
                (west + east) / 2,
                y,
                h + storey / 2,
                east - west,
                0.24,
                storey,
                C['tile'],
            )
            if not base:
                part.box(
                    (west + east) / 2,
                    face,
                    z + 1.35,
                    east - west,
                    0.12,
                    2.70,
                    C['base'],
                )
            openings = (
                ((cx - 1.23, 2.34, 2), (cx + 1.70, 1.40, 2))
                if ny < 0 and base == 3
                else ((cx, 4.8, 4),)
            )
            for x, w, n in openings:
                light(
                    part,
                    x,
                    face,
                    h + 1.62,
                    w,
                    1.55,
                    (0, ny),
                    C,
                    detail,
                    panes=n,
                    bars=base <= 3,
                )
            light(
                part,
                west + 0.86,
                face,
                h + 2.02,
                0.74,
                0.82,
                (0, ny),
                C,
                detail,
                bars=base <= 3,
            )
            if ny < 0:
                light(
                    part,
                    east - 0.78,
                    face,
                    h + 1.77,
                    0.76,
                    1.58,
                    (0, ny),
                    C,
                    detail,
                    panes=1,
                )
            if detail and base in (9.2, 12.4):
                condenser(part, cx - 2.05, face, h + 0.49, ny, C)
                if ny > 0:
                    condenser(part, cx + 1.92, face, h + 0.49, ny, C)
        if base:
            light(
                part,
                east,
                north - 3.75,
                h + 1.58,
                5.10,
                1.34,
                (1, 0),
                C,
                detail,
                panes=4,
                bars=base <= 6.1,
            )
    # Single-storey spur in the 202° panorama, continuous rusticated base.
    part.box(east + 4, north - 3.05, datum + 1.33, 8.0, 6.1, 3.18, C['base'])
    part.box(east + 4, north - 3.05, datum + 3.47, 8.0, 6.1, 1.10, C['tile'])
    part.box(east + 4, north - 3.05, datum + 4.05, 8.35, 6.42, 0.21, C['gateTrim'])
    for x in (east + 2.08, east + 5.9):
        light(part, x, north, datum + 2.7, 1.71, 0.82, (0, 1), C, detail, bars=True)
    return part


def stair_cheeks(mesh, x, y, z, width, run, rise, mat):
    # The cheeks rise alongside each flight in gallery 23 and street view 320°.
    for side in (-1, 1):
        cx = x + side * (width / 2 + 0.18)
        outline = [(y - run, z), (y, z), (y, z + rise + 0.53), (y - run, z + 0.53)]
        left = [(cx - 0.18, py, pz) for py, pz in outline]
        right = [(cx + 0.18, py, pz) for py, pz in outline]
        mesh.face(left[::-1], mat)
        mesh.face(right, mat)
        for i, point in enumerate(left):
            j = (i + 1) % len(left)
            mesh.face([point, left[j], right[j], right[i]], mat)


def courtyard(body, f, z, C, detail, old_roof):
    # 1° south court and 154° north walkway. Shallow engaged ribs on
    # the north, deep sun baffles and staggered spandrels facing south.
    for x0, x1, y, ny, count in (
        (-582.28, -525.22, -1032.02, -1, 15),
        (-583.66, -524.69, -1014.40, 1, 15),
        (-601.27, -582.28, -1039.05, -1, 5),
        (-601.27, -583.67, -1020.13, 1, 5),
    ):
        w = (x1 - x0) / count
        mid = (x0 + x1) / 2
        adjacent = count == 5
        rows = (4.92, 9.22, 13.12, 17.02) if adjacent else (4.35, 7.87, 11.39, 14.91)
        top = old_roof if adjacent else 17.30
        body.box(mid, y + ny * 0.09, z + 1.32, x1 - x0, 0.34, 2.64, C['base'])
        body.box(mid, y + ny * 0.17, z + 2.66, x1 - x0, 0.55, 0.15, C['gateJoint'])
        depth = 0.67 if ny < 0 and not adjacent else 0.26
        for j in range(1, count):
            body.box(
                x0 + j * w,
                y + ny * (depth / 2 - 0.045),
                z + (top + 2.69) / 2,
                0.26,
                depth,
                top - 2.69,
                C['tile'],
            )
        for j in range(count):
            x = x0 + (j + 0.5) * w
            light(
                f,
                x,
                y + ny * 0.27,
                z + 1.36,
                w * 0.67,
                1.38,
                (0, ny),
                C,
                detail,
                bars=True,
                glass=C['dark'],
            )
            for level, h in enumerate(rows):
                stair = ny < 0 and not adjacent and j == 0
                width = w * (0.31 if stair else 0.65)
                light(
                    f,
                    x,
                    y + ny * 0.04,
                    z + h,
                    width,
                    2.33 if stair else 1.98,
                    (0, ny),
                    C,
                    detail,
                    panes=1 if stair else 2,
                    bars=level == 0,
                    glass=C['dark'] if (j + 3 * level) % 11 == 2 else C['sash'],
                )
                if ny < 0 and not adjacent and level > 0 and not stair:
                    body.box(x, y - 0.22, z + h - 1.47, w - 0.26, 0.52, 0.85, C['tile'])
            if detail and not adjacent and j in (2, 4, 7, 11, 13):
                condenser(f, x + 0.8, y + ny * 0.04, z + 3.06, ny, C)
        body.box(
            mid,
            y + ny * 0.26,
            z + top + 0.12,
            x1 - x0 + 0.45,
            1.18,
            0.27,
            C['gateTrim'],
        )
        if detail:
            body.box(
                mid,
                y + ny * 0.84,
                z + top + 0.07,
                x1 - x0 + 0.43,
                0.10,
                0.085,
                C['gateJoint'],
            )
            for j in (1, 7, 14) if not adjacent else (1,):
                body.cylinder(
                    x0 + j * w + 0.14,
                    y + ny * (depth - 0.02),
                    z + top / 2,
                    0.069,
                    top,
                    C['gateStone'],
                    8,
                )


def gallery_front(body, f, z, C, detail):
    # The five bays sit between continuous projecting cheeks. The three
    # small lights at the east end are set into a mostly blind tiled wall.
    body.box(-512.15, -1022.31, z + 18.35, 25.25, 25.04, 2.1, C['tile'])
    body.box(-512.15, -1022.31, z + 19.53, 26.42, 26.22, 0.26, C['gateTrim'])
    body.box(-512.27, -1034.96, z + 1.12, 26.35, 0.29, 2.24, C['base'])
    body.box(-512.27, -1035.05, z + 2.25, 26.68, 0.49, 0.14, C['gateJoint'])
    # The ordinary builder carries six rows on the north face, including
    # ground-floor glazing only 7 cm off the wall in the distant mesh.
    body.box(-512.0, -1009.81, z + 1.12, 25.35, 0.18, 2.24, C['base'])
    body.box(-512.0, -1009.65, z + 3.03, 25.6, 0.35, 0.14, C['gateJoint'])
    x = -516.8
    pitch = 3.03
    for j in range(6):
        body.box(
            x + (j - 2.5) * pitch, -1035.28, z + 12.61, 0.36, 1.04, 11.64, C['tile']
        )
    for j in range(-2, 3):
        cx = x + j * pitch
        light(
            f, cx, -1034.94, z + 7.08, 2.09, 0.43, (0, -1), C, detail, glass=C['dark']
        )
        for k in range(3):
            h = z + 8.65 + 3.83 * k
            light(f, cx, -1034.94, h, 2.12, 2.15, (0, -1), C, detail)
            body.box(cx, -1035.17, h + 1.89, pitch - 0.36, 0.83, 1.48, C['tile'])
            if detail and (j, k) in ((-2, 0), (0, 1), (-1, 2)):
                condenser(f, cx - 0.61, -1035.58, h - 1.37, -1, C)
    for k in range(3):
        light(
            f,
            -502.6,
            -1034.92,
            z + 14.18 + k * 1.30,
            0.78,
            0.93,
            (0, -1),
            C,
            detail,
            panes=1,
            glass=C['dark'],
        )
    if detail:
        light(
            f,
            -503.25,
            -1034.90,
            z + 2.76,
            1.02,
            0.48,
            (0, -1),
            C,
            detail,
            bars=True,
            glass=C['dark'],
        )
        # Roof letters are fixed to the coping with steel rails.
        for i in range(6):
            f.box(
                x + (i - 2.5) * 2.05,
                -1035.22,
                z + 20.12,
                0.071,
                0.085,
                1.03,
                C['huicuiFrame'],
            )
        for h in (19.86, 20.46):
            f.box(x, -1035.25, z + h, 11.84, 0.10, 0.058, C['huicuiFrame'])
        f.extend(
            inscription(
                '化 学 化 工 学 院',
                x,
                -1035.32,
                z + 20.52,
                12.2,
                1.60,
                C['gateRed'],
                False,
                flat=True,
                curve_resolution=2,
            )
        )


def east_balconies(body, f, z, C, detail):
    wall = -499.30
    center = -1022.35
    body.box(wall + 0.09, center, z + 1.12, 0.34, 25.36, 2.24, C['base'])
    body.box(wall + 0.18, center, z + 2.25, 0.52, 25.62, 0.14, C['gateJoint'])
    for y in (-1024.3, -1020.5):
        light(
            f,
            wall + 0.26,
            y,
            z + 1.14,
            1.92,
            1.32,
            (1, 0),
            C,
            detail,
            bars=True,
            glass=C['dark'],
        )
    light(f, wall, center, z + 4.17, 6.53, 2.04, (1, 0), C, detail, panes=5, bars=True)
    for k in range(5):
        h = z + 4.15 + k * 3.17
        for y in (-1031.45, -1015.46, -1011.96):
            light(
                f,
                wall,
                y,
                h,
                1.42 if y < -1030 else 2.05,
                1.92,
                (1, 0),
                C,
                detail,
                bars=k == 0,
            )
        if not k:
            continue
        deck = h - 1.54
        body.box(wall + 0.92, center, deck, 2.02, 8.41, 0.22, C['gateStone'])
        body.box(wall + 1.85, center, deck + 0.46, 0.16, 8.41, 0.72, C['tile'])
        for side in (-1, 1):
            y = center + side * 4.12
            body.box(wall + 0.88, y, deck + 0.46, 1.94, 0.17, 0.72, C['tile'])
            light(f, wall, center + side * 2.42, h, 2.31, 2.02, (1, 0), C, detail)
            if detail:
                f.box(wall + 0.9, y, deck + 1.04, 1.90, 0.074, 0.074, C['huicuiFrame'])
        light(f, wall, center, deck + 1.29, 1.6, 2.32, (1, 0), C, detail)
        if detail:
            f.box(wall + 1.85, center, deck + 1.04, 0.078, 8.3, 0.074, C['huicuiFrame'])
            for i in range(-3, 4):
                f.box(
                    wall + 1.85,
                    center + i * 1.37,
                    deck + 0.92,
                    0.058,
                    0.058,
                    0.27,
                    C['huicuiFrame'],
                )
    body.box(wall + 0.98, center, z + 19.26, 2.10, 8.74, 0.19, C['gateTrim'])
    if detail:
        for y in (-1030.26, -1017.55, -1013.82):
            f.cylinder(wall + 0.12, y, z + 10.85, 0.072, 17.14, C['gateStone'], 8)


def porch_guard(mesh, x, y, z, length, angle, C, detail):
    # Pierced returning key pattern visible in the oblique gallery view.
    rail = Mesh()
    rail.box(0, 0, 0.11, length, 0.29, 0.22, C['pier'])
    rail.box(0, 0, 0.96, length, 0.22, 0.105, C['gateStone'])
    count = round(length / 0.87)
    step = length / count
    for i in range(count):
        u = (i + 0.5) * step - length / 2
        rail.box(u - step / 2 + 0.04, 0, 0.562, 0.08, 0.14, 0.69, C['gateStone'])
        if detail:
            rail.box(u, 0, 0.53, step, 0.122, 0.082, C['gateStone'])
            for side in (-1, 1):
                rail.box(
                    u + side * 0.12,
                    0,
                    0.54 + side * 0.105,
                    0.078,
                    0.12,
                    0.24,
                    C['gateStone'],
                )
                rail.box(
                    u + side * 0.22,
                    0,
                    0.54 + side * 0.21,
                    0.26,
                    0.12,
                    0.078,
                    C['gateStone'],
                )
    rail.rotate_z(0, 0, angle)
    rail.v = [(x + u, y + v, z + h) for u, v, h in rail.v]
    mesh.extend(rail)


def porch(body, f, z, C, detail):
    x = -516.8
    # Keep the lower flight registered to the chemistry-apron terrain bed.
    # Near-2/3 show the upper stair passing between two pairs of piers.
    body.box(x, -1042.30, z + 0.525, 15.3, 2.20, 1.05, C['gateStone'])
    flight(body, x, -1043.4, z, 15.3, 6, 0.36, 1.05 / 6, C['gateJoint'])
    stair_cheeks(body, x, -1043.4, z, 15.3, 2.16, 1.05, C['pier'])
    width = 9.54
    body.box(x, -1040.08, z + 0.525, width + 0.72, 2.24, 1.05, C['base'])
    flight(body, x, -1038.96, z + 1.05, width, 7, 0.32, 1.25 / 7, C['gateJoint'])
    stair_cheeks(body, x, -1038.96, z + 1.05, width, 2.24, 1.25, C['pier'])
    body.box(x, -1036.90, z + 1.10, 17.4, 4.12, 2.20, C['base'])
    body.box(x, -1036.91, z + 2.24, 17.56, 4.10, 0.12, C['gateJoint'])
    body.box(x, -1037.04, z + 6.65, 18.4, 4.6, 0.42, C['gateStone'])
    body.box(x, -1037.04, z + 6.89, 18.73, 4.89, 0.11, C['gateTrim'])
    body.box(x, -1038.62, z + 6.34, 16.42, 0.76, 0.28, C['pier'])
    for side in (-1, 1):
        sx = x + side * 7.75
        body.box(sx, -1036.79, z + 6.35, 0.73, 3.86, 0.27, C['pier'])
        for u in (5.52, 7.75):
            px = x + side * u
            body.box(px, -1038.55, z + 4.37, 0.79, 0.80, 4.14, C['pier'])
            body.box(px, -1038.55, z + 6.20, 0.94, 0.94, 0.34, C['pier'])
            body.box(px, -1038.55, z + 6.39, 1.11, 1.08, 0.18, C['gateStone'])
        porch_guard(body, x + side * 6.635, -1038.59, z + 2.3, 1.52, 0, C, detail)
        porch_guard(body, sx, -1036.54, z + 2.3, 3.33, pi / 2, C, detail)
        if detail:
            f.cylinder(
                x + side * 8.4, -1035.20, z + 4.37, 0.095, 4.17, C['gateStone'], 8
            )
    for u in (-3.04, 0, 3.04):
        body.box(x + u, -1035.08, z + 3.91, 2.45, 0.32, 3.22, C['dark'])
        light(f, x + u, -1035.25, z + 3.86, 2.19, 2.99, (0, -1), C, detail)
        if detail:
            f.box(x + u, -1036.46, z + 6.42, 0.73, 0.52, 0.055, C['white'])
            for side in (-1, 1):
                f.box(
                    x + u + side * 0.12,
                    -1035.44,
                    z + 3.46,
                    0.04,
                    0.09,
                    0.58,
                    C['metal'],
                )
    if detail:
        for i in range(6):
            f.box(
                x,
                -1043.4 - (i + 1) * 0.36,
                z + (6 - i) * 1.05 / 6 - 0.034,
                15.3,
                0.055,
                0.062,
                C['gateStone'],
            )
        for i in range(7):
            f.box(
                x,
                -1038.96 - (i + 1) * 0.32,
                z + 1.05 + (7 - i) * 1.25 / 7 - 0.036,
                width,
                0.053,
                0.064,
                C['gateStone'],
            )


def chemical_college(b, z, C, detail):
    C = finishes(C, detail)
    body = main_shell(b, z, C)
    f = Mesh()
    # Section 1-1 places the older adjoining roof at +18.80, only 0.10 m
    # below the new wing. Carry that datum only across its attached block.
    old_roof = 0.32 + 18.80
    for east, south, north in (
        (-582.28, -1039.03, -1031.95),
        (-583.66, -1031.95, -1020.14),
    ):
        cx, cy = (-601.27 + east) / 2, (north + south) / 2
        body.box(
            cx,
            cy,
            z + (17.3 + old_roof) / 2,
            east + 601.27,
            north - south,
            old_roof - 17.3,
            C['tile'],
        )
        body.box(
            cx,
            cy,
            z + old_roof + 0.06,
            east + 601.27,
            north - south,
            0.12,
            C['paleRoof'],
        )
    courtyard(body, f, z, C, detail, old_roof)
    gallery_front(body, f, z, C, detail)
    east_balconies(body, f, z, C, detail)
    porch(body, f, z, C, detail)
    body.add_part('化工学院实景窗列与门厅', f)
    body.add_part('化工一号楼附楼与北侧低翼', west_annex(z, C, detail))
    if detail:
        # Four courses per repeat, aligned at the outdoor datum on all returns.
        for i, (face, mat) in enumerate(zip(body.f, body.m)):
            if mat != C['base']:
                continue
            pts = [body.v[j] for j in face]
            axis = 0 if pts[0][1] == pts[1][1] else 1
            if pts[0][2] != pts[2][2]:
                body.face_uvs[i] = [(p[axis] / 3.96, (p[2] - z) / 1.8) for p in pts]
    return body
