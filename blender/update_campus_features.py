"""Build a bounded campus candidate using the published scene and streaming manifest.

blender -b -P blender/update_campus_features.py -- --output-root work/candidate
Pass --building and --landmark for each changed ID, and --fields for field meshes.
Add --publish to install the validated candidate.
"""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.geometry import convex_hull_2d
from mathutils.kdtree import KDTree

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'blender'), str(ROOT / 'scripts')]
from building_finishes import ensure_building_finishes
from building_models import SURVEYED, building_mesh
from civil_forecourt_grade import building_datum, load_grade
from civil_west_lane import APARTMENT as WEST_LANE_APARTMENT
from civil_west_lane import DATUM as WEST_LANE_DATUM
from college_chunk_budget import optimize_node
from detail_export import export_detail, geometry_bytes
from generic_buildings import compact_form_source
from geometry import MATERIALS, Mesh
from incremental_building_chunks import inside_hull, replace_in_chunk
from incremental_glb import pack, splice_nodes, validate_retained
from incremental_update import copy_inputs, publish, run_checked, snapshot
from landmarks import landmark
from materials_civil_lanes import CIVIL, CIVIL_SHIFT
from preserve_glb_geometry import unpack
from stand_neighbour_detail import IDS as HALL_IDS
from terrain_elevation import make_elevation


def remove(obj):
    data = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if not data.users:
        bpy.data.meshes.remove(data)


def reorder_material_slots(obj, slots, ordered):
    if slots != ordered:
        remap = {mat: i for i, mat in enumerate(ordered)}
        indices = [remap[slots[p.material_index]] for p in obj.data.polygons]
        for i, mat in enumerate(ordered):
            obj.data.materials[i] = mat
        obj.data.polygons.foreach_set('material_index', indices)


def export(mesh, key, path, props, far=False):
    obj = mesh.object(key, bpy.context.scene.collection, props)
    # Export primitive order must be independent of palette registration order.
    slots = list(obj.data.materials)
    reorder_material_slots(
        obj, slots, sorted(slots, key=lambda material: material.name)
    )
    export_detail(obj, path, base_chunk=far)
    remove(obj)
    return path.read_bytes()


def attributes(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def outline(obj):
    points = [(obj.matrix_world @ v.co).to_2d() for v in obj.data.vertices]
    return np.array([points[i] for i in convex_hull_2d(points)])


def replacement_boxes(objects, old_ids, selected):
    if not selected:
        return {}
    hulls = {fid: outline(objects[fid]) for fid in old_ids}
    boxes = {}
    for fid in selected:
        hull = hulls[fid]
        overlapping = [
            other
            for other in old_ids - {fid}
            if inside_hull(hulls[other], hull).any()
            or inside_hull(hull, hulls[other]).any()
        ]
        tree = None
        if overlapping:
            neighbours = [fid, *overlapping]
            tree = KDTree(sum(len(objects[i].data.vertices) for i in neighbours))
            for i in neighbours:
                obj = objects[i]
                for v in obj.data.vertices:
                    tree.insert(obj.matrix_world @ v.co, int(i == fid))
            tree.balance()
        boxes[fid] = (hull, tree)
    return boxes


def selected_tree_grounds(buildings, ordinary, target):
    from east_graduate_residence import IDS as graduate_ids
    from old_high_housing import IDS as housing_ids

    grounds = [
        polygon
        for fid in ordinary & housing_ids
        for polygon in buildings[fid]['polygons']
    ]
    if ordinary & graduate_ids:
        site = json.loads(
            (target / 'data/east-graduate-construction-site.json').read_text()
        )
        grounds.append([site['polygon']])
    return grounds


def sync_tree_instances(rows, excluded, obstacles, colors, *, grounds=()):
    from site_geometry import polygon_distance
    from tree_clearance import filter_building_collisions
    from vegetation import tree_templates
    from vegetation_layout import tree_rotation, tree_scale

    retained = {tuple(t[:2]): t for t in rows}
    if len(retained) != len(rows):
        raise ValueError('Duplicate prepared tree coordinates')
    removed = []
    missing = []
    templates = [bpy.data.objects[f'Tree-template-{kind}'] for kind in range(4)]
    for obj in list(bpy.context.scene.objects):
        if not obj.name.startswith('树木示意-'):
            continue
        xy = tuple(round(v, 1) for v in obj.location[:2])
        row = retained.pop(xy, None)
        on_ground = any(polygon_distance(xy, polygon) == 0 for polygon in grounds)
        if on_ground and row is not None:
            raise ValueError(
                f'Prepared tree inside selected building or construction ground: {xy}'
            )
        if row is None:
            removed.append(dict(name=obj.name, xy=xy))
            if xy not in excluded and not on_ground:
                kind = next(i for i, t in enumerate(templates) if t.data == obj.data)
                missing.append([*xy, round(obj.scale.z * 9, 1), kind, obj.location.z])
            continue
        x, y, h, kind, z = row
        if (
            obj.data != bpy.data.objects[f'Tree-template-{kind}'].data
            or abs(obj.location.z - z) > 0.001
            or any(abs(a - b) > 0.0001 for a, b in zip(obj.scale, tree_scale(x, y, h)))
            or abs(math.remainder(obj.rotation_euler.z - tree_rotation(x, y), math.tau))
            > 0.00001
        ):
            raise ValueError(f'Prepared tree differs from editable instance at {xy}')
    if retained:
        raise ValueError(f'Prepared trees missing in baseline: {list(retained)[:5]}')
    if obstacles:
        far = tree_templates(colors, bpy.context.scene.collection, False)
        survivors, _ = filter_building_collisions(
            rows + missing, {'near': templates, 'base': far}, obstacles
        )
        for obj in far:
            remove(obj)
    else:
        survivors = rows + missing
    if survivors != rows:
        survived = {tuple(t[:2]) for t in survivors}
        wanted = {tuple(t[:2]) for t in rows}
        raise ValueError(
            f'Tree differences exceed selected field and building geometry: prepared conflicts {sorted(wanted - survived)}, unverified deletions {sorted(survived - wanted)}'
        )
    for row in removed:
        bpy.data.objects.remove(bpy.data.objects[row['name']], do_unlink=True)
    return removed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, required=True)
    parser.add_argument('--building', action='append', default=[])
    parser.add_argument(
        '--retire-building',
        action='append',
        default=[],
        help='Remove a catalogued retirement from its previous shared building chunk',
    )
    parser.add_argument('--landmark', action='append', default=[])
    parser.add_argument('--fields', action='store_true')
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    retired = set(args.retire_building)
    args.landmark = list(dict.fromkeys(args.landmark))
    args.building = list(dict.fromkeys(args.building))
    supported_buildings = SURVEYED.keys() | {
        'way/759193120',
        'way/1076517223',
        'way/957503108',
        'way/759191485',
        'way/759337787',
        'way/759147086',
        'way/759140894',
        'way/759132929',
        'way/759185166',
        'way/1474800684',
        'way/760176683',
        'way/760176685',
        # Facades with panels, rebuilt with the relief of facade_panels.py.
        'way/671978896',
        'way/759090364',
        'way/759129515',
        'way/759129516',
        'relation/11970573',
        'way/842784665',
        'way/957404988',
        'relation/11564998',
        'relation/11564999',
        'relation/12875606',
        'relation/12875607',
        'relation/11564915',
        # Ordinary college buildings with their own photo-based generators.
        'way/759079683',
        'way/759079685',
        'way/880036328',
        # Buildings the forecourt grade seats on its context pads.
        'way/759096561',
        'way/759096563',
        'way/759096564',
    }
    supported_places = {
        'library',
        'computer',
        'auditorium',
        'international-residence',
        'student-center',
        'east-gate',
        'donggao-gate',
        'east-campus-north-gate',
        'north-public-gate',
        'north-campus-north-gate',
        'quanxue-island',
        'veterinary-hospital',
    }
    if (
        set(args.building) - supported_buildings
        or set(args.landmark) - supported_places
    ):
        parser.error('Unsupported campus building or landmark for incremental export')
    if not (args.building or retired or args.landmark or args.fields):
        parser.error('Select a surveyed building, landmark or fields')
    target = args.output_root.resolve()
    from incremental_update import publication_lock, require_recovered

    with publication_lock(ROOT):
        require_recovered(ROOT)
        data = ROOT / 'public/data'
        latest = json.loads((data / 'landmarks.json').read_text())
        prior = json.loads((data / 'models.json').read_text())
        places = {l['id'] for l in latest}
        previously = {l['id'] for l in prior['landmarks']}
        missing = places - previously - set(args.landmark)
        if missing or previously - places or set(args.landmark) - places:
            parser.error(
                f'Catalogue and model release must include all landmark changes: {sorted(missing)}'
            )
        catalog = json.loads((data / 'buildings.json').read_text())
        previous_zones = {
            fid: z['id'] for z in prior['zones'] for fid in z['featureIds']
        }
        current_zones = {
            b['id']: b.get('chunk')
            for b in catalog
            if b['insideCampus'] and not b['landmark']
        }
        changed = {
            fid
            for fid in previous_zones.keys() | current_zones.keys()
            if previous_zones.get(fid) != current_zones.get(fid)
        }
        mapped = {l.get('osmId') for l in latest if l['id'] in args.landmark}
        if retired:
            registered = json.loads(
                (ROOT / 'data/retired-campus-buildings.json').read_text()
            )
            if retired - (registered.keys() & previous_zones.keys()) or retired & {
                b['id'] for b in catalog
            }:
                parser.error(
                    'Retired building IDs must be registered, in the prior manifest and absent from the new catalogue'
                )
        omitted = changed - set(args.building) - mapped - retired
        if omitted or set(args.building) - current_zones.keys():
            parser.error(
                f'Catalogue and model release must include all changed building assignments: {sorted(omitted)}'
            )
        before = snapshot(ROOT)
        copy_inputs(ROOT, target)
        if snapshot(ROOT) != before:
            raise RuntimeError('Formal inputs changed while staging')
    data = target / 'public/data'
    models = target / 'public/models'
    work = target / 'work'
    read = lambda key: json.loads((data / (key + '.json')).read_text())
    manifest = read('models')
    buildings = {b['id']: b for b in read('buildings') if b['insideCampus']}
    places = {l['id']: l for l in read('landmarks')}
    terrain = make_elevation(read('terrain'))
    civil_grade = load_grade(ROOT)

    def datum(b):
        """Elevation of build_campus.building_elevation for the graded pads.

        Buildings off the pads keep the datum the published scene was built with.
        """
        if b['id'] == WEST_LANE_APARTMENT:
            return WEST_LANE_DATUM
        pad = building_datum(b, None, civil_grade)
        if pad is None:
            return b['elevation']
        return pad + CIVIL_SHIFT if b['id'] == CIVIL else pad

    regraded = {
        fid
        for fid, b in buildings.items()
        if not b['landmark'] and abs(datum(b) - b['elevation']) > 0.005
    }
    if regraded - supported_buildings:
        raise ValueError(
            f'Regraded buildings lack an incremental generator: {sorted(regraded - supported_buildings)}'
        )
    path = target / 'blender/gxu-campus.blend'
    bpy.ops.wm.open_mainfile(filepath=str(path))
    bpy.context.preferences.filepaths.save_version = 0
    MATERIALS[:] = list(bpy.data.materials)
    colors = {m.name: i for i, m in enumerate(MATERIALS)}
    ensure_building_finishes(colors)
    source = bpy.data.collections['校园建筑 · 可编辑']
    objects = {o['featureId']: o for o in source.objects if o.get('featureId')}
    base_path = models / 'base.glb'
    original = current = base_path.read_bytes()
    updated = set()
    diagnostics = {}
    obstacles = []
    updates = set(args.building) | retired | regraded
    for key in args.landmark:
        if places[key].get('osmId') in buildings:
            updates.add(places[key]['osmId'])
    old_zones = {z['id']: z for z in manifest['zones']}
    zones = {
        z['id'] for z in old_zones.values() if updates.intersection(z['featureIds'])
    }
    ordinary = {fid for fid in updates - retired if not buildings[fid]['landmark']}
    zones.update(buildings[fid]['chunk'] for fid in ordinary)
    for zone in sorted(zones):
        z = old_zones.get(
            zone, {'id': zone, 'url': f'models/{zone}.glb', 'featureIds': []}
        )
        old_ids = set(z['featureIds'])
        members = [
            b
            for b in buildings.values()
            if b.get('chunk') == zone and not b['landmark']
        ]
        if (old_ids ^ {b['id'] for b in members}) - updates or not members:
            raise ValueError(f'Unexpected zone membership change: {zone}')
        dedicated = zone.startswith('chunk-dorm-')
        shared = old_ids and not dedicated
        boxes = replacement_boxes(objects, old_ids, updates & old_ids) if shared else {}
        changed_members = [b for b in members if b['id'] in ordinary]
        hall_patch = all(b['id'] in HALL_IDS for b in changed_members)
        for far in [True, False]:
            addition = Mesh()
            for b in changed_members:
                mesh = building_mesh(b, datum(b), colors, not far)
                if not mesh.f:
                    raise ValueError(f'Empty building mesh: {b["id"]}')
                obstacles.append((b['id'], 'base' if far else 'near', mesh))
                addition.extend(mesh)
                if not far:
                    old = objects.get(b['id'])
                    props = dict(old.items()) if old else {}
                    if b.get('form'):
                        props['archetype'] = b['form']['archetype']
                        if 'roofBasis' in b:
                            props['roofBasis'] = b['roofBasis']
                    prior_slots = list(old.data.materials) if old else []
                    if old:
                        remove(old)
                    obj = mesh.object(
                        b['name'],
                        source,
                        dict(
                            props,
                            featureId=b['id'],
                            chunk=zone,
                            layer='buildings',
                            sourceUrl=b['sourceUrl'],
                        ),
                    )
                    slots = list(obj.data.materials)
                    # Preserve editable slot numbers when rebuilding the same palette.
                    if set(slots) == set(prior_slots):
                        reorder_material_slots(obj, slots, prior_slots)
                    if b.get('form') or b['id'] in SURVEYED:
                        compact_form_source(obj)
            props = dict(layer='buildings', zone=zone, landmark='', sportsId='')
            if dedicated:
                (props['buildingId'],) = [b['id'] for b in members]
            near_path = models / (zone + '.glb')
            patch = (
                export(
                    addition,
                    'building-addition' if shared else zone,
                    work / 'patch.glb',
                    props,
                    far,
                )
                if addition.f
                else None
            )
            if shared:
                # Compact only the freshly exported hall faces. The membrane's
                # flat normals dominate this far patch; preserve the neighbours'
                # compressed primitives when it is spliced into the shared chunk.
                hall_compression = []
                if patch and far and hall_patch:
                    doc, payload = unpack(patch)
                    binary = bytearray(payload)
                    (node,) = doc['nodes']
                    hall_compression = optimize_node(doc, binary, node, far=True)
                    if hall_compression:
                        patch = pack(doc, binary)
                patch, stats = replace_in_chunk(
                    original if far else near_path.read_bytes(),
                    zone,
                    boxes,
                    patch,
                    far=far,
                )
                if hall_compression:
                    stats['hallCompression'] = hall_compression
                diagnostics[f'{zone}-{"far" if far else "near"}'] = stats
            if far:
                current = splice_nodes(current, patch, {zone})
                updated.add(zone)
            else:
                near_path.write_bytes(patch)
                z.update(attributes(patch), geometryBytes=geometry_bytes(patch))
        member_ids = [b['id'] for b in members]
        bounds = [
            op(b['bounds'][i] for b in members) + (0 if dedicated else offset)
            for i, op, offset in [(0, min, -2), (1, min, -2), (2, max, 2), (3, max, 2)]
        ]
        if set(member_ids) == old_ids:
            # Existing streaming envelopes can include facade projections beyond the footprint.
            bounds = [
                op(a, b) for op, a, b in zip((min, min, max, max), z['bounds'], bounds)
            ]
        z.update(featureIds=member_ids, bounds=bounds)
        if zone not in old_zones:
            manifest['zones'].append(z)
    for fid in retired:
        remove(objects[fid])
    entries = {l['id']: l for l in manifest['landmarks']}
    for key in args.landmark:
        l = places[key]
        fid = l.get('osmId') or key
        b = buildings.get(fid)
        z = (b or l).get('elevation')
        old = objects.get(fid)
        editable_props = dict(old.items()) if old else {}
        editable_props.pop('chunk', None)
        editable_props.update(
            landmark=key,
            layer='buildings',
            zone='',
            featureId=fid,
            sourceUrl=l['sourceUrl'],
        )
        if old:
            remove(old)
        props = dict(landmark=key, layer='buildings', zone='')
        node = 'landmark-' + key
        high = landmark(l, b, z, colors, True)
        low_mesh = landmark(l, b, z, colors, False)
        if not high.f or not low_mesh.f:
            raise ValueError(f'Empty landmark mesh: {key}')
        obstacles.extend([(key, 'near', high), (key, 'base', low_mesh)])
        high.object(l['name'], source, editable_props)
        raw = export(high, node, models / (key + '.glb'), props)
        entries[key] = dict(id=key, url=f'models/{key}.glb', **attributes(raw))
        low = export(
            low_mesh, node, work / 'patch.glb', props, far=key != 'new-east-gate'
        )
        current = splice_nodes(current, low, {node})
        updated.add(node)
    if args.fields:
        from east_north_fields import site_meshes

        for key, mesh in site_meshes(terrain, colors).items():
            if not key.startswith('east-field-') or not mesh.f:
                raise ValueError(key)
            props = dict(layer='vegetation')
            if obj := bpy.data.collections['道路水体与地形'].objects.get(key):
                remove(obj)
            raw = export(mesh, key, work / 'patch.glb', props, True)
            mesh.object(key, bpy.data.collections['道路水体与地形'], props)
            current = splice_nodes(current, raw, {key})
            updated.add(key)
    from vegetation_priorities import priority_positions

    trees = read('vegetation')
    from field_tree_review import reviewed_field_positions

    excluded, kept = reviewed_field_positions(ROOT)
    positions = {tuple(row[:2]) for row in trees}
    if positions & excluded or not kept <= positions:
        raise ValueError(
            'Prepared tree rows disagree with reviewed field tree positions'
        )
    removed_trees = sync_tree_instances(
        trees,
        excluded if args.fields else set(),
        obstacles,
        colors,
        grounds=selected_tree_grounds(buildings, ordinary, target),
    )
    for key in args.landmark:
        if sum(o.get('landmark') == key for o in source.objects) != 1:
            raise ValueError(f'Expected one editable landmark: {key}')
    manifest['treePriorityPositions'] = priority_positions(
        read('vegetation-zones'), trees
    )
    base_path.write_bytes(current)
    retained = validate_retained(original, current, updated)
    manifest['landmarks'] = [entries[k] for k in places]
    manifest['base'].update(attributes(current))
    (data / 'models.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2)
    )
    # Write the catalogue the staged copy was read from, patched with the new
    # datums only: the mesh generators may rewrite catalogue objects in place,
    # and that generator state must not reach the published catalogue.
    published = {b['id']: b for b in read('buildings')}
    for fid in regraded:
        published[fid]['elevation'] = round(datum(buildings[fid]), 2)
    (data / 'buildings.json').write_text(
        json.dumps(list(published.values()), ensure_ascii=False, separators=(',', ':'))
    )
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
    selection = work / 'source-selection.json'
    selection.write_text(
        json.dumps(
            dict(
                features=sorted(updates),
                landmarks=args.landmark,
                sites=sorted(k for k in updated if k.startswith('east-field-'))
                + [t['name'] for t in removed_trees],
            )
        )
    )
    run_checked(
        [
            bpy.app.binary_path,
            '-b',
            '--factory-startup',
            '--python-exit-code',
            '1',
            '-P',
            str(target / 'blender/validate_incremental_source.py'),
            '--',
            f'--baseline-root={ROOT}',
            '--update-kind=campus-features',
            f'--selection={selection}',
        ],
        target,
        'source-retention',
    )
    run_checked(
        [
            'node',
            '--experimental-strip-types',
            '--test',
            'scripts/test-campus.mjs',
            'scripts/test-streaming.mjs',
        ],
        target,
        'catalog-assets',
    )
    if ordinary:
        run_checked(
            [
                bpy.app.binary_path,
                '-b',
                '-t',
                '3',
                '--factory-startup',
                '--python-exit-code',
                '1',
                '-P',
                str(target / 'blender/validate_generic.py'),
                '--',
                *[f'--building={fid}' for fid in sorted(ordinary)],
            ],
            target,
            'ordinary-shipping',
        )
    report = dict(
        updatedNodes=sorted(updated),
        retainedBaseNodes=retained,
        chunks=diagnostics,
        removedTrees=removed_trees,
        retainedTrees=len(trees),
        regradedDatums={fid: published[fid]['elevation'] for fid in sorted(regraded)},
        initialModelBytes=len(current) + manifest['trees']['bytes'],
    )
    (work / 'feature-update.json').write_text(json.dumps(report, indent=2))
    (work / 'before.json').write_text(json.dumps(before))
    if args.publish:
        publish(ROOT, target, before)


if __name__ == '__main__':
    main()
