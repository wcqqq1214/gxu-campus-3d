"""Refit the bounded native grass to the final Draco road triangle planes."""

import bpy
import numpy as np

from campus_draco import decode
from college_chunk_budget import DRACO, view_bytes
from forecourt_road_bed import finish_bed
from geometry import Mesh
from next_terrain_east import FORECOURT, FORECOURT_FADE
from preserve_glb_geometry import mesh_nodes_by_name, pack_glb, unpack
from shore_geometry import bounds
from terrain_budget import compact_connectivity


def forecourt_extent():
    x0, y0, x1, y1 = bounds(FORECOURT)
    return (
        x0 - FORECOURT_FADE,
        y0 - FORECOURT_FADE,
        x1 + FORECOURT_FADE,
        y1 + FORECOURT_FADE,
    )


def refit_decoded_forecourt(obj, target):
    doc, buf = unpack(target.read_bytes())
    node = mesh_nodes_by_name(doc)['roads']
    if any(k in node for k in ('matrix', 'translation', 'rotation', 'scale')):
        raise ValueError('Expected world-aligned campus roads')
    roads, soil = Mesh(), Mesh()
    colors = {'grass': 0, 'path': 1, 'curb': 2, 'asphalt': 3}
    x0, y0, x1, y1 = forecourt_extent()
    for part in doc['meshes'][node['mesh']]['primitives']:
        name = doc['materials'][part['material']]['name']
        if name not in ('path', 'curb', 'asphalt'):
            continue
        attrs, faces = decode(
            view_bytes(doc, buf, part), part['extensions'][DRACO]['attributes']
        )
        xyz = attrs['POSITION'][:, [0, 2, 1]].copy()
        xyz[:, 1] *= -1
        tris = xyz[faces]
        lo, hi = tris.min(axis=1), tris.max(axis=1)
        selected = (
            (hi[:, 0] >= x0) & (lo[:, 0] <= x1) & (hi[:, 1] >= y0) & (lo[:, 1] <= y1)
        )
        for tri in tris[selected].tolist():
            roads.face(tri, colors[name])

    original = obj.data
    original.calc_loop_triangles()
    coords = [tuple(v.co) for v in original.vertices]
    uv = original.uv_layers.active
    for tri in original.loop_triangles:
        soil.face(
            [coords[i] for i in tri.vertices],
            colors['grass'],
            [tuple(uv.data[k].uv) for k in tri.loops],
        )
    fitted = finish_bed(roads, soil, colors, decoded_roads=True)
    # finish_bed may retain unused source vertices. Export only referenced corners.
    xyz = np.asarray(fitted.v, dtype=np.float32)[np.asarray(fitted.f)]
    mesh = bpy.data.meshes.new('forecourt-decoded-grass')
    mesh.from_pydata(
        xyz.reshape(-1, 3).tolist(),
        [],
        np.arange(xyz.shape[0] * 3).reshape(-1, 3).tolist(),
    )
    material = original.materials[original.polygons[0].material_index]
    mesh.materials.append(material)
    layer = mesh.uv_layers.new(name=uv.name)
    layer.data.foreach_set(
        'uv',
        np.asarray(
            [fitted.face_uvs[i] for i in range(len(fitted.f))], dtype=np.float32
        ).ravel(),
    )
    obj.data = mesh
    bpy.data.meshes.remove(original)


def compact_forecourt(path):
    """Share Draco corners on the isolated grass before checking its welded seam."""
    doc, binary = unpack(path.read_bytes())
    (node,) = mesh_nodes_by_name(doc).values()
    (p,) = doc['meshes'][node['mesh']]['primitives']
    ext = p['extensions'][DRACO]
    payload, _, proof = compact_connectivity(
        view_bytes(doc, binary, p), ext['attributes'], lossless_positions=True
    )
    offset = (len(binary) + 3) & ~3
    doc['bufferViews'][ext['bufferView']] = dict(
        buffer=0, byteOffset=offset, byteLength=len(payload)
    )
    attrs, _ = decode(payload, ext['attributes'])
    for name, i in p['attributes'].items():
        accessor = doc['accessors'][i]
        accessor['count'] = proof['newVertices']
        if 'min' in accessor:
            accessor['min'] = attrs[name].min(axis=0).tolist()
        if 'max' in accessor:
            accessor['max'] = attrs[name].max(axis=0).tolist()
    idx = doc['accessors'][p['indices']]
    if 'max' in idx:
        idx['max'] = [proof['newVertices'] - 1]
    path.write_bytes(pack_glb(doc, binary + bytes(offset - len(binary)) + payload))
