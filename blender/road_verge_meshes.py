"""Dry campus shoulders and the vertical lake road rim, in ENU metres.

road_verge_meshes.npz combines the stage 20 road-edge survey (beds) with
the lake rim panels (rim20). vertices are float32 ENU, faces are zero-based
triangles, names[material] gives each face's palette key. group identifies
a continuous strip, or -1 for the lake rim. Each section contributes six
grass triangles and, only where the bottom edge joins the grass, two sides.
"""

from pathlib import Path

import numpy as np

from geometry import Mesh
from preserve_glb_geometry import mesh_nodes_by_name


def _unit_faces(points):
    a, b, c = points.astype(float).transpose(1, 0, 2)
    n = np.cross(b - a, c - a)
    return n / np.linalg.norm(n, axis=1)[:, None]


def _web(xyz):
    result = xyz[:, [0, 2, 1]].astype(np.float32)
    result[:, 2] *= -1
    return result


class _Verge(Mesh):
    def __init__(self, vertices, faces, labels, colors, smooth=None):
        super().__init__()
        used, ids = np.unique(faces, return_inverse=True)
        self.v = vertices[used].tolist()
        self.f = ids.reshape(-1, 3).tolist()
        self.m = [colors[key] for key in labels]
        self.labels = labels
        self.smooth = None if smooth is None else smooth[used].astype(np.float32)
        if self.smooth is not None:
            self.xy_uv_materials.add(colors['grass'])

    def object(self, name, collection, props=None):
        obj = super().object(name, collection, props)
        if self.smooth is not None:
            obj.data.polygons.foreach_set(
                'use_smooth', np.ones(len(self.f), dtype=bool)
            )
            obj.data.normals_split_custom_set_from_vertices(self.smooth.tolist())
        return obj

    def geometry(self, key, textured):
        v = np.asarray(self.v, dtype=np.float32)
        f = np.asarray(self.f, dtype=np.uint32)
        if self.smooth is not None:
            uv = v[:, :2] / 4
            uv[:, 1] = 1 - uv[:, 1]
            return dict(POSITION=_web(v), NORMAL=_web(self.smooth), TEXCOORD_0=uv), f

        tri = v[f[self.labels == key]]
        n = _unit_faces(tri)
        attrs = dict(
            POSITION=_web(tri.reshape(-1, 3)), NORMAL=_web(n).repeat(3, axis=0)
        )
        if textured:
            # Same dominant-axis projection as Mesh.object for vertical faces.
            axes = np.array([[1, 2], [0, 2]])[abs(n).argmax(1)]
            uv = np.take_along_axis(tri, axes[:, None, :], axis=2).reshape(-1, 2) / 4
            uv[:, 1] = 1 - uv[:, 1]
            attrs['TEXCOORD_0'] = uv
        # Share complete corner tuples, retaining hard turns and UV seams.
        records = np.column_stack(list(attrs.values()))
        _, first, ids = np.unique(
            records.view(f'V{records.strides[0]}').ravel(),
            return_index=True,
            return_inverse=True,
        )
        return {k: a[first] for k, a in attrs.items()}, ids.reshape(-1, 3)


def build(colors):
    with np.load(Path(__file__).with_suffix('.npz')) as source:
        v, f = source['vertices'], source['faces']
        labels = source['names'][source['material']]
        group = source['group']

    # Average incident unit normals before partitioning. Exclude the vertical lip.
    grass = np.flatnonzero(labels == 'grass')
    faces = f[grass]
    sums = np.zeros(v.shape, dtype=float)
    np.add.at(sums, faces.ravel(), _unit_faces(v[faces]).repeat(3, axis=0))
    used = np.unique(faces)
    sums[used] /= np.linalg.norm(sums[used], axis=1)[:, None]

    # All surveyed strips fit within 360 m. Keep each intact in its midpoint cell.
    cells = {}
    for rows in np.split(grass, np.flatnonzero(np.diff(group[grass])) + 1):
        xy = v[f[rows], :2].reshape(-1, 2)
        cell = np.floor((xy.min(0) + xy.max(0)) / 720).astype(int)
        cells.setdefault(tuple(cell), []).append(rows)

    meshes = {}
    for cell in sorted(cells):
        name = 'paving-campus-verge-' + '-'.join(str(i).replace('-', 'm') for i in cell)
        rows = np.concatenate(cells[cell])
        meshes[name] = _Verge(v, f[rows], labels[rows], colors, sums)
    rim = group < 0
    # Strip 9648 is the old footway's 22 cm end cap at the water tower.
    # Its deck is retired in campus_path_cleanup.tower_arcade. Both side
    # triangles would otherwise project through the new circular floor.
    tower = group == 9648
    if np.count_nonzero(tower) != 2 or not np.all(
        np.abs(v[f[tower], :2] - (243.056, 50.012)) < (0.124, 0.025)
    ):
        raise ValueError('Re-register the water tower footway cap')
    # The isolated end of the north Huicui kerb is inside the continuous
    # drop-off. Remove it before indexing the material-specific exports.
    hotel = group == 8281
    if (
        np.count_nonzero(hotel) != 2
        or not np.all(np.abs(v[f[hotel], :2] - (-68.412, -593.805)) < (0.077, 0.006))
        or not np.all(labels[hotel] == 'curb')
    ):
        raise ValueError('Re-register the hotel entrance end cap')
    sides = ~rim & (labels != 'grass') & ~tower & ~hotel
    meshes['paving-campus-verge-sides'] = _Verge(v, f[sides], labels[sides], colors)
    meshes['paving-lake-road-rim'] = _Verge(v, f[rim], labels[rim], colors)
    return meshes


def replace_export(doc, binary, meshes):
    """Replace only these meshes before the existing final splice removes old views."""
    from terrain_tiles import _encode_tile

    nodes = mesh_nodes_by_name(doc)
    for name, source in meshes.items():
        node = nodes[name]
        mesh = doc['meshes'][node['mesh']]
        parts = mesh['primitives']
        # Resolve within this node: the campus can contain multiple grass materials.
        by_name = {doc['materials'][p['material']]['name']: p for p in parts}
        if len(by_name) != len(parts) or by_name.keys() != set(source.labels):
            raise ValueError(f'Unexpected road verge materials on {name}')
        for key, part in by_name.items():
            attrs, faces = source.geometry(key, 'TEXCOORD_0' in part['attributes'])
            part.update(
                _encode_tile(
                    attrs,
                    faces,
                    part['material'],
                    doc['bufferViews'],
                    doc['accessors'],
                    binary,
                    uv_bits=22,
                )
            )
        if source.smooth is not None:
            node['extras']['campusTerrainNormals'] = True
    return meshes.keys()
