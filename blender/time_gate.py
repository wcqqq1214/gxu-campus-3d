"""Time Gate at the north plaza. Height from the GXU foundation guide, PDF p. 10.

The local shell is the three-foot mesh from the editable campus. Stored
before any treatment below because voxel remeshing and procedural noise
can change its silhouette on another Blender build. No image is embedded.
See timeGate2025, timeGateOverall2023 and timeGateRoute2022.
"""

import gzip
import json
import math
from functools import lru_cache
from pathlib import Path

import bpy
import numpy as np

from geometry import Mesh
from south_gate import inscription

ISLAND = 10.875
LAWN_TOP = -0.020
RIM = 14.50
STATIONS = 64
STONE_Y = -9.679
BEAMS = (30, 150, 270)


class Sculpture(Mesh):
    def object(self, name, collection, props=None):
        obj = super().object(name, collection, props)
        # Only the welded shell shares normals. Allow light to turn across
        # a sheet of metal, breaking it at the sharper folds.
        mesh = obj.data
        silver = mesh.polygons[0].material_index
        for p in mesh.polygons:
            if p.material_index == silver:
                p.use_smooth = True
        mesh.set_sharp_from_angle(angle=math.radians(24))
        return obj


def form():
    with gzip.open(
        Path(__file__).parent / 'assets/time-gate-shell.json.gz', 'rt', encoding='utf-8'
    ) as file:
        shell = json.load(file)
    points = np.array(shell['vertices'], dtype=np.float64)
    faces = shell['faces']
    # Carry the larger folds through the old triangle breaks. A restrained
    # Laplacian pass keeps the sharp sculpture legible in reflection.
    edges = np.array(
        [(a, b) for face in faces for a, b in zip(face, face[1:] + face[:1])]
    )
    p, q = edges.T
    degree = np.bincount(p)
    assert np.min(degree) > 0
    x, y, h = points.T
    low = 1 - np.clip(h / 0.84, 0, 1)
    points[:, 2] -= 0.173 * low**2
    # The underside of the arch rises slightly inside the two shoulders.
    points[:, 2] += 0.491 * np.exp(
        -(((h - 12.89) / 2.21) ** 2) - ((x - 0.33) / 3.37) ** 2
    )
    mid = points.copy()
    for _ in range(3):
        avg = np.zeros_like(mid)
        np.add.at(avg, p, mid[q])
        mid = 0.315 * mid + 0.685 * avg / degree[:, None]
    points += 0.127 * (mid - points)
    # The full view on p. 10 of the GXU Foundation guide shows splayed
    # feet and a broad arch above them. Keep the small crown and overall
    # height. Move the two front feet more than the narrower rear leg.
    front = np.clip((1.5 - y) / 2.8, 0, 1)
    bottom = np.clip(1 - h / 6.8, 0, 1)
    span = np.clip((18.437 - h) / 1.423, 0, 1)
    points[:, 0] *= 1 + 0.091 * span + 0.083 * bottom * front
    points[:, 1] += 0.284 * bottom * np.tanh(y)
    points[:, 2] += 0.389 * np.exp(
        -(((x - 0.56) / 4.21) ** 2 + ((h - 13.61) / 1.97) ** 2)
    )
    return points.tolist(), faces


@lru_cache(maxsize=2)
def shell(detail):
    vertices, faces = form()
    if detail:
        return vertices, faces
    # Both LODs use exactly the same feet and crown. Simplify the relief
    # only after applying the seating and shoulder adjustments.
    data = bpy.data.meshes.new('时光之门远景简化')
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new('时光之门远景简化', data)
    bpy.context.scene.collection.objects.link(obj)
    try:
        dec = obj.modifiers.new('远景褶面', 'DECIMATE')
        dec.ratio = 0.103
        tree = bpy.context.evaluated_depsgraph_get()
        reduced = obj.evaluated_get(tree).data
        return [v.co[:] for v in reduced.vertices], [
            p.vertices[:] for p in reduced.polygons
        ]
    finally:
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(data)


def body(detail, metal):
    m = Mesh()
    vertices, faces = shell(detail)
    m.v = vertices
    m.f = faces
    m.m = [metal] * len(faces)
    return m


def island_edge(l, i, radius):
    x, n = l['center']
    angle = i * math.tau / STATIONS
    s = (radius - ISLAND) / (RIM - ISLAND)
    start = l['islandElevation'] - 0.019
    end = l['groundRing'][i % STATIONS][2] + 0.039
    return (
        x + radius * math.cos(angle),
        n + radius * math.sin(angle),
        start + s * (end - start),
    )


def grass_island(l, C):
    m = Mesh()
    x, n = l['center']
    h = l['islandElevation']
    assert abs(l['radius'] + 1 - RIM) < 0.001 and len(l['groundRing']) == STATIONS
    m.cylinder(x, n, h + LAWN_TOP - 0.173, ISLAND, 0.346, C['grass'], STATIONS)
    for i in range(STATIONS):
        a, b, c, d = [
            island_edge(l, j, r)
            for j, r in [(i, ISLAND), (i, RIM), (i + 1, RIM), (i + 1, ISLAND)]
        ]
        m.face([a, b, c], C['path'])
        m.face([a, c, d], C['path'])
        m.face([b, (*b[:2], b[2] - 0.51), (*c[:2], c[2] - 0.51), c], C['path'])
    return m


def plaque(z, C, detail):
    """Condensed title, credit, theme and date from the foundation booklet, p. 10."""
    m = Mesh()
    angle = math.radians(16.2)
    c, s = math.cos(angle), math.sin(angle)

    def at(x, y, d):
        return x, STONE_Y + y * c - d * s, z + 0.337 + y * s + d * c

    def oblong(width, depth):
        a, b = width * 0.5, depth * 0.5
        return [(-a, -b), (a, -b), (a, b), (-a, b)]

    a, b = oblong(1.473, 1.148), oblong(1.429, 1.104)
    bottom = [(*at(x, y, -0.026)[:2], z - 0.138) for x, y in a]
    edges = [at(x, y, -0.026) for x, y in a]
    top = [at(x, y, 0) for x, y in b]
    for p, q in [(bottom, edges), (edges, top)]:
        for i in range(4):
            j = (i + 1) % 4
            m.face([p[i], p[j], q[j], q[i]], C['dark'])
    m.face(top, C['dark'])
    m.face(bottom[::-1], C['dark'])
    if detail:
        # The original plaque also has a paragraph and donor list. Retain
        # a short reading face at this scale, with no invented fine print.
        path = Path(__file__).parent / 'fonts/GXUPlazaText.ttf'
        for words, x, y, width, size in (
            ('《时光之门》', 0, 0.397, 0.792, 0.104),
            ('Time Gate', 0, 0.25, 0.746, 0.083),
            ('设计：周氏兄弟  Zhou Brothers', 0, 0.051, 1.217, 0.069),
            ('过去    现在    未来', 0, -0.161, 1.085, 0.074),
            ('2019年1月27日', 0.362, -0.406, 0.498, 0.063),
        ):
            label = inscription(
                words,
                x,
                0,
                y,
                width,
                size,
                C['timeLetter'],
                False,
                flat=True,
                font_path=path,
                curve_resolution=2,
            )
            label.v = [at(u, h, 0.0055 - v) for u, v, h in label.v]
            m.extend(label)
    return m


def lamps(z, C, detail):
    m = Mesh()
    for deg in BEAMS:
        # Small recessed floodlight, cowl, flange, seals and individual
        # emitters. Keep the light source visible at the grass level.
        fixture = Mesh()
        fixture.cylinder(8.3, 0, z - 0.042, 0.321, 0.159, C['dark'], 12)
        fixture.box(8.3, 0, z + 0.086, 0.362, 0.45, 0.11, C['dark'])
        if detail:
            for side in (-1, 1):
                fixture.box(
                    8.3, side * 0.226, z + 0.129, 0.248, 0.035, 0.204, C['dark']
                )
                fixture.line(
                    (8.30, side * 0.222, z + 0.172),
                    (8.30, side * 0.267, z + 0.172),
                    0.041,
                    C['dark'],
                    8,
                )
            fixture.box(8.3, 0, z + 0.171, 0.302, 0.411, 0.071, C['dark'])
            for i in range(3):
                for j in range(4):
                    fixture.cylinder(
                        8.212 + i * 0.088,
                        (j - 1.5) * 0.087,
                        z + 0.212,
                        0.035,
                        0.017,
                        C['timeLight'],
                        8,
                    )
            fixture.box(8.462, 0, z + 0.227, 0.028, 0.429, 0.129, C['dark'])
        else:
            fixture.box(8.30, 0, z + 0.158, 0.277, 0.366, 0.042, C['timeLight'])
        fixture.rotate_z(0, 0, math.radians(deg))
        m.extend(fixture)
    return m


LIGHT_TAG = 'GXU_ArchitectureLight'
WATTS = 1850


def light_layout(landmark):
    from mathutils import Vector

    x, y = landmark['center']
    z = landmark['islandElevation']
    target = Vector((x, y, z + LAWN_TOP + landmark['height'] * 0.54))
    for i, deg in enumerate(BEAMS):
        angle = math.radians(180 - landmark['frontBearing'] + deg)
        p = Vector((x + 8.3 * math.cos(angle), y + 8.3 * math.sin(angle), z + 0.251))
        yield f'time-gate/{i}', p, (target - p).normalized()


def sync_spots(scene, collection, landmark):
    """Physical, editable spot lights, for the Cycles night view only."""
    from campus_presets import drive, linear

    for key, point, aim in light_layout(landmark):
        existing = [o for o in scene.objects if o.get(LIGHT_TAG) == key]
        if existing:
            # Leave the artist's transform and cone alone. Only rebind our
            # own driver, the same way as for the sun and sky.
            if (
                len(existing) != 1
                or existing[0].type != 'LIGHT'
                or existing[0].data.type != 'SPOT'
            ):
                raise ValueError(f'Unexpected sculpture light {key}')
            light = existing[0].data
        else:
            i = int(key.split('/')[1])
            name = f'时光之门 · 地埋投光 {i + 1}'
            light = bpy.data.lights.new(name, 'SPOT')
            obj = bpy.data.objects.new(name, light)
            obj[LIGHT_TAG] = key
            obj.location = point
            obj.rotation_euler = aim.to_track_quat('-Z', 'Y').to_euler()
            light.spot_size = math.radians(94)
            light.spot_blend = 0.835
            light.shadow_soft_size = 0.47
            light.color = linear(('#ebe0ff', '#cceeff', '#e3efff')[i])
            collection.objects.link(obj)
        drive(scene, light, 'energy', [0, 0, 0, WATTS])


def time_gate(l, z, C, detail=True):
    m = Sculpture()
    x, n = l['center']
    h = l['islandElevation']
    angle = math.radians(180 - l['frontBearing'])

    def place(mesh):
        mesh.rotate_z(0, 0, angle)
        mesh.v = [(x + u, n + v, f) for u, v, f in mesh.v]
        return mesh

    sculpture = body(detail, C['timeSilver'])
    # The plaque, grass island and lamps belong to the plaza. Scale only
    # the sculpture about its feet. The buried skirt remains below the sod.
    # Normalize after simplification so neither LOD changes its apparent height.
    scale = (l['height'] + LAWN_TOP) / max(v[2] for v in sculpture.v)
    sculpture.v = [(scale * u, scale * v, h + scale * t) for u, v, t in sculpture.v]
    m.add_part('三足、相连拱顶与顶部突起 · 银色褶皱（比例估算）', place(sculpture))
    m.add_part('中央草地岛与环形铺装 · 范围估算', grass_island(l, C))
    m.add_part('低矮铭牌 · 文字与尺寸示意', place(plaque(h, C, detail)))
    m.add_part('地面投光灯 · 位置示意', place(lamps(h, C, detail)))
    return m
