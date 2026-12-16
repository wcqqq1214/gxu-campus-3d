"""North athletics ground and gymnasium, in their existing local frames.

The pre-existing image calibration is in data/north-campus-layout.json.
The northern oval has four lanes, its own grade and a shorter pitch. Neither
the larger east/west field nor a level datum can be reused here. Goal frames,
roof seams and curb widths are visual estimates, not surveyed dimensions.
"""

import math

import numpy as np

from geometry import Mesh
from north_campus_architecture import Frame
from sports import strip

WHITE = 'e8e7d5'


def pitch_plane(obj):
    data = obj.data
    points = np.asarray(
        [
            (obj.matrix_world @ data.vertices[j].co)[:]
            for face in data.polygons
            if data.materials[face.material_index].name.split('.')[0] == 'pitch'
            for j in face.vertices
        ]
    )
    if len(points) < 3:
        raise ValueError('Cannot locate the north campus playing surface')
    design = np.column_stack((points[:, :2], np.ones(len(points))))
    weights = np.linalg.lstsq(design, points[:, 2], rcond=None)[0]
    if np.max(np.abs(design @ weights - points[:, 2])) > 0.004:
        raise ValueError('Refit the markings to the edited north field')
    return weights


def goal(m, side, x):
    def point(u, v, h):
        return (side * (x + u), v, h)

    def bar(a, b, width=0.049, color=WHITE, sides=7):
        m.line(point(*a), point(*b), width, color, sides)

    z, h = 0.05, 2.18
    for y in (-2.8, 2.8):
        bar((0, y, z), (0, y, h))
        bar((0, y, h), (0.62, y, h), 0.035)
        bar((0.62, y, h), (1.52, y, z), 0.035)
        bar((0, y, z), (1.52, y, z), 0.035)
        for j in range(1, 8):
            t = j / 8
            bar(
                (0, y, z + (h - z) * t),
                (1.52 - 0.9 * t, y, z + (h - z) * t),
                0.011,
                'b7c5bf',
                3,
            )
    for u, z0 in [(0, h), (0.62, h), (1.52, z)]:
        bar((u, -2.8, z0), (u, 2.8, z0), 0.052 if not u else 0.036)
    for j in range(-11, 12):
        t = j * 2.8 / 12
        bar((0, t, h), (0.62, t, h), 0.011, 'c6d2c9', 3)
        bar((0.62, t, h), (1.52, t, z), 0.011, 'c6d2c9', 3)
    for j in range(1, 8):
        u, zz = 1.52 - 0.9 * j / 8, z + (h - z) * j / 8
        bar((u, -2.8, zz), (u, 2.8, zz), 0.011, 'c6d2c9', 3)


def north_field(track, obj):
    m = Mesh()
    a, b, c = pitch_plane(obj)
    x, y = track['center']
    angle = -math.radians(track['rotationDegrees'])
    co, si = math.cos(angle), math.sin(angle)
    radius = track['depth'] / 2
    straight = track['width'] / 2 - radius
    inner = radius - 5
    xgoal = straight + inner * 0.45
    for side in (-1, 1):
        goal(m, side, xgoal)
        for depth, half in [(4.0, 5.4), (10.9, 11.7)]:
            start, finish = side * (xgoal - 0.09), side * (xgoal - depth)
            strip(
                m,
                [(start, -half), (finish, -half), (finish, half), (start, half)],
                0.069,
                0.131,
                WHITE,
            )
        spot = side * (xgoal - 8.1)
        m.cylinder(spot, 0, 0.061, 0.167, 0.014, WHITE, 12)
        arc = []
        for k in range(-14, 15):
            t = k * 0.066
            arc.append((spot - side * 5 * math.cos(t), 5 * math.sin(t)))
        strip(m, arc, 0.068, 0.116, WHITE)
        # Drain rail inside lane one, broken in front of the corner flags.
        m.box(0, side * (inner - 0.225), 0.056, 2 * straight, 0.15, 0.091, WHITE)
        for j in range(-10, 11):
            m.box(j * 2.88, side * (inner - 0.35), 0.042, 0.48, 0.10, 0.053, '495459')
        for lane in range(track['laneCount']):
            theta = 0.23 + lane * 0.21
            points = []
            for r in (inner + 1.25 * lane + 0.10, inner + 1.25 * lane + 1.16):
                points.append(
                    (
                        side * (straight + r * math.cos(theta)),
                        side * r * math.sin(theta),
                    )
                )
            strip(m, points, 0.061, 0.107, WHITE)
    for side in (-1, 1):
        strip(
            m,
            [(side * 24, inner + 0.16), (side * 24, radius - 0.10)],
            0.071,
            0.164,
            WHITE,
        )
    graded = []
    for u, v, h in m.v:
        e, n = x + co * u - si * v, y + si * u + co * v
        graded.append((e, n, float(a * e + b * n + c) + h))
    m.v = graded
    return m


def vaulted_roof(building):
    m = Mesh()
    f = Frame(building)
    center = (f.u0 + f.u1) / 2
    eave = f.form['bodyHeight']
    rise = building['height'] - eave

    def height(u):
        return eave + rise * (1 - ((u - center) / (f.w * 0.5)) ** 2)

    def skin(left, right, front, back, lift, finish):
        f.face(
            m,
            [
                (u, v, height(u) + lift)
                for u, v in [(left, front), (right, front), (right, back), (left, back)]
            ],
            finish,
        )

    # Dark weathered standing-seam panels with the cream returns and three
    # blue strips visible in plan. Follow the skewed gable at both ends.
    for i in range(64):
        u = f.u0 + f.w * i / 64
        u1 = f.u0 + f.w * (i + 1) / 64
        skin(
            u,
            u1,
            f.v0 - 0.22,
            f.v1 + 0.22,
            0.074,
            ('756762', '786863', '726460')[i % 3],
        )
        for v, side in [(f.v0, -1), (f.v1, 1)]:
            skin(u, u1, v - 0.28, v + 0.28, 0.125, 'c9c2ac')
            f.face(
                m,
                [
                    (u, v + side * 0.22, height(u) - 0.22),
                    (u1, v + side * 0.22, height(u1) - 0.22),
                    (u1, v + side * 0.22, height(u1) + 0.12),
                    (u, v + side * 0.22, height(u) + 0.12),
                ][::-side],
                'd7d3c4',
            )
        for t in (0.137, 0.505, 0.864):
            v = f.v0 + t * f.d
            if 7 <= i < 55:
                skin(u, u1, v - 2.1, v + 2.1, 0.112, '556782' if i % 2 else '576d8d')
                if i % 3 == 0:
                    skin(u, u + 0.095, v - 2.1, v + 2.1, 0.142, '969cab')
                for side in (-1, 1):
                    skin(
                        u,
                        u1,
                        v + side * 2.09 - 0.066,
                        v + side * 2.09 + 0.066,
                        0.134,
                        'bdb8ad',
                    )
        if i % 2 == 0:
            skin(u, u + 0.08, f.v0 - 0.22, f.v1 + 0.22, 0.102, 'a39788')
    for u, side in [(f.u0, -1), (f.u1, 1)]:
        f.box(
            m,
            u + side * 0.03,
            (f.v0 + f.v1) * 0.5,
            eave - 0.09,
            0.32,
            f.d + 0.5,
            0.35,
            'd7d4c4',
        )
        for i in range(8):
            v = f.v0 + f.d * i / 7
            f.box(m, u + side * 0.12, v, eave / 2, 0.17, 0.18, eave, '9b9d95')
            for dz in [1.35, 5.72, 8.96]:
                f.box(m, u + side * 0.115, v, dz, 0.215, 0.225, 0.103, '787e79')
    return m
