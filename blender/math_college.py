"""School of Mathematics, Environment views 1/3/5 and 2024/2026 entrance photographs."""

import math
from pathlib import Path

from geometry import Mesh, tile_material
from humanities_facades import finish
from south_gate import inscription


def panel(m, x, depth, h, width, height, mat, scale=None):
    """Street-facing surface in local wall coordinates, with metre-scaled tile joints."""
    corners = [
        (x + u * width, -depth, h + v * height)
        for u, v in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))
    ]
    uv = [(u / scale, v / scale) for u, _, v in corners] if scale else None
    m.face(corners, mat, uv)


def sash(m, x, level, width, panes, C, detail, barred=False):
    # The corridor has a continuous narrow transom above the sliding lights.
    sill = level * 3.3 + 0.96
    h = sill + 1
    panel(m, x, 0.09, h, width, 2, C['sash'])
    if not detail:
        return
    m.box(x, -0.154, sill - 0.045, width + 0.14, 0.24, 0.09, C['white'])
    if panes > 4:
        panel(m, x, 0.108, h + 0.76, width, 0.48, C['metal'])
        # Open sliders and darker backed lights break up the long reflections.
        for i in range(2 + level, panes, 7):
            panel(
                m,
                x - width / 2 + (i + 0.5) * width / panes,
                0.111,
                h - 0.24,
                width / panes,
                1.52,
                C['dark'],
            )
    for i in range(panes + 1):
        u = x + width * (i / panes - 0.5)
        panel(m, u, 0.139, h, 0.052, 2, C['gateJoint'])
    panel(m, x, 0.161, h + 0.52, width, 0.052, C['gateJoint'])
    if barred:
        for i in range(1, 12):
            panel(m, x + (i / 12 - 0.5) * width, 0.18, h, 0.025, 2, C['metal'])


def spandrel(m, x, base, width, C, detail):
    panel(m, x, 0.083, base + 0.48, width, 0.78, C['rose'], 0.8 if detail else None)


def regular_bays(m, left, right, count, floors, C, detail, *, portal=False, skip=()):
    pitch = (right - left) / count
    bottom = 3.3 if portal else 0.95
    for j in range(count + 1):
        # The catalogue's shallow grid ribs stop behind these projecting jambs.
        foot = 3.42 if j in skip else bottom
        m.box(
            left + j * pitch,
            -0.175,
            foot + (floors * 3.3 - foot) / 2,
            0.38,
            0.35,
            floors * 3.3 - foot,
            C['white'],
        )
    for j in range(count):
        x = left + (j + 0.5) * pitch
        for level in range(int(portal), floors):
            if not level and j in skip:
                continue
            width = pitch * 0.66
            sash(
                m,
                x,
                level,
                width,
                2,
                C,
                detail,
                barred=level == 0 or (portal and level == 1),
            )
            if level:
                spandrel(m, x, level * 3.3, width, C, detail)
            if detail and portal and level in (2, 3):
                # Wall bracket and condenser under each upper sill in view 1.
                u = x + (0.56 if j != 1 else -0.56)
                h = level * 3.3 + 0.60
                m.box(u, -0.32, h, 0.78, 0.42, 0.52, C['gateStone'])
                m.box(u, -0.32, h - 0.29, 0.85, 0.55, 0.065, C['huicuiFrame'])
                for i in range(5):
                    panel(
                        m,
                        u - 0.10,
                        0.55,
                        h + (i - 2) * 0.071,
                        0.46,
                        0.037,
                        C['huicuiFrame'],
                    )
    if floors == 5:
        m.box(
            (left + right) / 2,
            -0.23,
            13.24,
            right - left + 0.4,
            0.48,
            0.135,
            C['white'],
        )


def low_wing(m, f, width, C, detail):
    north = f['edge'] == 1
    # Outward-facing X runs westward on the north wall. Locate all the
    # stair lights from the same fractions as the existing octagonal screen.
    direction = -1 if north else 1
    west = -direction * width / 2
    band = f['rule']['windowBands']
    length = width * (band['to'] - band['from'])
    mid = west + direction * length / 2
    for level in (1, 2, 3):
        spandrel(m, mid, level * 3.3, length - 0.36, C, detail)
        sash(m, mid, level, length - 0.36, round(length / 1.18), C, detail)
    count = round(length / 3.65)
    for i in range(1 if north else 0, count):
        sash(
            m,
            west + direction * (i + 0.5) * length / count,
            0,
            2.28,
            2,
            C,
            detail,
            True,
        )
    end = width / 2
    if north:
        panels = f['rule']['panels']
        for p in panels:
            x = end - width * (p['from'] + p['to']) / 2
            w = width * (p['to'] - p['from'])
            spandrel(m, x, p['bottom'] - 0.87, w, C, detail)
            if detail:
                m.box(x, -0.16, p['bottom'] - 0.046, w + 0.16, 0.30, 0.09, C['white'])
        for fraction in (0.652, 0.698, 0.743, 0.789):
            m.box(end - fraction * width, -0.16, 8.33, 0.38, 0.32, 9.74, C['white'])
        regular_bays(m, -end + 0.3, end - 0.798 * width, 3, 4, C, detail)
        regular_bays(m, end - 0.645 * width, end - length, 1, 4, C, detail, skip=(0,))
    else:
        regular_bays(m, west + length, end - 0.34, 7, 4, C, detail)


def main_doors(m, entry, C, detail):
    floor = entry['landingHeight']
    frame = entry['doorFrame']
    bay = entry['width'] / frame['bays']
    span = bay - frame['pierWidth']
    for x in (-bay, 0, bay):
        # Recessed lining. The bronze faces and handles follow the opening
        # swing in math_portico.py, with one pair open as in the 2026 view.
        for offset in (-span / 2, 0, span / 2):
            if detail and x > 0 and offset == 0:
                continue
            m.box(x + offset, -0.217, floor + 1.30, 0.085, 0.09, 2.6, C['wood'])
        for lift in (0.06, 2.51):
            m.box(x, -0.215, floor + lift, span, 0.09, 0.105, C['wood'])
    m.box(0, -1.26, 3.45, 8.78, 0.26, 0.47, C['stone'])
    m.box(0, -1.29, 3.72, 8.99, 0.42, 0.11, C['gateStone'])
    if not detail:
        return

    # 2026 welcome photograph: eight characters on the inner east pier.
    font = Path(__file__).parent / 'fonts/GXUCollegeSigns.ttf'
    m.box(bay / 2, -1.044, 1.884, 0.418, 0.084, 2.277, C['gateTrim'])
    m.extend(
        inscription(
            '\n'.join('广西大学数学学院'),
            bay / 2,
            -1.09,
            1.884,
            0.207,
            2.078,
            C['dark'],
            False,
            font_path=font,
            flat=True,
            curve_resolution=1,
        )
    )

    # The four raised letters stand on a steel rack above the canopy. Keep
    # the supports behind the characters even when viewed from the walkway.
    for i in range(5):
        m.box((i - 2) * 1.231, -1.16, 4.261, 0.028, 0.046, 1.031, C['huicuiFrame'])
    for h in (3.966, 4.402, 4.717):
        m.box(0, -1.210, h, 5.051, 0.067, 0.031, C['huicuiFrame'])
    for i, glyph in enumerate('数学学院'):
        m.extend(
            inscription(
                glyph,
                (i - 1.5) * 1.358,
                -1.264,
                4.565,
                0.965,
                0.947,
                C['ink'],
                False,
                font_path=font,
                curve_resolution=2,
            )
        )
    title = inscription(
        'SCHOOL OF MATHEMATICS',
        0,
        -1.258,
        3.967,
        5.073,
        0.198,
        C['ink'],
        False,
        font_path=font,
        flat=True,
        curve_resolution=2,
    )
    factor = 5.073 / (max(p[0] for p in title.v) - min(p[0] for p in title.v))
    title.v = [(x * factor, y, z) for x, y, z in title.v]
    m.extend(title)


def mathematics(b, z, colors, detail):
    C = dict(
        colors,
        ivory=colors['tenTrim'],
        rose=colors['pink'],
        base=colors['residencePodium'],
        sash=colors['glass'],
    )
    if detail:
        for key, name, rgb in (
            ('ivory', 'ivory', (0.70, 0.63, 0.53)),
            ('rose', 'rose', (0.58, 0.34, 0.33)),
            ('base', 'plinth', (0.34, 0.36, 0.35)),
        ):
            tile = 'teaching23Ceramic-' + name
            tile_material(colors, tile, 'teaching23-' + name + '.png', rgb, 0.82)
            C[key] = colors[tile]
        C['sash'] = finish(colors, 'mathSmokedGlass', (0.167, 0.193, 0.209), 0.28, 0.27)
        C['ink'] = finish(colors, 'mathSignInk', (0.018, 0.024, 0.037), 0.56)
    model = Mesh()
    entries = b['form']['entrances']
    for f in b['form']['facades']:
        edge = f['edge']
        if edge not in (1, 3, 4, 5, 7, 10, 11):
            continue
        m = Mesh()
        a, end = f['start'], f['end']
        width = math.dist(a, end)
        left, right = -width / 2, width / 2
        height = f['height']
        panel(
            m, 0, 0.045, height / 2, width, height, C['ivory'], 0.8 if detail else None
        )
        if edge != 7:
            spans = [(left, right)]
            if edge == 1:
                if f['part'] == 'west-five':
                    spans = [(left + 1.1, right)]
                else:
                    spans = [
                        (left, right - width * 0.72 - 3.38),
                        (right - width * 0.72 + 3.38, right - 2.36),
                    ]
            for lo, hi in spans:
                panel(
                    m,
                    (lo + hi) / 2,
                    0.075,
                    0.45,
                    hi - lo,
                    0.90,
                    C['base'],
                    1.6 if detail else None,
                )
        m.box(0, -0.16, height - 0.045, width, 0.48, 0.16, C['white'])
        if 'windowGrid' in f['rule']:
            g = f['rule']['windowGrid']
            regular_bays(
                m,
                left + g['edgeInset'],
                right - g['edgeInset'],
                g['columns'],
                5,
                C,
                detail,
                portal=edge == 7,
                skip=(0,) if edge == 1 else (),
            )
            if edge == 7:
                main_doors(m, next(e for e in entries if e['primary']), C, detail)
        elif 'windowBands' in f['rule']:
            low_wing(m, f, width, C, detail)
        elif edge in (3, 5):
            regular_bays(
                m,
                left + 0.28,
                right - 0.28,
                2 if edge == 3 else 1,
                int(f['levels']),
                C,
                detail,
            )
        # The east and west gables are blind in the two end-on views.
        nx, ny = f['normal']
        cx, cy = (a[0] + end[0]) / 2, (a[1] + end[1]) / 2
        m.v = [(cx - ny * u - nx * v, cy + nx * u - ny * v, z + h) for u, v, h in m.v]
        model.extend(m)
    north = next(e for e in entries if 'attachedPortico' in e)
    p = north['attachedPortico']
    x, y = north['center']
    top = z + p['clearHeight'] + p['slabThickness']
    # The west-grid pilaster runs down behind the door at the storey change.
    model.box(x, y + 0.155, z + 1.76, north['width'], 0.12, 2.8, C['sash'])
    if detail:
        for offset in (-1.56, -0.79, 0, 0.79, 1.56):
            model.box(x + offset, y + 0.245, z + 1.76, 0.077, 0.07, 2.8, C['wood'])
        model.box(x, y + 0.25, z + 2.75, 3.2, 0.09, 0.085, C['wood'])
        for i in range(-3, 4):
            model.box(
                x + i * 0.85,
                y + p['depth'] * 0.99 + 0.10,
                top - 0.26,
                0.025,
                0.055,
                0.50,
                C['gateJoint'],
            )
    model.box(
        x,
        y + p['depth'] / 2,
        top - 0.27,
        p['width'] + 0.12,
        p['depth'] + 0.10,
        0.56,
        C['stone'],
    )
    model.box(
        x,
        y + p['depth'] / 2,
        top + 0.05,
        p['width'] + 0.35,
        p['depth'] + 0.29,
        0.14,
        C['gateStone'],
    )
    return model
