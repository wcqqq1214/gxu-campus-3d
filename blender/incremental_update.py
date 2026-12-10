"""Stage and validate legacy incremental workers before publishing any assets."""

import argparse
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

# Site paving and its matching west-campus walk surface update together.
SITE_MESH_PREFIXES = ('site-', 'navigation-west-walk-')


def check_blend_growth(before, after):
    """Road and court updates bound growth on top of the editable baseline."""
    limit = before + 8 * 1024 * 1024
    if after > limit:
        raise ValueError(
            f'Editable scene grew from {before} to {after} bytes (limit {limit})'
        )


def snapshot(root):
    paths = [root / 'blender/gxu-campus.blend']
    paths += sorted((root / 'public').rglob('*'))
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in paths
        if p.is_file()
    }


def copy_inputs(root, candidate, *, source_root=None):
    """Build a candidate with the baseline scene/publication and current source files."""
    source = root if source_root is None else source_root
    folders = [(root, 'public'), (root, 'blender')]
    folders.extend(
        (source, name)
        for name in ('blender', 'data', 'scripts', 'lib', 'app/fonts', 'node_modules')
    )
    if any(
        candidate.resolve().is_relative_to((parent / name).resolve())
        for parent, name in folders
    ):
        raise ValueError('Candidate cannot be inside a copied input directory')
    candidate.mkdir(parents=True, exist_ok=False)
    shutil.copytree(root / 'public', candidate / 'public')
    for name in ('data', 'scripts', 'lib', 'app/fonts'):
        shutil.copytree(
            source / name,
            candidate / name,
            ignore=shutil.ignore_patterns('__pycache__'),
        )
    shutil.copytree(
        source / 'blender',
        candidate / 'blender',
        ignore=shutil.ignore_patterns(
            'gxu-campus.blend', '__pycache__', '*.blend[0-9]*'
        ),
    )
    shutil.copy2(
        root / 'blender/gxu-campus.blend', candidate / 'blender/gxu-campus.blend'
    )
    (candidate / 'work/model-checks').mkdir(parents=True)
    (candidate / 'node_modules').symlink_to(
        (source / 'node_modules').resolve(), target_is_directory=True
    )
    shutil.copy2(source / 'package.json', candidate / 'package.json')


def run_checked(command, candidate, name):
    log = candidate / 'work' / (name + '.log')
    print(f'Incremental check: {name} ({log})', flush=True)
    with log.open('w') as stream:
        result = subprocess.run(
            command, cwd=candidate, stdout=stream, stderr=subprocess.STDOUT
        )
    if result.returncode:
        raise RuntimeError(f'{name} failed; formal assets retained. See {log}')


def validate_candidate(root, candidate, blender, kind):
    checks = [
        (
            'source-retention',
            'validate_incremental_source.py',
            [f'--baseline-root={root}', f'--update-kind={kind}'],
        ),
        ('edges', 'validate_civil_edges.py', []),
        ('grade', 'validate_civil_grade.py', [f'--baseline-root={root}']),
        ('materials', 'validate_materials_entry.py', []),
        ('generic', 'validate_generic.py', ['--report-prefix=incremental-generic']),
    ]
    for name, script, args in checks:
        run_checked(
            [
                blender,
                '-b',
                '--factory-startup',
                '--disable-autoexec',
                '--python-exit-code',
                '1',
                '--python',
                str(candidate / 'blender' / script),
                '--',
                f'--check-root={candidate}',
                f'--report={candidate}/work/{name}.json',
                *args,
            ],
            candidate,
            name,
        )
    run_checked(
        [
            os.environ.get('NODE_BIN', 'node'),
            '--experimental-strip-types',
            '--test',
            'scripts/test-campus.mjs',
            'scripts/test-basketball.mjs',
        ],
        candidate,
        'assets',
    )


@contextmanager
def publication_lock(root):
    """Serialize publishers and input copies; keep the lock inode across runs."""
    (root / 'work').mkdir(parents=True, exist_ok=True)
    with (root / 'work/.incremental-publish.lock').open('a+b') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


def require_recovered(root):
    pending = sorted((root / 'work').glob('gxu-publish-*/recovery.json'))
    if pending:
        raise RuntimeError(
            f'Unresolved publication recovery; inspect before retrying: {pending}'
        )


def file_digest(path):
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except FileNotFoundError:
        return None


def write_recovery(directory, record):
    temporary = directory / 'recovery.tmp'
    temporary.write_text(json.dumps(record, indent=2) + '\n')
    os.replace(temporary, directory / 'recovery.json')


def publish(root, candidate, before):
    """Publish under a repository lock; retain recovery files if rollback is incomplete."""
    with publication_lock(root):
        require_recovered(root)
        return publish_locked(root, candidate, before)


def publish_locked(root, candidate, before):
    if snapshot(root) != before:
        raise RuntimeError(
            'Formal assets changed while building; candidate retained, nothing published'
        )
    after = snapshot(candidate)
    removed = set(before) - set(after)
    if removed:
        raise ValueError(
            f'Incremental update unexpectedly deleted files: {sorted(removed)}'
        )
    changed = [name for name, digest in after.items() if before.get(name) != digest]
    directory = Path(tempfile.mkdtemp(prefix='gxu-publish-', dir=root / 'work'))
    backup = directory / 'backup'
    prepared = directory / 'prepared'
    attempted = []
    retain = False
    record = {
        'state': 'publishing',
        'root': str(root.resolve()),
        'candidate': str(candidate.resolve()),
        'files': {
            name: {
                'before': before.get(name),
                'after': after[name],
                'backup': str(backup / name) if name in before else None,
            }
            for name in changed
        },
    }
    try:
        for name in changed:
            target = root / name
            if name in before:
                saved = backup / name
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, saved)
                if file_digest(saved) != before[name]:
                    raise RuntimeError(
                        f'Formal asset changed during preparation: {name}'
                    )
            ready = prepared / name
            ready.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(candidate / name, ready)
            if file_digest(ready) != after[name]:
                raise RuntimeError(f'Candidate changed during preparation: {name}')
        if snapshot(root) != before:
            raise RuntimeError(
                'Formal assets changed during preparation; nothing published'
            )
        write_recovery(directory, record)
        # Keep a recovery record on unexpected interruption until rollback completes.
        retain = True
        try:
            for name in changed:
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                if file_digest(target) != before.get(name):
                    raise RuntimeError(
                        f'Formal asset changed before replacement: {name}'
                    )
                # Record intent first: SIGINT can arrive after rename succeeds but
                # before Python resumes. Rollback reconciles either outcome by hash.
                attempted.append(name)
                os.replace(prepared / name, target)
            if snapshot(root) != after:
                raise RuntimeError('Formal assets changed during publication')
        except BaseException as error:
            failures = {}
            for name in reversed(attempted):
                try:
                    target = root / name
                    current = file_digest(target)
                    if current == before.get(name):
                        continue
                    if current != after[name]:
                        raise RuntimeError(
                            'Changed after installation; preserving external edit'
                        )
                    if name in before:
                        # Restore from a copy so every original backup survives a failed rollback.
                        ready = directory / 'restore' / name
                        ready.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(backup / name, ready)
                        if file_digest(ready) != before[name]:
                            raise RuntimeError('Backup digest mismatch')
                        if file_digest(target) != current:
                            raise RuntimeError(
                                'Changed during rollback; preserving external edit'
                            )
                        os.replace(ready, target)
                    else:
                        target.unlink()
                except BaseException as restore_error:
                    failures[name] = repr(restore_error)
            # A successful restore call is not enough: earlier restored files may
            # have changed while later files were recovering. Keep backups unless
            # every attempted target is back to its baseline (or absent if new).
            for name in attempted:
                try:
                    if file_digest(root / name) != before.get(name):
                        failures.setdefault(
                            name, 'Rollback verification differs from baseline'
                        )
                except BaseException as verify_error:
                    failures.setdefault(name, repr(verify_error))
            if failures:
                record.update(
                    state='rollback_incomplete',
                    attempted=attempted,
                    publicationError=repr(error),
                    rollbackErrors=failures,
                )
                journal_error = ''
                try:
                    write_recovery(directory, record)
                except BaseException as recovery_error:
                    journal_error = (
                        f'; recovery record update failed: {recovery_error!r}'
                    )
                raise RuntimeError(
                    f'Publication failed ({error!r}); rollback incomplete: {failures}. '
                    f'Recovery backups retained at {directory}{journal_error}'
                ) from error
            retain = False
            raise
        retain = False
    finally:
        if not retain:
            shutil.rmtree(directory)
    return changed


def staged_update(root, script):
    import bpy

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--output-root', type=Path, help='Keep a validated candidate without publishing'
    )
    args = parser.parse_args(
        sys.argv[sys.argv.index('--') + 1 :] if '--' in sys.argv else []
    )
    root = root.resolve()
    (root / 'work').mkdir(exist_ok=True)
    if args.output_root:
        candidate = args.output_root.resolve()
        if candidate == root or candidate in root.parents:
            raise ValueError('Candidate must be a new independent directory')
    else:
        directory = Path(tempfile.mkdtemp(prefix='incremental-', dir=root / 'work'))
        candidate = directory / 'candidate'
    with publication_lock(root):
        require_recovered(root)
        before = snapshot(root)
        copy_inputs(root, candidate)
        if snapshot(root) != before:
            raise RuntimeError(
                'Formal assets changed while copying inputs; nothing published'
            )
    worker = candidate / 'blender' / Path(script).name
    expression = f"import runpy; runpy.run_path({str(worker)!r}, init_globals={{'_INCREMENTAL_CANDIDATE': True}}, run_name='__main__')"
    run_checked(
        [
            bpy.app.binary_path,
            '-b',
            '--factory-startup',
            '--disable-autoexec',
            '--python-exit-code',
            '1',
            '--python-expr',
            expression,
        ],
        candidate,
        'update',
    )
    validate_candidate(
        root, candidate, bpy.app.binary_path, Path(script).stem.removeprefix('update_')
    )
    if snapshot(root) != before:
        raise RuntimeError(
            'Formal assets changed during candidate validation; nothing published'
        )
    changed = [] if args.output_root else publish(root, candidate, before)
    report = {
        'passed': True,
        'candidate': str(candidate),
        'published': changed,
        'initialBytes': sum(
            (candidate / 'public/models' / n).stat().st_size
            for n in ('base.glb', 'trees.glb')
        ),
    }
    (candidate / 'work/incremental-result.json').write_text(
        json.dumps(report, indent=2) + '\n'
    )
    print(json.dumps(report), flush=True)


def parse_candidate_args(doc, *, allow_base_root=False):
    parser = argparse.ArgumentParser(description=doc)
    parser.add_argument('--output-root', type=Path, required=True)
    if allow_base_root:
        parser.add_argument(
            '--base-root',
            type=Path,
            help='accepted candidate retaining other unpublished landmarks; candidate-only',
        )
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args(
        sys.argv[sys.argv.index('--') + 1 :] if '--' in sys.argv else []
    )
    if allow_base_root and args.publish and args.base_root:
        parser.error('--base-root is candidate-only; publish from a staged formal root')
    return args


def stage_candidate_copy(
    root, target, *, base_root=None, extra_dirs=(), extra_files=()
):
    base = root if base_root is None else base_root
    with publication_lock(base):
        require_recovered(base)
        before = snapshot(base)
        copy_inputs(base, target, source_root=root)
        for folder in extra_dirs:
            shutil.copytree(root / folder, target / folder, dirs_exist_ok=True)
        for name in extra_files:
            shutil.copy2(root / name, target / name)
        if snapshot(base) != before:
            raise RuntimeError('Inputs changed during candidate copy')
    (target / 'work/baseline.json').write_text(json.dumps(before))
    return before


def merge_source_refs(target, source_refs):
    references = json.loads((target / 'public/data/sources.json').read_text())
    fresh = {
        item['id']: item
        for item in json.loads((target / 'data/sources.json').read_text())
        if item['id'] in source_refs
    }
    references['sources'] = [
        fresh.pop(item['id'], item) for item in references['sources']
    ] + list(fresh.values())
    (target / 'public/data/sources.json').write_text(
        json.dumps(references, ensure_ascii=False, indent=2) + '\n'
    )


def update_manifest_assets(target, manifest, assets):
    for asset in assets:
        raw = (target / 'public' / asset['url']).read_bytes()
        asset.update(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    (target / 'public/data/models.json').write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2)
    )


def run_blender_checks(target, checks):
    import bpy

    for label, script, extra in checks:
        run_checked(
            [
                bpy.app.binary_path,
                '-b',
                '--factory-startup',
                '--disable-autoexec',
                '--python-exit-code',
                '1',
                '--python',
                str(target / 'blender' / script),
                '--',
                *extra,
            ],
            target,
            label,
        )


def run_node_tests(target, test_files, label='catalog-and-assets'):
    run_checked(
        [
            os.environ.get('NODE_BIN', 'node'),
            '--experimental-strip-types',
            '--test',
            *test_files,
        ],
        target,
        label,
    )


def capture_object_pointers(exclude=()):
    import bpy

    excluded = set(exclude)
    return {
        obj.name: (obj.as_pointer(), obj.data.as_pointer() if obj.data else None)
        for obj in bpy.context.scene.objects
        if obj not in excluded
    }


def assert_pointers_unchanged(unchanged):
    import bpy

    assert all(
        (
            bpy.data.objects[name].as_pointer(),
            bpy.data.objects[name].data.as_pointer()
            if bpy.data.objects[name].data
            else None,
        )
        == value
        for name, value in unchanged.items()
    )


def export_and_splice_detail(
    target,
    key,
    collection,
    export_props,
    high_mesh,
    low_mesh,
    detail_relpath,
    base_tmp_relpath,
):
    import bpy
    from detail_export import export_detail
    from incremental_glb import splice_nodes, validate_retained

    original = (target / 'public/models/base.glb').read_bytes()
    base_tmp = target / base_tmp_relpath
    for mesh, path in [(high_mesh, target / detail_relpath), (low_mesh, base_tmp)]:
        obj = mesh.object(key, collection, export_props)
        export_detail(obj, path)
        data = obj.data
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(data)
    updated = splice_nodes(original, base_tmp.read_bytes(), {key})
    validate_retained(original, updated, {key})
    (target / 'public/models/base.glb').write_bytes(updated)
    return updated


def finalize_candidate(
    root,
    target,
    before,
    allowed,
    report,
    report_relpath,
    *,
    publish_flag=False,
):
    changed = [p for p, h in snapshot(target).items() if before.get(p) != h]
    assert set(changed) <= allowed, changed
    report['changedFiles'] = changed
    (target / report_relpath).write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    )
    if publish_flag:
        publish(root, target, before)
    print(json.dumps(report, ensure_ascii=False), flush=True)


def run_landmark_gate_update(
    root,
    doc,
    *,
    gate_id,
    report_name,
    validator_label,
    validator_script,
    node_tests,
    allow_base_root=False,
    extra_dirs=('app', 'components'),
    extra_files=(),
    base_tmp_name=None,
):
    import bpy
    from campus_gates import campus_gate
    from geometry import MATERIALS
    from preserve_glb_geometry import mesh_nodes_by_name, unpack

    args = parse_candidate_args(doc, allow_base_root=allow_base_root)
    target = args.output_root.resolve()
    base = args.base_root.resolve() if allow_base_root and args.base_root else root
    before = stage_candidate_copy(
        root,
        target,
        base_root=base,
        extra_dirs=extra_dirs,
        extra_files=extra_files,
    )
    catalog = json.loads((target / 'public/data/landmarks.json').read_text())
    record = next(item for item in catalog if item['id'] == gate_id)
    source = next(
        item
        for item in json.loads((target / 'data/landmarks.json').read_text())
        if item['id'] == record['id']
    )
    record.update(source)
    record['sourceRefs'] = ['osm', record['reference'], *record['additionalReferences']]
    (target / 'public/data/landmarks.json').write_text(
        json.dumps(catalog, ensure_ascii=False, separators=(',', ':'))
    )
    merge_source_refs(target, record['sourceRefs'])

    bpy.ops.wm.open_mainfile(filepath=str(target / 'blender/gxu-campus.blend'))
    (old,) = [
        obj for obj in bpy.context.scene.objects if obj.get('landmark') == record['id']
    ]
    MATERIALS[:] = list(bpy.data.materials)
    colors = {material.name: i for i, material in enumerate(MATERIALS)}
    collection = old.users_collection[0]
    properties = dict(old.items())
    name = old.name
    unchanged = capture_object_pointers(exclude={old})
    high = campus_gate(record, record['elevation'], colors, True)
    low = campus_gate(record, record['elevation'], colors, False)
    key = 'landmark-' + gate_id
    original = (target / 'public/models/base.glb').read_bytes()
    export_props = dict(mesh_nodes_by_name(unpack(original)[0])[key].get('extras', {}))
    export_and_splice_detail(
        target,
        key,
        collection,
        export_props,
        high,
        low,
        f'public/models/{gate_id}.glb',
        f'work/{base_tmp_name or gate_id + "-base.glb"}',
    )
    old_mesh = old.data
    bpy.data.objects.remove(old, do_unlink=True)
    if not old_mesh.users:
        bpy.data.meshes.remove(old_mesh)
    high.object(
        name,
        collection,
        {**properties, 'modelingBasis': 'photo', 'reference': record['reference']},
    )
    assert_pointers_unchanged(unchanged)
    bpy.ops.wm.save_as_mainfile(
        filepath=str(target / 'blender/gxu-campus.blend'), compress=True
    )
    manifest = json.loads((target / 'public/data/models.json').read_text())
    update_manifest_assets(
        target,
        manifest,
        [
            manifest['base'],
            next(item for item in manifest['landmarks'] if item['id'] == record['id']),
        ],
    )
    run_blender_checks(
        target,
        [
            (
                'source-retention',
                'validate_incremental_source.py',
                [f'--baseline-root={base}', f'--update-kind={gate_id}'],
            ),
            (validator_label, validator_script, []),
        ],
    )
    run_node_tests(target, node_tests)
    allowed = {
        'blender/gxu-campus.blend',
        'public/models/base.glb',
        f'public/models/{gate_id}.glb',
        'public/data/models.json',
        'public/data/landmarks.json',
        'public/data/sources.json',
    }
    report = {
        'passed': True,
        'retainedSourceObjects': len(unchanged),
        'initialModelBytes': manifest['base']['bytes'] + manifest['trees']['bytes'],
    }
    finalize_candidate(
        root,
        target,
        before,
        allowed,
        report,
        f'work/{report_name}',
        publish_flag=args.publish,
    )


def run_base_only_build(root):
    script = root / 'blender/build_campus.py'
    namespace = {'__file__': str(script), '__name__': '__main__'}
    sys.argv.append('--base-only')
    try:
        exec(compile(script.read_text(), str(script), 'exec'), namespace)
    except SystemExit as exc:
        if exc.code not in (0, None):
            raise
    return namespace


def sync_source_surface_layers(base_meshes, *, include_shore_terrain=False):
    from low_planting import sync_source_low_planting
    from paving_geometry import sync_source_pavings
    from shore_geometry import sync_source_shores
    from site_geometry import sync_source_sites

    sync_source_pavings(base_meshes)
    sync_source_sites(base_meshes)
    if include_shore_terrain:
        sync_source_shores(base_meshes, include_terrain=True)
    else:
        sync_source_shores(base_meshes)
    sync_source_low_planting(base_meshes)


def replace_blend_object(old, mesh, *, name=None, props=None, compact=False):
    import bpy
    from huicui import compact_source

    target_name = old.name if name is None else name
    target_props = dict(old.items()) if props is None else props
    collection = old.users_collection[0]
    old_mesh = old.data
    bpy.data.objects.remove(old, do_unlink=True)
    if old_mesh and old_mesh.users == 0:
        bpy.data.meshes.remove(old_mesh)
    obj = mesh.object(target_name, collection, target_props)
    if compact:
        compact_source(obj)
    return obj


def update_tree_survivors(survivors, trees, tree_rotation):
    for obj, index in survivors:
        obj.name = f'树木示意-{index:04}'
        obj.rotation_euler.z = tree_rotation(*trees[index][:2])
        obj.location.z = trees[index][4]


def sync_source_trees(trees, tree_rotation, temp_prefix):
    import bpy
    from mathutils.kdtree import KDTree

    kd = KDTree(len(trees))
    for i, tree in enumerate(trees):
        kd.insert((tree[0], tree[1], 0), i)
    kd.balance()
    survivors = []
    for obj in list(bpy.data.objects):
        if not obj.name.startswith('树木示意-'):
            continue
        _, index, distance = kd.find((obj.location.x, obj.location.y, 0))
        if distance > 0.02:
            bpy.data.objects.remove(obj, do_unlink=True)
        else:
            obj.name = temp_prefix + str(index)
            survivors.append((obj, index))
    update_tree_survivors(survivors, trees, tree_rotation)
    assert len(survivors) == len(trees)


def draco_node_signature(doc, binary, node):
    result = []
    for primitive in doc['meshes'][node['mesh']]['primitives']:
        view = doc['bufferViews'][
            primitive['extensions']['KHR_draco_mesh_compression']['bufferView']
        ]
        start = view.get('byteOffset', 0)
        result.append(
            (
                doc['materials'][primitive['material']]['name'],
                hashlib.sha256(
                    binary[start : start + view['byteLength']]
                ).hexdigest(),
            )
        )
    return result


def diff_base_glb_nodes(previous_bytes, current_bytes, selected):
    from preserve_glb_geometry import mesh_nodes_by_name, unpack

    a, ab = unpack(previous_bytes)
    c, cb = unpack(current_bytes)
    old_nodes = mesh_nodes_by_name(a)
    new_nodes = mesh_nodes_by_name(c)
    changed, retained, removed = [], [], []
    for name, node in old_nodes.items():
        other = new_nodes.get(name)
        if other is None:
            assert name in selected, name
            removed.append(name)
            continue
        if draco_node_signature(a, ab, node) != draco_node_signature(c, cb, other):
            changed.append(name)
        else:
            retained.append(name)
    assert set(changed) <= selected, changed
    return changed, retained, removed, sorted(set(new_nodes) - set(old_nodes))
