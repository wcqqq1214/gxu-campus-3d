"""Visible north and curved west frontage of the engineering training centre.

Geolocated 2019 street views show a two-storey light facade with a curved
canopy at its north-west corner. Canopy depth and individual bays are estimated.
The ortho imagery adds the roof: a low light-grey metal roof over the workshop
body and a separate flat blue-grey roof over the north-east block.
"""

import math

from building_finishes import rgb
from computing_bays import BayWall
from geometry import Mesh
from humanities_facades import finish

BUILDING_ID = 'way/759079685'
# Ortho imagery (Google z21, AMap z18) shows the workshop roof as a light
# standing-seam surface with east-west ridges and the north-east block as a
# flat blue-grey slab. The ridge line sits at n≈-1052.75 on the Google z21
# brightness profile, not on the footprint's mid-line. Roof colours are the
# measured imagery means; ridge height and the block's rise are estimates.
METAL_ROOF = ('trainingMetalRoof', rgb('#8e9199'), 0.55, 0.15)
FLAT_ROOF = ('trainingFlatRoof', rgb('#62719c'), 0.8)
# The base DEM samples the low south service yard. On the street side the
# kerb is 1.53–1.73 m in scene coordinates. Set the shop floor 0.1 m below
# its nearest approach, leaving the low rear entry and its foundation alone.
# This is a site fit, not a surveyed storey-height measurement.
NORTH_FLOOR = 1.42
EAVE = 6.6
# The pitched roof starts 4 cm above the generic flat roof it replaces, so no
# part of a slope can touch or sink into that surface.
ROOF_EAVE = 6.64
RIDGE = 7.64
RIDGE_Y = -1052.75
BLOCK_TOP = 8.0
BLOCK = (-215.288, -184.378, -1037.469, -1056.505)


def training_roof(z, C, detail):
    """Low double-pitch roof over the workshop body, ridge running east-west."""
    roof = Mesh()
    metal = finish(C, *METAL_ROOF)
    wall = C['white']
    e, r = z + ROOF_EAVE, z + RIDGE
    # The ridge leaves the outline between the two north-west vertices.
    west_a, west_b = (-268.756, -1057.696), (-265.678, -1051.006)
    t = (RIDGE_Y - west_a[1]) / (west_b[1] - west_a[1])
    west_ridge = (west_a[0] + t * (west_b[0] - west_a[0]), RIDGE_Y)
    # Every vertex takes its height from the slope it belongs to, so each slope
    # is a single plane and no triangle of it can come out flat at the eave.
    north_eave, south_eave = -1043.469, -1067.013

    def north(x, y):
        return (x, y, e + (r - e) * (north_eave - y) / (north_eave - RIDGE_Y))

    def south(x, y):
        return (x, y, e + (r - e) * (y - south_eave) / (RIDGE_Y - south_eave))

    roof.face(
        [
            north(-201.86, -1043.50),
            north(-257.327, -1043.469),
            north(-262.754, -1047.666),
            north(-265.678, -1051.006),
            (*west_ridge, r),
            (-201.86, RIDGE_Y, r),
        ],
        metal,
    )
    roof.face(
        [
            (*west_ridge, r),
            south(-268.756, -1057.696),
            south(-268.766, -1066.924),
            south(-201.87, -1067.013),
            (-201.86, RIDGE_Y, r),
        ],
        metal,
    )
    # Gable ends: the diagonal corner segment that carries the ridge, and the
    # east end where the workshop roof meets the taller north-east block.
    roof.face(
        [south(-268.756, -1057.696), (*west_ridge, r), north(-265.678, -1051.006)],
        wall,
    )
    roof.face(
        [north(-201.86, -1043.50), (-201.86, RIDGE_Y, r), south(-201.87, -1067.013)],
        wall,
    )
    # Folded ridge flashing and narrow standing seams terminate at the
    # raised eastern block, leaving its separate flat roof uninterrupted.
    x0 = west_ridge[0] + 0.18
    x1 = BLOCK[0]
    roof.box((x0 + x1) / 2, RIDGE_Y, r + 0.02, x1 - x0, 0.38, 0.12, C['metal'])
    if detail:
        for i in range(52):
            x = -266.1 + i * 1.23
            # Meet the diagonal parapet before reaching the north eave.
            north_limit = north_eave
            for a, b in (
                (west_a, west_b),
                (west_b, (-262.754, -1047.666)),
                ((-262.754, -1047.666), (-257.327, north_eave)),
            ):
                if a[0] <= x < b[0]:
                    north_limit = a[1] + (x - a[0]) * (b[1] - a[1]) / (b[0] - a[0])
            spans = [(south, south_eave + 0.22, RIDGE_Y if x < x1 else BLOCK[3] - 0.18)]
            if x < x1:
                spans.append((north, RIDGE_Y, north_limit - 0.22))
            for slope, lo, hi in spans:
                roof.face(
                    [
                        (u, v, slope(u, v)[2] + 0.036)
                        for u, v in (
                            (x - 0.036, lo),
                            (x + 0.036, lo),
                            (x + 0.036, hi),
                            (x - 0.036, hi),
                        )
                    ],
                    C['huicuiFrame'],
                )
    return roof


def training_block(z, C):
    """Flat-roofed north-east block rising clear of the workshop ridge."""
    block = Mesh()
    flat = finish(C, *FLAT_ROOF)
    wall = C['white']
    x0, x1, y0, y1 = BLOCK
    y0, y1 = min(y0, y1), max(y0, y1)
    h = BLOCK_TOP - EAVE
    for x, y, w, d in [
        ((x0 + x1) / 2, y0, x1 - x0, 0.3),
        ((x0 + x1) / 2, y1, x1 - x0, 0.3),
        (x0, (y0 + y1) / 2, 0.3, y1 - y0),
        (x1, (y0 + y1) / 2, 0.3, y1 - y0),
    ]:
        block.box(x, y, z + EAVE + h / 2, w, d, h, wall)
    block.box(
        (x0 + x1) / 2, (y0 + y1) / 2, z + BLOCK_TOP + 0.1, x1 - x0, y1 - y0, 0.2, flat
    )
    return block


def workshop_window(wall, a, b, ground, C, *, wide=False):
    low, high = (1.28, 3.30) if ground else (4.08, 6.05)
    wall.reveal(a, b, low, high, 0.21, C['white'])
    # The two rows on the long elevation reflect the tree-lined court.
    glass = C['glass'] if wide else C['huicuiFrame'] if ground else C['libraryMullion']
    wall.glazing(
        a, b, low, high, 0.21, C['metal'], glass, 6 if wide else 4, (high - 0.60,)
    )
    if ground and wall.detail:
        # Thin protective bars sit just inside the face of the tile, clear
        # of the larger sliding lights behind. Use flat strips at this scale.
        count = round((b - a) / 0.165)
        for i in range(1, count):
            u = a + (b - a) * i / count
            wall.panel(u - 0.015, u + 0.015, low, high, C['metal'], 0.06)
        for h in (low + 0.47, high - 0.56):
            wall.panel(a, b, h, h + 0.04, C['metal'], 0.04)


def shutter(wall, a, b, low, C, *, wicket=False):
    steel = C['huicuiFrame']
    top = 3.46
    wall.reveal(a, b, low, top, 0.56, C['white'])
    wall.panel(a, b, low, top, steel, 0.56)
    if wall.detail:
        for i in range(1, 21):
            h = low + i * (top - low) / 21
            wall.panel(a, b, h, h + 0.028, C['dark'], 0.53)
        if wicket:
            # The small door is inset at the west side of the vehicle opening.
            wall.panel(a + 0.51, a + 1.56, low, low + 1.99, C['dark'], 0.49)
            wall.panel(a + 0.56, a + 1.51, low + 0.04, low + 1.94, steel, 0.46)
            wall.panel(a + 1.28, a + 1.45, low + 0.96, low + 1.01, C['metal'], 0.42)


def north_workshop(wall, C, blue, base):
    """Courtyard elevation and the rolling gate at the 10:15:32 station."""
    span = wall.length / 9
    for i in range(9):
        left, right = i * span, (i + 1) * span
        a, b = left + 0.28, right - 0.28
        tile = blue if i in (0, 5, 7) else C['white']
        gate = i == 6
        if gate:
            shutter(wall, a, b, 0, C, wicket=True)
            wall.panel(left, a, 0, 3.46, tile)
            wall.panel(b, right, 0, 3.46, tile)
            # The yard is 4 cm below the sill. Run the apron just into the ground.
            p = wall.point
            apron = C['gateStone']
            left_toe, right_toe = p(a, -0.06, -1), p(b, -0.06, -1)
            wall.mesh.face([p(a, 0), p(b, 0), right_toe, left_toe], apron)
            wall.mesh.face([p(a, 0), left_toe, p(a, -0.06)], apron)
            wall.mesh.face([p(b, 0), p(b, -0.06), right_toe], apron)
            x, y, h = wall.point((left + right) / 2, 3.56, -0.34)
            wall.mesh.box(x, y, h, span, 0.81, 0.20, C['white'])
        else:
            wall.panel(left, right, 0, 1.28, base)
            if wall.detail:
                for h in (0.70, 0.88, 1.06, 1.24):
                    wall.panel(left, right, h, h + 0.028, C['huicuiFrame'], -0.02)
            wall.panel(left, a, 1.28, 3.30, tile)
            wall.panel(b, right, 1.28, 3.30, tile)
            workshop_window(wall, a, b, True, C, wide=True)
        wall.panel(left, right, 3.46 if gate else 3.30, 4.08, tile)
        wall.panel(left, a, 4.08, 6.05, tile)
        wall.panel(b, right, 4.08, 6.05, tile)
        workshop_window(wall, a, b, False, C, wide=True)
        wall.panel(left, right, 6.05, EAVE, tile)
        if wall.detail:
            x, y, h = wall.point((left + right) / 2, 4.04, -0.06)
            wall.mesh.box(x, y, h, b - a + 0.12, 0.19, 0.08, C['white'])
    for u in (span * 2, span * 5, span * 8):
        x, y, h = wall.point(u, 3.57, -0.07)
        wall.mesh.box(x, y, h, 0.14, 0.16, 6.12, C['metal'])


def corner_workshop(walls, C, blue, base):
    # The university gallery view from Mechanical shows a dark grille
    # below the central light, a blank return and blue-tiled end fins.
    west, centre, east = walls
    for wall in walls:
        wall.panel(0, wall.length, 0, 0.58, base)
    span = centre.length
    centre.panel(0, 0.29, 0.58, 3.46, C['white'])
    centre.panel(span - 0.29, span, 0.58, 3.46, C['white'])
    shutter(centre, 0.29, span - 0.29, 0.58, C)
    centre.panel(0, span, 3.46, 4.08, C['white'])
    centre.panel(0, 0.29, 4.08, 6.05, C['white'])
    centre.panel(span - 0.29, span, 4.08, 6.05, C['white'])
    workshop_window(centre, 0.29, span - 0.29, False, C)
    centre.panel(0, span, 6.05, EAVE, C['white'])
    west.panel(0, 1.44, 0.58, EAVE, blue)
    west.panel(1.44, west.length, 0.58, 1.28, base)
    west.panel(1.44, west.length, 3.30, 4.08, C['white'])
    west.panel(1.44, west.length, 6.05, EAVE, C['white'])
    for low, high in ((1.28, 3.30), (4.08, 6.05)):
        start = 1.44
        for a, b in ((1.72, 4.11), (4.42, west.length - 0.29)):
            west.panel(start, a, low, high, C['white'])
            workshop_window(west, a, b, low < 2, C)
            start = b
        west.panel(start, west.length, low, high, C['white'])
    east.panel(0, east.length - 1.95, 0.58, EAVE, C['white'])
    east.panel(east.length - 1.95, east.length, 0.58, EAVE, blue)
    for wall, u in ((west, 0.70), (east, east.length - 0.94)):
        x, y, h = wall.point(u, 3.30, -0.32)
        angle = math.atan2(wall.ty, wall.tx)
        wall.mesh.box(x, y, h, 1.46, 0.74, 6.60, blue, angle)
        wall.mesh.box(x, y, wall.z + 0.40, 1.51, 0.80, 0.92, base, angle)
        wall.mesh.box(x, y, wall.z + 6.67, 1.60, 0.87, 0.14, C['white'], angle)

        if wall.detail:
            for j in range(-5, 6):
                a = u + j * 0.125
                wall.panel(a - 0.005, a + 0.005, 0.92, 6.6, C['libraryMullion'], -0.707)
            for j in range(45):
                h = 0.97 + 0.125 * j
                wall.panel(u - 0.73, u + 0.73, h, h + 0.01, C['libraryMullion'], -0.719)
    if east.detail:
        # Vertical name on the east blue fin, facing the Mechanical court.
        from south_gate import inscription

        for i, letter in enumerate('工程实践与训练中心'):
            glyph = inscription(
                letter,
                0,
                0,
                0,
                0.32,
                0.32,
                C['timeLetter'],
                False,
                flat=True,
                curve_resolution=1,
            )
            glyph.v = [
                east.point(east.length - 0.62 - x, 5.93 - 0.435 * i + h, -0.755)
                for x, _, h in glyph.v
            ]
            east.mesh.extend(glyph)


def porch_arc(walls, t):
    # At either end the beams land on the blue fins. The centre bows out
    # from the three mapped chords. Place both piers on the beam centreline.
    p, q = (
        walls[0].point(0.7, 0, -0.47)[:2],
        walls[2].point(walls[2].length - 0.94, 0, -0.47)[:2],
    )
    control = (-270.86, -1041.31)

    return tuple(
        (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c
        for a, b, c in zip(p, control, q)
    )


def curved_porch(m, walls, z, C, detail):
    """Sweep the steel roof and open concrete beam around the same arc."""
    bronze = finish(C, 'trainingBronze', rgb('#564941'), 0.55, 0.28)
    concrete = finish(C, 'trainingGranite', rgb('#93918c'), 0.88)
    light = finish(C, 'trainingOpal', rgb('#d9c7a5'), 0.39)
    n = 6 if detail else 3
    outside = [porch_arc(walls, i / (3 * n)) for i in range(3 * n + 1)]
    inside = []
    for wall, start, stop in (
        (walls[0], 0.70, walls[0].length),
        (walls[1], 0, walls[1].length),
        (walls[2], 0, walls[2].length - 0.94),
    ):
        inside.extend(
            wall.point(start + (stop - start) * i / n, 0)[:2] for i in range(n)
        )
    inside.append(walls[2].point(walls[2].length - 0.94, 0)[:2])

    def rib(a, b, height, width, depth, mat):
        x, y = ((s + t) / 2 for s, t in zip(a, b))
        m.box(
            x,
            y,
            z + height,
            math.dist(a, b) + 0.024,
            width,
            depth,
            mat,
            math.atan2(b[1] - a[1], b[0] - a[0]),
        )

    # Sweep joined profiles to avoid seams and overlapping caps on the curve.
    for height, width, depth, mat in (
        (6.47, 0.23, 0.26, bronze),
        (3.54, 0.34, 0.44, concrete),
    ):
        previous = None
        for i, (x, y) in enumerate(outside):
            a, b = outside[max(i - 1, 0)], outside[min(i + 1, 3 * n)]
            scale = width / (2 * math.dist(a, b))
            dx, dy = (a[1] - b[1]) * scale, (b[0] - a[0]) * scale
            profile = [
                (x + side * dx, y + side * dy, z + height + h * depth / 2)
                for side, h in ((1, -1), (1, 1), (-1, 1), (-1, -1))
            ]
            if previous:
                for j in range(4):
                    m.face(
                        [previous[j - 1], previous[j], profile[j], profile[j - 1]], mat
                    )
            previous = profile

    for i, (a, b, c, d) in enumerate(zip(inside, inside[1:], outside[1:], outside)):
        m.face([(*v, z + 6.52) for v in (a, b, c, d)], light)
        if detail:
            rib(a, d, 6.48, 0.092, 0.15, bronze)
            ma, mb = [
                tuple((s + t) / 2 for s, t in zip(v, w)) for v, w in ((a, d), (b, c))
            ]
            rib(ma, mb, 6.40, 0.14, 0.21, bronze)
        elif i % 3 == 0:
            rib(a, d, 6.43, 0.14, 0.19, bronze)
    for x, y in (outside[n], outside[2 * n]):
        m.box(x, y, z + 3.03, 0.47, 0.49, 6.68, concrete)
        m.box(x, y, z + 0.39, 0.54, 0.56, 1.04, C['huicuiFrame'])


def add_training_front(b, result, z, C, detail):
    if abs(b['bounds'][0] + 268.77) > 1:
        raise ValueError('Training centre footprint changed; recheck references')
    # The front is a complete two-storey elevation. Lift the shared roof
    # edge to its eave, continuing the existing base quads down to the
    # original bed. Keep the south platform and all unmeasured rear sills.
    if abs(z - 0.07) > 0.06:
        raise ValueError('Review north workshop deck and low service yard')
    for name, i, j in result.parts:
        if name not in {'01_主体轮廓', '02_屋顶轮廓'}:
            continue
        for k in range(i, j):
            x, y, h = result.v[k]
            if h >= z + EAVE - 0.001:
                result.v[k] = (x, y, h + NORTH_FLOOR - z)
    z = NORTH_FLOOR
    body, glazing = Mesh(), Mesh()
    blue = finish(C, 'trainingBlueTile', rgb('#899baa'), 0.69)
    base = finish(C, 'trainingBasalt', rgb('#494c50'), 0.91)
    ring = b['polygons'][0][0]
    walls = [BayWall(glazing, a, c, z, detail) for a, c in zip(ring[:4], ring[1:5])]
    # Keep the original foundation quads and group membership below datum.
    # Above grade the four authored walls replace the generic solid faces.
    edges = {(tuple(a), tuple(c)) for a, c in zip(ring[:4], ring[1:5])}
    for i, face in enumerate(result.f):
        if len(face) == 4 and (result.v[face[0]][:2], result.v[face[1]][:2]) in edges:
            for k in face[2:]:
                result.v[k] = (*result.v[k][:2], z)
            result.m[i] = base
    north_workshop(walls[-1], C, blue, base)
    corner_workshop(walls[:3], C, blue, base)
    curved_porch(body, walls[:3], z, C, detail)
    result.add_part('工程训练中心弧形廊架', body)
    result.add_part('工程训练中心北立面', glazing)
    result.add_part('工程训练中心屋面', training_roof(z, C, detail))
    result.add_part('工程训练中心东北平屋面体块', training_block(z, C))
    return result
