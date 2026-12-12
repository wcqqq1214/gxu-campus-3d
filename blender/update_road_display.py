"""Make an isolated road-cleanup candidate, preserving other published assets.

Usage: blender -b --python-exit-code 1 --python blender/update_road_display.py
       -- --output-dir=work/road-junction-cleanup/candidate
Inspect/validate the candidate before copying its blend, base GLB and manifest.
"""

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))

sys.path.insert(0, str(ROOT / 'scripts'))
import geometry
from export_attributes import omit_unused_uvs
from geometry import Mesh
from preserve_glb_geometry import (
    compact_buffer_views,
    mesh_nodes_by_name,
    preserve_geometry,
    unpack,
)
from road_display_cleanup import load_cuts, trim_mesh
from road_surface_clearance import load_repairs, repair_clearance


def signatures(raw):
    doc, binary = unpack(raw)
    result = {}
    for name, node in mesh_nodes_by_name(doc).items():
        result[name] = []
        for p in doc['meshes'][node['mesh']]['primitives']:
            view = doc['bufferViews'][
                p['extensions']['KHR_draco_mesh_compression']['bufferView']
            ]
            start = view.get('byteOffset', 0)
            result[name].append(
                (
                    doc['materials'][p['material']]['name'],
                    hashlib.sha256(
                        binary[start : start + view['byteLength']]
                    ).hexdigest(),
                )
            )
    return result


def align_cut_seams(mesh, first_new, float_slots, domain):
    """Match new float corners to the grid side of a mixed-material cut."""
    import numpy as np

    grid, floating = set(), set()
    for face, slot in zip(mesh.f, mesh.m):
        group = floating if slot in float_slots else grid
        group.update(i for i in face if i >= first_new)
    shared = {tuple(np.float32(mesh.v[i])) for i in grid}
    origin = np.array(domain['origin'], dtype=np.float32)
    levels = (1 << domain['bits']) - 1
    scale = np.float32(levels / domain['range'])
    step = np.float32(domain['range'] / levels)
    for i in floating:
        x, y, z = np.float32(mesh.v[i])
        if (x, y, z) in shared:
            # Draco works in glTF Y-up and rounds each operation to Float32.
            delta = np.array([x, z, -y]) - origin
            a, b, c = np.floor(delta * scale + np.float32(0.5)) * step + origin
            mesh.v[i] = (a, -c, b)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument(
        '--input-root',
        type=Path,
        default=ROOT,
        help='Original repository or a preceding candidate',
    )
    parser.add_argument('--layer', choices=['roads', 'sports'], default='roads')
    parser.add_argument(
        '--cut-id',
        action='append',
        help='Apply only these new cuts; repeat for multiple IDs',
    )
    parser.add_argument(
        '--repair-clearance',
        action='store_true',
        help='Repair configured terrain poke-throughs',
    )
    parser.add_argument(
        '--clearance-only',
        action='store_true',
        help='Skip previously applied road cuts',
    )
    parser.add_argument(
        '--repair-id',
        action='append',
        help='Apply only these clearance repairs; repeat for multiple IDs',
    )
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    if (args.clearance_only or args.repair_id) and not args.repair_clearance:
        parser.error('--clearance-only and --repair-id require --repair-clearance')
    if args.clearance_only and args.cut_id:
        parser.error('--clearance-only cannot be combined with --cut-id')
    output = args.output_dir.resolve()
    if (
        output == ROOT
        or ROOT / 'public' in output.parents
        or ROOT / 'blender' in output.parents
    ):
        raise ValueError('Use an isolated candidate output directory')
    output.mkdir(parents=True, exist_ok=True)
    input_root = args.input_root.resolve()
    layer = args.layer
    source_name = 'roads' if layer == 'roads' else '其他运动场地'
    cuts = load_cuts(
        ids=[] if args.clearance_only else args.cut_id,
        filename='road-display-cleanup.json'
        if layer == 'roads'
        else 'surface-display-cleanup.json',
    )
    if layer != 'roads' and args.repair_clearance:
        raise ValueError('Terrain clearance repair applies only to roads')
    repairs = load_repairs(ids=args.repair_id) if args.repair_clearance else []

    def repair(mesh, road):
        if not repairs:
            return mesh, {}
        ground = next(
            o
            for o in bpy.context.scene.objects
            if o.type == 'MESH' and o.name.split('.')[0] == 'terrain'
        )
        terrain = Mesh()
        terrain.v = [tuple(ground.matrix_world @ v.co) for v in ground.data.vertices]
        terrain.f = [tuple(p.vertices) for p in ground.data.polygons]
        ground.data.calc_loop_triangles()
        result, report = repair_clearance(
            mesh,
            terrain,
            {m.name: i for i, m in enumerate(road.data.materials)},
            repairs,
            rendered_faces=[tuple(t.vertices) for t in ground.data.loop_triangles],
        )
        assert report['changedFaces'] > 0, report
        return result, report

    original = (input_root / 'public/models/base.glb').read_bytes()
    document, _ = unpack(original)
    road_node = mesh_nodes_by_name(document)['roads']
    metadata = road_node.get('extras', {})
    if layer == 'roads' and (
        metadata.get('positionQuantizationBits') != 18
        or not metadata.get('sharedPositionQuantizationBounds')
    ):
        raise ValueError(
            'Road display update requires the existing shared 18-bit position grid'
        )
    bpy.ops.wm.open_mainfile(filepath=str(input_root / 'blender/gxu-campus.blend'))
    source = bpy.data.objects[source_name]
    untouched = {
        o.name: (o.as_pointer(), o.data.as_pointer() if o.data else None)
        for o in bpy.data.objects
        if o != source
    }
    mesh = Mesh()
    mesh.v = [tuple(v.co) for v in source.data.vertices]
    mesh.f = [tuple(p.vertices) for p in source.data.polygons]
    mesh.m = [p.material_index for p in source.data.polygons]
    from mathutils import Matrix

    if source.matrix_world != Matrix.Identity(4) or source.modifiers:
        raise ValueError(
            'Expected ordinary source roads without transforms or modifiers'
        )
    mesh.source_uvs = [
        [tuple(source.data.uv_layers.active.data[i].uv) for i in p.loop_indices]
        for p in source.data.polygons
    ]
    fixed, report = trim_mesh(mesh, cuts)
    assert all(r['removedArea'] > 0 for r in report.values()), report
    fixed, clearance_report = repair(fixed, source)
    geometry.MATERIALS = list(source.data.materials)
    changed = {source.data.materials[i].name for i in fixed.changed_materials}
    obj = fixed.object(
        'road-display-candidate', source.users_collection[0], dict(source.items())
    )
    for p, uvs, old_index in zip(
        obj.data.polygons, fixed.source_uvs, fixed.source_face_indices
    ):
        p.use_smooth = source.data.polygons[old_index].use_smooth
        for i, uv in zip(p.loop_indices, uvs):
            obj.data.uv_layers.active.data[i].uv = uv

    # Assert exact preservation outside every cut, including source UVs.
    def records(value):
        return Counter(
            (tuple(value.v[i] for i in f), mat, tuple(tuple(u) for u in uv))
            for f, mat, uv in zip(value.f, value.m, value.source_uvs)
        )

    removed = records(mesh) - records(fixed)
    outside_changed = 0
    for points, _, _ in removed:
        if not any(
            max(p[0] for p in points) > c['bounds'][0]
            and min(p[0] for p in points) < c['bounds'][2]
            and max(p[1] for p in points) > c['bounds'][1]
            and min(p[1] for p in points) < c['bounds'][3]
            for c in cuts + repairs
        ):
            outside_changed += 1
    assert not outside_changed
    source_data = source.data
    bpy.data.objects.remove(source, do_unlink=True)
    if source_data.users == 0:
        bpy.data.meshes.remove(source_data)
    obj.name = source_name
    assert all(
        (
            bpy.data.objects[k].as_pointer(),
            bpy.data.objects[k].data.as_pointer() if bpy.data.objects[k].data else None,
        )
        == value
        for k, value in untouched.items()
    )
    (output / 'blender').mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(
        filepath=str(output / 'blender/gxu-campus.blend'), compress=True
    )
    # The shipping road contains past export-only seam/UV fixes. Trim its actual
    # decoded triangles rather than recreating those unrelated corrections.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(input_root / 'public/models/base.glb'))
    bpy.context.view_layer.update()
    delivered = next(
        o
        for o in bpy.context.scene.objects
        if o.type == 'MESH' and o.name.split('.')[0] == layer
    )
    if layer == 'roads':
        # Only the temporary GLB scene is live here. Restore each road slot's
        # glTF name even when a different material claimed it earlier on import.
        primitives = document['meshes'][road_node['mesh']]['primitives']
        for slot, part in zip(delivered.data.materials, primitives, strict=True):
            slot.rename(document['materials'][part['material']]['name'], mode='ALWAYS')
    mesh = Mesh()
    mesh.v = [tuple(delivered.matrix_world @ v.co) for v in delivered.data.vertices]
    mesh.f = [tuple(p.vertices) for p in delivered.data.polygons]
    mesh.m = [p.material_index for p in delivered.data.polygons]
    mesh.source_uvs = [
        [tuple(delivered.data.uv_layers.active.data[i].uv) for i in p.loop_indices]
        for p in delivered.data.polygons
    ]
    # Earlier trims may already have removed every original extremal vertex.
    # Read Draco's encoded lattice instead of inferring it from decoded bounds.
    info = json.loads(
        subprocess.check_output(
            [
                'node',
                str(ROOT / 'scripts/road-position-domain.mjs'),
                str(input_root / 'public/models/base.glb'),
                *([] if layer == 'roads' else ['sports', 'sport']),
                '--export',
            ],
            cwd=ROOT,
            text=True,
        )
    )
    domain = info['domain']
    lossless = changed.intersection(info['losslessMaterials'])
    fixed, decoded_report = trim_mesh(mesh, cuts)
    fixed, decoded_clearance_report = repair(fixed, delivered)
    geometry.MATERIALS = list(delivered.data.materials)
    assert changed == {
        delivered.data.materials[i].name for i in fixed.changed_materials
    }
    if layer == 'sports':
        assert changed == {'sport'}, changed

    quantized = changed - lossless
    if lossless and quantized:
        float_slots = {
            i for i, m in enumerate(geometry.MATERIALS) if m.name in lossless
        }
        align_cut_seams(fixed, len(mesh.v), float_slots, domain)

    # Draco precision is per export. Re-quantizing a float material would
    # move existing corners even far outside the cut.
    candidate = output / 'public/models/base.glb'
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_bytes(original)
    for materials, bits in ((quantized, domain['bits']), (lossless, 0)):
        if not materials:
            continue
        keep = [
            i
            for i, mat in enumerate(fixed.m)
            if delivered.data.materials[mat].name in materials
        ]
        part = Mesh()
        part.v = fixed.v
        part.f = [fixed.f[i] for i in keep]
        part.m = [fixed.m[i] for i in keep]
        exported = part.object(layer, bpy.context.scene.collection, {'layer': layer})
        for p, i in zip(exported.data.polygons, keep):
            old_index = fixed.source_face_indices[i]
            p.use_smooth = delivered.data.polygons[old_index].use_smooth
            for loop, uv in zip(p.loop_indices, fixed.source_uvs[i]):
                exported.data.uv_layers.active.data[loop].uv = uv
        bpy.ops.object.select_all(action='DESELECT')
        exported.select_set(True)
        donor = output / (
            'roads-lossless.glb' if not bits and quantized else 'roads.glb'
        )
        with omit_unused_uvs(
            deduplicate_vertices=True,
            share_position_bounds=bool(bits),
            position_domain=domain if bits else None,
        ):
            bpy.ops.export_scene.gltf(
                filepath=str(donor),
                export_format='GLB',
                use_selection=True,
                export_extras=True,
                export_draco_mesh_compression_enable=True,
                export_draco_mesh_compression_level=6,
                export_draco_position_quantization=bits,
                export_draco_texcoord_quantization=12,
                export_draco_normal_quantization=6,
                export_materials='EXPORT',
                export_cameras=False,
                export_lights=False,
            )
        preserve_geometry(donor.read_bytes(), candidate, [layer], materials=materials)
    compact_buffer_views(candidate)
    before, after = signatures(original), signatures(candidate.read_bytes())
    assert before.keys() == after.keys()
    assert all(v == after[k] for k, v in before.items() if k != layer)
    assert all(
        p == q for p, q in zip(before[layer], after[layer]) if p[0] not in changed
    )
    manifest = json.loads((input_root / 'public/data/models.json').read_text())
    raw = candidate.read_bytes()
    manifest['base'].update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    (output / 'public/data').mkdir(exist_ok=True)
    (output / 'public/data/models.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + '\n'
    )
    summary = dict(
        cuts=report,
        decodedCuts=decoded_report,
        clearance=clearance_report,
        decodedClearance=decoded_clearance_report,
        changedBaseNodes=[layer],
        changedMaterials=sorted(changed),
        retainedBaseNodes=len(before) - 1,
        retainedSourceObjects=len(untouched),
        outsideChangedFaces=outside_changed,
        positionDomain=domain,
        baseBytes=len(raw),
    )
    (output / 'report.json').write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + '\n'
    )
    print(json.dumps(summary, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
