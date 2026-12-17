"""Render the saved cameras directly from the editable master. Never save the scene.

blender -b --factory-startup --disable-autoexec blender/gxu-campus.blend \
  --python-exit-code 1 -P blender/render_campus_views.py -- \
  --output work/campus-stills --views south north-sport lamps
"""

import argparse
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from campus_presets import PRESETS, apply_preset
from campus_views import GROUP, OWNER, read_views


def render():
    views = read_views()
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--views', choices=views.keys(), nargs='+')
    parser.add_argument('--samples', type=int, default=16)
    parser.add_argument('--threads', type=int, default=5)
    parser.add_argument('--width', type=int, default=1920)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1 :])
    if args.width < 16 or args.width % 16 or min(args.samples, args.threads) < 1:
        parser.error('Use a width divisible by 16, positive samples and thread count.')
    scene = bpy.context.scene
    cameras = {
        c[OWNER]: c for c in scene.collection.children[GROUP].objects if OWNER in c
    }
    keys = list(dict.fromkeys(args.views or views))
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    for k in keys:
        target = out / (k + '.jpg')
        if target.exists():
            raise FileExistsError(target)
        if PRESETS[cameras[k]['GXU_推荐时段']] != views[k][2]:
            raise ValueError(('Check lighting preset for camera', k))
    # Remove camera cuts only in this disposable background render.
    if not bpy.app.background:
        raise RuntimeError('Run this script in background mode')
    scene.timeline_markers.clear()
    r = scene.render
    r.engine = 'CYCLES'
    r.resolution_x = args.width
    r.resolution_y = args.width * 9 // 16
    r.resolution_percentage = 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.use_border = False
    r.image_settings.file_format = 'JPEG'
    r.image_settings.quality = 96
    r.threads_mode = 'FIXED'
    r.threads = args.threads
    # Retaining all instances and render data can push a multi-camera batch
    # into swap on a laptop. Release Cycles buffers between photographs.
    r.use_persistent_data = False
    scene.cycles.samples = args.samples
    scene.cycles.max_bounces = 4
    scene.cycles.transparent_max_bounces = 10
    scene.cycles.use_denoising = True
    for n, k in enumerate(keys, 1):
        camera = cameras[k]
        apply_preset(scene, views[k][2])
        scene.camera = camera
        r.filepath = str(out / (k + '.jpg'))
        print(f'GXU_RENDER {n}/{len(keys)} {k} {camera.name}', flush=True)
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(f'Render failed for {k}')


if __name__ == '__main__':
    render()
