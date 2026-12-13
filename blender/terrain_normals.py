"""Bake palette.terrainSteps once per grass primitive, before splitting the mesh."""

import os
import subprocess
from pathlib import Path

import numpy as np


def decode(data, attribute_ids):
    """Use web normals: small native Draco differences grow when sums cancel."""
    channels = (('POSITION', 3), ('NORMAL', 3), ('TEXCOORD_0', 2))
    script = Path(__file__).with_name('terrain_decode.mjs')
    ids = [str(attribute_ids[key]) for key, _ in channels]
    raw = subprocess.check_output(
        [os.environ.get('NODE_BIN', 'node'), script, *ids], input=data
    )
    count = int(np.frombuffer(raw, np.uint32, count=1)[0])
    attrs = {}
    offset = 4
    for key, width in channels:
        values = np.frombuffer(raw, np.float32, count * width, offset)
        attrs[key] = values.reshape(count, width)
        offset += values.nbytes
    faces = np.frombuffer(raw, np.uint32, offset=offset).reshape(-1, 3)
    return attrs, faces


def _fixed2(position):
    # Binary64 represents float32 * 100 exactly. JS rounds ties away from zero.
    cents = (np.abs(position, dtype=np.float64) * 100 + 0.5).astype(np.int32)
    # Encode negative magnitudes as -(cents + 1) to distinguish '-0.00'
    # from '0.00'. An actual -0 compares equal to 0, just as in toFixed.
    np.bitwise_not(cents, out=cents, where=position < 0)
    return cents


def _rows(a):
    """Compare contiguous rows bit for bit, including signed zero in UVs."""
    return a.view(np.dtype((np.void, a.strides[0]))).ravel()


def bake(position, normal, uv, faces):
    """Return compact position, normal, UV and triangles in original corner order."""
    # Equal position bits imply equal smoothed normals within one primitive.
    # Thus exact (position, UV) keys already identify the final full tuples.
    keys = np.concatenate((position, uv), axis=1)
    _, first, vertex = np.unique(_rows(keys), return_index=True, return_inverse=True)
    vertex = vertex.ravel()
    del keys
    pos = position[first]
    _, group = np.unique(_rows(_fixed2(pos)), return_inverse=True)
    group = group.ravel()

    # Accumulate once per original vertex in source order, before any sharing.
    # Match Vector3.normalize: double precision, multiply by reciprocal.
    source_group = group[vertex]
    x, y, z = (np.bincount(source_group, weights=axis) for axis in normal.T)
    length = np.sqrt(x * x + y * y + z * z)
    # Exactly cancelled normals face up in glTF's Y-up coordinates.
    zero = length == 0
    y[zero] = 1
    length[zero] = 1
    scale = 1.0 / length
    smooth = np.column_stack((x * scale, y * scale, z * scale)).astype(np.float32)

    order = first.argsort()
    remap = np.empty(len(order), dtype=np.uint32)
    remap[order] = np.arange(len(order), dtype=np.uint32)
    return pos[order], smooth[group[order]], uv[first[order]], remap[vertex][faces]
