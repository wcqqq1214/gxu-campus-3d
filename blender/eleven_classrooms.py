"""Teaching Eleven. A high stone plinth, two real door reveals and four floors.

The north row, western gate and east stair windows follow the 2016 street
views. Vertical measurements and bays facing the service yard are estimates.
"""

import math

from court_surfaces import Frame
from geometry import Mesh

LANDING = 1.73
PARAPET = 0.67
NORTH_RUN = (5.12, 30.17)


def edge_frame(b, i):
    a, c = b['polygons'][0][0][i : i + 2]
    return Frame(*a, math.atan2(c[1] - a[1], c[0] - a[0])), math.dist(a, c)


def portals(b):
    return {e['edge']: e for e in b['form']['entrances']}


def windows(edge, length, level, door, step):
    """(centre, width, sill, head, is door) along the clockwise wall."""
    floor = LANDING + step * level
    if edge in (6, 7):
        u = door['t'] * length
        if not level:
            yield u, door['width'], floor, floor + (2.58 if edge == 6 else 2.34), True
        elif edge == 6:
            yield u, 2.51, floor + 1.04, floor + 2.424, False
        else:
            yield u, 1.124, floor + 0.83, floor + 2.802, False
        if edge == 6:
            a, b = NORTH_RUN
            for i in range(9):
                yield (
                    a + (b - a) * (i + 0.5) / 9,
                    1.76,
                    floor + 0.749,
                    floor + 2.907,
                    False,
                )
    else:
        count = {0: 4, 2: 2, 3: 3, 4: 2, 5: 1}.get(edge, 0)
        for i in range(count):
            yield (
                (i + 0.5) * length / count,
                min(2.02, length * 0.64 / count),
                floor + 0.851,
                floor + 2.663,
                False,
            )


def walls(b, z, detail, finishes, meshes):
    tile, rose, rim, stone, glass, dark = finishes
    height = b['height']
    levels = int(b['levels'])
    step = (height - LANDING - PARAPET) / levels
    doors = portals(b)
    for i in range(len(b['polygons'][0][0]) - 1):
        facade, length = edge_frame(b, i)
        pieces = [Mesh() for _ in meshes]
        body, roof, openings, trim = pieces
        wall = tile if i in (5, 6) else rose

        def sheet(m, a, c, low, high, depth, finish):
            if high - low < 0.0001 or c - a < 0.0001:
                return
            m.face(
                [(c, depth, low), (a, depth, low), (a, depth, high), (c, depth, high)],
                finish,
            )

        # Keep the lower edge on the surveyed line for both terrain skirts.
        sheet(body, 0, length, 0, LANDING, 0, stone)
        trim.box(length / 2, 0.013, LANDING - 0.042, length, 0.145, 0.084, stone)
        roof.box(length / 2, -0.04, height + 0.10, length, 0.2, 0.20, rim)
        sheet(body, 0, length, height - PARAPET, height, 0, wall)
        for level in range(levels):
            low = LANDING + step * level
            high = low + step
            a = 0
            for u, w, sill, head, entrance in windows(
                i, length, level, doors.get(i), step
            ):
                left, right = u - w / 2, u + w / 2
                sheet(body, a, left, low, high, 0, wall)
                sheet(body, left, right, low, sill, 0, wall)
                sheet(body, left, right, head, high, 0, wall)
                a = right
                depth = 1.634 if entrance else 0.164
                # The portal recess is independent of the stair assembly.
                # Both LODs therefore retain a real threshold behind the jambs.
                for t, order in ((left, -1), (right, 1)):
                    openings.face(
                        [
                            (t, 0, sill),
                            (t, -depth, sill),
                            (t, -depth, head),
                            (t, 0, head),
                        ][::order],
                        rim,
                    )
                for h, order, color in (
                    (sill, 1, stone if entrance else rim),
                    (head, -1, rim),
                ):
                    trim.face(
                        [
                            (left, -depth, h),
                            (right, -depth, h),
                            (right, 0, h),
                            (left, 0, h),
                        ][::order],
                        color,
                    )
                sheet(
                    openings,
                    left,
                    right,
                    sill,
                    head,
                    -depth,
                    dark if entrance else glass,
                )
                if entrance:
                    for offset in (-w / 2, w / 2):
                        trim.box(
                            u + offset,
                            0.017,
                            (sill + head) / 2,
                            0.121,
                            0.112,
                            head - sill,
                            rim,
                        )
                    trim.box(u, 0.017, head + 0.052, w + 0.13, 0.115, 0.109, rim)
                else:
                    trim.box(u, -0.031, sill - 0.021, w + 0.062, 0.306, 0.062, rim)
                    if detail:
                        for t in (0,) if i == 7 else (-0.245, 0, 0.245):
                            openings.box(
                                u + t * w,
                                -0.118,
                                (sill + head) / 2,
                                0.038,
                                0.062,
                                head - sill,
                                rim,
                            )
                        openings.box(u, -0.115, head - 0.444, w, 0.069, 0.046, rim)
            sheet(body, a, length, low, high, 0, wall)
            if i == 6:
                l, r = NORTH_RUN
                trim.box((l + r) / 2, 0.321, high - 0.042, r - l, 0.685, 0.181, tile)
                trim.box((l + r) / 2, 0.633, high + 0.028, r - l, 0.092, 0.075, rim)
                for u, v in ((0, l), (r, length)):
                    trim.box(
                        (u + v) / 2, 0.019, high - 0.042, v - u, 0.055, 0.193, rose
                    )
            elif i == 7:
                trim.box(length / 2, 0.011, high - 0.042, length, 0.046, 0.186, rose)
        if i == 6:
            for u in NORTH_RUN:
                trim.box(
                    u,
                    0.29,
                    (height + LANDING) / 2,
                    0.311,
                    0.632,
                    height - LANDING,
                    rose,
                )
        for whole, part in zip(meshes, pieces, strict=True):
            part.v = [(*facade.xy(u, v), z + h) for u, v, h in part.v]
            whole.extend(part)
