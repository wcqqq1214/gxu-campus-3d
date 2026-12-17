"""Paired source / viewer export for campus architectural and athletic details.

Run campus_look.py to build a new scene, inspect it, then from the repository:
blender -b --disable-autoexec <candidate.blend> --python-exit-code 1
    -P blender/campus_fitments.py -- --publish
"""

import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Color

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'public/data'
GROUP = '校舍与田径场 · 精细构件'
OWNER = 'GXU_Fitment'
TINT = '建筑与场地原色'
FILE = 'models/campus-fitments.glb'
MAPPED_FINISHES = {
    'clinic/plinth': 'gxu-campus-hospital-stone-courses',
    'college/six-infill': 'sixthTilepale',
    'college/math-pavers': 'entryGrassPaver',
    'college/materials-bays': 'materialsGrassPaver',
    'college/computing-pavers': 'entryGrassPaver',
    'college/yulin-pavers': 'yulinGrassGrid',
    'college/arts-porcelain': 'biIvoryTile',
    'college/arts-rose': 'biRoseTile',
    'huicui/dropoff': 'asphalt',
    'college/agriculture-tile': 'dongWestTile',
    'college/student-walk': 'eastGateGranite',
    'college/student-asphalt': 'asphalt',
    'approach/east-lake-red': 'yucaiSidewalkAggregate',
    'college/library-red': 'yucaiSidewalkAggregate',
}


def read(key):
    return json.loads((DATA / f'{key}.json').read_text())


def building_datum(building):
    """Reproduce build_campus.py's unrounded sill datum in standalone look builds."""
    if str(ROOT / 'scripts') not in sys.path:
        sys.path.insert(0, str(ROOT / 'scripts'))
    from terrain_elevation import sample_elevation

    return sample_elevation(read('terrain'), *building['center'])


def vertex_material(name='campusFitment'):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    attr = tree.nodes.new('ShaderNodeVertexColor')
    attr.layer_name = TINT
    attr.location = (-320, 200)
    shader = tree.nodes.get('Principled BSDF')
    shader.inputs['Roughness'].default_value = (
        0.412 if name == 'campusVehicle' else 0.79
    )
    if name == 'campusVehicle':
        shader.inputs['Metallic'].default_value = 0.126
    if name == 'campusMetalwork':
        shader.inputs['Metallic'].default_value = 0.19
        shader.inputs['Roughness'].default_value = 0.48
    if name == 'mathFoyer':
        shader.inputs['Roughness'].default_value = 0.293
        shader.inputs['Metallic'].default_value = 0.18
    if name == 'campusSash':
        # A hinged outer pane borrows its sheen from the sky. It is not
        # a second room to illuminate separately from the window behind.
        shader.inputs['Metallic'].default_value = 0.386
        shader.inputs['Roughness'].default_value = 0.206
    tree.links.new(attr.outputs['Color'], shader.inputs['Base Color'])
    return mat


def fingerprint(obj):
    digest = hashlib.sha256()
    buffers = [
        (obj.data.vertices, 'co', 3, np.float32),
        (obj.data.loops, 'vertex_index', 1, np.int32),
    ]
    # A previous release may store corner colours on a mesh now using
    # a shared texture. Hash the actual stored channels before migration.
    if TINT in obj.data.color_attributes:
        buffers.append((obj.data.color_attributes[TINT].data, 'color', 4, np.float32))
    for items, key, stride, dtype in buffers:
        array = np.empty(len(items) * stride, dtype=dtype)
        items.foreach_get(key, array)
        digest.update(array)
    for layer in obj.data.uv_layers:
        coords = np.empty(len(layer.data) * 2, dtype=np.float32)
        layer.data.foreach_get('uv', coords)
        digest.update(coords)
    digest.update(np.ascontiguousarray(obj.matrix_world, dtype=np.float32))
    return digest.hexdigest()


def add_object(collection, key, label, source, layer, *, passages=()):
    data = bpy.data.meshes.new(label)
    if key in {
        'college/animal-bronze',
        'college/arts-wood',
        'college/arts-plants',
        'college/civil-wood',
        'college/civil-plants',
    }:
        # The assembler stores colour per corner. Share the vertices of
        # each branch and crown for continuous normals, not the colours.
        vertices = {}
        faces = [
            tuple(vertices.setdefault(source.v[i], len(vertices)) for i in f)
            for f in source.f
        ]
        data.from_pydata(list(vertices), [], faces, shade_flat=False)
        if key == 'college/animal-bronze':
            data.set_sharp_from_angle(angle=0.901)
    else:
        data.from_pydata(source.v, [], source.f)
    if source.face_uvs:
        data.materials.append(bpy.data.materials[MAPPED_FINISHES[key]])
        uv = data.uv_layers.new(name='米制平面纹理')
        uv.data.foreach_set(
            'uv',
            np.asarray(
                [p for i in range(len(source.f)) for p in source.face_uvs[i]],
                dtype=np.float32,
            ).ravel(),
        )
    elif key == 'college/math-foyer':
        data.materials.append(vertex_material('mathFoyer'))
    elif key == 'college/math-stone':
        data.materials.append(vertex_material('mathPorticoStone'))
    elif key == 'huicui/lakeside':
        data.materials.append(vertex_material('rongjiangFlags'))
    elif key == 'huicui/courts':
        data.materials.append(vertex_material('rongjiangApron'))
    elif key == 'college/library-plum':
        data.materials.append(vertex_material('libraryBocuiBrick'))
    elif key == 'college/library-south-ramp':
        data.materials.append(vertex_material('librarySideSlabs'))
    elif key == 'college/library-lane':
        data.materials.append(vertex_material('libraryBroomFinish'))
    elif key == 'college/library-flags':
        data.materials.append(vertex_material('librarySideSlabs'))
    elif key in {'college/library-court', 'college/library-square'}:
        data.materials.append(vertex_material('libraryApproach'))
    elif key in {'college/student-gallery', 'college/library-shop'}:
        data.materials.append(vertex_material('campusExhibition'))
    elif key == 'grounds/time-axis':
        data.materials.append(vertex_material('timePlazaGranite'))
    elif key == 'college/lab-square':
        data.materials.append(vertex_material('labCourtGranite'))
    elif key == 'research/terraces':
        data.materials.append(vertex_material('campusRoofGarden'))
    elif key in {'college/arts-wood', 'college/civil-wood'}:
        data.materials.append(vertex_material('campusBark'))
    elif layer == 'vegetation' and key != 'south-foliage':
        data.materials.append(vertex_material('campusHedge'))
    elif key.endswith('-lanterns'):
        data.materials.append(vertex_material('campusLanternSilk'))
    elif key.endswith('-lights'):
        data.materials.append(vertex_material('campusGardenLamp'))
    elif key.endswith('-cars'):
        data.materials.append(vertex_material('campusVehicle'))
    elif key == 'college/ten/glass':
        data.materials.append(vertex_material('campusSash'))
    elif key == 'college/six/glass':
        data.materials.append(vertex_material('campusAwning'))
    elif key in {
        'huixue/hall-bronze',
        'college/red-house-entry',
        'college/mech-entry',
        'college/math-entry',
        'research/lecture-frame',
        'college/lab-entrance',
        'college/yulin-entry',
        'college/gym-entry',
        'college/forestry-entry',
        'college/animal-entry',
        'college/animal-bronze',
        'college/agriculture-entry',
        'college/clinic-entry',
        'grounds/time-metal',
        'college/life-entry',
        'college/sports-entry',
        'college/arts-entry',
        'college/civil-entry',
        'north-campus/sixteen-metal',
        'north-campus/south-metal',
        'college/aula-entry',
        'college/student-entry',
        'college/six-ceiling',
        'college/library-portico',
        'college/library-books',
        'college/library-fittings',
    }:
        data.materials.append(vertex_material('campusMetalwork'))
    elif layer == 'roads' or key in {
        'huixue/hall-east-stone',
        'college/eleven-steps',
        'college/civil-stone',
    }:
        data.materials.append(vertex_material('campusPavement'))
    elif key.endswith('/glass'):
        data.materials.append(vertex_material('campusReturnGlass'))
    else:
        data.materials.append(vertex_material())
    if key not in MAPPED_FINISHES:
        attr = data.color_attributes.new(name=TINT, type='BYTE_COLOR', domain='CORNER')
        # Most faces carry one swatch. Stone grain uses an explicit tuple
        # per face, so adjacent quads interpolate the same tint at a vertex.
        swatches = set(source.m)
        gradient = any(isinstance(c, tuple) for c in swatches)
        if gradient:
            swatches = {
                c
                for face in swatches
                for c in (face if isinstance(face, tuple) else (face,))
            }
        palette = {
            color: (
                *Color(
                    tuple(v / 255 for v in bytes.fromhex(color))
                ).from_srgb_to_scene_linear(),
                1.0,
            )
            for color in swatches
        }
        if gradient:
            values = []
            for face, color in zip(source.f, source.m, strict=True):
                if isinstance(color, tuple):
                    assert len(color) == len(face)
                    values.extend(palette[c] for c in color)
                else:
                    values.extend([palette[color]] * len(face))
            corners = np.asarray(values, dtype=np.float32)
        else:
            colors = np.asarray([palette[c] for c in source.m], dtype=np.float32)
            corners = np.repeat(colors, [len(f) for f in source.f], axis=0)
        if passages:
            from teaching_passages import passage_light

            exposure = passage_light(passages, source.v)
            index = np.empty(len(data.loops), dtype=np.int32)
            data.loops.foreach_get('vertex_index', index)
            corners[:, :3] *= exposure[index, None]
        attr.data.foreach_set('color', corners.ravel())
    data.update()
    if data.validate():
        raise ValueError(f'Invalid geometry: {key}')
    obj = bpy.data.objects.new(label, data)
    collection.objects.link(obj)
    obj[OWNER] = key
    obj['layer'] = layer
    if source.shrub_guides:
        from court_garden import shrub_placements

        obj['GXU_Shrubs'] = json.dumps(
            list(shrub_placements(source)), separators=(',', ':')
        )
    obj['GXU_Digest'] = fingerprint(obj)
    return obj


def sync_fitments(scene):
    from functools import partial

    from agriculture_court import agriculture
    from animal_court import animal
    from arts_court import arts
    from auditorium_court import auditorium_court
    from avenue_paint import avenue_marks
    from bicycle_parking import bays
    from civil_garden import civil
    from clinic_court import clinic
    from computing_courts import computing
    from construction_site import worksite
    from east_courts import east_courts
    from east_lakeside_walk import walks as east_lakeside_walks
    from east_residence_details import residences
    from electrical_court import electrical
    from eleven_court import eleven
    from entrance_paving import approaches
    from experiment_terraces import research
    from field_details import field_details
    from fifth_teaching import fifth
    from first_court import first
    from food_court import food
    from forestry_court import forestry
    from gate_garden import ornamental_beds, shade
    from gate_walks import gate_walks
    from gym_court import gym_court
    from hospital_returns import returns
    from huicui_courts import courts as huicui_courts
    from huixue_courts import hall
    from junwu_court import junwu
    from laboratory_plaza import laboratory_square
    from library_front import library_front
    from life_court import life
    from materials_gardens import materials
    from mathematics_walk import mathematics
    from mechanical_court import mechanical
    from network_portico import network
    from north_sport_finish import north_field, vaulted_roof
    from north_stair_court import SOUTH, south_portal
    from red_house_details import LOW_HOUSE
    from red_house_details import details as red_house
    from roofscape import install_roofs
    from second_lane import second
    from shuttle_parking import parking
    from sixteen_passage import SIXTEEN, entrance
    from sixth_gardens import forecourt as sixth_court
    from sports_front import sports
    from student_court import student
    from teaching_details import portal_paving, teaching_details
    from teaching_lane import teaching_lane
    from tenth_entrance import tenth
    from terrain_overlay import GroundPatches
    from third_court import third
    from time_plaza import plaza
    from training_yard import training
    from yulin_court import yulin

    collection = scene.collection.children.get(GROUP)
    if not collection:
        collection = bpy.data.collections.new(GROUP)
        scene.collection.children.link(collection)
    for obj in list(collection.objects):
        if OWNER not in obj:
            continue
        # Keep manually modified assets. Make the author resolve conflicts in
        # the *candidate*, never silently discard edited vertices or placement.
        if obj.get('GXU_Digest') != fingerprint(obj):
            raise RuntimeError(f'Edited generated detail: {obj.name}')
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        if not data.users:
            bpy.data.meshes.remove(data)
    terrain = scene.objects['terrain']

    def ground(x, y):
        hit, p, _, _ = terrain.ray_cast((x, y, 64), (0, 0, -1))
        if not hit:
            raise ValueError(('Unseated passage', x, y))
        return p.z

    buildings = read('buildings')
    huixue = next(b for b in buildings if b.get('landmark') == 'huixue')
    for key, label, mesh, layer, *metadata in hall(scene, huixue, ground):
        group = 'approach/' if layer == 'roads' else 'huixue/'
        obj = add_object(collection, group + key, '汇学堂 · ' + label, mesh, layer)
        obj['modelingBasis'] = (
            '以校方实景和2019年北、西侧街景校对，铺地分缝、非机动车、庭院灯和翻窗数量为估算'
        )
        for guide in metadata:
            for prop, rows in guide.items():
                obj[prop] = json.dumps(rows, separators=(',', ':'))
    huicui = next(b for b in buildings if b.get('landmark') == 'huicui')
    for key, label, mesh, layer, guides in huicui_courts(scene, huicui, ground):
        if key == 'dropoff':
            # Reuse the road image and its four-metre world projection.
            # The yellow hatch, treads and pale stone are separate meshes.
            mesh.face_uvs = {
                k: [(mesh.v[i][0] / 4, mesh.v[i][1] / 4) for i in f]
                for k, f in enumerate(mesh.f)
            }
        obj = add_object(collection, 'huicui/' + key, '荟萃楼 · ' + label, mesh, layer)
        obj['modelingBasis'] = (
            '参考大草坪全景、荟萃楼门厅照片与雁山路街景，内院布置、铺地、灯、车辆和种植数量均为估算'
        )
        for prop, rows in guides.items():
            obj[prop] = json.dumps(rows, separators=(',', ':'))
    from rongjiang_courts import courts as rongjiang_courts

    for key, label, mesh, layer, guides in rongjiang_courts(scene, ground, huicui):
        obj = add_object(collection, 'huicui/' + key, label, mesh, layer)
        obj['modelingBasis'] = (
            '依据2019榕江路街景和现场反馈，楼侧接院坪，水侧方砖至二教附近退入竹林。树池、灯、座椅和收边按照片估算'
        )
        for prop, rows in guides.items():
            obj[prop] = json.dumps(rows, separators=(',', ':'))
    gate = next(lm for lm in read('landmarks') if lm['id'] == 'time-gate')
    for key, label, mesh, layer, guides in plaza(scene, gate, ground):
        obj = add_object(
            collection, 'grounds/' + key, '时光广场 · ' + label, mesh, layer
        )
        obj['modelingBasis'] = (
            '时光之门全景、BV1hNpuznEqH 61 秒与现有路网。石带、汀步、花池依照片估算，北侧铺地、灯位及树木按环境作示意。'
        )
        for prop, rows in guides.items():
            obj[prop] = json.dumps(rows, separators=(',', ':'))
    sixth = next(b for b in buildings if b.get('landmark') == 'teaching-six')
    for key, label, mesh, layer in sixth_court(scene, sixth, ground):
        obj = add_object(
            collection, 'college/' + key, '第六教学楼 · ' + label, mesh, layer
        )
        obj['modelingBasis'] = (
            '对照校方南侧照片、设计资料及既有四门轴线，花境、次入口铺地及五金尺寸按比例估算'
        )
    for identifier, fn, basis in [
        (
            'relation/11564999',
            materials,
            '对照东路正面、两侧车道和设计院实景。广场石材、石球、植草砖、车位与树位按照片估算',
        ),
        (
            'way/759129515',
            fifth,
            '对照广西数学研究中心中心简介实景，入口卷边、盆栽及竖匾按照片比例估算，小圆章仅留轮廓',
        ),
        (
            'way/759129516',
            mathematics,
            '学院 Environment 照片、2026 年迎新实景及 2019 年南侧街景 686131235。门框、竖匾、雕塑和花窗依实景，门扇角度、灯位、停车及北侧通道为估计',
        ),
        (
            'way/880036326',
            teaching_lane,
            '对照 2019 年 3 月街景 686131236 各方向，柱廊台阶随原道路纵坡收分，停车、机架和石块按实景估算',
        ),
        (
            'relation/11564702',
            library_front,
            '北门参照航拍 BV15V4y1u7Eo 02:01 和 BV1hNpuznEqH 00:59，绿地靠两翼。北门前保留开敞铺地，西翼侧面保留汽车泊位，东翼负一层漓江书院按出版集团实景还原，庭院高差、座阶数和停车数量为估算。东西院结合街景台阶、井盖、车位线和卫星边界，南路按2019年正南与东南街景、施工方全景和校方养护记录区分两段铺装。院内尺寸、植带、树形、灯位和展架为估算。',
        ),
        (
            'relation/11970474',
            laboratory_square,
            '综合实验大楼北侧参照 2019 年 3 月街景 09007200121903051332040679B，南面参照校方图库及 BV18T411X7PP 8、58、90 秒，铺石、树池、停放车辆和临时盆栽尺寸及数量为估算',
        ),
        (
            'way/759170266',
            eleven,
            '参照2016年东北、东南山墙和西北门街景。北侧种植台、树位、停放车辆与楼梯坡度按照片及现有路面估算',
        ),
        (
            'way/759079681',
            first,
            '参照2019年一教西端和东南侧街景，廊灯、门和窗栅按已有分间布置，车位、绿篱及通路宽度为估算',
        ),
        (
            'way/759080588',
            food,
            '按学校图库4和北院186°、东门262°及325°街景，保留六层北立面和原有门廊，场地坡度按现有道路拟合，绿岛尺寸、门窗、停车与灯光均为估算',
        ),
        (
            'way/759096561',
            electrical,
            '按学院官网、2019年电气学院南侧及西端街景。南侧石铺装接现有道路，棕榈、灯笼、车位、玻璃色及灯具尺寸为估算',
        ),
        (
            'way/759079682',
            junwu,
            '君武学堂北廊和东角按2019年街景拟合，按两侧道路标高铺台阶和门前地面。具体瓦距、门窗、照明和车辆位置为推估',
        ),
        (
            'way/759079683',
            mechanical,
            '参照学校图库和2019年机械学院西、南门实景，按既有道路与南门台阶衔接地面，入口五金、廊窗、花带和停车数量为估算',
        ),
        (
            'way/759079685',
            training,
            '按校方图库、2019年西北弧廊和北卷闸门的街景，保留后院标高，前场按门槛和两条路的实有标高拟合。车位、花池、路灯和外机尺寸为估算',
        ),
        (
            'way/759079685',
            parking,
            '按2019年育才路人行道东侧街景估算，接驳车朝向支路，车辆样式、数量、树距和草带边缘为近似值',
        ),
        (
            'way/759170254',
            tenth,
            '参照《思源》册页 34、2020 年十教门前实景，按现有门洞标高确定窗扇和栏杆，车辆、树池及牌面比例为估算',
        ),
        (
            'relation/12875606',
            partial(
                civil,
                site=next(
                    s
                    for s in read('sites')['sites']
                    if s['id'] == 'civil-forecourt-garden'
                ),
            ),
            '参照学院英文简介（tmjz-en.gxu.edu.cn/info/1050/1096.htm）、官网正面照及 banner_six.jpg。东南门草坪、立体字、支撑树、景石和檐下细部按影像估算，门槛与坡面沿用模型标高。',
        ),
        (
            'way/759165563',
            partial(
                arts,
                annex=next(b for b in buildings if b['id'] == 'way/759165562'),
                site=next(
                    s
                    for s in read('sites')['sites']
                    if s['id'] == 'arts-east-courtyard'
                ),
            ),
            '对照艺术学院 Environment（art.gxu.edu.cn/info/1338/4615.htm）、后勤基建处门玻璃维修记录（3196）及门前49、76、112度街景。中庭参考合影（1158/4545）与清洗记录（1011/3224）。色带、枝形、树池、台阶、拼缝及树下车位均为估计。',
        ),
        (
            'way/671978892',
            auditorium_court,
            '参照后勤基建处2025年第1期修缮照片、2021年土木学院合影及校园风光。南廊按照片比例建模，台阶高度、侧路、灯具和绿篱为估算。',
        ),
        (
            'relation/12774258',
            student,
            '参考电气学院换届合影（dqgc.gxu.edu.cn/info/1057/3975.htm）、航拍 BV1US4y1V7dg 及 Esri 多期正射。临湖灰铺、弧形草坪和东入口按可见轮廓建模，树下边界、坡度、停车数量及分缝为估算。',
        ),
        (
            'way/948683812',
            partial(
                sports, wing=next(b for b in buildings if b['id'] == 'way/948683813')
            ),
            '参照 sportsCorner、sportsSouthWindows、sportsEastStreet 和 sportsWingDoor308 四处街景，门厅与两处训练馆入口分别接坡。铺装、路灯、行道树、棕榈和停车为估算。',
        ),
        (
            'relation/11564703',
            forestry,
            '林学院官网横幅、学院活动照（1019/3412）及旧街景。院石、门楣、西侧树下停车与竹丛按照片位置推定，配树与尺寸为估算。',
        ),
        (
            'relation/11564704',
            animal,
            '动科院 1240/4410 双语门头，1240/3672、3795 纪念台，英文校网 1152/1716 入口全景。胸像为雕塑轮廓示意，石材、前场坡度、植栽与车位估算。',
        ),
        (
            'way/759185166',
            agriculture,
            '参照农学院 01-28h 门廊横幅、校方 1004/40379 活动照及世界影像。红心小景、门楣、院石和灯具按照片制作，植物组合、停车数量和场地高差为估算。',
        ),
        (
            'way/759170267',
            clinic,
            '2019 年 3 月西门、2016 年 5 月北门街景和航片。门廊按原模型标高补踏步与面层。后侧便道、车棚细部、绿化和车辆为估算，未沿用历史横幅。',
        ),
        (
            'relation/12874251',
            life,
            '参照校方学院风采图 5、学院官网 images/college.jpg 和 Esri 世界影像。南墙院名、源石和西侧双头灯按外景处理，两端通路随现有坡度衔接。植株、停车、石形和分缝均为估算。',
        ),
        (
            'way/699156920',
            gym_court,
            '学校宣传片（1294/28211）、体育学院场馆实景（1166/2372）及2019年西侧和南侧街景。通和路一侧依照实景分为四段短梯、三个独立树池和两端长绿带，对街草坪增补成排乔木。地面尺寸、标高、树冠、灯具和停放车辆为估算。',
        ),
        (
            'relation/11970573',
            yulin,
            '校方《学院风采》、2019年3月南侧街景及航拍BV1zEHueMEC8。楼名、双入口与西门以现有楼体为准，孔子像位置参考 OSM 8186079487，轮廓、车位、树距和基座尺寸为估算。内庭依据高德 B030305431 文学院 2024 年 7 月 3 日第二张照片。回廊和地面按现有内环估算，中央场地留空。',
        ),
        (
            'way/759129522',
            second,
            '对照 2019 年 3 月二教两端街景，按既有台阶、路面与车位标高衔接南廊，石球、窗框和对面育林楼的设备为比例估算',
        ),
        (
            'way/759132933',
            third,
            '参考2019年东梯、南廊、北窗和西山墙街景及2024年发布的连续航拍。转角石球、车位、自行车、棕榈和矮篱数量按现场比例估算，铺地按既有路面高差衔接',
        ),
        (
            LOW_HOUSE,
            red_house,
            '参照原二教小红楼西门街景、现有檐口和四坡屋顶。脊瓦、雨篷、盆栽、窗下设备及铺地尺寸按外景估算',
        ),
        (
            'way/759132929',
            network,
            '参考南门照片与西南街景，沿既有折线台阶补铺地，盆栽、树池与路锥按照片估算',
        ),
        (
            'way/759129514',
            computing,
            '参照学校图库和北门实景，既有道路与门廊保留，侧路、棕榈和停放车辆按照片比例估算',
        ),
    ]:
        b = next(building for building in buildings if building['id'] == identifier)
        for key, label, mesh, layer, guides in fn(scene, b, ground):
            obj = add_object(
                collection, 'college/' + key, b['name'] + ' · ' + label, mesh, layer
            )
            obj['modelingBasis'] = basis
            for prop, rows in guides.items():
                obj[prop] = json.dumps(rows, separators=(',', ':'))
    for key, label, mesh, layer in research(scene, buildings, ground):
        part = add_object(collection, key, '农林动中心 · ' + label, mesh, layer)
        part['modelingBasis'] = (
            '参照校方照片、报告厅南立面与承建方案，开间、护栏、灯具、绿植及铺地尺寸为推定'
        )
    for key, label, mesh in returns(scene, buildings, ground):
        part = add_object(collection, key, label, mesh, 'buildings')
        part['modelingBasis'] = (
            '南、东及内院面借用实拍西、北面窗型和楼层高度，具体开间为推定'
        )
    patches = GroundPatches(terrain)
    residence = next((b for b in buildings if b.get('graduateFrame')), None)
    if residence:
        for key, name, mesh in worksite(ground, patches, residence):
            obj = add_object(
                collection,
                'construction/' + key,
                '研究生公寓 · ' + name,
                mesh,
                'buildings',
            )
            obj['modelingBasis'] = '2026年5至6月封顶实景，临时布置与尺寸为估算'
    for key, name, markings in avenue_marks(scene.objects['roads']):
        add_object(
            collection, 'markings/' + key, name + ' · 路侧白线与横道', markings, 'roads'
        )
    for key, name, surface in approaches(scene, buildings, ground):
        add_object(collection, 'approach/' + key, name, surface, 'roads')
    for key, name, walk in gate_walks(scene):
        add_object(collection, 'approach/' + key, name, walk, 'roads')
    for key, name, walk in east_lakeside_walks(scene):
        add_object(collection, 'approach/' + key, name, walk, 'roads')
    for key, name, walk, guides in east_courts(scene, buildings, ground):
        obj = add_object(collection, 'approach/' + key, name, walk, 'roads')
        if guides:
            obj['GXU_Parking'] = json.dumps(guides, separators=(',', ':'))
    for key, name, surface, guides in bays(scene, ground):
        bay = add_object(collection, 'parking/' + key, name, surface, 'roads')
        bay['GXU_Parking'] = json.dumps(guides, separators=(',', ':'))
    gate = next(o for o in scene.objects if o.get('landmark') == 'south-gate')
    add_object(collection, 'south-shade', '南门 · 浅蓝遮阳篷', shade(gate), 'buildings')
    add_object(
        collection,
        'south-foliage',
        '南门 · 两侧色叶带',
        ornamental_beds(ground),
        'vegetation',
    )
    for b, equipment, positions in residences(scene, buildings, ground):
        obj = add_object(
            collection,
            'dongyuan/' + b['id'],
            b['name'] + ' · 外立面与天面',
            equipment,
            'buildings',
        )
        obj['GXU_Collectors'] = json.dumps(positions, separators=(',', ':'))
    for sector, equipment, positions in install_roofs(scene, buildings):
        obj = add_object(
            collection,
            'roof/' + sector,
            '平屋顶 · 通风与检修 ' + sector,
            equipment,
            'buildings',
        )
        obj['GXU_Seats'] = json.dumps(positions, separators=(',', ':'))
    gates = [b for b in buildings if b['id'] in (SOUTH, SIXTEEN)]
    for b in buildings:
        if b.get('northForm', {}).get('kind') == 'teaching':
            walls = teaching_details(b)
            portal = {
                SOUTH: (
                    south_portal,
                    'south',
                    '北校园中南翼 · 栏杆、铝窗与门厅',
                    '北校园中南翼 · 过廊灯带',
                ),
                SIXTEEN: (
                    entrance,
                    'sixteen',
                    '十六教 · 门牌、窗栅、外机与铁门',
                    '十六教 · 过廊吸顶灯',
                ),
            }.get(b['id'])
            if portal:
                make, code, hardware, fixtures = portal
                trim, metal, lights = make(b)
                walls.extend(trim)
                add_object(
                    collection,
                    f'north-campus/{code}-metal',
                    hardware,
                    metal,
                    'buildings',
                    passages=[b],
                )
                add_object(
                    collection,
                    f'north-campus/{code}-lights',
                    fixtures,
                    lights,
                    'buildings',
                )
            add_object(
                collection,
                b['id'],
                b['name'] + ' · 窗墙',
                walls,
                'buildings',
                passages=[b] if portal else (),
            )
        if b['id'] == 'north-campus/gym':
            add_object(
                collection,
                'gym-vault',
                '北校园体育馆 · 拱顶与落水管',
                vaulted_roof(b),
                'buildings',
            )
    add_object(
        collection,
        'north-field',
        '北校园 · 四道运动场',
        north_field(
            read('north-campus')['track'], scene.objects['north-campus-sports · 可编辑']
        ),
        'sports',
    )
    add_object(
        collection,
        'north-passages',
        '北校园 · 门洞连通铺地',
        portal_paving(buildings, ground),
        'roads',
        passages=gates,
    )
    for field in read('sports'):
        add_object(
            collection,
            field['id'],
            field['name'] + ' · 弯道与灯塔',
            field_details(field),
            'sports',
        )
    print(
        'Architectural details:',
        len(collection.objects),
        'objects,',
        sum(len(o.data.polygons) for o in collection.objects if OWNER in o),
        'faces',
    )


def export(scene, path):
    from preserve_glb_geometry import unpack

    collection = scene.collection.children[GROUP]
    objects = [o for o in collection.objects if OWNER in o]
    seen = set()
    for ob in objects:
        if ob[OWNER] in seen:
            raise ValueError(f'Duplicate campus fitting: {ob[OWNER]}')
        seen.add(ob[OWNER])
    if not objects:
        raise ValueError('No authored details')
    active = bpy.context.view_layer.objects.active
    selected = list(bpy.context.selected_objects)
    try:
        bpy.ops.object.select_all(action='DESELECT')
        for obj in objects:
            obj.select_set(True)
        bpy.ops.export_scene.gltf(
            filepath=str(path),
            export_format='GLB',
            use_selection=True,
            export_extras=True,
            export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=8,
            export_draco_position_quantization=18,
            export_draco_normal_quantization=8,
            export_draco_color_quantization=8,
            export_animations=False,
            export_materials='EXPORT',
            export_cameras=False,
            export_lights=False,
        )
    finally:
        bpy.ops.object.select_all(action='DESELECT')
        for obj in selected:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = active
    raw = path.read_bytes()
    doc, _ = unpack(raw)
    assert sorted(o[OWNER] for o in objects) == sorted(
        n['extras'][OWNER] for n in doc['nodes']
    )
    for m in doc['meshes']:
        for p in m['primitives']:
            assert 'COLOR_1' not in p['attributes']
            mat = doc['materials'][p['material']]
            if mat['name'] in MAPPED_FINISHES.values():
                assert 'TEXCOORD_0' in p['attributes']
                assert 'baseColorTexture' in mat['pbrMetallicRoughness']
            else:
                assert 'COLOR_0' in p['attributes']
    return raw


def publish(scene):
    with TemporaryDirectory(prefix='gxu-detail-') as folder:
        raw = export(scene, Path(folder) / 'campus-fitments.glb')
    manifest = read('models')
    manifest['fitments'] = {
        'url': FILE,
        'bytes': len(raw),
        'sha256': hashlib.sha256(raw).hexdigest(),
    }
    (ROOT / 'public' / FILE).write_bytes(raw)
    (DATA / 'models.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2)
    )
    print('Published', manifest['fitments'])


if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'blender'))
    args = sys.argv[sys.argv.index('--') + 1 :]
    if args == ['--publish']:
        publish(bpy.context.scene)
    else:
        path = Path(args[0]).resolve()
        if path.exists() or path.suffix != '.glb':
            raise ValueError('Please supply a new .glb candidate filename')
        export(bpy.context.scene, path)
