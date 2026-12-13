"""Sixth Teaching Building, in the footprint's east/north local axes."""

import json
from pathlib import Path

from building_finishes import rgb
from geometry import Mesh, tile_material
from geometry import material as create_material
from sixth_planting import plaza_trees


def finishes(colors):
    # Color families from the two daylight photographs. No photographic pixels used.
    for name, color, roughness, metallic in [
        ('sixthGranite', '#615051', 0.72, 0.06),
        ('sixthBronze', '#725d51', 0.67, 0.14),
        ('sixthFanlight', '#45555d', 0.31, 0.23),
        ('sixthGlazing', '#677e8b', 0.23, 0.32),
        ('sixthLimestone', '#deccb6', 0.84, 0),
    ]:
        if name not in colors:
            colors[name] = create_material(name, rgb(color), roughness, metallic)


def long_front(mesh, side, z, colors, detail):
    face = Mesh()
    cream = colors['sixthLimestone']
    cap = colors['gateStone']
    backing = colors['sixthBronze']
    glazing = colors['sixthGlazing']

    def block(x, offset, bottom, width, depth, height, material):
        face.box(
            x,
            side * (29.966 + offset),
            z + bottom + height / 2,
            width,
            depth,
            height,
            material,
        )

    # Four recessed gallery tiers. The backing wall carries the windows; slab edges,
    # balustrades and the projecting pilasters sit on separate depth planes.
    span = 8.55
    for index in range(9):
        mid = (index - 4) * span
        for tier in range(4):
            sill = 9.0 + 3.65 * tier
            block(mid, 0.10, sill, span - 0.05, 0.2, 3.58, backing)
            for panel in range(3):
                px = mid + (panel - 1) * 2.31
                block(px, 0.24, sill + 0.48, 2.05, 0.12, 2.48, glazing)
                if detail:
                    block(px, 0.34, sill + 0.48, 0.08, 0.12, 2.48, backing)
            block(mid, 0.82, sill - 0.12, span, 1.66, 0.46, cream)
            block(mid, 1.55, sill + 0.98, span, 0.10, 0.10, cap)
            if detail:
                for rail in range(1, 14):
                    block(
                        mid + (rail / 14 - 0.5) * span,
                        1.54,
                        sill + 0.29,
                        0.055,
                        0.07,
                        0.72,
                        colors['metal'],
                    )
    for index in range(10):
        px = (index - 4.5) * span
        block(px, 0.91, 8.65, 2.65, 2.04, 14.98, cream)
        block(px, 1.63, 23.36, 3.02, 0.94, 0.55, cap)
        block(px, 1.33, 21.43, 2.93, 1.36, 0.46, cap)
        block(px, 0.85, 23.65, 0.68, 0.75, 2.09, cream)
        if detail:
            block(px, 1.96, 8.92, 0.47, 0.13, 12.46, cap)
    # The recessed transition bays and dark lower storey end at the corner pavilions.
    for sx in [-1, 1]:
        block(sx * 44.0, 0.04, 8.55, 7.98, 0.14, 16.4, backing)
        for tier in range(5):
            bottom = 8.55 + tier * 3.46
            for px in [42.0, 45.0]:
                block(sx * px, 0.14, bottom, 2.22, 0.24, 2.65, glazing)
        block(sx * 32.2, 0.05, 0.05, 49.9, 0.12, 8.56, colors['sixthGranite'])
        for i in range(9):
            xx = sx * (9.9 + 5.35 * i)
            block(xx, 0.19, 0.98, 3.35, 0.12, 6.25, glazing)
            if detail:
                block(xx, 0.28, 0.98, 0.12, 0.09, 6.25, backing)
                block(xx, 0.28, 4.04, 3.42, 0.13, 0.18, colors['dark'])
    mesh.add_part(('南' if side < 0 else '北') + '立面 · 九跨内凹阳台与十道柱垛', face)


def east_end(mesh, z, colors, detail):
    # The foundation guide looks across the east bridge towards the short east elevation.
    # The centre portal stays open through the dark podium.
    part = Mesh()
    for bay in range(5):
        y = (bay - 2) * 8.3
        part.box(57.18, y, z + 16.78, 0.21, 8.22, 16.5, colors['sixthBronze'])
        for f in range(5):
            mid = z + 10.03 + 3.48 * f
            part.box(57.36, y, mid, 0.17, 5.16, 2.64, colors['sixthGlazing'])
            if detail:
                part.box(57.49, y, mid, 0.12, 0.13, 2.65, colors['sixthBronze'])
        if bay != 2:
            part.box(57.14, y, z + 4.21, 0.17, 8.22, 8.4, colors['sixthGranite'])
            part.box(57.34, y, z + 4.38, 0.16, 4.73, 6.85, colors['sixthGlazing'])
    for pier in range(6):
        part.box(
            57.54,
            (pier - 2.5) * 8.3,
            z + 16.85,
            1.14,
            1.62,
            16.52,
            colors['sixthLimestone'],
        )
    mesh.add_part('临桥东侧 · 成组竖窗和石框', part)


def corner_pavilions(mesh, z, colors, detail):
    part = Mesh()
    for sx in [-1, 1]:
        for sy in [-1, 1]:
            cx, cy = sx * 52.3, sy * 24.95
            # End towers have a glazed shaft on both outward faces and two stone jambs.
            part.box(cx, cy, z + 25.86, 9.45, 9.73, 1.36, colors['sixthBronze'])
            for side_face in [False, True]:
                for offset in [-3.75, 3.75]:
                    x, y = (
                        (sx * 57.25, cy + offset)
                        if side_face
                        else (cx + offset, sy * 30.1)
                    )
                    w, d = (1.25, 2.08) if side_face else (2.08, 1.25)
                    part.box(x, y, z + 17.92, w, d, 18.35, colors['sixthLimestone'])
                for floor in range(5):
                    level = z + 10.48 + 3.48 * floor
                    x, y = (sx * 57.28, cy) if side_face else (cx, sy * 30.19)
                    w, d = (0.34, 5.63) if side_face else (5.63, 0.34)
                    part.box(x, y, level, w, d, 2.80, colors['sixthGlazing'])
                    if detail:
                        x, y = (sx * 57.51, cy) if side_face else (cx, sy * 30.42)
                        w, d = (0.18, 0.22) if side_face else (0.22, 0.18)
                        part.box(x, y, level, w, d, 2.8, colors['sixthBronze'])
            part.box(cx, cy, z + 26.68, 10.2, 10.45, 0.46, colors['gateStone'])
            for dx in [-4.55, 4.55]:
                for dy in [-4.5, 4.5]:
                    part.box(
                        cx + dx,
                        cy + dy,
                        z + 27.10,
                        0.56,
                        0.56,
                        0.88,
                        colors['sixthLimestone'],
                    )
            part.box(cx, cy, z + 27.68, 11.32, 11.58, 0.52, colors['wood'])
            part.box(cx, cy, z + 28.03, 12.20, 12.46, 0.24, colors['libraryStone'])
    mesh.add_part('四角塔冠 · 外挑方顶与成对石框', part)


def portico(mesh, side, z, colors, detail):
    porch = Mesh()
    # Four front piers and two recessed supports at the south entry.
    inner = 4.18 if side < 0 else 7.9
    for x in [-24, -15, -inner, inner, 15, 24]:
        recessed = side < 0 and abs(x) < 8
        y = -30.75 if recessed else side * 33.2
        depth = 1.5 if recessed else 2.63
        width = 2.12 if recessed else 2.55
        porch.box(x, y, z + 4.59, width, depth, 9.5, colors['sixthGranite'])
        if detail:
            porch.box(
                x, y, z + 9.29, width + 0.26, depth + 0.23, 0.22, colors['gateStone']
            )
            for i in range(1, 10):
                porch.box(
                    x,
                    y,
                    z + 0.91 * i,
                    width + 0.018,
                    depth + 0.018,
                    0.018,
                    colors['sixthBronze'],
                )
            for dx in (-0.24, 0.24):
                porch.box(
                    x + dx * width,
                    y + side * depth / 2,
                    z + 4.92,
                    0.033,
                    0.035,
                    8.42,
                    colors['sixthBronze'],
                )
    # Shadowed transoms bridge the opening above the head beam. Keep the
    # 5.2 m shell opening clear below, including the gaps behind the rear columns.
    porch.box(0, side * 30.1, z + 5.36, 14.9, 0.54, 0.35, colors['sixthGranite'])
    for x in (-4.75, 0, 4.75):
        porch.box(x, side * 30.04, z + 7.11, 4.76, 0.22, 3.21, colors['sixthBronze'])
        porch.box(x, side * 30.17, z + 7.1, 4.34, 0.1, 2.92, colors['sixthGlazing'])
        if detail:
            for dx in (-1.08, 0, 1.08):
                porch.box(
                    x + dx,
                    side * 30.26,
                    z + 7.1,
                    0.08,
                    0.12,
                    2.95,
                    colors['sixthBronze'],
                )
            porch.box(x, side * 30.26, z + 7.64, 4.35, 0.12, 0.1, colors['sixthBronze'])
    if detail:
        for x in range(-24, 25, 3):
            porch.box(x, side * 32.89, z + 9.15, 0.34, 5.98, 0.36, colors['gateStone'])
        for y in (31.55, 34.73):
            porch.box(0, side * y, z + 9.07, 50.25, 0.37, 0.52, colors['wallStone'])
    if side < 0:
        # Oblique gallery photo exposes a taller right planter and a lower left edge with a rail.
        for x, height in [(-19.5, 0.65), (19.5, 1.25)]:
            porch.box(
                x, -33.42, z + height / 2, 6.45, 0.52, height, colors['sixthGranite']
            )
            porch.box(
                x, -33.42, z + height + 0.035, 6.45, 0.56, 0.07, colors['gateStone']
            )
            porch.box(
                x,
                -31.73,
                z + height * 0.42,
                6.52,
                2.94,
                height * 0.84,
                colors['sixthGranite'],
            )
            porch.box(x, -31.73, z + height * 0.84, 6.4, 2.84, 0.07, colors['grass'])
            if detail:
                for i in range(6):
                    porch.ellipsoid(
                        x + i - 2.5,
                        -32.16,
                        z + height * 0.84 + 0.2,
                        0.69,
                        0.73,
                        0.44,
                        colors['green'],
                        7,
                        4,
                    )
        if detail:
            for x in [-22.60, -20.53, -18.47, -16.40]:
                porch.box(x, -33.42, z + 1.07, 0.06, 0.06, 0.73, colors['metal'])
            for height in [0.94, 1.17, 1.42]:
                porch.box(-19.5, -33.42, z + height, 6.24, 0.05, 0.05, colors['metal'])
    for h, w, d, t, material in [
        (9.55, 50.65, 7.2, 0.48, 'wallStone'),
        (9.99, 51.45, 7.75, 0.40, 'libraryStone'),
        (10.40, 52.56, 8.26, 0.42, 'wood'),
    ]:
        porch.box(0, side * 32.5, z + h, w, d, t, colors[material])
    mesh.add_part(('南' if side < 0 else '北') + '广场门廊 · 深色方柱及三层檐口', porch)


def southwest_stair(mesh, z, colors):
    # The 2017 gallery image registers the two cheek walls to local x=-39..-32 m.
    stair = Mesh()
    cx = -35.5
    finish = colors['gateStone']
    wall = colors['sixthGranite']
    back = -30.02
    landing = 1.0
    run = 0.34
    rise = 0.15
    count = 10
    for step in range(count):
        length = landing + run * (count - step)
        top = (step + 1) * rise
        stair.box(
            cx,
            back - length / 2,
            z + (top - 0.15) / 2,
            6.54,
            length,
            top + 0.15,
            finish,
        )
    # Dark return under the west windows at the head of the short flight.
    stair.box(cx, -30.25, z + 2.98, 6.48, 0.24, 3.08, wall)
    for i in range(4):
        x = cx + (i - 1.5) * 1.48
        stair.box(x, -30.39, z + 2.97, 1.39, 0.08, 2.78, colors['sixthFanlight'])
    stair.box(cx, -30.37, z + 4.5, 6.74, 0.82, 0.18, finish)
    for side in [-1, 1]:
        x = cx + side * 3.39
        # Continuous sloped side cheeks are visible along the outer edges.
        front = back - landing - run * count
        corners = [
            (front, -0.15),
            (back, -0.15),
            (back, 1.82),
            (back - landing, 1.82),
            (front, 0.29),
        ]
        for dx in [-0.12, 0.12]:
            loop = [(x + dx, y, z + h) for y, h in corners]
            stair.face(loop if dx > 0 else loop[::-1], wall)
        for a, b in zip(corners, corners[1:] + corners[:1]):
            stair.face(
                [
                    (x - 0.12, a[0], z + a[1]),
                    (x - 0.12, b[0], z + b[1]),
                    (x + 0.12, b[0], z + b[1]),
                    (x + 0.12, a[0], z + a[1]),
                ],
                wall,
            )
    mesh.add_part('南立面西段 · 历史照片定位的独立小阶和台地', stair)


def _boundary(triangles):
    edges = set()
    for tri in triangles:
        for a, b in zip(tri, tri[1:] + tri[:1]):
            if (b, a) in edges:
                edges.remove((b, a))
            else:
                edges.add((a, b))
    return sorted(edges)


def forecourt(mesh, colors, detail):
    data = json.loads(Path(__file__).with_name('sixth_forecourt.json').read_text())
    for name, tint in [('pale', (0.63, 0.58, 0.48)), ('blue', (0.34, 0.40, 0.46))]:
        tile_material(
            colors, 'sixthTile' + name, 'sixth-paving-' + name + '.jpg', tint, 0.90
        )
    for group, material in [
        ('pale', 'sixthTilepale'),
        ('blue', 'sixthTileblue'),
        ('curb', 'gateStone'),
        ('plant', 'grass'),
    ]:
        part = Mesh()
        lift = 0.085 if group == 'curb' else 0
        for tri in data['faces'][group]:
            pts = [(x, y, z + lift) for x, y, z in (data['vertices'][i] for i in tri)]
            part.face(pts, colors[material], [(x / 4, y / 4) for x, y, _ in pts])
        mesh.add_part(
            '南广场 · '
            + {
                'pale': '浅色方砖',
                'blue': '灰蓝色弯带',
                'curb': '花池收边',
                'plant': '种植面',
            }[group],
            part,
        )
    # The traced cap is 41 mm above the paving. Give it two continuous faces
    # down to the paving and soil, retaining the existing DEM grade at each end.
    pts = data['vertices']
    curb = Mesh()
    faces = data['faces']
    for a, b in _boundary(faces['curb']):
        ax, ay, az = pts[a]
        bx, by, bz = pts[b]
        curb.face(
            [
                (ax, ay, az - 0.08),
                (bx, by, bz - 0.08),
                (bx, by, bz + 0.085),
                (ax, ay, az + 0.085),
            ],
            colors['libraryStone'],
        )
    # Both tile colours share a single perimeter. Drop it through the terrain
    # without adding a vertical seam along the blue arc.
    for a, b in _boundary(faces['pale'] + faces['blue']):
        ax, ay, az = pts[a]
        bx, by, bz = pts[b]
        curb.face(
            [(ax, ay, az - 0.22), (bx, by, bz - 0.22), pts[b], pts[a]],
            colors['libraryStone'],
        )
    mesh.add_part('南广场 · 随坡花池内外收边', curb)

    def surface(x, y):
        for tri in data['faces']['plant']:
            a, b, c = [pts[i] for i in tri]
            # Barycentric interpolation on the actual sloping planting triangles.
            det = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / det
            v = ((y - a[1]) * (b[0] - a[0]) - (x - a[0]) * (b[1] - a[1])) / det
            if u >= 0 and v >= 0 and u + v <= 1:
                return a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])

    # The 2017 view shows a short raised stone lip inside the west island.
    if detail:
        lip = Mesh()
        for i in range(8):
            x, y = -18.86 - 0.1 * i, -49.88 - 0.39 * i
            base = surface(x, y)
            lip.box(
                x, y, base + 0.15, 0.28, 0.409, 0.45, colors['libraryStone'], -0.251
            )
            lip.box(x, y, base + 0.41, 0.36, 0.41, 0.075, colors['gateStone'], -0.251)
        mesh.add_part('南广场 · 西花池短石沿', lip)
    plaza_trees(mesh, surface, colors, detail)
