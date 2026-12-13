"""Guangxi University Auditorium (1954), refined from frontal photos and aerial imagery.

Dimensions are a proportional reconstruction inside the mapped OSM outline, not a
survey. Local axes are +X east and +Y north; the portico faces south, as mapped.
"""

import json
import math
import sys
from functools import lru_cache
from pathlib import Path

from building_finishes import rgb
from geometry import Mesh, material

FINISHES = [
    ('auditoriumGranite', '#a9aba8', 0.9, 0),
    ('auditoriumStone', '#d8cfbb', 0.85, 0),
    ('auditoriumBase', '#8f918e', 0.92, 0),
    ('auditoriumRoof', '#c9cbc5', 0.6, 0.2),
    ('auditoriumFlat', '#5c6061', 0.85, 0),
    ('auditoriumFrame', '#5f2c26', 0.6, 0),
]

# Heights above the local datum, in metres.
PODIUM = 2.0
COURSES = (5.3, 8.4)
BLOCK_TOP = 12.5
EAVE = 13.75
RIDGE = 18.5
COLUMN_TOP = 12.3
APEX = 16.6
WINDOWS = ((2.7, 4.2), (5.65, 7.55), (8.85, 10.75))
BAY = 2.86
COPING = BLOCK_TOP + 0.03
STEP_RUN = 4.2
FOOT = 0.5


@lru_cache(maxsize=1)
def front_ground():
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / 'scripts'))
    from terrain_elevation import make_elevation

    return make_elevation(json.loads((root / 'public/data/terrain.json').read_text()))


def auditorium(l, b, z, C, detail=True):
    for name, color, rough, metal in FINISHES:
        if name not in C:
            C[name] = material(name, rgb(color), rough, metal)
    m = Mesh()
    xmin, ymin, xmax, ymax = l['bounds']
    cx, cy = (xmin + xmax) / 2, (ymin + ymax) / 2
    axis = cx + 0.3
    # Offsets from the mapped outline: portico front, wing front, hall ends, rear.
    south, north = ymin - cy, ymax - cy
    front, hall_s, hall_n = south + 2.06, south + 10.9, north - 16.6
    outer, hall, portico = 15.0, 12.5, 7.85
    # The mapped datum is flattened under the footprint only. The ground at the
    # foot of the steps is higher and rises to the east, so the podium sits on
    # the highest ground along that edge and no tread is buried. Podium and
    # lowest step carry on below the datum to close the gap where it is lower.
    ground = front_ground()
    step_front = cy + south - 0.3 - STEP_RUN
    lift = max(ground(axis + u, step_front) for u in range(-16, 17, 2)) - z
    z += lift
    foot = -lift - FOOT
    granite, stone, base = (
        C['auditoriumGranite'],
        C['auditoriumStone'],
        C['auditoriumBase'],
    )
    white, glass, frame = C['white'], C['glass'], C['auditoriumFrame']
    roof, flat = C['auditoriumRoof'], C['auditoriumFlat']

    def block(u0, u1, v0, v1, h0, h1, mat, bottom=False):
        u0, u1 = sorted((u0, u1))
        m.box(
            axis + (u0 + u1) / 2,
            cy + (v0 + v1) / 2,
            z + (h0 + h1) / 2,
            u1 - u0,
            v1 - v0,
            h1 - h0,
            mat,
            bottom=bottom,
        )

    def quad(points, mat):
        m.face([(axis + u, cy + v, z + h) for u, v, h in points], mat)

    def prism(profile, v0, v1, mat):
        """Extrude a profile that is counter-clockwise seen from the south."""
        quad([(u, v0, h) for u, h in profile], mat)
        quad([(u, v1, h) for u, h in reversed(profile)], mat)
        for i, (u, h) in enumerate(profile):
            n, k = profile[(i + 1) % len(profile)]
            quad([(u, v0, h), (u, v1, h), (n, v1, k), (n, v0, k)], mat)

    def panel(face, plane, t, h0, h1, width, mat, proud=0.05):
        """Thin slab on a wall: 's'/'n' walls run along u, 'e'/'w' walls along v."""
        a, b = t - width / 2, t + width / 2
        if face == 's':
            block(a, b, plane - proud, plane + 0.02, h0, h1, mat)
        elif face == 'n':
            block(a, b, plane - 0.02, plane + proud, h0, h1, mat)
        elif face == 'e':
            block(plane - 0.02, plane + proud, a, b, h0, h1, mat)
        else:
            block(plane - proud, plane + 0.02, a, b, h0, h1, mat)

    def window(face, plane, t, h0, h1, width, sill=False):
        if not detail:
            panel(face, plane, t, h0, h1, width, glass)
            return
        panel(face, plane, t, h0, h1, width, frame)
        panel(face, plane, t, h0 + 0.1, h1 - 0.1, width - 0.2, glass, 0.07)
        panel(face, plane, t, h0 + 0.1, h1 - 0.1, 0.07, frame, 0.09)
        mid = (h0 + h1) / 2
        panel(face, plane, t, mid - 0.035, mid + 0.035, width - 0.2, frame, 0.09)
        if sill:
            panel(face, plane, t, h0 - 0.14, h0, width + 0.3, white, 0.12)

    def disc(u, v, h, r, mat, n=14):
        m.face(
            [
                (
                    axis + u + r * math.cos(math.tau * k / n),
                    cy + v,
                    z + h + r * math.sin(math.tau * k / n),
                )
                for k in range(n)
            ],
            mat,
        )

    def column(u, v):
        x, y = axis + u, cy + v
        shaft_top = COLUMN_TOP - 1.25
        if not detail:
            m.cylinder(
                x,
                y,
                z + (PODIUM + shaft_top) / 2,
                0.56,
                shaft_top - PODIUM,
                stone,
                8,
                topr=0.43,
            )
            m.cylinder(x, y, z + COLUMN_TOP - 0.625, 0.43, 1.25, stone, 8, topr=0.66)
            return
        block(u - 0.72, u + 0.72, v - 0.72, v + 0.72, PODIUM, PODIUM + 0.28, white)
        m.cylinder(x, y, z + PODIUM + 0.38, 0.68, 0.2, white, 16)
        m.cylinder(x, y, z + PODIUM + 0.54, 0.58, 0.12, white, 16)
        m.cylinder(x, y, z + PODIUM + 0.65, 0.62, 0.1, white, 16)
        # Twenty flutes give the shaft its vertical shadow lines in close views.
        rings = []
        for h, r in ((PODIUM + 0.7, 0.5), (shaft_top, 0.43)):
            rings.append(
                [
                    (
                        x
                        + (r if k % 2 == 0 else r - 0.045)
                        * math.cos(math.tau * k / 40),
                        y
                        + (r if k % 2 == 0 else r - 0.045)
                        * math.sin(math.tau * k / 40),
                        z + h,
                    )
                    for k in range(40)
                ]
            )
        for k in range(40):
            j = (k + 1) % 40
            m.face([rings[0][k], rings[0][j], rings[1][j], rings[1][k]], stone)
        m.cylinder(x, y, z + COLUMN_TOP - 0.775, 0.43, 0.95, stone, 16, topr=0.66)
        block(
            u - 0.68,
            u + 0.68,
            v - 0.68,
            v + 0.68,
            COLUMN_TOP - 0.3,
            COLUMN_TOP,
            stone,
            True,
        )

    # Podium, with the terrace that carries the portico and the full-width steps.
    block(-outer, outer, front, hall_s, foot, PODIUM, base)
    block(-hall, hall, hall_s, hall_n, foot, PODIUM, base)
    block(-outer, outer, hall_n, north, foot, PODIUM, base)
    block(-16.3, 16.3, south - 0.3, front, foot, PODIUM, base)
    count = 14 if detail else 3
    for i in range(count):
        block(
            -16.3,
            16.3,
            south - 0.3 - STEP_RUN * (count - i) / count,
            south - 0.3,
            foot if i == 0 else PODIUM * i / count,
            PODIUM * (i + 1) / count,
            base,
        )

    # Masses: corner wings, lobby behind the portico, auditorium hall, north block.
    for side in (-1, 1):
        a, b = sorted((side * portico, side * outer))
        if detail:
            block(a, b, front, hall_s, PODIUM, BLOCK_TOP - 0.25, granite)
            for u0, u1, v0, v1 in (
                (a, b, front, front + 0.3),
                (a, b, hall_s - 0.3, hall_s),
                (a, a + 0.3, front + 0.3, hall_s - 0.3),
                (b - 0.3, b, front + 0.3, hall_s - 0.3),
            ):
                block(u0, u1, v0, v1, BLOCK_TOP - 0.25, BLOCK_TOP, granite)
            level = BLOCK_TOP - 0.24
        else:
            block(a, b, front, hall_s, PODIUM, BLOCK_TOP, granite)
            level = BLOCK_TOP + 0.02
        quad(
            [
                (a + 0.3, front + 0.3, level),
                (b - 0.3, front + 0.3, level),
                (b - 0.3, hall_s - 0.3, level),
                (a + 0.3, hall_s - 0.3, level),
            ],
            flat,
        )
    # The hall walls and gables stop on the roof plane, so no slit opens under the eaves.
    wall_top = EAVE - 0.15 + (RIDGE - EAVE + 0.15) * 0.5 / (hall + 0.5)
    block(-portico, portico, front, hall_s, PODIUM, EAVE, granite)
    block(-hall, hall, hall_s, hall_n, PODIUM, wall_top, granite)
    block(-outer, outer, hall_n, north, PODIUM, BLOCK_TOP, granite)

    # North block: low hip roof with an east-west ridge.
    over = 0.4
    depth = north - hall_n + 2 * over
    rise = depth / 2 * math.tan(math.radians(10))
    ridge = outer + over - depth / 2
    mid = (hall_n + north) / 2
    sw, se = (
        (-outer - over, hall_n - over, BLOCK_TOP),
        (outer + over, hall_n - over, BLOCK_TOP),
    )
    ne, nw = (
        (outer + over, north + over, BLOCK_TOP),
        (-outer - over, north + over, BLOCK_TOP),
    )
    pw, pe = (-ridge, mid, BLOCK_TOP + rise), (ridge, mid, BLOCK_TOP + rise)
    quad([sw, se, pe, pw], flat)
    quad([se, ne, pe], flat)
    quad([ne, nw, pw, pe], flat)
    quad([nw, sw, pw], flat)

    # Hall: gable roof whose ridge runs north-south between the two gable walls.
    eave = EAVE - 0.15
    vs, vn = hall_s - 0.4, hall_n + 0.4
    quad(
        [
            (-hall - 0.5, vs, eave),
            (0, vs, RIDGE),
            (0, vn, RIDGE),
            (-hall - 0.5, vn, eave),
        ],
        roof,
    )
    quad(
        [
            (hall + 0.5, vs, eave),
            (hall + 0.5, vn, eave),
            (0, vn, RIDGE),
            (0, vs, RIDGE),
        ],
        roof,
    )
    quad(
        [(-hall, hall_s, wall_top), (hall, hall_s, wall_top), (0, hall_s, RIDGE)],
        granite,
    )
    quad(
        [(hall, hall_n, wall_top), (-hall, hall_n, wall_top), (0, hall_n, RIDGE)],
        granite,
    )

    # Portico: six giant-order columns, entablature, pediment and gable roof.
    for i in range(6):
        column((i - 2.5) * BAY, south + 1.0)
    block(-7.45, 7.45, south + 0.3, front, COLUMN_TOP, EAVE - 0.6, stone)
    block(-portico, portico, south - 0.2, front, EAVE - 0.6, EAVE, stone, True)
    quad(
        [
            (-portico, south + 0.25, EAVE),
            (portico, south + 0.25, EAVE),
            (0, south + 0.25, APEX - 0.5),
        ],
        white,
    )
    for side in (-1, 1):
        prism(
            [
                (0, APEX - 0.5),
                (side * portico, EAVE - 0.5),
                (side * portico, EAVE),
                (0, APEX),
            ],
            south - 0.2,
            south + 0.6,
            stone,
        )
    quad(
        [
            (-portico - 0.05, south - 0.25, EAVE),
            (0, south - 0.25, APEX + 0.15),
            (0, hall_s, APEX + 0.15),
            (-portico - 0.05, hall_s, EAVE),
        ],
        roof,
    )
    quad(
        [
            (portico + 0.05, south - 0.25, EAVE),
            (portico + 0.05, hall_s, EAVE),
            (0, hall_s, APEX + 0.15),
            (0, south - 0.25, APEX + 0.15),
        ],
        roof,
    )

    # South facade: three window columns on each wing, doors and windows in the five bays.
    for side in (-1, 1):
        for u in (9.1, 10.9, 12.8):
            for h0, h1 in WINDOWS:
                window('s', front, side * u, h0, h1, 1.0, sill=True)
    for i in range(5):
        u = (i - 2) * BAY
        panel('s', front, u, PODIUM, 4.4, 1.6, frame, 0.08)
        window('s', front, u, 5.65, 7.55, 1.45)
        window('s', front, u, 8.85, 10.75, 1.45)
        if detail:
            panel('s', front, u, PODIUM, 4.6, 2.0, white, 0.04)
            panel('s', front, u, 3.85, 4.3, 1.4, glass, 0.1)
            panel('s', front, u, 7.85, 8.1, 1.4, white, 0.08)
            disc(u, front - 0.06, 4.9, 0.3, white)

    # Hall flanks: eight pilaster bays with tall upper windows; east side entrance.
    bay = (hall_n - hall_s) / 8
    for face, side in (('e', 1), ('w', -1)):
        for i in range(1, 8):
            window(face, side * hall, hall_s + (i + 0.5) * bay, 10.2, 12.9, 2.2)
        if detail:
            for i in range(9):
                v = min(max(hall_s + i * bay, hall_s + 0.35), hall_n - 0.35)
                panel(face, side * hall, v, PODIUM, EAVE - 0.6, 0.7, granite, 0.15)
            panel(
                face,
                side * hall,
                (hall_s + hall_n) / 2,
                EAVE - 0.6,
                EAVE,
                hall_n - hall_s + 0.4,
                stone,
                0.3,
            )
    entrance = hall_s + 5.5 * bay
    panel('e', hall, entrance, PODIUM, 4.4, 1.8, frame)
    block(hall, hall + 1.8, entrance - 1.8, entrance + 1.8, 4.8, 5.05, stone, True)

    # Corner wings and north block: three window rows on the shared storey levels.
    # The far level keeps only the front and the tall hall windows.
    if detail:
        for face, side in (('e', 1), ('w', -1)):
            for v in (
                front + 2.2,
                front + 6.5,
                hall_n + 2.8,
                hall_n + 8.4,
                hall_n + 14.0,
            ):
                for h0, h1 in WINDOWS:
                    window(face, side * outer, v, h0, h1, 1.0, sill=True)
        for u in (-13.4, -8.04, -2.68, 2.68, 8.04, 13.4):
            for h0, h1 in WINDOWS:
                window('n', north, u, h0, h1, 1.0, sill=True)
        for h in COURSES:
            block(-outer, outer, front - 0.08, front + 0.02, h - 0.12, h + 0.12, white)
            block(-outer, outer, north - 0.02, north + 0.08, h - 0.12, h + 0.12, white)
            for side in (-1, 1):
                block(
                    side * outer - 0.08,
                    side * outer + 0.08,
                    front,
                    hall_s,
                    h - 0.12,
                    h + 0.12,
                    white,
                )
                block(
                    side * outer - 0.08,
                    side * outer + 0.08,
                    hall_n,
                    north,
                    h - 0.12,
                    h + 0.12,
                    white,
                )
        for side in (-1, 1):
            for u, width in ((14.55, 0.9), (11.85, 0.5), (10.0, 0.5), (8.25, 0.6)):
                block(
                    side * u - width / 2,
                    side * u + width / 2,
                    front - 0.1,
                    front + 0.02,
                    PODIUM,
                    BLOCK_TOP - 0.5,
                    granite,
                )
            block(
                side * portico,
                side * outer + 0.2,
                front - 0.25,
                front + 0.3,
                BLOCK_TOP - 0.5,
                COPING,
                stone,
                True,
            )
            block(
                side * outer - 0.3,
                side * outer + 0.2,
                front - 0.25,
                hall_s + 0.2,
                BLOCK_TOP - 0.5,
                COPING,
                stone,
                True,
            )
            block(
                side * outer - 0.3,
                side * outer + 0.2,
                hall_n - 0.2,
                north + 0.2,
                BLOCK_TOP - 0.5,
                COPING,
                stone,
                True,
            )
        block(
            -outer - 0.2,
            outer + 0.2,
            north - 0.3,
            north + 0.2,
            BLOCK_TOP - 0.5,
            COPING,
            stone,
            True,
        )
        for u in (-10.72, -5.36, 0, 5.36, 10.72):
            panel('n', north, u, PODIUM, BLOCK_TOP - 0.5, 0.6, granite, 0.12)
        # Dentils under the portico cornice and the pediment relief.
        for i in range(40):
            u = -7.3 + i * 14.6 / 39
            block(
                u - 0.1,
                u + 0.1,
                south + 0.12,
                south + 0.3,
                EAVE - 0.8,
                EAVE - 0.6,
                stone,
                True,
            )
        disc(0, south + 0.2, EAVE + 1.05, 0.7, stone, 18)
        for side in (-1, 1):
            block(
                side * 1.1,
                side * 4.6,
                south + 0.17,
                south + 0.25,
                EAVE + 0.5,
                EAVE + 0.85,
                stone,
            )
    return m
