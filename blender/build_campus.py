#!/usr/bin/env python3
"""Build editable campus source and spatially streamed Draco GLBs with Blender 5.2."""

import hashlib
import json
import math
import sys
from contextlib import nullcontext
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
sys.path.insert(0, str(ROOT / 'scripts'))
BASE_ONLY = '--base-only' in sys.argv
if BASE_ONLY:
    # A rejected base-only update must leave even a fresh checkout untouched.
    sys.dont_write_bytecode = True
import bocui_verges
import campus_hospital
import office_garden
import road_verge_meshes
import student_residences
from biyun_lake import add_biyun_lake, correct_bridge_water_levels, correct_water_level
from building_chunks import CHUNK_METERS, grid_chunk
from building_finishes import ensure_building_finishes, rgb
from building_models import SURVEYED, building_mesh
from east_lake_bridges import CROSSINGS as EAST_LAKE_CROSSINGS
from generic_buildings import compact_form_source
from geometry import MATERIALS, Mesh, material
from hospital_ground import hospital_ground
from huicui import compact_source
from huixue_west_lawn import add_huixue_west_lawn
from infrastructure import approaches, bridge, lake_bridge, road_chunk
from landmarks import landmark
from sports import athletics
from west_grandstand import NorthPassageBed, west_stand
from west_market import DATUM as MARKET_DATUM
from west_market import market_building, market_ground
from west_sport_courts import (
    BANKS,
    FINISH,
    VolleyballTerrace,
    grade_ground,
    grade_tennis_drive,
    grade_volleyball_path,
    load_banks,
    tennis_walkways,
    west_approaches,
)
from west_sport_courts import court_model as west_court_model
from west_sport_roads import grade_sport_roads, west_road_grades
from yucai_garden_paths import (
    WALK_STEP,
    add_yucai_garden_paths,
    crosses_walk,
    replaced_surface_ids,
    walks,
)

DATA = ROOT / 'public/data'
MODELS = ROOT / 'public/models'
REPORTS = ROOT / 'work/model-checks'


def chunk_key(b):
    if b['id'] in student_residences.IDS:
        return student_residences.chunk_id(b['id'])
    return grid_chunk(*b['center'])


# Keep the complete survey for preparation fingerprints and catalogue writeback.
survey_buildings = json.loads((DATA / 'buildings.json').read_text())
buildings = [b for b in survey_buildings if b['insideCampus']]
zoneids = {}
for b in buildings:
    if not b['landmark']:
        b['chunk'] = chunk_key(b)
        zoneids.setdefault(b['chunk'], []).append(b['id'])
if BASE_ONLY:
    manifest = json.loads((DATA / 'models.json').read_text())
    published = {zone['id']: set(zone['featureIds']) for zone in manifest['zones']}
    if published != {key: set(ids) for key, ids in zoneids.items()}:
        raise RuntimeError('Chunk layout changed; run a full build before --base-only')

MODELS.mkdir(exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
    if not c.objects:
        bpy.data.collections.remove(c)


def collection(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


SOURCE = collection('校园建筑 · 可编辑')
GROUND = collection('道路水体与地形')
PLANTS = collection('植被示意 · 固定随机种子')
EXPORT = collection('网页导出 · 临时')


C = {}
for name, color, rough, metal in [
    ('stone', '#cebfaa', 0.83, 0),
    ('white', '#eeeee4', 0.74, 0),
    ('glass', '#527a83', 0.23, 0.35),
    ('dark', '#35494b', 0.72, 0),
    ('slate', '#4d6c70', 0.6, 0.15),
    ('paleRoof', '#bdbfb7', 0.7, 0.12),
    ('blueRoof', '#198ec4', 0.65, 0.15),
    ('tentBlue', '#75bce2', 0.78, 0),
    ('wood', '#725246', 0.92, 0),
    ('red', '#ad6c54', 0.8, 0),
    ('pink', '#d1afa0', 0.9, 0),
    ('grass', '#819668', 1, 0),
    ('green', '#64916b', 1, 0),
    ('road', '#a0a69e', 0.93, 0),
    ('path', '#c7bda9', 0.98, 0),
    ('water', '#488f8a', 0.2, 0.25),
    ('sport', '#b1785e', 0.93, 0),
    ('pitch', '#659578', 1, 0),
    ('metal', '#8e9b9e', 0.45, 0.45),
    ('bark', '#6e6650', 1, 0),
    ('palmStem', '#a29a87', 1, 0),
    ('palmLimewash', '#d9d6c7', 1, 0),
    ('leaf', '#3f7049', 1, 0),
    ('leaf2', '#56824c', 1, 0),
    ('leaf3', '#67904f', 1, 0),
]:
    C[name] = material(name, rgb(color), rough, metal)
from west_dorms import FINISHES as WEST_DORM_FINISHES

for name, color in WEST_DORM_FINISHES.items():
    C[name] = material(name, rgb(color))
terrain = json.loads((DATA / 'terrain.json').read_text())
landmarks = json.loads((DATA / 'landmarks.json').read_text())
surfaces = json.loads((DATA / 'surfaces.json').read_text())
trees = json.loads((DATA / 'vegetation.json').read_text())
fields = json.loads((DATA / 'sports.json').read_text())
west_field = next(f for f in fields if f['id'] == 'west-track')
infrastructure = json.loads((DATA / 'infrastructure.json').read_text())
surroundings = json.loads((DATA / 'surroundings.json').read_text())
basketball = json.loads((DATA / 'basketball.json').read_text())
campus_roads = json.loads((DATA / 'campus-roads.json').read_text())
sites = json.loads((DATA / 'sites.json').read_text())
pavings = json.loads((DATA / 'pavings.json').read_text())
from foundation_contract import load_foundations

foundations = load_foundations(ROOT)
from mapped_canopy_data import check_prepared_mapped_canopies

check_prepared_mapped_canopies(buildings)
from stair_tower_data import check_prepared_stair_towers

check_prepared_stair_towers(buildings)
from low_planting_contract import load_prepared
from public_data_fields import without_documentation

low_plantings = load_prepared(ROOT)
# The pure hash is duplicated here to keep Blender independent of Shapely.
paving_context = [surfaces, infrastructure, surroundings, campus_roads, sites]
if (
    pavings['contextRevision']
    != hashlib.sha256(
        json.dumps(paving_context, sort_keys=True, separators=(',', ':')).encode()
    ).hexdigest()
):
    raise RuntimeError('Paving context is stale; run paving preparation')
shores = json.loads((DATA / 'shores.json').read_text())
shore_context = {
    'surfaces': surfaces,
    'roads': campus_roads,
    'surroundings': surroundings,
    'sites': sites,
    'infrastructure': infrastructure,
    'buildings': [[b['id'], b['polygons']] for b in survey_buildings],
}
if (
    shores['contextRevision']
    != hashlib.sha256(
        json.dumps(shore_context, sort_keys=True, separators=(',', ':')).encode()
    ).hexdigest()
):
    raise RuntimeError('Shore road/building context is stale; run shore preparation')
for shore in shores['shores']:
    water = next((s for s in surfaces if s['id'] == shore['waterId']), None)
    if (
        not water
        or shore['shorelineRevision']
        != hashlib.sha256(
            json.dumps(water['vertices'], separators=(',', ':')).encode()
        ).hexdigest()
        or shore['waterLevel'] != water['waterLevel']
    ):
        raise RuntimeError('Shore water boundary/level is stale; run shore preparation')
if (
    sites['roadRevision']
    != hashlib.sha256(
        json.dumps(campus_roads['layers'], separators=(',', ':')).encode()
    ).hexdigest()
):
    raise RuntimeError('Site road boundary is stale; run the full data preparation')
for site in sites['sites']:
    building = next(b for b in buildings if b['id'] == site['buildingId'])
    if site.get('type') == 'forecourt-paths':
        config = next(
            s
            for s in json.loads((ROOT / 'data/site-overrides.json').read_text())[
                'sites'
            ]
            if s['id'] == site['id']
        )
        index, target = next(
            (i, s) for i, s in enumerate(surfaces) if s['id'] == site['surfaceId']
        )
        target = {
            **target,
            **infrastructure['surfaceOverrides'].get(str(index), {}),
            **surroundings['surfaceOverrides'].get(str(index), {}),
            **campus_roads['surfaceOverrides'].get(str(index), {}),
        }
        paving = next(
            p for p in pavings['pavings'] if p['surfaceId'] == site['surfaceId']
        )
        # Public exports omit evidence/notes; compare the geometry contract,
        # otherwise a valid exported site falsely requires data preparation.
        prepared = without_documentation(site)
        if (
            any(prepared.get(k) != v for k, v in without_documentation(config).items())
            or site['footprintRevision']
            != hashlib.sha256(
                json.dumps(building['polygons'], separators=(',', ':')).encode()
            ).hexdigest()
            or site['surfaceRevision']
            != hashlib.sha256(
                json.dumps(target, sort_keys=True, separators=(',', ':')).encode()
            ).hexdigest()
            or site['surfaceOffset'] != paving.get('groundedService', {}).get('offset')
        ):
            raise RuntimeError('Forecourt path context is stale; run site preparation')
        continue
    if site.get('type') == 'courtyard-paving':
        if connection := site.get('stairConnection'):
            target = next(
                (b for b in buildings if b['id'] == connection['buildingId']), None
            )
            stair = target.get('form', {}).get('stairTower', {}) if target else {}
            if (
                connection['stairGeometryRevision'] != stair.get('geometryRevision')
                or connection['hostCenter'] != stair.get('hostCenter')
                or connection['platformOffset']
                != stair.get('config', {}).get('baseHeight')
            ):
                raise RuntimeError(
                    'Courtyard stair connection is stale; run site preparation'
                )
        revisions = {
            site['buildingId']: site['footprintRevision'],
            **site['contextRevisions'],
        }
        if connection:
            revisions[connection['buildingId']] = connection['footprintRevision']
        for ident, revision in revisions.items():
            other = next((b for b in buildings if b['id'] == ident), None)
            if (
                not other
                or revision
                != hashlib.sha256(
                    json.dumps(other['polygons'], separators=(',', ':')).encode()
                ).hexdigest()
            ):
                raise RuntimeError(
                    'Courtyard building anchors are stale; run site preparation'
                )
        continue
    if site.get('type') == 'gallery-apron':
        facade = next(
            (
                f
                for f in building.get('form', {}).get('facades', [])
                if all(f.get(k) == v for k, v in site['facade'].items())
            ),
            None,
        )
        if (
            site['footprintRevision']
            != hashlib.sha256(
                json.dumps(building['polygons'], separators=(',', ':')).encode()
            ).hexdigest()
            or facade != site['resolvedFacade']
        ):
            raise RuntimeError('Gallery apron facade is stale; run site preparation')
        if site['origin'] != [
            (a + b) / 2 for a, b in zip(facade['start'], facade['end'])
        ] or site['angle'] != -math.atan2(*facade['normal']):
            raise RuntimeError('Gallery apron frame is stale; run site preparation')
        continue
    if site.get('type') in (
        'side-connection',
        'front-connection',
        'terraced-stair-connection',
        'entry-apron',
        'canopy-connection',
    ):
        if site['type'] == 'terraced-stair-connection':
            stairs = building.get('form', {}).get('terracedStairs')
            entry = {'terracedStairs': stairs}
            origin = stairs['center'] if stairs else None
            angle = (
                math.atan2(stairs['tangent'][1], stairs['tangent'][0])
                if stairs
                else None
            )
        else:
            entry = next(
                (
                    e
                    for e in building.get('form', {}).get('entrances', [])
                    if e['id'] == site['entranceId']
                ),
                None,
            )
            origin = entry['center'] if entry else None
            angle = -math.radians(entry['bearing']) if entry else None
        if (
            site['footprintRevision']
            != hashlib.sha256(
                json.dumps(building['polygons'], separators=(',', ':')).encode()
            ).hexdigest()
            or site['entry'] != entry
            or site['origin'] != origin
            or site['angle'] != angle
        ):
            raise RuntimeError('Connection entrance is stale; run site preparation')
        if site.get('type') in ('entry-apron', 'canopy-connection'):
            continue
        index, target = next(
            (i, s) for i, s in enumerate(surfaces) if s['id'] == site['surfaceId']
        )
        target = {
            **target,
            **infrastructure['surfaceOverrides'].get(str(index), {}),
            **surroundings['surfaceOverrides'].get(str(index), {}),
            **campus_roads['surfaceOverrides'].get(str(index), {}),
        }
        if (
            hashlib.sha256(
                json.dumps(target, separators=(',', ':'), sort_keys=True).encode()
            ).hexdigest()
            != site['surfaceRevision']
        ):
            raise RuntimeError('Connection surface is stale; run site preparation')
        continue
    if site.get('type') == 'recessed-entry-ground':
        entry = next(
            (
                e
                for e in building.get('form', {}).get('entrances', [])
                if e['id'] == site['entranceId']
            ),
            None,
        )
        if (
            site['entry'] != entry
            or site['buildingCenter'] != building['center']
            or 'buildingElevation' in site
            or site['footprintRevision']
            != hashlib.sha256(
                json.dumps(building['polygons'], separators=(',', ':')).encode()
            ).hexdigest()
        ):
            raise RuntimeError('Recessed entry ground is stale; run site preparation')
        continue
    e = building['architecture']
    if (
        site['footprintRevision']
        != hashlib.sha256(
            json.dumps(building['polygons'], separators=(',', ':')).encode()
        ).hexdigest()
        or site['entry'] != e['northEntry']
        or site['origin'] != e['origin']
        or site['angle'] != e['angle']
    ):
        raise RuntimeError(
            'Site entrance anchors are stale; run the full data preparation'
        )
bridge_by_id = {b['id']: b for b in infrastructure['bridges']}
for join in campus_roads['bridgeJoins']:
    bridge_by_id[join['bridgeId']]['joinTrim'] = join['trim']
lake_by_id = {b['id']: b for b in infrastructure['lakeBridges']}
correct_bridge_water_levels(infrastructure)
for name, color, rough, metal in [
    ('asphalt', '#626664', 0.97, 0),
    ('pavingRed', '#b97865', 0.93, 0),
    ('tactile', '#d6b663', 0.95, 0),
    ('curb', '#c7c9bd', 0.86, 0),
    ('roadWhite', '#f0ecda', 0.92, 0),
    ('roadYellow', '#e5c266', 0.92, 0),
    ('wallStone', '#d6c8aa', 0.9, 0),
    ('fenceIron', '#343e3d', 0.63, 0.4),
    ('lampMetal', '#929f9e', 0.48, 0.5),
    ('lampGlass', '#e7e8cf', 0.25, 0.15),
    ('bridgeConcrete', '#afb2a6', 0.91, 0),
    ('bridgeEdge', '#c7c9bd', 0.86, 0),
    ('bridgeJoint', '#525b59', 0.95, 0),
    ('drainStone', '#bfc0b3', 0.94, 0),
    ('kerbTactile', '#b8b7ac', 0.94, 0),
]:
    C[name] = material(name, rgb(color), rough, metal)
for name, color in [
    ('track', '#ba563f'),
    ('trackAlt', '#b7543e'),
    ('trackApron', '#a9513e'),
    ('fieldGreen', '#3d8650'),
    ('fieldStripe', '#458f57'),
    ('sportWhite', '#f5f3e7'),
    ('goalNet', '#c1cabb'),
    ('seatYellow', '#c9d92f'),
    ('seatGreen', '#6dbe33'),
    ('seatBlue', '#5cbdca'),
]:
    C[name] = material(name, rgb(color), 0.92, 0)
for name, color, rough, metal in [
    ('gateStone', '#d7d0bf', 0.84, 0),
    ('gateTrim', '#e4ddca', 0.8, 0),
    ('gateJoint', '#a9a18f', 0.95, 0),
    ('gateRecess', '#b7ae9b', 0.92, 0),
    ('gateRed', '#872e35', 0.48, 0.12),
    ('gateFlower', '#c25283', 0.9, 0),
]:
    C[name] = material(name, rgb(color), rough, metal)
for name, color, rough, metal in [
    ('libraryStone', '#c6b9a7', 0.8, 0),
    ('libraryTrim', '#e5e3d8', 0.7, 0),
    ('libraryGlass', '#4b9ea9', 0.25, 0.32),
    ('libraryMullion', '#536d72', 0.5, 0.35),
    ('libraryInk', '#283d62', 0.6, 0.1),
    ('residenceStone', '#cbbbaf', 0.86, 0),
    ('residencePodium', '#6f7a7a', 0.78, 0),
    ('residenceGlass', '#7c9fae', 0.26, 0.32),
]:
    C[name] = material(name, rgb(color), rough, metal)
for name, color, rough, metal in [
    ('timeSilver', '#e1e5e6', 0.19, 0.96),
    ('timeLetter', '#c6b582', 0.6, 0.5),
    ('timeLight', '#bcd8e6', 0.25, 0.2),
]:
    C[name] = material(name, rgb(color), rough, metal)
for name, color, rough, metal in [
    ('tenWall', '#e1c7b3', 0.88, 0),
    ('tenTrim', '#e8e7de', 0.8, 0),
    ('tenGlass', '#527d88', 0.24, 0.28),
]:
    C[name] = material(name, rgb(color), rough, metal)
for name, color, rough, metal in [
    ('courtGreen', '#347e69', 0.92, 0),
    ('courtKey', '#bd6447', 0.92, 0),
    ('courtApron', '#47746a', 0.95, 0),
    ('courtFrame', '#246752', 0.57, 0.24),
    ('courtMetal', '#879593', 0.47, 0.55),
    ('courtOrange', '#e5762c', 0.56, 0.2),
    ('courtGlass', '#a7c7c6', 0.20, 0.05),
]:
    C[name] = material(name, rgb(color), rough, metal)
for name, color, rough, metal in [
    ('huicuiWall', '#c7b49b', 0.86, 0),
    ('huicuiTrim', '#e0d8c8', 0.78, 0),
    ('huicuiGlass', '#54747d', 0.24, 0.3),
    ('huicuiFrame', '#555c5d', 0.50, 0.3),
]:
    C[name] = material(name, rgb(color), rough, metal)
from student_center import student_center_materials

student_center_materials(C)
# Pack the original authored JPEGs into both the editable scene and the GLBs.
texture_dir = ROOT / 'blender/textures'
for name in [
    'stone',
    'grass',
    'green',
    'road',
    'path',
    'paleRoof',
    'slate',
    'sport',
    'pitch',
    'asphalt',
]:
    mat = MATERIALS[C[name]]
    image = bpy.data.images.load(str(texture_dir / (name + '.jpg')))
    image.name = '自制-' + name
    image.pack()
    node = mat.node_tree.nodes.new('ShaderNodeTexImage')
    node.image = image
    node.extension = 'REPEAT'
    mat.node_tree.links.new(
        node.outputs['Color'],
        mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'],
    )
# Modest near-view variation remains an explicitly estimated facade treatment.
ensure_building_finishes(C)
from south_gate_site import ensure_materials, repair_roads

ensure_materials(C)
cols = terrain['cols']
rows = terrain['rows']
xmin, ymin, xmax, ymax = terrain['bounds']
hh = terrain['heights']


from civil_forecourt_grade import building_datum, grade_forecourt, load_grade
from civil_platform_grade import DATUM as PLATFORM_DATUM
from civil_platform_grade import FEATURE as PLATFORM_FEATURE
from civil_platform_grade import add_repairs as close_platform_seams
from civil_platform_grade import apply as grade_civil_platform
from civil_west_lane import APARTMENT as WEST_LANE_APARTMENT
from civil_west_lane import DATUM as WEST_LANE_DATUM
from civil_west_lane import (
    build_civil_west_lane,
    finalize_south_road,
    grade_civil_west_walk,
)
from east_gate_grade import BUILDING_DATUM
from east_gate_grade import apply as grade_east_gate
from materials_civil_lanes import CIVIL, CIVIL_SHIFT, build_materials_civil_lanes
from terrain_elevation import make_elevation

elevation = make_elevation(terrain)
civil_grade = load_grade(ROOT)


def building_elevation(b):
    if b['id'] in BUILDING_DATUM:
        return BUILDING_DATUM[b['id']]
    if b['id'] == PLATFORM_FEATURE:
        return PLATFORM_DATUM
    if b.get('customModel') == 'west-market':
        return MARKET_DATUM
    # Street views put the block level with the lane and the south road.
    if b['id'] == WEST_LANE_APARTMENT:
        return WEST_LANE_DATUM
    if b['id'] == campus_hospital.FEATURE:
        return b['elevation']
    if b.get('customModel') == 'north-campus' or b['id'] == student_residences.EAST_12:
        return b['elevation']
    datum = building_datum(
        b,
        elevation(
            *b.get('form', {}).get('stairTower', {}).get('hostCenter', b['center'])
        ),
        civil_grade,
    )
    return datum + CIVIL_SHIFT if b['id'] == CIVIL else datum


def generic(b, detail):
    if b['id'] == campus_hospital.FEATURE:
        return campus_hospital.build(b, C, detail, hospital_elevation)
    if b.get('customModel') == 'west-market':
        return market_building(b['id'], detail)
    if b.get('customModel') == 'north-campus':
        from north_campus import building_model

        return building_model(b, C, detail)
    m = Mesh()
    h = b['height']
    cx, cy = b['center']
    z = building_elevation(b)
    if b['id'] == 'way/948683815':
        return west_stand(b, z, C, detail, west_field)
    if b['tags'].get('memorial') == 'column':
        if b['id'] in {'way/1502374566', 'way/1502374567'}:
            from inner_gate_columns import inner_column

            return inner_column(b, z, C, detail)
        # The four mapped historic inner-gate piers are monuments, not windowed houses.
        x0, y0, x1, y1 = b['bounds']
        w = x1 - x0
        d = y1 - y0
        stone = C['gateStone']
        trim = C['gateTrim']
        m.box(cx, cy, z + 0.25, w + 0.35, d + 0.35, 0.5, trim)
        m.box(cx, cy, z + h * 0.43, w * 0.80, d * 0.80, h * 0.74, stone)
        for zz, scale, hh in [
            (h * 0.10, 1, 0.22),
            (h * 0.76, 1.04, 0.18),
            (h * 0.87, 1.15, h * 0.20),
            (h * 0.99, 1.3, 0.18),
        ]:
            m.box(cx, cy, z + zz, w * scale, d * scale, hh, trim)
        for sy in [-1, 1]:
            for i in range(9):
                m.box(
                    cx + (i - 4) * w * 0.072,
                    cy + sy * d * 0.408,
                    z + h * 0.42,
                    0.035,
                    0.045,
                    h * 0.61,
                    trim,
                )
            if detail:
                for i in range(5):
                    m.ellipsoid(
                        cx + (i - 2) * w * 0.19,
                        cy + sy * d * 0.59,
                        z + h * 0.86,
                        w * 0.085,
                        0.10,
                        h * 0.072,
                        stone,
                        8,
                        5,
                    )
        for sx in [-1, 1]:
            for i in range(9):
                m.box(
                    cx + sx * w * 0.408,
                    cy + (i - 4) * d * 0.072,
                    z + h * 0.42,
                    0.045,
                    0.035,
                    h * 0.61,
                    trim,
                )
        m.roof(cx, cy, z + h + 0.08, w * 1.4, d * 1.4, 0.35, stone)
        return m
    return building_mesh(b, z, C, detail)


base = {k: Mesh() for k in ['terrain', 'roads', 'water', 'green', 'sports']}
from east_north_fields import site_meshes as east_field_meshes
from north_campus import site_models

base.update(east_field_meshes(elevation, C))

north_data = json.loads((DATA / 'north-campus.json').read_text())
north_replaced = set(north_data['replacedSurfaceIds'])
for key, mesh in site_models(north_data, C, elevation).items():
    base[key] = mesh
paving_originals = {}
paving_ids = {p['surfaceId'] for p in pavings['pavings']}
cut_cells = set(infrastructure['terrainCells']) | set(basketball['terrainCells'])
for j in range(rows - 1):
    for i in range(cols - 1):
        if j * (cols - 1) + i in cut_cells:
            continue
        pts = []
        for ii, jj in [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]:
            x = xmin + (xmax - xmin) * ii / (cols - 1)
            y = ymin + (ymax - ymin) * jj / (rows - 1)
            pts.append((x, y, hh[jj * cols + ii]))
        base['terrain'].face(pts, C['grass'])
for patch in infrastructure['terrainPatch'] + basketball['terrainPatch']:
    for i in range(0, len(patch['triangles']), 3):
        base['terrain'].face(
            [patch['vertices'][k] for k in patch['triangles'][i : i + 3]], C['grass']
        )
west_basketball = next(
    b for b in basketball['banks'] if b['id'] == 'basketball-bank-897194442'
)
west_banks = load_banks(surfaces, west_basketball)
west_court_ids = {f'way/{i}' for _, ids in BANKS for i in ids}
garden_path_ids = replaced_surface_ids()
garden_walks = walks()
correct_water_level(surfaces)
from lakes_east_bank import grade_banks, lower_water_levels

lower_water_levels(surfaces, base['terrain'])
import campus_road_cleanup

for si, original in enumerate(surfaces):
    if (
        original.get('suppressed')
        or original['id'] == 'way/974196230'  # Covered by way/760167440.
        or original['id'] in north_replaced
        or original['id'] in west_court_ids
        or original['id'] in garden_path_ids
    ):
        continue
    s = original
    if s['id'] in infrastructure['replaceSurfaceIds']:
        continue
    if str(si) in infrastructure['surfaceOverrides']:
        s = {**s, **infrastructure['surfaceOverrides'][str(si)]}
    if str(si) in surroundings['surfaceOverrides']:
        s = {**s, **surroundings['surfaceOverrides'][str(si)]}
    if str(si) in campus_roads['surfaceOverrides']:
        s = {**s, **campus_roads['surfaceOverrides'][str(si)]}
    if str(si) in sites['surfaceOverrides']:
        s = {**s, **sites['surfaceOverrides'][str(si)]}
    if not s['vertices']:
        continue
    if s['id'] in [field['osmId'] for field in fields] or s['id'] in [
        court['osmId'] for court in basketball['courts']
    ]:
        continue
    kind = s['kind']
    verts = s['vertices']
    tri = s['triangles']
    if s['id'] == 'way/759187867':
        verts, tri = campus_road_cleanup.approaches()
    mat = (
        C['water']
        if kind == 'water'
        else C['sport']
        if kind == 'sports'
        else C['green']
        if kind == 'green'
        else C['path']
        if s['tags'].get('highway') in ('path', 'footway', 'steps', 'pedestrian')
        else C['road']
    )
    if kind == 'sports' and s['tags'].get('sport') in ('soccer', 'tennis'):
        mat = C['pitch']
    layer = 'sports' if kind == 'sports' else kind
    if layer not in base:
        continue
    target_mesh = (
        paving_originals.setdefault(s['id'], Mesh())
        if s['id'] in paving_ids
        else base[layer]
    )
    zwater = s.get(
        'waterLevel', sum(elevation(x, y) for x, y in verts) / len(verts) + 0.12
    )

    def drape(points, depth=0):
        # Long OSM edges must be tessellated to follow the DEM, especially roads and shores.
        limit = 28
        if kind == 'green' and crosses_walk(points, garden_walks):
            # The garden slabs sit only 0.10 m above the draped lawn, so the lawn
            # under them has to follow the DEM much more closely.
            limit = WALK_STEP
        if (
            kind != 'water'
            and depth < 7
            and max(math.dist(a, b) for a, b in zip(points, points[1:] + points[:1]))
            > limit
        ):
            a, b, c = points
            ab = tuple((a[k] + b[k]) / 2 for k in range(2))
            bc = tuple((b[k] + c[k]) / 2 for k in range(2))
            ca = tuple((c[k] + a[k]) / 2 for k in range(2))
            for piece in [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]:
                drape(piece, depth + 1)
        else:
            target_mesh.face(
                [
                    (
                        p[0],
                        p[1],
                        zwater
                        if kind == 'water'
                        else elevation(*p) + (0.40 if kind == 'roads' else 0.26),
                    )
                    for p in points
                ],
                mat,
            )

    for i in range(0, len(tri), 3):
        drape([verts[k] for k in tri[i : i + 3]])
    if kind == 'sports' and s['tags'].get('sport') in ('soccer', 'tennis'):
        vx = [v[0] for v in verts]
        vy = [v[1] for v in verts]
        x0, x1 = min(vx) + 1, max(vx) - 1
        y0, y1 = min(vy) + 1, max(vy) - 1
        if x1 - x0 > 8 and y1 - y0 > 12:
            for a, b in [
                ((x0, y0), (x1, y0)),
                ((x1, y0), (x1, y1)),
                ((x1, y1), (x0, y1)),
                ((x0, y1), (x0, y0)),
                ((x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)),
            ]:
                base[layer].line(
                    (*a, elevation(*a) + 0.2),
                    (*b, elevation(*b) + 0.2),
                    0.10,
                    C['white'],
                    4,
                )
from surroundings import surroundings_mesh

base['roads'].extend(surroundings_mesh(surroundings, C, elevation, base['terrain']))
base['roads'].extend(surroundings_mesh(campus_roads, C, elevation, base['terrain']))
base['terrain'], base['roads'] = grade_forecourt(
    base['terrain'], base['roads'], civil_grade
)
from paving_geometry import build_pavings

# Grounded service roads must be repaired before their doorway/stair aprons
# sample the road. Merge repaired surfaces and their contact strips into roads
# so subsequent site clipping operates on the actual final road plane.
early_pavings = [p for p in pavings['pavings'] if 'groundedService' in p]
base['terrain'], base['roads'], early_meshes, early_report = build_pavings(
    {'pavings': early_pavings}, C, base['terrain'], base['roads'], paving_originals
)
for mesh in early_meshes.values():
    base['roads'].extend(mesh)
from site_geometry import build_sites, site_properties

base['terrain'], base['roads'], site_meshes, site_report = build_sites(
    sites, C, elevation, base['terrain'], base['roads']
)
base.update(site_meshes)
(REPORTS / 'site-build.json').write_text(
    json.dumps(site_report, ensure_ascii=False, indent=2) + '\n'
)
base['terrain'], base['roads'], paving_meshes, paving_report = build_pavings(
    {'pavings': [p for p in pavings['pavings'] if 'groundedService' not in p]},
    C,
    base['terrain'],
    base['roads'],
    paving_originals,
)
paving_report = early_report + paving_report
base.update(paving_meshes)
(REPORTS / 'paving-build.json').write_text(
    json.dumps(paving_report, ensure_ascii=False, indent=2) + '\n'
)
from shore_geometry import build_shores

base['terrain'], base['green'], shore_meshes, shore_report = build_shores(
    shores, C, base['terrain'], base['green']
)
base.update(shore_meshes)
from lakes_east import apply_lakes as apply_east_lakes
from lakes_north import apply_lakes as apply_north_lakes
from lakes_west import apply_lakes as apply_west_lakes

apply_north_lakes(base, surfaces, C)
apply_east_lakes(base, surfaces, C)
grade_banks(base, surfaces)
apply_west_lakes(base, surfaces, C)

from foundation_geometry import build_foundations

base['terrain'], base['roads'], foundation_report = build_foundations(
    foundations, base['terrain'], base['roads']
)
(REPORTS / 'foundation-build.json').write_text(
    json.dumps(foundation_report, ensure_ascii=False, indent=2) + '\n'
)
from service_road_geometry import build_service_road

service_road_report = []
for foundation in foundations['foundations']:
    if foundation.get('groundedServiceRoad'):
        base['roads'], report = build_service_road(
            foundation['groundedServiceRoad'], C, base['terrain'], base['roads']
        )
        service_road_report.append(report)
(REPORTS / 'service-road-build.json').write_text(
    json.dumps(service_road_report, ensure_ascii=False, indent=2) + '\n'
)
from road_landing_contract import load_landings
from road_landing_geometry import build_landings

road_landings = load_landings(
    ROOT, building_elevation=lambda b: round(building_elevation(b), 2)
)
base['roads'], road_landing_report = build_landings(
    road_landings, base['roads'], base['terrain'], C['road']
)
(REPORTS / 'road-landing-build.json').write_text(
    json.dumps(road_landing_report, ensure_ascii=False, indent=2) + '\n'
)
base['terrain'].ground_uv_bounds = [
    [v + (-1 if i < 2 else 1) for i, v in enumerate(p['bounds'])]
    for p in pavings['pavings']
] + [
    s['gradingBounds']
    for s in sites['sites']
    if s.get('type')
    in (
        'side-connection',
        'front-connection',
        'terraced-stair-connection',
        'entry-apron',
        'gallery-apron',
        'canopy-connection',
    )
]
base['terrain'].ground_uv_bounds.extend(r['bounds'] for r in foundations['foundations'])
(REPORTS / 'shore-build.json').write_text(
    json.dumps(shore_report, ensure_ascii=False, indent=2) + '\n'
)
print('Ground assembled', flush=True)
infra_near = {}
for chunk in infrastructure['chunks']:
    key = chunk['id']
    build = lambda detail: (
        road_chunk(chunk, C, detail)
        if chunk['kind'] == 'corridor'
        else lake_bridge(lake_by_id[chunk['bridgeId']], C, detail, lake_by_id)
    )
    base[key] = build(False)
    bocui_verges.apply(key, base[key], C)
    if not BASE_ONLY:
        high = build(True)
        bocui_verges.apply(key, high, C)
        infra_near[key] = high
        if (
            chunk['kind'] == 'lake'
            and lake_by_id[chunk['bridgeId']]['osmId'] in EAST_LAKE_CROSSINGS
        ):
            # Include the shore ramps in the near-model streaming envelope.
            xs, ys, _ = zip(*high.v)
            chunk['bounds'] = [min(xs), min(ys), max(xs), max(ys)]
        high.object(
            ('农院路 · 路段 ' if chunk['kind'] == 'corridor' else '跨水桥 · ') + key,
            GROUND,
            {
                'layer': 'roads',
                'infrastructureId': key,
                'precision': 'OSM 位置；路幅、细部及配置按参考资料估算',
            },
        )
# After the lake bridges, so the balustrade and the lamps can stop at their decks.
add_biyun_lake(base, C, surfaces)
for b in infrastructure['bridges']:
    base['infra-approach-' + b['id']] = approaches(b, C)
from bridge_joins import bridge_join_mesh

for join in campus_roads['bridgeJoins']:
    base['infra-approach-' + join['bridgeId']].extend(
        bridge_join_mesh(join, C, elevation, base['terrain'])
    )
from road_display_cleanup import load_cuts, trim_mesh

base['sports'], surface_display_report = trim_mesh(
    base['sports'], load_cuts(ROOT, filename='surface-display-cleanup.json')
)
if not BASE_ONLY:
    base['sports'].object('其他运动场地', GROUND, {'layer': 'sports'})
for field in fields:
    mesh = athletics(field, C)
    if not BASE_ONLY:
        mesh.object(
            field['name'],
            GROUND,
            {
                'layer': 'sports',
                'featureId': field['osmId'],
                'sportsId': field['id'],
                'precision': field['precision'],
            },
        )
    # Separate nodes bound Draco quantization to ~180 meters instead of the
    # campus-wide sports extent; paint stays distinct at 16 bits without bloat.
    base['sports-' + field['id']] = mesh
from basketball import bank_model, bank_paving, court_model

for bank in basketball['banks']:
    base[bank['id']] = bank_model(bank, basketball['courts'], C, False)
    if not BASE_ONLY:
        bank_paving(bank, C).object(
            bank['id'] + '-paving',
            GROUND,
            {'layer': 'sports', 'basketballBank': bank['id']},
        )
if not BASE_ONLY:
    for court in basketball['courts']:
        obj = court_model(court, C).object(
            court['id'],
            GROUND,
            {
                'layer': 'sports',
                'featureId': court['osmId'] or court['id'],
                'precision': court['precision'],
                'basketballCourt': court['id'],
            },
        )
        compact_source(obj)
# Surveyed residences stream individually. Other buildings share 360 m cells.
# Base nodes use the same key, so each near chunk replaces exactly its own low LOD.
near = {}
chunkbounds = {}
bylandmark = {b['landmark']: b for b in buildings if b['landmark']}
tree_obstacles = []


hospital = next(b for b in buildings if b['id'] == campus_hospital.FEATURE)
hospital_elevation = hospital_ground(base['terrain'], hospital['modelBounds'])

for index, b in enumerate(buildings):
    z = building_elevation(b)
    b['elevation'] = round(z, 2)
    zone = 'north' if b['center'][1] > 200 else 'west' if b['center'][0] < 0 else 'east'
    b['zone'] = zone
    if b['landmark']:
        l = next(l for l in landmarks if l['id'] == b['landmark'])
        high = landmark(l, b, z, C, True)
        tree_obstacles.append((b['id'], 'near', high))
        if not BASE_ONLY:
            obj = high.object(
                l['name'],
                SOURCE,
                {
                    'featureId': b['id'],
                    'landmark': l['id'],
                    'layer': 'buildings',
                    'sourceUrl': b['sourceUrl'],
                },
            )
            if l['id'] == 'huicui':
                obj['customModel'] = 'huicui'
                obj['precision'] = b['architecture']['precision']
                compact_source(obj)
        l['elevation'] = round(z, 2)
        l['zone'] = zone
    else:
        key = b['chunk']
        if key not in near:
            near[key] = Mesh()
            base[key] = Mesh()
            chunkbounds[key] = [math.inf, math.inf, -math.inf, -math.inf]
        low = generic(b, False)
        high = generic(b, True)
        base[key].extend(low)
        tree_obstacles.extend([(b['id'], 'base', low), (b['id'], 'near', high)])
        bounds = chunkbounds[key]
        margin = 0 if b['id'] in student_residences.IDS else 2
        for k in range(2):
            bounds[k] = min(bounds[k], b['bounds'][k] - margin)
            bounds[k + 2] = max(bounds[k + 2], b['bounds'][k + 2] + margin)
        if b['id'] == campus_hospital.FEATURE:
            for k in range(2):
                bounds[k] = min(bounds[k], b['modelBounds'][k])
                bounds[k + 2] = max(bounds[k + 2], b['modelBounds'][k + 2])
        if b.get('id') == west_field['standOsmId']:
            # The two seating wings extend beyond the mapped canopy.
            bounds[1] = min(bounds[1], min(v[1] for v in high.v))
            bounds[3] = max(bounds[3], max(v[1] for v in high.v))
        if not BASE_ONLY:
            near[key].extend(high)
            obj = high.object(
                b['name'],
                SOURCE,
                {
                    'featureId': b['id'],
                    'chunk': key,
                    'layer': 'buildings',
                    'sourceUrl': b['sourceUrl'],
                },
            )
            if b['id'] == campus_hospital.FEATURE:
                obj['modelId'] = obj['customModel'] = b['customModel']
            if b.get('form'):
                obj['archetype'] = b['form']['archetype']
                if 'roofBasis' in b:
                    obj['roofBasis'] = b['roofBasis']
                compact_form_source(obj)
            elif b['id'] in SURVEYED:
                compact_form_source(obj)
    if index % 100 == 0:
        print('Buildings', index, '/', len(buildings), flush=True)
for l in landmarks:
    if l.get('placeKind') == 'bridge':
        b = bridge_by_id[l['id']]
        l['elevation'] = b['floorElevation']
        l['zone'] = 'roads'
        base['landmark-' + l['id']] = bridge(b, C, False)
        if not BASE_ONLY:
            bridge(b, C, True).object(
                l['name'],
                GROUND,
                {
                    'featureId': b['osmId'],
                    'landmark': l['id'],
                    'layer': 'roads',
                    'sourceUrl': b['sourceUrl'],
                },
            )
        continue
    z = elevation(*l['center'])
    l['elevation'] = round(z, 2)
    if l['id'] not in bylandmark:
        l['zone'] = 'west' if l['center'][0] < 0 else 'east'
        high = landmark(l, None, z, C, True)
        tree_obstacles.append((l.get('osmId', l['id']), 'near', high))
        if not BASE_ONLY:
            high.object(
                l['name'],
                SOURCE,
                {
                    'featureId': l.get('osmId', l['id']),
                    'landmark': l['id'],
                    'layer': 'buildings',
                    'sourceUrl': l['sourceUrl'],
                },
            )
    base['landmark-' + l['id']] = landmark(l, bylandmark.get(l['id']), z, C, False)
    tree_obstacles.append(
        (
            bylandmark[l['id']]['id']
            if l['id'] in bylandmark
            else l.get('osmId', l['id']),
            'base',
            base['landmark-' + l['id']],
        )
    )
# Photo-based south-gate split carriageways, bounded independently of the gate.
gate_site = next(l for l in landmarks if l['id'] == 'south-gate')
gx0, gy0, gx1, gy1 = gate_site['bounds']
base['roads'] = repair_roads(base['roads'], (gx0 + gx1) / 2, (gy0 + gy1) / 2, C)
# Reusable tree templates; linked copies keep the Blender source small.
from low_planting import hedge_mesh

for planting in low_plantings:
    base['vegetation-low-' + planting['id']] = hedge_mesh(
        planting, base['terrain'].v, base['terrain'].f, C
    )
from field_tree_review import reviewed_field_positions
from tree_layout import ground_tree_rows
from vegetation import tree_templates
from vegetation_layout import tree_rotation, tree_scale

excluded_fields, retained_fields = reviewed_field_positions(ROOT)
trees = [row for row in trees if tuple(row[:2]) not in excluded_fields]
garden_profile = json.loads((ROOT / 'data/office-garden.json').read_text())
trees = ground_tree_rows(trees, base['terrain'].v, base['terrain'].f)
templates = tree_templates(C, PLANTS, True)
low_templates = tree_templates(C, PLANTS, False)
from tree_clearance import filter_building_collisions

trees, tree_clearance = filter_building_collisions(
    trees, {'near': templates, 'base': low_templates}, tree_obstacles
)
if not retained_fields <= {tuple(row[:2]) for row in trees}:
    raise ValueError('Reviewed field-edge trees missing after building clearance')
del tree_obstacles
from tree_terrain_changes import apply_tree_heights, tree_surface_heights

# The trees are grounded on the terrain as it stands here, so the reference
# surface has to be sampled before any later pass regrades the ground.
previous_surface = tree_surface_heights(trees, base['terrain'])
(DATA / 'vegetation.json').write_text(json.dumps(trees, separators=(',', ':')) + '\n')
for filename in ['overview.json', 'vegetation-zones.json']:
    record = json.loads((DATA / filename).read_text())
    record['trees'] = len(trees)
    if filename == 'vegetation-zones.json':
        record['modelBuildingClearance'] = {
            'retainedTrees': len(trees),
            'clearanceMeters': tree_clearance['clearanceMeters'],
            'method': tree_clearance['method'],
        }
    (DATA / filename).write_text(
        json.dumps(record, ensure_ascii=False, separators=(',', ':')) + '\n'
    )
(REPORTS / 'tree-building-clearance.json').write_text(
    json.dumps(tree_clearance, ensure_ascii=False, indent=2) + '\n'
)
print(
    'Tree building clearance',
    tree_clearance['inputTrees'],
    '->',
    len(trees),
    flush=True,
)
for i, (x, y, h, t, z) in enumerate([] if BASE_ONLY else trees):
    o = bpy.data.objects.new(f'树木示意-{i:04}', templates[t].data)
    PLANTS.objects.link(o)
    o.location = (x, y, z)
    o.scale = tree_scale(x, y, h)
    o.rotation_euler.z = tree_rotation(x, y)
for t in templates:
    t.hide_render = True
    t.hide_set(True)
from north_underpass import cut_meshes, road_height_sampler, upper_road_model

base['north-campus-roads'].extend(
    upper_road_model(
        north_data['underpass'], C, road_height_sampler(base['roads'], elevation)
    )
)
cut_meshes(base, north_data['underpass'])
from west22_ground import bed_surface

base['terrain'] = bed_surface(base['terrain'], is_road=False)
base['roads'] = bed_surface(base['roads'], is_road=True)
base['terrain'] = market_ground(base['terrain'])
base['roads'] = market_ground(base['roads'], clearance=0.02)

base['roads'], road_display_report = trim_mesh(base['roads'], load_cuts(ROOT))
from road_surface_clearance import load_repairs, repair_clearance
from site_geometry import mesh_triangles

base['roads'], road_clearance_report = repair_clearance(
    base['roads'],
    base['terrain'],
    C,
    load_repairs(ROOT),
    rendered_faces=[face for face, _ in mesh_triangles(base['terrain'])],
)
from computer_site import computer_forecourt

base['terrain'], base['site-computer-north'] = computer_forecourt(
    base['terrain'], base['roads'], C
)
from electrical_forecourt import electrical_approaches

electrical_datum = next(b['elevation'] for b in buildings if b['id'] == 'way/759096561')
base['terrain'], base['site-electrical-entrances'] = electrical_approaches(
    base['terrain'], base['roads'], electrical_datum, C
)
from lightning_forecourt import lightning_forecourt

lightning_datum = next(b['elevation'] for b in buildings if b['id'] == 'way/759079684')
base['terrain'], base['site-lightning-north'] = lightning_forecourt(
    base['terrain'], base['roads'], lightning_datum, C
)
from materials_northeast_stair import applies as materials_side_entry
from materials_northeast_stair import finish_materials_road

for building in buildings:
    if building['id'] == 'relation/11564999':
        for entrance in building['form']['entrances']:
            if materials_side_entry(entrance):
                finish_materials_road(
                    base['roads'],
                    entrance,
                    building['elevation'],
                    C,
                    terrain=base['terrain'],
                )
                build_materials_civil_lanes(
                    base, entrance, building['elevation'], C, trees
                )
                build_civil_west_lane(base, C)
                (DATA / 'vegetation.json').write_text(
                    json.dumps(trees, separators=(',', ':')) + '\n'
                )

from bocui_junction import cut_ground, junction_mesh
from north_underpass import road_height_sampler

for bridge_data in infrastructure['bridges']:
    if junction := bridge_data.get('sideJunction'):
        ground_z = road_height_sampler(
            base['terrain'], lambda x, y: elevation(x, y) - 0.4
        )
        street_z = road_height_sampler(base['roads'], ground_z)
        approach = base['infra-approach-' + bridge_data['id']]
        approach.extend(
            junction_mesh(junction, C, ground_z, street_z, approach.bank_height)
        )
        for layer in ('terrain', 'roads'):
            base[layer] = cut_ground(base[layer], junction['cut'])

from physics_approaches import build_physics_approaches
from physics_street_grade import build_physics_street_grade

build_physics_approaches(base, C)
build_physics_street_grade(base, C)

from farm_road_bed import lower_farm_road_bed

base['terrain'] = lower_farm_road_bed(base['terrain'], base['roads'], C)

from road_review_east import apply_roads as apply_east_roads
from road_review_north import apply_roads as apply_north_roads
from road_review_west import apply_roads as apply_west_roads

apply_west_roads(base, C)
apply_east_roads(base, C)
apply_north_roads(base, C)

from refine_roads_east import apply as apply_roads_east
from refine_roads_north import apply as apply_roads_north
from refine_roads_west import apply as apply_roads_west
from refine_terrain_east import apply as apply_terrain_east
from refine_terrain_north import apply as apply_terrain_north
from refine_terrain_west import apply as apply_terrain_west

apply_roads_west(base, C)
apply_roads_east(base, C)
apply_roads_north(base, C)
apply_terrain_west(base, C)
apply_terrain_east(base, C)
apply_terrain_north(base, C)


def sync_tree_contacts(previous_surface):
    current_surface = tree_surface_heights(trees, base['terrain'])
    detached = [row[:2] for row, z in zip(trees, current_surface) if z is None]
    if detached:
        print('Trees without terrain support keep their height:', detached, flush=True)
    moved_trees = apply_tree_heights(trees, previous_surface, current_surface)
    if moved_trees:
        (DATA / 'vegetation.json').write_text(
            json.dumps(trees, separators=(',', ':')) + '\n'
        )
        if not BASE_ONLY:
            for i in moved_trees:
                bpy.data.objects[f'树木示意-{i:04}'].location.z = trees[i][4]
    return current_surface


from next_roads_east import apply as next_roads_east_apply
from next_roads_north import apply as next_roads_north_apply
from next_roads_west import apply as next_roads_west_apply
from next_seams_south import apply as next_seams_south_apply
from next_terrain_east import apply as next_terrain_east_apply
from next_terrain_north import apply as next_terrain_north_apply
from next_terrain_west import apply as next_terrain_west_apply

next_roads_west_apply(base, C)
next_roads_east_apply(base, C)
next_roads_north_apply(base, C)
next_terrain_west_apply(base, C)
next_terrain_east_apply(base, C)
next_terrain_north_apply(base, C)
next_seams_south_apply(base, C)
previous_surface = sync_tree_contacts(previous_surface)

from v5_roads_east import apply as v5_roads_east_apply
from v5_roads_north import apply as v5_roads_north_apply
from v5_roads_west import apply as v5_roads_west_apply
from v5_terrain_east import apply as v5_terrain_east_apply
from v5_terrain_north import apply as v5_terrain_north_apply
from v5_terrain_west import apply as v5_terrain_west_apply

v5_roads_west_apply(base, C)
v5_roads_east_apply(base, C)
v5_roads_north_apply(base, C)
v5_terrain_west_apply(base, C)
v5_terrain_east_apply(base, C)
v5_terrain_north_apply(base, C)
previous_surface = sync_tree_contacts(previous_surface)


from terrain_wall_grades import apply_wall_grades
from verge_east import apply as apply_east_verges
from verge_west import apply as apply_west_verges

apply_west_verges(base, C)
apply_east_verges(base, C)
apply_wall_grades(base)

terrace = VolleyballTerrace(west_basketball)
drive_bed = grade_tennis_drive(base['roads'], C['road'], west_banks[0].level + FINISH)
volleyball_path = grade_volleyball_path(base['roads'], C['road'], terrace.finish)
road_grades = west_road_grades(terrace.finish)
grade_sport_roads(base['roads'], road_grades, {C['road'], C['path']})
grade_ground(
    base['terrain'],
    [
        *west_approaches(west_banks, west_field, terrace),
        drive_bed,
        volleyball_path,
        *road_grades,
    ],
)
stand = next(b for b in buildings if b['id'] == west_field['standOsmId'])
grade_ground(base['terrain'], [NorthPassageBed(stand, building_elevation(stand))])
# Recheck the graduate forecourt after every road and ground refinement. The
# earlier bed remains a downstream grading reference; this pass fixes late changes.
from next_terrain_east import bed_forecourt

base['terrain'] = bed_forecourt(base['roads'], base['terrain'], C, force=True)
base['sports-west-courts'] = west_court_model(west_banks, C)
tennis_drive = next(s['vertices'] for s in surfaces if s['id'] == 'way/1076517245')
base['sports-west-courts'].extend(
    tennis_walkways(west_banks, tennis_drive, C['drainStone'])
)
base['sports-west-courts'].extend(terrace.surround(west_banks[-1], C['drainStone']))
if not BASE_ONLY:
    base['sports-west-courts'].object(
        '西运动场网球与排球场', GROUND, {'layer': 'sports'}
    )
from mainwalk import add_mainwalks, seat_graded_walks
from west_market_sidewalk import apply as add_west_market_sidewalk
from yucai_sidewalks import add_yucai_sidewalks

add_west_market_sidewalk(base, C)
add_yucai_sidewalks(base, C)
add_mainwalks(base, C)
add_huixue_west_lawn(base, C, elevation)
add_yucai_garden_paths(base, C, elevation)
grade_civil_west_walk(base)
from liangfeng_bed import AUXILIARY_LAYERS, CROSSING_WALKS, hide_native_navigation
from liangfeng_channel import WATER as LIANGFENG_WATER
from liangfeng_lake_bridge import apply as add_liangfeng_lake_bridge

add_liangfeng_lake_bridge(base, C)
base.update(office_garden.garden_meshes(garden_profile, base['terrain'], C))
from basketball_edge_grade import grade_vertices

base['terrain'].v = list(
    map(tuple, grade_vertices(base['terrain'].v, basketball['banks']))
)
previous_surface = sync_tree_contacts(previous_surface)

from library_south_road import apply as grade_library_south_road
from library_south_terrain import apply as grade_library_south_terrain

grade_library_south_road(base, C)
grade_library_south_terrain(base, C)
finalize_south_road(base, C)
bocui_verges.apply(
    'infra-approach-bocui-bridge', base['infra-approach-bocui-bridge'], C
)

from physics_block_grade import apply as grade_physics_block
from road_surface_grade import fair_roads
from terrain_building_contacts import apply_window_grades
from terrain_dry_plats import grade_dry_plats
from terrain_east_sites import apply as grade_east_sites
from terrain_lotus_bank import seat_lotus_bank
from terrain_north_sites import apply as grade_north_sites
from terrain_pond_banks import fair_pond_banks
from terrain_road_profiles import apply as grade_road_profiles
from terrain_seams import (
    add_east_bed,
    conform_measured_edges,
    conform_native_terrain,
)
from terrain_southwest_sites import apply as grade_southwest_sites
from terrain_west_central_sites import apply as grade_west_central_sites
from terrain_west_slope import grade_physics_verges
from vehicle_road_grading import apply as grade_vehicle_roads

buildings_by_id = {b['id']: b for b in buildings}
grade_southwest_sites(base, C, buildings_by_id)
grade_west_central_sites(base, C, buildings_by_id)
grade_east_sites(base, C)
grade_north_sites(base, C, buildings)
grade_vehicle_roads(base, C, buildings, road_landings)
grade_road_profiles(base, C)
apply_window_grades(base)
from east_residence_road import apply as fit_east_residence_road

fit_east_residence_road(base)
seat_lotus_bank(base['terrain'])
base['terrain'] = grade_physics_verges(base['terrain'], C['grass'])
fair_pond_banks(base['terrain'], base['roads'])
grade_physics_block(base, C)
grade_dry_plats(base['terrain'])
fair_roads(base['roads'])
conform_native_terrain(base['terrain'])
grade_civil_platform(base)
import campus_grading
from biyun_bed import add_bed as add_biyun_bed
from market_crossing import add_market_crossing
from market_verge import close_market_ramp, trim_market_verge
from residence_grade import apply as grade_residence

grade_residence(base)
grade_east_gate(base)
for surface in ('terrain', 'green'):
    campus_grading.grade(base[surface], surface)
trim_market_verge(base['terrain'])
add_biyun_bed(base['terrain'], C['grass'])
ground = base['terrain']
conform_measured_edges(ground.v, ground.f, ground.face_uvs, ground.m)
add_east_bed(ground, C['grass'])
sync_tree_contacts(previous_surface)
seat_graded_walks(base, elevation)
from materials_bedding import apply as fit_materials_bedding
from materials_plaza import apply as fit_materials_plaza

fit_materials_plaza(base)
fit_materials_bedding(base)
sync_tree_contacts(previous_surface)
from tree_water_clearance import filter_water_footprint

# The water mesh is final here, which the planar no-tree masks cannot see.
water_input = len(trees)
trees, water_removed = filter_water_footprint(trees, base['water'])
if water_removed:
    (DATA / 'vegetation.json').write_text(
        json.dumps(trees, separators=(',', ':')) + '\n'
    )
    for filename in ['overview.json', 'vegetation-zones.json']:
        record = json.loads((DATA / filename).read_text())
        record['trees'] = len(trees)
        (DATA / filename).write_text(
            json.dumps(record, ensure_ascii=False, separators=(',', ':')) + '\n'
        )
    (REPORTS / 'tree-water-clearance.json').write_text(
        json.dumps(
            {
                'inputTrees': water_input,
                'retainedTrees': len(trees),
                'removed': water_removed,
                'method': 'Final grounded trees versus the final water mesh: a water face over the tree position.',
            },
            ensure_ascii=False,
            indent=2,
        )
        + '\n'
    )
    if not BASE_ONLY:
        for entry in water_removed:
            bpy.data.objects.remove(bpy.data.objects[f'树木示意-{entry["index"]:04}'])
print('Tree water clearance', water_input, '->', len(trees), flush=True)

import market_bed
from biyun_landing import close_north_edges, join_landing
from campus_path_cleanup import apply as clean_paths
from lvrong_bank import grade_lvrong_bank
from south_gate_access import WALK as SOUTH_GATE_ACCESS_WALKS
from south_gate_access import apply as refine_south_gate_access
from south_gate_axis import WALKS as SOUTH_GATE_AXIS_WALKS
from south_gate_axis import apply as align_south_gate_axis
from south_gate_fork import DECK as SOUTH_GATE_FORK_DECK
from south_gate_fork import LAYERS as SOUTH_GATE_FORK_LAYERS
from south_gate_fork import apply as refine_south_gate_fork
from west_walk_connections import add_west_walk_connections, walk_layer

refine_south_gate_access(base, C)
align_south_gate_axis(base, C)
# The gate axis can consume both remaining way/685682495 strips.
if not base['site-mainwalk--1--3'].f:
    del base['site-mainwalk--1--3']
refine_south_gate_fork(base, C)
add_west_walk_connections(base, C)
close_platform_seams(base, C)
campus_grading.grade_pavements(base)
market_bed.apply(base)
join_landing(base['roads'], C['road'])
close_north_edges(base['roads'], C['road'])

clean_paths(base['roads'], C['path'])
close_market_ramp(base['roads'], C['path'])
add_market_crossing(base['roads'], C)

# Dry grass shoulders along way/760193720 and its two bridge returns, in ENU metres.
verge = json.loads((ROOT / 'blender/lake_road_verge.json').read_text())
verge_mesh = Mesh()
verge_mesh.v = verge['vertices']
verge_mesh.f = verge['faces']
verge_mesh.m = [C['grass']] * len(verge_mesh.f)
verge_mesh.xy_uv_materials.add(C['grass'])
base['paving-lake-road-verge'] = verge_mesh
road_verges = road_verge_meshes.build(C)
base.update(road_verges)
grade_lvrong_bank(base['terrain'], C['grass'])
from activity_drive import apply as fit_activity_drive
from east_lakeside import apply as fit_east_lakeside
from rongjiang_clearance import apply as clear_rongjiang

clear_rongjiang(base, C)
fit_east_lakeside(base, C)
fit_activity_drive(base, C)

for k, m in base.items():
    if not BASE_ONLY and k.startswith('north-campus-'):
        m.object(
            k + ' · 可编辑',
            GROUND,
            {
                'layer': 'sports' if k.endswith('sports') else 'roads',
                'northCampus': True,
            },
        )
    if (
        not BASE_ONLY
        and not k.startswith(('landmark', 'sports-', 'basketball-', 'north-campus-'))
        and k not in near
        and k not in infra_near
        and k != 'sports'
    ):
        props = {
            'layer': 'water'
            if k.startswith('shore-')
            else 'roads'
            if k.startswith(('infra-', 'site-', 'paving-'))
            else k
        }
        if k in AUXILIARY_LAYERS:
            props['layer'] = AUXILIARY_LAYERS[k]
        if k.startswith('east-field-'):
            props['layer'] = 'vegetation'
        if k.startswith('vegetation-low-'):
            props.update(
                layer='vegetation', plantingId=k.removeprefix('vegetation-low-')
            )
        if k.startswith('site-'):
            props.update(site_properties(k))
        props.update(office_garden.FEATURES.get(k, {}))
        if layer := walk_layer(k):
            props['layer'] = layer
        obj = m.object(k, GROUND, props)
        if k == 'terrain':
            from library_excavation import sink_ground

            sink_ground(obj, buildings_by_id['relation/11564702']['architecture'])
        hide_native_navigation(obj)
        if k == 'roads':
            compact_source(obj)
# A neutral studio sky and solar lighting for editable source preview.
world = bpy.data.worlds.new('南宁晴空')
world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.58, 0.73, 0.88, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.7
bpy.context.scene.world = world
light = bpy.data.lights.new('下午日光', 'SUN')
light.energy = 2.5
light.angle = 0.08
sun = bpy.data.objects.new('下午日光', light)
GROUND.objects.link(sun)
sun.rotation_euler = (0.4, -0.6, -0.6)
camdata = bpy.data.cameras.new('校园鸟瞰')
cam = bpy.data.objects.new('校园鸟瞰', camdata)
GROUND.objects.link(cam)
from mathutils import Vector

cam.location = (1800, -2400, 2600)
cam.rotation_euler = (
    (Vector((0, 0, 0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
)
camdata.type = 'ORTHO'
camdata.ortho_scale = 3700
bpy.context.scene.camera = cam
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.render.resolution_x = 1600
scene.render.resolution_y = 1200
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'AgX'
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1


# Export aggregated geometry for low draw-call counts, retain individual editable source objects above.
def export(name, groups, *, lossless_walks=()):
    from office_garden import FEATURES as office_features
    from site_geometry import site_properties
    from west_walk_connections import walk_layer

    if name == 'base.glb':
        from paving_geometry import split_grounded_road_exports
        from road_export import conform_foundation_road_exports

        groups = conform_foundation_road_exports(groups, foundations['foundations'])
        groups = split_grounded_road_exports(
            groups,
            pavings['pavings'],
            [
                r['groundedServiceRoad']
                for r in foundations['foundations']
                if r.get('groundedServiceRoad')
            ],
        )
    bpy.ops.object.select_all(action='DESELECT')
    objs = []
    for key, mesh in groups.items():
        if not mesh.v:
            continue
        layer = (
            'water'
            if key.startswith('shore-')
            else 'roads'
            if key.startswith(('infra-', 'site-', 'paving-'))
            or key.removeprefix('landmark-') in bridge_by_id
            else 'buildings'
            if key in near or key.startswith('landmark')
            else 'sports'
            if key.startswith(('sports-', 'basketball-'))
            else key
        )
        props = {
            'layer': layer,
            'zone': key if key in near else '',
            'landmark': key[9:] if key.startswith('landmark-') else '',
            'sportsId': key[7:] if key.startswith('sports-') else '',
        }
        if key in AUXILIARY_LAYERS:
            props['layer'] = AUXILIARY_LAYERS[key]
        if key.startswith('chunk-dorm-'):
            (props['buildingId'],) = zoneids[key]
        if key.startswith('north-campus-'):
            props['layer'] = 'sports' if key.endswith('sports') else 'roads'
        if key.startswith('east-field-'):
            props['layer'] = 'vegetation'
        if key.startswith('vegetation-low-'):
            props.update(
                layer='vegetation', plantingId=key.removeprefix('vegetation-low-')
            )
        if key == 'terrain':
            props.update(positionQuantizationBits=18, texcoordQuantizationBits=18)
        if key == 'roads':
            props.update(
                positionQuantizationBits=18,
                sharedPositionQuantizationBounds=True,
                roadMaterialPositionQuantizationBits=18,
                roadMaterialTexcoordQuantizationBits=12,
                otherMaterialTexcoordQuantizationBits=12,
            )
        if key.startswith('site-'):
            props.update(site_properties(key))
        props.update(office_features.get(key, {}))
        if layer := walk_layer(key):
            props['layer'] = layer
        o = mesh.object(key, EXPORT, props)
        if key == 'site-mainwalk--1--2':
            from junwu_walk import fit_export

            fit_export(o.data)
        o.select_set(True)
        objs.append(o)
    path = MODELS / name
    from detail_export import export_detail
    from export_attributes import omit_unused_uvs

    # Keep the base budget reproducible through the normal build: share only
    # byte-identical vertex attributes, without lowering geometry/UV precision.
    if (
        name.startswith('chunk-dorm-')
        or name
        in {
            'east-gate.glb',
            'new-east-gate.glb',
            'library.glb',
            'south-side-gate.glb',
            'south-gate.glb',
            'west-gate.glb',
        }
        or any(
            # Preserve the graduate school's narrow roof faces in its shared chunk.
            (b['id'] == 'way/1501460942' or b.get('customModel') == 'west-market')
            and b['chunk'] + '.glb' == name
            for b in buildings
        )
    ):
        (obj,) = objs
        export_detail(obj, path)
    else:
        with (
            omit_unused_uvs(deduplicate_vertices=name == 'base.glb')
            if name == 'base.glb' or name.startswith('basketball-bank-')
            else nullcontext()
        ):
            bpy.ops.export_scene.gltf(
                filepath=str(path),
                export_format='GLB',
                use_selection=True,
                export_extras=True,
                export_draco_mesh_compression_enable=True,
                export_draco_mesh_compression_level=7 if name == 'base.glb' else 6,
                export_draco_position_quantization=15
                if name == 'base.glb' or name.startswith('basketball-bank-')
                else 16,
                export_draco_normal_quantization=6
                if name == 'base.glb' or name.startswith('basketball-bank-')
                else 10,
                export_materials='EXPORT',
                export_cameras=False,
                export_lights=False,
            )
    if name == 'base.glb':
        # Preserve fine gate details and millimetre height differences across paving seams.
        from tempfile import TemporaryDirectory

        from incremental_glb import splice_nodes

        # Keep shared navigation edges coincident across Draco primitives.
        if lossless_walks:
            for obj in objs:
                obj.select_set(obj.name.partition('.')[0] in lossless_walks)
            with TemporaryDirectory(prefix='gxu-crossings-') as directory:
                exact = Path(directory) / 'walks.glb'
                bpy.ops.export_scene.gltf(
                    filepath=str(exact),
                    use_selection=True,
                    export_extras=True,
                    export_normals=False,
                    export_texcoords=False,
                    export_draco_mesh_compression_enable=True,
                    export_draco_mesh_compression_level=7,
                    export_draco_position_quantization=0,
                )
                path.write_bytes(
                    splice_nodes(path.read_bytes(), exact.read_bytes(), lossless_walks)
                )

        for obj in objs:
            key = obj.name.partition('.')[0]
            if key in {
                'site-sidewalk-west-market-north',
                SOUTH_GATE_AXIS_WALKS,
                SOUTH_GATE_ACCESS_WALKS,
                SOUTH_GATE_FORK_DECK,
                *SOUTH_GATE_FORK_LAYERS,
            } or obj.get('landmark') in {
                'east-gate',
                'new-east-gate',
                'south-gate',
                'south-side-gate',
                'west-gate',
            }:
                with TemporaryDirectory(prefix='gxu-gate-export-') as directory:
                    precise = Path(directory) / 'gate.glb'
                    export_detail(
                        obj, precise, base_chunk=obj.get('landmark') == 'east-gate'
                    )
                    path.write_bytes(
                        splice_nodes(path.read_bytes(), precise.read_bytes(), {key})
                    )
        from liangfeng_water_export import join_exported_lakes
        from terrain_export import replace_precise_terrain

        if LIANGFENG_WATER in groups:
            channel = next(o for o in objs if o.name.split('.')[0] == LIANGFENG_WATER)
            join_exported_lakes(path, channel)
        replace_precise_terrain(path, objs)
        from north_campus_export import repack_north_base

        north_keys = {
            b['chunk'] for b in buildings if b.get('customModel') == 'north-campus'
        }
        north_keys.update(k for k in groups if k.startswith('north-campus-'))
        if north_keys:
            repack_north_base(path, objs, north_keys)
        from gltf_bounds import compact_glb_float_bounds

        compact_glb_float_bounds(path)
    if name.startswith('basketball-bank-'):
        from basketball_export import extract_bank

        extract_bank(path.read_bytes(), name.removesuffix('.glb'), path)
    for o in objs:
        mesh = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(mesh)
    print('Export', name, round(path.stat().st_size / 1e6, 2), 'MB', flush=True)
    return path.stat().st_size


import biyun_deck
from ground_compression import optimize_base
from yucai_plaza.build import add_to_base

sizes = {}
base_path = MODELS / 'base.glb'
biyun_deck.apply(base, C, lake_by_id['lake-bridge-822812181'])
for key, walk in CROSSING_WALKS.items():
    mesh = Mesh()
    mesh.v = walk['vertices']
    mesh.f = walk['faces']
    mesh.m = [C['bridgeConcrete']] * len(mesh.f)
    base[key] = mesh
export('base.glb', base, lossless_walks=(*CROSSING_WALKS, market_bed.NAME))
# Create editable copies after export so the GLB keeps the exact node names.
if not BASE_ONLY:
    for key in (biyun_deck.NAV, *CROSSING_WALKS):
        hide_native_navigation(
            base[key].object(key, GROUND, {'layer': AUXILIARY_LAYERS[key]})
        )
add_to_base(base_path, GROUND, PLANTS)
sizes['base.glb'] = optimize_base(base_path, verges=road_verges)
# Base-only rebuilds also refresh these paired assets, so changing court data
# cannot leave an older full-detail bank over a newer distant representation.
for bank in basketball['banks']:
    sizes[bank['id'] + '.glb'] = export(
        bank['id'] + '.glb', {bank['id']: bank_model(bank, basketball['courts'], C)}
    )
from basketball_export import manifest_entries

if BASE_ONLY:
    from vegetation_priorities import priority_positions

    manifest['treePriorityPositions'] = priority_positions(
        json.loads((DATA / 'vegetation-zones.json').read_text()), trees
    )
    manifest['base'].update(
        bytes=sizes['base.glb'],
        sha256=hashlib.sha256(base_path.read_bytes()).hexdigest(),
    )
    manifest['sports'] = manifest_entries(basketball, MODELS)
    (DATA / 'models.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2)
    )
    print(
        'Base-only export complete; retained editable source and near models',
        flush=True,
    )
    sys.exit(0)
for zone, m in near.items():
    sizes[f'{zone}.glb'] = export(f'{zone}.glb', {zone: m})
for key, m in infra_near.items():
    sizes[f'{key}.glb'] = export(f'{key}.glb', {key: m})
for l in landmarks:
    key = 'landmark-' + l['id']
    mesh = (
        bridge(bridge_by_id[l['id']], C, True)
        if l.get('placeKind') == 'bridge'
        else landmark(l, bylandmark.get(l['id']), l['elevation'], C, True)
    )
    sizes[l['id'] + '.glb'] = export(l['id'] + '.glb', {key: mesh})
# Export only tree templates; runtime uses InstancedMesh grouped by spatial sector.
bpy.ops.object.select_all(action='DESELECT')
for o in templates:
    o.hide_set(False)
    o.hide_render = False
    o.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=str(MODELS / 'trees-near.glb'),
    export_format='GLB',
    use_selection=True,
    export_extras=True,
    export_draco_mesh_compression_enable=True,
)
for o in templates:
    o.hide_set(True)
    o.hide_render = True
# Far templates keep the initial scene light; high templates stream only for close views.
bpy.ops.object.select_all(action='DESELECT')
for o in low_templates:
    o.select_set(True)
bpy.ops.export_scene.gltf(
    filepath=str(MODELS / 'trees.glb'),
    export_format='GLB',
    use_selection=True,
    export_extras=True,
    export_draco_mesh_compression_enable=True,
)
from preserve_glb_geometry import compact_buffer_views

compact_buffer_views(MODELS / 'trees.glb')
for o in low_templates:
    mesh = o.data
    bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.meshes.remove(mesh)
# Fresh surveys still need a ground elevation for every catalogue record.
for b in survey_buildings:
    if not b['insideCampus'] and 'elevation' not in b:
        b['elevation'] = round(elevation(*b['center']), 2)
(DATA / 'buildings.json').write_text(
    json.dumps(survey_buildings, ensure_ascii=False, separators=(',', ':'))
)
(DATA / 'landmarks.json').write_text(
    json.dumps(landmarks, ensure_ascii=False, separators=(',', ':'))
)
manifest = {
    'version': 2,
    'chunkSizeMeters': CHUNK_METERS,
    'units': 'meters',
    'axes': {'x': 'east', 'y': 'up', 'z': 'south'},
    'base': {'url': 'models/base.glb', 'bytes': sizes['base.glb']},
    'trees': {
        'url': 'models/trees.glb',
        'bytes': (MODELS / 'trees.glb').stat().st_size,
    },
    'treesNear': {
        'url': 'models/trees-near.glb',
        'bytes': (MODELS / 'trees-near.glb').stat().st_size,
    },
    'zones': [
        {
            'id': k,
            'url': f'models/{k}.glb',
            'bytes': sizes[k + '.glb'],
            'featureIds': zoneids[k],
            'bounds': chunkbounds[k],
        }
        for k in sorted(near)
    ],
    'landmarks': [
        {
            'id': l['id'],
            'url': f'models/{l["id"]}.glb',
            'bytes': sizes[l['id'] + '.glb'],
        }
        for l in landmarks
    ],
}
manifest['infrastructure'] = [
    {
        'id': c['id'],
        'url': f'models/{c["id"]}.glb',
        'bytes': sizes[c['id'] + '.glb'],
        'bounds': c['bounds'],
        'layer': 'roads',
    }
    for c in infrastructure['chunks']
]
manifest['sports'] = manifest_entries(basketball, MODELS)
from detail_export import geometry_bytes
from vegetation_priorities import priority_positions

manifest['treePriorityPositions'] = priority_positions(
    json.loads((DATA / 'vegetation-zones.json').read_text()), trees
)
for entry in (
    [manifest['base'], manifest['trees'], manifest['treesNear']]
    + manifest['zones']
    + manifest['landmarks']
    + manifest['infrastructure']
):
    raw = (ROOT / 'public' / entry['url']).read_bytes()
    entry['sha256'] = hashlib.sha256(raw).hexdigest()
    if 'featureIds' in entry:
        entry['geometryBytes'] = geometry_bytes(raw)
(DATA / 'models.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
bpy.data.collections.remove(EXPORT)
# Apply native render details after GLB export so the browser never draws them twice.
from campus_fitments import publish as publish_fitments
from campus_look import sync as sync_campus_look

sync_campus_look(bpy.context.scene)
publish_fitments(bpy.context.scene)
bpy.ops.wm.save_as_mainfile(
    filepath=str(ROOT / 'blender/gxu-campus.blend'), compress=True
)
print(
    'COMPLETE',
    len(buildings),
    'buildings;',
    len(trees),
    'trees; source',
    round((ROOT / 'blender/gxu-campus.blend').stat().st_size / 1e6, 2),
    'MB',
    flush=True,
)
