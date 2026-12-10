"""Shared stone finish for the South Gate walks, aprons and island."""

import math
import struct
import tempfile
import zlib
from functools import lru_cache
from pathlib import Path

import bpy
import numpy as np

from geometry import MATERIALS, material
from south_gate_access import ORIGIN

STONE = 'gatePavingStone'
STONE_REPEAT = (2.40, 1.20)
# Long edges run across the gate axis, continuous across the two build paths.
ANGLE = math.atan(0.01761)


def stone_uv(x, y):
    x, y = x - ORIGIN[0], y - ORIGIN[1]
    c, s = math.cos(ANGLE), math.sin(ANGLE)
    return ((c * x + s * y) / STONE_REPEAT[0], (-s * x + c * y) / STONE_REPEAT[1])


@lru_cache(maxsize=1)
def stone_png():
    """Bake a repeating 4-by-4 sample of 600×300 mm staggered stone slabs."""
    width, height = 512, 256
    yy, xx = np.mgrid[:height, :width]
    row = yy // 64
    shifted = xx + (row % 2) * 64
    col = shifted // 128 % 4
    to_joint = np.minimum.reduce(
        (shifted % 128, 127 - shifted % 128, yy % 64, 63 - yy % 64)
    )
    variation = np.array([[0, 2, 1, -2], [-2, 0, 2, 1], [1, -2, 0, 2], [2, 1, -2, 0]])
    rng = np.random.default_rng(403)
    grain = rng.normal(0, 2.2, (height, width))
    # The recessed joints and bevels use the same warm-gray mineral tones.
    value = (
        variation[row, col] + grain + np.choose(np.minimum(to_joint, 2), [-24, -6, 0])
    )
    pixels = np.round(value[..., None] + [186, 185, 179]).astype(np.uint8)

    def chunk(name, payload):
        return (
            struct.pack('>I', len(payload))
            + name
            + payload
            + struct.pack('>I', zlib.crc32(name + payload))
        )

    scanlines = b''.join(b'\x00' + line.tobytes() for line in pixels)
    return (
        b'\x89PNG\r\n\x1a\n'
        + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
        + chunk(b'IDAT', zlib.compress(scanlines, 9))
        + chunk(b'IEND', b'')
    )


def ensure_stone(colors):
    if STONE not in colors:
        colors[STONE] = material(STONE, (1, 1, 1), 0.96)
        mat = MATERIALS[colors[STONE]]
        image_name = 'South Gate stone 600x300.png'
        image = bpy.data.images.get(image_name)
        if image is None:
            with tempfile.TemporaryDirectory(prefix='south-gate-stone-') as temp:
                path = Path(temp) / image_name
                path.write_bytes(stone_png())
                image = bpy.data.images.load(str(path))
                image.pack()
                image.filepath = f'//{image_name}'
        texture = mat.node_tree.nodes.new('ShaderNodeTexImage')
        texture.image = image
        shader = mat.node_tree.nodes.get('Principled BSDF')
        mat.node_tree.links.new(texture.outputs['Color'], shader.inputs['Base Color'])
    return colors[STONE]


def finish(mesh, colors, names):
    """Re-surface stone in place, keeping each slab's existing geometry and grade."""
    stone = ensure_stone(colors)
    old = {colors[name] for name in names if name in colors}
    for i, (face, mat) in enumerate(zip(mesh.f, mesh.m)):
        if mat in old:
            mesh.m[i] = stone
            mesh.face_uvs[i] = [stone_uv(*mesh.v[j][:2]) for j in face]
