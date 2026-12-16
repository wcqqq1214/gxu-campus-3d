"""Render the Time Plaza reflection atlas from a copy of the editable campus.

Run in background mode after landscaping or entrance lighting changes.
No photos, network or source edits. Each strip looks north at its centre.
The result is only used for the polished sculpture in the Three.js viewer.
"""

import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from campus_presets import PRESETS, apply_preset


def camera_above_grass(scene):
    # Remove only the metal from this disposable render. Keep the lights,
    # grass circle, plaque and all the paving beneath it in the reflection.
    gate = scene.objects['时光之门']
    if gate.get('featureId') != 'node/7862028559' or gate.data.users != 1:
        raise ValueError('Unexpected Time Gate mesh')
    mesh = gate.data
    silver = next(i for i, m in enumerate(mesh.materials) if m.name == 'timeSilver')
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.delete(
            bm,
            geom=[face for face in bm.faces if face.material_index == silver],
            context='FACES',
        )
        bm.to_mesh(mesh)
    finally:
        bm.free()
    data = bpy.data.cameras.new('时光广场环境镜头')
    camera = bpy.data.objects.new('时光广场环境镜头', data)
    camera.location = (193.16995, -345.73766, 8.48)
    camera.rotation_euler = (math.pi / 2, 0, 0)
    data.type = 'PANO'
    data.panorama_type = 'EQUIRECTANGULAR'
    data.clip_end = 800
    scene.collection.objects.link(camera)
    scene.camera = camera
    # Thin the disposable render only. Keep big shared surfaces and every
    # local object, including both the Library and Teaching Six.
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        corners = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
        if any(
            min(sign * (p[i] - camera.location[i]) for p in corners) > 240
            for i in [0, 1]
            for sign in [-1, 1]
        ):
            obj.hide_render = True


def render():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--width', type=int, default=768)
    parser.add_argument('--samples', type=int, default=8)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    if not bpy.app.background or args.width % 16 or args.width < 32 or args.samples < 1:
        parser.error(
            'Background render, multiple of 16 pixels and positive samples required.'
        )
    folder = args.output.resolve()
    folder.mkdir(exist_ok=True, parents=True)
    scene = bpy.context.scene
    scene.timeline_markers.clear()
    camera_above_grass(scene)
    r = scene.render
    r.engine = 'CYCLES'
    r.resolution_x = args.width
    r.resolution_y = args.width // 2
    r.resolution_percentage = 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.use_border = False
    r.threads_mode = 'FIXED'
    r.threads = 4
    r.use_persistent_data = False
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    scene.cycles.samples = args.samples
    scene.cycles.max_bounces = 3
    scene.cycles.transparent_max_bounces = 9
    scene.cycles.use_denoising = True
    for preset in PRESETS:
        target = folder / (preset + '.png')
        if target.exists():
            raise FileExistsError(target)
        apply_preset(scene, preset)
        r.filepath = str(target)
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(f'Render failed for {preset}')


if __name__ == '__main__':
    render()
