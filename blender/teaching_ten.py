"""东校园十教。南门细部取自 2020 年视频，圆形屋面取自 2025 年影像。"""

import math

from geometry import Mesh

PORTAL = 6.1
SCREEN = 3.95
ENTRY_BACK = -13.9


def wall_face(mesh, a, b, bottom, top, mat):
    mesh.face([(*a, bottom), (*b, bottom), (*b, top), (*a, top)], mat)


def front_y(x, footprint):
    for a, b in zip(footprint, footprint[1:]):
        if max(a[1], b[1]) < -16 and min(a[0], b[0]) <= x <= max(a[0], b[0]):
            return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
    raise ValueError('South lobby does not intersect the teaching-ten frontage')


def edge_sections(a, b):
    """Split only the outer front arc at the two jambs."""
    cuts = [0, 1]
    front = max(a[1], b[1]) < -16 and max(abs(a[0]), abs(b[0])) < 10
    if front:
        cuts += [
            (x - a[0]) / (b[0] - a[0])
            for x in (-PORTAL, PORTAL)
            if min(a[0], b[0]) < x < max(a[0], b[0])
        ]
    pts = [(a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])) for t in sorted(cuts)]
    for u, v in zip(pts, pts[1:]):
        yield u, v, front and abs((u[0] + v[0]) / 2) < PORTAL


def shares_edge(point, ring):
    x, y = point
    for a, b in zip(ring, ring[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        dot = (x - a[0]) * dx + (y - a[1]) * dy
        if (
            0 <= dot <= dx * dx + dy * dy
            and abs((x - a[0]) * dy - (y - a[1]) * dx) < 1e-6
        ):
            return True
    return False


def windows(mesh, a, b, z, h, C, detail):
    length = math.dist(a, b)
    if length < 0.2:
        return
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    nx, ny = uy, -ux
    x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    angle = math.atan2(uy, ux)
    tall = y >= 26
    stair = tall and ((abs(x) < 8 and y < 35.5) or (abs(x) > 24 and y > 39))
    # Solid fan faces and glazed radial returns alternate in the gallery photograph.
    radial = math.hypot(x, y)
    blank = not tall and radial > 20 and abs((ux * x + uy * y) / radial) < 0.55
    east_end = 31 < x < 33 and 27 < y < 38 and abs(uy) > 0.96
    if east_end:
        # 2019-03-05 east street view: plain end wall and a narrow stack beside the stair.
        for floor in range(1, 6):
            mesh.box(
                32.32, 36.5, z + 1.75 + floor * 3.3, 0.10, 0.85, 1.45, C['tenGlass']
            )
        return
    west_slit = -21 < x < -19 and -3 <= y <= 5
    if west_slit:
        blank = False
    tall_return = not tall and y < -15 and 9 < abs(x) < 13 and abs(uy) > 0.77
    if tall_return:
        # Inward-facing, tall glazed bays on both sides of the entry (booklet p. 34).
        u = (x - ux * length * 0.35 + nx * 0.04, y - uy * length * 0.35 + ny * 0.04)
        v = (x + ux * length * 0.35 + nx * 0.04, y + uy * length * 0.35 + ny * 0.04)
        wall_face(mesh, u, v, z + 0.85, z + h - 0.65, C['tenGlass'])
        for f in (1, 2):
            mesh.box(
                x + nx * 0.08,
                y + ny * 0.08,
                z + f * 3.3,
                length * 0.72,
                0.16,
                0.25,
                C['tenTrim'],
                angle,
            )
        if detail:
            for t in (-0.22, 0, 0.22):
                mesh.box(
                    x + ux * length * t + nx * 0.07,
                    y + uy * length * t + ny * 0.07,
                    z + h / 2 + 0.1,
                    0.085,
                    0.12,
                    h - 1.5,
                    C['tenTrim'],
                    angle,
                )
        return
    count = max(1, round(length / 4))
    bay = length / count
    for i in range(count):
        t = (i + 0.5) / count
        cx, cy = a[0] + ux * length * t, a[1] + uy * length * t
        if not blank:
            width = bay * (0.88 if stair else 0.72)
            height = 0.6 if stair or west_slit else 1.83
            for f in range(round(h / 3.3)):
                bottom = z + f * 3.3 + 0.95
                l = (cx - ux * width / 2 + nx * 0.035, cy - uy * width / 2 + ny * 0.035)
                r = (cx + ux * width / 2 + nx * 0.035, cy + uy * width / 2 + ny * 0.035)
                wall_face(mesh, l, r, bottom, bottom + height, C['tenGlass'])
                if detail and width > 1:
                    mesh.box(
                        cx + nx * 0.065,
                        cy + ny * 0.065,
                        bottom + height / 2,
                        0.07,
                        0.085,
                        height,
                        C['tenTrim'],
                        angle,
                    )
                    mesh.box(
                        cx + nx * 0.07,
                        cy + ny * 0.07,
                        bottom,
                        width + 0.1,
                        0.14,
                        0.10,
                        C['tenTrim'],
                        angle,
                    )
        if tall and not stair and bay > 2:
            px = cx - ux * bay * 0.48 + nx * 0.16
            py = cy - uy * bay * 0.48 + ny * 0.16
            if detail:
                mesh.box(px, py, z + h / 2, 0.28, 0.36, h, C['white'], angle)
            else:
                wall_face(
                    mesh,
                    (px - ux * 0.14, py - uy * 0.14),
                    (px + ux * 0.14, py + uy * 0.14),
                    z,
                    z + h,
                    C['tenTrim'],
                )
    if detail:
        for f in range(1, round(h / 3.3)):
            mesh.box(
                x + nx * 0.045,
                y + ny * 0.045,
                z + f * 3.3,
                length,
                0.12,
                0.20 if blank else 0.10,
                C['tenTrim'],
                angle,
            )


def lobby(z, footprint, C, detail):
    m = Mesh()
    x0, x1 = -PORTAL, PORTAL
    left, right = front_y(x0, footprint), front_y(x1, footprint)
    # The front wall is open all the way back to the glazed screen.
    wall_face(m, (x0, left), (-SCREEN, ENTRY_BACK), z + 0.27, z + 9.9, C['tenWall'])
    wall_face(m, (SCREEN, ENTRY_BACK), (x1, right), z + 0.27, z + 9.9, C['tenWall'])
    wall_face(
        m, (-SCREEN, ENTRY_BACK), (SCREEN, ENTRY_BACK), z + 0.27, z + 9.9, C['tenGlass']
    )
    xs = sorted({x0, x1, *(x for x, y in footprint if x0 < x < x1 and y < -16)})
    for base, top in [(0.27, 0.39), (6.02, 6.62), (9.0, 9.9)]:
        # The mapped roof already closes the top of the upper soffit.
        for a, b in zip(xs, xs[1:]):
            front_a, front_b = (a, front_y(a, footprint)), (b, front_y(b, footprint))
            poly = [
                front_a,
                front_b,
                (b * SCREEN / PORTAL, ENTRY_BACK),
                (a * SCREEN / PORTAL, ENTRY_BACK),
            ]
            wall_face(m, front_a, front_b, z + base, z + top, C['tenWall'])
            m.face([(*p, z + base) for p in reversed(poly)], C['tenTrim'])
            if top < 9.9:
                m.face([(*p, z + top) for p in poly], C['tenTrim'])

    # The balcony lip wraps beyond the two side jambs and over the flanking windows.
    sections = 20 if detail else 6
    xs_lip = [-8.8 + i * 17.6 / sections for i in range(sections + 1)]

    def rim_y(x):
        # Return the curved fascia to the side wings; deepest over the glass doors.
        return front_y(x, footprint) - (0.14 + 0.98 * (1 - (x / 8.8) ** 2))

    for a, b in zip(xs_lip, xs_lip[1:]):
        ay, by = front_y(a, footprint), front_y(b, footprint)
        u, v = (a, rim_y(a)), (b, rim_y(b))
        wall_face(m, u, v, z + 6.02, z + 6.76, C['tenWall'])
        strip = [u, v, (b, by), (a, ay)]
        m.face([(*p, z + 6.02) for p in reversed(strip)], C['tenTrim'])
        m.face([(*p, z + 6.76) for p in strip], C['tenTrim'])
        if detail:
            m.line((*u, z + 7.12), (*v, z + 7.12), 0.042, C['metal'], 6)
        else:
            wall_face(m, u, v, z + 7.08, z + 7.16, C['tenTrim'])
    if detail:
        for x in xs_lip[::3]:
            m.box(
                x,
                rim_y(x),
                z + 6.94,
                0.045,
                0.045,
                0.38,
                C['metal'],
            )
    # Upper gallery has masonry between the small openings, unlike the door screen.
    for x in (-2.9, -0.95, 0.95, 2.9):
        m.box(x, ENTRY_BACK - 0.025, z + 7.82, 0.45, 0.12, 2.4, C['tenWall'])
    for x in (-3.05, 3.05):
        m.cylinder(
            x, front_y(x, footprint) + 0.68, z + 7.74, 0.19, 2.52, C['tenTrim'], 12
        )
    # Each tread ends at the next riser; the upper tread follows the curved landing.
    for i in range(3):
        front = -20.35 + i * 0.40
        top = z + (i + 1) * 0.13
        wall_face(m, (x0, front), (x1, front), top - 0.13, top, C['slate'])
        for a, b in zip(xs, xs[1:]):
            ya, yb = (
                (front_y(a, footprint), front_y(b, footprint))
                if i == 2
                else (front + 0.40, front + 0.40)
            )
            m.face(
                [(a, front, top), (b, front, top), (b, yb, top), (a, ya, top)],
                C['slate'],
            )
        for x in (x0, x1):
            back = front_y(x, footprint) if i == 2 else front + 0.40
            edge = [(x, front), (x, back)]
            wall_face(m, *(edge if x > 0 else reversed(edge)), z, top, C['slate'])
    if not detail:
        for x in (-2.25, 0, 2.25):
            m.box(x, ENTRY_BACK - 0.1, z + 1.47, 0.12, 0.14, 2.16, C['metal'])
        m.box(0, ENTRY_BACK - 0.1, z + 2.56, 4.62, 0.14, 0.12, C['metal'])
    if detail:
        for i in range(9):
            x = -SCREEN + i * 2 * SCREEN / 8
            m.box(x, ENTRY_BACK - 0.06, z + 3.17, 0.075, 0.12, 5.56, C['tenTrim'])
        for h in (2.52, 3.05, 3.66, 4.65, 5.58):
            m.box(0, ENTRY_BACK - 0.07, z + h, 2 * SCREEN, 0.13, 0.075, C['tenTrim'])
        # Inner frame around the central four glazed door leaves.
        for x in (-2.25, -1.125, 0, 1.125, 2.25):
            m.box(x, ENTRY_BACK - 0.13, z + 1.46, 0.10, 0.12, 2.14, C['metal'])
        m.box(0, ENTRY_BACK - 0.13, z + 2.54, 4.6, 0.14, 0.15, C['metal'])
    return m


def east_door_landing(mesh, z, C):
    # East street view, 2019-03-05: the solid street-side cheek screens stairs
    # approaching along the wall from the south. Keep the threshold under the door.
    wall, cheek, street = 32.15, 33.78, 33.95
    landing, north = 33.85, 36.85
    sill = z + 0.20
    # The outer edge runs down to 3.37 m beside the paving.
    bottom = z - 0.85
    tread, rise = 0.32, 0.16
    toe = landing - 4 * tread
    previous = bottom
    for step in range(5):
        y = toe + step * tread
        end = y + tread if step < 4 else north
        top = sill - (4 - step) * rise
        wall_face(mesh, (wall, y), (cheek, y), previous, top, C['slate'])
        mesh.face(
            [(wall, y, top), (cheek, y, top), (cheek, end, top), (wall, end, top)],
            C['tenTrim'],
        )
        wall_face(mesh, (wall, end), (wall, y), bottom, top, C['slate'])
        if step < 4:
            wall_face(mesh, (cheek, end), (cheek, y), top, sill, C['slate'])
        previous = top

    mesh.face(
        [
            (cheek, toe, sill),
            (street, toe, sill),
            (street, north, sill),
            (cheek, north, sill),
        ],
        C['tenTrim'],
    )
    wall_face(mesh, (cheek, toe), (street, toe), bottom, sill, C['slate'])
    wall_face(mesh, (street, toe), (street, north), bottom, sill, C['slate'])
    wall_face(mesh, (street, north), (wall, north), bottom, sill, C['slate'])
    mesh.face(
        [
            (wall, north, bottom),
            (street, north, bottom),
            (street, toe, bottom),
            (wall, toe, bottom),
        ],
        C['slate'],
    )


def teaching_ten(l, b, z, C, detail=True):
    m = Mesh()
    e = b['architecture']
    parts = e['parts']
    edges = [(p, ring) for p in parts for poly in p['polygons'] for ring in poly]
    facade = Mesh()
    for p in parts:
        part = Mesh()
        h = p['height']
        drum = p['name'] == '中央圆形高屋面'
        if h == 13.2 and not drum:
            raise ValueError(
                'Prepare teaching-ten circular roof before generating its mesh'
            )
        for poly, tri in zip(p['polygons'], p['triangles']):
            flat = [v for ring in poly for v in ring[:-1]]
            for i in range(0, len(tri), 3):
                part.face(
                    [(*flat[k], z + h) for k in tri[i : i + 3]],
                    C['slate'] if p['name'] == '北侧六层教学翼' else C['paleRoof'],
                )
            for index, ring in enumerate(poly):
                area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:]))
                ordered = ring if (area > 0) == (index == 0) else ring[::-1]
                for a, b0 in zip(ordered, ordered[1:]):
                    mid = ((a[0] + b0[0]) / 2, (a[1] + b0[1]) / 2)
                    neighbor = next(
                        (
                            o['height']
                            for o, r in edges
                            if o is not p and shares_edge(mid, r)
                        ),
                        -1.05 if p['name'] == '北侧六层教学翼' else -0.3,
                    )
                    if neighbor >= h:
                        continue
                    for u, v, opening in edge_sections(a, b0):
                        if opening:
                            continue
                        finish = (
                            C['tenTrim']
                            if p['name'] == '北侧六层教学翼'
                            else C['tenWall']
                        )
                        wall_face(part, u, v, z + neighbor, z + h, finish)
                        dx, dy = v[0] - u[0], v[1] - u[1]
                        if detail:
                            part.box(
                                (u[0] + v[0]) / 2,
                                (u[1] + v[1]) / 2,
                                z + h + 0.13,
                                math.hypot(dx, dy),
                                0.17,
                                0.26,
                                C['tenTrim'],
                                math.atan2(dy, dx),
                            )
                        if neighbor < 0:
                            windows(facade, u, v, z, h, C, detail)
                        elif drum and dy > 0 and abs(dx) < 0.8 * abs(dy):
                            # Limited strip on the visible eastern face only.
                            nx, ny = dy / math.hypot(dx, dy), -dx / math.hypot(dx, dy)
                            u1 = (u[0] + nx * 0.045, u[1] + ny * 0.045)
                            v1 = (v[0] + nx * 0.045, v[1] + ny * 0.045)
                            wall_face(part, u1, v1, z + 10.68, z + 12.02, C['tenGlass'])
                            if detail:
                                part.box(
                                    *u1,
                                    z + 11.35,
                                    0.07,
                                    0.095,
                                    1.34,
                                    C['tenTrim'],
                                    math.atan2(dy, dx),
                                )
        m.add_part(p['name'], part)
    # Four parapet arcs mark the fan-roof divisions visible around the circular crown.
    roof_edges = Mesh()
    sectors = ((-153, -117), (-66, -31), (28, 60), (120, 148))
    for start, stop in sectors if detail else ():
        for i in range(8):
            t1, t2 = [math.radians(start + (stop - start) * k / 8) for k in (i, i + 1)]
            u, v = [(0.8 + 17.0 * math.cos(t), 17.0 * math.sin(t)) for t in (t1, t2)]
            roof_edges.box(
                (u[0] + v[0]) / 2,
                (u[1] + v[1]) / 2,
                z + 10.04,
                math.dist(u, v),
                0.19,
                0.28,
                C['tenTrim'],
                math.atan2(v[1] - u[1], v[0] - u[0]),
            )
    if detail:
        m.add_part('扇翼弧形分隔矮墙', roof_edges)
    m.add_part('高翼窗列、梯间窄窗与扇翼侧窗', facade)
    lobby_colors = C if detail else {**C, 'metal': C['tenTrim']}
    m.add_part(
        '南门双层玻璃、弧形平台与浅台阶', lobby(z, e['footprint'], lobby_colors, detail)
    )
    # The camera sees the door immediately south of the projecting east stair.
    side = Mesh()
    side.box(32.35, 35.35, z + 1.36, 0.13, 2.1, 2.4, C['tenGlass'])
    side.box(33.04, 35.35, z + 2.94, 1.72, 2.9, 0.12, C['tenGlass'])
    east_door_landing(side, z, C)
    if detail:
        for yy in (34.1, 36.6):
            side.line(
                (32.36, yy, z + 2.66), (33.83, yy, z + 2.90), 0.044, C['metal'], 6
            )
        for yy in (34.33, 35.35, 36.37):
            side.box(32.44, yy, z + 1.35, 0.08, 0.06, 2.42, C['metal'])
    m.add_part('东梯间侧门及玻璃雨棚', side)
    m.rotate_z(0, 0, e['angle'])
    ox, oy = e['origin']
    m.v = [(x + ox, y + oy, zz) for x, y, zz in m.v]
    return m
