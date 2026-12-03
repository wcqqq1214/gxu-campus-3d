"""West campus expert housing, phase II. Ordinary chunk geometry in local metres."""

import math

from geometry import Mesh, tile_material
from humanities_facades import finish

IDS = ('relation/12874259',)
STOREYS = 7
PITCH = 3.12
HIGH = 0.64 + STOREYS * PITCH
LOW = 8.1
SOFFIT = 3.45


def finishes(colors, near):
    rgb = {
        'Wall': (0.68, 0.59, 0.54),
        'Stone': (0.53, 0.428, 0.365),
        'Base': (0.30, 0.246, 0.181),
        'Roof': (0.245, 0.236, 0.208),
        'Edge': (0.72, 0.65, 0.59),
        'Glass': (0.158, 0.205, 0.207),
        'Metal': (0.405, 0.414, 0.409),
        'Unit': (0.607, 0.588, 0.531),
        'Rose': (0.55, 0.338, 0.332),
    }
    if not near:
        # Logical finish slots stay independent of Blender's global material order.
        # A single atlas is used by the ordinary base mesh, including plain solids.
        slots = {
            name: i
            for i, name in enumerate(
                ('Wall', 'Stone', 'Base', 'Roof', 'Edge', 'Glass', 'Metal', 'Rose')
            )
        }
        slots.update(Rooms=8, Court=9, Hall=10)
        tile_material(
            colors, 'ExpertBaseAtlas', 'expert-base-atlas.png', rgb['Wall'], 0.84
        )
        slots['Atlas'] = colors['ExpertBaseAtlas']
        return slots
    out = {
        k: finish(colors, 'Expert' + k, c, 0.44 if k == 'Glass' else 0.82)
        for k, c in rgb.items()
    }
    if near:
        out['PostFoot'] = finish(colors, 'ExpertCanopyPost', rgb['Edge'], 0.82)
        for key in ('Wall', 'Stone', 'Base'):
            name = 'Expert' + key + 'Tile'
            tile_material(
                colors, name, 'expert-' + key.lower() + '.png', rgb[key], 0.83
            )
            out[key] = colors[name]
    return out


def panel(m, x0, x1, z0, z1, y, material):
    if x1 - x0 > 0.0001 and z1 - z0 > 0.0001:
        m.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], material)


def place(out, name, part, x, y, angle):
    part.rotate_z(0, 0, angle)
    part.v = [(u + x, v + y, h) for u, v, h in part.v]
    out.add_part(name, part)


def recess(m, a, b, sill, head, depth, p, *, bars=0, mullions=0, near=False):
    """Open masonry reveals. Frame, sash and guard are on separate depth planes."""
    if not near:
        panel(m, a, b, sill, head, 0, p['Glass'])
        return
    for corners in (
        [(a, 0, sill), (a, depth, sill), (a, depth, head), (a, 0, head)],
        [(b, 0, head), (b, depth, head), (b, depth, sill), (b, 0, sill)],
        [(a, 0, head), (a, depth, head), (b, depth, head), (b, 0, head)],
        [(a, 0, sill), (b, 0, sill), (b, depth, sill), (a, depth, sill)],
    ):
        m.face(corners, p['Stone'])
    panel(m, a, b, sill, head, depth, p['Glass'])
    for j in range(1, mullions + 1):
        x = a + (b - a) * j / (mullions + 1)
        panel(m, x - 0.03, x + 0.03, sill, head, depth - 0.04, p['Metal'])
    if near and (bars or mullions):
        h = sill + (head - sill) * 0.71
        panel(m, a, b, h - 0.032, h + 0.032, depth - 0.045, p['Metal'])
    for j in range(1, bars + 1):
        x = a + (b - a) * j / (bars + 1)
        panel(m, x - 0.017, x + 0.017, sill, head, 0.025, p['Metal'])
    if bars:
        h = sill + (head - sill) * 0.44
        panel(m, a, b, h - 0.026, h + 0.026, 0.015, p['Metal'])


def pierced(m, left, right, bottom, top, slots, material):
    """Tile only the remaining wall between unfilled rectangular apertures."""
    stops = sorted({bottom, top, *(h for a, b, lo, hi in slots for h in (lo, hi))})
    for lo, hi in zip(stops, stops[1:]):
        cursor = left
        for a, b, _, _ in sorted(s for s in slots if s[2] < hi and s[3] > lo):
            panel(m, cursor, a, lo, hi, 0, material)
            cursor = b
        panel(m, cursor, right, lo, hi, 0, material)


def ventilation(m, x, sill, width, multiple, p, near):
    # Shelf and the condenser remain legible in raking light.
    m.box(x, -0.26, sill - 0.095, width + 0.20, 0.58, 0.16, p['Stone'])
    if near:
        offsets = (-0.4, 0.4) if multiple else (0,)
        for offset in offsets:
            cx = x + offset
            m.box(cx, -0.25, sill + 0.29, 0.72, 0.36, 0.56, p['Unit'])
            # Dark fan grille on the front of each casing.
            m.face(
                [
                    (
                        cx + 0.195 * math.cos(t * math.tau / 10),
                        -0.434,
                        sill + 0.29 + 0.195 * math.sin(t * math.tau / 10),
                    )
                    for t in range(10)
                ],
                p['Metal'],
            )
            for dy in (-0.10, 0, 0.10):
                panel(
                    m,
                    cx - 0.145,
                    cx + 0.145,
                    sill + 0.28 + dy,
                    sill + 0.298 + dy,
                    -0.438,
                    p['Unit'],
                )


def glazed_stair(m, a, b, top, p, near):
    sill = 0.92
    panel(m, a, b, -0.55, sill, 0, p['Stone'])
    panel(m, a, b, sill, top - 0.26, 0.04, p['Glass'])
    if not near:
        return
    outer = 0.27
    for x in (a + outer / 2, b - outer / 2):
        m.box(x, -0.005, top / 2, outer, 0.16, top, p['Edge'])
    panel(m, a, b, top - 0.26, top, -0.015, p['Edge'])
    for n in range(1, 15):
        h = sill + (top - 0.36 - sill) * n / 15
        panel(m, a + outer, b - outer, h - 0.058, h + 0.058, -0.015, p['Metal'])
    if near:
        x = (a + b) / 2
        panel(m, x - 0.04, x + 0.04, sill, top - 0.26, -0.02, p['Metal'])


def rooms(length, p, near, *, ends=True, balcony=False):
    """Observed paired tall and square openings on the exposed residential fronts."""
    m = Mesh()
    end = 2.9
    right = length - (4.55 if balcony else end)
    if ends:
        glazed_stair(m, 0, end, HIGH + 0.95, p, near)
    else:
        panel(m, 0, end, -0.55, HIGH, 0, p['Wall'])
    if balcony:
        terminal_loggias(m, right, length, p, near)
    elif ends:
        glazed_stair(m, right, length, HIGH + 0.95, p, near)
    else:
        panel(m, right, length, -0.55, HIGH, 0, p['Wall'])
    panel(m, end, right, -0.65, 0.64, 0, p['Base'])
    # Single tall bay at either end, paired bays where adjacent rooms meet.
    pairs = 7
    period = (right - end) / pairs
    if not near:
        m.face(
            [(end, 0, 0.64), (right, 0, 0.64), (right, 0, HIGH), (end, 0, HIGH)],
            p['Rooms'],
            [(0, 0), (pairs, 0), (pairs, 1), (0, 1)],
        )
        return m
    for i in range(pairs):
        a = end + i * period
        for floor in range(STOREYS):
            base = 0.64 + floor * PITCH
            openings = []
            for k, frac in enumerate((0.145, 0.405, 0.595, 0.855)):
                tall = k in (0, 3)
                w = 1.42 if tall else 0.84
                x = a + frac * period
                sill = base + (0.03 if tall else 1.02)
                head = base + (2.3 if tall else 1.96)
                openings.append((x - w / 2, x + w / 2, sill, head))
                recess(
                    m,
                    x - w / 2,
                    x + w / 2,
                    sill,
                    head,
                    0.28 if tall else 0.14,
                    p,
                    bars=7 if near and tall and floor < 3 else 0,
                    mullions=int(near and tall),
                    near=near,
                )
                if tall and floor:
                    ventilation(m, x, sill, w, floor == 1, p, near)
            pierced(m, a, a + period, base, base + PITCH, openings, p['Wall'])
    for h in (HIGH - 0.62, HIGH - 0.36, HIGH - 0.10):
        m.box(length / 2, -0.075, h, length, 0.16, 0.09, p['Edge'])
    return m


def crown_frame(m, width, p, *, measured):
    # The south photograph resolves an open framework above the middle wing.
    # The western solid panel contains three daylight holes.
    h = HIGH + 0.38
    slots = (
        [(0.68 + i * 1.05, 1.18 + i * 1.05, h + 0.61, h + 1.13) for i in range(3)]
        if measured
        else []
    )
    pierced(m, 0, 4.10, h, h + 1.80, slots, p['Stone'])
    run = width - 4.10 - 3.40
    for i in range(11):
        x = 4.10 + i * run / 10
        m.box(x, 0.30, h + 0.78, 0.23, 0.32, 1.56, p['Edge'])
    m.box(4.10 + run / 2, 0.30, h + 1.68, run + 0.26, 0.34, 0.24, p['Edge'])
    m.box(width - 1.5, 0.64, h + 0.84, 0.49, 0.50, 1.68, p['Stone'])
    for lift in (0.86, 1.32, 1.78) if measured else (1.78,):
        m.box(width - 1.5, 0.64, h + lift, 3.42, 1.38, 0.15, p['Edge'])


def terminal_loggias(m, a, b, p, near):
    for floor in range(STOREYS):
        h = 0.64 + floor * PITCH
        panel(m, a, b, h, h + 1.0, 0, p['Rose'])
        panel(m, a, b, h + 2.86, h + PITCH, 0, p['Wall'])
        recess(m, a + 0.23, b - 0.23, h + 1.0, h + 2.86, 1.00, p, near=near)
        for l, r in ((a, a + 0.23), (b - 0.23, b)):
            panel(m, l, r, h + 1.0, h + 2.86, 0, p['Wall'])
    panel(m, a, b, -0.55, 0.64, 0, p['Base'])


def hall_wall(length, p, near, *, entry=False):
    """The low south frontage, two continuous sets of broad divided windows."""
    m = Mesh()
    panel(m, 0, length, -0.6, 0.6, 0, p['Base'])
    count = 9
    stride = length / count
    for i in range(count):
        x = (i + 0.5) * stride
        if not near and (not entry or i != count // 2):
            atlas_plate(m, i * stride, (i + 1) * stride, 0.6, LOW, p['Hall'], 1)
            continue
        if i and near:
            m.box(i * stride, -0.065, LOW / 2 + 0.30, 0.28, 0.14, LOW - 0.60, p['Edge'])
        for floor in range(2):
            lo = 0.6 + floor * 3.66
            hi = lo + 3.66 if floor == 0 else LOW
            door = entry and i == count // 2 and floor == 0
            w = stride * (0.86 if door else 0.78)
            sill = lo if door else lo + 0.69
            head = lo + (2.87 if door else 2.50)
            slot = (x - w / 2, x + w / 2, sill, head)
            pierced(m, i * stride, (i + 1) * stride, lo, hi, [slot], p['Stone'])
            recess(
                m,
                *slot,
                0.72 if door else 0.16,
                p,
                mullions=4 if near else 2,
                near=near,
            )
    if entry:
        x = length / 2
        m.box(x, -1.50, 4.53, 9.15, 3.05, 0.62, p['Metal'])
        # The parking forecourt at the outer tread is 0.248 m below the
        # building datum. Keep the photographed stair run and the door sill.
        grade, threshold = -0.248, 0.60
        rise = (threshold - grade) / 5
        left, right = x - 4.175, x + 4.175
        bottom = grade - 0.04
        front = -2.96
        m.face(
            [
                (left, 0, bottom),
                (right, 0, bottom),
                (right, front, bottom),
                (left, front, bottom),
            ],
            p['Base'],
        )
        previous = bottom
        for i in range(5):
            back = front + 0.34 if i < 4 else 0.0
            top = grade + (i + 1) * rise
            panel(m, left, right, previous, top, front, p['Base'])
            m.face(
                [
                    (left, front, top),
                    (right, front, top),
                    (right, back, top),
                    (left, back, top),
                ],
                p['Base'],
            )
            for side, direction in ((left, -1), (right, 1)):
                cheek = [
                    (side, front, bottom),
                    (side, back, bottom),
                    (side, back, top),
                    (side, front, top),
                ]
                m.face(cheek[::direction], p['Base'])
            previous, front = top, back
        # Each canopy post straddles the first two treads. Seat the whole
        # footprint down to the lower tread while preserving its roof joint.
        foot = grade + rise
        head = 4.23
        for dx in (-3.88, 3.88):
            # Keep the near facade trim on its building-datum Draco grid.
            # The matching finish below datum has open ends at the joint and stair.
            shaft_foot = 0.0 if near else foot
            if near:
                corners = [
                    (x + dx + u, -2.72 + v)
                    for u, v in (
                        (-0.23, -0.23),
                        (0.23, -0.23),
                        (0.23, 0.23),
                        (-0.23, 0.23),
                    )
                ]
                for a, b in zip(corners, corners[1:] + corners[:1]):
                    m.face(
                        [(*a, foot), (*b, foot), (*b, shaft_foot), (*a, shaft_foot)],
                        p['PostFoot'],
                    )
            m.box(
                x + dx,
                -2.72,
                (head + shaft_foot) / 2,
                0.46,
                0.46,
                head - shaft_foot,
                p['Edge'],
                bottom=False,
            )
    return m


def end_wall(depth, p, near, *, door=False, east=False):
    m = Mesh()
    panel(m, 0, depth, -0.65, 0.64, 0, p['Base'])
    slots = []
    if door:
        center = depth * 0.50
        slots = [
            (center - 0.92, center + 0.92, 0.64, 3.1),
            (center - 3.0, center - 2.32, 1.40, 2.43),
            (center - 3.0, center - 2.32, 4.55, 5.58),
        ]
        for j, slot in enumerate(slots):
            recess(m, *slot, 0.35 if j == 0 else 0.13, p, mullions=int(near), near=near)
        m.box(center, -0.51, 3.30, 2.82, 1.05, 0.22, p['Edge'])
    pierced(m, 0, depth, 0.64, LOW, slots, p['Stone'])
    upper = []
    if east:
        # In the flight from the basketball courts the east gables have a narrow
        # vertical stack of recessed openings against a much wider blind return.
        for level in range(3, STOREYS):
            sill = 0.64 + level * PITCH + 0.82
            slot = (depth * 0.17, depth * 0.33, sill, sill + 1.85)
            upper.append(slot)
            recess(m, *slot, 0.50, p, near=near)
            m.box(
                depth * 0.25,
                -0.16,
                sill - 0.10,
                depth * 0.16 + 0.18,
                0.35,
                0.16,
                p['Edge'],
            )
    pierced(m, 0, depth, LOW, HIGH, upper, p['Wall'])
    for h in (LOW - 0.2, LOW + 0.1):
        m.box(depth / 2, -0.065, h, depth, 0.14, 0.10, p['Stone'])
    return m


def roof(
    out,
    name,
    x0,
    x1,
    y0,
    y1,
    h,
    p,
    *,
    south=True,
    north=True,
    west=True,
    east=True,
    heads=False,
    front=False,
):
    m = Mesh()
    m.face([(x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h)], p['Roof'])
    thick = 0.20
    up = 0.38 if heads else 0.27
    for yes, y in ((south, y0 + thick / 2), (north, y1 - thick / 2)):
        if yes:
            m.box(
                (x0 + x1) / 2,
                y,
                h + up / 2,
                x1 - x0,
                thick,
                up,
                p['Edge'],
                bottom=False,
            )
    for yes, x in ((west, x0 + thick / 2), (east, x1 - thick / 2)):
        if yes:
            a = y0 + thick * south
            b = y1 - thick * north
            m.box(x, (a + b) / 2, h + up / 2, thick, b - a, up, p['Edge'], bottom=False)
    if heads:
        # Oblique orthophotos resolve a stair head at each end of each tall roof.
        y_head = y0 + 2.52 if front else y1 - 2.52
        for x in (x0 + 1.48, x1 - 1.48):
            m.box(x, y_head, h + 0.66, 2.78, 5.0, 1.32, p['Stone'], bottom=False)
            m.box(x, y_head, h + 1.41, 3.01, 5.23, 0.18, p['Edge'])
    out.add_part(name, m)


def bridge(depth, width, p, near):
    """Two solid abutments flank a ground-level through passage beneath the upper bar."""
    m = Mesh()
    a, b = depth * 0.30, depth * 0.70
    for y in (0, width):
        back = y > 0
        facade = Mesh()
        for l, r in ((0, a), (b, depth)):
            panel(facade, l, r, -0.55, 0.64, 0, p['Base'])
            if back:
                panel(facade, l, r, 0.64, SOFFIT, 0, p['Stone'])
            else:
                slot = (l + 0.58, r - 0.58, 0.69, 2.9)
                pierced(facade, l, r, 0.64, SOFFIT, [slot], p['Stone'])
                recess(facade, *slot, 0.18, p, mullions=4, near=near)
        slot = (depth * 0.18, depth * 0.82, SOFFIT + 0.64, LOW - 1.35)
        if back:
            panel(facade, 0, depth, SOFFIT, LOW, 0, p['Stone'])
        else:
            pierced(facade, 0, depth, SOFFIT, LOW, [slot], p['Stone'])
            recess(facade, *slot, 0.18, p, mullions=9 if near else 4, near=near)
        place(
            m,
            'connector elevation',
            facade,
            depth if back else 0,
            y,
            math.pi if back else 0,
        )
    for x, sgn in ((a, -1), (b, 1)):
        coords = [(x, 0, -0.55), (x, width, -0.55), (x, width, SOFFIT), (x, 0, SOFFIT)]
        m.face(coords if sgn < 0 else coords[::-1], p['Stone'])
    m.face(
        [(a, 0, SOFFIT), (a, width, SOFFIT), (b, width, SOFFIT), (b, 0, SOFFIT)],
        p['Edge'],
    )
    m.face([(a, 0, 0.12), (b, 0, 0.12), (b, width, 0.12), (a, width, 0.12)], p['Base'])
    m.box(depth / 2, -0.23, SOFFIT + 0.06, b - a + 0.80, 0.50, 0.13, p['Edge'])
    if near:
        # Sliding gate leaf frames at both jambs leave the middle passage clear.
        for x in (a + 0.46, b - 0.46):
            m.box(x, 0.20, 1.42, 0.085, 0.08, 2.84, p['Metal'])
            for ht in (0.40, 1.25, 2.45):
                m.box(x, 0.20, ht, 0.90, 0.085, 0.055, p['Metal'])
    return m


def atlas_plate(m, left, right, bottom, top, key, u, v0=0, v1=1):
    m.face(
        [(left, 0, bottom), (right, 0, bottom), (right, 0, top), (left, 0, top)],
        key,
        [(0, v0), (u, v0), (u, v1), (0, v1)],
    )


def apply_atlas(m, p):
    bands = {p['Rooms']: (1, 358), p['Court']: (364, 442), p['Hall']: (449, 492)}
    for index, slot in enumerate(m.m):
        if slot in bands:
            top, bottom = bands[slot]
            uv = m.face_uvs[index]
            m.face_uvs[index] = [
                (u, 1 - (bottom - v * (bottom - top)) / 512) for u, v in uv
            ]
        else:
            uv = ((slot + 0.5) / 8, 8 / 512)
            m.face_uvs[index] = [uv] * len(m.f[index])
    m.m = [p['Atlas']] * len(m.f)


def court_wall(length, p, start=-0.55, stop=HIGH, near=False):
    """The oblique aerial resolves repeated dark openings but no joinery in the court."""
    m = Mesh()
    if stop <= LOW:
        # The enclosed southern well has no geolocated ground view. Preserve its
        # known enclosure without assigning doors, window grids or railings.
        panel(m, 0, length, start, stop, 0, p['Stone'])
        return m
    if 'Atlas' in p:
        atlas_plate(
            m,
            0,
            length,
            start,
            stop,
            p['Court'],
            max(1, round(length / 3.75)),
            (start + 0.65) / (HIGH + 0.65),
            (stop + 0.65) / (HIGH + 0.65),
        )
        return m
    panel(m, 0, length, start, stop, 0, p['Wall'])
    for floor in range(STOREYS):
        sill = 0.64 + floor * PITCH + 1.01
        head = sill + 1.22
        if sill < start or head > stop:
            continue
        count = max(1, round(length / 3.75))
        for i in range(count):
            x = length * (i + 0.5) / count
            panel(m, x - 0.62, x + 0.62, sill, head, -0.018, p['Glass'])
    return m


def build(b, z, colors, detail):
    outer, inner = b['polygons'][0]
    # SW origin and the original eastward south boundary fix the two local axes.
    sw, se = outer[2], outer[1]
    angle = math.atan2(se[1] - sw[1], se[0] - sw[0])
    c, s = math.cos(angle), math.sin(angle)

    def local(pt):
        x, y = pt[0] - sw[0], pt[1] - sw[1]
        return c * x + s * y, -s * x + c * y

    w = local(se)[0]
    north = local(outer[7])[1]
    ns = local(outer[6])[1]
    mn = local(outer[3])[1]
    xs = local(outer[4])[0]
    west, j0 = local(inner[3])
    east, j1 = local(inner[1])
    p = finishes(colors, detail)
    m = Mesh()
    place(m, '北翼 · 北侧七层居室及梯窗', rooms(w, p, detail), w, north, math.pi)
    place(m, '中翼 · 南侧窗台与端廊', rooms(w, p, detail, balcony=True), 0, j1, 0)
    for label, y0, y1 in (('北翼', ns, north), ('中翼', j1, mn)):
        d = y1 - y0
        place(
            m,
            label + ' · 西端',
            end_wall(d, p, detail, door=label == '北翼'),
            0,
            y1,
            -math.pi / 2,
        )
        place(
            m,
            label + ' · 东端',
            end_wall(d, p, detail, door=label == '北翼', east=True),
            w,
            y0,
            math.pi / 2,
        )
        roof(
            m,
            label + ' · 屋顶梯间、压顶',
            0,
            w,
            y0,
            y1,
            HIGH,
            p,
            heads=True,
            front=label == '中翼',
        )
    place(m, '北翼 · 内庭', court_wall(xs, p), 0, ns, 0)
    place(m, '北翼 · 内庭东端', court_wall(w - xs, p, start=LOW), xs, ns, 0)
    # The aerial also shows the north-facing wall of the second parallel wing.
    # Resolve its room pairs at the scale of that image; guard and appliance
    # details can only be assigned to the known north exterior.
    middle_north = Mesh()
    lower = 0.64
    panel(middle_north, 0, w, -0.55, lower, 0, p['Base'])
    if detail:
        for floor in range(STOREYS):
            base = lower + PITCH * floor
            slots = []
            for bay in range(7):
                for k, frac in enumerate((0.145, 0.405, 0.595, 0.855)):
                    tall = k in (0, 3)
                    x = 2.9 + (w - 5.8) * (bay + frac) / 7
                    half = 0.71 if tall else 0.42
                    slot = (
                        x - half,
                        x + half,
                        base + (0.16 if tall else 1.02),
                        base + (2.3 if tall else 1.96),
                    )
                    slots.append(slot)
                    recess(middle_north, *slot, 0.20, p, near=True)
            pierced(middle_north, 0, w, base, base + PITCH, slots, p['Wall'])
    else:
        panel(middle_north, 0, 2.9, lower, HIGH, 0, p['Wall'])
        panel(middle_north, w - 2.9, w, lower, HIGH, 0, p['Wall'])
        atlas_plate(middle_north, 2.9, w - 2.9, lower, HIGH, p['Rooms'], 7)
    place(m, '中翼 · 北向院墙成对窗组', middle_north, w, mn, math.pi)
    roof(m, '东连廊 · 平屋面', xs, w, mn, ns, LOW, p, south=False, north=False)
    place(
        m,
        '东连廊 · 窗带与首层通口',
        bridge(ns - mn, w - xs, p, detail),
        w,
        mn,
        math.pi / 2,
    )

    place(
        m, '南翼 · 双层横窗与停车场入口', hall_wall(w, p, detail, entry=True), 0, 0, 0
    )
    roof(m, '南翼 · 低屋面', 0, w, 0, j0, LOW, p, north=False)
    place(m, '南翼 · 院内低墙', court_wall(east - west, p, stop=LOW), east, j0, math.pi)
    # Closing the two sides of the southern light court keeps the inner ring exact.
    for label, x0, x1 in (('西廊', 0, west), ('东廊', east, w)):
        roof(
            m,
            label + ' · 南院连接屋面',
            x0,
            x1,
            j0,
            j1,
            LOW,
            p,
            south=False,
            north=False,
        )
    place(m, '南院 · 外东墙', hall_side(j1, p, detail), w, 0, math.pi / 2)
    place(m, '南院 · 外西墙', hall_side(j1, p, detail), 0, j1, -math.pi / 2)
    place(m, '南院 · 西廊内墙', court_wall(j1 - j0, p, stop=LOW), west, j0, math.pi / 2)
    place(
        m, '南院 · 东廊内墙', court_wall(j1 - j0, p, stop=LOW), east, j1, -math.pi / 2
    )
    for label, y, measured in (('中翼', j1, True), ('北翼', ns, False)):
        crown = Mesh()
        crown_frame(crown, w, p, measured=measured)
        place(m, label + ' · 南屋缘通透长框', crown, 0, y, 0)
    if not detail:
        apply_atlas(m, p)
    m.rotate_z(0, 0, angle)
    m.v = [(x + sw[0], y + sw[1], h + z) for x, y, h in m.v]
    return m


def hall_side(depth, p, near):
    m = Mesh()
    panel(m, 0, depth, -0.6, 0.64, 0, p['Base'])
    slots = []
    for floor in range(2):
        for x in (depth * 0.29, depth * 0.58, depth * 0.78):
            sill = 1.38 + floor * 3.60
            slots.append((x - 0.68, x + 0.68, sill, sill + 1.52))
    pierced(m, 0, depth, 0.64, LOW, slots, p['Stone'])
    for slot in slots:
        recess(m, *slot, 0.17, p, mullions=int(near), near=near)
    return m
