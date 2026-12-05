"""Visible north and curved west frontage of the engineering training centre.

Geolocated 2019 street views show a two-storey light facade with a curved
canopy at its north-west corner. Canopy depth and individual bays are estimated.
The ortho imagery adds the roof: a low light-grey metal roof over the workshop
body and a separate flat blue-grey roof over the north-east block.
"""

import math

from building_finishes import rgb
from college_details import pane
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
EAVE = 6.6
# The pitched roof starts 4 cm above the generic flat roof it replaces, so no
# part of a slope can touch or sink into that surface.
ROOF_EAVE = 6.64
RIDGE = 7.64
RIDGE_Y = -1052.75
BLOCK_TOP = 8.0
BLOCK = (-215.288, -184.378, -1037.469, -1056.505)


def training_roof(z, C):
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


def add_training_front(b, result, z, C, detail):
    if abs(b['bounds'][0] + 268.77) > 1:
        raise ValueError('Training centre footprint changed; recheck references')
    body, glazing = Mesh(), Mesh()
    # North wall faces the mechanical college courtyard.
    for x in (-255, -250.4, -245.8, -241.2, -236.6, -232, -227.4, -222.8, -218.2):
        for height in (1.75, 5.0):
            if height < 2 and x == -227.4:
                continue
            glazing.box(x, -1043.40, z + height, 3.15, 0.12, 2.0, C['glass'])
            if detail:
                glazing.box(x, -1043.31, z + height, 0.06, 0.08, 2.0, C['white'])
    # Outline follows the three straight segments in the mapped curved corner.
    inner = [
        (-268.76, -1057.70),
        (-265.68, -1051.01),
        (-262.75, -1047.67),
        (-257.33, -1043.47),
    ]
    outer = [(x - 2.6, y + 2.0) for x, y in inner]
    for a, b0, c, d in zip(inner, inner[1:], outer[1:], outer):
        dx, dy = c[0] - d[0], c[1] - d[1]
        span = math.hypot(dx, dy)
        angle = math.atan2(dy, dx)
        # Bronze roof grid over translucent panels; the lower curved beam is
        # open above and below. Two full-height piers are visible in the court.
        body.face([(x, y, z + 6.75) for x, y in (a, b0, c, d)], C['gateTrim'])
        for height, depth, thickness, mat in (
            (6.74, 0.22, 0.30, 'wood'),
            (3.26, 0.44, 0.44, 'residenceStone'),
        ):
            body.box(
                (c[0] + d[0]) / 2,
                (c[1] + d[1]) / 2,
                z + height,
                span + 0.07,
                depth,
                thickness,
                C[mat],
                angle,
            )
        for t in (0, 0.33, 0.66):
            x, y = a[0] + t * dx, a[1] + t * dy
            body.line((x, y, z + 6.65), (x - 2.6, y + 2, z + 6.65), 0.10, C['wood'])
        body.line(
            (a[0] - 1.3, a[1] + 1, z + 6.65),
            (b0[0] - 1.3, b0[1] + 1, z + 6.65),
            0.08,
            C['wood'],
        )
    for x, y in outer[1:3]:
        body.box(x, y, z + 3.28, 0.48, 0.57, 6.56, C['residenceStone'])
    for x, y in (inner[0], inner[-1]):
        body.box(x, y, z + 3.38, 1.28, 1.30, 6.76, C['residencePodium'])
    glazing.box(-227.4, -1043.36, z + 1.68, 4.38, 0.24, 3.32, C['dark'])
    # Workshop glazing follows the corner rather than stopping at the bend.
    for a, c in zip(inner, inner[1:]):
        dx, dy = c[0] - a[0], c[1] - a[1]
        length = math.hypot(dx, dy)
        for t in (0.25, 0.75):
            for h in (1.7, 4.98):
                pane(
                    glazing,
                    a[0] + dx * t,
                    a[1] + dy * t,
                    z + h,
                    length * 0.40,
                    2.1,
                    (-dy / length, dx / length),
                    C,
                    detail,
                )
    result.add_part('工程训练中心弧形廊架', body)
    result.add_part('工程训练中心北立面', glazing)
    result.add_part('工程训练中心屋面', training_roof(z, C))
    result.add_part('工程训练中心东北平屋面体块', training_block(z, C))
    return result
