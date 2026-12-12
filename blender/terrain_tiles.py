"""Bake grass normals on the final base GLB before splitting it for culling."""

import numpy as np

import campus_draco
from preserve_glb_geometry import mesh_nodes_by_name
from terrain_normals import bake, decode

_DRACO = 'KHR_draco_mesh_compression'
_ATTRIBUTES = ('POSITION', 'NORMAL', 'TEXCOORD_0')


def _baked_mesh(doc, binary, primitives):
    parts = []
    offset = 0
    for primitive in primitives:
        ext = primitive['extensions'][_DRACO]
        view = doc['bufferViews'][ext['bufferView']]
        start = view.get('byteOffset', 0)
        data = memoryview(binary)[start : start + view['byteLength']]
        attrs, faces = decode(data, ext['attributes'])
        position, normal, uv, triangles = bake(
            attrs['POSITION'], attrs['NORMAL'], attrs['TEXCOORD_0'], faces
        )
        if triangles.shape != faces.shape:
            raise ValueError('Terrain bake changed the triangle count')
        parts.append((position, normal, uv, triangles + offset))
        offset += len(position)
    position, normal, uv, faces = (np.concatenate(rows) for rows in zip(*parts))
    return dict(zip(_ATTRIBUTES, (position, normal, uv))), faces


def _tiles(position, faces):
    # Bisect along the longer horizontal span. Dense forecourts get smaller tiles.
    centers = np.column_stack(
        [position[:, axis][faces].mean(axis=1) for axis in (0, 2)]
    )
    order = np.arange(len(faces), dtype=np.uint32)

    def split(rows, depth):
        if not depth or len(rows) < 2:
            yield faces[rows]
            return
        points = centers[rows]
        axis = np.ptp(points, axis=0).argmax()
        mid = len(rows) // 2
        rows[:] = rows[np.argpartition(points[:, axis], mid)]
        yield from split(rows[:mid], depth - 1)
        yield from split(rows[mid:], depth - 1)

    yield from split(order, 6)


def _encode_tile(attrs, triangles, material, views, accessors, binary, *, uv_bits=0):
    # Remap source indices only. Equal positions can have different UVs or normals.
    used, inverse = np.unique(triangles, return_inverse=True)
    faces = inverse.reshape(-1, 3)
    # Draco drops triangles with repeated indices. Give only the repeated
    # corners their own indices, preserving every bit of the baked attributes.
    a, b, c = faces.T
    rows, columns = np.nonzero(np.column_stack((a == b, (a == c) | (b == c))))
    if len(rows):
        columns += 1
        duplicates = used[faces[rows, columns]]
        faces[rows, columns] = len(used) + np.arange(len(rows))
        used = np.concatenate((used, duplicates))
    local = {key: values[used] for key, values in attrs.items()}
    # Level 3 decodes faster in WASM. Terrain keeps its original UV bits.
    body, ids, count, indices = campus_draco.encode(
        local, faces, pos=0, norm=14, uv=uv_bits, level=3
    )
    if indices != faces.size:
        raise ValueError('Draco changed the terrain triangle count')

    binary.extend(bytes(-len(binary) % 4))
    ext = dict(bufferView=len(views), attributes=ids)
    views.append(dict(buffer=0, byteOffset=len(binary), byteLength=len(body)))
    binary.extend(body)
    attributes = {}
    for key, values in local.items():
        attributes[key] = len(accessors)
        accessor = dict(componentType=5126, count=count, type=f'VEC{values.shape[1]}')
        if key == 'POSITION':
            accessor.update(min=values.min(0).tolist(), max=values.max(0).tolist())
        accessors.append(accessor)
    index = len(accessors)
    accessors.append(
        dict(
            componentType=5125 if count > 65535 else 5123, count=indices, type='SCALAR'
        )
    )
    return dict(
        material=material,
        attributes=attributes,
        indices=index,
        extensions={_DRACO: ext},
    )


def replace_terrain_tiles(doc, binary):
    """Replace only the logical terrain node, leaving obsolete resources for the outer packer."""
    node = mesh_nodes_by_name(doc)['terrain']
    if node['extras'].get('campusTerrainNormals'):
        return
    mesh = doc['meshes'][node['mesh']]
    primitives = mesh['primitives']
    (material,) = {p['material'] for p in primitives}
    attrs, faces = _baked_mesh(doc, binary, primitives)
    views, accessors = doc['bufferViews'], doc['accessors']
    tiles = [
        _encode_tile(attrs, part, material, views, accessors, binary)
        for part in _tiles(attrs['POSITION'], faces)
    ]
    if any(n is not node and n.get('mesh') == node['mesh'] for n in doc['nodes']):
        node['mesh'] = len(doc['meshes'])
        doc['meshes'].append(dict(mesh, primitives=tiles))
    else:
        mesh['primitives'] = tiles
    node['extras']['campusTerrainNormals'] = True
