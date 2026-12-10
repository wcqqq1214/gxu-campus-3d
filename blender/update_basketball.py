"""Update only basketball, general sports, terrain and draped roads; retain near assets."""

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
from basketball import bank_paving, court_model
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

previous_blend_bytes = (ROOT / 'blender/gxu-campus.blend').stat().st_size
previous_base = (ROOT / 'public/models/base.glb').read_bytes()
before = {
    p.name: hashlib.sha256(p.read_bytes()).hexdigest()
    for p in (ROOT / 'public/models').glob('*.glb')
}
ns = run_base_only_build(ROOT)

path = ROOT / 'public/models/base.glb'
generated = path.read_bytes()
names = set(mesh_nodes_by_name(unpack(previous_base)[0])) | set(
    mesh_nodes_by_name(unpack(generated)[0])
)
selected = {'terrain', 'roads', 'sports', 'green', 'water', *AUXILIARY_LAYERS} | {
    k
    for k in names
    if k.startswith(
        (
            'basketball-bank-',
            *SITE_MESH_PREFIXES,
            'shore-',
            'paving-',
            'vegetation-low-',
        )
    )
}
path.write_bytes(splice_nodes(previous_base, generated, selected))
validate_retained(previous_base, path.read_bytes(), selected)
manifest = json.loads((ROOT / 'public/data/models.json').read_text())
update_manifest_assets(ROOT, manifest, [manifest['base']])

records = material_records(MATERIALS)
bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'blender/gxu-campus.blend'))
MATERIALS[:] = restore_materials(records)
collection = bpy.data.objects['terrain'].users_collection[0]
for key, oldname, layer in [
    ('terrain', 'terrain', 'terrain'),
    ('roads', 'roads', 'roads'),
    ('water', 'water', 'water'),
    ('sports', '其他运动场地', 'sports'),
]:
    replace_blend_object(
        bpy.data.objects[oldname],
        ns['base'][key],
        name=oldname,
        props={'layer': layer},
        compact=key in ('roads', 'sports'),
    )
for old in list(bpy.data.objects):
    if old.get('basketballCourt') or old.get('basketballBank'):
        mesh = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
for bank in ns['basketball']['banks']:
    bank_paving(bank, ns['C']).object(
        bank['id'] + '-paving',
        collection,
        {'layer': 'sports', 'basketballBank': bank['id']},
    )
for court in ns['basketball']['courts']:
    obj = court_model(court, ns['C']).object(
        court['id'],
        collection,
        {
            'layer': 'sports',
            'featureId': court['osmId'] or court['id'],
            'precision': court['precision'],
            'basketballCourt': court['id'],
        },
    )
    # Retain UVs and named groups, without storing four copies of every corner.
    from huicui import compact_source

    compact_source(obj)
sync_source_surface_layers(ns['base'])
sync_source_trees(ns['trees'], ns['tree_rotation'], 'court-tree-temp-')
bpy.ops.wm.save_as_mainfile(
    filepath=str(ROOT / 'blender/gxu-campus.blend'), compress=True
)
print('Basketball updated in editable source and base GLB', flush=True)

blend_bytes = (ROOT / 'blender/gxu-campus.blend').stat().st_size
check_blend_growth(previous_blend_bytes, blend_bytes)
changed, retained, removed, new_nodes = diff_base_glb_nodes(
    previous_base, path.read_bytes(), selected
)
bank_ids = {b['id'] for b in ns['basketball']['banks']}
assert all(
    hashlib.sha256((ROOT / 'public/models' / n).read_bytes()).hexdigest() == h
    for n, h in before.items()
    if n != 'base.glb' and n.removesuffix('.glb') not in bank_ids
)
report = {
    'removedNodes': removed,
    'changedExistingNodes': changed,
    'preservedNodeCount': len(retained),
    'newNodes': new_nodes,
    'method': 'Exact Draco primitive bytes; logical names ignore only Blender numeric suffixes, ambiguous names rejected; all unrelated GLBs retained',
    'initialBytes': manifest['base']['bytes'] + manifest['trees']['bytes'],
    'blendBaselineBytes': previous_blend_bytes,
    'blendBytes': blend_bytes,
}
report_path = ROOT / 'work/model-checks/basketball-retained-nodes.json'
report_path.parent.mkdir(parents=True, exist_ok=True)
report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
print(report, flush=True)
