"""Shared web/Cycles pavement lighting. Bake the falloff and tint, never a photograph."""

import base64

import bpy
import numpy as np

from campus_presets import night_switch

IMAGE = '路灯 · 校园铺装照度'


PARKING_FINISHES = frozenset(
    {
        'campusPavement',
        'entryGrassPaver',
        'materialsGrassPaver',
        'yulinGrassGrid',
        'labCourtGranite',
    }
)


def parking_contact(node, link, base):
    """Trace nearby tyres, wheel wells and the body against the actual slab."""
    contact = node('AmbientOcclusion', '停车坪接触阴影', -475, -2410)
    contact.samples = 6
    contact.only_local = False
    contact.inputs['Distance'].default_value = 0.68
    shade = node('MixRGB', '底盘与铺装间遮光', 310, -2300)
    shade.blend_type = 'MULTIPLY'
    # Cycles already traces the broad underbody shadow. Keep the additional
    # local contrast subtle on the joints and beneath the tyre shoulders.
    shade.inputs[0].default_value = 0.36
    if base.is_linked:
        link(base.links[0].from_socket, shade.inputs[1])
    else:
        shade.inputs[1].default_value = base.default_value
    link(contact.outputs['Color'], shade.inputs[2])
    link(shade.outputs[0], base)


def pack_pools(data):
    size = data['size']
    img = bpy.data.images.get(IMAGE) or bpy.data.images.new(
        IMAGE, width=size, height=size, alpha=False
    )
    if img.size[:] != (size, size):
        img.scale(size, size)
    img.colorspace_settings.name = 'Non-Color'
    e, s, w, h = data['extent']
    falloff = (
        np.frombuffer(base64.b64decode(data['mask']), dtype=np.uint8)
        .reshape(size, size)
        .astype(np.float32)
        / 255
    )

    # Same south-gate wash as context-style.ts. The texture runs southwards.
    def smooth(d):
        u = np.clip(d, 0, 1)
        return u * u * (3 - 2 * u)

    t = (np.arange(size, dtype=np.float32) + 0.5) / size
    x = np.abs(e + t * w + 373.291)
    y = np.abs(s + t * h - 1246.02)
    beam = (1 - smooth((y - 1) / 13)) ** 2
    np.maximum(falloff, beam[:, None] * (1 - smooth((x - 16) / 8)) * 0.51, out=falloff)
    pixels = np.ones((size, size, 4), dtype=np.float32)
    # Cool reflected light around the three spots, warm garden lights beyond.
    u = e + t * w - 193.17
    v = s + t * h - 345.738
    plaza = 1 - smooth((np.hypot(v[:, None], u) - 10.9) / 5.8)
    for i, (warm, cool) in enumerate(zip((1, 0.59, 0.27), (0.63, 0.84, 1))):
        pixels[:, :, i] = (falloff * (warm + plaza * (cool - warm)))[::-1]
    img.pixels.foreach_set(pixels.ravel())
    img.update()
    img.pack()
    img['GXU_Extent'] = [e, -s - h, w, h]


def library_beams(node, wire, profile, position, tint):
    beams = profile['beams']
    scale = beams['scale']
    point = node('VectorMath', '柱面光斑纵横比', -2820, -3010)
    point.operation = 'MULTIPLY'
    point.inputs[1].default_value = scale
    wire(position, point.inputs[0])
    near = node('Math', '相邻两灯', -2220, -3080)
    near.operation = 'MINIMUM'
    for i, origin in enumerate(beams['centres']):
        radius = node(
            'VectorMath', ('西墩' if not i else '东墩') + '光斑', -2540, -2960 - 282 * i
        )
        radius.operation = 'DISTANCE'
        radius.inputs[1].default_value = tuple(
            x * a for x, a in zip(origin, scale, strict=True)
        )
        wire(point.outputs[0], radius.inputs[0])
        wire(radius.outputs['Value'], near.inputs[i])
    beam = node('MapRange', '图书馆南立面光斑', -1920, -3140)
    beam.interpolation_type = 'SMOOTHSTEP'
    for i, val in enumerate((0.16, 1, beams['strength'], 0), start=1):
        beam.inputs[i].default_value = val
    wire(near.outputs[0], beam.inputs[0])
    blend = node('VectorMath', '柱面与檐下照明', -1220, -3040)
    blend.operation = 'MULTIPLY_ADD'
    blend.inputs[0].default_value = profile['tint']
    wire(beam.outputs[0], blend.inputs[1])
    wire(tint, blend.inputs[2])
    return blend.outputs[0]


def pier_light(node, wire, profile, position, light):
    """Use the red channel of the warm pavement map for the local falloff."""
    height = node('SeparateXYZ', '柱身标高', -2060, -2500)
    wire(position, height.inputs[0])
    stops = profile['stops']
    limit = stops[-1][0]
    span = node('MapRange', '檐下受光范围', -1810, -2580)
    wire(height.outputs['Z'], span.inputs[0])
    span.inputs[1].default_value = profile['datum']
    span.inputs[2].default_value = profile['datum'] + limit
    colour = node('ValToRGB', '石柱上下返光', -1430, -2560)
    colour.color_ramp.interpolation = 'EASE'
    elements = colour.color_ramp.elements
    for i, (z, level) in enumerate(stops):
        tag = z / limit
        slot = (
            elements[0]
            if i == 0
            else elements[-1]
            if i == len(stops) - 1
            else elements.new(tag)
        )
        slot.position = tag
        slot.color = (*(v * level for v in profile['tint']), 1)
    wire(span.outputs[0], colour.inputs[0])
    split = node('SeparateXYZ', '入口灯池', -1410, -2320)
    wire(light, split.inputs[0])
    reflected = node('VectorMath', '柱身间接光', -880, -2420)
    reflected.operation = 'SCALE'
    tint = colour.outputs[0]
    if profile.get('beams'):
        tint = library_beams(node, wire, profile, position, tint)
    wire(tint, reflected.inputs[0])
    wire(split.outputs['X'], reflected.inputs['Scale'])
    return reflected.outputs[0]


def pavement(node, wire, shader, profile=None):
    image = bpy.data.images[IMAGE]
    e, n, w, h = image['GXU_Extent']
    geo = node('NewGeometry', '照明位置', -2560, -1870)
    uv = node('VectorMath', '照明范围', -2300, -1880)
    uv.operation = 'MULTIPLY_ADD'
    uv.inputs[1].default_value = (1 / w, 1 / h, 0)
    uv.inputs[2].default_value = (-e / w, -n / h, 0)
    wire(geo.outputs['Position'], uv.inputs[0])
    tx = node('TexImage', '路灯在铺装面的分布', -2010, -1830)
    tx.image = image
    tx.extension = 'CLIP'
    wire(uv.outputs[0], tx.inputs[0])
    night = night_switch(node, -1480, -2190)
    energy = node('Math', '夜间路面受光', -1160, -1920)
    energy.operation = 'MULTIPLY'
    energy.inputs[0].default_value = 1.35
    wire(night, energy.inputs[1])
    wire(energy.outputs[0], shader.inputs['Emission Strength'])
    # Preserve road markings and aggregate through the warm light.
    base = shader.inputs['Base Color']
    diffuse = node('VectorMath', '道路反照率', -1440, -1540)
    diffuse.operation = 'MULTIPLY_ADD'
    if base.is_linked:
        wire(base.links[0].from_socket, diffuse.inputs[0])
    else:
        diffuse.inputs[0].default_value = base.default_value[:3]
    diffuse.inputs[1].default_value = (0.9, 0.9, 0.9)
    diffuse.inputs[2].default_value = (0.048, 0.048, 0.048)
    cap = node('VectorMath', '标线亮度上限', -970, -1600)
    cap.operation = 'MINIMUM'
    cap.inputs[1].default_value = (0.34, 0.34, 0.34)
    wire(diffuse.outputs[0], cap.inputs[0])
    tint = node('VectorMath', '路灯与雕塑投光', -550, -1600)
    tint.operation = 'MULTIPLY'
    light = tx.outputs['Color']
    if profile:
        light = pier_light(node, wire, profile, geo.outputs['Position'], light)
    wire(light, tint.inputs[1])
    wire(cap.outputs[0], tint.inputs[0])
    wire(tint.outputs[0], shader.inputs['Emission Color'])


def local_wash(node, wire, shader, label, center, inner, outer):
    """Radial spill from a local fixture group, in Blender ENU metres."""
    pos = node('NewGeometry', label + '位置', -1940, -2420)
    radius = node('VectorMath', label + '灯距', -1730, -2420)
    radius.operation = 'DISTANCE'
    wire(pos.outputs['Position'], radius.inputs[0])
    radius.inputs[1].default_value = center
    falloff = node('MapRange', label + '衰减', -1490, -2420)
    falloff.interpolation_type = 'SMOOTHSTEP'
    wire(radius.outputs['Value'], falloff.inputs[0])
    for i, val in enumerate((inner, outer, 1, 0), start=1):
        falloff.inputs[i].default_value = val
    power = shader.inputs['Emission Strength']
    dimmer = node('Math', label + '受光', -1240, -2420)
    dimmer.operation = 'MULTIPLY'
    wire(power.links[0].from_socket, dimmer.inputs[0])
    wire(falloff.outputs[0], dimmer.inputs[1])
    wire(dimmer.outputs[0], power)


def paired_wash(node, wire, shader, lights):
    """Fold the coordinates at the entrance centre for the two wall lamps."""
    pos = node('NewGeometry', '数学学院门廊', -2440, -2420)
    last = pos.outputs['Position']
    for i, (op, title, value) in enumerate(
        [
            ('SUBTRACT', '门廊原点', lights['center']),
            ('ABSOLUTE', '两侧对称', None),
            ('SUBTRACT', '壁灯中心', (lights['offset'], 0, 0)),
            ('MULTIPLY', '壁灯光斑', lights['scale']),
            ('LENGTH', '壁灯距离', None),
        ]
    ):
        step = node('VectorMath', title, -2230 + 210 * i, -2420)
        step.operation = op
        wire(last, step.inputs[0])
        if value is not None:
            step.inputs[1].default_value = value
        last = step.outputs['Value' if op == 'LENGTH' else 'Vector']
    fade = node('MapRange', '壁灯衰减', -1180, -2420)
    fade.interpolation_type = 'SMOOTHSTEP'
    wire(last, fade.inputs[0])
    for i, val in enumerate((0, lights['radius'], 1, lights['indirect']), start=1):
        fade.inputs[i].default_value = val
    power = shader.inputs['Emission Strength']
    dimmer = node('Math', '门廊受光', -970, -2420)
    dimmer.operation = 'MULTIPLY'
    wire(power.links[0].from_socket, dimmer.inputs[0])
    wire(fade.outputs[0], dimmer.inputs[1])
    wire(dimmer.outputs[0], power)


def auditorium_wash(node, wire, shader):
    """Falloff at the six columns and the two low uplights on the landing."""
    geo = node('NewGeometry', '大礼堂南廊位置', -2480, -2440)
    centre = node('VectorMath', '檐下中心', -2280, -2440)
    centre.operation = 'SUBTRACT'
    wire(geo.outputs['Position'], centre.inputs[0])
    centre.inputs[1].default_value = (-380.5105, -666.58, 7.58)
    mirror = node('VectorMath', '对称布灯', -2080, -2830)
    mirror.operation = 'ABSOLUTE'
    wire(centre.outputs[0], mirror.inputs[0])
    side = node('VectorMath', '两侧落地灯', -1880, -2830)
    side.operation = 'SUBTRACT'
    wire(mirror.outputs[0], side.inputs[0])
    side.inputs[1].default_value = (8.115, 0, 0)

    def pool(source, y, dimensions, edge, factor):
        scale = node('VectorMath', '光照范围', -1660, y)
        scale.operation = 'DIVIDE'
        scale.inputs[1].default_value = dimensions
        wire(source.outputs[0], scale.inputs[0])
        dist = node('VectorMath', '距离平方', -1430, y)
        dist.operation = 'DOT_PRODUCT'
        for i in (0, 1):
            wire(scale.outputs[0], dist.inputs[i])
        fade = node('MapRange', '柱廊衰减', -1210, y)
        fade.interpolation_type = 'SMOOTHSTEP'
        wire(dist.outputs['Value'], fade.inputs[0])
        for i, val in enumerate((edge, 1, factor, 0), start=1):
            fade.inputs[i].default_value = val
        return fade.outputs[0]

    total = node('Math', '廊灯与落地灯', -970, -2440)
    total.operation = 'ADD'
    wire(pool(centre, -2440, (16.35, 7.06, 12.65), 0.03, 0.72), total.inputs[0])
    wire(pool(side, -2830, (2.66, 3.12, 8.43), 0.01, 0.65), total.inputs[1])
    power = shader.inputs['Emission Strength']
    dimmer = node('Math', '门廊间接光', -714, -2440)
    dimmer.operation = 'MULTIPLY'
    wire(power.links[0].from_socket, dimmer.inputs[0])
    wire(total.outputs[0], dimmer.inputs[1])
    wire(dimmer.outputs[0], power)


def pier_wash(node, wire, shader):
    """Localised illumination at the four gate piers and central fascia."""
    place = node('NewGeometry', '南门灯位', -2720, -2380)
    split = node('SeparateXYZ', '南门坐标', -2490, -2380)
    wire(place.outputs['Position'], split.inputs[0])

    def math(name, op, a, b, x, y):
        out = node('Math', name, -2240 + x * 228, -2160 - 254 * y)
        out.operation = op
        for index, value in enumerate([a, b]):
            if isinstance(value, (float, int)):
                out.inputs[index].default_value = value
            else:
                wire(value, out.inputs[index])
        return out.outputs[0]

    dx = math('南门中轴', 'ADD', split.outputs['X'], 373.291, 0, 0)
    h = math('南门标高', 'ADD', split.outputs['Z'], 2.64, 0, 2)
    x = math('距中轴', 'ABSOLUTE', dx, 0, 1, 0)
    inner = math('内柱', 'SUBTRACT', x, 10.52, 2, 0)
    outer = math('外柱', 'SUBTRACT', x, 20.21, 2, 1)
    a = math('内柱附近', 'MULTIPLY', inner, inner, 3, 0)
    b = math('外柱附近', 'MULTIPLY', outer, outer, 3, 1)
    d = math('最近上照灯', 'MINIMUM', a, b, 4, 0)
    width = math('光束扩散', 'MULTIPLY_ADD', h, 0.17, 3, 2)
    width.node.inputs[2].default_value = 0.68
    v = math('灯柱范围', 'DIVIDE', d, width, 5, 0)
    hh = math('高度平方', 'MULTIPLY', h, h, 4, 2)
    k = math('纵向衰减', 'MULTIPLY_ADD', hh, 0.044, 5, 2)
    k.node.inputs[2].default_value = 1
    fade = math('纵横衰减', 'ADD', k, v, 6, 0)
    up = math('石材受光', 'DIVIDE', 1.44, fade, 7, 0)
    sign = math('横匾亮度', 'GREATER_THAN', h, 7.6, 6, 2)
    glow = math('横匾和暗部', 'MULTIPLY_ADD', sign, 0.19, 7, 2)
    glow.node.inputs[2].default_value = 0.105
    tint = math('门柱暖光', 'ADD', up, glow, 8, 0)
    emission = shader.inputs['Emission Strength']
    gain = math('入夜泛光', 'MULTIPLY', tint, emission.links[0].from_socket, 10, 0)
    wire(gain, emission)


def laboratory_wash(node, wire, shader):
    """Soft light near the two gallery entrances, limited to the lower walls."""
    geo = node('NewGeometry', '穿堂位置', -2370, -2470)
    p = geo.outputs['Position']
    for i, (title, op, offset) in enumerate(
        [
            ('门灯轴线', 'SUBTRACT', (-377.64571, -907.61422, 7.78)),
            ('两侧门框', 'ABSOLUTE', None),
            ('穿堂半宽', 'SUBTRACT', (12.85, 0, 0)),
            ('墙面栏带', 'DIVIDE', (4.3, 23.6, 10.7)),
        ]
    ):
        vec = node('VectorMath', title, -2160 + i * 204, -2440)
        vec.operation = op
        wire(p, vec.inputs[0])
        if offset is not None:
            vec.inputs[1].default_value = offset
        p = vec.outputs['Vector']
    norm = node('VectorMath', '局部距离平方', -1330, -2440)
    norm.operation = 'DOT_PRODUCT'
    for i in (0, 1):
        wire(p, norm.inputs[i])
    light = node('Math', '门灯投影', -1090, -2440)
    light.operation = 'SUBTRACT'
    light.use_clamp = True
    light.inputs[0].default_value = 1
    wire(norm.outputs['Value'], light.inputs[1])
    emission = shader.inputs['Emission Strength']
    power = emission.links[0].from_socket
    for k in range(2):
        gain = node('Math', ('门灯渐变', '穿堂受光')[k], -856 + 224 * k, -2440)
        gain.operation = 'MULTIPLY'
        wire(power, gain.inputs[0])
        wire(light.outputs[0], gain.inputs[1])
        power = gain.outputs[0]
    wire(power, emission)
