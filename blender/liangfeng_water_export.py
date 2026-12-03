"""Fit the small channel to the decoded lake planes of this particular export."""

from pathlib import Path
from tempfile import TemporaryDirectory

from campus_draco import decode
from detail_export import export_detail
from incremental_glb import splice_nodes
from liangfeng_channel import WATER, shore_edges, water_faces
from liangfeng_lake_bridge import axis
from preserve_glb_geometry import mesh_nodes_by_name, unpack


def join_exported_lakes(path, channel):
    raw = path.read_bytes()
    doc, binary = unpack(raw)
    nodes = mesh_nodes_by_name(doc)
    lake = doc['meshes'][nodes['water']['mesh']]
    points = []
    for prim in lake['primitives']:
        if doc['materials'][prim['material']]['name'] != 'water':
            continue
        ext = prim['extensions']['KHR_draco_mesh_compression']
        view = doc['bufferViews'][ext['bufferView']]
        start = view.get('byteOffset', 0)
        attrs, _ = decode(binary[start : start + view['byteLength']], ext['attributes'])
        points.extend((float(x), float(-z), float(y)) for x, y, z in attrs['POSITION'])
    polygons = list(water_faces(shore_edges(points), axis))
    mesh = channel.data
    if len(polygons) != len(mesh.polygons):
        raise ValueError('Unexpected Liangfeng water sections')
    for face, poly in zip(mesh.polygons, polygons, strict=True):
        for index, co in zip(face.vertices, poly, strict=True):
            mesh.vertices[index].co = co
    mesh.update()
    with TemporaryDirectory() as directory:
        donor = Path(directory) / 'channel.glb'
        export_detail(channel, donor)
        path.write_bytes(splice_nodes(raw, donor.read_bytes(), {WATER}))
