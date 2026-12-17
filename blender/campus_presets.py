"""Editable Cycles lighting. One scene property controls all four times of day.

Drivers use simple expressions only. No startup scripts, add-ons, frame changes
or Python execution are needed when the saved .blend is opened.
"""

import base64
import math

import bpy
import numpy as np
from mathutils import Color, Vector

PRESETS = ('morning', 'day', 'evening', 'night')
LABELS = ('晨间', '日景', '傍晚', '夜景')
CONTROL = 'GXU_时段'
SWITCH = 'GXU · 夜灯开关'
SKY_NAMES = {k: f'{label} · 程序天空' for k, label in zip(PRESETS, LABELS, strict=True)}
TOWER_FINISHES = {
    'studentTowerMasonry',
    'studentTowerBrick',
    'studentTowerTank',
    'cafeCopperRail',
    'cafeStairSteel',
    'cafeChequerPlate',
}
AUDITORIUM_FINISHES = {
    'auditoriumGranite',
    'auditoriumStone',
    'auditoriumAshlar',
    'auditoriumIvory',
    'auditoriumBrass',
    'auditoriumFrame',
}
ARTS_FINISHES = {'artsPorticoLimestone', 'artsLettering'}
SPORTS_FINISHES = {'sportsCollegeCreamStone', 'sportsCollegeLettering'}
LOCAL_WASH = {
    'libraryInk': ('图书馆馆名', (208.003, -487.953, 15.18), 41.2, 42.8),
    'timeLetter': ('时光之门铭牌', (191.224, -355.219, 2.823), 0.81, 1.65),
    **dict.fromkeys(TOWER_FINISHES, ('旋梯', (239.9, 50.12, 6.54), 1.8, 6.65)),
    **dict.fromkeys(
        ARTS_FINISHES, ('艺术学院西门廊', (351.62, -132.13, 5.46), 2.64, 9.82)
    ),
    **dict.fromkeys(
        SPORTS_FINISHES, ('体育学院斜门厅', (-163.38, -437.92, 4.31), 1.45, 4.562)
    ),
    'gymCladding': ('综合体育馆南廊', (-85.46, -395.828, 8.52), 8.21, 27.3),
}
NIGHT_MATERIALS = {
    'libraryInk': ('#ffd484', 2.21),
    'mathSignInk': ('#ffcf75', 2.06),
    'mathFoyer': ('#ffe4c7', 1.32),
    'mathPorticoStone': ('#ffdbac', 1.21),
    **dict.fromkeys(SPORTS_FINISHES, ('#ffdda9', 0.415)),
    'gymCladding': ('#ffe4bd', 0.184),
    **dict.fromkeys(ARTS_FINISHES, ('#ffddb2', 0.32)),
    **dict.fromkeys(AUDITORIUM_FINISHES, ('#ffe0b9', 0.395)),
    **dict.fromkeys(TOWER_FINISHES, ('#ffd9ad', 0.54)),
    'agriFoyerGlass': ('#ffc890', 0.98),
    'laboratory_shell': ('#ffdfb2', 0.112),
    'mechSignBlue': ('#94a7bf', 0.19),
    'gateStone': ('#ffce93', 0.32),
    'gateTrim': ('#ffce93', 0.46),
    'gateRecess': ('#ffce93', 0.105),
    'gateRed': ('#ec3015', 1.19),
    'timeLetter': ('#dec68d', 0.276),
    'timeLight': ('#c8ebff', 1.8),
    'timeSilver': ('#92c6ef', 0.057),
    'lampGlass': ('#fff0d0', 3.5),
    'campusLanternSilk': ('#fb4117', 0.591),
    'campusGardenLamp': ('#fff0d0', 3.5),
    'campusExhibition': ('#ffe6bf', 1.46),
    'libraryReadingLamp': ('#fede99', 2.26),
    'huiLobbyLight': ('#fede99', 2.26),
}


def linear(rgb):
    return Color(
        tuple(v / 255 for v in bytes.fromhex(rgb[1:]))
    ).from_srgb_to_scene_linear()


def drive(scene, prop, key, values, index=-1):
    """Do not take ownership of an artist's existing driver."""
    owner = prop.id_data
    anim = owner.animation_data
    path = prop.path_from_id(key)
    if anim:
        previous = anim.drivers.find(path, index=max(0, index))
        if previous:
            variables = previous.driver.variables
            if (
                len(variables) != 1
                or variables[0].name != 'gxutime'
                or variables[0].targets[0].id != scene
                or variables[0].targets[0].data_path != f'["{CONTROL}"]'
            ):
                raise ValueError(f'保留现有驱动器，取消同步：{owner.name} {path}')
    curve = prop.driver_add(key, index)
    driver = curve.driver
    driver.type = 'SCRIPTED'
    var = driver.variables[0] if driver.variables else driver.variables.new()
    var.name = 'gxutime'
    var.type = 'SINGLE_PROP'
    target = var.targets[0]
    target.id_type = 'SCENE'
    target.id = scene
    target.data_path = f'["{CONTROL}"]'
    driver.expression = (
        ' + '.join(f'{v:.8g} * (gxutime == {i})' for i, v in enumerate(values) if v)
        or '0'
    )
    assert driver.is_simple_expression


def setup(scene, lighting):
    if CONTROL not in scene:
        scene[CONTROL] = 1
    elif not isinstance(scene[CONTROL], int) or not 0 <= scene[CONTROL] <= 3:
        raise ValueError(f'保留已有场景属性 {CONTROL}，请检查其数值')
    scene.id_properties_ui(CONTROL).update(
        min=0,
        max=3,
        default=1,
        description='0 晨间  /  1 日景  /  2 傍晚  /  3 夜景（含室内灯和路灯）',
    )
    sun = scene.objects['下午日光']
    ambient = scene.world.node_tree.nodes['Background']
    presets = [lighting[k] for k in PRESETS]
    rotations = []
    for p in presets:
        x, y, z = p['direction']
        rotations.append(Vector((x, -z, y)).to_track_quat('Z', 'Y').to_euler())
    for i in range(3):
        drive(scene, sun, 'rotation_euler', [v[i] for v in rotations], i)
        drive(scene, sun.data, 'color', [linear(p['sun'])[i] for p in presets], i)
        drive(
            scene,
            ambient.inputs['Color'],
            'default_value',
            [linear(p['skyLight'])[i] for p in presets],
            i,
        )
    drive(scene, sun.data, 'energy', [p['power'] for p in presets])
    drive(
        scene,
        ambient.inputs['Strength'],
        'default_value',
        [p['hemisphere'] for p in presets],
    )
    group = bpy.data.node_groups.get(SWITCH)
    if group is None:
        group = bpy.data.node_groups.new(SWITCH, 'ShaderNodeTree')
        group.interface.new_socket(
            name='夜灯', in_out='OUTPUT', socket_type='NodeSocketFloat'
        )
        out = group.nodes.new('NodeGroupOutput')
        source = group.nodes.new('ShaderNodeValue')
        source.location = (-245, 0)
        source.name = source.label = '夜间'
        group.links.new(source.outputs[0], out.inputs[0])
    drive(scene, group.nodes['夜间'].outputs[0], 'default_value', [0, 0, 0, 1])


def night_switch(node, x, y):
    switch = node('Group', '时段控制', x, y)
    switch.node_tree = bpy.data.node_groups[SWITCH]
    return switch.outputs[0]


FOYER = '报告厅 · 幕墙内侧灯光'


def foyer_map(node, wire, data):
    """Wrap the viewer's light levels around the ellipse in the survey frame."""
    w, h = data['width'], data['height']
    image = bpy.data.images.get(FOYER) or bpy.data.images.new(
        FOYER, width=w, height=h, alpha=False
    )
    if tuple(image.size) != (w, h):
        image.scale(w, h)
    image.colorspace_settings.name = 'Non-Color'
    pixels = np.ones((w * h, 4), dtype=np.float32)
    values = np.frombuffer(base64.b64decode(data['pixels']), np.uint8)
    pixels[:, :3] = values[:, None] / 255
    image.pixels.foreach_set(pixels.ravel())
    image.update()
    image.pack()

    geo = node('NewGeometry', '弧面位置', -2360, -1740)
    uv = node('VectorMath', '椭圆归一', -2150, -1740)
    uv.operation = 'MULTIPLY_ADD'
    uv.inputs[1].default_value = (1 / 25.54, -1 / 18.96, 1 / 32)
    uv.inputs[2].default_value = (-159.70631 / 25.54, 540.0389 / 18.96, 0)
    wire(geo.outputs['Position'], uv.inputs[0])
    axes = node('SeparateXYZ', '幕墙坐标', -1920, -1740)
    wire(uv.outputs[0], axes.inputs[0])
    angle = node('Math', '弧角', -1680, -1740)
    angle.operation = 'ARCTAN2'
    wire(axes.outputs[0], angle.inputs[0])
    wire(axes.outputs[1], angle.inputs[1])
    phase = node('Math', '幕墙分格', -1450, -1740)
    phase.operation = 'MULTIPLY_ADD'
    phase.inputs[1].default_value = 1 / math.tau
    phase.inputs[2].default_value = 0.5
    wire(angle.outputs[0], phase.inputs[0])
    combined = node('CombineXYZ', '周向与高度', -1240, -1740)
    wire(phase.outputs[0], combined.inputs[0])
    wire(axes.outputs[2], combined.inputs[1])
    mask = node('TexImage', '幕墙灯槽', -1020, -1740)
    mask.image = image
    mask.extension = 'EXTEND'
    wire(combined.outputs[0], mask.inputs[0])
    intensity = node('Math', '檐下灯光', -412, -1740)
    intensity.operation = 'MULTIPLY'
    wire(mask.outputs[0], intensity.inputs[0])
    wire(night_switch(node, -740, -2150), intensity.inputs[1])
    return intensity.outputs[0]


def night_emission(node, wire, shader, color, watts, foyer=None, daylight=0):
    shader.inputs['Emission Color'].default_value = (*linear(color), 1)
    gain = node('Math', '灯光强度', 230, -1540)
    gain.operation = 'MULTIPLY_ADD'
    gain.inputs[1].default_value = watts - daylight
    gain.inputs[2].default_value = daylight
    factor = foyer_map(node, wire, foyer) if foyer else night_switch(node, -12, -1500)
    wire(factor, gain.inputs[0])
    wire(gain.outputs[0], shader.inputs['Emission Strength'])


def apply_preset(scene, key):
    scene[CONTROL] = PRESETS.index(key)
    scene.update_tag()
    bpy.context.view_layer.update()
