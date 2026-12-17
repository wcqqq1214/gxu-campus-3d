"""Use the native reading-court break lines on the final decoded terrain.

Web terrain has its own triangulation and smoothing. Cut it after partitioning
so that the other culling tiles retain their original bounds and payloads.
"""

import json
from pathlib import Path

import numpy as np

from library_excavation import SUBGRADE, excavate, library_frame
from preserve_glb_geometry import mesh_nodes_by_name
from terrain_normals import decode
from terrain_tiles import _encode_tile


def cut_tile(doc, binary, primitive, frame, low, high):
    ext = primitive['extensions']['KHR_draco_mesh_compression']
    view = doc['bufferViews'][ext['bufferView']]
    start = view.get('byteOffset', 0)
    data = binary[start : start + view['byteLength']]
    attrs, faces = decode(data, ext['attributes'])
    pos = attrs['POSITION']
    xy = pos[:, [0, 2]] * [1, -1]
    points = xy[faces]
    keep = np.ones(len(faces), dtype=bool)
    active = np.all((points.max(1) > low) & (points.min(1) < high), axis=1)
    extra = {k: [] for k in attrs}
    for i in np.flatnonzero(active):
        triangle = [
            (
                *frame.local(*xy[k], float(pos[k, 1])),
                *attrs['TEXCOORD_0'][k].tolist(),
                *attrs['NORMAL'][k].tolist(),
            )
            for k in faces[i]
        ]
        pieces = excavate(triangle)
        if not pieces:
            continue
        keep[i] = False
        for piece in pieces:
            for x, y, z, u, v, *normal in piece:
                east, north = frame.xy(x, y)
                extra['POSITION'].append((east, z, -north))
                extra['TEXCOORD_0'].append((u, v))
                extra['NORMAL'].append(
                    (0, 1, 0) if z == SUBGRADE else normal / np.linalg.norm(normal)
                )
    if keep.all():
        return None
    for k in attrs:
        attrs[k] = np.vstack([attrs[k], np.asarray(extra[k], dtype=np.float32)])
    new = np.arange(len(pos), len(attrs['POSITION']), dtype=np.uint32).reshape(-1, 3)
    return _encode_tile(
        attrs,
        np.vstack([faces[keep], new]),
        primitive['material'],
        doc['bufferViews'],
        doc['accessors'],
        binary,
    )


def sink_tiles(doc, binary):
    node = mesh_nodes_by_name(doc)['terrain']
    if node['extras'].get('GXU_ReadingCourt'):
        return
    buildings = Path(__file__).resolve().parents[1] / 'public/data/buildings.json'
    arch = next(
        b['architecture']
        for b in json.loads(buildings.read_text())
        if b['id'] == 'relation/11564702'
    )
    frame, low, high = library_frame(arch)
    parts = doc['meshes'][node['mesh']]['primitives']
    changed = []
    for i, part in enumerate(parts):
        box = doc['accessors'][part['attributes']['POSITION']]
        x, _, z = box['min']
        xx, _, zz = box['max']
        if xx <= low[0] or x >= high[0] or -z <= low[1] or -zz >= high[1]:
            continue
        cut = cut_tile(doc, binary, part, frame, low, high)
        if cut:
            changed.append(i)
            parts[i] = cut
    if not changed:
        raise ValueError('Reading court missed the terrain tiles')
    node['extras']['GXU_ReadingCourt'] = True
    print('Reading court tiles', changed, flush=True)
