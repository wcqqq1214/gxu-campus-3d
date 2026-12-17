"""Analogs of the viewer's procedural environment, rooms and sports finishes.

Only the dedicated Cycles branch consumes the generated corner coordinates.
The model's meter UVs, exported materials, underlying geometry and topology
are kept intact. Coordinates are recomputed on re-sync, including edited glass.
"""

import base64
import re

import bpy
import numpy as np
from mathutils import Color

COORDS = 'GXU_Pane'
LETTERS = 'GXU_HallLetters'
WORLD_PREFIX = 'GXU · 天空 · '


def is_window(name, look):
    key = re.sub(r'\.\d+$', '', name)
    return (
        key.lower().endswith('glass') and key not in look['nonWindows']
    ) or key in look['additionalWindows']


def array(items, key, dims=1, dtype=np.int32):
    data = np.empty(len(items) * dims, dtype=dtype)
    items.foreach_get(key, data)
    return data.reshape(-1, dims) if dims > 1 else data


def pane_coordinates(scene, look):
    # Geometry functions use local (east, north, up) and store actual building
    # coordinates in mesh space. Handle triangular and quadrilateral sashes.
    seen = set()
    total = 0
    count = 0
    for ob in scene.objects:
        if ob.type != 'MESH' or ob.data in seen or ob.data.library:
            continue
        mesh = ob.data
        seen.add(mesh)
        slots = [
            i for i, m in enumerate(mesh.materials) if m and is_window(m.name, look)
        ]
        if not slots:
            continue
        glass = np.isin(array(mesh.polygons, 'material_index'), slots)
        if not glass.any():
            continue
        p = array(mesh.vertices, 'co', 3, np.float32)
        if ob.get('landmark') == 'huixue':
            # The inscription shares white trim with the steps and parapet.
            local = np.abs(p - (-178.123, -510.725, 18.6))
            letters = (local < (0.1, 4, 1)).all(axis=1)
            marker = mesh.attributes.get(LETTERS) or mesh.attributes.new(
                LETTERS, 'FLOAT', 'POINT'
            )
            marker.data.foreach_set('value', letters.astype(np.float32))
        vertices = array(mesh.loops, 'vertex_index')
        sizes = array(mesh.polygons, 'loop_total')
        start = array(mesh.polygons, 'loop_start')
        coords = np.zeros((len(mesh.loops), 3), dtype=np.float32)
        for size in (3, 4):
            sel = start[glass & (sizes == size)]
            if not len(sel):
                continue
            loops = sel[:, None] + np.arange(size)
            points = p[vertices[loops]]
            lo = points.min(axis=1)
            hi = points.max(axis=1)
            widths = hi - lo
            w = np.hypot(widths[:, 0], widths[:, 1])
            h = widths[:, 2]
            axis = (widths[:, 1] > widths[:, 0]).astype(np.int32)
            idx = np.arange(len(lo))
            # Use -north for sheets whose dominant horizontal axis is Z in Three.
            sign = 1 - 2 * axis
            x = points[idx, :, axis] * sign[:, None]
            y = points[:, :, 2]

            def edges(v):
                return (
                    np.minimum(v - v.min(axis=1)[:, None], v.max(axis=1)[:, None] - v)
                    < 0.04
                ).all(axis=1)

            keep = (
                (w >= 0.38) & (w <= 43) & (h >= 0.68) & (h <= 7.5) & edges(x) & edges(y)
            )
            seed = (
                (np.rint((lo[:, 0] + hi[:, 0]) * 5).astype(np.int64) * 73856093)
                ^ (np.rint(-(lo[:, 1] + hi[:, 1]) * 5).astype(np.int64) * 19349663)
                ^ (np.rint(lo[:, 2] * 10).astype(np.int64) * 83492791)
            )
            q = loops[keep]
            cells = np.maximum(1, np.floor(w[keep] / 1.12 + 0.45))
            coords[q, 0] = (x[keep] > x[keep].mean(axis=1)[:, None]) * cells[:, None]
            coords[q, 1] = y[keep] > y[keep].mean(axis=1)[:, None]
            coords[q, 2] = 1 + (((seed[keep] >> 8) & 63) / 64)[:, None]
            if ob.get('landmark') == 'huixue':
                # A single foyer behind seven transoms. The front and back
                # already have modelled bronze fretwork, no classroom blinds.
                transom = (
                    keep
                    & (abs(w - 2.305) < 0.035)
                    & (abs(h - 4.88) < 0.035)
                    & (abs((lo[:, 0] + hi[:, 0]) * 0.5 + 182.848) < 0.16)
                )
                # Room seeds normally fall in [1, 2). Mark the foyer for
                # dimmed lighting while using the same warm seed throughout.
                coords[loops[transom]] = (0.5, 0.52, 2.012)
            elif ob.get('featureId') == 'relation/12875606':
                # Physical transoms and split doors. Keep the glass tower
                # much dimmer than the paired entrance lights.
                cx, cn, cy = ((lo + hi) * 0.5).T
                east = (cx > -492) & (cx < -476.43) & (cn < -833.86) & (cn > -838.49)
                wall = (
                    east
                    & (cy > 8.78)
                    & (cy < 33.49)
                    & ((abs(cn + 838.28) < 0.072) | (abs(cx + 476.67) < 0.077))
                )
                door = (
                    east
                    & (cy > 1.252)
                    & (cy < 3.88)
                    & (abs(cn + 838.287) < 0.098)
                    & ((abs(cx + 486.82) < 1.66) | (abs(cx + 479.18) < 1.66))
                )
                coords[loops[wall]] = (0.5, 0.52, 2.081)
                coords[loops[door]] = (0.5, 0.52, 2.012)
            elif ob.get('featureId') == 'way/759165563':
                # The west entrance runs obliquely across the world axes.
                cx, cn, cy = ((lo + hi) * 0.5).T
                dx, dn = cx - 355.91149, cn + 131.12173
                doors = (
                    (abs(0.973465 * dx + 0.228837 * dn + 0.08) < 0.11)
                    & (abs(0.228837 * dx - 0.973465 * dn) < 4.67)
                    & (cy > 3.21)
                    & (cy < 5.9)
                )
                coords[loops[doors]] = (0.5, 0.52, 2.012)
            elif ob.get('featureId') == 'way/671978892':
                # Double doors behind the fluted columns share one lobby.
                # The fanlights and hardware are already three-dimensional.
                cx, cn, cy = ((lo + hi) * 0.5).T
                doors = (
                    keep
                    & (abs(cx + 380.5105) < 6.7)
                    & (abs(cn + 665.03355) < 0.06)
                    & (cy < 5.35)
                )
                coords[loops[doors]] = (0.5, 0.52, 2.012)
            elif ob.get('featureId') == 'way/759079683':
                # The four south doors belong to one illuminated room. The
                # slender frames and handles are separate modelled fittings.
                door = (
                    keep
                    & (abs(w - 2.07) < 0.035)
                    & (abs(h - 2.44) < 0.035)
                    & (abs((lo[:, 1] + hi[:, 1]) * 0.5 + 1025.23) < 0.097)
                    & (abs((lo[:, 2] + hi[:, 2]) * 0.5 - 3.5232) < 0.1)
                )
                coords[loops[door]] = (0.5, 0.52, 2.012)
            elif (
                ob.get('featureId') == 'way/759096561'
                or ob.get('GXU_Fitment') == 'college/electric/glass'
            ):
                # Reuse the same lobby seed on each central pane and its
                # original two side lights. The west doors sit on two steps.
                cx, cn, cy = ((lo + hi) * 0.5).T
                entrance = (
                    keep
                    & (cn < -824.64)
                    & (cn > -824.90)
                    & (
                        ((abs(cx + 361.4) < 3.17) & (abs(cy - 3.48) < 0.075))
                        | ((abs(cx + 314.35) < 3.17) & (abs(cy - 3.19) < 0.075))
                    )
                )
                coords[loops[entrance]] = (0.5, 0.52, 2.012)
            elif ob.get('featureId') == 'way/1502723420':
                cx, cn, cy = ((lo + hi) * 0.5).T
                doors = (
                    keep
                    & (abs(cx - 159.70631) < 2.54)
                    & (abs(cy - 1.705) < 0.096)
                    & (abs(cn - 523.984) < 0.08)
                )
                coords[loops[doors]] = (0.5, 0.52, 2.012)
            elif ob.get('featureId') == 'relation/11970573':
                # Bronze-framed doors and fanlights at Humanities and Law.
                cx, cn, cy = ((lo + hi) * 0.5).T
                entrance = (
                    ((abs(cy - 4.45) < 0.065) | (abs(cy - 5.78) < 0.062))
                    & (abs(w - 1.1125) < 0.035)
                    & (
                        ((abs(cx + 61.171) < 2.19) & (abs(cn + 804.366) < 0.075))
                        | ((abs(cx + 100.565) < 2.19) & (abs(cn + 805.317) < 0.075))
                    )
                )
                coords[loops[entrance]] = (0.5, 0.52, 2.012)
            elif ob.get('featureId') == 'way/759080588':
                cx, cn, cy = ((lo + hi) * 0.5).T
                doors = (
                    keep
                    & (abs(cx + 572.15) < 0.107)
                    & (abs(cy - 1.63) < 0.054)
                    & (abs(cn + 1105) < 3.731)
                )
                coords[loops[doors]] = (0.5, 0.52, 2.012)
            elif ob.get('featureId') == 'way/759079685':
                # Six lights and six transoms per bay. The entire bay is
                # either dimly lit or dark, with physical frames and bars.
                centre = (lo + hi) * 0.5
                shop = (
                    (abs(centre[:, 1] + 1043.7075) < 0.0725)
                    & (centre[:, 0] > -257.15)
                    & (centre[:, 0] < -215.46)
                    & (centre[:, 2] > 2.64)
                    & (centre[:, 2] < 7.53)
                )
                bay = np.floor((centre[:, 0] + 257.3274) / (42.04 / 9)) + 9 * (
                    centre[:, 2] > 5.11
                )
                coords[loops[shop]] = (0.5, 0.52, 2.081)
                coords[loops[shop & ((bay % 5) < 2)]] = (0.5, 0.52, 2.012)
            total += len(q)
        attr = mesh.attributes.get(COORDS) or mesh.attributes.new(
            COORDS, 'FLOAT_VECTOR', 'CORNER'
        )
        if attr.domain != 'CORNER' or attr.data_type != 'FLOAT_VECTOR':
            raise RuntimeError(f'Incompatible attribute on {mesh.name}')
        attr.data.foreach_set('vector', coords.ravel())
        count += 1
    print('Cycles glazing:', total, 'rectangles/triangles on', count, 'meshes')


def window_finish(node, link, base, shader, *, scale=1, study=False):
    # Reflectance changes with the angle of the real geometry and sky. Supply
    # the same per-room blind height and frame spacing as the WebGL finish.
    def math(name, op, a, b=0, x=0, y=0):
        n = node('Math', name, -2500 + x * 207, -640 - y * 223)
        n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                link(v, n.inputs[i])
        return n.outputs[0]

    source = node('Attribute', '窗格米制坐标', -2980, -1000)
    source.attribute_name = COORDS
    split = node('SeparateXYZ', '分格与房间种子', -2750, -1000)
    link(source.outputs['Vector'], split.inputs[0])
    u, v, room = split.outputs[:3]
    module = math('窗扇', 'FRACT', u, x=0, y=0)
    outer = math('竖梃中心', 'SUBTRACT', module, 0.5, x=1, y=0)
    ab = math('左右对称', 'ABSOLUTE', outer, x=2, y=0)
    bar = math('竖向铝框', 'GREATER_THAN', ab, 0.475, x=3, y=0)
    transom = math('上亮', 'SUBTRACT', v, 0.745, x=0, y=1)
    dt = math('细横框', 'ABSOLUTE', transom, x=1, y=1)
    cross = math('水平分格', 'LESS_THAN', dt, 0.012, x=2, y=1)
    frame = math('窗框', 'MAXIMUM', bar, cross, x=4, y=1)
    contrast = math('铝合金', 'MULTIPLY', frame, 0.43, x=5, y=1)
    pair = math('每间两扇', 'MULTIPLY', u, 0.5, x=-3, y=3)
    number = math('房间序号', 'FLOOR', pair, x=-2, y=3)
    offset = math('室内变化', 'MULTIPLY', number, 0.618034, x=-1, y=3)
    row = math('房间与窗格', 'ADD', room, offset, x=0, y=3)
    seed = math('窗帘种子', 'FRACT', row, x=0, y=2)
    a = math('卷帘高度', 'MULTIPLY', seed, 19.271, x=1, y=2)
    b = math('帘高起伏', 'FRACT', a, x=2, y=2)
    c = math('行程', 'MULTIPLY', b, 0.65, x=3, y=2)
    d = math('下沿', 'SUBTRACT', 0.85, c, x=4, y=2)
    drawn = math('使用窗帘', 'GREATER_THAN', seed, 0.745, x=3, y=3)
    shade = math('窗帘区域', 'GREATER_THAN', v, d, x=5, y=2)
    blind = math('室内遮阳', 'MULTIPLY', drawn, shade, x=6, y=2)
    weight = math('帘布颜色', 'MULTIPLY', blind, 0.64, x=7, y=2)
    refl = math('渐变', 'MULTIPLY_ADD', v, 0.31, x=3, y=4)
    refl.node.inputs[2].default_value = 0.56
    depth = math('窗洞暗部', 'SUBTRACT', refl, contrast, x=6, y=1)
    glass = node('MixRGB', '帘后光线', -840, -780)
    if base.is_linked:
        link(base.links[0].from_socket, glass.inputs[1])
    else:
        glass.inputs[1].default_value = base.default_value
    glass.inputs[2].default_value = (0.365, 0.339, 0.286, 1.0)
    link(weight, glass.inputs[0])
    dark = node('MixRGB', '玻璃明暗', -590, -820)
    dark.blend_type = 'MULTIPLY'
    dark.inputs[0].default_value = 1
    link(glass.outputs[0], dark.inputs[1])
    link(depth, dark.inputs[2])
    valid = math('有矩形窗', 'GREATER_THAN', room, 0.5, x=8, y=4)
    out = node('MixRGB', '仅修饰矩形窗', -320, -640)
    if base.is_linked:
        link(base.links[0].from_socket, out.inputs[1])
    else:
        out.inputs[1].default_value = base.default_value
    link(valid, out.inputs[0])
    link(dark.outputs[0], out.inputs[2])
    link(out.outputs[0], base)
    from campus_presets import night_switch

    # In a long ribbon of glass, a two-sash room is the lighting unit.
    a = math('室内灯分布', 'MULTIPLY', seed, 13.01, x=0, y=6)
    b = math('室内色温', 'FRACT', a, x=1, y=6)
    tint = node('MixRGB', '教室和宿舍的灯光', -370, -1770)
    tint.inputs[1].default_value = (1.15, 0.62, 0.30, 1)
    tint.inputs[2].default_value = (0.78, 0.83, 0.82, 1)
    link(b, tint.inputs[0])
    link(tint.outputs[0], shader.inputs['Emission Color'])
    a = math('室内使用', 'MULTIPLY', seed, 8.17, x=0, y=7)
    b = math('作息', 'FRACT', a, x=1, y=7)
    lit = math('亮灯教室', 'LESS_THAN', b, 0.47, x=2, y=7)
    day = math('窗框遮光', 'SUBTRACT', 1, frame, x=3, y=6)
    cloth = math('帘布衰减', 'MULTIPLY', blind, 0.54, x=3, y=7)
    glow = math('亮度', 'SUBTRACT', 1.3, cloth, x=4, y=7)
    unblocked = math('可见室内', 'MULTIPLY', day, valid, x=5, y=6)
    area = math('照明区域', 'MULTIPLY', lit, unblocked, x=6, y=6)
    energy = math('室内照度', 'MULTIPLY', glow, area, x=7, y=6)
    hall = math('连续门厅', 'GREATER_THAN', room, 2, x=5, y=8)
    loss = math('门厅遮光', 'MULTIPLY', hall, 0.78, x=6, y=8)
    gain = math('门厅亮度', 'SUBTRACT', 1, loss, x=7, y=8)
    energy = math('门厅与教室', 'MULTIPLY', gain, energy, x=8, y=6)
    if scale != 1:
        energy = math('玻璃透光衰减', 'MULTIPLY', energy, scale, x=9, y=7)
    active = night_switch(node, -880, -2290)
    light = math('窗灯', 'MULTIPLY', energy, active, x=10, y=6)
    link(light, shader.inputs['Emission Strength'])
    if study:
        from reading_rooms import lights

        lights(node, link, shader, active, frame, valid)


def field_finish(node, link, base, shader, name, look):
    geo = node('NewGeometry', '球场位置', -1480, -800)
    west = look['fieldPalette']['sports-west-track']
    east = look['fieldPalette']['sports-east-track']
    north = look['fieldPalette']['north-campus-sports']
    if name in west:
        # Materials are shared with auxiliary tracks and hall trims. An
        # object-level switch only affects the two full athletics grounds.
        attr = node('Attribute', '东西区场地', -1490, -470)
        attr.attribute_type = 'OBJECT'
        attr.attribute_name = 'GXU_Field'
        select = node('Math', '东校园', -1270, -475)
        select.operation = 'GREATER_THAN'
        select.inputs[1].default_value = 1.5
        link(attr.outputs['Fac'], select.inputs[0])
        rgb = node('MixRGB', '航拍草皮与胶面', -1040, -475)
        link(select.outputs[0], rgb.inputs[0])
        for i, table in enumerate([west, east], 1):
            rgb.inputs[i].default_value = (
                *Color(
                    tuple(v / 255 for v in bytes.fromhex(table[name][1:]))
                ).from_srgb_to_scene_linear(),
                1,
            )
        only = node('MixRGB', '田径场表层', -794, -475)
        enabled = node('Math', '仅两个田径场', -1040, -225)
        enabled.operation = 'GREATER_THAN'
        enabled.inputs[1].default_value = 0.5
        link(attr.outputs['Fac'], enabled.inputs[0])
        link(enabled.outputs[0], only.inputs[0])
        only.inputs[1].default_value = base.default_value
        link(rgb.outputs[0], only.inputs[2])
        link(only.outputs[0], base)
    if name in north:
        field = node('Attribute', '北区运动场', -1490, -1330)
        field.attribute_type = 'OBJECT'
        field.attribute_name = 'GXU_Field'
        enabled = node('Math', '仅北区四道场地', -1240, -1330)
        enabled.operation = 'GREATER_THAN'
        enabled.inputs[1].default_value = 2.5
        link(field.outputs['Fac'], enabled.inputs[0])
        rgb = node('MixRGB', '北区深草与红跑道', -502, -535)
        link(enabled.outputs[0], rgb.inputs[0])
        if name == 'pitch':
            rgb.blend_type = 'MULTIPLY'
        if base.is_linked:
            link(base.links[0].from_socket, rgb.inputs[1])
        else:
            rgb.inputs[1].default_value = base.default_value
        rgb.inputs[2].default_value = (
            *Color(
                tuple(v / 255 for v in bytes.fromhex(north[name][1:]))
            ).from_srgb_to_scene_linear(),
            1,
        )
        link(rgb.outputs[0], base)
    patch = node('TexNoise', '运动地面肌理', -1070, -915)
    patch.inputs['Scale'].default_value = 14
    patch.inputs['Detail'].default_value = 3
    link(geo.outputs['Position'], patch.inputs['Vector'])
    bump = node('Bump', '橡胶颗粒或人造草丝', -285, -980)
    bump.inputs['Strength'].default_value = 0.23
    bump.inputs['Distance'].default_value = 0.009
    link(patch.outputs['Fac'], bump.inputs['Height'])
    link(bump.outputs['Normal'], shader.inputs['Normal'])


def procedural_sky(scene, skies):
    """The same wrapped panorama as the viewer, only for camera/glossy rays.
    Leave the original ambient strength independent of the camera exposure.
    """
    tree = scene.world.node_tree
    nodes = tree.nodes
    output = tree.get_output_node('ALL')
    ambient = nodes.get('Background')
    if not ambient or not output:
        raise ValueError('Missing original ambient sky')
    if output.inputs['Surface'].is_linked:
        prior = output.inputs['Surface'].links[0].from_node
        if prior != ambient and not prior.name.startswith(WORLD_PREFIX):
            print('Preserving custom world nodes')
            return
    for n in list(nodes):
        if n.name.startswith(WORLD_PREFIX):
            nodes.remove(n)

    def node(kind, label, x, y):
        n = nodes.new('ShaderNode' + kind)
        n.location = (x, y)
        n.name = WORLD_PREFIX + label
        n.label = label
        return n

    from campus_presets import PRESETS, SKY_NAMES, drive

    composite = None
    for i, key in enumerate(PRESETS):
        sky = skies[key]
        name = SKY_NAMES[key]
        w, h = sky['width'], sky['height']
        img = bpy.data.images.get(name) or bpy.data.images.new(
            name, width=w, height=h, alpha=False
        )
        if img.size[:] != (w, h):
            img.scale(w, h)
        img.colorspace_settings.name = 'sRGB'
        pixels = np.frombuffer(base64.b64decode(sky['pixels']), dtype=np.uint8).reshape(
            h, w, 4
        )
        img.pixels.foreach_set((pixels[::-1].astype(np.float32) / 255).ravel())
        img.update()
        img.pack()
        tx = node('TexEnvironment', name, -1910, 195 - 390 * i)
        tx.image = img
        tx.projection = 'EQUIRECTANGULAR'
        if composite is None:
            composite = tx.outputs[0]
        else:
            select = node('MixRGB', '切换 · ' + name[:2], -1630 + 243 * i, -168 * i)
            drive(
                scene,
                select.inputs[0],
                'default_value',
                [int(k == key) for k in PRESETS],
            )
            tree.links.new(composite, select.inputs[1])
            tree.links.new(tx.outputs[0], select.inputs[2])
            composite = select.outputs[0]
    back = node('Background', '南宁晴空', -533, -245)
    back.inputs[1].default_value = 1.32
    tree.links.new(composite, back.inputs[0])
    ray = node('LightPath', '光路', -805, 515)
    visible = node('Math', '可见天空与反射', -544, 461)
    visible.operation = 'MAXIMUM'
    tree.links.new(ray.outputs['Is Camera Ray'], visible.inputs[0])
    tree.links.new(ray.outputs['Is Glossy Ray'], visible.inputs[1])
    mix = node('MixShader', '天光与照明分离', 50, -5)
    tree.links.new(visible.outputs[0], mix.inputs[0])
    tree.links.new(ambient.outputs[0], mix.inputs[1])
    tree.links.new(back.outputs[0], mix.inputs[2])
    output.location = (310, 0)
    tree.links.new(mix.outputs[0], output.inputs['Surface'])


CANOPY_TILE = '乔木 · 程序叶簇'


def canopy_image(tile):
    size = tile['width']
    img = bpy.data.images.get(CANOPY_TILE) or bpy.data.images.new(
        CANOPY_TILE, size, size, alpha=False
    )
    if img.size[:] != (size, size):
        img.scale(size, size)
    img.colorspace_settings.name = 'Non-Color'
    pixels = np.frombuffer(base64.b64decode(tile['pixels']), dtype=np.uint8)
    img.pixels.foreach_set(pixels.astype(np.float32) / 255)
    img.update()
    img.pack()


def crown_alpha(node, link, shader, position, noise, *, hedge=False, leaf_color=None):
    """Show gaps mainly at the edges of nearby foliage, as in foliage.ts."""
    scale = node('VectorMath', '近景枝叶尺度', -2130, -1720)
    scale.operation = 'SCALE'
    scale.inputs['Scale'].default_value = 0.4454 if hedge else 0.17
    link(position, scale.inputs[0])
    tex = node('TexImage', '三向叶簇', -1890, -1720)
    tex.image = bpy.data.images[CANOPY_TILE]
    tex.projection = 'BOX'
    tex.projection_blend = 0.25
    link(scale.outputs[0], tex.inputs['Vector'])
    red = node('SeparateColor', '叶片剪影', -1570, -1690)
    link(tex.outputs['Color'], red.inputs[0])
    density = node('MixRGB', '轮廓间隙', -1310, -1640)
    density.inputs[0].default_value = 0.39
    link(red.outputs[0], density.inputs[1])
    link(noise, density.inputs[2])
    edge = node('LayerWeight', '叶缘朝向', -2090, -1110)
    rim = node('Math', '枝梢', -1800, -1120)
    rim.operation = 'MULTIPLY'
    link(edge.outputs['Facing'], rim.inputs[0])
    link(edge.outputs['Facing'], rim.inputs[1])
    weight = node('Math', '边缘疏密', -1550, -1130)
    weight.operation = 'MULTIPLY_ADD'
    link(rim.outputs[0], weight.inputs[0])
    weight.inputs[1].default_value = 0.35
    weight.inputs[2].default_value = 0.303 if hedge else 0.408
    distance = node('CameraData', '距离', -2130, -2080)
    fade = node('MapRange', '远景简化', -1830, -2140)
    fade.clamp = True
    fade.inputs[1].default_value = 48
    fade.inputs[2].default_value = 158
    fade.inputs[3].default_value = 1
    fade.inputs[4].default_value = 0
    link(distance.outputs['View Distance'], fade.inputs[0])
    threshold = node('Math', '叶隙阈值', -910, -1680)
    threshold.operation = 'MULTIPLY'
    coverage = fade.outputs[0]
    if leaf_color is not None:
        # Street templates also contain trunks, limewash and branch segments.
        rgb = node('SeparateColor', '叶片与枝干', -1790, -2520)
        link(leaf_color, rgb.inputs[0])
        red_gate = node('Math', '枝干色阶', -1540, -2500)
        red_gate.operation = 'MULTIPLY'
        link(rgb.outputs[0], red_gate.inputs[0])
        red_gate.inputs[1].default_value = 1.17
        green = node('Math', '叶片分区', -1320, -2500)
        green.operation = 'GREATER_THAN'
        link(rgb.outputs[1], green.inputs[0])
        link(red_gate.outputs[0], green.inputs[1])
        keep = node('Math', '保留枝干', -1100, -2300)
        keep.operation = 'MULTIPLY'
        link(green.outputs[0], keep.inputs[0])
        link(coverage, keep.inputs[1])
        coverage = keep.outputs[0]
    bump = node('Bump', '近景叶面', -550, -2090)
    bump.inputs['Distance'].default_value = 0.012 if hedge else 0.022
    link(coverage, bump.inputs['Strength'])
    link(red.outputs[0], bump.inputs['Height'])
    link(bump.outputs['Normal'], shader.inputs['Normal'])
    link(coverage, threshold.inputs[0])
    link(weight.outputs[0], threshold.inputs[1])
    alpha = node('Math', '保留叶片', -548, -1580)
    alpha.operation = 'GREATER_THAN'
    link(density.outputs[0], alpha.inputs[0])
    link(threshold.outputs[0], alpha.inputs[1])
    link(alpha.outputs[0], shader.inputs['Alpha'])
    return green.outputs[0] if leaf_color is not None else None


def leaf_tone(node, link, base, tone, mask=None):
    """Preserve luminance variation in the canopy. Leave painted trunks alone."""
    grey = node('RGBToBW', '叶色明度', -262, -1726)
    link(base, grey.inputs[0])
    neutral = node('MixRGB', '叶色饱和度', -65, -1605)
    neutral.inputs[0].default_value = tone['neutral']
    link(base, neutral.inputs[1])
    link(grey.outputs[0], neutral.inputs[2])
    value = node('VectorMath', '树叶亮度', 137, -1605)
    value.operation = 'SCALE'
    link(neutral.outputs[0], value.inputs[0])
    value.inputs['Scale'].default_value = tone['gain']
    if mask is None:
        return value.outputs[0]
    mix = node('MixRGB', '保留树皮原色', 343, -1605)
    link(mask, mix.inputs[0])
    link(base, mix.inputs[1])
    link(value.outputs[0], mix.inputs[2])
    return mix.outputs[0]
