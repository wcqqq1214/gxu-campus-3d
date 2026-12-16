"""Linked, individually editable objects for the same street templates as the viewer."""

import base64
import json
import subprocess
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
COLLECTION = '林荫与街景 · 西大'
OWNER = 'GXU_Street'
NAMES = {
    'canopy0': '阔冠树 · 末级枝叶',
    'canopy1': '高冠树 · 末级枝叶',
    'shade': '行道乔木',
    'upright': '小冠乔木',
    'palm': '棕榈',
    'hedge': '绿篱',
    'shrub': '修剪灌木 · 枝梢',
    'bougainvillea': '三角梅',
    'lamps': '校道路灯',
    'gateStandards': '五球庭灯',
    'avenue': '崇文路道旗灯',
    'drains': '路缘雨水篦',
    'treeGrates': '人行道树池篦',
    'shuttle0': '米黄接驳车',
    'shuttle1': '蓝顶接驳车',
    'shuttle2': '浅顶蓝色接驳车',
    'cycle0': '青蓝单车',
    'cycle1': '银灰单车',
    'cycle2': '绛红单车',
    'cycle3': '深蓝电动车',
    'cycle4': '米黄电动车',
}
TINT = '叶色与杆件'
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def templates():
    return json.loads(
        subprocess.check_output(
            ['node', '--experimental-strip-types', 'scripts/blender-streets.mjs'],
            cwd=ROOT,
        )
    )


def collection(parent, name):
    result = parent.children.get(name)
    if result is None:
        result = bpy.data.collections.new(name)
        parent.children.link(result)
    return result


def leaf_mask(raw):
    name = '枝叶 · 程序生成'
    size = raw['size']
    image = bpy.data.images.get(name)
    if image is None:
        image = bpy.data.images.new(name, width=size, height=size, alpha=True)
    if image.size[:] != (size, size):
        image.scale(size, size)
    image.colorspace_settings.name = 'Non-Color'
    image.alpha_mode = 'STRAIGHT'
    pixels = (
        np.frombuffer(base64.b64decode(raw['mask']), dtype=np.uint8).astype(np.float32)
        / 255
    )
    image.pixels.foreach_set(pixels)
    image.update()
    image.pack()
    return image


def street_material(group, image=None, *, tone=None):
    name = '街景 · ' + group
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (
        (0.12, 0.225, 0.064, 1) if group != '杆件' else (0.15, 0.17, 0.18, 1)
    )
    nodes = mat.node_tree.nodes
    nodes.clear()
    wire = mat.node_tree.links.new

    def node(kind, label, x, y):
        n = nodes.new('ShaderNode' + kind)
        n.label = label
        n.location = (x, y)
        return n

    output = node('OutputMaterial', '街景', 820, 20)
    surface = node('BsdfPrincipled', '叶片' if image else group, 510, 20)
    surface.inputs['Roughness'].default_value = 0.88 if group != '杆件' else 0.55
    if group == '杆件':
        surface.inputs['Metallic'].default_value = 0.25
    wire(surface.outputs[0], output.inputs['Surface'])
    original = node('VertexColor', '本色', -730, 210)
    original.layer_name = TINT
    per_object = node('ObjectInfo', '单株色差', -730, -40)

    def multiply(a, b, label, x):
        mix = node('MixRGB', label, x, 155)
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1
        wire(a, mix.inputs[1])
        wire(b, mix.inputs[2])
        return mix.outputs[0]

    base = multiply(
        original.outputs['Color'], per_object.outputs['Color'], '固有色', -450
    )
    if image:
        tex = node('TexImage', '羽状枝梢', -430, -100)
        tex.image = image
        base = multiply(base, tex.outputs['Color'], '叶脉', 0)
        threshold = node('Math', '叶缘', 40, -180)
        threshold.operation = 'GREATER_THAN'
        threshold.inputs[1].default_value = 0.39
        wire(tex.outputs['Alpha'], threshold.inputs[0])
        wire(threshold.outputs[0], surface.inputs['Alpha'])
    elif group == '树冠与根干':
        from campus_daylight import crown_alpha, leaf_tone

        noise = node('TexNoise', '叶团与树皮', -500, -280)
        pos = node('NewGeometry', '位置', -750, -270)
        wire(pos.outputs['Position'], noise.inputs['Vector'])
        noise.inputs['Scale'].default_value = 8
        noise.inputs['Detail'].default_value = 3
        ramp = node('ValToRGB', '斑驳', -250, -230)
        lo, hi = ramp.color_ramp.elements
        lo.position = 0.25
        lo.color = (0.28, 0.29, 0.32, 1)
        hi.position = 0.75
        hi.color = (1.25, 1.27, 1.1, 1)
        wire(noise.outputs[0], ramp.inputs[0])
        base = multiply(base, ramp.outputs[0], '明暗', 60)
        leaves = crown_alpha(
            node,
            wire,
            surface,
            pos.outputs['Position'],
            noise.outputs[0],
            leaf_color=original.outputs['Color'],
        )
        base = leaf_tone(node, wire, base, tone, leaves)
    if group in {'路灯灯罩', '庭灯灯罩'}:
        from campus_presets import night_emission

        # Linked emissive faces light the paving from the actual lamp shape.
        night_emission(
            node, wire, surface, '#ffd18b', 22 if group == '路灯灯罩' else 17
        )
    wire(base, surface.inputs['Base Color'])
    return mat


def linked_mesh(group, materials):
    body = group['body']
    tips = group['shoots']
    m = bpy.data.meshes.new('街景 · ' + NAMES[group['name']])
    parts = [body] + ([tips] if tips else [])
    coords, colors, faces = [], [], []
    for part in parts:
        offset = len(coords)
        coords.extend((x, -z, y) for x, y, z in np.reshape(part['xyz'], (-1, 3)))
        colors.extend(part['rgb'])
        faces.extend((np.reshape(part['triangles'], (-1, 3)) + offset).tolist())
    m.from_pydata(coords, [], faces)
    m.materials.append(
        materials[
            'lamps'
            if group['name'].startswith(('cycle', 'shuttle'))
            or group['name']
            in {'lamps', 'gateStandards', 'avenue', 'drains', 'treeGrates'}
            else 'palm'
            if group['name'] == 'palm'
            else 'body'
        ]
    )
    col = m.color_attributes.new(name=TINT, type='FLOAT_COLOR', domain='POINT')
    rgb = np.ones((len(coords), 4), dtype=np.float32)
    rgb[:, :3] = np.reshape(colors, (-1, 3))
    col.data.foreach_set('color', rgb.ravel())
    if group.get('bulbs'):
        m.materials.append(
            materials['globe' if group['name'] == 'gateStandards' else 'bulb']
        )
        slots = np.zeros(len(faces), dtype=np.int32)
        for a, b in group['bulbs']:
            slots[a:b] = 1
        m.polygons.foreach_set('material_index', slots)
    if tips:
        m.materials.append(materials['tips'])
        start = len(body['triangles']) // 3
        m.polygons.foreach_set(
            'material_index', (np.arange(len(faces)) >= start).astype(np.int32)
        )
        uv = m.uv_layers.new(name='枝梢')
        values = np.zeros((len(faces) * 3, 2), dtype=np.float32)
        values[start * 3 :] = np.reshape(tips['uv'], (-1, 2))[tips['triangles']]
        uv.data.foreach_set('uv', values.ravel())
    m.polygons.foreach_set('use_smooth', np.ones(len(faces), dtype=bool))
    m.update()
    return m


def world(row):
    return C @ Matrix(np.reshape(row[:16], (4, 4)).T.tolist()) @ C.transposed()


def sync_streets(scene):
    from pavement_light import pack_pools

    data = templates()
    pack_pools(data['pools'])
    parent = collection(scene.collection, COLLECTION)
    materials = {
        'tips': street_material('枝梢', leaf_mask(data)),
        'body': street_material('树冠与根干', tone=data['leafTone']),
        'palm': street_material('棕榈羽叶'),
        'lamps': street_material('杆件'),
        'globe': street_material('庭灯灯罩'),
        'bulb': street_material('路灯灯罩'),
    }
    trees = {
        (round(ob.location.x, 1), round(ob.location.y, 1)): ob
        for ob in scene.objects
        if ob.name.startswith('树木示意-')
    }
    old = {obj[OWNER]: obj for obj in parent.all_objects if OWNER in obj}
    prev_meshes = {o.data for o in old.values()}
    # Respect manual edits to placement. The operator can detach a generated
    # instance from synchronisation by removing its GXU_Street property.
    for obj in old.values():
        original = obj.get('GXU_StreetPose')
        if original and not np.allclose(
            np.asarray(obj.matrix_world).ravel(), original, atol=0.001
        ):
            raise ValueError(f'保留手工移动的街景对象，取消覆盖：{obj.name}')
    for group in data['models']:
        key = group['name']
        label = NAMES[key]
        section = collection(parent, label)
        mesh = linked_mesh(group, materials)
        for i, row in enumerate(group['placements']):
            ident = f'{key}/{row[12]:.1f}/{row[14]:.1f}'
            obj = old.pop(ident, None)
            if obj is None:
                obj = bpy.data.objects.new(f'{label} · {i + 1:04d}', mesh)
                section.objects.link(obj)
            else:
                obj.data = mesh
            obj[OWNER] = ident
            frame = world(row)
            if key in {'canopy0', 'canopy1'}:
                tree = trees[round(row[12], 1), round(-row[14], 1)]
                assert tree.data.name == 'Tree-template-' + key[-1]
                np.testing.assert_allclose(
                    tree.matrix_world, frame, rtol=0, atol=0.00032
                )
                obj.parent = tree
                obj.matrix_parent_inverse = Matrix.Identity(4)
                obj.matrix_basis = Matrix.Identity(4)
            else:
                obj.matrix_world = frame
            obj['GXU_StreetPose'] = np.asarray(frame).ravel().tolist()
            obj.color = (*row[16:19], 1)
    if old:
        # All generated poses were checked above. Unlink retired instances
        # together so the dependency graph need not rebuild per object.
        bpy.data.batch_remove(ids=list(old.values()))
    legacy = parent.children.get('公路与远景树带')
    if legacy and not legacy.objects and not legacy.children:
        bpy.data.collections.remove(legacy)
    for mesh in prev_meshes:
        if not mesh.users:
            bpy.data.meshes.remove(mesh)
    print(
        'Street layer:', {name: len(c.objects) for name, c in parent.children.items()}
    )
    return set(data['pools']['receivers'])
