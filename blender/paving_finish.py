"""Metric joints on red walks, laboratory granite and Huixue's concrete road.

These nodes belong to the separate Cycles output. Keep the original
aggregate image, UVs and the glTF material input intact.
"""

import math

import lawn_drive


def paving(node, wire, multiply, shader, name, course, axis):
    brick = name == 'yucaiSidewalkAggregate'
    hall = name == 'laboratory_granite'
    library = name.startswith(('library', 'rongjiang'))
    plaza = name == 'timePlazaGranite'
    granite = name == 'labCourtGranite' or plaza or hall or library
    if hall:
        # Cycles reflects the columns and displays from the actual scene.
        shader.inputs['Base Color'].default_value = (0.479975, 0.473337, 0.442125, 1)
        shader.inputs['Roughness'].default_value = 0.221
        shader.inputs['Specular IOR Level'].default_value = 0.52
    mapping = node('Mapping', '铺装方向', -1910, 1570)
    if brick:
        uv = node('TexCoord', '人行道坐标', -2150, 1570)
        wire(uv.outputs['UV'], mapping.inputs['Vector'])
        mapping.inputs['Scale'].default_value = (0.8, 0.8, 1)
    else:
        assert axis == dict(x=lawn_drive.CENTER, north=-512, slope=lawn_drive.SLOPE)
        axis = course.get('axis', axis)
        geo = node('NewGeometry', '道路坐标', -2400, 1570)
        shift = node('VectorMath', '车道轴线', -2160, 1570)
        shift.operation = 'SUBTRACT'
        wire(geo.outputs['Position'], shift.inputs[0])
        shift.inputs[1].default_value = (axis['x'], axis['north'], 0.0)
        position = shift.outputs['Vector']
        if library or plaza:
            # Rotate the position into library axes before unwrapping vertical
            # risers. Normals remain within 12 degrees of the dominant axis.
            local = node(
                'Mapping', '时光广场轴线' if plaza else '图书馆平面轴线', -2140, 1890
            )
            local.inputs['Rotation'].default_value = (0, 0, math.atan(axis['slope']))
            wire(position, local.inputs['Vector'])
            position = local.outputs[0]
        if hall or library or plaza:
            from masonry import project_planes

            absolute = node('VectorMath', '踏步朝向', -2460, -1340)
            absolute.operation = 'ABSOLUTE'
            wire(geo.outputs['Normal'], absolute.inputs[0])
            split = node('SeparateXYZ', '踢面分量', -2200, -1440)
            wire(absolute.outputs['Vector'], split.inputs[0])
            u, v = project_planes(node, wire, position, split, paving=True)
            coords = node('CombineXYZ', '踏面和踢面分缝', -1510, -870)
            wire(u, coords.inputs[0])
            wire(v, coords.inputs[1])
            position = coords.outputs[0]
        wire(position, mapping.inputs['Vector'])
        a = 0.0 if library or plaza else axis['slope']
        mapping.inputs['Rotation'].default_value = (0.0, 0.0, math.atan(a))
        mapping.inputs['Scale'].default_value = (
            math.hypot(1, a),
            math.hypot(1, a),
            0.0,
        )
    title = '北广场花岗石' if granite else ('红砖错缝' if brick else '混凝土分段')
    if hall:
        title = '穿堂磨光花岗石'
    if plaza:
        title = '时光广场拼花石板'
    if library:
        title = '图书馆石材分缝'
    tile = node('TexBrick', title, -1610, 1550)
    tile.offset = course['bond']
    tile.offset_frequency = 2
    for k, t in (
        ('Color1', (0.756, 0.864, 0.939, 1) if brick else (0.934, 0.936, 0.935, 1)),
        ('Color2', (0.978, 1.192, 1.228, 1) if brick else (1.044, 1.045, 1.044, 1)),
        ('Mortar', (0.437, 0.567, 0.604, 1) if brick else (0.451, 0.452, 0.454, 1)),
        ('Mortar Size', course['joint']),
        ('Mortar Smooth', 0.386),
        ('Scale', 1.0),
        ('Brick Width', course['size'][0]),
        ('Row Height', course['size'][1]),
    ):
        tile.inputs[k].default_value = t
    if granite:
        tile.inputs['Color1'].default_value = (0.864, 0.868, 0.859, 1)
        tile.inputs['Color2'].default_value = (1.112, 1.113, 1.106, 1)
    wire(mapping.outputs[0], tile.inputs[0])
    noise = node('TexNoise', '铺面砂粒', -1370, 1030)
    if name in {'libraryBroomFinish', 'rongjiangApron'}:
        direction = node('VectorMath', '拉毛方向', -1670, 986)
        direction.operation = 'MULTIPLY'
        direction.inputs[1].default_value = (12, 0.393, 1)
        wire(mapping.outputs[0], direction.inputs[0])
        wire(direction.outputs[0], noise.inputs['Vector'])
        noise.inputs['Scale'].default_value = 3.92
    else:
        wire(mapping.outputs[0], noise.inputs['Vector'])
        noise.inputs['Scale'].default_value = 54.0
    noise.inputs['Detail'].default_value = 3.0
    stain = node('MixRGB', '路面光泽变化', -971, 1415)
    stain.blend_type = 'OVERLAY'
    stain.inputs[0].default_value = 0.217
    wire(tile.outputs['Color'], stain.inputs[1])
    wire(noise.outputs[0], stain.inputs[2])
    multiply(stain.outputs[0], -516)
    bump = node('Bump', '压缝', -670, 973)
    bump.inputs['Distance'].default_value = 0.005 if brick or granite else 0.009
    bump.inputs['Strength'].default_value = 0.46
    wire(stain.outputs[0], bump.inputs['Height'])
    wire(bump.outputs[0], shader.inputs['Normal'])
