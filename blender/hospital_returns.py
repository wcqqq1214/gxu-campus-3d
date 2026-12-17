"""Infill the hospital's blank side and court walls without replacing its survey.

The west entrance and north clinic were photographed. Elsewhere the massing
and storey levels are known, the opening pattern and service runs are inferred.
Keep them separable and off all surveyed elevations.
"""

import math

from mathutils import Vector

from campus_hospital import (
    DEPTH,
    FEATURE,
    HALL,
    HALL_END,
    NOTCH,
    PARAPET,
    SPAN,
    WEST_DEPTH,
    equipment,
    frame,
    pane,
)
from geometry import Mesh

# sRGB equivalents of the clinic's existing linear finishes.
MATS = {
    'glass': '71858a',
    'upperGlass': '99abb9',
    'door': '495a5e',
    'frame': 'd1d6d4',
    'belt': 'cfa79e',
    'ac': 'dedad1',
    'grille': '8f9390',
}


def returns(scene, buildings, ground):
    model = next(o for o in scene.objects if o.get('featureId') == FEATURE)
    b = next(b for b in buildings if b['id'] == FEATURE)
    world = frame(b)
    inv = model.matrix_world.inverted()
    body, glass, base = Mesh(), Mesh(), Mesh()
    support = 0

    # Walk the existing shell counterclockwise. On the court wall the low
    # hall conceals the ground floor up to its eastern parapet.
    for start, end, rows, bays in [
        ((SPAN, 0), (SPAN, DEPTH), (0, 1, 2), 17),
        ((SPAN, DEPTH), (NOTCH, DEPTH), (0, 1, 2), 4),
        ((NOTCH, DEPTH), (NOTCH, HALL_END), (0, 1, 2), 3),
        ((NOTCH, HALL_END), (NOTCH, WEST_DEPTH), (1, 2), 9),
        ((NOTCH, WEST_DEPTH), (0, WEST_DEPTH), (1, 2), 6),
        ((NOTCH, HALL_END), (0, HALL_END), (0,), 6),
    ]:
        length = math.dist(start, end)
        u, v = [(b - a) / length for a, b in zip(start, end, strict=True)]

        def point(x, y, z):
            return (
                *world(start[0] + u * x - v * y, start[1] + v * x + u * y),
                z + b['elevation'],
            )

        run = Mesh()
        pitch = length / (bays + 0.36)
        if 0 in rows:
            # Use the surveyed west wall's existing packed stone and 4 m UV
            # projection. Sink the skirt below the lowest point on each run.
            count = math.ceil(length / 0.45)
            low = (
                min(
                    ground(*point(length * i / count, -0.034, 0)[:2])
                    for i in range(count + 1)
                )
                - b['elevation']
                - 0.12
            )
            stone = Mesh()
            stone.box(
                length / 2, -0.014, (1.22 + low) / 2, length, 0.04, 1.22 - low, 'ffffff'
            )
            for face in stone.f:
                corners = [point(*stone.v[i]) for i in face]
                a, b0, c = map(Vector, corners[:3])
                normal = (b0 - a).cross(c - a)
                dominant = max(range(3), key=lambda j: abs(normal[j]))
                axes = [j for j in range(3) if j != dominant]
                base.face(
                    corners,
                    'ffffff',
                    [(p[axes[0]] / 4, p[axes[1]] / 4) for p in corners],
                )
        for level in rows:
            sill = (1.48, 5.16, 8.77)[level]
            band = (3.76, 7.35, 10.96)[level]
            run.box(length / 2, -0.012, band, length, 0.032, 0.16, MATS['belt'])
            for i in range(bays):
                x = (i + 0.68) * pitch
                # Fail closed if manual edits remove or move the wall.
                for dx in (-0.57, 0.57):
                    anchor = inv @ Vector(point(x + dx, 0, sill + 0.95))
                    eye = inv @ Vector(point(x + dx, -0.6, sill + 0.95))
                    ok, pos, _, _ = model.ray_cast(eye, anchor - eye, distance=0.65)
                    if not ok or (pos - anchor).length > 0.01:
                        raise ValueError(
                            ('Clinic wall no longer supports a window', anchor)
                        )
                    support += 1
                width = 1.26 if bays <= 4 or i % 6 == 4 else 1.74
                pane(
                    run,
                    x,
                    -0.115,
                    sill,
                    width,
                    1.89,
                    MATS,
                    True,
                    panes=2 if width < 1.5 else 3,
                    bars=level < 2,
                    upper=level == 2,
                )
                run.box(x, -0.103, sill - 0.052, width + 0.14, 0.214, 0.063, 'd4c8b6')
                if level and (i + 2 * level) % 5 == 1 and bays >= 6 and i + 1 < bays:
                    equipment(run, x + pitch / 2, -0.01, sill + 0.38, MATS)
        for x in [0.46, length - 0.46] if bays > 4 else [length - 0.46]:
            bottom = (
                HALL - 0.36
                if 0 not in rows
                else ground(*point(x, -0.108, 0)[:2]) - b['elevation'] - 0.07
            )
            top = (HALL if 2 not in rows else PARAPET) - 0.25
            run.cylinder(
                x, -0.108, (bottom + top) / 2, 0.062, top - bottom, 'd9d3c6', 8
            )
            run.box(x, -0.078, top, 0.14, 0.21, 0.14, 'd9d3c6')
            for level in rows:
                run.box(x, -0.092, 1.06 + 3.62 * level, 0.143, 0.18, 0.046, '86847d')
        vertices = [point(*p) for p in run.v]
        for f, color in zip(run.f, run.m, strict=True):
            target = (
                glass
                if color in (MATS['glass'], MATS['upperGlass'], MATS['door'])
                else body
            )
            target.face([vertices[i] for i in f], color)
    print('Hospital infill:', support // 2, 'bays checked at both jambs')
    yield 'clinic/frame', '校医院 · 后院窗框与管线（推定）', body
    yield 'clinic/glass', '校医院 · 后院窗玻璃（推定）', glass
    yield 'clinic/plinth', '校医院 · 后院石材勒脚（推定）', base
