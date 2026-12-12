"""West campus apartment elevations seen from the lanes. Local -Y faces out."""

import math

from college_facades import attach, wall_frame
from geometry import Mesh
from humanities_facades import finish

# Only replace photographed edges. Bay widths and repeats are estimates.
# Edge, number of spans, treatment.
FRONTS = {
    'way/759337797': [(3, 8, 'ochre')],
    'way/759337804': [(1, 8, 'rose')],
    'way/759337809': [(1, 10, 'garage')],
    'way/759337814': [(3, 7, 'steps')],
    'way/759340891': [(1, 2, 'loggia'), (3, 2, 'sill'), (11, 2, 'sill')],
    'way/759340892': [(3, 9, 'masonry'), (2, 2, 'masonry')],
    'way/759340893': [(8, 3, 'corner'), (7, 2, 'plain')],
    'way/759340898': [(0, 1, 'blind'), (3, 10, 'stair')],
    'way/759342789': [(1, 4, 'gallery'), (0, 1, 'blind')],
    'way/759345895': [(1, 5, 'store'), (2, 1, 'blind')],
    'way/759345900': [(3, 1, 'plinth')],
}


def grille(m, x, front, low, width, height, color, spacing):
    """Thin face strips for the closely spaced security bars."""

    def strip(u, y, bottom, w, h):
        m.face(
            [
                (u, y, bottom),
                (u + w, y, bottom),
                (u + w, y, bottom + h),
                (u, y, bottom + h),
            ],
            color,
        )

    count = round(width / spacing)
    for i in range(count + 1):
        strip(x + width * (i / count - 0.5) - 0.018, front, low, 0.036, height)
    for fraction in (0.02, 0.66, 0.96):
        strip(x - width / 2, front - 0.014, low + height * fraction, width, 0.046)


def elevation(width, count, style, b, C, detail):
    m = Mesh()
    pitch = width / count
    wall, trim, iron = C['pink'], C['stone'], C['metal']
    glass = C['glass']
    if style == 'plinth':
        # The trees reveal only the base. Leave the central entrance clear.
        run = (width - 2.6) / 2
        for side in (-1, 1):
            m.box(side * (width - run) / 2, -0.035, 0.24, run, 0.09, 0.48, C['slate'])
        return m
    if style in ('blind', 'sill'):
        m.box(0, -0.035, 0.24, width, 0.09, 0.48, C['slate'])
        if style != 'sill':
            return m
    # Low stores and garages below the apartments, distinct from ground-floor flats.
    store = style in ('rose', 'garage', 'steps', 'masonry', 'gallery', 'store')
    base = 2.65 if store else 0
    floors = int(b['levels']) - int(store)
    step = (b['height'] - base) / floors
    if style == 'masonry':
        m.box(0, -0.045, base / 2, width, 0.11, base, C['slate'])
        m.box(0, -0.12, base, width, 0.27, 0.15, trim)
    if style == 'garage':
        m.box(0, -0.09, base + 0.13, width, 0.21, 0.31, C['wood'])
    for i in range(count):
        x = (i + 0.5) * pitch - width / 2
        if detail and style in ('masonry', 'stair', 'steps', 'ochre') and i % 2 == 0:
            m.box(
                x - pitch * 0.39,
                -0.077,
                b['height'] / 2,
                0.107,
                0.16,
                b['height'] - 0.16,
                trim,
            )
        if store:
            if style == 'garage':
                w = pitch - 0.27
                m.box(
                    x,
                    -0.05,
                    1.15,
                    w,
                    0.15,
                    2.30,
                    C['paleRoof'] if i in (2, 7) else iron,
                )
                m.box(x, -0.17, 2.41, w + 0.14, 0.38, 0.17, trim)
                if detail:
                    for j in range(1, 9):
                        m.box(x, -0.14, j * 0.25, w, 0.04, 0.028, C['slate'])
            else:
                masonry = style == 'masonry'
                door = (
                    trim
                    if masonry
                    else C['slate']
                    if style == 'steps'
                    else C['courtyardGreenDoor']
                )
                m.box(x, -0.054, 1.09, 1.55, 0.143, 2.18, door)
                if detail:
                    m.box(x, -0.14, 1.08, 0.043, 0.045, 2.16, C['dark'])
                    m.box(x, -0.115, 2.22, 1.69, 0.27, 0.09, trim)
                if style == 'steps' and i % 2 == 0:
                    for sign in (-1, 1):
                        m.box(x + sign * 1.29, -0.23, base / 2, 0.34, 0.53, base, wall)

                if masonry:
                    m.box(x, -0.18, 1.48, 0.83, 0.06, 0.72, glass)
                    if detail:
                        grille(m, x, -0.24, 1.12, 0.83, 0.72, iron, 0.13)
                else:
                    m.box(x + 1.53, -0.046, 1.87, 0.75, 0.12, 0.52, glass)
        for j in range(floors):
            floor = base + j * step
            if style == 'loggia':
                w = pitch * 0.72
                m.box(x, -0.03, floor + 1.39, w, 0.09, 2.72, C['dark'])
                m.box(x, -0.49, floor + 0.12, w + 0.18, 1.03, 0.19, wall)
                m.box(x, -0.93, floor + 1.16, w + 0.18, 0.16, 0.13, trim)
                for side in (-1, 1):
                    m.box(x + side * w / 2, -0.46, floor + 0.65, 0.12, 0.97, 1.03, wall)
                for k in range(1, 14):
                    m.box(
                        x + w * (k / 14 - 0.5),
                        -0.93,
                        floor + 0.65,
                        0.085,
                        0.10,
                        0.94,
                        wall,
                    )
                continue
            balcony = style in ('rose', 'gallery', 'ochre', 'corner') and (
                style != 'corner' or i == count - 1
            )
            depth = 0.06
            w = min(2.3, pitch * 0.59)
            low, high = floor + 0.88, 1.64
            if balcony:
                w = pitch * (0.75 if style == 'gallery' else 0.65)
                depth = 0.99 if style in ('rose', 'gallery') else 0.68
                low, high = floor + 0.87, step - 1.15
                m.box(
                    x,
                    -depth / 2,
                    floor + 0.43,
                    w + 0.15,
                    depth + 0.04,
                    0.86,
                    trim if style == 'gallery' else C['pink'],
                )
                m.box(
                    x, -depth / 2, floor + 0.83, w + 0.21, depth + 0.13, 0.10, C['wood']
                )
                if style == 'rose' and (i, j) in (
                    (0, 3),
                    (1, 2),
                    (2, 4),
                    (3, 1),
                    (3, 3),
                    (5, 2),
                    (6, 4),
                    (7, 2),
                ):
                    for sign in (-1, 1):
                        m.box(
                            x + sign * w / 2,
                            -depth / 2,
                            low + high / 2,
                            0.12,
                            depth,
                            high,
                            wall,
                        )
                    m.box(
                        x,
                        -depth / 2,
                        low + high + 0.065,
                        w + 0.18,
                        depth + 0.09,
                        0.13,
                        trim,
                    )
                    if detail:
                        m.box(x, -depth - 0.02, low + 0.1, w, 0.12, 0.085, iron)
                    m.box(x, -0.06, low + high / 2, w, 0.14, high, glass)
                    continue
            elif style == 'garage':
                w, depth = pitch - 0.14, 0.26
                if j == 0:
                    low, high = floor + 0.34, step - 0.59
                m.box(x, -0.14, low - 0.08, w + 0.09, 0.32, 0.16, trim)
            elif style in ('steps', 'masonry', 'store') and i % 2 == 0:
                depth = 0.52
                m.box(x, -0.22, floor + step / 2, w + 0.62, 0.53, step - 0.035, wall)
            elif style == 'stair' and i % 3 == 0:
                w = 1.04
                m.box(x, -0.19, floor + step / 2, 1.83, 0.44, step - 0.04, trim)
                depth = 0.46
            elif style == 'plain':
                w = 0.93
            m.box(x, -depth + 0.015, low + high / 2, w, 0.09, high, glass)
            if balcony or style == 'garage':
                for sign in (-1, 1):
                    m.box(
                        x + sign * (w / 2 + 0.037),
                        -depth / 2,
                        low + high / 2,
                        0.074,
                        depth,
                        high,
                        iron,
                    )
            if detail:
                if (
                    balcony
                    and style in ('gallery', 'ochre')
                    and (i, j) in ((0, 3), (1, 2), (2, 4), (3, 2), (5, 3))
                ):
                    m.box(
                        x,
                        -depth / 2 - 0.18,
                        low + high + 0.045,
                        w + 0.24,
                        depth + 0.42,
                        0.09,
                        C['slate'],
                    )
                m.box(x, -depth - 0.075, low + high / 2, 0.062, 0.105, high, trim)
                if style not in ('plain', 'sill'):
                    grille(
                        m,
                        x,
                        -depth - 0.14,
                        low,
                        w,
                        high,
                        iron,
                        0.19 if balcony or style == 'garage' else 0.28,
                    )
                m.box(
                    x, -depth / 2 - 0.06, low - 0.03, w + 0.1, depth + 0.22, 0.07, trim
                )
                if style in ('gallery', 'rose', 'masonry') and (i + j) % 3 == 0:
                    u = x + w / 2 + 0.57
                    m.box(u, -0.21, low + 0.17, 0.77, 0.46, 0.54, C['paleRoof'])
                    m.box(u, -0.46, low + 0.17, 0.44, 0.06, 0.39, iron)
    return m


def build(b, z, colors, detail):
    from generic_buildings import facade_segments, ordinary_building

    fronts = FRONTS[b['id']]
    replaced = {edge for edge, _, style in fronts if style != 'plinth'}
    form = b['form']
    facades = [
        dict(f, part='body', edge=i, ring=0)
        for i, f in enumerate(facade_segments(b))
        if i not in replaced
    ]
    ring = b['polygons'][0][0]
    # Drop the estimated centre entrance when its wall has been replaced.
    mids = [wall_frame(ring, edge)[:2] for edge in replaced]
    entrances = [
        e
        for e in form['entrances']
        if not any(math.dist(e['center'], mid) < 0.1 for mid in mids)
    ]
    C = colors
    if replaced:
        name, tone = {
            'ochre': ('Ochre', (0.61, 0.43, 0.29)),
            'rose': ('Rose', (0.79, 0.62, 0.51)),
            'garage': ('Clay', (0.64, 0.39, 0.27)),
            'loggia': ('Sand', (0.79, 0.64, 0.48)),
        }.get(fronts[0][2], ('Ivory', (0.74, 0.69, 0.59)))
        wall = finish(colors, 'courtPlaster' + name, tone, 0.87)
        glass = finish(colors, 'courtShade', (0.097, 0.124, 0.13), 0.42)
        finish(colors, 'courtyardGreenDoor', (0.065, 0.145, 0.125), 0.74)
        C = {**colors, 'pink': wall, 'glass': glass}
    mesh = ordinary_building(
        {**b, 'form': {**form, 'facades': facades, 'entrances': entrances}},
        z,
        C,
        detail,
    )
    lanes = Mesh()
    for edge, count, style in fronts:
        frame = wall_frame(ring, edge)
        attach(lanes, elevation(frame[3], count, style, b, C, detail), frame, z)
    mesh.add_part('巷侧住宅立面', lanes)
    return mesh
