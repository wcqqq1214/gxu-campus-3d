"""Reopen a saved campus, check it against viewer inputs and exercise all presets.

blender -b --factory-startup --disable-autoexec blender/gxu-campus.blend \
    --python-exit-code 1 -P blender/validate_campus_look.py

No edits are saved, and the web export test runs in a temporary folder.
"""

import base64
import hashlib
import json
import math
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))

import campus_fitments as details
import campus_presets as clock
import campus_views as views
import facade_fittings as fittings
import reading_rooms as rooms
import street_garden as garden
import time_gate
from campus_daylight import COORDS, LETTERS, array
from campus_look import LOTUS
from pavement_light import IMAGE, PARKING_FINISHES
from perimeter import HORIZON, outer_edge
from rongjiang_clearance import centre as rongjiang_centre


def close(a, b, atol=1e-5):
    np.testing.assert_allclose(np.asarray(a), np.asarray(b), rtol=0, atol=atol)


def template(mesh, group):
    parts = [group['body']]
    if group['shoots']:
        parts.append(group['shoots'])
    vertices = []
    indices = []
    colors = []
    for part in parts:
        offset = len(vertices)
        vertices.extend(np.reshape(part['xyz'], (-1, 3)))
        indices.extend(np.array(part['triangles']) + offset)
        colors.extend(np.reshape(part['rgb'], (-1, 3)))
    close(
        array(mesh.vertices, 'co', 3, np.float32),
        np.array(vertices)[:, [0, 2, 1]] * [1, -1, 1],
    )
    close(array(mesh.loops, 'vertex_index'), indices)
    close(
        array(mesh.color_attributes[garden.TINT].data, 'color', 4, np.float32)[:, :3],
        colors,
    )
    slots = np.zeros(len(mesh.polygons), dtype=int)
    for start, end in group.get('bulbs') or []:
        slots[start:end] = 1
    if group['shoots']:
        first = len(parts[0]['triangles'])
        slots[first // 3 :] = 1
        uv = array(mesh.uv_layers['枝梢'].data, 'uv', 2, np.float32)
        close(uv[first:], np.reshape(parts[1]['uv'], (-1, 2))[parts[1]['triangles']])
    close(array(mesh.polygons, 'material_index'), slots)


def streets(scene):
    objects = {
        o[garden.OWNER]: o
        for o in scene.collection.children[garden.COLLECTION].all_objects
        if garden.OWNER in o
    }
    count = len(objects)
    data = garden.templates()
    for group in data['models']:
        model = None
        for row in group['placements']:
            obj = objects.pop(f'{group["name"]}/{row[12]:.1f}/{row[14]:.1f}')
            if model is None:
                model = obj.data
                template(model, group)
            assert obj.data == model, obj.name
            if group['name'] in {'canopy0', 'canopy1'}:
                assert obj.parent and obj.parent.name.startswith('树木示意-')
                assert obj.parent.data.name == 'Tree-template-' + group['name'][-1]
                # matrix_local inverts kilometre-scale float transforms. Check the stored
                # local transform and parent inverse directly, then the world result.
                close(obj.matrix_basis, np.eye(4), 0)
                close(obj.matrix_parent_inverse, np.eye(4), 0)
                close(obj.matrix_world, obj.parent.matrix_world)
                close(obj.color[:3], np.array(obj.parent['GXU_Crown']) + 1)
            close(obj.matrix_world, garden.world(row), 0.00032)
            close(obj.color[:3], row[16:19])
    assert not objects, list(objects)[:5]
    print('Verified street templates, bulb faces, UVs, tints and placements:', count)


def cameras(scene):
    obs = {
        o[views.OWNER]: o
        for o in scene.collection.children[views.GROUP].objects
        if views.OWNER in o
    }
    expected = views.read_views()
    assert obs.keys() == expected.keys()
    for key, (_, v, preset) in expected.items():
        obj = obs[key]
        assert not views.edited(obj), obj.name
        assert obj['GXU_推荐时段'] == clock.PRESETS.index(preset)
        eye = Vector((v[0], -v[2], v[1]))
        look = Vector((v[3], -v[5], v[4])) - eye
        close(obj.matrix_world.translation, eye, 0.00032)
        close(obj.matrix_world.to_quaternion() @ Vector((0, 0, -1)), look.normalized())
        close(2 * math.atan(obj.data.sensor_height / (2 * obj.data.lens)), views.FOV)
    print('Verified shot positions, directions, framing and presets:', len(obs))


def lighting(scene, expected):
    plane = scene.objects[HORIZON]
    assert not plane.hide_render and not plane.get('layer')
    assert plane.data.materials[0].name == 'grass'
    rim = outer_edge(scene.objects['terrain'])
    coordinates = np.asarray(
        [tuple(plane.matrix_world @ v.co) for v in plane.data.vertices]
    )
    close(coordinates[: len(rim)], rim)
    close(coordinates[-len(rim) :, 2], -22)
    half_span = np.max(abs(rim[:, :2]), axis=0)
    assert (np.max(abs(coordinates[len(rim) :, :2]) / half_span, axis=1) > 1).all()
    assert not any(
        o.get(details.OWNER, '').startswith('context/') for o in scene.objects
    )
    assert not any(o.get(garden.OWNER, '').startswith('verge/') for o in scene.objects)
    assert not bpy.data.materials.get('campusBackdrop')
    for name in [*clock.SKY_NAMES.values(), '枝叶 · 程序生成', IMAGE, clock.FOYER]:
        image = bpy.data.images[name]
        assert image.packed_file and min(image.size) > 8, name
    gate = next(lm for lm in details.read('landmarks') if lm['id'] == 'time-gate')
    spots = {
        o[time_gate.LIGHT_TAG]: o
        for o in scene.objects
        if o.get(time_gate.LIGHT_TAG, '').startswith('time-gate/')
    }
    assert len(spots) == 3
    for name, origin, aim in time_gate.light_layout(gate):
        lamp = spots[name]
        assert (
            lamp.type == 'LIGHT' and lamp.data.type == 'SPOT' and not lamp.hide_render
        )
        close(lamp.matrix_world.translation, origin, atol=0.0001)
        close(lamp.matrix_world.to_quaternion() @ Vector((0, 0, -1)), aim)
    sun = scene.objects['下午日光']
    background = scene.world.node_tree.nodes['Background']
    switch = bpy.data.node_groups[clock.SWITCH].nodes['夜间']
    old = scene[clock.CONTROL]
    try:
        for key in clock.PRESETS:
            clock.apply_preset(scene, key)
            light = expected[key]
            close(sun.data.energy, light['power'])
            for lamp in spots.values():
                close(lamp.data.energy, time_gate.WATTS if key == 'night' else 0)
            x, y, z = light['direction']
            close(
                sun.matrix_world.to_quaternion() @ Vector((0, 0, 1)),
                Vector((x, -z, y)).normalized(),
            )
            close(sun.data.color, clock.linear(light['sun']))
            close(background.inputs['Strength'].default_value, light['hemisphere'])
            close(switch.outputs[0].default_value, int(key == 'night'))
            for owner in (
                sun,
                sun.data,
                *(spot.data for spot in spots.values()),
                scene.world.node_tree,
                bpy.data.node_groups[clock.SWITCH],
            ):
                assert all(
                    d.is_valid and d.driver.is_valid
                    for d in owner.animation_data.drivers
                )
    finally:
        clock.apply_preset(scene, clock.PRESETS[old])
    print('Verified packed maps, sunlight, sky and night switch:', clock.PRESETS)


def verify_study_image(label, study):
    image = bpy.data.images[label]
    assert image.packed_file and image.colorspace_settings.name == 'Non-Color'
    assert tuple(image.size) == (study['width'], study['height'])
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    expected = np.frombuffer(base64.b64decode(study['pixels']), dtype=np.uint8)
    assert np.max(abs(pixels * 255 - expected)) < 1.1
    return image


def study_windows(campus, look):
    study = look['study']
    image = verify_study_image(rooms.IMAGE, study)
    daylight = verify_study_image(rooms.SHADES, study['day'])
    for front in study['fronts']:
        (obj,) = [o for o in campus.values() if o.get('landmark') == front['landmark']]
        mesh = obj.data
        attr = mesh.attributes[rooms.ROOMS]
        assert attr.domain == 'CORNER'
        uv = array(attr.data, 'vector', 3, np.float32)
        close(uv, rooms.coordinates(mesh, front, study['metres'], study['materials']))
        lit = uv[uv[:, 2] > 0.5, :2]
        assert (lit > 0).all() and (lit < 1).all()
        for *_, height, offset in front['strips']:
            level = lit[:, 1] * study['metres'][1] - offset
            assert np.count_nonzero((level >= 0) & (level <= height + 0.01)) > 240
        print('Checked study window corners', obj.name, len(lit))
    for key in study['materials']:
        nodes = bpy.data.materials[key].node_tree.nodes
        assert nodes['GXU · 南北楼层亮灯图'].image == image
        assert nodes['GXU · 分格着色和卷帘'].image == daylight
        assert nodes['GXU · 阅览室及教室'].attribute_name == rooms.ROOMS
        assert (
            nodes['GXU · 自习室夜间照明'].inputs[1].links[0].from_node.node_tree.name
            == clock.SWITCH
        )
    for profile in look['entranceProfiles']:
        for name in profile['materials']:
            nodes = bpy.data.materials[name].node_tree.nodes
            curve = nodes['GXU · 石柱上下返光'].color_ramp
            assert curve.interpolation == 'EASE'
            for element, (z, value) in zip(
                curve.elements, profile['stops'], strict=True
            ):
                close(element.position, z / profile['stops'][-1][0])
                close(element.color[:3], np.array(profile['tint']) * value)
    nodes = bpy.data.materials['libraryInk'].node_tree.nodes
    assert nodes['GXU · 图书馆馆名受光'].outputs[0].is_linked


def check_stone_projection(material):
    """Check both axes on a crossfall, a riser and a side wall after save."""
    nodes = {n.label: n for n in material.node_tree.nodes}
    wall = nodes['立面与踏面']
    side = nodes['侧立面']
    assert wall.operation == 'LESS_THAN' and wall.inputs[1].default_value == 0.5
    assert wall.inputs[0].links[0].from_socket.name == 'Z'
    assert side.operation == 'MULTIPLY'
    assert side.inputs[0].links[0].from_node == wall
    test = side.inputs[1].links[0].from_node
    assert test.operation == 'GREATER_THAN'
    assert [i.links[0].from_socket.name for i in test.inputs[:2]] == ['X', 'Y']
    for label, selector, axes in [
        ('顺表面水平方向', side, ['X', 'Y']),
        ('垂直与压顶', wall, ['Y', 'Z']),
    ]:
        inputs = nodes[label].inputs
        assert inputs[0].links[0].from_node == selector
        assert [i.links[0].from_socket.name for i in inputs[1:]] == axes


def source(scene, look):
    campus = {
        o['featureId']: o
        for o in scene.objects
        if o.get('featureId') in look['buildings']
    }
    assert campus.keys() == look['buildings'].keys()
    study_windows(campus, look)
    trees = {
        (round(o.location.x, 1), round(o.location.y, 1)): o
        for o in scene.objects
        if o.name.startswith('树木示意-')
    }
    assert len(trees) == len(look['trees'])
    for x, y, colour in look['trees']:
        close(trees[x, y]['GXU_Crown'], np.array(colour) - 1)
    for name in ('Tree-template-0', 'Tree-template-1'):
        assert bpy.data.meshes[name].shape_keys.key_blocks['GXU · 树冠起伏'].value == 1
    for ident, tint in look['buildings'].items():
        if not tint:
            continue
        for field in ('roof', 'wall'):
            close(
                campus[ident]['GXU_' + field.title()],
                [tint[field + c] - 1 for c in 'RGB'],
            )
    roads = scene.objects['roads']
    asphalt = roads.data.materials.find('asphalt')
    assert asphalt >= 0
    for north in (-610, -657, -698, -751, -793, -818):
        for offset in (-1.6, 1.6):
            origin = (rongjiang_centre(north) + offset, north, 10)
            hit, _, _, index = roads.ray_cast(origin, (0, 0, -1))
            assert hit and roads.data.polygons[index].material_index == asphalt, origin
    for name in [
        'agriFoyerGlass',
        'agriTeachingGlass',
        'EastDorm_brick',
        'paleRoof',
        'gateStone',
        'water',
        'campusPavement',
        'labCourtGranite',
        'timePlazaGranite',
        'timeSilver',
        'timeLight',
        'yulinGrassGrid',
        'laboratory_granite',
        'laboratory_shell',
        'libraryTread',
        'libraryLanding',
        'libraryApproach',
        'asphalt',
        'rongjiangFlags',
        'rongjiangApron',
        'libraryBocuiBrick',
        'libraryBroomFinish',
        'librarySideSlabs',
        'libraryAshlar',
        'sportsCollegeCreamStone',
        'sportsCollegeLettering',
        'gymCladding',
        'gymPavers',
        'gymTread',
        'libraryColumn',
        'libraryDoorPane',
        'studentTowerMasonry',
        'cafeCopperRail',
        'cafeClearPane',
        'campusExhibition',
        'libraryReadingLamp',
        'libraryRibbon',
        'campusRoofGarden',
        'campusReturnGlass',
    ]:
        nodes = bpy.data.materials[name].node_tree
        assert nodes.get_output_node('CYCLES').target == 'CYCLES', name
        assert nodes.get_output_node('ALL').target == 'ALL', name
    water = bpy.data.materials['water'].node_tree
    water_shader = water.get_output_node('CYCLES').inputs['Surface'].links[0].from_node
    bump = water_shader.inputs['Normal'].links[0].from_node
    waves = bump.inputs['Height'].links[0].from_node
    assert waves.name == 'GXU · 风纹与细浪'
    for i, scale in ((1, 2.5), (2, 0.37)):
        noise = waves.inputs[i].links[0].from_node
        assert math.isclose(noise.inputs['Scale'].default_value, scale, abs_tol=1e-5)
        assert noise.inputs['Vector'].links[0].from_node.name == 'GXU · 湖面风向'
    for name in (
        'libraryApproach',
        'rongjiangFlags',
        'rongjiangApron',
        'libraryBocuiBrick',
        'libraryBroomFinish',
        'librarySideSlabs',
        'libraryTread',
        'libraryLanding',
        'libraryAshlar',
        'timePlazaGranite',
        'laboratory_granite',
    ):
        check_stone_projection(bpy.data.materials[name])
    for name in sorted(PARKING_FINISHES):
        tree = bpy.data.materials[name].node_tree
        output = tree.get_output_node('CYCLES')
        assert output.target == 'CYCLES' and tree.get_output_node('ALL').target == 'ALL'
        shader = output.inputs['Surface'].links[0].from_node
        shade = shader.inputs['Base Color'].links[0].from_node
        assert (
            shade.blend_type == 'MULTIPLY'
            and 0.34 < shade.inputs[0].default_value < 0.38
        )
        contact = shade.inputs[2].links[0].from_node
        assert contact.type == 'AMBIENT_OCCLUSION' and not contact.only_local
        assert abs(contact.inputs['Distance'].default_value - 0.68) < 1e-5
    print('Verified parking contact on Cycles finishes:', len(PARKING_FINISHES))
    assert COORDS in campus['relation/20369638'].data.attributes
    assert max(p.co.z for p in campus['way/1502723420'].data.vertices) > 33
    finishes = {
        ob[details.OWNER]: ob.data.materials[0].name
        for ob in scene.objects
        if details.OWNER in ob
    }
    assert not any(
        key.startswith(('college/library-shade-', 'college/library-she'))
        or key
        in {'college/library-east', 'college/library-west', 'college/library-inlays'}
        for key in finishes
    )
    for key, expected in {
        'college/materials-plaza': 'campusPavement',
        'college/materials-bays': 'materialsGrassPaver',
        'college/library-square': 'libraryApproach',
        'huicui/dropoff': 'asphalt',
        'huicui/lakeside': 'rongjiangFlags',
        'huicui/courts': 'rongjiangApron',
        'college/library-plum': 'libraryBocuiBrick',
        'college/library-red': 'yucaiSidewalkAggregate',
        'college/library-south-ramp': 'librarySideSlabs',
        'college/library-south-kerb': 'campusPavement',
        'college/library-south-lawn': 'campusPavement',
        'college/library-lane': 'libraryBroomFinish',
        'college/library-flags': 'librarySideSlabs',
        'college/library-returns': 'campusPavement',
        'college/library-verge': 'campusPavement',
        'college/library-fittings': 'campusMetalwork',
        'college/library-bays': 'campusPavement',
        'college/library-cars': 'campusVehicle',
        'college/library-grove': 'campusPavement',
        'college/library-books': 'campusMetalwork',
        'college/library-shop': 'campusExhibition',
        'college/library-reading': 'campusFitment',
        'college/library-reading-lights': 'campusGardenLamp',
        'college/library-garden': 'campusPavement',
        'college/library-court': 'libraryApproach',
        'college/library-portico': 'campusMetalwork',
        'college/library-screen': 'campusFitment',
        'college/library-portico-lights': 'campusGardenLamp',
        'college/six-ceiling': 'campusMetalwork',
        'college/six-ceiling-lights': 'campusGardenLamp',
        'college/civil-apron': 'campusPavement',
        'college/civil-stone': 'campusPavement',
        'college/civil-walk': 'campusPavement',
        'college/civil-wood': 'campusBark',
        'college/civil-plants': 'campusHedge',
        'college/civil-lights': 'campusGardenLamp',
        'college/civil-entry': 'campusMetalwork',
        'college/civil-sign': 'campusFitment',
        'north-campus/teaching-north-middle': 'campusFitment',
        'north-campus/sixteen-metal': 'campusMetalwork',
        'north-campus/sixteen-lights': 'campusGardenLamp',
        'north-campus/teaching-south-middle': 'campusFitment',
        'north-campus/south-metal': 'campusMetalwork',
        'north-campus/south-lights': 'campusGardenLamp',
        'college/student-arcade': 'campusPavement',
        'college/student-entry': 'campusMetalwork',
        'college/student-floor': 'campusPavement',
        'college/student/glass': 'campusReturnGlass',
        'college/student-gallery': 'campusExhibition',
        'college/student-lights': 'campusGardenLamp',
        'college/student-walk': 'eastGateGranite',
        'college/student-asphalt': 'asphalt',
        'college/student-fan': 'campusPavement',
        'college/student-curb': 'campusPavement',
        'college/student-bays': 'campusPavement',
        'college/student-cars': 'campusVehicle',
        'college/agriculture-tile': 'dongWestTile',
        'college/agriculture-wing': 'campusFitment',
        'college/agriculture-roof': 'campusFitment',
        'college/animal-wing': 'campusFitment',
        'college/sports-walk': 'campusPavement',
        'college/sports-stone': 'campusPavement',
        'college/sports-cars': 'campusVehicle',
        'college/sports-lights': 'campusGardenLamp',
        'college/sports-plants': 'campusHedge',
        'college/sports-entry': 'campusMetalwork',
        'college/gym-plaza': 'campusPavement',
        'college/gym-bikes': 'campusPavement',
        'college/gym-stone': 'campusPavement',
        'college/gym-west': 'campusPavement',
        'college/gym-cars': 'campusVehicle',
        'college/gym-south-cars': 'campusVehicle',
        'college/gym-lights': 'campusGardenLamp',
        'college/gym-plants': 'campusHedge',
        'college/gym-entry': 'campusMetalwork',
        'college/forestry-walk': 'campusPavement',
        'college/forestry-stone': 'campusPavement',
        'college/forestry-plants': 'campusHedge',
        'college/forestry-lights': 'campusGardenLamp',
        'college/forestry-entry': 'campusMetalwork',
        'college/animal-walk': 'campusPavement',
        'college/animal-stone': 'campusPavement',
        'college/animal-cars': 'campusVehicle',
        'college/animal-plants': 'campusHedge',
        'college/animal-lights': 'campusGardenLamp',
        'college/animal-entry': 'campusMetalwork',
        'college/animal-bronze': 'campusMetalwork',
        'college/agriculture-walk': 'campusPavement',
        'college/agriculture-stone': 'campusPavement',
        'college/agriculture-cars': 'campusVehicle',
        'college/agriculture-plants': 'campusHedge',
        'college/agriculture-lights': 'campusGardenLamp',
        'college/agriculture-entry': 'campusMetalwork',
        'grounds/time-axis': 'timePlazaGranite',
        'grounds/time-ring': 'campusPavement',
        'grounds/time-wells': 'campusPavement',
        'grounds/time-garden': 'campusHedge',
        'grounds/time-lights': 'campusGardenLamp',
        'grounds/time-metal': 'campusMetalwork',
        'college/clinic-walk': 'campusPavement',
        'college/clinic-stone': 'campusPavement',
        'college/clinic-cars': 'campusVehicle',
        'college/clinic-plants': 'campusHedge',
        'college/clinic-lights': 'campusGardenLamp',
        'college/clinic-entry': 'campusMetalwork',
        'college/life-walk': 'campusPavement',
        'college/life-stone': 'campusPavement',
        'college/life-cars': 'campusVehicle',
        'college/life-plants': 'campusHedge',
        'college/life-lights': 'campusGardenLamp',
        'college/life-entry': 'campusMetalwork',
        'college/yulin-pavers': 'yulinGrassGrid',
        'college/yulin-lights': 'campusGardenLamp',
        'college/yulin-entry': 'campusMetalwork',
        'college/yulin-cars': 'campusVehicle',
        'college/yulin-drive': 'campusPavement',
        'college/lab-square': 'labCourtGranite',
        'college/lab-entrance': 'campusMetalwork',
        'college/lab-gallery': 'campusFitment',
        'college/lab-lights': 'campusGardenLamp',
        'college/lab-beds': 'campusHedge',
        'college/eleven-steps': 'campusPavement',
        'college/eleven-frame': 'campusFitment',
        'college/eleven-lights': 'campusGardenLamp',
        'research/terraces': 'campusRoofGarden',
        'approach/lecture': 'campusPavement',
        'markings/lecture': 'campusPavement',
        'research/lecture-gallery': 'campusFitment',
        'research/lecture-lights': 'campusGardenLamp',
        'research/lecture-frame': 'campusMetalwork',
        'research/lecture-garden': 'campusHedge',
        'college/electric/glass': 'campusReturnGlass',
        'college/electric-lanterns': 'campusLanternSilk',
        'college/electric-lights': 'campusGardenLamp',
        'college/six/glass': 'campusAwning',
        'college/ten/glass': 'campusSash',
        'college/ten-lights': 'campusGardenLamp',
        'college/ten-floor': 'campusPavement',
        'college/computing-cars': 'campusVehicle',
        'huicui/inner-hedge': 'campusHedge',
        'huixue/hall-lights': 'campusGardenLamp',
        'huixue/hall-bronze': 'campusMetalwork',
        'huixue/hall-east-stone': 'campusPavement',
        'huixue/hall-east-lights': 'campusGardenLamp',
        'huixue/hall-sprays': 'campusHedge',
    }.items():
        assert finishes[key] == expected, (key, finishes[key], expected)
    # The north workshop lights use the same setting above and below
    # the transom. There are two rows of nine openings less the shutter.
    for feature, loop_count, settings in (
        ('way/759079683', 4 * 2 * 4, {2012}),
        ('way/759096561', 4 * 2 * 4, {2012}),
        ('relation/11970573', 8 * 2 * 4, {2012}),
        ('relation/12875606', (12 + 38) * 4, {2012, 2081}),
        ('way/759080588', 6 * 2 * 4, {2012}),
        ('way/759079685', 17 * 12 * 4, {2012, 2081}),
    ):
        attribute = campus[feature].data.attributes[COORDS]
        data = array(attribute.data, 'vector', 3, np.float32)
        room = data[data[:, 2] > 2]
        assert len(room) == loop_count, (feature, len(room))
        assert set(np.rint(room[:, 2] * 1000)) == settings
        assert np.allclose(room[:, :2], (0.5, 0.52))
    electric = next(
        o for o in scene.objects if o.get(details.OWNER) == 'college/electric/glass'
    )
    cells = array(electric.data.attributes[COORDS].data, 'vector', 3, np.float32)
    assert (cells[:, 2] > 2).sum() == 2 * 4
    hall = next(o for o in campus.values() if o.get('landmark') == 'huixue')
    label = array(hall.data.attributes[LETTERS].data, 'value', dtype=np.float32)
    points = array(hall.data.vertices, 'co', 3, np.float32)
    signs = points[label > 0]
    assert len(signs) > 0 and set(np.rint((signs[:, 1] + 510.725) / 2.88)) == {-1, 0, 1}
    coords = array(hall.data.attributes[COORDS].data, 'vector', 3, np.float32)
    high = coords[coords[:, 2] > 2]
    # Seven panes, each with an inner and an outer face.
    assert len(high) == 7 * 2 * 4, len(high)
    assert np.allclose(high, (0.5, 0.52, 2.012))
    lotus = scene.objects[LOTUS].data
    close(
        array(lotus.vertices, 'co', 3, np.float32),
        np.reshape(look['lotus']['position'], (-1, 3))[:, [0, 2, 1]] * [1, -1, 1],
        0.0001,
    )
    print(
        'Verified campus buildings, two crown keys and earlier plantings:',
        len(campus),
        len(trees),
    )


def export_match(scene):
    meshes = [
        o
        for o in scene.collection.children[details.GROUP].objects
        if details.OWNER in o
    ]
    assert len(meshes) == len({o[details.OWNER] for o in meshes})
    for o in meshes:
        assert details.fingerprint(o) == o['GXU_Digest'], o.name
    with TemporaryDirectory(prefix='gxu-proof-') as tmp:
        data = details.export(scene, Path(tmp) / 'campus-fitments.glb')
    published = details.read('models')['fitments']
    assert data == (ROOT / 'public' / published['url']).read_bytes()
    assert hashlib.sha256(data).hexdigest() == published['sha256']
    print(
        'Verified same-version GLB re-export:',
        len(meshes),
        len(data),
        published['sha256'],
    )


def main():
    scene = bpy.context.scene
    look = json.loads(
        subprocess.check_output(
            ['node', '--experimental-strip-types', 'scripts/blender-look.mjs'],
            input=b'{}',
            cwd=ROOT,
        )
    )
    source(scene, look)
    cameras(scene)
    streets(scene)
    fittings.verify(scene, fittings.WEB)
    lighting(scene, look['lighting'])
    export_match(scene)
    print('CAMPUS_LOOK_OK', bpy.data.filepath)


if __name__ == '__main__':
    main()
