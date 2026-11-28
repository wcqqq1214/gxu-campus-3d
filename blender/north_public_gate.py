"""West Campus north gate, its stone piers and the central guard booth."""

import math
from pathlib import Path

import bpy

from building_finishes import rgb
from geometry import MATERIALS, Mesh, material, tile_material

# Signed distances from the access-road centre to the two breaks in the
# Nongyuan Road fence (infra-road-04). The western break already has a post.
WEST_JOIN = -12.933
EAST_JOIN = 8.175
# Ground drops 0.422 m between those two frontage stations.
GRADE = -0.422 / (EAST_JOIN - WEST_JOIN)


# The front of the display lies about 7.2 m inside the pier line in both street views.
# The access road runs 2.01 degrees west of north, independently of the fence.
ACCESS_ANGLE = math.radians(2.01)
BOOTH_SETBACK = 8.7


TEXTURES = Path(__file__).resolve().parent / 'textures'


def gate_texture(colors, name, filename, roughness):
    path = TEXTURES / filename
    source = path.read_bytes()
    tile_material(colors, name, path, (1, 1, 1), roughness)
    mat = MATERIALS[colors[name]]
    shader = mat.node_tree.nodes.get('Principled BSDF')
    texture = shader.inputs['Base Color'].links[0].from_node
    old = texture.image
    if old and old.packed_file and old.packed_file.data == source:
        return

    # A reopened scene can contain a packed image from an earlier build directory.
    # Load the current file independently of Blender's path-based image cache.
    image = bpy.data.images.load(str(path), check_existing=False)
    image.pack()
    texture.image = image
    if old and not old.users:
        old_name = old.name
        bpy.data.images.remove(old)
        image.name = old_name


def sign_face(mesh, x, y, z, width, height, region, C):
    # The three panels share an atlas. +Y faces the reader on Nongyuan Road.
    left, top, right, bottom = region
    mesh.face(
        [
            (x + du * width, y, z + dh * height)
            for du, dh in ((0.5, -0.5), (-0.5, -0.5), (-0.5, 0.5), (0.5, 0.5))
        ],
        C['northGateSigns'],
        [
            (u / 512, 1 - v / 512)
            for u, v in ((left, bottom), (right, bottom), (right, top), (left, top))
        ],
    )


def rough_block(mesh, x, y, z, width, depth, height, stone):
    # Dressed edges surround a split face. Vary the ridge on each course.
    mesh.box(x, y, z, width, depth, height, stone)
    for side in (-1, 1):
        face = y + side * depth / 2
        corners = [
            (x + u * width, face + side * 0.002, z + h * height)
            for u, h in ((-0.48, -0.46), (0.48, -0.46), (0.48, 0.46), (-0.48, 0.46))
        ]
        k = math.sin(x * 29 + z * 18)
        ridge = [
            (x + u * width, face + side * (0.034 + 0.009 * k), z + h * height)
            for u, h in ((-0.29, -0.11 + 0.15 * k), (0.18 + 0.09 * k, 0.14 * k))
        ]
        a, b, c, d = corners
        l, r = ridge
        for tri in ((a, l, b), (l, r, b), (b, r, c), (c, r, d), (r, l, d), (d, l, a)):
            mesh.face(tri if side == 1 else tri[::-1], stone)


def lane_dividers(x, y, z, C, detail):
    mesh = Mesh()
    # Road and shoulder contact heights sampled at each foot in the base GLB.
    for u, depths, feet in (
        (0, (0.8, 3.15, 5.5), (0.467, 0.635, 0.751)),
        (-3.8, (0.8, 3.7, 6.7), (0.553, 0.716, 0.881)),
        (3.8, (0.8, 3.7, 6.7), (0.385, 0.541, 0.690)),
    ):
        for d, foot in zip(depths, feet):
            mesh.box(u, -d, foot + 0.043, 0.29, 0.32, 0.10, C['dark'])
            mesh.cylinder(u, -d, foot + 0.53, 0.045, 0.90, C['white'], 8)
            mesh.cylinder(u, -d, foot + 0.985, 0.062, 0.06, C['metal'], 8, 0.035)
        for d0, d1, h0, h1 in zip(depths, depths[1:], feet, feet[1:]):
            for h in (0.21, 0.77):
                mesh.line((u, -d0, h0 + h), (u, -d1, h1 + h), 0.023, C['white'])
            count = 13 if detail else 8
            for i in range(1, count):
                t = i / count
                h = h0 + (h1 - h0) * t
                mesh.cylinder(
                    u, -d0 - (d1 - d0) * t, h + 0.49, 0.013, 0.56, C['white'], 4
                )
    mesh.v = [(x + u, y + v, z + h) for u, v, h in mesh.v]
    mesh.rotate_z(x, y, ACCESS_ANGLE)
    return mesh


def guard_booth(x, y, z, C, detail):
    booth = Mesh()
    metal, glass, frame = C['metal'], C['northBoothGlass'], C['dark']
    # Chamfered traffic island with its narrow nose toward each approach.
    rim = [
        (-0.76, 3.05),
        (-1.03, 2.66),
        (-1.03, -2.88),
        (-0.76, -3.16),
        (0.76, -3.16),
        (1.03, -2.88),
        (1.03, 2.66),
        (0.76, 3.05),
    ]

    def edge(u, v, h):
        # The road rises into campus. Keep the island curb exposed at both noses.
        return (u, v, h - 0.05 * v)

    booth.face([edge(u, v, 0) for u, v in rim], C['curb'])
    for a, b in zip(rim, rim[1:] + rim[:1]):

        def point(t, h):
            return edge(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, h)

        # Tile each face with flush diagonal panels so the markings cannot flicker.
        panels = max(1, round(math.dist(a, b) / 0.47)) if detail else 1
        for i in range(panels):
            cuts = ((0, 0), (0.40, 0.74), (1, 1)) if detail else ((0, 0), (1, 1))
            for j, ((lo0, hi0), (lo1, hi1)) in enumerate(zip(cuts, cuts[1:])):
                booth.face(
                    [
                        point((i + lo0) / panels, -0.38),
                        point((i + lo1) / panels, -0.38),
                        point((i + hi1) / panels, 0),
                        point((i + hi0) / panels, 0),
                    ],
                    frame if detail and j == 0 else C['roadYellow'],
                )

    cabin_start = len(booth.v)
    # Level cabin on a skirt set into the graded island.
    booth.box(0, 0, 0.49, 1.55, 3.02, 1.20, metal)
    booth.box(0, 0, 1.6975, 1.49, 2.96, 1.235, glass)
    # The street end is a punched window in a solid head panel.
    for side in (-1, 1):
        booth.box(side * 0.684, 1.477, 1.54, 0.17, 0.09, 0.94, metal)
        booth.box(side * 0.748, -1.475, 1.65, 0.06, 0.075, 1.16, metal)
    booth.box(0, 1.476, 2.145, 1.55, 0.095, 0.35, metal)
    booth.box(0, 0, 1.075, 1.59, 3.06, 0.045, metal)
    booth.box(0, 0, 2.44, 1.81, 3.25, 0.25, metal)
    booth.box(0, 0, 2.5825, 1.83, 3.27, 0.035, C['paleRoof'])

    # Deep display cabinet directly above the street-facing fascia.
    booth.box(0, 1.50, 2.605, 1.32, 0.10, 0.01, metal)
    booth.box(0, 1.50, 3.118, 1.505, 0.12, 1.016, frame)
    booth.box(0, 1.568, 3.118, 1.375, 0.014, 0.87, C['fenceIron'])
    if detail:
        sign_face(booth, 0, 1.580, 3.118, 1.365, 0.86, (2, 2, 510, 318), C)
        booth.box(0.37, 1.96, 1.04, 0.33, 0.37, 0.11, frame)
        booth.box(0.37, 1.98, 1.12, 0.39, 0.43, 0.045, metal)
        booth.box(0.15, 2.58, 1.30, 0.54, 0.055, 1.08, frame)
        sign_face(booth, 0.15, 2.611, 1.30, 0.53, 1.07, (262, 326, 508, 508), C)
        for side in (-1, 1):
            for v in (-0.66, 0.45):
                booth.box(side * 0.748, v, 1.71, 0.044, 0.054, 1.21, metal)
            booth.box(side * 0.749, -1.06, 1.91, 0.046, 0.78, 0.035, metal)
            booth.box(side * 0.784, -0.09, 0.55, 0.025, 2.69, 0.045, C['paleRoof'])
        booth.box(0, 1.513, 1.09, 1.27, 0.065, 0.045, metal)
        # Rear service door and pull sit below the projecting roof.
        booth.box(0, -1.522, 1.17, 0.83, 0.046, 2.14, frame)
        booth.box(0, -1.55, 0.60, 0.73, 0.018, 0.91, metal)
        booth.box(0, -1.55, 1.64, 0.73, 0.018, 1.05, glass)
        booth.box(0.27, -1.59, 1.08, 0.036, 0.06, 0.19, metal)
    # Register the cabinet on the island using its two street-facing corners.
    # The island follows the road; the cabin is nearly square to geographic north.
    yaw = math.radians(-1.2)
    c, s = math.cos(yaw), math.sin(yaw)

    def cabin_point(u, v, h):
        return (u * 0.905 * c - v * s - 0.052, u * 0.905 * s + v * c - 0.093, h * 1.03)

    booth.v[cabin_start:] = [cabin_point(*p) for p in booth.v[cabin_start:]]
    if detail:
        # Keep the mounting heights and upright sides; cut each foot to the island plane.
        for u, v, width, depth, top, mat in (
            (0.37, 1.96, 0.30, 0.34, 0.99, C['courtOrange']),
            (0.15, 2.58, 0.047, 0.048, 1.755, metal),
        ):
            lid = [
                cabin_point(u + du * width / 2, v + dv * depth / 2, top)
                for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ]
            booth.face(lid, mat)
            for a, b in zip(lid, lid[1:] + lid[:1]):
                booth.face([edge(a[0], a[1], 0), edge(b[0], b[1], 0), b, a], mat)
    for u in (-0.72, 0.72):
        booth.cylinder(u, 2.49, 0.30, 0.055, 0.86, C['roadYellow'], 8)
        if detail:
            booth.cylinder(u, 2.49, 0.53, 0.058, 0.15, frame, 8)
    # Road surface sampled at the cabin centre is 0.91 m above the gate datum.
    booth.v = [
        (x + u, y + v - BOOTH_SETBACK, z + 0.91 + 0.19 + h) for u, v, h in booth.v
    ]
    booth.rotate_z(x, y, ACCESS_ANGLE)
    return booth


def build(l, b, z, C, detail):
    x, y = l['center']
    mesh = Mesh()
    if 'northPierFace' not in C:
        C['northPierFace'] = material('northPierFace', rgb('#a39b90'), 0.86)
    stone, cap = C['stone'], C['northPierFace']
    if 'northBoothGlass' not in C:
        C['northBoothGlass'] = material('northBoothGlass', rgb('#50474a'), 0.24, 0.30)
    if detail:
        gate_texture(C, 'northGateSandstone', 'north-gate-sandstone.jpg', 0.92)
        stone = C['northGateSandstone']
        gate_texture(C, 'northGateSigns', 'north-gate-signs.png', 0.65)
    for side in (-1, 1):
        pier = Mesh()
        u = side * 5.85
        cx = x + u
        foot = z + u * GRADE
        pier.box(cx, y, foot + 1.54, 0.99, 1.01, 3.48, cap)
        pier.box(cx, y, foot + 3.38, 1.34, 1.30, 0.28, cap)
        for course in range(3):
            pier.box(
                cx, y, foot - 0.20 + (course + 0.5) * 0.36, 1.005, 1.035, 0.355, stone
            )
        for offset in (-0.73, 0.73):
            sx = cx + offset
            if detail:
                for course in range(8):
                    rough_block(
                        pier,
                        sx,
                        y,
                        foot - 0.20 + (course + 0.5) * 0.376,
                        0.49,
                        1.09,
                        0.37,
                        stone,
                    )
            else:
                pier.box(sx, y, foot + 1.30, 0.49, 1.09, 3.00, stone)
        if detail and side < 0:
            # Enamel address plate and the pale rectangular patch below it (July 2023).
            pier.box(cx, y + 0.515, foot + 2.94, 0.85, 0.024, 0.43, cap)
            sign_face(
                pier, cx, y + 0.532, foot + 2.94, 0.84, 0.42, (4, 326, 251, 483), C
            )
            pier.box(cx, y + 0.510, foot + 1.56, 0.82, 0.012, 0.98, C['white'])
        mesh.add_part('西石柱' if side < 0 else '东石柱', pier)

        wall = Mesh()
        start = u + side * 0.975
        end = WEST_JOIN + 0.24 if side < 0 else EAST_JOIN
        span = abs(end - start)
        mid = x + (start + end) / 2
        wall.box(mid, y, z + 0.29, span, 0.53, 0.98, stone)
        for height in (1.0, 2.07):
            wall.box(mid, y, z + height, span, 0.06, 0.06, C['dark'])
        # Only the continuous plinth and rails follow the street grade.
        wall.v = [(a, b, h + (a - x) * GRADE) for a, b, h in wall.v]
        # Close each wing even when the road's overview mesh hides its ironwork.
        # Leave room for the existing street post and its cap at the west joint.
        posts = ((start + end) / 2, WEST_JOIN + 0.58) if side < 0 else (end,)
        for post in posts:
            wall.box(x + post, y, z + post * GRADE + 1.59, 0.44, 0.53, 1.75, stone)
            wall.box(x + post, y, z + post * GRADE + 2.53, 0.52, 0.6, 0.16, cap)
        bars = max(1, round(span / 0.18))
        for i in range(bars):
            bar = start + (end - start) * (i + 0.5) / bars
            if all(abs(bar - post) > 0.24 for post in posts):
                wall.box(
                    x + bar, y, z + bar * GRADE + 1.52, 0.035, 0.035, 1.51, C['dark']
                )
                if detail:
                    h = z + bar * GRADE
                    wall.cylinder(
                        x + bar, y, h + 2.34, 0.055, 0.13, C['fenceIron'], 4, 0
                    )
                    for sign in (-1, 1):
                        wall.line(
                            (x + bar, y, h + 1.96),
                            (x + bar + sign * 0.078, y, h + 2.12),
                            0.011,
                            C['fenceIron'],
                            4,
                        )
        mesh.add_part('西侧短墙' if side < 0 else '东侧短墙', wall)

    mesh.rotate_z(x, y, -math.radians(l['frontBearing']))
    mesh.add_part('车道分隔栏', lane_dividers(x, y, z, C, detail))
    mesh.add_part('中央保安亭与分隔岛', guard_booth(x, y, z, C, detail))
    return mesh
