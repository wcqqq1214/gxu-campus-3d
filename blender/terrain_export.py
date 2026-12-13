"""Keep graded ground and ordinary roads accurate after Draco quantization."""

import json
import re
import sys
import tempfile
from contextlib import nullcontext
from pathlib import Path

import bpy

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from export_attributes import omit_unused_uvs, omit_zero_area_terrain_faces
from preserve_glb_geometry import (
    compact_buffer_views,
    preserve_geometry,
    replace_compressed_node_parts,
)
from terrain_export_faces import omit_collapsed_terrain_triangles
from terrain_precision_config import load_precision_regions

TERRAIN_BITS = 18
ROAD_BITS = 18
ROAD_UV_BITS = 12
LOCAL_ROAD_UV_BITS = 11


def replace_precise_terrain(
    path,
    objects,
    *,
    terrain_only=False,
    planar_report_directory=None,
    precision_regions=None,
):
    if planar_report_directory is not None:
        if (
            not terrain_only
            or Path(path).resolve()
            == (
                Path(__file__).resolve().parents[1] / 'public/models/base.glb'
            ).resolve()
        ):
            raise ValueError(
                'Diagnostic dumps require an isolated terrain candidate export'
            )
    # Small local bed meshes already have their own high-resolution position
    # domain. Only the campus-wide ground uses the global precision pass.
    terrain = [
        o
        for o in objects
        if re.sub(r'\.\d{3,}$', '', o.name) == 'terrain' and o.get('layer') == 'terrain'
    ]
    if not terrain:
        return
    if len(terrain) != 1:
        raise ValueError('Expected one aggregated terrain object')
    if precision_regions is None:
        precision_regions = load_precision_regions(Path(__file__).resolve().parents[1])
    roads = [o for o in objects if re.sub(r'\.\d{3,}$', '', o.name) == 'roads']
    if not terrain_only and len(roads) != 1:
        raise ValueError('Expected one aggregated ordinary road object')
    # Ordinary materials share a position domain so common vertices decode
    # identically. Keep the textured service-road material's previous UV budget.
    exports = []
    if not terrain_only:
        exports.append((roads[0], ROAD_BITS, ROAD_UV_BITS, 'roads', None))
    exports.append((terrain[0], TERRAIN_BITS, 18, 'terrain', None))
    # The joined civil service roads use a small position domain. Match the
    # granular-texture UV precision without lowering position precision.
    if not terrain_only:
        exports.extend(
            (
                o,
                15,
                LOCAL_ROAD_UV_BITS,
                'paving-civil-platform-service-export',
                {'road'},
            )
            for o in objects
            if re.sub(r'\.\d{3,}$', '', o.name)
            == 'paving-civil-platform-service-export'
        )
    for obj, bits, uvbits, name, materials in exports:
        if name == 'terrain' and precision_regions:
            from terrain_precision import replace_with_local_precision

            replace_with_local_precision(
                path,
                obj,
                precision_regions,
                report_directory=planar_report_directory,
                fit_forecourt=not terrain_only,
                source_conformed=not terrain_only,
            )
            continue
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        with tempfile.TemporaryDirectory(prefix='gxu-ground-export-') as directory:
            precise = Path(directory) / 'ground.glb'
            from terrain_planar import planar_terrain_candidate

            candidate = (
                planar_terrain_candidate(
                    obj,
                    dump_directory=planar_report_directory,
                    shared_position_bounds=name == 'roads',
                )
                if name in ('terrain', 'roads')
                else nullcontext()
            )
            with (
                omit_zero_area_terrain_faces(obj, position_quantization_bits=bits),
                candidate as report,
                omit_unused_uvs(
                    deduplicate_vertices=name in ('terrain', 'roads'),
                    share_position_bounds=name == 'roads',
                ),
                omit_collapsed_terrain_triangles()
                if name == 'terrain'
                else nullcontext(),
            ):
                bpy.ops.export_scene.gltf(
                    filepath=str(precise),
                    export_format='GLB',
                    use_selection=True,
                    export_extras=True,
                    export_draco_mesh_compression_enable=True,
                    export_draco_mesh_compression_level=6,
                    export_draco_position_quantization=bits,
                    export_draco_texcoord_quantization=uvbits,
                    export_draco_normal_quantization=6,
                    export_materials='EXPORT',
                    export_cameras=False,
                    export_lights=False,
                )
                if report is not None and planar_report_directory is not None:
                    (planar_report_directory / 'simplification.json').write_text(
                        json.dumps(report, indent=2) + '\n'
                    )
            if name == 'terrain':
                replace_compressed_node_parts(path, name, [precise.read_bytes()])
            else:
                preserve_geometry(
                    precise.read_bytes(), path, [name], materials=materials
                )
    compact_buffer_views(path, optimize_jpegs=not terrain_only)


if __name__ == '__main__':
    import argparse
    import sys

    parser = argparse.ArgumentParser(
        description='Export only terrain into a candidate base copy; preserve the editable source and manifest.'
    )
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--target', type=Path, required=True)
    parser.add_argument(
        '--planar-report-directory',
        type=Path,
        help='Dump source arrays and bounded retriangulation report here',
    )
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    if not args.target.is_file():
        raise ValueError('Target must be an existing candidate copy of base.glb')
    root = Path(__file__).resolve().parents[1]
    if args.target.resolve() == (root / 'public/models/base.glb').resolve():
        raise ValueError(
            'Validate a candidate copy before replacing the published base'
        )
    bpy.ops.wm.open_mainfile(filepath=str(args.source.resolve()))
    replace_precise_terrain(
        args.target,
        [bpy.data.objects['terrain']],
        terrain_only=True,
        planar_report_directory=args.planar_report_directory,
    )
    print(
        'Candidate terrain export:', args.target, args.target.stat().st_size, flush=True
    )
