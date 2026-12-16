"""Blender object instances and the matching transient, near-only web layer.

Only the original high-detail object for a zone supplies anchors. Each family
is one editable template and one mesh of points with angle and scale fields.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))

from campus_daylight import array
from campus_fitments import OWNER as FITMENT
from campus_fitments import TINT, add_object, read
from facade_joinery import models
from facade_openings import points_for, stack_points

GROUP = '校舍 · 门窗与立管'
OWNER = 'GXU_Joinery'
TURN = '朝向'
SIZE = '构件比例'
WEB = ROOT / 'public/data/facade-fittings.json'


def plan(scene):
    zones = {
        key: group['id']
        for group in read('models')['zones']
        for key in group['featureIds']
    }
    buildings = {b['id']: b for b in read('buildings') if b['id'] in zones}
    result = {}
    for ob in scene.objects:
        fid = ob.get('featureId')
        if fid not in buildings or ob.type != 'MESH':
            continue
        if not any(
            ob.vertex_groups.get(group)
            for group in ('04_立面窗格', '未核立面沿用原窗格')
        ):
            continue
        mesh = ob.data
        verts = array(mesh.vertices, 'co', 3, np.float32)
        world = np.asarray(ob.matrix_world)
        points = verts @ world[:3, :3].T + world[:3, 3]
        quads = array(mesh.polygons, 'loop_total') == 4
        starts = array(mesh.polygons, 'loop_start')[quads]
        names = np.asarray([m.name if m else '' for m in mesh.materials])
        ids = names[array(mesh.polygons, 'material_index')[quads]]
        corners = array(mesh.loops, 'vertex_index')[starts[:, None] + np.arange(4)]
        rows = stack_points(points_for(buildings[fid], points[corners], ids))
        if rows:
            assert fid not in result
            result[fid] = zones[fid], rows
    return dict(sorted(result.items()))


def placements(blocks):
    result = defaultdict(list)
    for zone, stacks in blocks.values():
        for key, x, y, theta, sx, sy, sz, *heights in stacks:
            for z in heights:
                result[key].append(
                    (
                        x * 0.001,
                        y * 0.001,
                        z * 0.001,
                        theta * 1e-5,
                        sx * 1e-4,
                        sy * 1e-4,
                        sz * 1e-4,
                    )
                )
    return {k: np.asarray(v, dtype=np.float32) for k, v in result.items()}


def instance_graph(ob, template):
    tree = bpy.data.node_groups.new('立面 · ' + template.name, 'GeometryNodeTree')
    for mode in ('INPUT', 'OUTPUT'):
        tree.interface.new_socket(
            name='Geometry', in_out=mode, socket_type='NodeSocketGeometry'
        )

    def node(t, x, y):
        n = tree.nodes.new(t)
        n.location = (x, y)
        return n

    src = node('NodeGroupInput', -300, 315)
    end = node('NodeGroupOutput', 315, 315)
    inst = node('GeometryNodeInstanceOnPoints', 48, 315)
    info = node('GeometryNodeObjectInfo', -300, 90)
    info.inputs['Object'].default_value = template
    info.transform_space = 'ORIGINAL'
    angle = node('GeometryNodeInputNamedAttribute', -545, -192)
    angle.data_type = 'FLOAT'
    angle.inputs['Name'].default_value = TURN
    euler = node('ShaderNodeCombineXYZ', -295, -190)
    scale = node('GeometryNodeInputNamedAttribute', -295, -430)
    scale.data_type = 'FLOAT_VECTOR'
    scale.inputs['Name'].default_value = SIZE
    connect = tree.links.new
    connect(src.outputs[0], inst.inputs['Points'])
    connect(info.outputs['Geometry'], inst.inputs['Instance'])
    connect(angle.outputs['Attribute'], euler.inputs['Z'])
    connect(euler.outputs[0], inst.inputs['Rotation'])
    connect(scale.outputs['Attribute'], inst.inputs['Scale'])
    connect(inst.outputs['Instances'], end.inputs[0])
    ob.modifiers.new('按窗洞放置', 'NODES').node_group = tree


def sync_joinery(scene):
    collection = scene.collection.children.get(GROUP)
    # Never clear or silently overwrite an edited guide mesh or node graph.
    if collection and any(OWNER in o for o in collection.objects):
        verify(scene)
        return
    if not collection:
        collection = bpy.data.collections.new(GROUP)
        scene.collection.children.link(collection)
    entries = placements(plan(scene))
    specs = models()
    assert set(entries) == set(specs)
    for key, (label, reach, source) in specs.items():
        obj = add_object(collection, key, '样件 · ' + label, source, 'buildings')
        del obj[FITMENT]
        del obj['GXU_Digest']
        obj[OWNER] = key
        obj['GXU_距离'] = reach
        obj.hide_render = True
        obj.hide_viewport = True
        data = bpy.data.meshes.new(label + ' · 定位点')
        values = entries[key]
        data.vertices.add(len(values))
        data.vertices.foreach_set('co', values[:, :3].ravel())
        data.attributes.new(TURN, 'FLOAT', 'POINT').data.foreach_set(
            'value', values[:, 3].copy()
        )
        data.attributes.new(SIZE, 'FLOAT_VECTOR', 'POINT').data.foreach_set(
            'vector', values[:, 4:].ravel()
        )
        data.update()
        cloud = bpy.data.objects.new(label + ' · 安装位置', data)
        collection.objects.link(cloud)
        cloud[OWNER] = key + '/points'
        cloud['modelingBasis'] = (
            '按已有墙面、窗格及设备托板定位，构件样式与细部尺寸为估算'
        )
        instance_graph(cloud, obj)
    bpy.context.view_layer.update()
    print('Joinery instances:', {k: len(v) for k, v in entries.items()}, flush=True)


def geometry(template):
    mesh = template.data
    data = mesh.color_attributes[TINT].data
    rgb = np.rint(array(data, 'color_srgb', 4, np.float32)[:, :3] * 255).astype(int)
    vertex = np.rint(
        array(mesh.vertices, 'co', 3, np.float32).astype(float) * 10000
    ).astype(int)
    triangles = []
    for face in mesh.loop_triangles:
        r, g, b = rgb[face.loops[0]]
        triangles.extend([int(r * 65536 + g * 256 + b), *face.vertices])
    return [template['GXU_距离'], vertex.ravel().tolist(), triangles]


def verify(scene, compare=None):
    group = scene.collection.children[GROUP]
    items = {ob[OWNER]: ob for ob in group.objects if OWNER in ob}
    blocks = plan(scene)
    entries = placements(blocks)
    specs = models()
    assert len(items) == 2 * len(entries) == 2 * len(specs)
    templates = {}
    for key, values in entries.items():
        model, cloud = items[key], items[key + '/points']
        assert model.hide_render and model.hide_viewport
        assert not cloud.hide_render and not cloud.hide_viewport
        _, reach, source = specs[key]
        data = cloud.data
        assert model['GXU_距离'] == reach
        for obj in (model, cloud):
            np.testing.assert_array_equal(obj.matrix_world, np.eye(4))
        np.testing.assert_allclose(
            array(model.data.vertices, 'co', 3, np.float32), source.v, atol=1e-6
        )
        assert [tuple(p.vertices) for p in model.data.polygons] == source.f
        colors = array(
            model.data.color_attributes[TINT].data, 'color_srgb', 4, np.float32
        )
        rgb = np.rint(
            colors[array(model.data.polygons, 'loop_start'), :3] * 255
        ).astype(np.uint8)
        assert [bytes(color).hex() for color in rgb] == source.m
        np.testing.assert_array_equal(
            array(data.vertices, 'co', 3, np.float32), values[:, :3]
        )
        np.testing.assert_array_equal(
            array(data.attributes[TURN].data, 'value', 1, np.float32), values[:, 3]
        )
        np.testing.assert_array_equal(
            array(data.attributes[SIZE].data, 'vector', 3, np.float32), values[:, 4:]
        )
        tree = cloud.modifiers[0].node_group
        assert len(tree.links) == 6
        info = next(n for n in tree.nodes if n.type == 'OBJECT_INFO')
        assert (
            info.inputs['Object'].default_value == model
            and info.transform_space == 'ORIGINAL'
        )
        templates[key] = geometry(model)
    result = {'templates': templates, 'blocks': blocks}
    payload = json.dumps(result, separators=(',', ':'), sort_keys=True) + '\n'
    if compare:
        assert payload == compare.read_text(), (
            'Regenerate facade-fittings.json from the validated scene'
        )
    print(
        'Verified joinery:',
        len(blocks),
        'buildings,',
        sum(map(len, entries.values())),
        'instances,',
        len(payload),
        'bytes',
        flush=True,
    )
    return payload


if __name__ == '__main__':
    path = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    if path.suffix != '.json':
        raise ValueError('Export to a new .json file')
    data = verify(bpy.context.scene)
    with path.open('x') as f:
        f.write(data)
