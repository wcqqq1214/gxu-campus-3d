"""Open garden pavilions flanking the Yucai axis. Coordinates are east, north, up."""

import json
from math import atan2, cos, hypot, pi, radians, sin
from pathlib import Path

import bpy

from building_finishes import rgb
from geometry import MATERIALS, Mesh, material

SITE = json.loads(
    (Path(__file__).resolve().parents[2] / 'data/yucai-pavilions.json').read_text()
)
IDS = SITE['buildings'].keys()
TILE_NOSE_PROJECTION = 0.008


def finishes(colors):
    for name, value in (
        ('yucaiGranite', '#b9ac98'),
        ('yucaiStoneEdge', '#cec4b0'),
        ('yucaiPost', '#4c3029'),
        ('yucaiFrame', '#583a30'),
        ('yucaiTile', '#585856'),
        ('yucaiRidge', '#686764'),
        ('yucaiSoffit', '#40332e'),
        ('yucaiCourses', '#585856'),
        ('yucaiScreen', '#55372d'),
    ):
        if name not in colors:
            colors[name] = material(name, rgb(value), 0.78)

    for key, filename in [
        ('yucaiCourses', 'tile-courses.png'),
        ('yucaiScreen', 'lintel-screen.png'),
    ]:
        mat = MATERIALS[colors[key]]
        if mat.node_tree.nodes.get('Local swatch'):
            continue
        tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
        tex.name = 'Local swatch'
        tex.image = bpy.data.images.load(
            str(Path(__file__).with_name(filename)), check_existing=True
        )
        tex.image.pack()
        shader = mat.node_tree.nodes['Principled BSDF']
        mat.node_tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
        if key == 'yucaiScreen':
            mat.node_tree.links.new(tex.outputs['Alpha'], shader.inputs['Alpha'])
            mat.surface_render_method = 'DITHERED'


def prism(mesh, ring, low, high, side, cap):
    bottom = [(x, y, low) for x, y in ring]
    top = [(x, y, high) for x, y in ring]
    mesh.face(bottom[::-1], side)
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        mesh.face([bottom[i], bottom[j], top[j], top[i]], side)
    mesh.face(top, cap)


def beam(mesh, a, b, level, width, depth, mat):
    dx, dy = b[0] - a[0], b[1] - a[1]
    mesh.box(
        (a[0] + b[0]) / 2,
        (a[1] + b[1]) / 2,
        level,
        hypot(dx, dy),
        width,
        depth,
        mat,
        atan2(dy, dx),
    )


def roof(mesh, ring, center, z, colors, detail):
    cx, cy = center
    top = SITE['height']
    eave = 3.88
    for a, b in zip(ring, ring[1:] + ring[:1]):
        mx, my = (a[0] + b[0]) / 2 - cx, (a[1] + b[1]) / 2 - cy
        tx, ty = (b[0] - a[0]) / 2, (b[1] - a[1]) / 2

        def point(r, t, lower=0):
            lift = 0.50 * abs(t) ** 3 * r
            h = eave + (top - eave) * max(0, 1 - r) ** 1.75 + lift
            return (cx + mx * r + tx * t, cy + my * r + ty * t, z + h - lower)

        width = 6 if detail else 2
        # Lateral UV varies in metres along the eave. The visible tile courses
        # consequently remain parallel all the way to the sloping hip.
        for lower, mat in (
            [(0, 'yucaiTile'), (0.095, 'yucaiSoffit')] if detail else [(0, 'yucaiTile')]
        ):
            rows = 3 if detail else 2
            for i in range(width):
                l, h = 2 * i / width - 1, 2 * (i + 1) / width - 1
                for j in range(rows):
                    vertices, uvs = [], []
                    for t, k in [(l, j), (l, j + 1), (h, j + 1), (h, j)]:
                        r = abs(t) + (1 - abs(t)) * k / rows
                        xyz = point(r, t, lower)
                        if xyz in vertices:
                            continue
                        vertices.append(xyz)
                        uvs.append(((1 + t) * hypot(tx, ty) / 0.76, r * 5))
                    if len(vertices) > 2:
                        mesh.face(
                            vertices[::-1] if lower else vertices,
                            colors['yucaiCourses' if detail and not lower else mat],
                            uvs if detail and not lower else None,
                        )
        # Rounded tile noses sit above the recessed dark strip between them.
        count = 12 if detail else 2
        segments = count * 4 if detail else 2

        def rim(t, lower=0):
            # The tile noses and the coarse roof must share the same edge curve.
            k = min(width - 1, int((t + 1) * width / 2))
            u = 2 * k / width - 1
            v = 2 * (k + 1) / width - 1
            alpha = (t - u) / (v - u)
            a0 = point(1, u, lower)
            b0 = point(1, v, lower)
            return tuple(x + (y - x) * alpha for x, y in zip(a0, b0))

        for i in range(segments):
            l, h = 2 * i / segments - 1, 2 * (i + 1) / segments - 1

            def lip(t):
                crown = (1 + cos((t + 1) * count * pi)) / 2 if detail else 0
                x, y, h = rim(t, 0.075 - 0.045 * crown)
                extension = TILE_NOSE_PROJECTION * crown
                return (x + (x - cx) * extension, y + (y - cy) * extension, h)

            if not detail:
                mesh.face(
                    [point(1, l, 0.095), point(1, h, 0.095), point(1, h), point(1, l)],
                    colors['yucaiTile'],
                )
                continue
            mesh.face(
                [rim(l, 0.095), rim(h, 0.095), lip(h), lip(l)], colors['yucaiSoffit']
            )
            mesh.face(
                [lip(l), lip(h), rim(h), rim(l)],
                colors['yucaiCourses' if detail else 'yucaiTile'],
                [
                    ((1 + t) * count / 8, v)
                    for t, v in [(l, 0.90), (h, 0.90), (h, 0.99), (l, 0.99)]
                ]
                if detail
                else None,
            )
        if detail:
            for k in range(1, 6):
                r, s = k / 6, (k + 1) / 6
                mesh.line(point(r, r), point(s, s), 0.041, colors['yucaiRidge'], 6)


def build(b, z, colors, detail):
    finishes(colors)
    cx, cy = b['center']
    ring = sorted(b['polygons'][0][0][:-1], key=lambda p: atan2(p[1] - cy, p[0] - cx))
    if len(ring) != 8:
        raise ValueError(f'Recheck the surveyed outline of {b["id"]}')

    def inset(scale):
        return [(cx + (x - cx) * scale, cy + (y - cy) * scale) for x, y in ring]

    mesh, stone, trim = Mesh(), colors['yucaiGranite'], colors['yucaiStoneEdge']
    frame, timber = colors['yucaiFrame'], colors['yucaiPost']
    floor = z + 0.56
    plinth, posts = inset(0.79), inset(0.70)
    entry = radians(SITE['buildings'][b['id']]['entryBearing'])
    edges = list(zip(plinth, plinth[1:] + plinth[:1]))
    front = max(
        range(len(edges)),
        key=lambda i: (
            ((edges[i][0][0] + edges[i][1][0]) / 2 - cx) * sin(entry)
            + ((edges[i][0][1] + edges[i][1][1]) / 2 - cy) * cos(entry)
        ),
    )
    west = SITE['buildings'][b['id']]['side'] == 'west'
    radius = 0.134 if west else 0.116
    rail_height = 0.55
    # The west roof is calibrated to its outer tile edges. Recess the bed so
    # the raised tile noses meet the surveyed outline, as in the overview LOD.
    roof_ring = inset(1 / (1 + TILE_NOSE_PROJECTION)) if west and detail else ring
    if not detail:
        # In the overview preserve the open silhouette, roof and road-facing gap.
        # Use one stone platform and a single tread at this pixel footprint.
        prism(mesh, plinth, z - 0.27, floor, stone, stone)
        a, b1 = edges[front]
        dx, dy = b1[0] - a[0], b1[1] - a[1]
        length = hypot(dx, dy)
        mesh.box(
            (a[0] + b1[0]) / 2 + 0.45 * dy / length,
            (a[1] + b1[1]) / 2 - 0.45 * dx / length,
            z + 0.02,
            length * 0.91,
            0.90,
            0.48,
            stone,
            atan2(dy, dx),
        )
        for i, (x, y) in enumerate(posts):
            mesh.box(x, y, z + 2.37, radius * 1.8, radius * 1.8, 3.64, timber)
            if (i - front) % 8 in (1, 2, 6, 7):
                beam(
                    mesh,
                    posts[i],
                    posts[(i + 1) % 8],
                    floor + rail_height,
                    0.10,
                    0.075,
                    timber,
                )
        roof(mesh, roof_ring, (cx, cy), z, colors, False)
        return mesh
    base = Mesh()
    prism(base, plinth, z - 0.27, floor - 0.09, stone, stone)
    prism(base, inset(0.805), floor - 0.09, floor, trim, trim)
    a, b1 = edges[front]
    dx, dy = b1[0] - a[0], b1[1] - a[1]
    length = hypot(dx, dy)
    normal = (dy / length, -dx / length)
    # Each tread occupies its own band and embeds in the sampled terrain slope.
    for j in range(3):
        run = 0.29
        d = (j + 0.5) * run + 0.04
        high, low = floor - 0.12 * (j + 1), z - 0.24
        base.box(
            (a[0] + b1[0]) / 2 + normal[0] * d,
            (a[1] + b1[1]) / 2 + normal[1] * d,
            (high + low) / 2,
            length * 0.91,
            run,
            high - low,
            trim,
            atan2(dy, dx),
        )
    if detail:
        for end in (a, b1):
            tx, ty = end
            v = [
                (tx + normal[0] * d, ty + normal[1] * d, h)
                for d, h in [
                    (0, z - 0.22),
                    (0.96, z - 0.22),
                    (0.96, z + 0.20),
                    (0, floor + 0.10),
                ]
            ]
            direction = 1 if end == a else -1
            w = [
                (
                    x + direction * dx / length * 0.085,
                    y + direction * dy / length * 0.085,
                    h,
                )
                for x, y, h in v
            ]
            base.face(v if direction == 1 else v[::-1], stone)
            base.face(w[::-1] if direction == 1 else w, stone)
            for ii in range(4):
                jj = (ii + 1) % 4
                face = [v[ii], w[ii], w[jj], v[jj]]
                base.face(face if direction == 1 else face[::-1], trim)
    mesh.add_part('台基及路侧踏步', base)

    columns, rails = Mesh(), Mesh()
    # At a hip the underside stands higher than at the centre of the eave.
    # Continue each post through the ring beam to meet that bearing point.
    post_top = z + 3.88 + (SITE['height'] - 3.88) * 0.30**1.75 + 0.50 * 0.70**4 - 0.13
    for x, y in posts:
        columns.cylinder(x, y, floor + 0.09, 0.19, 0.18, trim, 12)
        columns.cylinder(
            x,
            y,
            (floor + 0.18 + post_top) / 2,
            radius,
            post_top - floor - 0.18,
            timber,
            16,
            radius - 0.008,
        )
    for i, (a, b1) in enumerate(zip(posts, posts[1:] + posts[:1])):
        beam(columns, a, b1, z + 3.70, 0.23, 0.34, frame)
        if detail:
            beam(columns, a, b1, z + 3.95, 0.18, 0.16, timber)
            lo, hi = z + 2.55, z + 3.57
            columns.face(
                [(*a, lo), (*b1, lo), (*b1, hi), (*a, hi)],
                colors['yucaiScreen'],
                [(0, 0), (1, 0), (1, 1), (0, 1)],
            )
        if (i - front) % 8 not in (1, 2, 6, 7):
            continue
        # The photographs resolve the solid seat, the out-leaning back and its top rail.
        inner, outer = inset(0.68), inset(0.78)
        j = (i + 1) % 8
        prism(
            rails,
            [outer[i], outer[j], inner[j], inner[i]],
            floor,
            floor + 0.29,
            stone,
            trim,
        )
        beam(rails, a, b1, floor + 0.31, 0.30, 0.055, frame)
        beam(rails, outer[i], outer[j], floor + rail_height, 0.105, 0.075, frame)
        if detail:
            for k in range(1, 7):
                t = k / 7
                foot = (
                    a[0] + (b1[0] - a[0]) * t,
                    a[1] + (b1[1] - a[1]) * t,
                    floor + 0.32,
                )
                head = (
                    outer[i][0] + (outer[j][0] - outer[i][0]) * t,
                    outer[i][1] + (outer[j][1] - outer[i][1]) * t,
                    floor + rail_height,
                )
                rails.line(foot, head, 0.040, timber, 4)
    mesh.add_part('檐下柱梁', columns)
    mesh.add_part('路侧低栏', rails)
    covering = Mesh()
    roof(covering, roof_ring, (cx, cy), z, colors, detail)
    mesh.add_part('瓦面与起翘檐线', covering)
    return mesh
