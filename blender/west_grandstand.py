"""West-facing track pavilion. Roof plan is mapped, elevations estimated from GXU photos.

The 2026 front elevation shows painted concrete terraces, a flared fascia,
two round columns and an open steel grid. Bilibili BV1FN411x7B3 (00:17–00:21)
and BV16x421S7v2 (05:44, 11:34) supply the wing profiles and rear passage.
Tread dimensions and concealed elevations are estimates in metres.
"""

import math

from building_finishes import rgb
from geometry import Mesh, material
from west_grandstand_data import (
    FIXTURE_HEIGHT,
    NORTH_EXTENSION,
    PARAPET_HEIGHT,
    SOUTH_EXTENSION,
    track_contacts,
)
from west_sport_courts import ApproachStrip


def finish_palette(colors):
    for name, swatch, roughness in [
        ('standCrimson', '#cb4650', 0.83),
        ('standColumn', '#bb393c', 0.65),
        ('standSteel', '#39343a', 0.65),
        ('standRender', '#aebcc4', 0.89),
        ('standRoof', '#686e70', 0.94),
        ('standMasonry', '#80817c', 0.95),
        ('standLamp', '#fff1ca', 0.53),
    ]:
        if name not in colors:
            colors[name] = material(name, rgb(swatch), roughness)


def roof_shell(depth, width, colors, detail):
    m = Mesh()

    # The parapet flares on all four sides. A recessed dark roof is visible from above.
    def ring(inset, height):
        x, y = depth / 2 - inset, width / 2 - inset
        return [(-x, -y, height), (x, -y, height), (x, y, height), (-x, y, height)]

    rings = [
        ring(1.18, 9.18),
        ring(0, PARAPET_HEIGHT),
        ring(0.20, PARAPET_HEIGHT),
        ring(0.20, 11.24),
    ]
    m.face(rings[0][::-1], colors['white'])
    for outer, inner in zip(rings, rings[1:]):
        for i in range(4):
            j = (i + 1) % 4
            m.face([outer[i], outer[j], inner[j], inner[i]], colors['white'])
    m.face(rings[-1], colors['standRoof'])
    for i in range(-2, 3):
        m.box(
            i * depth * 0.146, 0, 11.33, 0.20, width * 0.73, 0.18, colors['standSteel']
        )
    for sign in (-1, 1):
        m.box(
            0,
            sign * width * 0.427,
            11.32,
            depth - 0.42,
            width * 0.125,
            0.16,
            colors['standRoof'],
        )
    if detail:
        for y in (-width * 0.395, width * 0.395):
            m.box(-depth / 2 + 0.42, y, 11.64, 0.13, 0.10, 0.80, colors['metal'])
            m.box(
                -depth / 2 + 0.42,
                y,
                FIXTURE_HEIGHT - 0.15,
                0.19,
                0.43,
                0.30,
                colors['dark'],
            )
    return m


def lattice(mesh, start, end, panels, colors, detail):
    x, y = start
    dx, dy = ((b - a) / panels for a, b in zip(start, end))
    metal = colors['standSteel']
    for h in (8.54, 9.13):
        mesh.line((x, y, h), (*end, h), 0.063, metal, 6)
    for i in range(panels):
        a, b = x + i * dx, y + i * dy
        mid = (a + dx / 2, b + dy / 2, 9.13)
        mesh.line((a, b, 8.54), mid, 0.039, metal, 4)
        mesh.line(mid, (a + dx, b + dy, 8.54), 0.039, metal, 4)
        if detail:
            mesh.line((a, b, 8.54), (a, b, 9.13), 0.036, metal, 4)


def soffit(depth, width, colors, detail):
    m = Mesh()
    lx, ly = depth / 2 - 1.55, width / 2 - 1.60
    for i in range(6):
        x = -lx + i * 2 * lx / 5
        lattice(m, (x, -ly), (x, ly), 16 if detail else 8, colors, detail)
    for i in range(7):
        y = -ly + i * 2 * ly / 6
        lattice(m, (-lx, y), (lx, y), 10 if detail else 5, colors, detail)
    column_x = -depth / 2 + 3.32
    m.box(column_x, 0, 8.83, 0.40, width * 0.71, 0.70, colors['standSteel'])
    if detail:
        for x in (-lx * 0.60, lx * 0.20, lx):
            for y in (-ly * 2 / 3, 0, ly * 2 / 3):
                m.cylinder(x, y, 8.43, 0.028, 0.28, colors['metal'], 8)
                m.cylinder(x, y, 8.22, 0.22, 0.16, colors['standSteel'], 16, 0.085)
                m.cylinder(x, y, 8.13, 0.19, 0.025, colors['standLamp'], 16)
    return m


def column_bands(mesh, x, y, radius, z, colors):
    # Scalloped white bands visible at the foot and capital of the red piers.
    for layer in range(3):
        for i in range(84):
            points = []
            for j in (i, i + 1):
                a = math.tau * j / 84
                h = z + layer * 0.105 + 0.13 * abs(math.sin(7 * a + layer * 0.55))
                points.append((x + radius * math.cos(a), y + radius * math.sin(a), h))
            a, b = points
            mesh.face(
                [a, b, (*b[:2], b[2] + 0.031), (*a[:2], a[2] + 0.031)], colors['white']
            )


def pavilion(depth, width, colors, detail):
    m = Mesh()
    half = width * 0.405
    rear = depth / 2 - 1.40
    front = -depth / 2 + 1.22
    deck = 1.32
    m.box(
        (front + rear) / 2,
        0,
        (deck - 0.15) / 2,
        rear - front,
        half * 2,
        deck + 0.15,
        colors['stoneCool'],
    )

    # The central apron bows towards the track. Two short flights meet its corners.
    def apron_x(y):
        return front - 1.05 * (1 - (y / half) ** 2)

    stone = colors['stoneCool']
    for i in range(16):
        y0, y1 = (half * (j / 8 - 1) for j in (i, i + 1))
        a, b = apron_x(y0), apron_x(y1)
        top = [(a, y0, deck), (front, y0, deck), (front, y1, deck), (b, y1, deck)]
        m.face(list(dict.fromkeys(top)), stone)
        m.face([(a, y0, deck), (b, y1, deck), (b, y1, -0.15), (a, y0, -0.15)], stone)
    for sign in (-1, 1):
        center = sign * half * 0.81
        y0, y1 = center - 0.68, center + 0.68
        for step in range(5):
            top = deck - (5 - step) * 0.15
            front_offset = 0.36 * (5 - step)
            a, b = apron_x(y0) - front_offset, apron_x(y1) - front_offset
            corners = [(a, y0), (a + 0.38, y0), (b + 0.38, y1), (b, y1)]
            m.face([(x, y, top) for x, y in corners], stone)
            for j in (0, 2, 3):
                c, d = corners[j], corners[(j + 1) % 4]
                m.face([(*c, 0.32), (*d, 0.32), (*d, top), (*c, top)], stone)
    m.box(
        rear - 0.24,
        0,
        (9.18 + deck) / 2,
        0.48,
        width * 0.73 - 6.60,
        9.18 - deck,
        colors['stoneCool'],
    )
    for sign in (-1, 1):
        y = sign * width * 0.335
        x = front + 2.1
        m.cylinder(
            x, y, (8.59 + deck) / 2, 0.49, 8.59 - deck, colors['standColumn'], 32
        )
        m.cylinder(x, y, 8.54, 0.55, 0.22, colors['standRender'], 24)
        if detail:
            for h in (deck + 0.05, 8.04):
                column_bands(m, x, y, 0.495, h, colors)
        # Projecting side rooms frame a recessed neutral backdrop.
        y = sign * (width * 0.365 - 1.65)
        wall_x = rear - 4.5
        m.box(
            rear - 2.25,
            y,
            (9.18 + deck) / 2,
            4.5,
            3.30,
            9.18 - deck,
            colors['standRender'],
        )
        m.box(wall_x - 0.026, y, 4.55, 0.06, 0.78, 1.30, colors['metal'])
        m.box(wall_x - 0.067, y, 4.55, 0.03, 0.65, 1.18, colors['dark'])
        if detail:
            for j in (-1, 0, 1):
                m.box(
                    wall_x - 0.095,
                    y + 0.18 * j,
                    4.55,
                    0.035,
                    0.026,
                    1.18,
                    colors['white'],
                )
            m.box(wall_x - 0.095, y, 4.55, 0.035, 0.68, 0.035, colors['white'])
    return m


def rostrum(colors, detail):
    """The same long panelled desk appears in the 2020, 2025 and 2026 front views."""
    mesh = Mesh()
    deck = 1.32
    for x, y, z, depth, width, height in [
        (0.50, 0, 0.12, 0.66, 12.64, 0.24),
        (0.45, 0, 0.54, 0.76, 12.86, 0.84),
        (0.45, 0, 1.00, 0.90, 13.00, 0.10),
    ]:
        mesh.box(x, y, deck + z, depth, width, height, colors['wood'])
    if detail:
        for j in range(8):
            mesh.box(
                0.045, (j - 3.5) * 1.60, deck + 0.52, 0.06, 1.54, 0.62, colors['wood']
            )
    return mesh


# Rear edge of the last tread, upper landing and clear passage, in local metres.
TREAD_FRONT, TREAD_DEPTH, ROWS = -4.75, 0.75, 7
UPPER_LANDING, PASSAGE_WIDTH = 0.85, 2.80
PASSAGE_START = TREAD_FRONT + ROWS * TREAD_DEPTH + UPPER_LANDING


def north_passage_height(x):
    # Two-percent crossfall towards the stand. x is measured east from the rear wall.
    return 0.42 + (x - PASSAGE_WIDTH) * 0.02


class NorthPassageBed(ApproachStrip):
    """Support the paved strip and feather it into the adjoining tennis embankment."""

    def __init__(self, stand, elevation):
        west, south, east, north = stand['bounds']
        self.start = (west + east) / 2 + PASSAGE_START
        self.elevation = elevation
        inner = (south + north) / 2 + (north - south) * 0.442
        outer = north + NORTH_EXTENSION
        end = self.start + PASSAGE_WIDTH
        super().__init__(
            (self.start - 1.4, inner - 2, end + 4.8, outer + 4),
            (self.start, inner, end, outer),
            elevation,
        )

    def height(self, x, y, original):
        offset = min(PASSAGE_WIDTH, max(0, x - self.start))
        soil = self.elevation + north_passage_height(offset) - 0.035
        return original + self.weight(x, y) * (soil - original)


def terraces(width, side, colors, detail):
    mesh = Mesh()
    inner = width * 0.442
    outer = width / 2 + (NORTH_EXTENSION if side > 0 else SOUTH_EXTENSION)
    cheek = 0.34
    center = side * (inner + outer) / 2
    length = outer - inner - 2 * cheek
    front, tread, rise, base = TREAD_FRONT, TREAD_DEPTH, 0.34, 0.96
    rows, landing = ROWS, UPPER_LANDING
    mesh.box(
        front + rows * tread / 2,
        center,
        (base - 0.15) / 2,
        rows * tread,
        outer - inner,
        base + 0.15,
        colors['standMasonry'],
    )
    # The masonry courses and staggered joints are visible from the track.
    if detail:
        for course in range(3):
            y = inner
            while y < outer:
                end = min(outer, y + (0.52 if y == inner and course % 2 else 1.04))
                mesh.box(
                    front - 0.022,
                    side * (y + end) / 2,
                    0.17 + course * 0.31,
                    0.05,
                    end - y - 0.018,
                    0.29,
                    colors['standMasonry'],
                )
                y = end
    red = colors['standCrimson']
    for row in range(rows):
        x = front + row * tread
        h = base + (row + 1) * rise
        # Only the exposed riser, tread and two end faces are needed.
        mesh.face(
            [
                (x, center + length / 2, h - rise),
                (x, center - length / 2, h - rise),
                (x, center - length / 2, h),
                (x, center + length / 2, h),
            ],
            red,
        )
        y0, y1 = center - length / 2, center + length / 2
        mesh.face([(x, y0, h), (x + tread, y0, h), (x + tread, y1, h), (x, y1, h)], red)
        for y in (y0, y1):
            face = [(x, y, base), (x + tread, y, base), (x + tread, y, h), (x, y, h)]
            mesh.face(face if y == y0 else face[::-1], red)
        # Three neighbouring strokes step in towards the pavilion on the higher rows.
        # The south wing also has a chain of paired chequers.
        if row in range(1, 7):
            north = (9.5, 12.55, 15.60, 20.0)
            south = (9.55, 12.35, 15.25, 19.35, 22.2)
            for index, offset in enumerate(north if side > 0 else south):
                stroke = inner + offset - 0.30 * (row - 3)
                fork = index % 3 != 1 and 1 < row < 6
                stripes = (0, 0.49) if fork else (0,)
                for shift in stripes:
                    y = side * (stroke + shift)
                    cap = row in (1, 6)
                    half = 0.32 if cap else 0.18
                    tip = side * (0.16 if cap else 0.02)
                    mesh.face(
                        [
                            (x - 0.008, y + half, h - rise),
                            (x - 0.008, y - half, h - rise),
                            (x - 0.008, y - half - tip, h),
                            (x - 0.008, y + half - tip, h),
                        ],
                        colors['white'],
                    )
                    mesh.face(
                        [
                            (x, y - half - tip, h + 0.008),
                            (x + 0.30, y - half - tip, h + 0.008),
                            (x + 0.30, y + half - tip, h + 0.008),
                            (x, y + half - tip, h + 0.008),
                        ],
                        colors['white'],
                    )
    # Both ends have a stepped cheek, with a short projecting return at the rear.
    back = front + rows * tread
    for offset in (inner + cheek / 2, outer - cheek / 2):
        y = side * offset
        for row in range(rows):
            top = base + (row + 1) * rise + 0.30
            mesh.box(
                front + (row + 0.5) * tread,
                y,
                (base + top) / 2,
                tread,
                cheek,
                top - base,
                red,
            )
        mesh.box(
            back + landing / 2,
            y,
            (h + 0.68 - 0.15) / 2,
            landing,
            cheek,
            h + 0.68 + 0.15,
            red,
        )
        mesh.box(back + landing + 0.21, y, h + 0.12, 0.42, cheek, 1.12, red)
    mesh.box(
        back + landing / 2,
        center,
        (h - 0.15) / 2,
        landing,
        length,
        h + 0.15,
        colors['standRender'],
    )
    mesh.box(
        back + landing - 0.11, center, h + 0.34, 0.22, length, 0.68, colors['white']
    )

    aisle_y = side * (inner - 0.49)
    for step in range(4):
        top = 0.42 + (step + 1) * (base - 0.42) / 4
        mesh.box(
            front - (3.5 - step) * 0.32,
            aisle_y,
            (top + 0.32) / 2,
            0.32,
            0.98,
            top - 0.32,
            colors['stoneCool'],
        )
    for step in range(2 * rows):
        top = base + (step + 1) * rise / 2
        mesh.box(
            front + (step + 0.5) * tread / 2,
            aisle_y,
            (top - 0.15) / 2,
            tread / 2,
            0.98,
            top + 0.15,
            colors['stoneCool'],
        )

    # The tennis canopy hides the lower pavilion facade in the reverse flyover.
    # The visible passage runs along the exposed rear of each wing.
    start = back + landing
    end = start + PASSAGE_WIDTH
    lo, hi = center - (outer - inner) / 2, center + (outer - inner) / 2
    inner_height = north_passage_height(0) if side > 0 else 0.26
    path = [
        (start, lo, inner_height),
        (end, lo, 0.42),
        (end, hi, 0.42),
        (start, hi, inner_height),
    ]
    mesh.face(path, colors['stoneCool'])
    for i in range(3):
        a, b = path[i], path[i + 1]
        mesh.face([(*a[:2], -0.15), (*b[:2], -0.15), b, a], colors['stoneCool'])
    return mesh


def west_stand(building, z, colors, detail, field):
    finish_palette(colors)
    x0, y0, x1, y1 = building['bounds']
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    depth, width = x1 - x0, y1 - y0
    m = Mesh()
    m.add_part('中央台面、踏步与双圆柱', pavilion(depth, width, colors, detail))
    m.add_part('中央长桌与木饰面', rostrum(colors, detail))
    m.add_part('四面外张的白檐与灰色屋面', roof_shell(depth, width, colors, detail))
    m.add_part('檐下双向钢桁架', soffit(depth, width, colors, detail))
    for side, label in ((1, '北翼'), (-1, '南翼')):
        m.add_part(label + '红白彩绘混凝土阶梯', terraces(width, side, colors, detail))
    m.v = [(cx + x, cy + y, z + h) for x, y, h in m.v]

    # Join the forecourt to the two ends of the mapped eastern straight at its actual grade.
    apron = Mesh()
    front = [
        (x, y, field['elevation'] + 0.435)
        for x, y in track_contacts(building['bounds'], field['ground'])
    ]
    back_x = cx - 4.75
    back = [(back_x, y, z + 0.42) for _, y, _ in front]
    apron.face([front[0], back[0], back[1], front[1]], colors['trackApron'])
    for i in (0, 1):
        a, b = front[i], back[i]
        wall = [a, (*a[:2], z - 0.2), (*b[:2], z - 0.2), b]
        apron.face(wall if i == 0 else wall[::-1], colors['trackApron'])
    apron.face(
        [back[0], (*back[0][:2], z - 0.2), (*back[1][:2], z - 0.2), back[1]],
        colors['trackApron'],
    )
    m.add_part('田径场东直道衔接铺地', apron)
    return m
