"""Update campus roads, bridge transition aprons, end railings, the lawn tree mask
and the lake crossings that follow the corrected Biyun datum."""

import hashlib
import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
if not globals().get('_INCREMENTAL_CANDIDATE'):
    from incremental_update import staged_update

    staged_update(ROOT, __file__)
    raise SystemExit(0)
from geometry import MATERIALS
from incremental_glb import splice_nodes, validate_retained
from incremental_materials import material_records, restore_materials
from incremental_update import (
    SITE_MESH_PREFIXES,
    check_blend_growth,
    diff_base_glb_nodes,
    replace_blend_object,
    run_base_only_build,
    sync_source_surface_layers,
    sync_source_trees,
    update_manifest_assets,
)
from liangfeng_bed import AUXILIARY_LAYERS
from preserve_glb_geometry import mesh_nodes_by_name, unpack

previous = (ROOT / 'public/models/base.glb').read_bytes()
previous_blend_bytes = (ROOT / 'blender/gxu-campus.blend').stat().st_size
old_manifest = json.loads((ROOT / 'public/data/models.json').read_text())
old_banks = {
    e['url']: (ROOT / 'public' / e['url']).read_bytes()
    for e in old_manifest.get('sports', [])
}
before = {
    p.name: hashlib.sha256(p.read_bytes()).hexdigest()
    for p in (ROOT / 'public/models').glob('*.glb')
}
namespace = run_base_only_build(ROOT)
path = ROOT / 'public/models/base.glb'
generated = path.read_bytes()
names = set(mesh_nodes_by_name(unpack(previous)[0])) | set(
    mesh_nodes_by_name(unpack(generated)[0])
)
selected = {'roads', 'terrain', 'green', 'water', *AUXILIARY_LAYERS} | {
    k
    for k in names
    if k.startswith(
        (*SITE_MESH_PREFIXES, 'shore-', 'paving-', 'vegetation-low-', 'infra-approach-')
    )
}
selected |= {'landmark-' + b['id'] for b in namespace['infrastructure']['bridges']}
# The crossings listed in data/biyun-lake.json follow the corrected water level,
# so their distant nodes, near models and manifest rows are republished here.
lake_keys = {
    'infra-lake-bridge-' + osm.split('/')[-1]
    for osm in json.loads((ROOT / 'data/biyun-lake.json').read_text())['bridgeIds']
} & names
selected |= lake_keys
path.write_bytes(splice_nodes(previous, generated, selected))
validate_retained(previous, path.read_bytes(), selected)
# Base-only also exports basketball banks; they are outside a road update.
high = {}
for b in namespace['infrastructure']['bridges']:
    key = b['id']
    high[key] = namespace['bridge'](b, namespace['C'], True)
    namespace['export'](key + '.glb', {'landmark-' + key: high[key]})
lake_near = {}
for key in sorted(lake_keys):
    chunk = next(c for c in namespace['infrastructure']['chunks'] if c['id'] == key)
    lake_near[key] = namespace['lake_bridge'](
        namespace['lake_by_id'][chunk['bridgeId']],
        namespace['C'],
        True,
        namespace['lake_by_id'],
    )
    namespace['export'](key + '.glb', {key: lake_near[key]})
manifest = json.loads((ROOT / 'public/data/models.json').read_text())
for url, raw in old_banks.items():
    (ROOT / 'public' / url).write_bytes(raw)
if 'sports' in old_manifest:
    manifest['sports'] = old_manifest['sports']
assets = [
    manifest['base'],
    *(e for e in manifest['landmarks'] if e['id'] in high),
    *(e for e in manifest['infrastructure'] if e['id'] in lake_near),
]
update_manifest_assets(ROOT, manifest, assets)
blob = path.read_bytes()
roads = namespace['base']['roads']

records = material_records(MATERIALS)
bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'blender/gxu-campus.blend'))
MATERIALS[:] = restore_materials(records)
sync_source_surface_layers(namespace['base'], include_shore_terrain=True)

replace_blend_object(
    bpy.data.objects['terrain'],
    namespace['base']['terrain'],
    name='terrain',
    props={'layer': 'terrain'},
    compact=True,
)
replace_blend_object(
    bpy.data.objects['roads'],
    roads,
    name='roads',
    props={
        'layer': 'roads',
        'basis': '主路沿用桥底沥青、浅色路缘、中心虚线；标线为示意，保留原路幅和支路',
    },
    compact=True,
)
replace_blend_object(
    bpy.data.objects['water'],
    namespace['base']['water'],
    name='water',
    props={'layer': 'water'},
)
for key, mesh in [
    (k, v) for k, v in namespace['base'].items() if k.startswith('infra-approach-')
]:
    replace_blend_object(
        bpy.data.objects[key], mesh, name=key, props={'layer': 'roads'}, compact=True
    )
for key, mesh in high.items():
    replace_blend_object(
        next(o for o in bpy.data.objects if o.get('landmark') == key),
        mesh,
        compact=True,
    )
for key, mesh in lake_near.items():
    replace_blend_object(
        next(o for o in bpy.data.objects if key in o.name), mesh, compact=True
    )
trees = namespace['trees']
sync_source_trees(trees, namespace['tree_rotation'], 'lawn-tree-temp-')
bpy.ops.wm.save_as_mainfile(
    filepath=str(ROOT / 'blender/gxu-campus.blend'), compress=True
)
changed, retained, _, _ = diff_base_glb_nodes(previous, blob, selected)
assert all(
    hashlib.sha256((ROOT / 'public/models' / n).read_bytes()).hexdigest() == h
    for n, h in before.items()
    if n
    not in {'base.glb'} | {k + '.glb' for k in high} | {k + '.glb' for k in lake_near}
)
report = {
    'changedBaseNodes': changed,
    'retainedBaseNodes': len(retained),
    'retainedNearAndTreeGlbs': len(before) - 1 - len(high) - len(lake_near),
    'trees': len(trees),
    'initialBytes': len(blob) + manifest['trees']['bytes'],
    'blendBaselineBytes': previous_blend_bytes,
    'blendBytes': (ROOT / 'blender/gxu-campus.blend').stat().st_size,
}
report_path = ROOT / 'work/model-checks/bridge-joins-models.json'
report_path.parent.mkdir(parents=True, exist_ok=True)
report_path.write_text(json.dumps(report, indent=2) + '\n')
check_blend_growth(previous_blend_bytes, report['blendBytes'])
print(report, flush=True)
