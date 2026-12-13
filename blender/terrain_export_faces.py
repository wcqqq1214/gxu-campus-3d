"""Clean the final terrain triangle indices on their actual Draco position grid."""

from contextlib import contextmanager
from copy import copy

import bpy
import numpy as np
from io_scene_gltf2.io.exp.binary_data import BinaryData


def _clean_indices(primitive, bits):
    position = primitive.attributes['POSITION']
    xyz = np.frombuffer(position.buffer_view.data, dtype='<f4').reshape(-1, 3)
    index = primitive.indices
    dtype = {5121: 'u1', 5123: '<u2', 5125: '<u4'}[index.component_type]
    triangles = np.frombuffer(index.buffer_view.data, dtype=dtype).reshape(-1, 3)
    minimum = xyz.min(axis=0)
    extent = (xyz.max(axis=0) - minimum).max()
    if extent == 0:
        return
    levels = (1 << bits) - 1
    grid = np.floor(
        (xyz - minimum) * np.float32(levels / float(extent)) + np.float32(0.5)
    )
    decoded = (grid * np.float32(float(extent) / levels) + minimum).astype(np.float64)
    a, b, c = decoded[triangles].transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    keep = np.any(normal != 0, axis=1)

    if primitive.material.double_sided and primitive.material.alpha_mode in (
        None,
        'OPAQUE',
    ):
        # One opaque, two-sided terrain material draws both sides of a face.
        # Oppositely wound copies can have different corner normals and fight
        # for the same depth. Retain a real upward-facing triangle when present.
        _, vertex = np.unique(decoded, axis=0, return_inverse=True)
        keys = np.sort(vertex.ravel()[triangles], axis=1)
        order = np.argsort(normal[:, 1] < 0, kind='stable')
        _, unique = np.unique(keys[order], axis=0, return_index=True)
        first = order[unique]
    else:
        oriented = np.take_along_axis(
            triangles, (triangles.argmin(axis=1)[:, None] + np.arange(3)) % 3, axis=1
        )
        _, first = np.unique(oriented, axis=0, return_index=True)
    selected = np.sort(first[keep[first]])
    if not len(selected) or len(selected) == len(triangles):
        return
    indices = triangles[selected]
    replacement = copy(index)
    replacement.buffer_view = BinaryData(
        indices.tobytes(), index.buffer_view.bufferViewTarget
    )
    replacement.count = indices.size
    if index.min is not None:
        replacement.min = [int(indices.min())]
    if index.max is not None:
        replacement.max = [int(indices.max())]
    primitive.indices = replacement


class glTF2ExportUserExtension:
    is_critical = True

    def gather_mesh_hook(
        self,
        mesh,
        blender_data,
        blender_object,
        vertex_groups,
        modifiers,
        materials,
        export_settings,
    ):
        for primitive in mesh.primitives:
            _clean_indices(
                primitive, export_settings['gltf_draco_position_quantization']
            )


@contextmanager
def omit_collapsed_terrain_triangles():
    # glTF supplies the triangulation and the final Y-up Float32 positions here,
    # including n-gons and any faces introduced by the planar simplifier.
    addons = bpy.context.preferences.addons
    addon = addons.new()
    addon.module = __name__
    try:
        yield
    finally:
        addons.remove(addon)
