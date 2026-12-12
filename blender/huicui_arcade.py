"""Arcade shopfronts, column grid and the two lower wings."""

import math

from geometry import Mesh
from huicui_front import lobby_side_glazing
from huicui_stair import arcade_stair
from huicui_wings import window


def arcade(c, detail, north, half, front, rear, depth):
    m = Mesh()
    trim = c['huicuiTrim']
    back = front - depth
    # The public entry and the side stair each cut into the ground plan.
    bays = (
        [(-half, -4.07, back), (-4.07, 4.07, front - 8), (4.07, half - 6.5, back)]
        if north
        else [(-half, -half + 7, front - 14.7), (-half + 7, half, back)]
    )
    for a, b, y in bays:
        m.box((a + b) / 2, (y + rear) / 2, 3.74, b - a, y - rear, 8.68, c['huicuiWall'])
    m.box(0, (rear + front) / 2, 8.09, half * 2, front - rear, 0.12, trim)
    if north:
        # East road, 209 and 265 degrees: a second stair behind the corner
        # column, between the recessed glazing and the through passage.
        m.box(
            half - 4.05,
            (rear + 4.55 + back) / 2,
            3.73,
            4.9,
            back - rear - 4.55,
            8.7,
            c['huicuiWall'],
        )
        m.box(half - 3.28, back - 0.08, 4.05, 6.55, 0.16, 8.04, c['huiDiningGlass'])
        m.box(half - 3.22, rear + 0.22, 3.81, 6.49, 0.44, 8.56, trim)
        glazing = Mesh()
        for i in range(3):
            window(
                glazing,
                c,
                detail,
                -(rear + 6.4 + 3.65 * i),
                half - 1.6,
                4.21,
                3.53,
                7.36,
                2,
                (0.34, 0.62, 0.82),
            )
        glazing.rotate_z(0, 0, -math.pi / 2)
        m.extend(glazing)
        for y in (rear + 1, rear + 5.3, rear + 9.3, rear + 13.3):
            m.cylinder(half - 0.58, y, 3.86, 0.455, 8.33, trim, 20 if detail else 10)
            m.cylinder(half - 0.58, y, 0.63, 0.53, 0.23, c['huiGranite'], 12)
        m.box(half - 0.81, back - 5.48, 0.06, 1.65, 10.99, 0.96, c['huiGranite'])
        for i in range(3):
            m.box(
                half + 0.17 + 0.34 * i,
                back - 5.48,
                -0.065 - 0.072 * i,
                0.35,
                11.01,
                0.91 - 0.144 * i,
                c['huiGranite'],
            )
        for i in range(14):
            m.box(
                half - 0.71 - i * 0.304,
                rear + 2.72,
                0.085 * i,
                0.308,
                3.4,
                0.35 + 0.17 * i,
                c['huicuiTrim'],
            )
        m.box(half - 5.7, rear + 2.72, 2.27, 1.65, 3.4, 0.29, trim)
        for y in (rear + 1.13, rear + 4.31):
            for i in (0, 4, 9, 13):
                m.box(
                    half - 0.71 - i * 0.304,
                    y,
                    0.61 + 0.17 * i,
                    0.055,
                    0.055,
                    0.91,
                    c['huicuiFrame'],
                )
            for dz in (0.52, 1.05):
                m.line(
                    (half - 0.71, y, dz),
                    (half - 4.662, y, dz + 2.21),
                    0.038,
                    c['huicuiFrame'],
                )
        m.box(0, (back + front) / 2, -0.6, 2 * half, depth, 2, trim)
        m.box(0, (back + front) / 2, 0.49, 2 * half, depth, 0.18, c['path'])
        lobby_side_glazing(m, front, 0, c, detail)
        for x in (-10.9, 10.9):
            m.box(x, front - 2.16, 4.28, 0.72, 3.88, 7.52, c['huiLimestone'])
    # West-road side returns below the cantilever. Continue the recessed
    # window rhythm to the curved hall, without closing the ends of the arcade.
    side = Mesh()
    for i in range(4):
        y = rear + (back - rear) * (i + 0.5) / 4
        window(
            side,
            c,
            detail,
            y,
            half,
            4.18,
            (back - rear) / 4 - 0.18,
            7.18,
            2,
            (0.39, 0.64),
        )
    side.rotate_z(0, 0, math.pi / 2)
    if not north:
        side.rotate_z(0, 0, math.pi)
        side.v = [(x, -y, h) for x, y, h in side.v]
        side.f = [f[::-1] for f in side.f]
    m.extend(side)
    for i in range(-10, 11):
        x = 4 * i
        if north and abs(x) < 12:
            continue
        bottom = 0.58 if north else -0.48
        m.cylinder(
            x,
            front - 0.67,
            (8.06 + bottom) / 2,
            0.457,
            8.06 - bottom,
            trim,
            20 if detail else 10,
        )
        if detail:
            for h, r, t in [
                (7.89, 0.54, 0.27),
                (7.69, 0.49, 0.09),
                ((0.71 if north else 0.23), 0.54, 0.26),
                ((0.85 if north else 0.37), 0.5, 0.06),
            ]:
                m.cylinder(
                    x, front - 0.67, h, r, t, c['huiGranite'] if h < 1 else trim, 20
                )
            m.box(x, (front + back) / 2, 7.92, 0.29, depth, 0.29, trim)
        if i == 10 or (north and -12 <= x < 12) or (not north and x < -34):
            continue
        window(m, c, detail, x + 2, back, 4.24, 3.93, 7.44, 2, (0.37, 0.60, 0.8))
        if north and (x in range(12, 32, 4) or (not detail and -28 <= x < -16)):
            # Retain sign panels but do not assign present-day tenants.
            m.box(x + 2, back + 0.22, 3.48, 3.98, 0.36, 0.38, c['huiPortal'])
            m.box(
                x + 2,
                back + 0.18,
                4.19,
                3.98,
                0.29,
                1.02,
                c['white'] if x < 0 else c['huiDiningGlass'],
            )
            m.box(
                x + 2,
                back + 0.36,
                3.74,
                3.98,
                0.035,
                0.23,
                c['red'] if x < 0 else c['huiAluminium'],
            )
            if detail:
                for dx in (-1.15, 0, 1.15):
                    m.box(
                        x + 2 + dx,
                        back + 0.15,
                        1.91,
                        0.061,
                        0.16,
                        2.65,
                        c['huiAluminium'],
                    )
    if north:
        for x in (-11.55, 11.55):
            window(m, c, detail, x, back, 4.24, 0.87, 7.41, 1, (0.6,))
        if detail:
            m.box(0, front - 0.38, 7.96, 2 * half, 0.5, 0.27, trim)
            m.box(0, back + 0.49, 7.96, 2 * half, 0.48, 0.27, trim)
            # Continuous bank fascia and red strip below the landing. Only
            # the supports and panels are permanent enough to model.
            m.box(-22, back + 1.41, 4.21, 11.8, 2.53, 0.88, c['huiLimestone'])
            m.box(-22, back + 2.70, 3.6, 11.84, 0.16, 0.38, c['huiPortal'])
            m.box(-22, back + 2.8, 3.6, 11.82, 0.044, 0.17, c['red'])
            for x in (-27.56, -16.55):
                m.box(x, back + 2.31, 2.06, 0.49, 0.61, 3.25, c['huiLimestone'])
            for x in (14, 18, 22, 26):
                for j in range(6):
                    m.box(
                        x,
                        back + 0.14,
                        4.88 + j * 0.096,
                        3.94,
                        0.105,
                        0.052,
                        c['huiSoffit'],
                    )
        arcade_stair(m, c, detail, front, -37.9)
    else:
        m.box(35.5, front - 1.55, 0.1, 12.75, 3.1, 0.96, c['path'])
        stair = Mesh()
        arcade_stair(stair, c, detail, front, -40.96)
        stair.v = [(-x, y + 0.38, h) for x, y, h in stair.v]
        stair.f = [f[::-1] for f in stair.f]
        m.extend(stair)
    return m
