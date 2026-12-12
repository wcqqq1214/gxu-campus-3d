"""Visible architectural details from GXU's college gallery and matched street views."""

import math
from pathlib import Path

from facade_bands import frame
from geometry import Mesh, material
from shaw_entrance import shaw_transoms
from south_gate import inscription

YULIN = 'relation/11970573'
SHAW = 'relation/12875607'
MANAGEMENT = 'relation/11564915'
GATE = 'way/1501460937'


def finish(colors, name, linear_rgb, roughness, metallic=0):
    if name not in colors:
        colors[name] = material(name, linear_rgb, roughness, metallic)
    return colors[name]


def shaw_front(building, z, colors, entry):
    mesh = Mesh()
    granite = colors['shawPinkGranite']
    joint = finish(colors, 'shawStoneJoint', (0.090, 0.064, 0.058), 0.88)
    soffit = finish(colors, 'shawSoffit', (0.52, 0.49, 0.42), 0.80)
    for f in building['form']['facades']:
        if f['part'] != 'front-podium' or f['ring'] or f['edge'] not in (7, 8, 9):
            continue
        if f['edge'] == 8:
            silver = finish(colors, 'shawRaisedSilver', (0.88, 0.94, 1.00), 0.27, 0.34)
            dark_edge = finish(
                colors, 'shawLetterEdges', (0.16, 0.17, 0.18), 0.42, 0.48
            )
            mesh.extend(entry.build(z, colors, joint, soffit, silver, dark_edge))
            continue
        length, _, _, angle, point = frame(f)
        # The joint bed continues around both folds. Individual granite slabs
        # sit on its outer face, with a narrow recessed joint between neighbours.
        x, y = point(0.5, 0.054)
        mesh.box(x, y, z + 3.434, length, 0.08, 0.56, joint, angle)
        count = max(1, round(length / 0.64))
        pitch = length / count
        for j in range(count):
            x, y = point((j + 0.5) / count, 0.108)
            mesh.box(x, y, z + 3.434, pitch - 0.012, 0.028, 0.56, granite, angle)
        pane = f['rule']['panels'][0]
        # The glazing continues right up to both folds above the stone fascia.
        for lo, hi in ((0, pane['from']), (pane['to'], 1)):
            x, y = point((lo + hi) / 2, 0.025)
            mesh.box(
                x,
                y,
                z + (pane['top'] + pane['bottom']) / 2,
                (hi - lo) * length,
                0.03,
                pane['top'] - pane['bottom'],
                colors['shawCurtainGlass'],
                angle,
            )
            if (f['edge'] == 7 and hi == 1) or (f['edge'] == 9 and lo == 0):
                # Span the glass return up to the fold. The generic panel stops at
                # its configured inset, leaving its end lights without transoms.
                rx, ry = point((lo + hi) / 2, 0.11)
                for up, thickness in shaw_transoms(pane):
                    mesh.box(
                        rx,
                        ry,
                        z + up,
                        (hi - lo) * length,
                        0.12,
                        thickness,
                        colors['shawGlazingFrame'],
                        angle,
                    )
        # Thin mullions divide each wider structural bay seen in the official
        # head-on photograph; the structural bars remain at the panel joints.
        bay = (pane['to'] - pane['from']) / pane['columns']
        for j in range(pane['columns']):
            x, y = point(pane['from'] + (j + 0.5) * bay, 0.102)
            mesh.box(
                x,
                y,
                z + (pane['top'] + pane['bottom']) / 2,
                0.048,
                0.102,
                pane['top'] - pane['bottom'],
                colors['shawGlazingFrame'],
                angle,
            )
    core = next(p for p in building['form']['parts'] if p['id'] == 'stair-core')
    ring = core['polygons'][0][0]
    cy = min(y for x, y in ring)
    x0, x1 = min(x for x, y in ring), max(x for x, y in ring)
    middle = (x0 + x1) / 2
    top = core['height']
    # Tower rises from the podium. Narrow ribbon left of the four upright characters.
    low = 9.97
    mesh.box(
        x0 + 0.98,
        cy - 0.07,
        z + (low + top - 3.6) / 2,
        1.6,
        0.14,
        top - 3.6 - low,
        colors['glass'],
    )
    for x in (x0 + 0.19, x0 + 0.99, x0 + 1.77):
        mesh.box(
            x,
            cy - 0.16,
            z + (low + top - 3.6) / 2,
            0.075,
            0.07,
            top - 3.6 - low,
            colors['dark'],
        )
    mesh.box(
        x1 - 0.42,
        cy - 0.09,
        z + (low + top - 3.6) / 2,
        0.72,
        0.15,
        top - 3.6 - low,
        colors['glass'],
    )
    for i in range(6):
        mesh.box(
            x1 - 0.42,
            cy - 0.19,
            z + low + (top - 3.6 - low) * i / 5,
            0.72,
            0.07,
            0.065,
            colors['dark'],
        )
        mesh.box(
            x0 + 0.98,
            cy - 0.16,
            z + low + (top - 3.6 - low) * i / 5,
            1.6,
            0.07,
            0.075,
            colors['dark'],
        )
    mesh.ellipsoid(
        middle, cy - 0.09, z + top - 1.52, 0.56, 0.085, 0.56, colors['dark'], 24, 8
    )
    for i, c in enumerate('邵逸夫楼'):
        mesh.extend(
            inscription(
                c,
                middle + 0.42,
                cy - 0.12,
                z + top - 4.7 - i * 2.1,
                1.0,
                1.0,
                colors['wood'],
                False,
                flat=True,
                curve_resolution=2,
            )
        )
    return mesh


def gatehouse_trim(mesh, facades, z, height, silver, folded, stone):
    """Fold the skirting and roof edge around the five street-side corners."""
    faces = {f['edge']: f for f in facades}
    run = (4, 5, 6, 7, 8, 0, 1)

    # The eastern coping has 147 mm to the connector. Reduce the projection
    # there and intersect adjacent offset edges to share each mitre.
    def corner(i, d):
        a, b = run[max(i - 1, 0)], run[min(i, len(run) - 1)]
        p = faces[b]['start'] if i < len(run) else faces[b]['end']
        x, y = faces[a]['normal']
        u, v = faces[b]['normal']
        da = d * (0.58 if a == 8 else 1)
        db = d * (0.58 if b == 8 else 1)
        if a == b:
            return p[0] + x * da, p[1] + y * da
        det = x * v - y * u
        return p[0] + (da * v - db * y) / det, p[1] + (db * x - da * u) / det

    for profile in (
        [
            (0, -0.25),
            (0.122, -0.25),
            (0.122, 0.044),
            (0.145, 0.044),
            (0.145, 0.135),
            (0.122, 0.135),
            (0.122, 0.54),
            (0, 0.54),
        ],
        [(0, height - 0.10), (0.135, height - 0.10), (0.135, height), (0, height)],
    ):
        ends = [
            [(*corner(i, d), z + h) for d, h in profile] for i in range(len(run) + 1)
        ]
        mesh.face(ends[0][::-1], folded)
        mesh.face(ends[-1], folded)
        for first, last in zip(ends, ends[1:]):
            for j in range(len(profile) - 1):
                material = (
                    silver if len(profile) == 4 else stone if 2 <= j <= 4 else folded
                )
                mesh.face([first[j], first[j + 1], last[j + 1], last[j]], material)


def new_east_gatehouse(building, z, colors, detail):
    """11° street view and the reverse at 1:03 in newEastTour2025."""
    from new_east_neighbours import Elevation

    mesh = Mesh()
    shell, cladding, street, rear = Mesh(), Mesh(), Mesh(), Mesh()
    silver = finish(colors, 'gatehouseAluminium', (0.42, 0.45, 0.48), 0.40, 0.54)
    glass, folded = colors['dark'], colors['metal']
    height = building['height']
    ring = building['polygons'][0][0]
    indices = building['roofTriangles'][0]
    for i in range(0, len(indices), 3):
        shell.face([(*ring[k], z + height) for k in indices[i : i + 3]], folded)

    for f in building['form']['facades']:
        edge = f['edge']
        # The two step returns lie exactly on the commercial block walls.
        # Keep the roof vertices but leave the party wall to that shell.
        if edge in (2, 3):
            continue
        wall = Elevation(shell, f, z)
        span = wall.length
        front = edge == 0
        mid = span * 0.53
        out = 0.058 if edge == 8 else 0.11
        foot = 0.54
        head = 2.21
        radius = 1.0
        if front:
            for a, b in ((0, mid - radius), (mid + radius, span)):
                wall.panel(a, b, -0.25, height, 0, folded)
            wall.panel(mid - radius, mid + radius, head, height, 0, folded)
            # The half-disc is a real recess. Join the curved reveal back to
            # an inset sheet and terminate the cladding separately below it.
            window = Elevation(street, f, z)
            arc = [
                (
                    mid - radius * math.cos(i * math.pi / 20),
                    head - radius * math.sin(i * math.pi / 20),
                )
                for i in range(21)
            ]
            for (a, low), (b, high) in zip(arc, arc[1:]):
                wall.face(
                    [(a, 0, -0.25), (a, 0, low), (b, 0, high), (b, 0, -0.25)], folded
                )
                window.face(
                    [
                        (a, -0.18, low),
                        (b, -0.18, high),
                        (b, 0.165, high),
                        (a, 0.165, low),
                    ],
                    folded,
                )
                ua, ub = mid + (a - mid) * 1.065, mid + (b - mid) * 1.065
                va, vb = head + (low - head) * 1.065, head + (high - head) * 1.065
                window.face(
                    [
                        (ua, 0.165, va),
                        (a, 0.165, low),
                        (b, 0.165, high),
                        (ub, 0.165, vb),
                    ],
                    colors['wood'],
                )
                window.face(
                    [(ua, 0, va), (ua, 0.165, va), (ub, 0.165, vb), (ub, 0, vb)], folded
                )
            window.face([(u, -0.18, v) for u, v in reversed(arc)], glass)
            window.box(mid, head + 0.048, 2.16, -0.19, 0.205, 0.096, folded)
            window.box(mid, 1.565, 1.625, -0.184, 0.142, 0.074, silver)
            for j in range(-2, 3):
                window.box(mid + j * 0.373, 1.902, 0.041, -0.193, -0.08, 0.607, silver)
            if detail:
                for j in range(-4, 5):
                    u = j * 0.139
                    low = head - math.sqrt(radius**2 - u**2)
                    window.box(
                        mid + u,
                        (1.528 + low) / 2,
                        0.019,
                        -0.11,
                        -0.074,
                        1.528 - low,
                        folded,
                    )
        else:
            wall.panel(0, span, -0.25, height, 0, folded)

        skin = Elevation(cladding, f, z)
        # Smaller north window and a closed leaf on the short diagonal.
        # The shelter obscures the actual rear door position.
        cuts = []
        if edge == 4:
            back = Elevation(rear, f, z)
            center = span * 0.59
            cuts.append((center, 0.95, 1.12, 2.35))
            back.box(center, 1.735, 1.91, -0.02, 0.13, 1.24, folded)
            back.box(center, 1.73, 1.74, 0.116, 0.142, 1.09, glass)
            for j in (-1, 0, 1):
                back.box(center + j * 0.435, 1.74, 0.035, 0.132, 0.181, 1.09, silver)
            back.box(center, 1.146, 2.00, 0.075, 0.242, 0.09, silver)
            back.box(center, 2.034, 1.77, 0.118, 0.165, 0.04, silver)
        if edge == 5:
            back = Elevation(rear, f, z)
            center = span / 2
            cuts.append((center, 0.55, 0, 2.49))
            back.box(center, 1.325, 1.1, -0.015, 0.129, 2.33, glass)
            back.box(center, 0.56, 0.94, 0.118, 0.155, 0.76, folded)
            for j in (-1, 1):
                back.box(center + j * 0.51, 1.325, 0.081, 0.102, 0.19, 2.31, silver)
            for up in (0.945, 2.18, 2.46):
                back.box(center, up, 0.95, 0.11, 0.18, 0.07, silver)
            back.box(center, 0, 1.16, -0.035, 0.34, 0.36, colors['stone'])
            back.box(center - 0.36, 1.29, 0.035, 0.126, 0.225, 0.34, silver)
        count = round(span / 0.165)
        for i in range(count):
            u = (i + 0.5) * span / count
            intervals = [(foot - 0.01, height - 0.09)]
            if front and abs(u - mid) < 1.106:
                bottom = head - math.sqrt(
                    max(0, 1.065**2 - max(0, abs(u - mid) - 0.04) ** 2)
                )
                intervals = [(foot - 0.01, bottom), (head + 0.09, height - 0.09)]
            for center, half, low, top in cuts:
                if abs(u - center) < half + 0.035:
                    intervals = [(foot - 0.01, low), (top, height - 0.09)]
            for low, top in intervals:
                if top > low:
                    skin.vertical(u, low, top, 0.075, -0.006, out, silver)
    gatehouse_trim(
        cladding,
        building['form']['facades'],
        z,
        height,
        silver,
        folded,
        colors['stone'],
    )
    mesh.add_part('01_折角低房与平屋面', shell)
    mesh.add_part('02_银灰折板与压边', cladding)
    mesh.add_part('03_临街半圆窗与内凹窗台', street)
    mesh.add_part('04_院侧窗与估算门扇', rear)
    return mesh


RED_HOUSE = 'way/759096564'
HISTORIC_PAIR = {'way/759090364', 'way/842784665'}


def historic_windows(building, z, colors):
    """North-facing vertical bays have opaque spandrels between the three storeys."""
    mesh = Mesh()
    door = building['form']['entrances'][0]
    grey = finish(colors, 'historicSpandrel', (0.19, 0.205, 0.21), 0.76)
    for f in building['form']['facades']:
        bays = f['rule'].get('panels', [])
        if not bays:
            continue
        length, _, _, angle, point = frame(f)
        for p in bays:
            t = (p['from'] + p['to']) / 2
            w = (p['to'] - p['from']) * length
            x, y = point(t, 0.07)
            above_door = f['edge'] == door['edge'] and abs(t - door['t']) < 0.01
            if not above_door:
                mesh.box(x, y, z + 1.75, w, 0.09, 2.10, colors['shadeGlass'], angle)
                xx, yy = point(t, 0.135)
                mesh.box(xx, yy, z + 1.75, 0.055, 0.05, 2.10, colors['dark'], angle)
            for bottom, top in [(3.30 if above_door else 2.80, 3.73), (5.75, 6.85)]:
                xx, yy = point(t, 0.205)
                mesh.box(
                    xx, yy, z + (top + bottom) / 2, w, 0.09, top - bottom, grey, angle
                )
                for h in (bottom + 0.12, bottom + 0.25, top - 0.15):
                    xx, yy = point(t, 0.26)
                    mesh.box(xx, yy, z + h, w, 0.035, 0.033, colors['dark'], angle)
    return mesh


def red_house_ends(building, z, colors):
    mesh = Mesh()
    plaster = finish(colors, 'redHouseCream', (0.68, 0.45, 0.25), 0.87)
    for f in building['form']['facades']:
        length, u, n, angle, point = frame(f)
        # Wide horizontal plaster band interrupts the pink brickwork on all sides.
        x, y = point(0.5, 0.034)
        mesh.box(x, y, z + 3.56, length, 0.065, 1.32, plaster, angle)
        mesh.box(x, y, z + 0.38, length, 0.07, 0.76, colors['stone'], angle)
        if f['edge'] not in (0, 2):
            continue
        for t, bottom in [(0.14, 0.98), (0.14, 4.48), (0.5, 4.57)]:
            x, y = point(t, 0.095)
            mesh.box(x, y, z + bottom + 0.70, 0.94, 0.12, 1.4, colors['dark'], angle)
            x, y = point(t, 0.18)
            mesh.box(x, y, z + bottom + 0.7, 0.84, 0.08, 0.06, colors['white'], angle)
        for i in range(3):
            height = (3 - i) * 0.14
            x, y = point(0.5, 0.24 + i * 0.33)
            mesh.box(x, y, z + height / 2, 2.45, 0.34, height, colors['stone'], angle)
        # Short-end roof vent, as seen above the tiled eave in the college photo.
        h = building['form']['height']

        def v(t, depth, up):
            px, py = point(0.5 + t / length, depth)
            return px, py, z + h + up

        front = -1.95
        peak = 1.78
        verts = [v(-1.65, front, 0.62), v(1.65, front, 0.62), v(0, front, peak)]
        mesh.face(verts, plaster)
        for s in (-1, 1):
            mesh.face(
                [
                    v(s * 1.82, front + 0.18, 0.56),
                    v(0, front + 0.18, peak + 0.13),
                    v(0, -4.3, peak + 0.13),
                    v(s * 1.82, -4.3, 0.56),
                ],
                colors['red'],
            )
        mesh.face(
            [
                v(-0.93, front + 0.025, 0.71),
                v(0.93, front + 0.025, 0.71),
                v(0, front + 0.025, 1.38),
            ],
            colors['dark'],
        )
    return mesh


def arts_court_wall(mesh, facade, band, entry, z, colors, detail):
    """West court, local metres along the clockwise ring and out into the court."""
    length, _, _, angle, point = frame(facade)
    edge = facade['edge']
    tile = colors['biIvoryTile'] if detail else colors['pink']
    rose = colors['biRoseTile'] if detail else colors['artsRose']
    stone, sash = colors['white'], colors['dark']

    def p(x, out, h):
        return (*point(x / length, out), z + h)

    def box(x, out, h, w, d, t, mat):
        mesh.box(*p(x, out, h), w, d, t, mat, angle)

    def panel(a, b, low, high, out, mat):
        corners = [(b, low), (a, low), (a, high), (b, high)]
        uv = (
            [(x / 0.8, h / 0.8) for x, h in corners]
            if detail and mat in (tile, rose)
            else None
        )
        mesh.face([p(x, out, h) for x, h in corners], mat, uvs=uv)

    # Continuous parapet and coping above the top lights. The northwest end
    # seen at 49° and 112° is a blind return with a tall slot between two fins.
    box(length / 2, 0.14, 10.97, length + 0.06, 0.39, 0.14, colors['artsRose'])
    panel(0, length, 9.65, 10.88, 0.17, tile)
    if edge == 12:
        panel(0, length, 0, 9.65, 0.15, tile)
        panel(0.49 * length, 0.66 * length, 0.18, 10.78, 0.19, sash)
        for f in (0.49, 0.66):
            box(f * length, 0.46, 5.45, 0.23, 0.94, 10.72, colors['pink'])
        box(length * 0.575, 0.45, 10.81, length * 0.17 + 0.24, 1.02, 0.16, stone)
        return

    bays = [(win['from'] * length, win['to'] * length) for win in band['windows']]
    if edge == 9:
        # Match the opposite return in the head-on Environment photograph.
        bays = [(length - b, length - a) for a, b in reversed(bays)]
    if edge == 10:
        for j in range(1, 9):
            box(j * length / 9, 0.2, 7.91, 0.34, 0.29, 3.54, colors['pink'])
        box(length / 2, 0.19, 6.16, length, 0.32, 0.16, stone)
    else:
        for h in (3.32, 6.58, 9.63):
            box(length / 2, 0.32, h, length, 0.65, 0.11, stone)
        x = 0.24 if edge == 9 else length - 0.24
        mesh.cylinder(
            *p(x, 0.25, 5.23), 0.066, 10.33, colors['stone'], 8 if detail else 5
        )

    # With the canopy door group occupying the middle three ground-floor bays,
    # carry the reveals down only on the outer six. Keep the glass behind the tile.
    pitch = facade['height'] / facade['levels']
    for level in range(3):
        lo = (level + 0.56 - band['heightRatio'] / 2) * pitch
        hi = lo + pitch * band['heightRatio']
        rows = [(0, length, bays)]
        if level == 0 and edge == 10:
            door = entry['t'] * length
            half = entry['width'] / 2 + entry['shelter']['pierWidth'] / 2
            rows = [(0, door - half, bays[:3]), (door + half, length, bays[6:])]
        for start, end, spans in rows:
            if detail:
                panel(start, end, level * pitch, lo, 0.15, tile)
                panel(start, end, hi, min((level + 1) * pitch, 9.65), 0.15, tile)
            else:
                panel(
                    start,
                    end,
                    level * pitch,
                    min((level + 1) * pitch, 9.65),
                    0.012,
                    tile,
                )
            cursor = start
            for a, b in spans:
                if detail:
                    panel(cursor, a, lo, hi, 0.15, tile)
                    cursor = b
                w = b - a
                reflected = edge == 10 and (
                    (level == 1 and 10 < a < 23) or (level == 2 and 4 < a < 11)
                )
                glass = colors['metal'] if reflected else colors['glass']
                panel(a, b, lo, hi, 0.042, glass)
                if not detail:
                    panel(a - 0.10, b + 0.10, lo - 0.135, lo, 0.18, rose)
                    continue
                # Four returns from the darker frame to the tiled opening.
                corners = [(b, lo), (a, lo), (a, hi), (b, hi)]
                for (x, h), (u, v) in zip(corners, corners[1:] + corners[:1]):
                    mesh.face(
                        [p(x, 0.15, h), p(u, 0.15, v), p(u, 0.04, v), p(x, 0.04, h)],
                        stone,
                    )
                box(
                    (a + b) / 2,
                    0.14,
                    lo - 0.075,
                    w + 0.20,
                    0.24,
                    0.14,
                    colors['artsRose'],
                )
                panel(a - 0.1, b + 0.1, lo - 0.14, lo, 0.269, rose)
                panel(a, b, hi - 0.43, hi - 0.37, 0.075, sash)
                for x in (a + 0.035, (a + b) / 2, b - 0.035):
                    panel(x - 0.031, x + 0.031, lo, hi, 0.068, sash)
                if reflected:
                    panel(a, b, hi - 0.37, hi, 0.052, colors['glass'])
                if edge != 10 or level < 2:
                    for k in range(1, 14):
                        x = a + w * k / 14
                        panel(x - 0.012, x + 0.012, lo, hi, 0.126, sash)
                    panel(a, b, lo + 0.76, lo + 0.79, 0.134, sash)
            if detail:
                panel(cursor, end, lo, hi, 0.15, tile)
    if detail and edge in (9, 11):
        # The lowest unit on the north return is wall-mounted below the ledge.
        for x, h in (
            [(5.3, 3.65), (6.42, 3.65)]
            if edge == 9
            else [(2.15, 6.91), (5.46, 6.91), (6.59, 6.91), (5.7, 3.65), (9.8, 2.81)]
        ):
            box(x, 0.42, h, 0.92, 0.41, 0.54, colors['stone'])
            if h < 3.32:
                for u in (x - 0.24, x + 0.28):
                    box(u, 0.14, h - 0.40, 0.075, 0.11, 0.42, colors['metal'])
                    box(u, 0.365, h - 0.29, 0.075, 0.50, 0.06, colors['metal'])
                    mesh.line(
                        p(u, 0.16, h - 0.56),
                        p(u, 0.51, h - 0.30),
                        0.025,
                        colors['metal'],
                        4,
                    )
            panel(x - 0.38, x + 0.14, h - 0.215, h + 0.215, 0.638, colors['metal'])
            for k in range(5):
                y = h - 0.16 + k * 0.08
                panel(x - 0.37, x + 0.13, y, y + 0.02, 0.65, sash)


def arts_canopy_trim(building, z, colors, detail):
    """Clad the mapped canopy in place, using its own front edge and piers."""
    mesh = Mesh()
    part = building['form']['parts'][0]
    opening = part['openBelow']
    a, b = part['polygons'][0][0][4:6]
    length = math.dist(a, b)
    angle = math.atan2(b[1] - a[1], b[0] - a[0])
    u, v = math.cos(angle), math.sin(angle)
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    stone = colors['white']
    mesh.box(cx, cy, z + 4.10, length + 0.18, 0.56, 0.10, stone, angle)
    mesh.box(cx - v * 0.07, cy + u * 0.07, z + 3.58, length, 0.16, 0.46, stone, angle)
    if detail:
        joint = colors['metal']

        def seam(x, h, w, t):
            mesh.face(
                [
                    (cx + u * d - v * 0.16, cy + v * d + u * 0.16, z + y)
                    for d, y in [(x + w, h), (x, h), (x, h + t), (x + w, h + t)]
                ],
                joint,
            )

        for i in range(-8, 9):
            seam(i * length / 18, 3.35, 0.015, 0.70)
        seam(-length / 2, 3.67, length, 0.016)
        for column in opening['columns'][:4]:
            for i in range(1, 6):
                mesh.box(
                    *column['center'],
                    z + opening['clearHeight'] - i * 0.51,
                    column['width'] + 0.014,
                    column['depth'] + 0.014,
                    0.018,
                    joint,
                    column['angle'],
                )
    return mesh


def arts_entry_sign(building, z, colors, detail):
    mesh = Mesh()
    entry = next(e for e in building['form']['entrances'] if e.get('shelter'))
    walls = {f['edge']: f for f in building['form']['facades']}
    front = walls[entry['edge']]
    _, _, n, angle, _ = frame(front)
    roof = entry['shelter']
    cx, cy = roof['passages'][1][-1]
    tx, ty = -n[1], n[0]

    def at(x, depth, h):
        return cx + tx * x - n[0] * depth, cy + ty * x - n[1] * depth, z + h

    # Daylight shows between the freestanding letters and the second floor.
    ink = colors['dark']
    for dx in (-2.9, -1.5, 0, 1.5, 2.9):
        mesh.box(*at(dx, 0.29, 4.82), 0.044, 0.062, 1.47, colors['metal'], angle)
        if detail:
            mesh.line(at(dx, 0.29, 5.38), at(dx, 1.42, 3.80), 0.025, colors['metal'], 5)
    for h in (4.24, 4.76, 5.42):
        mesh.box(*at(0, 0.23, h), 6.04, 0.08, 0.04, colors['metal'], angle)
    for text, width, height, up in [
        ('艺术学院', 6.0, 1.12, 5.24),
        ('SCHOOL OF ARTS', 4.87, 0.34, 4.40),
    ]:
        glyph = inscription(
            text,
            0,
            0,
            0,
            width,
            height,
            ink,
            False,
            flat=True,
            curve_resolution=3 if detail else 2,
            font_path=Path(__file__).parent / 'fonts/GXUArtsSign.ttf',
        )
        stretch = width / (2 * max(x for x, _, _ in glyph.v))
        glyph.v = [at(x * stretch, 0.15, up + h) for x, _, h in glyph.v]
        mesh.extend(glyph)

    # The original approach pavement meets the mapped canopy at its foot.
    # Three risers occupy the first metre inside its front edge. The raised
    # landing continues to the doors, below their transoms and between the columns.
    floor = roof['floorHeight']
    run = 0.32
    rise = 0.12
    full_depth = math.dist(roof['passages'][1][0], roof['passages'][1][-1])
    width = entry['width'] + 0.28
    for j in range(3):
        d = (j + 0.5) * run
        mesh.box(
            *at(0, d, floor + (j + 1) * rise / 2),
            width,
            run,
            (j + 1) * rise,
            colors['stone'],
            angle,
            bottom=False,
        )
    remaining = full_depth - 3 * run
    d = 3 * run + remaining / 2
    mesh.box(
        *at(0, d, floor + 0.18),
        width,
        remaining,
        0.36,
        colors['stone'],
        angle,
        bottom=False,
    )
    for side in (-1, 1):
        dx = side * (width / 2 + 0.32)
        mesh.box(
            *at(dx, 0.6, floor + 0.30),
            0.62,
            1.20,
            0.60,
            colors['stone'],
            angle,
            bottom=False,
        )
        mesh.box(*at(dx, 0.6, floor + 0.64), 0.78, 1.40, 0.09, colors['white'], angle)
    if detail:
        for j in range(3):
            mesh.box(
                *at(0, j * run, floor + (j + 1) * rise - 0.023),
                width,
                0.052,
                0.045,
                colors['metal'],
                angle,
            )
        for passage in roof['passages']:
            x, y = passage[0]
            for dx in (-0.12, 0.12):
                mesh.box(
                    x + tx * dx + n[0] * 0.24,
                    y + ty * dx + n[1] * 0.24,
                    z + 1.56,
                    0.038,
                    0.06,
                    0.59,
                    colors['metal'],
                    angle,
                )
    for edge in (9, 10, 11, 12):
        band = walls[10 if edge == 10 else 11]['rule']['windowBands']
        arts_court_wall(mesh, walls[edge], band, entry, z, colors, detail)
    return mesh


def continuing_canopy(mesh, entry, z, colors):
    """Rounded metal fascia over the north courtyard entrance, seen at 122°."""
    angle = math.radians(entry['bearing'])
    n = (math.sin(angle), math.cos(angle))
    t = (n[1], -n[0])
    x, y = entry['center']
    width = entry['stairFlight']['width']
    top = entry['landingHeight'] + 3.45
    finish_index = finish(
        colors, 'continuingCanopyMetal', (0.59, 0.55, 0.46), 0.46, 0.31
    )

    def vertex(along, depth, height):
        return (
            x + t[0] * along + n[0] * depth,
            y + t[1] * along + n[1] * depth,
            z + height,
        )

    # Closed half-round nose joined to the level soffit and roof in one profile.
    section = [(0, top), (0.86, top)]
    for i in range(1, 13):
        a = math.pi * i / 12
        section.append((0.86 + 0.36 * math.sin(a), top - 0.36 + 0.36 * math.cos(a)))
    section.append((0, top - 0.72))
    ends = [[vertex(s * width / 2, d, h) for d, h in section] for s in (-1, 1)]
    mesh.face(ends[0], finish_index)
    mesh.face(ends[1][::-1], finish_index)
    for i in range(len(section)):
        j = (i + 1) % len(section)
        mesh.face([ends[0][i], ends[1][i], ends[1][j], ends[0][j]], finish_index)
    for along in (-width * 0.36, width * 0.36):
        px, py, pz = vertex(along, 0.38, (top - 0.72 + entry['landingHeight']) / 2)
        mesh.box(
            px,
            py,
            pz,
            0.37,
            0.55,
            top - 0.72 - entry['landingHeight'],
            colors['stone'],
            -angle,
        )


def physics_lobby(mesh, entry, z, colors, form):
    """Glazed vestibule, rectangular stone surround and transom seen from due south."""
    p = entry['attachedPortico']
    floor = p['platformHeight']
    width = entry['width']
    n = math.radians(entry['bearing'])
    nx, ny = math.sin(n), math.cos(n)
    x, y = entry['center']
    dark = finish(colors, 'physicsVestibuleGlass', (0.085, 0.107, 0.105), 0.30, 0.25)

    def box(dx, offset, up, w, depth, h, material):
        mesh.box(
            x + ny * dx + nx * offset,
            y - nx * dx + ny * offset,
            z + up,
            w,
            depth,
            h,
            material,
            -n,
        )

    # Standard attached-portico door panels remain behind these flush frames.
    for side in (-1, 1):
        box(
            side * (width / 2 + 0.16),
            0.20,
            floor + 1.36,
            0.32,
            0.28,
            2.72,
            colors['stone'],
        )
        box(side * (width / 2 + 0.89), 0.10, floor + 1.30, 1.05, 0.12, 2.60, dark)
    box(0, 0.23, floor + 2.68, width + 0.64, 0.31, 0.30, colors['stone'])
    for dx in (-width / 4, 0, width / 4):
        box(dx, 0.134, floor + 1.26, 0.065, 0.065, 2.52, colors['dark'])
    low = floor + 2.88
    high = p['clearHeight'] - 0.06
    box(0, 0.09, (low + high) / 2, width + 2.85, 0.12, high - low, dark)
    for j in range(7):
        dx = (j - 3) * (width + 2.8) / 6
        box(dx, 0.18, (low + high) / 2, 0.06, 0.055, high - low, colors['white'])

    # The due-south frame shows narrower panes and paired transoms within
    # the broad structural grid of the southwest curtain wall.
    wall = next(
        f
        for f in form.get('facades', [])
        if f['edge'] == entry['edge'] and f['ring'] == 0
    )
    pane = next(p for p in wall['rule']['panels'] if p['id'] == 'south-glazing')
    length, _, _, angle, point = frame(wall)
    width = (pane['to'] - pane['from']) * length
    height = pane['top'] - pane['bottom']
    for i in range(pane['columns']):
        t = pane['from'] + (i + 0.5) / pane['columns'] * (pane['to'] - pane['from'])
        xx, yy = point(t, 0.098)
        mesh.box(
            xx,
            yy,
            z + (pane['top'] + pane['bottom']) / 2,
            0.047,
            0.05,
            height,
            colors['metal'],
            angle,
        )
    xx, yy = point((pane['from'] + pane['to']) / 2, 0.115)
    for i in range(pane['rows']):
        mesh.box(
            xx,
            yy,
            z + pane['bottom'] + (i + 0.58) * height / pane['rows'],
            width,
            0.055,
            0.062,
            colors['metal'],
            angle,
        )


def continuing_roof_edge(mesh, a, b, height, colors):
    """Open the slatted parapet at the street end seen above the gate in the 292° panorama."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    angle = math.atan2(dy, dx)
    if min(a[0], b[0]) > 518:
        span = length
    elif a[1] < -658 and b[1] < -658 and a[0] > b[0]:
        # Two southern end bays are visible before the tall solid rear cornice.
        span = min(length, 11.0)
    else:
        return False

    def box(start, end, up, depth, tall, material):
        t = (start + end) / (2 * length)
        mesh.box(
            a[0] + dx * t,
            a[1] + dy * t,
            height + up,
            end - start,
            depth,
            tall,
            material,
            angle,
        )

    if span < length:
        # In the overhead view the central run is ribbed in plan. Leave
        # open slots under the broad southern eave seen in the 292° photo.
        start, end = 19.25, 59.15
        white = colors['white']
        for lo, hi in ((span, start), (end, length - 0.14)):
            box(lo, hi, 0.40, 0.25, 0.8, white)
        box(start, end, 0.095, 0.28, 0.19, white)
        box(start - 0.16, end + 0.16, 0.792, 1.10, 0.162, white)
        box(start - 0.09, end + 0.09, 0.684, 0.89, 0.078, colors['stone'])
        for up in (0.30, 0.438, 0.576):
            box(start, end, up, 0.085, 0.048, colors['dark'])
        for i in range(14):
            t = start + (end - start) * i / 13
            box(t - 0.078, t + 0.078, 0.431, 0.27, 0.524, white)

        def roof_bar(u, depth, w, d, h, tall, mat):
            mesh.box(
                a[0] + (dx * u + dy * depth) / length,
                a[1] + (dy * u - dx * depth) / length,
                height + h,
                w,
                d,
                tall,
                mat,
                angle,
            )

        # Recess the rear rail and tie each transverse rib into it. Low
        # divisions at the two ends follow the breaks in medical.jpg.
        roof_bar(
            (start + end) / 2, 4.32, end - start, 0.21, 0.32, 0.66, colors['metal']
        )
        for i in range(43):
            u = start + 0.15 + (end - start - 0.30) * i / 42
            roof_bar(u, 2.20, 0.132, 4.20, 0.624, 0.181, colors['metal'])
        for u, depth in ((4.28, 14.4), (9.42, 14.4), (17.35, 14.4), (67.16, 11.7)):
            roof_bar(u, depth / 2 + 0.14, 0.32, depth, 0.254, 0.53, white)
            roof_bar(
                u, depth / 2 + 0.14, 0.42, depth + 0.045, 0.54, 0.066, colors['stone']
            )
    box(0, span, 0.15, 0.25, 0.30, colors['white'])
    for up in (0.45, 0.62, 0.79, 0.96):
        box(0, span, up, 0.11, 0.065, colors['dark'])
    bays = max(1, round(span / 3.10))
    for i in range(bays):
        midpoint = span * (i + 0.5) / bays
        box(midpoint - 0.12, midpoint + 0.12, 0.64, 0.25, 0.68, colors['white'])
    return True


def continuing_street_front(building, z, colors):
    """Warm sill panels and narrow white pilasters on the photographed shop frontage."""
    mesh = Mesh()
    face = next(
        f for f in building['form']['facades'] if f['edge'] == 2 and f['ring'] == 0
    )
    band = face['rule']['windowBands']
    length, _, _, angle, point = frame(face)
    fh = face['height'] / face['levels']
    finish_index = finish(colors, 'continuingStreetOchre', (0.63, 0.48, 0.31), 0.82)
    for i, bay in enumerate(band['windows']):
        lo, hi = bay['from'], bay['to']
        # The return closest to the gate has dark open rails in place of
        # a peach panel. The thin mid-bay pilasters join the paired lights.
        start = lo + 3.40 / length if i == 0 else lo
        x, y = point((start + hi) / 2, 0.064)
        for level in range(1, int(face['levels'])):
            mesh.box(
                x,
                y,
                z + (level + 0.12) * fh,
                (hi - start) * length,
                0.149,
                0.713,
                finish_index,
                angle,
            )
        if i:
            x, y = point((lo + hi) / 2, 0.139)
            mesh.box(
                x,
                y,
                z + (fh + face['height'] - 0.068) / 2,
                0.162,
                0.32,
                face['height'] - fh - 0.068,
                colors['white'],
                angle,
            )
        x, y = point(lo - 0.006, 0.172)
        mesh.box(
            x,
            y,
            z + (fh + face['height']) / 2,
            0.21,
            0.34,
            face['height'] - fh,
            colors['white'],
            angle,
        )
    return mesh
