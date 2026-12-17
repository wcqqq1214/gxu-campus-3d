"""Reusable sections measured around an existing glass or appliance face.

Local -Y is outdoors. Keep the original glazing for shading and evening light.
The shop drawings are representative estimates, not records of individual rooms.
"""

import math

from geometry import Mesh

SEAL = '394349'
STEEL = '859193'
SILVER = 'bdc3bf'
CAP = 'e0ded1'
SHADOW = '747e7b'
SHADE = '406e62'


def sash(kind):
    m = Mesh()
    school = kind == 'school'
    wide = kind == 'wide'
    # A return behind the outer bead meets the existing plaster or surround.
    w = 3.8 if wide else 2.1
    h = 1.815 if school else 1.71
    frame = '4f6067' if school else '879292' if wide else '969d95'
    depth = 0.147 if school else 0.127
    for side in (-1, 1):
        m.box(side * (w / 2 + 0.026), -0.027, 0, 0.086, 0.192, h + 0.105, frame)
        m.box(side * (w / 2 - 0.033), -0.044, 0, 0.039, 0.113, h, SEAL)
        m.box(side * (w / 2 + 0.051), -0.131, 0, 0.033, 0.032, h + 0.112, SILVER)
    for side in (-1, 1):
        m.box(0, -0.032, side * (h / 2 - 0.004), w + 0.038, 0.174, 0.085, frame)
        m.box(0, -0.047, side * (h / 2 - 0.056), w - 0.079, 0.105, 0.035, SEAL)
    # A shallow sloping drip over the head, and a darker groove under the sill.
    if kind != 'hood':
        m.box(0, -0.074, h / 2 + 0.073, w + 0.19, 0.238, 0.063, CAP)
        m.box(0, -0.173, h / 2 + 0.029, w + 0.128, 0.031, 0.025, SHADOW)
    else:
        m.box(0, -0.316, h / 2 + 0.012, w + 0.184, 0.043, 0.054, 'c2c3b6')
    if school or kind == 'hood':
        m.box(0, -0.097, -h / 2 - 0.098, w + 0.236, 0.344, 0.104, 'd1cfc0')
        m.box(0, -0.203, -h / 2 - 0.16, w + 0.19, 0.062, 0.026, SHADOW)
    m.box(0, -0.126, -h / 2 + 0.006, w + 0.104, 0.122, 0.042, SILVER)
    for index in (-1, 1) if wide else (0,):
        x = index * w / 6
        m.box(x, -0.067, 0, 0.081, 0.12, h - 0.067, frame)
        m.box(x - 0.022, -0.13, 0, 0.026, 0.022, h - 0.06, SILVER)
    transom = h * 0.245 if school else h / 2 - 0.4
    m.box(0, -0.064, transom, w - 0.029, depth, 0.068, frame)
    m.box(0, -depth + 0.008, transom + 0.018, w - 0.042, 0.026, 0.028, SILVER)
    if school:
        m.box(0, -0.062, h / 2 + 0.136, w + 0.31, 0.303, 0.052, 'c9c7bd')
    return m


def grille():
    # Barred lower floor windows in the west lanes. Turn the existing flat strips
    # back to the wall at the head and sill so they read from oblique angles.
    m = Mesh()
    for s in (-1, 1):
        m.box(s * 1.086, -0.141, 0, 0.033, 0.233, 1.721, STEEL)
        for y in (0.28, 0.004):
            m.box(0, -y, s * 0.806, 2.213, 0.036, 0.045, SILVER)
        for x in (-1.086, 0, 1.086):
            m.box(x, -0.146, s * 0.806, 0.038, 0.257, 0.041, STEEL)
    for i in range(-4, 5):
        m.box(i * 2.1 / 8, -0.273, 0, 0.022, 0.023, 1.592, '909995')
    for z in (-0.36, 0.367):
        m.box(0, -0.291, z, 2.16, 0.02, 0.025, SILVER)
    return m


def enclosure():
    m = Mesh()
    for s in (-1, 1):
        m.box(s * 1.69, -0.012, 0, 0.098, 0.145, 2.226, 'cbcabe')
        m.box(s * 1.71, 0.492, 0.663, 0.076, 1.024, 0.065, SILVER)
        m.box(s * 1.707, 0.468, 0, 0.053, 0.061, 2.178, STEEL)
        m.box(s * 1.69, 0.446, -1.072, 0.099, 1.078, 0.09, CAP)
        m.box(s * 1.69, 0.446, 1.053, 0.099, 1.078, 0.116, SHADOW)
    m.box(0, -0.055, -1.065, 3.459, 0.151, 0.083, SILVER)
    m.box(0, -0.049, 1.03, 3.47, 0.112, 0.107, SHADOW)
    m.box(0, -0.071, 0.652, 3.412, 0.074, 0.055, 'b9bfb8')
    return m


def sunshade():
    m = Mesh()
    for x in (-1.58, 1.58):
        m.line((x, -0.052, -0.45), (x, -0.656, -0.172), 0.018, STEEL)
    m.box(0, -0.137, -0.041, 3.625, 0.25, 0.061, STEEL)
    m.box(0, -0.682, -0.222, 3.6, 0.048, 0.122, '386751')
    for i in range(14):
        x = i * 3.6 / 14 - 1.8
        y = x + 3.6 / 14
        face = [
            (x, -0.052, -0.013),
            (x, -0.707, -0.177),
            (y, -0.707, -0.177),
            (y, -0.052, -0.013),
        ]
        m.face(face, '558a73' if i % 2 == 0 else '67957f')
        m.face([(a, b, c - 0.015) for a, b, c in reversed(face)], SHADE)
    m.box(0, -0.701, -0.276, 3.61, 0.058, 0.022, 'b4c2ac')
    return m


def door():
    m = Mesh()
    for side in (-1, 1):
        m.box(side * 1.052, -0.026, 0.100, 0.087, 0.103, 2.379, STEEL)
        m.box(side * 0.034, -0.027, 0.094, 0.063, 0.1, 2.39, '7f8886')
        m.box(side * 0.552, -0.029, -0.942, 0.965, 0.077, 0.21, 'a2a6a0')
        for z in (-0.32, 0.178):
            m.box(side * 0.147, -0.105, z, 0.044, 0.175, 0.046, SILVER)
        m.cylinder(side * 0.147, -0.193, -0.07, 0.023, 0.613, 'dad5bc', n=8)
        m.box(side * 0.843, -0.061, 0.754, 0.225, 0.115, 0.079, STEEL)
    m.box(0, -0.056, 0.917, 2.194, 0.092, 0.123, '919993')
    m.box(0, -0.055, 1.255, 2.192, 0.097, 0.092, STEEL)
    m.box(0, -0.052, -1.057, 2.17, 0.118, 0.059, SEAL)
    return m


def condenser():
    m = Mesh()
    # Frame the existing vent slots. A pale sheet folds over the cabinet edges.
    m.box(0, -0.022, 0.227, 0.878, 0.098, 0.067, 'd6d6ca')
    m.box(0, -0.019, -0.232, 0.861, 0.077, 0.045, 'c1c2b3')
    m.box(0.402, -0.012, 0, 0.055, 0.077, 0.431, 'c9cabc')
    m.box(-0.161, -0.019, 0, 0.014, 0.064, 0.449, SHADOW)
    for x in (-0.307, 0.307):
        m.box(x, 0.386, -0.28, 0.057, 0.06, 0.616, STEEL)
        m.box(x, 0.17, -0.362, 0.052, 0.449, 0.043, STEEL)
        m.line((x, 0.39, -0.56), (x, -0.013, -0.363), 0.02, STEEL, 4)
    # Existing octagonal fan is behind the blades. Concentric guards are
    # real rings. Leave the space between them open.
    for r, thickness, d, color in (
        (0.215, 0.027, 0.041, 'b2b7b1'),
        (0.172, 0.009, 0.062, '868f8e'),
        (0.112, 0.009, 0.062, '8b9899'),
    ):
        for i in range(20):
            a, b = math.tau * i / 20, math.tau * (i + 1) / 20

            def p(t, radius, out):
                return 0.108 + radius * math.cos(t), -out, radius * math.sin(t)

            m.face(
                [
                    p(a, r, d),
                    p(b, r, d),
                    p(b, r - thickness, d),
                    p(a, r - thickness, d),
                ],
                color,
            )
            if r > 0.2:
                m.face([p(a, r, 0), p(b, r, 0), p(b, r, d), p(a, r, d)], SILVER)
    for i in range(6):
        a = i * math.tau / 6

        def at(rad, delta, d):
            return 0.108 + rad * math.cos(a + delta), -d, rad * math.sin(a + delta)

        m.face(
            [
                at(0.023, 0, 0.035),
                at(0.169, 0.36, 0.037),
                at(0.176, 0.75, 0.032),
                at(0.05, 0.69, 0.031),
            ],
            '526167',
        )
        m.line(at(0.017, 0, 0.059), at(0.2, 0, 0.059), 0.005, '9aa4a2', 4)
    m.line((0.108, -0.024, 0), (0.108, -0.071, 0), 0.044, STEEL, 10)
    m.face(
        [
            (
                0.108 + 0.044 * math.cos(i * math.tau / 10),
                -0.071,
                0.044 * math.sin(i * math.tau / 10),
            )
            for i in range(10)
        ],
        'c6cac2',
    )
    return m


def pipe(kind):
    m = Mesh()
    if kind == 'downpipe':
        m.cylinder(0, -0.135, 1.65, 0.061, 3.301, 'c8c5b3', n=8)
        for z in (0.41, 2.39):
            m.box(0, -0.039, z, 0.101, 0.11, 0.078, SHADOW)
            m.cylinder(0, -0.135, z, 0.074, 0.064, '93988c', n=8)
        m.cylinder(0, -0.135, 3.245, 0.069, 0.112, CAP, n=8)
    else:
        s = 1 if kind == 'elbow' else -1
        m.cylinder(0, -0.135, 0, 0.071, 0.116, CAP, n=8)
        m.line((0, -0.135, 0), (0, -0.019, s * 0.112), 0.061, 'c8c5b3', 8)
        m.box(0, -0.018, s * 0.104, 0.187, 0.064, 0.167, SHADOW)
    return m


def models():
    return {
        'paired': ('普通双扇窗', 136, sash('paired')),
        'hood': ('挑檐窗', 136, sash('hood')),
        'wide': ('教室宽窗', 147, sash('wide')),
        'school': ('深框上亮窗', 156, sash('school')),
        'door': ('门厅五金', 69, door()),
        'grille': ('低层窗护栏', 71, grille()),
        'enclosure': ('封阳台转角', 136, enclosure()),
        'sunshade': ('折臂雨篷', 155, sunshade()),
        'condenser': ('窗下机架及风罩', 61, condenser()),
        'downpipe': ('排水立管', 118, pipe('downpipe')),
        'elbow': ('上弯管', 118, pipe('elbow')),
        'outlet': ('下弯管', 118, pipe('outlet')),
    }
