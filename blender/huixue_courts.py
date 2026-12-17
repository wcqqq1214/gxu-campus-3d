"""Huixue Hall. Align the outer courts with all four landings of huixue.py.

The open east axis and paired planted margins follow the GXU lawn photographs.
Lateral paths, slab courses and planting details are estimates.
"""

import math
from functools import cache

from court_garden import cycad, shrub, trough
from entrance_paving import Approach
from geometry import Mesh
from huixue_gallery import frontage
from huixue_portal import portal_details


def walk(court, width, datum, ground, raised):
    @cache
    def point(u, t):
        end, road = court.kerb(u)
        x, y = court.xy(u, end * t)
        grade = datum + (road + 0.012 - datum) * t
        # Keep a continuous gradient through the verge under the shoulder
        # while preserving exact landing and sidewalk heights at either end.
        z = max(grade, ground(x, y) + 0.05)
        for obj in raised:
            ok, p, _, _ = obj.ray_cast((x, y, 15), (0, 0, -1))
            if ok:
                z = max(z, p.z + 0.03)
        return x, y, z

    count = round(width / 0.59)
    along = round(court.kerb(0)[0] / 0.62)
    for i in range(count):
        u0 = width * (i / count - 0.5)
        u1 = width * ((i + 1) / count - 0.5)
        for j in range(along):
            a, b = j / along, (j + 1) / along
            edge = [0] if i == 0 else [2] if i == count - 1 else []
            tint = ('bbb6a8', 'c8c2b4', 'c1baad', 'c0bbaa')[(3 * i + 7 * j) % 4]
            if edge or j in (1, along - 2):
                tint = '8e9087'
            if j == along - 1:
                edge.append(1)
            court.tile(u0, u1, a, b, point, tint, edge, footing=0.99)
    return court.m


def hall(scene, building, ground):
    a, b, c, d = building['bounds']
    x, y = (a + c) * 0.5, (b + d) * 0.5
    front = x + (c - a) * 0.46
    back = x - (c - a) * 0.44
    z = building['elevation']
    half = (d - b) * 0.47
    stairs = ((d - b) * 0.395 + 3) / 2
    stair_foot = front - (front - back) * 0.64 - 9
    west = Approach(
        back - 1.5, y, -math.pi / 2, scene.objects['site-west-walk-grid-1-1'], 10, 13.4
    )
    central = walk(
        west, 6.8, z + 0.205, ground, [scene.objects['site-huixue-west-lawn']]
    )
    yield 'hall-west', '西廊雨棚下的石板路', central, 'roads'
    yield from frontage(scene, central, front, back, half, y, z, ground)
    yield from portal_details(front, y, z, d - b)
    for side in (-1, 1):
        link = Approach(
            stair_foot - 1.88,
            y + side * (half + 3.5),
            math.pi if side > 0 else 0,
            scene.objects['site-mainwalk--1--1' if side > 0 else 'roads'],
            7 if side > 0 else 17,
            12 if side > 0 else 23.5,
        )
        raised = [] if side > 0 else [scene.objects['paving-campus-verge-m1-m2']]
        path = walk(link, 2.96, z + 0.205, ground, raised)
        yield (
            ('hall-south' if side < 0 else 'hall-north'),
            ('南' if side < 0 else '北') + '侧楼梯接路',
            path,
            'roads',
        )

    paving = Mesh()
    planting = Mesh()
    for side in (-1, 1):
        # Stagger low hedges with taller clipped shrubs in the two existing
        # rectangular recesses. Keep below the top of the first door panels.
        cy = y + side * (stairs + 1.75)
        for i in range(10):
            xx = front + 4.11 + 0.74 * i
            for s in (-1, 1):
                shrub(
                    planting,
                    xx,
                    cy + s * 0.917,
                    z + 3.049,
                    0.413,
                    0.48 + 0.051 * (i % 3),
                    lime=True,
                )
        for i in range(5):
            xx = front + 4.78 + 1.32 * i
            if i % 2:
                cycad(planting, xx, cy, z + 3.04, 1.33)
            else:
                shrub(planting, xx, cy, z + 3.035, 0.75, 1.16)
        # Split the stone base at changes of grade. The new trees are
        # at the rear of this border, fully clear of its retaining course.
        for i in range(3):
            xx = front + 17.2 + 4.01 * i
            yy = y + side * 17.64
            level = ground(xx, yy)
            trough(
                paving,
                planting,
                xx,
                yy,
                level,
                4.0,
                1.43,
                0.39,
                deep=0.48,
                accent=i == 1,
            )
        # Leave the two rows of avenue trees intact along the lawn.
        for i in range(9):
            xx = front + 16.0 + 1.29 * i
            yy = y + side * 18.94
            shrub(planting, xx, yy, ground(xx, yy) - 0.035, 0.71, 0.92 + 0.07 * (i % 3))
        for i in range(5):
            xx = back - 7.27 - 1.013 * i
            yy = y + side * 4.21
            ok, loc, _, _ = scene.objects['site-huixue-west-lawn'].ray_cast(
                (xx, yy, 15), (0, 0, -1)
            )
            assert ok
            shrub(
                planting,
                xx,
                yy,
                loc.z - 0.04,
                0.822,
                0.77 + 0.11 * (i % 3),
                lime=i in (0, 4),
            )
        # Cast stone coping terminates the shallow west canopy walk.
        xx = back - 7.41
        yy = y + side * 6.93
        hit, v, _, _ = scene.objects['site-huixue-west-lawn'].ray_cast(
            (xx, yy, 15), (0, 0, -1)
        )
        assert hit
        trough(
            paving, planting, xx, yy, v.z, 3.76, 1.36, 0.36, math.pi / 2, accent=True
        )
    yield 'hall-beds', '东广场及西入口花池', paving, 'buildings'
    yield 'hall-gardens', '台基绿篱与苏铁', planting, 'vegetation'

    trim = Mesh()
    # Two brushed anti-slip inserts on each stone step with short joints.
    # The middle landing is longer than each of the regular treads.
    for i in range(20):
        edge = front + 12 - i * 0.5 - (2 if i >= 10 else 0)
        level = z + (i + 1) * 0.15
        length = 2.5 if i == 9 else 0.5
        for inset in (0.075, 0.124):
            trim.box(
                edge - inset,
                y,
                level + 0.006,
                0.021,
                2 * stairs - 0.091,
                0.014,
                '959387',
            )
        for j in range(1, 19):
            trim.box(
                edge - length / 2,
                y + stairs * (j / 9 - 1),
                level + 0.004,
                length - 0.041,
                0.014,
                0.009,
                'a3a094',
            )
    for i in range(4):
        xx = back - 1.5 + 0.44 * i
        level = z + 0.34 + i * 0.14
        for offset in (0.072, 0.124):
            trim.box(xx + offset, y, level + 0.005, 0.022, 11.56, 0.012, '777d77')
    # The lower doors under the rear canopy have full height pull handles.
    glass = back + 4 - 0.32
    for i in range(-3, 4):
        yy = y + i * 1.49
        for sign in (-1, 1):
            trim.box(
                glass - 0.121, yy + sign * 0.661, z + 2.92, 0.139, 0.066, 4.4, '6c6256'
            )
            for level in (1.62, 2.44):
                trim.box(
                    glass - 0.159,
                    yy + sign * 0.117,
                    z + level,
                    0.16,
                    0.035,
                    0.035,
                    '998c72',
                )
            trim.cylinder(
                glass - 0.231, yy + sign * 0.117, z + 2.03, 0.026, 1.09, 'b9af8a', 8
            )
        trim.box(glass - 0.135, yy, z + 0.868, 0.129, 1.337, 0.148, '756f5e')
    yield 'hall-stone', '台阶防滑嵌条与西门五金', trim, 'buildings'
