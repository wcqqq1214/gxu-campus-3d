"""Check water datum and restored textures in a staged roads/court candidate."""

import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from biyun_lake import correct_water_level

args = dict(a[2:].split('=', 1) for a in sys.argv if a.startswith('--') and '=' in a)
candidate = Path(args['check-root'])
bpy.ops.wm.open_mainfile(filepath=str(candidate / 'blender/gxu-campus.blend'))

config = json.loads((candidate / 'data/biyun-lake.json').read_text())
surface = next(
    s
    for s in json.loads((candidate / 'public/data/surfaces.json').read_text())
    if s['id'] == config['waterId']
)
correct_water_level([surface])
level = surface['waterLevel']
water = bpy.data.objects['water']
water_z = []
for vertex in water.data.vertices:
    point = water.matrix_world @ vertex.co
    water_z.append((point.x, point.y, point.z))

revetment = bpy.data.objects['site-biyun-lake']
group = revetment.vertex_groups['01_驳岸与压顶'].index
revetment_points = []
for vertex in revetment.data.vertices:
    if not any(weight.group == group for weight in vertex.groups):
        continue
    point = revetment.matrix_world @ vertex.co
    revetment_points.append((point.x, point.y, point.z))

for x, y in surface['vertices']:
    # Tessellation may omit a collinear shoreline vertex while retaining its
    # boundary; accept the same 2 cm shore tolerance as the exported-GLB check.
    near_water = [
        z
        for px, py, z in water_z
        if abs(px - x) < 0.02 and abs(py - y) < 0.02
    ]
    assert any(abs(z - level) < 0.0001 for z in near_water), (
        'Biyun water vertex does not use the corrected datum',
        (x, y),
        level,
        near_water,
    )
    bank_z = [
        z
        for px, py, z in revetment_points
        if abs(px - x) < 0.02 and abs(py - y) < 0.02
    ]
    assert any(
        abs(z - (level - config['revetment']['foot'])) < 0.0001 for z in bank_z
    ), (
        'Biyun revetment foot is not synchronized with the water',
        (x, y),
        bank_z,
    )
    assert any(
        z >= level + config['revetment']['freeboard'] - 0.0001 for z in bank_z
    ), (
        'Biyun revetment crest does not retain the water',
        (x, y),
        bank_z,
    )

textures = {}
for name in ('biyunLakeGranite', 'yucaiGardenSlab'):
    material = bpy.data.materials.get(name)
    assert material is not None and material.node_tree is not None, name
    shader = material.node_tree.nodes['Principled BSDF']
    images = [
        link.from_node.image
        for link in shader.inputs['Base Color'].links
        if link.from_node.type == 'TEX_IMAGE' and link.from_node.image is not None
    ]
    assert any(
        Path(image.filepath).name == 'stone.jpg' and image.packed_file is not None
        for image in images
    ), f'{name} lost its packed stone.jpg Base Color texture'
    textures[name] = [Path(image.filepath).name for image in images]

report = {
    'waterLevel': level,
    'checkedShoreVertices': len(surface['vertices']),
    'packedTextures': textures,
}
report_path = candidate / 'work/incremental-candidate-source.json'
report_path.write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report), flush=True)
