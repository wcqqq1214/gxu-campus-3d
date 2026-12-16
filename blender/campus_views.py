"""Review cameras from real viewer snapshots, separate from the author's overview."""

import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

from campus_presets import PRESETS

VIEWS = Path(__file__).resolve().parents[1] / 'data/campus-views.json'
GROUP = '校园取景 · 16∶9'
OWNER = 'GXU_View'
FOV = math.radians(41)


def read_views():
    return json.loads(VIEWS.read_text())


def pose(camera):
    data = camera.data
    return [v for row in camera.matrix_basis for v in row] + [
        data.lens,
        data.sensor_height,
        data.shift_x,
        data.shift_y,
        data.clip_start,
        data.clip_end,
    ]


def edited(obj):
    saved = obj.get('GXU_CameraPose')
    return (
        obj.parent
        or obj.constraints
        or obj.animation_data
        or obj.data.animation_data
        or obj.data.type != 'PERSP'
        or obj.data.sensor_fit != 'VERTICAL'
        or not saved
        or any(abs(a - b) > 0.0003 for a, b in zip(saved, pose(obj), strict=True))
    )


def sync_views(scene):
    views = read_views()
    collection = scene.collection.children.get(GROUP)
    if not collection:
        collection = bpy.data.collections.new(GROUP)
        scene.collection.children.link(collection)
    current = {ob[OWNER]: ob for ob in collection.objects if OWNER in ob}
    for i, (key, (label, v, preset)) in enumerate(views.items(), 1):
        camera = current.get(key)
        if camera and edited(camera):
            raise ValueError(f'保留手工调整的镜头，请检查 {camera.name}')
        if not camera:
            name = f'取景 {i:02} · {label}'
            data = bpy.data.cameras.new(name)
            camera = bpy.data.objects.new(name, data)
            collection.objects.link(camera)
            data.display_size = 0.32
        data = camera.data
        data.type = 'PERSP'
        data.sensor_fit = 'VERTICAL'
        data.sensor_height = 24
        data.lens = data.sensor_height / (2 * math.tan(FOV * 0.5))
        data.clip_start = 0.12
        data.clip_end = 14000
        eye = Vector((v[0], -v[2], v[1]))
        aim = Vector((v[3], -v[5], v[4]))
        camera.location = eye
        camera.rotation_euler = (aim - eye).to_track_quat('-Z', 'Y').to_euler()
        camera[OWNER] = key
        camera['GXU_推荐时段'] = PRESETS.index(preset)
        camera['GXU_CameraPose'] = pose(camera)
    print('Campus perspectives:', len(views))
