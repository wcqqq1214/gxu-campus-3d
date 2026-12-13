"""Bake grass normals on the final base GLB before splitting it for culling."""

import json
from pathlib import Path

import numpy as np

import campus_draco
from preserve_glb_geometry import mesh_nodes_by_name
from terrain_normals import bake, decode
from terrain_paving import close_paving_gaps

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


def _join_web_seams(attrs, faces):
    """Bridge five cracks on the quantized surface, before the culling split."""
    groups = json.loads(Path(__file__).with_name('terrain_web_joins.json').read_text())
    pos, normal, uv = (attrs[k] for k in _ATTRIBUTES)
    east = [row[0] for group in groups.values() for row in group['corners']]
    candidates = np.flatnonzero(np.isin(pos[:, 0], np.asarray(east, np.float32)))
    # The two exports share exact E, -N and UV. At seam 236 the UV selects
    # the local (26-bit) ends of the edges meeting the lower terrace.
    points = np.column_stack((pos[candidates][:, [0, 2]], uv[candidates]))
    additions = []
    for name, group in groups.items():
        corners = np.asarray(group['corners'], dtype=np.float32)
        rebuilt = np.asarray(group.get('rebuiltU', corners[:, 1]), dtype=np.float32)
        indices = []
        for row, height in zip(corners, rebuilt):
            hits = candidates[(points == row[[0, 2, 3, 4]]).all(axis=1)]
            u = pos[hits, 1]
            hits = hits[(u == row[1]) | (u == height)]
            if not len(hits) or np.ptp(pos[hits, 1]):
                raise ValueError(f'Terrain seam {name} changed at {row[:3]}')
            # Only use the reference normal to distinguish coincident copies.
            if len(hits) > 1:
                error = np.linalg.norm(normal[hits] - row[5:], axis=1)
                if error.min() > 0.001:
                    raise ValueError(f'Ambiguous terrain seam {name} at {row[:3]}')
                indices.append(hits[error.argmin()])
            else:
                indices.append(hits[0])
        additions.append(np.asarray(indices, dtype=faces.dtype)[group['faces']])
    additions = np.concatenate(additions)
    _split_steep_corners(attrs, additions)
    return np.concatenate((faces, additions))


def _split_steep_corners(attrs, additions):
    """Give wall-like joins their own flat normals and vertical metre UVs."""
    pos = attrs['POSITION']
    a, b, c = pos[additions].astype(float).transpose(1, 0, 2)
    normals = np.cross(b - a, c - a)
    # Mesh.object chooses the dominant axis in ENU order. Here Y is up.
    axis = np.abs(normals[:, [0, 2, 1]]).argmax(axis=1)
    steep = axis != 2
    xyz = pos[additions[steep]]
    n = normals[steep]
    n /= np.linalg.norm(n, axis=1)[:, None]
    horizontal = np.where(axis[steep, None] == 0, -xyz[:, :, 2], xyz[:, :, 0])
    uv = np.stack((horizontal / 4, 1 - xyz[:, :, 1] / 4), axis=-1)
    additions[steep] = len(pos) + np.arange(xyz.size // 3).reshape(-1, 3)
    attrs['POSITION'] = np.vstack((pos, xyz.reshape(-1, 3)))
    attrs['NORMAL'] = np.vstack((attrs['NORMAL'], n.astype('f').repeat(3, axis=0)))
    attrs['TEXCOORD_0'] = np.vstack((attrs['TEXCOORD_0'], uv.reshape(-1, 2)))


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
    faces = _join_web_seams(attrs, faces)
    faces = close_paving_gaps(attrs, faces)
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
