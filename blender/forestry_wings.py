"""Forestry College. Wall coordinates run left to right as seen from outside."""

import math

from agr_facades import condenser, grille, sash, strip, tile
from college_facades import attach, wall_frame
from geometry import Mesh
from south_gate import inscription


def facing(m, width, C, detail, rows, *, door=None):
    half = width / 2
    if detail:
        tile(m, -half, half, 0.06, 19.58, C)
    # The dressed stone stops at the jambs. Two thin blue tile courses
    # continue around the blank ends of the wings.
    spans = [(-half, half)] if door is None else [(-half, door[0]), (door[1], half)]
    for left, right in spans:
        x = (left + right) / 2
        m.box(x, -0.07, 0.48, right - left, 0.17, 0.92, C['forestrySandstone'])
        if detail:
            for h in (0.32, 0.62):
                strip(m, x, -0.17, h, right - left, 0.022, C['stone'])
            for row in range(3):
                joint = left + (0.42 if row % 2 else 0.84)
                while joint < right - 0.03:
                    strip(m, joint, -0.17, 0.17 + row * 0.30, 0.024, 0.27, C['stone'])
                    joint += 0.84
    for i in range(1, rows):
        h = i * 19.8 / rows
        strip(m, 0, -0.074, h, width, 0.17, C['residenceGlass'])
        if detail:
            strip(m, 0, -0.074, h - 0.21, width, 0.08, C['residenceGlass'])


def balcony(m, x, floor, width, C, detail):
    m.box(x, -0.49, floor + 0.14, width, 1.04, 0.24, C['stone'])
    m.box(x, -0.97, floor + 1.0, width, 0.06, 0.06, C['metal'])
    for side in (-1, 1):
        end = x + side * (width / 2 - 0.035)
        m.box(end, -0.97, floor + 0.62, 0.06, 0.06, 0.74, C['metal'])
        m.box(end, -0.49, floor + 1.0, 0.05, 0.99, 0.05, C['metal'])
    if detail:
        for j in range(1, round(width / 0.16)):
            strip(
                m,
                x - width / 2 + j * 0.16,
                -0.98,
                floor + 0.62,
                0.025,
                0.74,
                C['metal'],
            )


def west(m, width, C, detail):
    # Viewed from Shatang Road. Tall gated passage, glazed landings, then
    # a stack of tiny balconies beside four square frames and a recessed end bay.
    gate = 2.68 - width / 2
    facing(m, width, C, detail, 6, door=(gate - 2.36, gate + 2.36))
    strip(m, gate, -0.10, 1.74, 4.72, 3.48, C['dark'])
    if detail:
        grille(m, gate, -0.18, 1.74, 4.69, 3.45, C)
        for side in (-1, 1):
            m.line(
                (gate, -0.24, 2.90),
                (gate + side * 2.34, -0.24, 2.55),
                0.055,
                C['metal'],
                5,
            )
        m.box(gate, -0.24, 1.46, 0.09, 0.10, 2.92, C['metal'])
    for level in range(6):
        h = level * 3.3
        if level:
            sash(m, gate, -0.16, h + 1.86, 4.62, 2.35, 5, C, detail, bars=level == 1)
            if level > 1:
                m.box(gate, -0.28, h + 0.66, 4.82, 0.59, 0.28, C['stone'])
                if detail:
                    grille(m, gate, -0.52, h + 1.05, 4.62, 0.54, C)
                    m.box(gate, -0.52, h + 1.32, 4.62, 0.06, 0.05, C['metal'])
        for i in range(7):
            x = gate + 3.95 + i * 2.35
            recessed = i == 6 and level > 1
            sash(m, x, -0.18, h + 1.82, 1.56, 1.97, 2, C, detail, bars=level < 2)
            if detail:
                if recessed:
                    m.box(x, -0.19, h + 0.78, 1.74, 0.40, 0.13, C['stone'])
                    grille(m, x, -0.34, h + 1.07, 1.62, 0.51, C)
                else:
                    for side in (-1, 1):
                        m.box(
                            x + side * 0.86,
                            -0.17,
                            h + 1.82,
                            0.13,
                            0.30,
                            2.17,
                            C['white'],
                        )
                    m.box(x, -0.19, h + 0.78, 1.84, 0.35, 0.13, C['white'])
            if level and i == 1:
                balcony(m, x, h, 1.86, C, detail)
        if detail and level:
            condenser(m, gate + 2.85, -0.25, h + 0.27, C)
    if detail:
        for dx, height in ((7.86, 3.45), (14.9, 3.45), (19.5, 2.18), (24.6, 2.18)):
            condenser(m, gate + dx, -0.25, height, C)


def north_range(m, width, C, detail):
    # NW station 1746052548P resolves five rows on this wing, with a
    # continuous barred second row and a blank pier at the western corner.
    facing(m, width, C, detail, 5)
    span = width - 5.0
    x = -1.55
    for i in range(13):
        sash(
            m,
            x + span * ((i + 0.5) / 13 - 0.5),
            -0.18,
            1.97,
            1.68,
            1.95,
            2,
            C,
            detail,
            bars=True,
        )
    for level in range(1, 5):
        h = level * 3.96
        m.box(x, -0.32, h - 0.22, span + 0.52, 0.66, 0.18, C['stone'])
        sash(m, x, -0.16, h + 1.96, span, 2.40, 42, C, detail, bars=level == 1)
        m.box(x, -0.20, h + 3.29, span + 0.38, 0.45, 0.14, C['stone'])
        if detail and level > 1:
            for i in (4, 11, 18, 24, 31, 39):
                strip(
                    m,
                    x + span * ((i + 0.5) / 42 - 0.5),
                    -0.19,
                    h + 1.65,
                    span / 42 - 0.09,
                    1.65,
                    C['dark'],
                )


def north_end(m, width, C, detail):
    door = 1.95 - width / 2
    facing(m, width, C, detail, 6, door=(door - 0.72, door + 0.72))
    m.box(door, -0.14, 1.35, 1.44, 0.19, 2.7, C['slate'])
    m.box(door, -0.43, 2.82, 2.03, 0.88, 0.15, C['forestrySandstone'])
    if detail:
        strip(m, door, -0.26, 1.36, 1.22, 2.48, C['shadeGlass'])
        m.box(door + 0.48, -0.32, 1.18, 0.05, 0.16, 0.24, C['metal'])
    for level in range(6):
        for i in range(0 if level else 1, 7):
            x = door + i * 2.73
            sash(
                m,
                x,
                -0.19,
                1.95 + 3.3 * level,
                1.73,
                1.86,
                2,
                C,
                detail,
                bars=level < 2,
            )
        if detail and level in (1, 3, 4):
            condenser(m, door, -0.25, level * 3.3 + 0.29, C)


def east_entry(m, x, C, detail):
    # 1144326639B, heading 259. Six risers, four square piers, two
    # perforated courses and the vertical nameplate on the inner right pier.
    sand = C['forestrySandstone']
    # Published ground along the nosing rises from +0.091 to +0.251 m.
    # Ease the crossfall out over the five treads below the level landing.
    steps = Mesh()
    for i in range(6):
        depth = 5.46 - i * 0.32
        steps.box(0, -depth / 2, i + 0.5, 12.5 - i * 0.6, depth, 1, C['stoneCool'])

    def height(dx, level):
        if level == 0:
            return 0
        first = 0.27 + 0.012 * dx
        return first + (0.90 - first) * (level - 1) / 5

    steps.v = [(x + dx, y, height(dx, level)) for dx, y, level in steps.v]
    m.extend(steps)
    for offset in (-4.12, -2.18, 2.18, 4.12):
        m.box(x + offset, -3.21, 3.94, 0.62, 0.68, 6.08, sand)
    for h in (4.62, 5.85, 6.96):
        m.box(x, -3.20, h, 8.79, 0.67, 0.60, sand)
        for side in (-1, 1):
            m.box(x + side * 4.12, -1.45, h, 0.60, 2.94, 0.57, sand)
    m.box(x, -2.09, 7.33, 10.92, 4.36, 0.32, sand)
    # Dark reveal behind the open screen, with a transom over three door pairs.
    strip(m, x, -0.10, 2.65, 7.72, 3.50, C['dark'])
    m.box(x, -1.56, 4.52, 8.20, 3.14, 0.28, sand)
    for side in (-1, 1):
        m.box(x + side * 3.86, -0.59, 2.66, 0.52, 1.21, 3.52, sand)
    sash(m, x, -0.23, 2.33, 5.1, 2.86, 6, C, detail)
    if detail:
        strip(m, x, -0.28, 3.96, 4.72, 0.32, C['gateRed'])
        for side in (-1, 1):
            m.box(x + side * 0.11, -0.30, 2.0, 0.045, 0.16, 0.54, C['metal'])
    for level in range(2, 5):
        h = level * 3.3
        sash(m, x, -0.14, h + 1.89, 5.66, 2.49, 5, C, detail)
        if level > 2:
            m.box(x, -0.64, h + 0.32, 5.94, 1.36, 0.69, C['stone'])
            m.box(x, -1.29, h + 0.81, 5.96, 0.08, 0.28, C['residenceGlass'])
            if detail:
                condenser(m, x + (-1.42 if level == 3 else 2.25), -0.54, h + 0.93, C)
    for side in (-1, 1):
        m.box(x + side * 3.06, -0.61, 11.96, 0.27, 1.33, 9.16, C['stone'])
    m.box(x, -0.63, 16.45, 6.36, 1.40, 0.48, C['stone'])
    if detail:
        for i in (-1, 0, 1):
            m.box(x + i * 0.78, -3.67, 6.53, 0.18, 0.60, 1.3, C['stoneCool'])
        m.box(x + 2.18, -3.61, 3.01, 0.43, 0.13, 2.42, C['stoneCool'])
        for i, char in enumerate('广西大学林学院'):
            m.extend(
                inscription(
                    char,
                    x + 2.18,
                    -3.70,
                    4.0 - i * 0.33,
                    0.31,
                    0.31,
                    C['dark'],
                    False,
                    flat=True,
                    curve_resolution=2,
                )
            )


def east(m, width, C, detail):
    x = width / 2 - 9.85
    facing(m, width, C, detail, 6, door=(x - 4.5, x + 4.5))
    east_entry(m, x, C, detail)
    # Blue vertical stair glass south of the porch. Trees mask the top lights.
    stair = x - 17.7
    m.box(stair, -0.23, 10.04, 3.26, 0.50, 18.2, C['residenceGlass'])
    for dx in (-1.57, 0, 1.57):
        strip(m, stair + dx, -0.51, 10.04, 0.065, 18.2, C['slate'])
    for i in range(1, 12):
        strip(m, stair, -0.53, 0.94 + i * 1.52, 3.26, 0.06, C['slate'])
    for level in range(6):
        h = level * 3.3
        if level:
            for i in range(5):
                sash(
                    m,
                    x - 4.87 - 2.38 * i,
                    -0.18,
                    h + 1.85,
                    1.54,
                    1.88,
                    2,
                    C,
                    detail,
                    bars=level == 1,
                )
            balcony(m, x - 14.39, h, 1.92, C, detail)
        else:
            sash(m, x - 10.29, -0.18, 1.98, 10.96, 1.88, 11, C, detail, bars=True)
        for dx in (-3.38, -12.66):
            sash(
                m, stair + dx, -0.17, h + 1.86, 2.97, 1.89, 3, C, detail, bars=level < 2
            )
        if detail and level in (1, 2, 4):
            condenser(m, x - 12.95, -0.25, h + 0.28, C)


def court(m, width, edge, C, detail):
    # No interior panorama. Dress the existing generic inner windows in place,
    # keeping their centres, glazing and centre mullions exposed.
    facing(m, width, C, detail, 6)
    count = max(1, int(width / 4))
    w = min(2.1, width / count * 0.6)
    for level in range(6):
        h = level * 3.3
        if level and edge in (2, 4):
            m.box(0, -0.33, h - 0.09, width - 0.08, 0.72, 0.22, C['stone'])
        for i in range(count):
            x = width * ((i + 0.5) / count - 0.5)
            m.box(x, -0.21, h + 0.80, w + 0.42, 0.47, 0.14, C['stoneCool'])
            if detail:
                strip(m, x, -0.33, h + 2.31, w, 0.05, C['white'])
                if level < 2:
                    grille(m, x, -0.38, h + 1.85, w, 1.8, C)
                elif edge in (1, 3) and i == 1:
                    condenser(m, x, -0.25, h + 0.44, C)
    if detail and count > 1:
        m.cylinder(
            width / count - width / 2, -0.11, 9.76, 0.076, 19.34, C['paleRoof'], 8
        )


def court_floor(inner, C, detail):
    # Origin at the SW end of the long inner wall. The 2025 ortho resolves
    # the stepped outline but not the shaded floor. Keep the central turf.
    m = Mesh()
    width = math.dist(inner[2], inner[3])
    depth = math.dist(inner[3], inner[4])
    notch = math.dist(inner[0], inner[1])
    west, east = 1.55, width - 1.92
    south, north = 1.52, depth - 1.84

    def slab(left, right, low, high, top, finish):
        m.box(
            (left + right) / 2,
            (low + high) / 2,
            (top - 0.03) / 2,
            right - left,
            high - low,
            top + 0.03,
            C[finish],
        )

    # The east and south porch axes meet the NE turn and the east walk.
    # The west paving follows the extra 3 m of the NW recess.
    slab(-0.03, width + 0.03, -0.03, south, 0.13, 'path')
    slab(-notch - 0.03, width + 0.03, north, depth + 0.03, 0.13, 'path')
    slab(-0.03, west, south, north, 0.13, 'path')
    slab(east, width + 0.03, south, north, 0.13, 'path')
    slab(
        -notch - 0.03,
        -0.03,
        depth - math.dist(inner[4], inner[5]) - 0.03,
        north,
        0.13,
        'path',
    )

    for y in (south, north):
        slab(west - 0.09, east + 0.09, y - 0.09, y + 0.09, 0.19, 'stoneCool')
    for x in (west, east):
        slab(x - 0.09, x + 0.09, south + 0.09, north - 0.09, 0.19, 'stoneCool')

    # Low planting only at the margins. The released lawn rises by 8 cm
    # towards the north, so the foliage bases extend below the lowest sample.
    for x, y, dx, dy, count in (
        (2.76, 2.75, 0, 0.84, 5),
        (3.35, north - 1.17, 0.91, 0, 6),
        (east - 1.20, north - 1.26, 0, -0.92, 4),
        (east - 1.16, south + 1.18, -0.87, 0, 5),
    ):
        for i in range(count):
            angle = 2.4 * i + x
            a = x + i * dx + 0.19 * math.cos(angle)
            b = y + i * dy + 0.19 * math.sin(angle)
            r = 0.61 + 0.10 * math.sin(2.3 * i + x)
            h = 0.50 + 0.12 * math.cos(1.8 * i + y)
            leaf = C['leaf2' if i % 3 else 'leaf']
            sides = 8 if detail else 5
            m.cylinder(a, b, h / 2 - 0.02, r * 0.76, h, leaf, sides, topr=r)
            m.cylinder(a, b, h + 0.08, r, 0.22, leaf, sides, topr=r * 0.48)
            if detail:
                m.cylinder(
                    a - 0.38 * math.sin(angle),
                    b + 0.38 * math.cos(angle),
                    h + 0.07,
                    r * 0.66,
                    0.32,
                    C['leaf2'],
                    7,
                    topr=r * 0.21,
                )
    return m


def add_wings(m, rings, z, C, detail):
    outer, inner = rings
    for edge in (0, 1, 2, 3, 4, 6, 7):
        frame = wall_frame(outer, edge)
        width = frame[3]
        wall = Mesh()
        if edge in (0, 2, 7):
            facing(wall, width, C, detail, 6)
            if edge != 7:
                for level in range(6):
                    for side in (-1, 1):
                        sash(
                            wall,
                            side * width / 4,
                            -0.16,
                            level * 3.3 + 1.86,
                            1.72,
                            0.91 if edge == 0 else 1.85,
                            2,
                            C,
                            detail,
                            bars=level < 2,
                        )
        else:
            build = {1: north_range, 3: north_end, 4: east, 6: west}[edge]
            build(wall, width, C, detail)
        attach(m, wall, frame, z)
    for edge in range(len(inner) - 1):
        x, y, angle, width = wall_frame(inner, edge)
        wall = Mesh()
        court(wall, width, edge, C, detail)
        attach(m, wall, (x, y, angle + math.pi, width), z)
    _, _, angle, width = wall_frame(inner, 2)
    attach(m, court_floor(inner, C, detail), (*inner[2], angle, width), z)
