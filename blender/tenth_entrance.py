"""South elevation of teaching block 10, measured against its existing glass bays.

Local sources: the university's 思源 booklet (p.34), wide and close views
of the entrance from June 2020. Plaque lettering is below the photo resolution.
"""

import math

from campus_parking import parked_car
from court_surfaces import Deck, Frame, skirt, tree_square
from entry_hardware import Span
from geometry import Mesh
from teaching_ten import ENTRY_BACK, PORTAL, SCREEN, front_y

ALLOY = 'b2b7b4'
EDGE = '828988'
SEAL = '404b4e'
SILL = 'c8c7bd'


def entrance(trim, glass, lights, footprint):
    frame = Span(trim, (-SCREEN, ENTRY_BACK), (SCREEN, ENTRY_BACK))
    # All four leaves sit in a broad stainless steel surround, in front
    # of the structural mullions of the original full-height glass screen.
    for side in (-1, 1):
        frame.box(side * 2.375, 0.156, 1.565, 0.279, 0.206, 2.35, ALLOY)
        frame.box(side * 2.522, 0.189, 1.565, 0.021, 0.16, 2.35, EDGE)
        frame.box(side * 3.24, 0.094, 0.51, 1.39, 0.211, 0.234, '444746')
    frame.box(0, 0.153, 2.764, 5.05, 0.212, 0.393, 'bec0ba')
    frame.box(0, 0.266, 2.576, 5.03, 0.028, 0.039, '656b6a')
    frame.box(0, 0.146, 0.411, 4.49, 0.308, 0.042, EDGE)
    for i in range(4):
        x = (i - 1.5) * 1.125
        for dx in (-0.524, 0.524):
            frame.box(x + dx, 0.21, 1.49, 0.068, 0.081, 2.12, ALLOY)
        for z, h in ((0.513, 0.154), (1.337, 0.061), (2.48, 0.093)):
            frame.box(x, 0.212, z, 0.99, 0.08, h, ALLOY)
        frame.pull(
            x + (0.438 if i % 2 == 0 else -0.438),
            0.25,
            1.415,
            length=0.65,
            finish='caced0',
        )
        frame.box(x, 0.22, 2.516, 0.23, 0.088, 0.062, EDGE)

    # An opaque slab edge behind the intermediate rail. Hinges follow
    # the upper transom spacing in teaching_ten.lobby.
    pitch = 2 * SCREEN / 8
    for i in range(8):
        x = (i - 3.5) * pitch
        frame.box(
            x, 0.049, 3.355, pitch - 0.078, 0.098, 0.534, ('c2c5b9', 'bcbfb4')[i % 2]
        )
        frame.box(x, 0.109, 3.102, pitch - 0.082, 0.018, 0.026, '8d9592')
        frame.bottom_rail(x, 0.164, 3.72, pitch - 0.06, divisions=3, high=0.56)
        if i in (1, 4, 6):
            frame.hinged(
                glass,
                x,
                0.154,
                5.515,
                pitch - 0.118,
                0.793,
                (0.235 if i == 1 else 0.115),
            )
    frame.box(0, 0.166, 4.303, 7.91, 0.061, 0.05, 'c8c9c3')
    for i in range(9):
        x = (i - 4) * pitch
        frame.box(x, 0.105, 5.8, 0.061, 0.061, 0.431, ALLOY)
        frame.box(x, 0.066, 7.819, 0.045, 0.128, 2.384, ALLOY)
    for h in (7.066, 8.383):
        frame.box(0, 0.076, h, 7.866, 0.067, 0.037, ALLOY)

    for s in (-1, 1):
        a = (-PORTAL, front_y(-PORTAL, footprint))
        b = (PORTAL, front_y(PORTAL, footprint))
        jamb = (
            Span(trim, a, (-SCREEN, ENTRY_BACK))
            if s == -1
            else Span(trim, (SCREEN, ENTRY_BACK), b)
        )
        jamb.box(0, 0.038, 0.522, jamb.width, 0.08, 0.272, '777a75')
        jamb.box(0, 0.065, 0.665, jamb.width, 0.044, 0.03, 'b2b2a7')
        if s == -1:
            # Keep the dark plaque and notice cases plain at this scale.
            for x, h, w, high, finish in (
                (0.28, 1.901, 0.626, 0.432, '4a3c33'),
                (0.932, 1.753, 0.448, 0.493, 'dfdfce'),
                (1.569, 1.704, 0.701, 0.906, '346887'),
            ):
                jamb.box(x, 0.036, h, w + 0.042, 0.074, high + 0.04, '757f80')
                jamb.box(x, 0.081, h, w, 0.019, high, finish)
                if w > 0.68:
                    for t in (-0.24, 0.105):
                        jamb.box(x, 0.097, h + t, w * 0.83, 0.019, 0.199, '82a6ad')
        for d in (14.96, 16.86):
            for u in (1.457, 3.405):
                trim.cylinder(u * s, -d, 6.004, 0.107, 0.043, '69675f', 10)
                lights.cylinder(u * s, -d, 5.979, 0.081, 0.016, 'fff6d9', 10)
    for i in range(3):
        y = -20.35 + 0.4 * i
        z = 0.13 * (i + 1)
        trim.box(0, y + 0.023, z, 12.204, 0.062, 0.018, 'b5b6ac')
        trim.box(0, y + 0.091, z + 0.004, 12.151, 0.04, 0.008, '686e6b')
        if i < 2:
            for j in range(1, 10):
                trim.box(
                    (j - 5) * 1.22, y + 0.253, z + 0.004, 0.012, 0.289, 0.008, '656867'
                )


def balcony(trim, footprint):
    # Use exactly the twenty chords of the existing curved concrete lip.
    def rim(x):
        return front_y(x, footprint) - (0.14 + 0.98 * (1 - (x / 8.8) ** 2))

    for i in range(20):
        a, b = (-8.8 + j * 0.88 for j in (i, i + 1))
        face = Span(trim, (a, rim(a)), (b, rim(b)))
        face.box(0, 0.015, 6.088, face.width + 0.004, 0.035, 0.125, 'a29e93')
        face.box(0, 0.013, 6.175, face.width, 0.028, 0.017, '8d8e85')
        face.box(0, 0.01, 6.772, face.width + 0.009, 0.145, 0.058, SILL)
        if i in (3, 7, 12, 16):
            face.box(-face.width / 2, 0.017, 6.47, 0.015, 0.032, 0.54, 'a7a195')
        if i % 3 == 0:
            trim.cylinder(a, rim(a), 6.815, 0.067, 0.051, EDGE, 8)


def southern_wings(trim, glass, footprint):
    # Two angled cheeks and two inward-facing strips on the fan wings.
    for sign in (-1, 1):
        wing = next(p for p in footprint if 9 < sign * p[0] < 10 and -18 < p[1] < -16)
        nose = next(p for p in footprint if 11 < sign * p[0] < 14 and p[1] < -23)
        jamb = (sign * PORTAL, front_y(sign * PORTAL, footprint))
        inner = Span(trim, *((wing, jamb) if sign == -1 else (jamb, wing)))
        end = Span(trim, *((nose, wing) if sign == -1 else (wing, nose)))
        for plane in (inner, end):
            for j in range(6):
                plane.box(
                    0,
                    0.033,
                    0.112 + j * 0.088,
                    plane.width - 0.005,
                    0.074,
                    0.081,
                    ('93958c', 'a4a69e')[j % 2],
                )
            plane.box(0, 0.049, 0.623, plane.width + 0.01, 0.112, 0.059, '93948a')
        # Upper and lower awning sashes; ground-floor metal grilles.
        w = inner.width * 0.72
        for i in range(3):
            sill = 0.95 + i * 3.3
            for dx in (-w * 0.5, w * 0.5):
                inner.box(dx, 0.072, sill + 0.91, 0.066, 0.115, 1.865, ALLOY)
            for z in (sill + 1.284, sill + 1.824):
                inner.box(0, 0.087, z, w, 0.07, 0.056, ALLOY)
            if i == 0:
                inner.bottom_rail(
                    0, 0.162, sill + 0.071, w - 0.015, divisions=13, high=1.181
                )
            if i == 1 or (sign == -1 and i == 0):
                inner.hinged(
                    glass,
                    -sign * w * 0.25,
                    0.14,
                    sill + 1.22,
                    w / 2 - 0.129,
                    1.112,
                    0.341 if i else 0.181,
                )
        # Slender rainwater pipe on the joint beside the splayed wall.
        x = sign * (inner.width * 0.5 - 0.115)
        trim.line(
            inner.xyz(x, 0.136, 0.258), inner.xyz(x, 0.136, 9.955), 0.051, '969890', 8
        )
        for h in (1.02, 4.152, 7.262, 9.787):
            inner.box(x, 0.075, h, 0.157, 0.135, 0.058, '737b78')
        g = end.width * 0.7
        for i in range(3):
            h = i * 3.3
            bottom, top = ((0.85, 3.19), (3.41, 6.49), (6.71, 9.25))[i]
            for z in (bottom, h + 1.76, h + 2.571, top):
                end.box(0, 0.098, z, g, 0.091, 0.057, ALLOY)
            for j in (-3, -1, 1, 3):
                end.box(
                    j * g * 0.124,
                    0.076,
                    (top + bottom) * 0.5,
                    0.04,
                    0.078,
                    top - bottom,
                    '919998',
                )
            if i == 0:
                end.bottom_rail(0, 0.159, 0.921, g - 0.086, divisions=26, high=1.573)
        end.hinged(glass, sign * g * 0.095, 0.145, 2.502, g * 0.175, 0.682, 0.226)


def side_courts(frame, footprint, ground):
    """Tie the two fan walls to the 13.4 m wide original paved approach."""
    paving, fittings, cars = Mesh(), Mesh(), Mesh()
    roots, cycles, wheels = [], [], []
    stone = ('c4bbac', 'c6bdae', 'bdb5a8', 'c5beb3')

    def height(u, v):
        # The first edge of entrance_paving.ten is set lower at the stair.
        ease = min(1.0, max(0.0, (-v - 20.33) / 1.32))
        return ground(*frame.xy(u, v)) + 0.019 + 0.017 * ease

    def piece(side, rows):
        edge = []
        prev = None
        for i, (inner, outer) in enumerate(rows):
            row = []
            for j in range(5):
                r = j * 0.25
                u = side * (inner[0] + r * (outer[0] - inner[0]))
                v = inner[1] + r * (outer[1] - inner[1])
                row.append((u, v, height(u, v)))
            if prev:
                for j in range(4):
                    a, b, c, d = prev[j], row[j], row[j + 1], prev[j + 1]
                    if side < 0:
                        b, d = d, b
                    tint = stone[(i * 7 + j) % 4]
                    paving.face([a, b, c], tint)
                    paving.face([a, c, d], tint)
            edge.append(row[-1])
            prev = row
        outline = list(reversed(edge)) + list(reversed(prev))[1:]
        skirt(fittings, outline if side > 0 else outline[::-1], 0.15)

    for side in (-1, 1):
        x0, y0 = next(p for p in footprint if 9 < side * p[0] < 10 and -18 < p[1] < -16)
        x1, y1 = next(p for p in footprint if 11 < side * p[0] < 14 and p[1] < -23)
        left = front_y(PORTAL * side, footprint)

        def rim(v, x0=x0, x1=x1, y0=y0, y1=y1):
            return abs(x0 + (x1 - x0) * min(1.0, max(0.0, (v - y0) / (y1 - y0))))

        piece(
            side,
            [
                (
                    (PORTAL, left + (-20.33 - left) * r),
                    (rim(y0 + (-20.33 - y0) * r), y0 + (-20.33 - y0) * r),
                )
                for r in (0, 0.5, 1)
            ],
        )
        end = abs(x1)
        rows = [((6.7, v), (rim(v), v)) for v in (-20.33, -21.65, -22.985, y1)]
        rows += [
            ((6.7, v), (end + (11.44 - end) * min(1.0, (v - y1) / (-25.48 - y1)), v))
            for v in (-24.728, -25.48, -26.15, -27.572, -28.973)
        ]
        piece(side, rows)
        pos = side * (10.39 if side < 0 else 10.154)
        v = -26.28 if side < 0 else -26.624
        top = (
            max(height(pos + dx, v + dy) for dx in (-0.6, 0.6) for dy in (-0.6, 0.6))
            + 0.092
        )
        z = tree_square(fittings, pos, v, top, 1.38, 0.24)
        roots.append(frame.tree(pos, v, 5.28 if side < 0 else 5.93, 0, z))

    deck = Deck(paving)
    for side in (-1, 1):
        u = side * 8.335
        parked_car(
            cars,
            wheels,
            deck.height,
            u,
            -21.817,
            math.pi * 0.5 * side + 0.017,
            'blue' if side < 0 else 'pearl',
            hatch=side > 0,
        )
        for d in (20.533, 23.137):
            deck.stripe(
                fittings, (6.74 * side, -d), (10.66 * side, -d), 0.063, 'e4e0d4'
            )
        for i, kind in enumerate((3, 4, 0, 3) if side < 0 else (1, 3, 4, 3)):
            x = side * (8.057 + 0.142 * math.sin(i * 1.55))
            v = -24.092 - 1.156 * i
            angle = (math.pi if side < 0 else 0) + 0.203 * math.cos(i * 2.12)
            cycles.append(deck.parking(frame, x, v, angle, kind))
        # Blue signs face the approaching path, beside the parked cycles.
        u, v = side * 7.097, -25.865
        z = deck.height(u, v)
        fittings.cylinder(u, v, z + 1.118, 0.039, 2.25, '999d94', 8)
        fittings.cylinder(u, v, z + 0.048, 0.105, 0.122, '878a83', 8)
        fittings.box(u, v - 0.059, z + 1.893, 0.807, 0.068, 0.59, 'c2cbca')
        fittings.box(u, v - 0.102, z + 1.893, 0.757, 0.031, 0.54, '2e6289')
        fittings.box(u, v - 0.121, z + 1.819, 0.735, 0.011, 0.017, 'd0dedb')
    seats = [[[*frame.xy(u, v), h] for u, v, h in car] for car in wheels]
    yield (
        'ten-cars',
        '南门 · 扇翼间临停',
        frame.place(cars),
        'roads',
        {'GXU_CarSeats': seats},
    )
    yield (
        'ten-grounds',
        '南门 · 树池、停车线与导向牌',
        frame.place(fittings),
        'roads',
        {'GXU_CourtTrees': roots},
    )
    yield (
        'ten-paving',
        '南门 · 连接扇翼和中轴的两侧铺地',
        frame.place(paving),
        'roads',
        {'GXU_Parking': {'cycles': cycles, 'island': []}},
    )


def landing(z, footprint):
    """Granite from the door sill down to the last straight stair nosing."""
    m = Mesh()
    # Follow both splayed jambs exactly, keeping the joint at the first
    # corner parallel to the door threshold.
    levels = [
        -19.55,
        -19.14,
        -18.69,
        -18.2,
        -17.68,
        -17.12,
        -16.52,
        -15.92,
        -15.32,
        -14.72,
        -14.12,
        -13.9,
    ]
    palette = ('afaea6', 'b4b2aa', 'b1afa8', 'b5b1a9', 'b9b6ae')

    def edge(x, y):
        side = -1 if x < 0 else 1
        first = front_y(PORTAL * side, footprint)
        t = max(0, (y - first) / (ENTRY_BACK - first))
        return (PORTAL + (SCREEN - PORTAL) * t) * side

    prev = None
    for j, y in enumerate(levels):
        l, r = edge(-1, y), edge(1, y)
        row = [(l + (r - l) * k / 14, y, z + 0.399) for k in range(15)]
        if prev:
            for i in range(14):
                a, b, c, d = prev[i], prev[i + 1], row[i + 1], row[i]
                tile = palette[(j * 3 + i * 7 + i // 3) % len(palette)]
                if i in (0, 13) or j in (1, 11):
                    tile = '858985'
                m.face([a, b, c, d], tile)
                if i:
                    m.line(a, d, 0.0055, '787b78', 4)
            if j < 11:
                m.line(row[0], row[-1], 0.0055, '82827c', 4)
        prev = row
    return m


def tenth(scene, b, ground):
    site = b['architecture']
    frame = Frame(*site['origin'], site['angle'])
    trim, glass, lights = Mesh(), Mesh(), Mesh()
    entrance(trim, glass, lights, site['footprint'])
    balcony(trim, site['footprint'])
    southern_wings(trim, glass, site['footprint'])
    for key, name, mesh in (
        ('ten-entrance', '南门 · 钢框门、开启扇、窗栏与弧廊滴水', trim),
        ('ten/glass', '南门 · 外推窗玻璃', glass),
        ('ten-lights', '南门 · 门廊嵌灯', lights),
    ):
        mesh.v = [(x, y, z + b['elevation']) for x, y, z in mesh.v]
        yield key, name, frame.place(mesh), 'buildings', {}

    yield (
        'ten-floor',
        '南门 · 门槛与花岗岩铺面',
        frame.place(landing(b['elevation'], site['footprint'])),
        'roads',
        {},
    )
    yield from side_courts(frame, site['footprint'], ground)
