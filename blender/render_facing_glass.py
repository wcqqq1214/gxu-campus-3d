"""Daytime reflections at the main campus entrances.

These are equirectangular views of the editable scene. All rows face north
at the horizontal centre. The original scene is never saved by this script.
"""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from campus_presets import apply_preset


def render():
    cli = argparse.ArgumentParser()
    cli.add_argument('--output', required=True, type=Path)
    cli.add_argument('--width', type=int, default=768)
    cli.add_argument('--samples', type=int, default=10)
    args = cli.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    if (
        not bpy.app.background
        or args.width % 32
        or args.width < 128
        or args.samples < 1
    ):
        raise ValueError(
            'Background rendering requires a width divisible by 32 and positive samples.'
        )
    targets = json.loads((ROOT / 'data/campus-reflections.json').read_text())
    folder = args.output.resolve()
    folder.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.timeline_markers.clear()
    cam = bpy.data.cameras.new('校园玻璃环境')
    camera = bpy.data.objects.new(cam.name, cam)
    scene.collection.objects.link(camera)
    camera.rotation_euler = (math.pi / 2, 0, 0)
    cam.type = 'PANO'
    cam.panorama_type = 'EQUIRECTANGULAR'
    cam.clip_end = 410
    scene.camera = camera
    apply_preset(scene, 'day')

    render = scene.render
    render.engine = 'CYCLES'
    render.resolution_x = args.width
    render.resolution_y = args.width // 2
    render.resolution_percentage = 100
    render.pixel_aspect_x = render.pixel_aspect_y = 1
    render.use_border = False
    render.image_settings.file_format = 'PNG'
    render.image_settings.color_mode = 'RGB'
    render.threads_mode = 'FIXED'
    render.threads = 4
    render.use_persistent_data = True
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.cycles.transparent_max_bounces = 8

    # Cull only meshes outside the entire group of probes. Reuse the same
    # acceleration structure while moving the camera from entrance to entrance.
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        points = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
        if all(
            any(
                min(sign * (p[i] - origin[i]) for p in points) > 235
                for i in (0, 1)
                for sign in (-1, 1)
            )
            for origin in targets.values()
        ):
            obj.hide_render = True
    for index, (name, origin) in enumerate(targets.items()):
        target = folder / f'{index:02d}.png'
        if target.exists():
            raise FileExistsError(target)
        camera.location = origin
        render.filepath = str(target)
        print('Daylight', index, name, origin, flush=True)
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(f'Could not render the view from {name}')


if __name__ == '__main__':
    render()
