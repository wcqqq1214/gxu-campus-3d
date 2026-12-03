"""Sixth Teaching Building's Nursing Garden. Sculpture axes: +X rump, -Y reading face."""

import gzip
import json
from functools import lru_cache
from pathlib import Path

from building_finishes import rgb
from geometry import MATERIALS, Mesh, material

ASSETS = Path(__file__).with_name('assets')
LOCAL_X, LOCAL_Y = 4.30, -55.50
GROUND_Z = 3.72273
HOOF_LEVEL = 2.18


@lru_cache(maxsize=1)
def animal_meshes():
    with gzip.open(ASSETS / 'six-cow-mesh.json.gz', 'rt', encoding='utf-8') as stream:
        return json.load(stream)


def finishes(colors, detail):
    import bpy

    palette = {
        'carved': ('#95644f', 0.92, 'carved'),
        'base': ('#434848', 0.49, None),
    }
    if detail:
        palette.update(
            horn=('#986d58', 0.86, None),
            hoof=('#805d4f', 0.88, None),
            incision=('#51392e', 0.93, None),
            dedication=('#575b57', 0.48, 'dedication'),
            title=('#a6785c', 0.90, 'title'),
        )
    result = {}
    for role, (tint, roughness, texture) in palette.items():
        textured = detail and texture
        name = 'sixCow-' + role + ('-textured' if textured else '')
        if name not in colors:
            colors[name] = material(name, rgb(tint), roughness)
            if textured:
                mat = MATERIALS[colors[name]]
                tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
                tex.image = bpy.data.images.load(
                    str(ASSETS / f'six-cow-{texture}.jpg'), check_existing=True
                )
                tex.image.pack()
                mat.node_tree.links.new(
                    tex.outputs['Color'],
                    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'],
                )
        result[role] = colors[name]
    return result


def local(point):
    x, y, z = point
    return (LOCAL_X - y, LOCAL_Y + x, GROUND_Z + z)


def stone_uv(pts):
    from mathutils import Vector

    normal = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[0]))
    axis = max(range(3), key=lambda i: abs(normal[i]))
    # Registered heights across courses on the animal and its pedestal.
    return [
        ((y if axis == 0 else x) / 1.64, (y if axis == 2 else z) / 1.47)
        for x, y, z in pts
    ]


def far_hoof_soles(vertices, faces):
    """Extend each simplified leg's terminal cross-section down into the capstone."""
    import bmesh

    # At 16 cm the eight shanks are separate, above the decimated tips and
    # below both tails. Retain their own contours and the original upper body.
    body = bmesh.new()
    try:
        verts = [body.verts.new(co) for co in vertices]
        for face in faces:
            body.faces.new([verts[i] for i in face])
        cut = bmesh.ops.bisect_plane(
            body,
            geom=[*body.verts, *body.edges, *body.faces],
            plane_co=(0, 0, 0.16),
            plane_no=(0, 0, 1),
            dist=1e-6,
            clear_inner=True,
        )
        rim = [e for e in cut['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        soles = bmesh.ops.holes_fill(body, edges=rim, sides=0)['faces']
        if len(soles) != 4:
            raise ValueError('Expected four separate far hoof soles per animal')
        for sole in soles:
            for v in sole.verts:
                v.co.z = -0.004  # Allow for Draco position quantization.
        body.verts.index_update()
        return [tuple(v.co) for v in body.verts], [
            [v.index for v in f.verts] for f in body.faces
        ]
    finally:
        body.free()


def slab(
    mesh,
    bottom,
    top,
    widths,
    depths,
    role,
    colors,
    *,
    reading=None,
    offset=0,
    top_offset=None,
):
    def ring(a, b, z, offset):
        return [
            (-a + offset, -b, z),
            (a + offset, -b, z),
            (a + offset, b, z),
            (-a + offset, b, z),
        ]

    lower = ring(widths[0] / 2, depths[0] / 2, bottom, offset)
    upper = ring(
        widths[1] / 2, depths[1] / 2, top, offset if top_offset is None else top_offset
    )

    def face(pts, mat, uv=None):
        mesh.face(
            [local(p) for p in pts],
            colors[mat],
            uv if uv is not None else stone_uv(pts),
        )

    for i in range(4):
        j = (i + 1) % 4
        pts = [lower[i], lower[j], upper[j], upper[i]]
        if i == 0 and reading:
            face(pts, reading, [(0, 0), (1, 0), (1, 1), (0, 1)])
        else:
            face(pts, role)
    face(upper, role)
    face(lower[::-1], role)


def add_sixth_bull(mesh, colors, detail):
    mats = finishes(colors, detail)
    plinth = Mesh()
    # Embedded toe follows the v5 slope. The exposed top is level.
    slab(plinth, -0.245, 0.075, (5.43, 5.40), (2.22, 2.19), 'base', mats)
    slab(
        plinth,
        0.075,
        1.145,
        (5.27, 5.27),
        (2.10, 2.10),
        'base',
        mats,
        reading='dedication' if detail else None,
    )
    slab(plinth, 1.145, 1.20, (5.34, 5.36), (2.17, 2.18), 'base', mats)
    mesh.add_part('哺育园 · 深灰纪念台与碑文', plinth)
    rock = Mesh()
    if detail:
        # Split three masonry courses into individually chamfered blocks. The two
        # central dressed stones run the full height of the name panel.
        for side in (-1, 1):
            for row, (bottom, top, outer0, outer1, depth0, depth1) in enumerate(
                [
                    (1.20, 1.58, 2.02, 2.02, 1.94, 1.94),
                    (1.58, 2.012, 2.02, 1.83, 1.94, 1.83),
                ]
            ):
                split = 1.29 if row == 0 else 1.53
                for l, r, rt in [(0.84, split, split), (split, outer0, outer1)]:
                    centre = side * (l + r) / 2
                    slab(
                        rock,
                        bottom,
                        top,
                        (r - l - 0.008, rt - l - 0.012),
                        (depth0, depth1),
                        'carved',
                        mats,
                        offset=centre,
                        top_offset=side * (l + rt) / 2,
                    )
        slab(
            rock,
            1.20,
            2.012,
            (1.679, 1.679),
            (1.94, 1.83),
            'carved',
            mats,
            reading='title',
        )
        for left, right in [
            (-1.88, -1.07),
            (-1.07, -0.04),
            (-0.04, 0.70),
            (0.70, 1.83),
        ]:
            slab(
                rock,
                2.009,
                HOOF_LEVEL,
                (right - left - 0.008, right - left - 0.014),
                (1.85, 1.79),
                'carved',
                mats,
                offset=(left + right) / 2,
            )
    else:
        slab(rock, 1.20, 1.64, (4.01, 3.98), (1.94, 1.93), 'carved', mats)
        slab(rock, 1.64, 2.01, (3.98, 3.70), (1.93, 1.83), 'carved', mats)
        slab(
            rock,
            2.01,
            HOOF_LEVEL,
            (3.72, 3.35),
            (1.85, 1.79),
            'carved',
            mats,
            offset=-0.035,
        )
    # The 2018 broadside has a carved stone web between the legs, with an
    # undercut beside the hock. Its depth is hidden in both published side views.
    profile = [
        (-1.12, 0),
        (0.82, 0),
        (0.73, 0.07),
        (0.61, 0.13),
        (0.50, 0.31),
        (0.47, 0.47),
        (0.51, 0.60),
        (0.31, 0.71),
        (-0.50, 0.75),
        (-0.70, 0.57),
        (-0.87, 0.36),
        (-1.12, 0.26),
    ]
    faces = [
        [(u, side, HOOF_LEVEL + h - 0.008) for u, h in profile]
        for side in (-0.018, 0.34)
    ]

    def stone_face(pts):
        rock.face([local(v) for v in pts], mats['carved'], stone_uv(pts))

    stone_face(faces[0])
    stone_face(faces[1][::-1])
    for i in range(len(profile)):
        j = (i + 1) % len(profile)
        stone_face([faces[0][j], faces[0][i], faces[1][i], faces[1][j]])
    mesh.add_part('哺育园 · 红石刻名台', rock)
    for item in animal_meshes()['near' if detail else 'far']:
        part = Mesh()
        vertices, part.f = item['v'], item['f']
        if not detail and item['finish'] == 'carved':
            vertices, part.f = far_hoof_soles(vertices, part.f)
        points = [(x, y, z + HOOF_LEVEL) for x, y, z in vertices]
        part.v = [local(v) for v in points]
        part.m = [mats.get(item['finish'], mats['carved'])] * len(part.f)
        if detail and item['finish'] == 'carved':
            part.face_uvs = {
                i: stone_uv([points[a] for a in face]) for i, face in enumerate(part.f)
            }
        mesh.add_part('哺育园 · ' + item['name'], part)
