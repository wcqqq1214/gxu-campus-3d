"""Direction-fitted construction joints for editable Cycles materials.

Object attributes store the same longitudinal roof axes as palette.ts.
Dedicated nodes only. Existing diffuse maps, object origins and export UVs
are unaffected, including when syncing a building rotated in the campus.
"""

GATE_STONE = {'gateStone', 'gateTrim', 'gateRecess'}


def project_planes(node, link, pos, split, *, paving=False):
    """Select the horizontal course and the second axis on a wall or tread."""
    xy = node('SeparateXYZ', '墙面坐标', -1960, -846)
    link(pos, xy.inputs[0])

    def project(label, x, y, condition, fst, snd):
        n = node('MixRGB', label, x, y)
        link(condition, n.inputs[0])
        link(fst, n.inputs[1])
        link(snd, n.inputs[2])
        return n.outputs[0]

    # Match paving-finish.ts. On a slight crossfall, X can exceed Y even
    # though the surface is a tread. Using Y twice collapses tiles to strips.
    wall = node('Math', '立面与踏面', -2170, -1880)
    wall.operation = 'LESS_THAN'
    link(split.outputs['Z'], wall.inputs[0])
    if paving:
        wall.inputs[1].default_value = 0.5
    else:
        # Wall courses use the dominant normal, as in architecture-finish.ts.
        horizontal = node('Math', '水平法向主分量', -2370, -1910)
        horizontal.operation = 'MAXIMUM'
        link(split.outputs['X'], horizontal.inputs[0])
        link(split.outputs['Y'], horizontal.inputs[1])
        link(horizontal.outputs[0], wall.inputs[1])
    vertical = node('Math', '投影主轴', -2170, -1650)
    vertical.operation = 'GREATER_THAN'
    link(split.outputs['X'], vertical.inputs[0])
    link(split.outputs['Y'], vertical.inputs[1])
    side = node('Math', '侧立面', -1940, -1710)
    side.operation = 'MULTIPLY'
    link(wall.outputs[0], side.inputs[0])
    link(vertical.outputs[0], side.inputs[1])
    a = project(
        '顺表面水平方向',
        -1740,
        -880,
        side.outputs[0],
        xy.outputs['X'],
        xy.outputs['Y'],
    )
    b = project(
        '垂直与压顶',
        -1740,
        -1130,
        wall.outputs[0],
        xy.outputs['Y'],
        xy.outputs['Z'],
    )
    return a, b


def joints(
    node, link, multiply, shader, roof, tile=None, *, stagger=False, contrast=0.14
):
    def vector(label, op, x, y, a, b=None):
        n = node('VectorMath', label, x, y)
        n.operation = op
        for i, value in enumerate([a, b]):
            if value is None:
                continue
            if isinstance(value, tuple):
                n.inputs[i].default_value = value
            else:
                link(value, n.inputs[i])
        return n.outputs['Value' if op == 'DOT_PRODUCT' else 'Vector']

    geo = node('NewGeometry', '铺设位置', -2400, -1230)
    pos = geo.outputs['Position']
    normal = vector('朝向分量', 'ABSOLUTE', -2180, -1480, geo.outputs['Normal'])
    split = node('SeparateXYZ', '立面方位', -1970, -1460)
    link(normal, split.inputs[0])
    if roof:
        axis = node('Attribute', '建筑长边', -2400, -650)
        axis.attribute_type = 'OBJECT'
        axis.attribute_name = 'GXU_Axis'
        u = vector('顺长边', 'ADD', -2160, -642, axis.outputs['Vector'], (1, 0, 0))
        v = vector('顺短边', 'CROSS_PRODUCT', -1950, -660, (0, 0, 1), u)
        a = vector('纵向米数', 'DOT_PRODUCT', -1742, -635, pos, u)
        b = vector('横向米数', 'DOT_PRODUCT', -1742, -901, pos, v)
    else:
        a, b = project_planes(node, link, pos, split)
    uv = node('CombineXYZ', '分缝坐标', -1500, -770)
    link(a, uv.inputs['X'])
    link(b, uv.inputs['Y'])
    mat = node(
        'TexBrick',
        '防水层分格' if roof else '外墙砖缝' if tile else '石材横缝',
        -1280,
        -640,
    )
    mat.offset = 0.5 if stagger else 0
    if stagger:
        mat.offset_frequency = 2
    params = {
        'Color1': (0.736, 0.765, 0.805, 1) if roof else (0.924, 0.924, 0.924, 1),
        'Color2': (0.973, 0.987, 1.04, 1) if roof else (1.019, 1.019, 1.019, 1),
        'Mortar': (0.464, 0.483, 0.517, 1) if roof else (0.745, 0.745, 0.745, 1),
        'Scale': 1,
        'Mortar Size': 0.017 if roof else 0.012,
        'Mortar Smooth': 0.34,
        'Brick Width': 3.2 if roof else 1.55,
        'Row Height': 5.6 if roof else 0.792,
    }
    if tile:
        params.update(
            {
                'Color1': (1 - contrast / 2,) * 3 + (1,),
                'Color2': (1 + contrast / 2,) * 3 + (1,),
                'Mortar': (0.62, 0.93, 1.23, 1) if stagger else (0.86, 1.10, 1.18, 1),
                'Mortar Size': 0.0029,
                'Brick Width': tile[0],
                'Row Height': tile[1],
            }
        )
    for key, value in params.items():
        mat.inputs[key].default_value = value
    link(uv.outputs[0], mat.inputs['Vector'])
    grain = node('TexNoise', '细骨料与风化', -1260, -1190)
    grain.inputs['Scale'].default_value = 0.33 if roof else 23
    grain.inputs['Detail'].default_value = 4
    link(uv.outputs[0], grain.inputs['Vector'])
    mix = node('MixRGB', '表面细节', -943, -693)
    mix.blend_type = 'OVERLAY'
    mix.inputs[0].default_value = 0.29 if roof else 0.16
    link(mat.outputs['Color'], mix.inputs[1])
    link(grain.outputs['Fac'], mix.inputs[2])
    factor = mix.outputs[0]
    if roof:
        plane = node('MixRGB', '限屋面', -680, -647)
        plane.inputs[1].default_value = (1, 1, 1, 1)
        link(split.outputs['Z'], plane.inputs[0])
        link(factor, plane.inputs[2])
        factor = plane.outputs[0]
    multiply(factor, -410)
    bump = node('Bump', '接缝深度', 170, -1530)
    bump.inputs['Strength'].default_value = 0.35
    bump.inputs['Distance'].default_value = 0.007 if roof else 0.004
    bump.invert = True
    link(mat.outputs['Fac'], bump.inputs['Height'])
    if shader.inputs['Normal'].is_linked:
        link(shader.inputs['Normal'].links[0].from_socket, bump.inputs['Normal'])
    link(bump.outputs['Normal'], shader.inputs['Normal'])


def render_stucco(node, link, multiply, shader):
    pos = node('NewGeometry', '抹灰坐标', -2120, -2080)
    for j, (scale, strength) in enumerate(((0.46, 0.22), (31, 0.15))):
        y = -2030 - j * 540
        grain = node('TexNoise', '外墙风化' if not j else '细砂', -1850, y)
        link(pos.outputs['Position'], grain.inputs['Vector'])
        grain.inputs['Scale'].default_value = scale
        grain.inputs['Detail'].default_value = 3.0
        factor = node('Math', '细砂强度' if j else '粗纹强度', -1540, y)
        factor.operation = 'MULTIPLY_ADD'
        link(grain.outputs['Fac'], factor.inputs[0])
        factor.inputs[1].default_value = strength
        factor.inputs[2].default_value = 1 - strength / 2
        multiply(factor.outputs[0], -280 + j * 216)
    bump = node('Bump', '砂面', 130, -2340)
    bump.inputs['Strength'].default_value = 0.24
    bump.inputs['Distance'].default_value = 0.003
    link(grain.outputs['Fac'], bump.inputs['Height'])
    if shader.inputs['Normal'].is_linked:
        link(shader.inputs['Normal'].links[0].from_socket, bump.inputs['Normal'])
    link(bump.outputs['Normal'], shader.inputs['Normal'])
