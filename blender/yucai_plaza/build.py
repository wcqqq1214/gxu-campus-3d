"""Add the editable Yucai Plaza asset to a full or base-only campus build."""

import tempfile
from pathlib import Path

import bpy

from incremental_glb import splice_nodes

SITE = 'yucai-plaza'
EAST_TREE = SITE + '-garden-tree-01'


def fit_east_tree(tree):
    """Fit the broad crown east of the laboratory's south steps, in metres.

    GXU 1021/18800 and BV18T411X7PP at 00:58–01:01 and 01:30 show
    low, spreading crowns below the hall lintel. Aerial crown width does
    not give trunk height. Only this instance changes, leaving the other
    24 copies of the shared mesh intact. These are visual estimates.
    """
    if tree.name != EAST_TREE or tree.get('siteId') != SITE or tree.parent:
        raise ValueError('Expected the east plaza tree in campus coordinates')
    points = [v.co for v in tree.data.vertices]
    low = [min(v[i] for v in points) for i in range(3)]
    size = [max(v[i] for v in points) - low[i] for i in range(3)]
    # East-west, north-south, height including the buried 0.10 m of trunk.
    tree.scale = tuple(span / extent for span, extent in zip((20.6, 17.85, 13.5), size))
    tree.location.z = 3.08 - 0.10 - low[2] * tree.scale.z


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
        if obj.name == EAST_TREE and all(abs(s - 3.824933) < 1e-5 for s in obj.scale):
            # Compatibility with the old plaza asset's uniformly scaled tree.
            fit_east_tree(obj)
    with tempfile.TemporaryDirectory(prefix=SITE) as folder:
        donor = Path(folder) / 'plaza.glb'
        export_objects(loaded.objects, donor)
        merged = splice_nodes(path.read_bytes(), donor.read_bytes(), names)
    path.write_bytes(merged)
    return len(merged)
