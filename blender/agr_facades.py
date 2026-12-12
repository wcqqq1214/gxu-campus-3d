"""South elevations of Agriculture, Animal Science and Forestry, in local wall metres."""

import math

from geometry import Mesh, material, tile_material
from south_gate import inscription


def bronze(C):
    if 'collegeBronze' not in C:
        C['collegeBronze'] = material('collegeBronze', (0.60, 0.39, 0.10), 0.37, 0.55)
    return C['collegeBronze']


def strip(m, x, y, z, w, h, finish):
    """Outward-facing sheet for thin trim on a solid backing. The street is at -Y."""
    a, b = x - w / 2, x + w / 2
    lo, hi = z - h / 2, z + h / 2
    m.face([(a, y, lo), (b, y, lo), (b, y, hi), (a, y, hi)], finish)


def tile(m, left, right, bottom, top, C, y=-0.045):
    tile_material(C, 'dongWestTile', 'dong-west-tile.png', (0.66, 0.56, 0.47))
    corners = [(left, bottom), (right, bottom), (right, top), (left, top)]
    m.face(
        [(x, y, z) for x, z in corners],
        C['dongWestTile'],
        uvs=[(x / 0.72, z / 0.72) for x, z in corners],
    )


def grille(m, x, y, z, width, height, C):
    count = round(width / 0.17)
    for i in range(1, count):
        strip(m, x + width * (i / count - 0.5), y, z, 0.024, height, C['metal'])
    for sign in (-1, 1):
        m.box(x, y, z + sign * height * 0.28, width, 0.045, 0.032, C['metal'])


def sash(m, x, y, z, w, h, panes, C, detail, *, bars=False):
    if not detail:
        strip(m, x, y, z, w, h, C['glass'])
        return
    # Narrow aluminium surround, sliding lights and a high continuous transom.
    m.box(x, y / 2 + 0.015, z, w + 0.10, -y - 0.016, h + 0.10, C['paleRoof'])
    strip(m, x, y, z, w, h, C['shadeGlass' if bars else 'glass'])
    for i in range(1, panes):
        strip(m, x + w * (i / panes - 0.5), y - 0.022, z, 0.045, h, C['white'])
    m.box(x, y - 0.027, z + h * 0.24, w, 0.055, 0.05, C['paleRoof'])
    if bars:
        grille(m, x, y - 0.085, z, w, h, C)


def condenser(m, x, y, z, C):
    m.box(x, y, z, 0.84, 0.42, 0.54, C['paleRoof'])
    # Circular fan recess and service panel.
    m.face(
        [
            (x - 0.12 + 0.208 * math.cos(a), y - 0.23, z + 0.208 * math.sin(a))
            for a in (i * math.tau / 12 for i in range(12))
        ],
        C['slate'],
    )
    for i in range(-2, 3):
        strip(m, x - 0.12, y - 0.245, z + i * 0.069, 0.39, 0.019, C['metal'])
    strip(m, x + 0.19, y - 0.232, z, 0.021, 0.47, C['metal'])


def agriculture_range(width, east, C, detail):
    """The east wing's two upper rows are already built from the catalogue panels."""
    m = Mesh()
    count = 15 if east else 12
    pitch = width / count
    if detail:
        tile(m, -width / 2, width / 2, 0.78, 16.34, C)
    m.box(0, -0.06, 0.42, width, 0.15, 0.84, C['collegePlinthStone'])
    for i in range(count):
        x = (i + 0.5) * pitch - width / 2
        for level in range(3 if east else 5):
            sash(
                m,
                x,
                -0.16,
                1.88 + level * 3.3,
                1.65 if east else 1.80,
                1.82,
                2,
                C,
                detail,
                bars=level < 2 or (level == 4 and i < 6),
            )
    if detail:
        # Stacks sit at the piers and immediately above the 650 mm ledges.
        for i in range(3, count, 3):
            x = i * pitch - width / 2
            m.cylinder(x - 0.26, -0.16, 8.42, 0.069, 15.96, C['paleRoof'], 6)
            for level in (1, 2, 4) if i % 2 else (1, 3):
                condenser(m, x + 0.23, -0.34, level * 3.3 + 0.27, C)
    return m


def agriculture_portal(entry, C, detail):
    m = Mesh()
    w, d = entry['porticoWidth'], entry['recess']
    # The five central window axes and the raised eave come from the shared form.
    for h in (6.6, 9.9, 13.2):
        m.box(0, d - 0.39, h - 0.11, w, 0.80, 0.22, C['stone'])
    if detail:
        center = Mesh()
        tile(center, -w / 2, w / 2, 4.10, 16.45, C)
        for i in range(-2, 3):
            grille(center, i * w / 5, -0.31, 11.75, 2.42, 1.82, C)
        for x, level in [(-6.02, 4), (-4.42, 2), (-3.21, 2), (3.0, 3), (6.3, 2)]:
            condenser(center, x, -0.40, level * 3.3 + 0.27, C)
        center.v = [(x, y + d, h) for x, y, h in center.v]
        m.extend(center)
    m.box(0, d / 2, 4.035, w - 0.26, d - 0.30, 0.06, C['dark'])
    # The shared 800 mm parapet starts on the four-metre slab.
    m.box(0, -0.06, 4.06, w + 0.18, 0.30, 1.32, C['stone'])
    m.box(0, -0.09, 4.69, w + 0.32, 0.41, 0.30, C['paleRoof'])
    for x in (-w / 2, w / 2):
        m.box(x, d / 2, 4.01, 0.31, d - 0.01, 1.18, C['stone'])
        m.box(x, d / 2, 4.69, 0.34, d - 0.03, 0.30, C['paleRoof'])
    m.box(0, 0.55, 3.14, 8.40, 0.24, 0.52, C['dark'])
    # The four original columns are centred 650 mm behind the front edge.
    for x in (-8.195, -4.632, 4.632, 8.195):
        m.box(x, 0.65, 1.95, 0.91, 0.91, 3.0, C['stone'])
        if detail:
            m.box(x, 0.65, 3.18, 1.00, 1.00, 0.40, C['stone'])
            m.box(x, d / 2 + 0.08, 3.26, 0.29, d - 0.20, 0.30, C['stone'])
            if abs(x) < 5:
                m.box(x, 0.16, 1.98, 0.33, 0.10, 1.94, bronze(C))
            else:
                for dx in (-0.12, 0.12):
                    m.box(x + dx, 0.105, 2.27, 0.15, 0.20, 0.20, bronze(C))
    if detail:
        m.extend(
            inscription(
                '农学院',
                0,
                -0.18,
                5.56,
                8.05,
                1.48,
                bronze(C),
                False,
                curve_resolution=2,
            )
        )
        m.box(0, -0.127, 5.29, 4.38, 0.09, 0.045, C['dark'])
        for x in (-1.72, 0, 1.72):
            m.box(x, -0.11, 5.19, 0.058, 0.13, 0.92, C['dark'])
            m.line((x, -0.08, 5.56), (x, 1.07, 4.05), 0.03, C['dark'], 4)
        for i in range(1, 16):
            strip(m, (i / 16 - 0.5) * w, -0.31, 4.69, 0.018, 0.30, C['slate'])
        strip(m, 0, -0.23, 3.96, w, 0.02, C['slate'])
        half = entry['width'] / 2
        for i in range(-3, 4):
            m.box(i * half / 3, d - 0.13, 1.85, 0.075, 0.11, 2.80, C['metal'])
        m.box(0, d - 0.15, 2.67, entry['width'], 0.11, 0.11, C['metal'])
        for sign in (-1, 1):
            m.box(sign * (half + 0.28), d - 0.22, 1.91, 0.46, 0.51, 2.9, C['stone'])
            m.box(sign * 0.12, d - 0.22, 1.50, 0.04, 0.15, 0.62, bronze(C))
            m.cylinder(sign * 5.06, d - 1.16, 1.92, 0.31, 2.94, C['stone'], 12)
    return m


def animal_gallery(width, facade, C, detail):
    """Keep the common model's open slabs. Doors sit on their inner wall."""
    m = Mesh()
    corridor = facade['rule']['openCorridor']
    span = width - 2 * corridor['endInset']
    levels = int(facade['levels'])
    pitch = facade['height'] / levels
    bays = 3 if facade['edge'] == 1 else 5
    for level in range(levels):
        floor = pitch * level
        y = corridor['depth'] if level else 0
        if level:
            z = floor + corridor['railHeight']
            strip(m, 0, -0.074, z - 0.065, span, 0.24, C['Office gold'])
            if detail:
                m.box(0, 0.056, z + 0.05, span, 0.28, 0.073, C['Office gold'])
                n = round(span / 0.38)
                for j in range(1, n):
                    strip(
                        m,
                        span * (j / n - 0.5),
                        -0.095,
                        z - 0.065,
                        0.025,
                        0.24,
                        C['dark'],
                    )
                # The east gallery already has transverse beams in campus_offices.
                if facade['edge'] == 1:
                    for j in range(1, 5):
                        m.box(
                            span * (j / 5 - 0.5),
                            y / 2,
                            floor + pitch - 0.29,
                            0.24,
                            y,
                            0.25,
                            C['Office ceramic'],
                        )
        for i in range(bays):
            x = span * ((i + 0.5) / bays - 0.5)
            door = x - 1.10
            if detail:
                m.box(
                    door, y - 0.026, floor + 1.33, 1.20, 0.096, 2.64, C['Office lintel']
                )
                m.box(
                    x + 0.72,
                    y - 0.024,
                    floor + 1.76,
                    1.74,
                    0.096,
                    1.48,
                    C['Office lintel'],
                )
            strip(m, door, y - 0.09, floor + 1.30, 1.08, 2.55, C['Office teal'])
            strip(m, x + 0.72, y - 0.09, floor + 1.76, 1.62, 1.36, C['glass'])
            if detail:
                strip(m, door, y - 0.12, floor + 2.37, 1.00, 0.32, C['dark'])
                strip(m, door + 0.39, y - 0.14, floor + 1.07, 0.07, 0.15, C['metal'])
                for j in range(-3, 4):
                    strip(
                        m,
                        x + 0.72 + j * 0.21,
                        y - 0.14,
                        floor + 1.76,
                        0.025,
                        1.36,
                        C['metal'],
                    )
                strip(m, x + 0.72, y - 0.16, floor + 1.76, 1.62, 0.034, C['metal'])
    m.box(0, -0.04, levels * pitch - 0.25, width, 0.22, 0.54, C['Office lintel'])
    return m


def animal_core(width, grid, C, detail):
    m = Mesh()
    # The continuous white ribs come from add_grid_pilasters. A taller
    # glazed band below the top row and the stepped head distinguish the core.
    bay = (width - 2 * grid['edgeInset']) / grid['columns']
    for level in range(grid['firstLevel'], 7):
        sill = level * 3.3 + 0.96
        head = level * 3.3 + (3.88 if level == 5 else 2.80)
        if detail:
            m.box(0, -0.10, sill - 0.09, width, 0.27, 0.18, C['Office lintel'])
        for i in range(grid['columns']):
            x = (i + 0.5 - grid['columns'] / 2) * bay
            w = bay - grid['pilasterWidth']
            strip(
                m,
                x,
                -0.12,
                (head + sill) / 2,
                w,
                head - sill,
                C[
                    'shadeGlass'
                    if (i, level) in ((1, 2), (5, 3), (3, 6))
                    else 'residenceGlass'
                ],
            )
            if detail:
                m.box(
                    x, -0.107, (head + sill) / 2, 0.041, 0.172, head - sill, C['dark']
                )
                rows = 6 if level == 5 else grid['paneRows']
                for j in range(1, rows):
                    strip(
                        m,
                        x,
                        -0.16,
                        sill + j * (head - sill) / rows,
                        w,
                        0.037,
                        C['metal'],
                    )
                if (level, i) in ((2, 1), (3, 6), (4, 3), (6, 5)):
                    strip(m, x + 0.36, -0.15, sill + 0.67, 0.66, 1.29, C['dark'])
    m.box(0, -0.10, 23.09, width + 0.10, 0.65, 0.87, C['Office lintel'])
    for x in (-width / 2, width / 2):
        m.box(x, 0, 13.79, 0.34, 0.70, 19.84, C['Office ceramic'])
    # Clad the projecting fascia, with dark red fluted returns at both ends.
    m.box(0, -0.34, 3.81, width + 1.74, 0.89, 1.38, C['Office ceramic'])
    for sign in (-1, 1):
        m.box(sign * 7.36, -0.46, 3.81, 0.94, 0.76, 1.42, C['Office brick'])
        m.box(sign * 4.70, 0.45, 1.89, 0.64, 0.64, 2.68, C['Office ceramic'])
        if detail:
            for dx in (-0.30, 0, 0.30):
                m.box(
                    sign * 7.36 + dx, -0.87, 3.81, 0.072, 0.14, 1.40, C['Office deep']
                )
            for z in (1.68, 2.13, 2.58):
                m.box(sign * 4.70, 0.11, z, 0.43, 0.06, 0.31, C['Office deep'])
    m.box(0, 0.24, 2.79, 4.91, 0.48, 0.74, C['dark'])
    strip(m, 0, -0.04, 2.79, 4.67, 0.52, C['Office brick'])
    if detail:
        m.extend(
            inscription(
                '动物科学技术学院',
                0,
                -0.827,
                3.84,
                10.2,
                0.96,
                bronze(C),
                False,
                flat=True,
                curve_resolution=2,
            )
        )
        for i in range(-6, 7):
            strip(m, i * 1.04, -0.80, 3.81, 0.014, 1.35, C['gateJoint'])
        # Dark glazed side lights on the back wall of the recessed portal.
        for sign in (-1, 1):
            strip(m, sign * 4.51, 4.51, 1.95, 2.86, 1.65, C['glass'])
            grille(m, sign * 4.51, 4.42, 1.95, 2.86, 1.65, C)
        for x in (-2.34, 2.34):
            m.box(x, 0.37, 1.50, 0.24, 0.46, 1.94, C['Office wood'])
        for i in range(-2, 3):
            m.box(i * 1.09, 4.50, 1.94, 0.07, 0.14, 2.78, C['metal'])
        m.box(0, 4.48, 2.79, 4.4, 0.12, 0.09, C['metal'])
    return m


def forestry_porch(m, entry, C, detail):
    p = entry['attachedPortico']
    w, d = p['width'], p['depth']
    floor = p['platformHeight']
    roof = p['clearHeight'] + p['slabThickness']
    top = roof + p['parapetHeight']
    sand = C['forestrySandstone']
    # Match the existing structural slab and open railing. The stone jackets
    # cover the white crossbars, including the short returns facing the steps.
    for h, thickness in (
        (roof - 0.02, 0.54),
        ((roof + top) / 2, 0.44),
        (top - 0.14, 0.38),
    ):
        m.box(0, -d + 0.07, h, w + 0.22, 0.42, thickness, sand)
        for sign in (-1, 1):
            m.box(
                sign * (w / 2 - 0.10), -d / 2 + 0.13, h, 0.32, d - 0.26, thickness, sand
            )
    bays = math.ceil(w / 2.2)
    for i in range(bays + 1):
        x = (i / bays - 0.5) * (w - 0.20)
        m.box(x, -d + 0.10, (roof + top) / 2, 0.31, 0.32, top - roof, sand)
    for sign in (-1, 1):
        m.box(
            sign * (w / 2 - 0.10),
            -d / 2,
            (top + roof) / 2,
            0.29,
            0.32,
            top - roof,
            sand,
        )
    m.box(0, -d / 2 - 0.56, top + 0.14, w + 1.94, d + 1.46, 0.29, sand)
    m.box(0, -d / 2 - 0.54, top - 0.03, w + 1.80, d + 1.31, 0.10, C['stoneCool'])
    # The inner pair stands directly under the second set of rail posts.
    outer = w / 2 - p['columnInset']
    size = p['columnWidth'] + 0.075
    for sign in (-1, 1):
        for offset, y in (
            (outer, -p['columnInset']),
            (outer, -d + p['columnInset']),
            ((w - 0.20) * (0.5 - 1 / bays), -d + p['columnInset']),
        ):
            x = sign * offset
            m.box(x, y, (roof + floor) / 2, size, size, roof - floor, sand)
            if detail and y < -d / 2:
                finish = bronze(C) if offset == outer else C['stoneCool']
                m.box(x, y - size / 2 - 0.035, 2.27, 0.33, 0.09, 1.88, finish)
                strip(m, x, y - size / 2 - 0.10, 2.27, 0.23, 1.76, C['dark'])
    if detail:
        # Three upright projecting fins in the top course, repeated on the sides.
        for i in (-1, 0, 1):
            m.box(i * 1.12, -d - 0.23, top - 0.47, 0.13, 0.62, 1.24, C['wood'])
            for sign in (-1, 1):
                m.box(
                    sign * (w / 2 + 0.15),
                    -d / 2 + i * 0.77,
                    top - 0.47,
                    0.54,
                    0.13,
                    1.24,
                    C['wood'],
                )
        for i in range(-3, 4):
            m.box(
                i * entry['width'] / 6,
                -0.155,
                floor + 1.40,
                0.056,
                0.16,
                2.8,
                C['metal'],
            )
        m.box(0, -0.17, floor + 2.14, entry['width'], 0.12, 0.08, C['metal'])
        for sign in (-1, 1):
            m.box(sign * 0.10, -0.26, floor + 1.06, 0.046, 0.12, 0.59, bronze(C))


def forestry_front(entry, width, C, detail):
    m = Mesh()
    if 'forestrySandstone' not in C:
        C['forestrySandstone'] = material('forestrySandstone', (0.56, 0.43, 0.28), 0.86)
    forestry_porch(m, entry, C, detail)
    # Glazed stair hall between projecting tiled wings, with top-hung vents.
    half = 2.78
    m.box(0, -0.26, 12.75, 2 * half, 0.52, 13.0, C['residenceGlass'])
    for i in range(-3, 4):
        strip(m, i * half / 3, -0.57, 12.75, 0.045, 13.0, C['slate'])
    for row in range(1, 10):
        strip(m, 0, -0.59, 6.25 + 1.30 * row, 2 * half, 0.049, C['slate'])
    if detail:
        for i, row in ((-2, 1), (1, 1), (-3, 4), (2, 4), (-2, 7), (1, 7)):
            a, b = i * half / 3 + 0.03, (i + 1) * half / 3 - 0.03
            h = 6.25 + 1.30 * row
            strip(m, (a + b) / 2, -0.56, h + 0.64, b - a, 1.21, C['dark'])
            m.face(
                [
                    (a, -0.98, h + 0.18),
                    (b, -0.98, h + 0.18),
                    (b, -0.59, h + 1.28),
                    (a, -0.59, h + 1.28),
                ],
                C['glass'],
            )
            for x in (a, b):
                m.line((x, -0.98, h + 0.18), (x, -0.59, h + 1.28), 0.025, C['slate'], 4)
            m.box((a + b) / 2, -0.98, h + 0.18, b - a, 0.05, 0.06, C['slate'])
    # Entry station is 38% from the east end. Count complete bays separately
    # so no sash or course crosses the glass shaft or the door.
    for sign, end, count in (
        (-1, width * (1 - entry['t']), 4),
        (1, width * entry['t'], 2),
    ):
        span = end - half
        mid = sign * (half + span / 2)
        pitch = span / count
        if detail:
            tile(m, mid - span / 2, mid + span / 2, 0.94, 19.58, C)
        m.box(mid, -0.075, 0.55, span, 0.18, 0.89, C['forestrySandstone'])
        for level in range(6):
            h = level * 3.3
            if level:
                # Wrap the existing 380 mm band ledges above the window heads.
                m.box(mid, -0.29, h - 0.04, span, 0.64, 0.83, C['stone'])
                if detail:
                    tile(
                        m, mid - span / 2, mid + span / 2, h - 0.44, h + 0.36, C, -0.64
                    )
                strip(m, mid, -0.665, h + 0.12, span, 0.10, C['residenceGlass'])
            for i in range(count):
                x = sign * (half + (i + 0.5) * pitch)
                if not level:
                    start = max(7.21, half + i * pitch + 0.19)
                    stop = half + (i + 1) * pitch - 0.19
                    sash(
                        m,
                        sign * (start + stop) / 2,
                        -0.16,
                        2.13,
                        stop - start,
                        1.87,
                        6,
                        C,
                        detail,
                        bars=True,
                    )
                    continue
                # The short window beside the long bank has a small guard balcony.
                sash(
                    m,
                    x - sign * 1.16,
                    -0.19,
                    h + 1.83,
                    pitch - 2.86,
                    1.81,
                    5,
                    C,
                    detail,
                    bars=level == 1,
                )
                short = x + sign * (pitch / 2 - 1.39)
                sash(m, short, -0.19, h + 1.83, 1.62, 1.81, 2, C, detail)
                if level in (2, 4):
                    m.box(short, -0.45, h + 0.86, 1.95, 0.93, 0.16, C['stone'])
                    if detail:
                        m.box(short, -0.87, h + 1.39, 1.90, 0.05, 0.052, C['metal'])
                        for side in (-1, 1):
                            m.box(
                                short + side * 0.94,
                                -0.45,
                                h + 1.39,
                                0.05,
                                0.87,
                                0.052,
                                C['metal'],
                            )
                        for j in range(-5, 6):
                            strip(
                                m,
                                short + j * 0.18,
                                -0.88,
                                h + 1.16,
                                0.027,
                                0.46,
                                C['metal'],
                            )
                elif detail and (i + level) % 2:
                    condenser(m, short, -0.33, h + 0.645, C)
        # Deep cheek walls frame the recessed blue glazing on oblique approaches.
        m.box(sign * (half + 0.10), -0.51, 12.84, 0.23, 1.06, 13.06, C['stone'])
        for level in range(2, 6):
            m.box(
                sign * (half + 0.71),
                -0.73,
                level * 3.3 - 0.04,
                1.42,
                0.73,
                0.86,
                C['stone'],
            )
        if detail:
            m.cylinder(
                sign * (half + 0.29), -0.55, 12.74, 0.064, 12.94, C['paleRoof'], 6
            )
    m.box(
        (entry['t'] - 0.5) * width,
        -0.39,
        19.50,
        width + 0.24,
        1.01,
        0.28,
        C['stoneCool'],
    )
    return m
