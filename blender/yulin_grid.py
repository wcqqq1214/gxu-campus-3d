"""A small repeating moulded grass block, shared by the three parking strips."""

import bpy
import numpy as np

NAME = 'yulinGrassGrid'


def install():
    if bpy.data.materials.get(NAME):
        return
    # 200 mm planting pockets, 25 mm webs and narrow bevels. A variation
    # in the recycled block colour stays beneath both still and parked wheels.
    pitch, tiles = 24, 8
    width = pitch * tiles
    y, x = np.indices((width, width))
    a, b = np.abs(x % pitch - 11.5), np.abs(y % pitch - 11.5)
    dist = np.maximum(np.maximum(a, b) - 7.8, (a + b - 12.4) * 0.707)
    web = np.minimum(11.5 - a, 11.5 - b)
    rng = np.random.default_rng(11970573)
    shift = rng.uniform(-9, 9, (tiles, tiles))[y // pitch, x // pitch]
    grain = rng.normal(0, 4.3, size=x.shape)
    concrete = np.array([117, 136, 113]) + (shift + grain * 0.54)[..., None]
    soil = np.array([86, 102, 64]) + (shift * 1.8 + grain * 1.52)[..., None]
    tone = np.where((dist < 0)[..., None], soil, concrete)
    tone[web < 0.8] *= 0.87
    tone[(dist < 0) & (dist > -1.26)] *= 0.69
    tone[(dist >= 0) & (dist < 1.18)] += np.where(
        (y % pitch < 12) ^ (x % pitch < 12), 10, -7
    )[(dist >= 0) & (dist < 1.18), None]
    # Pack a standard PNG in the native scene so that both exports use
    # identical texels. No path to an external photograph is required.
    pixels = np.ones((width, width, 4), np.float32)
    pixels[:, :, :3] = np.clip(tone, 0, 255) / 255
    im = bpy.data.images.new('Yulin - permeable grid', width, height=width, alpha=False)
    im.pixels.foreach_set(pixels.ravel())
    im.update()
    im.pack()
    mat = bpy.data.materials.new(NAME)
    mat.use_nodes = True
    node = mat.node_tree
    sample = node.nodes.new('ShaderNodeTexImage')
    sample.location = (-480, 240)
    sample.image = im
    bs = node.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value = 0.94
    node.links.new(sample.outputs['Color'], bs.inputs['Base Color'])
