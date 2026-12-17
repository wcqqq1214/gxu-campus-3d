"""Editable Cycles counterparts to the web look. Run after modelling, before saving.

For an existing scene use blender -b --disable-autoexec blender/gxu-campus.blend
--python-exit-code 1 -P blender/campus_look.py -- /path/to/new-candidate.blend
Reopen and compare the candidate before replacing the original.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Color

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'GXU · '
LOTUS = '镜湖荷花 · 网页同源'
COLLECTION = '校园景观 · 可编辑细节'
HUIXUE_LAWN = ((1.28, 1.02, 0.78, 1), (1.94, 1.125, 0.61, 1))


def groups(seq, size):
    return [tuple(seq[i : i + size]) for i in range(0, len(seq), size)]


def add_lotus(scene, data):
    collection = bpy.data.collections.get(COLLECTION)
    if collection is None:
        collection = bpy.data.collections.new(COLLECTION)
        scene.collection.children.link(collection)
    # Three.js (east, up, south) to Blender (east, north, up).
    mesh = bpy.data.meshes.new(LOTUS)
    mesh.from_pydata(
        [(x, -z, y) for x, y, z in groups(data['position'], 3)],
        [],
        groups(data['index'], 3),
    )
    colors = mesh.color_attributes.new(
        name='荷花原色', type='FLOAT_COLOR', domain='POINT'
    )
    colors.data.foreach_set(
        'color', [v for c in groups(data['color'], 3) for v in (*c, 1)]
    )
    uv = mesh.uv_layers.new(name='叶脉')
    uv.data.foreach_set(
        'uv', [v for i in data['index'] for v in data['uv'][2 * i : 2 * i + 2]]
    )
    mesh.polygons.foreach_set('use_smooth', [True] * len(mesh.polygons))
    mesh.update()
    material = bpy.data.materials.get(LOTUS)
    if not material:
        material = bpy.data.materials.new(LOTUS)
        material.use_nodes = True
        tree = material.node_tree
        attr = tree.nodes.new('ShaderNodeVertexColor')
        attr.layer_name = '荷花原色'
        attr.location = (-560, 200)
        bsdf = tree.nodes.get('Principled BSDF')
        bsdf.inputs['Roughness'].default_value = 0.68
        tree.links.new(attr.outputs['Color'], bsdf.inputs['Base Color'])
    mesh.materials.append(material)
    obj = collection.objects.get(LOTUS)
    if obj is None:
        obj = bpy.data.objects.new(LOTUS, mesh)
        collection.objects.link(obj)
    else:
        old = obj.data
        obj.data = mesh
        if old.users == 0:
            bpy.data.meshes.remove(old)
    mesh.name = LOTUS
    obj['source'] = 'lib/campus/lotus.ts · 景观示意'


def render_material(mat, look):
    from campus_daylight import (
        LETTERS,
        crown_alpha,
        field_finish,
        is_window,
        leaf_tone,
        window_finish,
    )
    from campus_presets import (
        AUDITORIUM_FINISHES,
        LOCAL_WASH,
        NIGHT_MATERIALS,
        TOWER_FINISHES,
        night_emission,
    )
    from masonry import GATE_STONE, joints, render_stucco
    from pavement_light import (
        PARKING_FINISHES,
        laboratory_wash,
        parking_contact,
        pavement,
        pier_wash,
    )
    from paving_finish import paving

    walls = look['walls']
    name = re.sub(r'\.\d+$', '', mat.name)
    receives = name in look['paved']
    roof = name in {'paleRoof', 'teaching23Roof'}
    hedge = name == 'campusHedge'
    leaf = hedge or name in {'leaf', 'leaf2', 'leaf3'}
    water = name == 'water'
    grass = name in {'grass', 'green', 'campusRoofGarden'}
    tile = look['tileSizes'].get(name)
    glaze = look['surfaceGlaze'].get(name)
    stucco = name in look['stucco']
    glass = is_window(name, look)
    display = name in {
        'huiDoorGlass',
        'huiMirror',
        'huiSkyGlass',
        'libraryDoorPane',
        'cafeClearPane',
    }
    field = any(
        name in palette for palette in look['fieldPalette'].values()
    ) or name in {
        'courtKey',
        'courtGreen',
        'courtApron',
    }
    if not (
        leaf
        or water
        or grass
        or glass
        or display
        or field
        or receives
        or name in PARKING_FINISHES
        or name in walls
        or roof
        or name in GATE_STONE
        or tile
        or glaze
        or stucco
        or name == 'white'
        or name in NIGHT_MATERIALS
    ):
        return False
    tree = mat.node_tree
    if tree is None:
        return False
    nodes = tree.nodes
    original = nodes.get('Principled BSDF')
    if original is None:
        return False
    # The universal output stays untouched for GLB export. Respect authored Cycles overrides.
    if any(
        n.type == 'OUTPUT_MATERIAL'
        and n.target == 'CYCLES'
        and not n.name.startswith(PREFIX)
        for n in nodes
    ):
        return False
    for n in list(nodes):
        if n.name.startswith(PREFIX):
            nodes.remove(n)

    def node(kind, label, x, y=-640):
        n = nodes.new('ShaderNode' + kind)
        n.name = PREFIX + label
        n.label = label
        n.location = (x, y)
        return n

    link = tree.links.new
    output = node('OutputMaterial', '校园渲染', 950)
    output.target = 'CYCLES'
    # The glTF exporter follows is_active_output irrespective of the render engine.
    # Cycles instead selects its dedicated output by target.
    tree.get_output_node('ALL').is_active_output = True
    shader = node('BsdfPrincipled', '渲染材质', 600)
    link(shader.outputs[0], output.inputs['Surface'])
    for old, new in zip(original.inputs, shader.inputs, strict=True):
        if old.is_linked:
            link(old.links[0].from_socket, new)
        elif hasattr(old, 'default_value'):
            new.default_value = old.default_value
    base = shader.inputs['Base Color']
    if glaze:
        wash = node('MixRGB', '外墙与铜板表面', -352, 590)
        wash.inputs[0].default_value = glaze[3]
        if name in {'biIvoryTile', 'biRoseTile'}:
            # Preserve the shared cream tiles on Bihuyuan. Only Arts has
            # the pink glaze, including the staircase and the new cladding.
            geom = node('NewGeometry', '艺术学院墙面位置', -1370, 1100)
            dist = node('VectorMath', '距艺术学院中庭', -1100, 1100)
            dist.operation = 'DISTANCE'
            dist.inputs[1].default_value = (382, -126, 9)
            link(geom.outputs['Position'], dist.inputs[0])
            mask = node('Math', '艺术学院釉色区域', -876, 1100)
            mask.operation = 'LESS_THAN'
            mask.inputs[1].default_value = 64
            link(dist.outputs['Value'], mask.inputs[0])
            amount = node('Math', '淡粉釉', -634, 1100)
            amount.operation = 'MULTIPLY'
            amount.inputs[1].default_value = glaze[3]
            link(mask.outputs[0], amount.inputs[0])
            link(amount.outputs[0], wash.inputs[0])
        if base.is_linked:
            link(base.links[0].from_socket, wash.inputs[1])
        else:
            wash.inputs[1].default_value = base.default_value
        wash.inputs[2].default_value = (*glaze[:3], 1)
        link(wash.outputs[0], base)

    def multiply(factor, x):
        mix = node('MixRGB', '调色' + str(x), x)
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 1
        if base.is_linked:
            link(base.links[0].from_socket, mix.inputs[1])
        else:
            mix.inputs[1].default_value = base.default_value
        link(factor, mix.inputs[2])
        link(mix.outputs[0], base)

    if name == 'agriFoyerGlass':
        # A clear lower drum reveals the freestanding columns and ledges.
        # The bottom storey is a closed wall. Upper panes have a darker tint.
        geo = node('NewGeometry', '报告厅幕墙', -1320, -970)
        axes = node('SeparateXYZ', '离地高程', -1110, -960)
        link(geo.outputs['Position'], axes.inputs[0])
        scale = node('Math', '幕墙标高', -910, -960)
        scale.operation = 'MULTIPLY'
        scale.inputs[1].default_value = 1 / 32
        link(axes.outputs[2], scale.inputs[0])
        tint = node('ValToRGB', '内廊透光', -650, -950)
        lo, hi = tint.color_ramp.elements
        lo.position = 6.1 / 32
        lo.color = (1, 1, 1, 1)
        hi.position = 26 / 32
        hi.color = (0.81, 0.81, 0.81, 1)
        for h in (6.30, 12):
            tint.color_ramp.elements.new(h / 32).color = (0.565, 0.565, 0.565, 1)
        link(scale.outputs[0], tint.inputs[0])
        link(tint.outputs[0], shader.inputs['Alpha'])
        shader.inputs['Coat Weight'].default_value = 0.81
        shader.inputs['Coat Roughness'].default_value = 0.13
        shader.inputs['Roughness'].default_value = 0.19
    elif name == 'huiGranite':
        # The editable scene can trace the actual soffit and columns.
        shader.inputs['Coat Weight'].default_value = 0.74
        shader.inputs['Coat Roughness'].default_value = 0.14
        shader.inputs['Roughness'].default_value = 0.24
        grain = node('TexNoise', '门廊石材微粒', -1040, -1090)
        region = node('NewGeometry', '石材坐标', -1320, -1050)
        link(region.outputs['Position'], grain.inputs['Vector'])
        grain.inputs['Scale'].default_value = 53
        grain.inputs['Detail'].default_value = 3
        grit = node('ValToRGB', '石材暖色斑点', -720, -1040)
        lo, hi = grit.color_ramp.elements
        lo.color = (0.81, 0.8, 0.77, 1)
        hi.color = (1.36, 1.32, 1.24, 1)
        link(grain.outputs['Fac'], grit.inputs[0])
        multiply(grit.outputs['Color'], -265)
    elif display:
        shader.inputs['Coat Weight'].default_value = 0.68
        shader.inputs['Coat Roughness'].default_value = 0.075
        if name in {'huiDoorGlass', 'libraryDoorPane', 'cafeClearPane'}:
            # Clear leaves, including the gallery below the tower café.
            shader.inputs['Alpha'].default_value = 0.41
            shader.inputs['Metallic'].default_value = 0.06
            shader.inputs['Transmission Weight'].default_value = 0.65
            shader.inputs['IOR'].default_value = 1.48
    elif glass:
        shader.inputs['Roughness'].default_value = min(
            0.24, original.inputs['Roughness'].default_value
        )
        # Cycles sees the actual trees and neighbouring wings in the coat.
        shader.inputs['Coat Weight'].default_value = 0.47
        shader.inputs['Coat Roughness'].default_value = 0.117
        window_finish(
            node,
            link,
            base,
            shader,
            study=name in look['study']['materials'],
            scale={'libraryRibbon': 0.507, 'artsCourtyardGlass': 0.59}.get(name, 1),
        )
    elif name == 'timeSilver':
        # Cycles traces the other two legs and overhead arch directly.
        # Keep the metal slightly brushed without losing the folded skyline.
        shader.inputs['Roughness'].default_value = 0.138
        shader.inputs['Metallic'].default_value = 0.977
    elif field:
        field_finish(node, link, base, shader, name, look)
    elif water or leaf or grass:
        position = node('NewGeometry', '世界坐标', -1040)
        noise = node('TexNoise', '波纹' if water else '叶面明暗', -810)
        noise.inputs['Scale'].default_value = 2.5 if water else (5 if leaf else 0.35)
        noise.inputs['Detail'].default_value = 4
        coords = position.outputs['Position']
        if water:
            wind = node('VectorMath', '湖面风向', -1080, -990)
            wind.operation = 'MULTIPLY'
            wind.inputs[1].default_value = (0.43, 1.32, 1)
            link(coords, wind.inputs[0])
            coords = wind.outputs[0]
        link(coords, noise.inputs['Vector'])
        bump = node('Bump', '细微起伏', 285, -995)
        bump.inputs['Strength'].default_value = 0.34 if water else 0.21
        bump.inputs['Distance'].default_value = 0.036 if water else 0.065
        height = noise.outputs['Fac']
        if water:
            # Low-frequency undulations survive the distance to the overview
            # camera. Keep the much shorter ripples on the same wind axis.
            swell = node('TexNoise', '湖面长波', -810, -1320)
            swell.inputs['Scale'].default_value = 0.37
            swell.inputs['Detail'].default_value = 2
            link(coords, swell.inputs['Vector'])
            waves = node('MixRGB', '风纹与细浪', -315, -1055)
            waves.inputs[0].default_value = 0.38
            link(height, waves.inputs[1])
            link(swell.outputs['Fac'], waves.inputs[2])
            height = waves.outputs[0]
            bump.inputs['Distance'].default_value = 0.049
        link(height, bump.inputs['Height'])
        link(bump.outputs['Normal'], shader.inputs['Normal'])
        if leaf:
            crown_alpha(
                node,
                link,
                shader,
                position.outputs['Position'],
                noise.outputs['Fac'],
                hedge=hedge,
            )
        if water:
            base.default_value = (
                *Color((57 / 255, 123 / 255, 131 / 255)).from_srgb_to_scene_linear(),
                1,
            )
            shader.inputs['Roughness'].default_value = 0.19
            shader.inputs['Metallic'].default_value = 0.28
        else:
            ramp = node('ValToRGB', '树影层次' if leaf else '草地斑驳', -530)
            lo, hi = ramp.color_ramp.elements
            lo.position, hi.position = 0.28, 0.72
            lo.color = (0.28, 0.37, 0.29, 1) if leaf else (0.73, 0.78, 0.68, 1)
            hi.color = (1.42, 1.36, 1.12, 1) if leaf else (1.13, 1.08, 0.98, 1)
            link(noise.outputs['Fac'], ramp.inputs[0])
            multiply(ramp.outputs[0], -215)
            if name == 'green':
                # Fade Huixue's lighter green into the shaded margins.
                # Match the local survey axes and tints in context-style.ts.
                centre = node('VectorMath', '体育馆南草坪中心', -1720, -1240)
                centre.operation = 'SUBTRACT'
                link(position.outputs['Position'], centre.inputs[0])
                centre.inputs[1].default_value = (-86.46, -515.2, 0)
                distances = []
                for i, (axis, span) in enumerate(
                    [((1, 0.00493, 0), 47.62), ((-0.00493, 1, 0), 66.49)]
                ):
                    y = -1210 - 260 * i
                    dot = node('VectorMath', f'球场边线投影 {i}', -1490, y)
                    dot.operation = 'DOT_PRODUCT'
                    link(centre.outputs[0], dot.inputs[0])
                    dot.inputs[1].default_value = axis
                    absolute = node('Math', f'草坪中心距 {i}', -1270, y)
                    absolute.operation = 'ABSOLUTE'
                    link(dot.outputs['Value'], absolute.inputs[0])
                    margin = node('Math', f'距球场沿 {i}', -1080, y)
                    margin.operation = 'SUBTRACT'
                    margin.inputs[0].default_value = span
                    link(absolute.outputs[0], margin.inputs[1])
                    distances.append(margin.outputs[0])
                nearest = node('Math', '草坪边线距离', -870, -1290)
                nearest.operation = 'MINIMUM'
                for i, distance in enumerate(distances):
                    link(distance, nearest.inputs[i])
                fade = node('MapRange', '树荫过渡', -660, -1290)
                fade.interpolation_type = 'SMOOTHSTEP'
                fade.inputs['From Max'].default_value = 6.2
                link(nearest.outputs[0], fade.inputs['Value'])
                tint = node('MixRGB', '草色深浅', -440, -1450)
                link(noise.outputs['Fac'], tint.inputs[0])
                tint.inputs[1].default_value = HUIXUE_LAWN[0]
                tint.inputs[2].default_value = HUIXUE_LAWN[1]
                amount = node('MixRGB', '通和路南草地', -208, -1270)
                amount.inputs[1].default_value = (1, 1, 1, 1)
                link(fade.outputs[0], amount.inputs[0])
                link(tint.outputs[0], amount.inputs[2])
                multiply(amount.outputs[0], 24)
    if name == 'white':
        from campus_presets import linear, night_switch

        lettering = node('Attribute', '汇学堂匾额题字', -680, -1890)
        lettering.attribute_name = LETTERS
        on = node('Math', '夜景题字照明', -400, -1890)
        on.operation = 'MULTIPLY'
        link(night_switch(node, -680, -1700), on.inputs[0])
        link(lettering.outputs['Fac'], on.inputs[1])
        shader.inputs['Emission Color'].default_value = (*linear('#ffedd0'), 1)
        power = node('Math', '匾额照度', -160, -1890)
        power.operation = 'MULTIPLY'
        power.inputs[1].default_value = 0.38
        link(on.outputs[0], power.inputs[0])
        link(power.outputs[0], shader.inputs['Emission Strength'])
    if name in NIGHT_MATERIALS:
        night_emission(
            node,
            link,
            shader,
            *NIGHT_MATERIALS[name],
            foyer=look['foyer'] if name == 'agriFoyerGlass' else None,
            daylight=0.45 if name in {'huiLobbyLight', 'libraryReadingLamp'} else 0,
        )
        if name in LOCAL_WASH:
            from pavement_light import local_wash

            local_wash(node, link, shader, *LOCAL_WASH[name])
        elif name == 'mathPorticoStone':
            from pavement_light import paired_wash

            paired_wash(node, link, shader, look['mathSconces'])
        elif name in AUDITORIUM_FINISHES:
            from pavement_light import auditorium_wash

            auditorium_wash(node, link, shader)
        if (
            name in {'campusExhibition', 'mathPorticoStone', 'mathFoyer'}
            or (name in LOCAL_WASH and name != 'libraryInk')
            or name in AUDITORIUM_FINISHES
        ):
            # Retain the colours of each material in the warm reflected light.
            reflected = node(
                'MixRGB',
                '塔下间接光'
                if name in TOWER_FINISHES
                else '石材受光'
                if name in AUDITORIUM_FINISHES or name in LOCAL_WASH
                else '展柜间接光',
                0,
                -1740,
            )
            reflected.blend_type = 'MULTIPLY'
            reflected.inputs[0].default_value = 1
            reflected.inputs[2].default_value = shader.inputs[
                'Emission Color'
            ].default_value
            if base.is_linked:
                link(base.links[0].from_socket, reflected.inputs[1])
            else:
                reflected.inputs[1].default_value = base.default_value
            link(reflected.outputs[0], shader.inputs['Emission Color'])
    if receives:
        profile = next(
            (p for p in look['entranceProfiles'] if name in p['materials']), None
        )
        pavement(node, link, shader, profile)
    if name in look['pavingCourses']:
        paving(
            node,
            link,
            multiply,
            shader,
            name,
            look['pavingCourses'][name],
            look['lawnAxis'],
        )
    if name == 'laboratory_shell':
        laboratory_wash(node, link, shader)
    if name in GATE_STONE:
        pier_wash(node, link, shader)
    if name == 'teaching23Roof' and not base.is_linked:
        base.default_value = (*look['teachingRoof'], 1)
    if name in GATE_STONE or roof:
        joints(node, link, multiply, shader, roof)
    if not original.inputs['Base Color'].is_linked:
        if tile:
            joints(
                node,
                link,
                multiply,
                shader,
                False,
                tile,
                stagger=name in {'mathCentreClay', 'Office brick'},
                contrast=0.055 if name == 'laboratory_shell' else 0.14,
            )
        elif stucco:
            render_stucco(node, link, multiply, shader)
    if (leaf and not hedge) or name in walls or name == 'paleRoof':
        key = 'GXU_Crown' if leaf else 'GXU_Roof' if name == 'paleRoof' else 'GXU_Wall'
        attr = node('Attribute', '逐对象色差', -330, -1190)
        attr.attribute_type = 'OBJECT'
        attr.attribute_name = key
        # Missing attributes are zero. Delta encoding keeps unclassified surfaces neutral.
        tint = node('VectorMath', '基础色差', -50, -1190)
        tint.operation = 'ADD'
        tint.inputs[1].default_value = (1, 1, 1)
        link(attr.outputs['Vector'], tint.inputs[0])
        multiply(tint.outputs[0], 165)
    if name in walls:
        height = node('Attribute', '基础标高与遮蔽系数', -1320, -880)
        height.attribute_type = 'OBJECT'
        height.attribute_name = 'GXU_Lower'
        split = node('SeparateXYZ', '遮蔽带', -1110, -880)
        link(height.outputs['Vector'], split.inputs[0])
        z = node('SeparateXYZ', '世界高度', -1110, -1300)
        geo = node('NewGeometry', '立面坐标', -1320, -1300)
        link(geo.outputs['Position'], z.inputs[0])
        distance = node('Math', '相对高度', -900, -920)
        distance.operation = 'SUBTRACT'
        link(split.outputs['X'], distance.inputs[0])
        link(z.outputs['Z'], distance.inputs[1])
        weight = node('Math', '低层遮蔽', -700, -920)
        weight.operation = 'MULTIPLY'
        weight.use_clamp = True
        link(distance.outputs[0], weight.inputs[0])
        link(split.outputs['Y'], weight.inputs[1])
        base_tint = node('MixRGB', '底层冷色', -490, -620)
        base_tint.inputs[1].default_value = (1, 1, 1, 1)
        base_tint.inputs[2].default_value = (0.69, 0.74, 0.83, 1)
        link(weight.outputs[0], base_tint.inputs[0])
        multiply(base_tint.outputs[0], 380)
    if leaf:
        link(leaf_tone(node, link, base.links[0].from_socket, look['leafTone']), base)
    if name in PARKING_FINISHES:
        parking_contact(node, link, base)
    return True


def sync(scene):
    sys.path.insert(0, str(ROOT / 'blender'))
    from campus_daylight import canopy_image, pane_coordinates, procedural_sky
    from campus_fitments import read, sync_fitments
    from campus_presets import setup
    from campus_views import sync_views
    from facade_fittings import sync_joinery
    from perimeter import horizon
    from reading_rooms import sync as sync_rooms
    from street_garden import sync_streets
    from time_gate import sync_spots

    # Edit each linked template once. Keep its original vertices as the Basis.
    broadleaf = {
        o.data.name: o
        for o in scene.objects
        if o.type == 'MESH' and o.data.name in {'Tree-template-0', 'Tree-template-1'}
    }
    crowns = {
        name: [v for x, y, z in (p.co for p in obj.data.vertices) for v in (x, z, -y)]
        for name, obj in broadleaf.items()
    }
    look = json.loads(
        subprocess.check_output(
            ['node', '--experimental-strip-types', 'scripts/blender-look.mjs'],
            cwd=ROOT,
            input=json.dumps(crowns).encode(),
        )
    )
    for name, obj in broadleaf.items():
        mesh = obj.data
        indices = {
            i
            for p in mesh.polygons
            if mesh.materials[p.material_index].name.startswith('leaf')
            for i in p.vertices
        }
        if not mesh.shape_keys:
            obj.shape_key_add(name='Basis', from_mix=False)
        key = mesh.shape_keys.key_blocks.get('GXU · 树冠起伏') or obj.shape_key_add(
            name='GXU · 树冠起伏', from_mix=False
        )
        for i, (x, y, z) in enumerate(groups(look['crowns'][name], 3)):
            if i in indices:
                key.data[i].co = (x, -z, y)
        key.value = 1
    trees = {(x, y): rgb for x, y, rgb in look['trees']}
    seen, roots = set(), set()
    for obj in scene.objects:
        ident = obj.get('featureId')
        field = obj.get('sportsId')
        if field in {'west-track', 'east-track'}:
            obj['GXU_Field'] = 1.0 if field == 'west-track' else 2.0
        if obj.name == 'north-campus-sports · 可编辑':
            obj['GXU_Field'] = 3.0
        if ident in look['buildings']:
            seen.add(ident)
            tint = look['buildings'][ident]
            if tint:
                obj['GXU_Lower'] = [tint['elevation'] + 7, 1 / 7, 0.0]
                u, v = tint['axis']
                obj['GXU_Axis'] = [u - 1, v, 0.0]
                for key in ('wall', 'roof'):
                    obj['GXU_' + key.title()] = [tint[key + c] - 1 for c in 'RGB']
        if obj.name.startswith('树木示意-'):
            xy = (round(obj.location.x, 1), round(obj.location.y, 1))
            roots.add(xy)
            obj['GXU_Crown'] = [c - 1 for c in trees[xy]]
    assert seen == set(look['buildings']), 'Source buildings do not match the catalogue'
    assert roots == set(trees), 'Update tree layout before syncing presentation'
    setup(scene, look['lighting'])
    canopy_image(look['leaves'])
    look['paved'] = sync_streets(scene)
    sync_fitments(scene)
    sync_joinery(scene)
    pane_coordinates(scene, look)
    sync_rooms(scene, look['study'])
    count = sum(
        render_material(m, look)
        for m in bpy.data.materials
        if m.users and not m.library
    )
    add_lotus(scene, look['lotus'])
    horizon(scene, bpy.data.collections[COLLECTION])
    gate = next(lm for lm in read('landmarks') if lm['id'] == 'time-gate')
    sync_spots(scene, bpy.data.collections[COLLECTION], gate)
    procedural_sky(scene, look['skies'])
    sync_views(scene)
    bpy.context.view_layer.update()
    scene.objects['校园鸟瞰'].data.clip_end = max(
        10000, scene.objects['校园鸟瞰'].data.clip_end
    )
    print(
        'Cycles look:',
        len(seen),
        'buildings,',
        len(roots),
        'trees,',
        count,
        'materials',
    )


if __name__ == '__main__':
    target = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
    if target.exists() or target.suffix != '.blend':
        raise ValueError('Supply a new .blend candidate filename')
    sync(bpy.context.scene)
    bpy.ops.wm.save_as_mainfile(
        filepath=str(target), compress=True, relative_remap=False
    )
