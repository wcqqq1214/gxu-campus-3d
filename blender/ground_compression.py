"""Share Draco attributes on verified campus ground layers without moving corners."""

from collections import Counter
from copy import deepcopy

import numpy as np

from campus_draco import decode
from campus_draco import encode as encode_mesh
from college_chunk_budget import view_bytes
from preserve_glb_geometry import mesh_nodes_by_name
from terrain_budget import DRACO, connectivity_encoder, corner_rows, triangle_digest

GROUND = {
    'roads',
    'green',
    'north-campus-roads',
    'paving-civil-forecourt-service-export',
    'paving-civil-platform-service-export',
    'paving-six-b-plaza',
    'yucai-plaza-paving',
    'site-yucai-stone-paths',
    'site-south-gate-carriageway',
    'site-south-gate-axis-asphalt',
    'site-south-gate-axis-markings',
    'site-south-gate-axis-walkways',
    'site-south-gate-fork-markings',
    'site-south-gate-junction-pavement',
}
GROUND_PREFIXES = ('navigation-', 'site-mainwalk-', 'site-west-walk-', 'site-road-')
WEST_WALK = 'navigation-west-walk-'


def _candidates(doc):
    nodes = mesh_nodes_by_name(doc)
    uses = Counter(node['mesh'] for node in nodes.values())
    for name, node in nodes.items():
        if name not in GROUND and not name.startswith(GROUND_PREFIXES):
            continue
        if uses[node['mesh']] != 1:
            continue
        walk = name.startswith(WEST_WALK)
        if walk and node.get('extras', {}).get('layer') != 'navigation':
            continue
        minimum = 0 if walk else 32 * 1024
        for part in doc['meshes'][node['mesh']]['primitives']:
            ext = part.get('extensions', {}).get(DRACO)
            if (
                not ext
                or doc['bufferViews'][ext['bufferView']]['byteLength'] < minimum
                or (walk and 'TEXCOORD_0' in part['attributes'])
                or part.get('mode', 4) != 4
                or 'indices' not in part
                or part.get('targets')
                or 'material' not in part
                or doc['materials'][part['material']].get('name') == 'grass'
                or ext['attributes'].keys() != part['attributes'].keys()
                or set(part['attributes'])
                not in (
                    {'POSITION', 'NORMAL'},
                    {'POSITION', 'NORMAL', 'TEXCOORD_0'},
                )
            ):
                continue
            yield name, part


def _replace(doc, binary, part, encoded, attrs, faces):
    # The export shares accessor descriptors even between unrelated meshes.
    def clone(index):
        accessor = deepcopy(doc['accessors'][index])
        doc['accessors'].append(accessor)
        return len(doc['accessors']) - 1, accessor

    for key, index in part['attributes'].items():
        part['attributes'][key], accessor = clone(index)
        accessor['count'] = len(attrs[key])
        # Some source bounds describe the mesh before Draco quantization.
        for field, reduce in (('min', np.min), ('max', np.max)):
            if field in accessor:
                bound = reduce(attrs[key], axis=0)
                if not np.array_equal(
                    bound, np.asarray(accessor[field], dtype=bound.dtype)
                ):
                    accessor[field] = bound.tolist()
    part['indices'], indices = clone(part['indices'])
    maximum = int(faces.max())
    if 'min' in indices:
        indices['min'] = [int(faces.min())]
    if 'max' in indices:
        indices['max'] = [maximum]
    if maximum >= 65535:
        indices['componentType'] = 5125
    elif maximum >= 255 and indices['componentType'] == 5121:
        indices['componentType'] = 5123

    binary.extend(b'\0' * (-len(binary) % 4))
    part['extensions'][DRACO]['bufferView'] = len(doc['bufferViews'])
    doc['bufferViews'].append(
        dict(buffer=0, byteOffset=len(binary), byteLength=len(encoded))
    )
    binary.extend(encoded)


def compact_ground(doc, binary):
    """Append smaller verified streams and return logical names for splice_nodes."""
    candidates = list(_candidates(doc))
    changed = set()
    if not candidates:
        return changed
    with connectivity_encoder() as encode:
        for name, part in candidates:
            original = view_bytes(doc, binary, part)
            ext = part['extensions'][DRACO]
            ids = ext['attributes']
            walk = name.startswith(WEST_WALK)
            if walk:
                # Preserve the last decoded coordinates, including signed zero.
                before, faces = decode(original, {'POSITION': ids['POSITION']})
                points, inverse = np.unique(
                    corner_rows(before), axis=0, return_inverse=True
                )
                encoded, ids, _, _ = encode_mesh(
                    {'POSITION': points.view(np.float32)}, inverse.ravel()[faces], pos=0
                )
            else:
                encoded = encode(original)
            if len(encoded) >= len(original):
                continue
            if not walk:
                before, faces = decode(original, ids)
            after, new_faces = decode(encoded, ids)
            if faces.shape != new_faces.shape or triangle_digest(
                before, faces
            ) != triangle_digest(after, new_faces):
                continue
            if walk:
                del part['attributes']['NORMAL']
                ext['attributes'] = ids
            _replace(doc, binary, part, encoded, after, new_faces)
            changed.add(name)
    if changed:
        doc['buffers'][0]['byteLength'] = len(binary)
    return changed


def optimize_base(path, *, verges=None):
    """Optimize a finished campus base GLB in place and return its final byte size."""
    from pathlib import Path
    from tempfile import TemporaryDirectory

    from incremental_glb import pack, splice_nodes
    from preserve_glb_geometry import unpack
    from terrain_tiles import replace_terrain_tiles

    path = Path(path)
    original = path.read_bytes()
    doc, payload = unpack(original)
    binary = bytearray(payload)
    del payload

    changed = compact_ground(doc, binary)
    replace_terrain_tiles(doc, binary)
    from library_ground_tiles import sink_tiles

    sink_tiles(doc, binary)
    changed.add('terrain')
    if verges:
        from road_verge_meshes import replace_export

        changed.update(replace_export(doc, binary, verges))
    candidate = pack(doc, binary)
    del doc, binary
    optimized = splice_nodes(original, candidate, changed)

    # Publish only after the complete replacement has been written successfully.
    with TemporaryDirectory(dir=path.parent) as folder:
        staged = Path(folder) / path.name
        staged.write_bytes(optimized)
        staged.replace(path)
    return len(optimized)
