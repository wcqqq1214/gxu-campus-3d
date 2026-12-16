"""Finishing work on the east face of Huixue Hall.

The seven door axes, canopy, stepped cheeks and paired piers follow huixue.py.
Local x points out to the lawn and y runs north. Edge profiles, stone shades,
light fittings and the bronzework are estimates from exterior views.
"""

import math

from court_garden import seed
from geometry import Mesh


def doors(m, lamp, opening):
    # Keep the heavy original leaves and the open fretwork above them.
    d = -4.2 + 0.12
    bay = opening / 7
    for i in range(-3, 4):
        y = i * bay
        # A recessed drip at the bottom of the upper lights, with a slim
        # shadow line below the fixed panels.
        for level, extent, tone in [
            (8.625, 0.089, '725140'),
            (8.699, 0.047, '966b4b'),
            (9.973, 0.084, '79513a'),
            (10.041, 0.042, 'b28a60'),
            (14.992, 0.041, '946f54'),
        ]:
            m.box(d + 0.261, y, level, 0.088, bay - 0.164, extent, tone)
        m.box(d + 0.262, y, 9.34, 0.046, bay - 0.463, 0.857, '604034')
        m.box(d + 0.29, y, 9.34, 0.029, bay - 0.595, 0.727, '53372e')
        for side in (-1, 1):
            v = y + side * bay * 0.23
            # Slim recessed bead following the frame on each leaf.
            for sign in (-1, 1):
                m.box(d + 0.217, v + sign * 0.404, 5.88, 0.046, 0.025, 4.873, '906448')
                m.box(d + 0.233, v, 5.88 + sign * 2.422, 0.043, 0.825, 0.026, '986f4d')
            m.box(d + 0.183, v, 3.30, 0.037, bay * 0.394, 0.175, '916945')
            m.box(d + 0.206, v, 3.355, 0.027, bay * 0.388, 0.021, 'b68c5c')
            # The existing square pulls receive turned sleeves and ferrules.
            grip = v - side * 0.39
            m.box(d + 0.244, grip, 4.784, 0.032, 0.141, 1.929, '78533f')
            m.box(d + 0.298, grip, 5.05, 0.15, 0.08, 1.282, '988165')
            m.cylinder(d + 0.38, grip, 4.779, 0.043, 1.873, 'baa27b', 10)
            for h in (3.926, 5.636):
                m.box(d + 0.308, grip, h, 0.153, 0.086, 0.087, '967855')
                m.cylinder(d + 0.38, grip, h, 0.059, 0.078, 'c8b78b', 10)
                m.box(d + 0.268, grip, h, 0.053, 0.113, 0.129, 'ab8c5e')
                for z in (h - 0.056, h + 0.056):
                    m.cylinder(d + 0.38, grip, z, 0.051, 0.024, '6f5640', 10)
            # The central hinge only. Others are normally concealed by
            # the broad jamb when seen from across the square.
            m.cylinder(d + 0.218, v + side * 0.508, 5.282, 0.041, 0.236, '99724e', 8)
        for x in (-3.159, -0.667):
            m.cylinder(x, y, 15.259, 0.207, 0.094, '775a43', 12)
            lamp.cylinder(x, y, 15.206, 0.162, 0.021, 'fff1d1', 12)
    for i in range(8):
        y = (i - 3.5) * (opening - 0.18) / 7
        m.box(d + 0.342, y, 9.305, 0.042, 0.13, 12.168, '76503a')
        m.box(d + 0.366, y, 9.304, 0.016, 0.044, 12.159, '9b7354')
        m.box(d + 0.246, y, 3.292, 0.289, 0.228, 0.321, '78583e')
    # Two small cappings catch sunlight along the timber name board.
    m.box(0.686, 0, 14.953, 0.155, opening + 1.86, 0.071, '805c48')
    m.box(0.683, 0, 17.752, 0.165, opening + 1.873, 0.071, '674b3d')


def landing(stone, trim, opening, stairs):
    # Recessed stone landing, followed by the 80 mm drop to the top step.
    d = -4.08
    start = d + 0.352
    end = -0.121
    stone.box((end + start) / 2, 0, 3.084, end - start, opening - 0.04, 0.016, '918c81')
    dy = (opening - 0.058) / 14
    dx = (end - start) / 6
    shades = ('cfc8b9', 'd4cdbc', 'cec7b7', 'cbc6b7', 'd4cdbf')
    for i in range(6):
        for j in range(14):
            x = start + (i + 0.5) * dx
            y = (j - 6.5) * dy
            tone = shades[(i * 7 + j * 3 + (i ^ j)) % len(shades)]
            stone.box(x, y, 3.094, dx - 0.014, dy - 0.014, 0.021, tone, bottom=False)
    stone.box(-0.071, 0, 3.084, 0.139, opening - 0.028, 0.033, 'beb6a7')
    stone.box(0.006, 0, 3.041, 0.021, opening - 0.046, 0.097, 'a6a094')
    for i in range(-3, 4):
        v = i * opening / 7
        stone.box(d + 0.29, v, 3.117, 0.337, opening / 7 - 0.223, 0.079, '9b9687')
        for u in (0.287, 0.327, 0.364):
            trim.box(d + u, v, 3.157, 0.016, opening / 7 - 0.27, 0.012, 'c7bda0')
    # The flight has two stainless inserts at each leading edge. Leave the
    # originals exposed. Stagger the small mineral variations, not the joints.
    colors = ('bcb5a6', 'c3bcac', 'c9c1ae', 'b9b4a9', 'cec7bb', 'c1bcae')
    rng = seed(stairs, opening)
    for i in range(20):
        x = 12 - i * 0.5 - (2 if i >= 10 else 0)
        h = (i + 1) * 0.15
        depth = 2.5 if i == 9 else 0.5
        pitch = stairs / 9
        for k in range(18):
            y = (k - 8.5) * pitch
            tone = rng.choice(colors)
            left = x - depth + 0.016
            right = x - 0.154

            def plate(x0, x1):
                a, b = y - pitch * 0.5 + 0.013, y + pitch * 0.5 - 0.013
                stone.face(
                    [
                        (x0, a, h + 0.01),
                        (x1, a, h + 0.01),
                        (x1, b, h + 0.01),
                        (x0, b, h + 0.01),
                    ],
                    tone,
                )

            if i == 9:
                for j in range(4):
                    w = (right - left) / 4
                    plate(left + j * w + 0.006, left + (j + 1) * w - 0.006)
            else:
                plate(left, right)
            a, b = y - pitch * 0.5 + 0.011, y + pitch * 0.5 - 0.011
            stone.face(
                [
                    (x + 0.012, a, h - 0.147),
                    (x + 0.012, b, h - 0.147),
                    (x + 0.012, b, h - 0.044),
                    (x + 0.012, a, h - 0.044),
                ],
                rng.choice(colors[:4]),
            )


def piers(m, opening, portal):
    w = 0.5 * (portal - opening) - 2.25
    # Six bays of pale cladding per pier. Panel lines turn back into the
    # reveal. Small fixing points follow every second vertical joint.
    for s in (-1, 1):
        v = s * (opening + w) / 2
        y = s * opening / 2
        for j in range(1, 22):
            h = 3.08 + j * 14.92 / 22
            m.box(0.01, v, h, 0.027, w - 0.012, 0.018, 'b1afa1')
            m.box(-1.959, y - s * 0.009, h, 3.947, 0.027, 0.019, 'aca798')
            if j % 3 == 0:
                for i in range(1, 6, 2):
                    m.box(
                        0.027,
                        y + s * (i * w / 6 + 0.057),
                        h + 0.047,
                        0.018,
                        0.026,
                        0.026,
                        '918d7d',
                    )
        for j in range(1, 6):
            m.box(0.009, y + s * j * w / 6, 10.54, 0.021, 0.017, 14.902, 'a9a798')
        for j in range(1, 5):
            m.box(-0.801 * j, y - s * 0.009, 9.18, 0.017, 0.022, 12.14, 'aaa798')
        for h, thickness, c in [(3.205, 0.24, '929386'), (3.346, 0.048, 'b5b2a0')]:
            m.box(0.043, v, h, 0.098, w, thickness, c)
            m.box(-1.901, y - s * 0.041, h, 3.865, 0.096, thickness, c)
        # Stacked perimeter over the louvres. The existing horizontal metal
        # blades project 190 mm from the front of the wall.
        for u in (0, 2.226):
            m.box(0.172, y + s * (w + u), 10.49, 0.076, 0.058, 14.822, '8f9593')


def planter_lamps(m, lights, plants, stairs):
    for side in (-1, 1):
        y = (stairs + 0.131) * side
        x = 3.688
        top = 3.26
        # Dark forked standard seated on the inner stone coping.
        for h, r, d, tint in (
            (0.064, 0.114, 0.155, '625e55'),
            (0.21, 0.085, 0.203, '555953'),
            (1.595, 0.047, 2.683, '545952'),
            (2.927, 0.063, 0.096, '848077'),
        ):
            m.cylinder(x, y, top + h, r, d, tint, 10)
        for k in (-1, 1):
            tip = x + k * 0.512
            m.line((x, y, top + 2.503), (tip, y, top + 3.116), 0.035, '4c5553', 7)
            m.line((x, y, top + 2.875), (tip, y, top + 3.116), 0.029, '565750', 7)
            m.box(tip, y, top + 3.163, 0.514, 0.283, 0.061, '4e585a')
            lights.box(tip, y, top + 3.119, 0.418, 0.209, 0.039, 'fff2d4')
        # Cladding continues along the inside faces of the long raised beds.
        for j in range(7):
            u = 3.3 + (j + 0.5) * 8.3 / 7
            for k in range(4):
                for d in (-0.013, 3.513):
                    h = 0.375 + k * 0.75
                    if d < 0 and h + 0.375 < (0.15 * math.floor((12 - u) * 2)):
                        continue
                    m.box(
                        u,
                        side * (stairs + d),
                        h,
                        8.3 / 7 - 0.024,
                        0.043,
                        0.727,
                        ('707f82', '717e81', '738284', '6e797d')[(j + 3 * k) % 4],
                    )
        # Low flowering tips sit just above the existing clipped shrubs.
        rng = seed(x, y)
        for i in range(10):
            for edge in (-1, 1):
                if (i + edge) % 3 == 0:
                    continue
                x0 = 4.11 + 0.74 * i
                y0 = (stairs + 1.75) * side + edge * 0.917
                for j in range(6):
                    a = j * 2.39996
                    r = rng.uniform(0.08, 0.234)
                    u = x0 + r * math.cos(a)
                    v = y0 + r * math.sin(a)
                    z = 3.049 + (0.48 + 0.051 * (i % 3)) * rng.uniform(0.928, 1.074)
                    plants.line(
                        (u - 0.036, v + 0.016, z - 0.194), (u, v, z), 0.008, '58773a', 4
                    )
                    for k in range(4):
                        t = a + k * math.pi / 2
                        tx, ty = 0.065 * math.cos(t), 0.065 * math.sin(t)
                        plants.face(
                            [
                                (u, v, z),
                                (
                                    u + tx * 0.6 + ty * 0.43,
                                    v + ty * 0.6 - tx * 0.43,
                                    z + 0.024,
                                ),
                                (u + tx, v + ty, z + 0.062),
                                (
                                    u + tx * 0.55 - ty * 0.46,
                                    v + ty * 0.55 + tx * 0.46,
                                    z + 0.032,
                                ),
                            ],
                            rng.choice(('b64453', 'd96378', 'e98189', 'c94768')),
                        )


def portal_details(front, mid, z, width):
    stone, trim, light, flowers = Mesh(), Mesh(), Mesh(), Mesh()
    opening = width * 0.215
    portal = width * 0.395
    stairs = (portal + 3) * 0.5
    doors(trim, light, opening)
    landing(stone, trim, opening, stairs)
    piers(trim, opening, portal)
    planter_lamps(trim, light, flowers, stairs)
    for key, title, mesh, layer in (
        ('hall-east-stone', '东门 · 花岗石踏面与分缝', stone, 'buildings'),
        ('hall-bronze', '东门 · 仿铜门扇、柱面和灯架', trim, 'buildings'),
        ('hall-east-lights', '东门 · 门厅灯具与花池灯', light, 'buildings'),
        ('hall-sprays', '东门 · 花池边开花枝梢', flowers, 'vegetation'),
    ):
        mesh.v = [(front + x, mid + y, z + h) for x, y, h in mesh.v]
        yield key, title, mesh, layer
