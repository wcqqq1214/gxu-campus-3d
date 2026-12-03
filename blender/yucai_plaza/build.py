"""Add the editable Yucai Plaza asset to a full or base-only campus build."""

import tempfile
from pathlib import Path

import bpy

from incremental_glb import splice_nodes

SITE = 'yucai-plaza'


def export_objects(objects, path):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in objects:
        obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(path),
        export_format='GLB',
        use_selection=True,
        export_extras=True,
        export_draco_mesh_compression_enable=True,
        export_draco_position_quantization=18,
        export_draco_texcoord_quantization=16,
    )


def add_to_base(path, ground, plants):
    asset = Path(__file__).resolve().parents[1] / 'assets' / (SITE + '.blend')
    with bpy.data.libraries.load(str(asset), link=False) as (source, loaded):
        names = set(source.objects)
        if not names or any(not name.startswith(SITE + '-') for name in names):
            raise ValueError(f'Unexpected plaza source objects in {asset}')
        loaded.objects = sorted(names)
    for obj in loaded.objects:
        if obj.name not in names or obj.get('siteId') != SITE:
            raise ValueError(
                f'Plaza object ID collision or missing site ID: {obj.name}'
            )
        collection = {'roads': ground, 'vegetation': plants}[obj['layer']]
        collection.objects.link(obj)
    with tempfile.TemporaryDirectory(prefix=SITE) as folder:
        donor = Path(folder) / 'plaza.glb'
        export_objects(loaded.objects, donor)
        merged = splice_nodes(path.read_bytes(), donor.read_bytes(), names)
    path.write_bytes(merged)
    return len(merged)
