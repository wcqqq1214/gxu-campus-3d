"""Editable Cycles lighting for the library and Teaching Six street elevations."""

import base64
import re

import bpy
import numpy as np

from campus_daylight import array

IMAGE = '图书馆与六教 · 窗灯分区'
ROOMS = 'GXU_StudyRooms'
SHADES = '图书馆与六教 · 玻璃分格和卷帘'


def coordinates(mesh, front, metres, materials):
    """Project glass only. Keep room selection constant across a face."""
    w, h = metres
    c, s = front['axis']
    slots = [
        i
        for i, mat in enumerate(mesh.materials)
        if mat and re.sub(r'\.\d+$', '', mat.name) in materials
    ]
    glass = np.isin(array(mesh.polygons, 'material_index'), slots)
    start = array(mesh.polygons, 'loop_start')
    size = array(mesh.polygons, 'loop_total')
    vertex = array(mesh.loops, 'vertex_index')
    points = array(mesh.vertices, 'co', 3, np.float32) - front['origin']
    x, y, z = points.T
    local = np.stack((x * c + y * s, y * c - x * s, z), axis=1)
    u, v, level = (np.add.reduceat(local[vertex], start, axis=0) / size[:, None]).T
    data = np.zeros((len(vertex), 3), dtype=np.float32)
    for lo, hi, half, low, high, offset in front['strips']:
        inside = (
            glass
            & (v > lo)
            & (v < hi)
            & (np.abs(u) < half)
            & (level > low)
            & (level < high)
        )
        assert inside.any(), (mesh.name, offset)
        corners = np.repeat(inside, size)
        pos = local[vertex[corners]]
        data[corners, 0] = 0.5 + pos[:, 0] / w
        data[corners, 1] = (offset + pos[:, 2]) / h
        data[corners, 2] = 1
    return data


def packed(name, study):
    w, h = study['width'], study['height']
    pixels = np.frombuffer(base64.b64decode(study['pixels']), np.uint8)
    assert pixels.size == w * h * 4
    image = bpy.data.images.get(name)
    if image is None:
        image = bpy.data.images.new(name, width=w, height=h, alpha=False)
        image[ROOMS] = 1
    elif not image.get(ROOMS) or image.library:
        raise RuntimeError('Reserve a separate image for ' + name)
    if tuple(image.size) != (w, h):
        image.scale(w, h)
    # Row zero is the ground floor in both the DataTexture and Blender.
    image.colorspace_settings.name = 'Non-Color'
    image.pixels.foreach_set(pixels.astype(np.float32) / 255)
    image.update()
    image.pack()


def sync(scene, study):
    packed(IMAGE, study)
    packed(SHADES, study['day'])
    for front in study['fronts']:
        (obj,) = [o for o in scene.objects if o.get('landmark') == front['landmark']]
        mesh = obj.data
        data = coordinates(mesh, front, study['metres'], study['materials'])
        attrib = mesh.attributes.get(ROOMS)
        if not attrib:
            attrib = mesh.attributes.new(ROOMS, 'FLOAT_VECTOR', 'CORNER')
        assert attrib.domain == 'CORNER' and attrib.data_type == 'FLOAT_VECTOR'
        attrib.data.foreach_set('vector', data.ravel())


def lights(node, link, shader, active, frame, valid):
    # Missing attributes return zero on other buildings using the same glass.
    uv = node('Attribute', '阅览室及教室', -2520, -2730)
    uv.attribute_name = ROOMS
    gate = node('SeparateXYZ', '独立窗灯范围', -2110, -2530)
    link(uv.outputs['Vector'], gate.inputs[0])
    day = node('TexImage', '分格着色和卷帘', -2160, -3420)
    day.image = bpy.data.images[SHADES]
    day.extension = 'CLIP'
    link(uv.outputs['Vector'], day.inputs[0])
    gain = node('VectorMath', '日间玻璃颜色', -1780, -3420)
    gain.operation = 'SCALE'
    gain.inputs['Scale'].default_value = 2.5
    link(day.outputs[0], gain.inputs[0])
    daymask = node('Math', '仅在白天显示卷帘', -1530, -3430)
    daymask.operation = 'SUBTRACT'
    daymask.inputs[0].default_value = 1
    link(active, daymask.inputs[1])
    weight = node('Math', '阅览室日光', -1180, -3460)
    weight.operation = 'MULTIPLY'
    link(daymask.outputs[0], weight.inputs[0])
    link(gate.outputs['Z'], weight.inputs[1])
    base = shader.inputs['Base Color']
    shade = node('MixRGB', '玻璃膜与书架剪影', -860, -3410)
    shade.blend_type = 'MULTIPLY'
    link(weight.outputs[0], shade.inputs[0])
    link(base.links[0].from_socket, shade.inputs[1])
    link(gain.outputs[0], shade.inputs[2])
    link(shade.outputs[0], base)

    tex = node('TexImage', '南北楼层亮灯图', -2170, -2830)
    tex.image = bpy.data.images[IMAGE]
    tex.extension = 'CLIP'
    tex.interpolation = 'Linear'
    link(uv.outputs['Vector'], tex.inputs[0])
    rgb = node('VectorMath', '还原窗灯线性亮度', -1800, -2810)
    rgb.operation = 'MULTIPLY'
    for i in range(2):
        link(tex.outputs['Color'], rgb.inputs[i])
    bar = node('Math', '可见窗棂', -1500, -2730)
    bar.operation = 'MULTIPLY'
    link(frame, bar.inputs[0])
    link(valid, bar.inputs[1])
    level = node('Math', '窗灯透光', -1220, -2730)
    level.operation = 'MULTIPLY_ADD'
    link(bar.outputs[0], level.inputs[0])
    level.inputs[1].default_value = -1.34
    level.inputs[2].default_value = 1.4
    on = node('Math', '自习室夜间照明', -940, -2700)
    on.operation = 'MULTIPLY'
    link(level.outputs[0], on.inputs[0])
    link(active, on.inputs[1])
    for label, slot, socket, y in (
        ('窗内冷暖色', 'Emission Color', rgb.outputs[0], -2520),
        ('阅览室及教室亮度', 'Emission Strength', on.outputs[0], -2820),
    ):
        old = shader.inputs[slot]
        mix = node('MixRGB', label, 40, y)
        link(gate.outputs['Z'], mix.inputs[0])
        link(old.links[0].from_socket, mix.inputs[1])
        link(socket, mix.inputs[2])
        link(mix.outputs[0], old)
