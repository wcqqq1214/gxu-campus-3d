"""The east-facing sign in the Civil Engineering grass oval and the corner stone.

The complete front photo locates the rock near the street corner. In the
English banner the sign reads from south to north. The red heart, white
strokes and inscription are geometry. Dimensions, stone profile and the
small coloured discs either side of the inscription are approximations.
"""

import math
from pathlib import Path

from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from court_garden import point, seed
from court_surfaces import Frame
from geometry import Mesh
from south_gate import inscription

FONT = Path(__file__).parent / 'fonts/GXUCollegeSigns.ttf'


def letter(mesh, profile, base, face, edge, depth=0.26):
    """Closed face and returns, using the same outline on the back."""
    contour = [Vector((x, h, 0)) for x, h in profile]

    def at(i, d):
        x, h = profile[i]
        return x, d, base + h

    for a, b, c in tessellate_polygon([contour]):
        if (contour[b] - contour[a]).cross(contour[c] - contour[a]).z < 0:
            b, c = c, b
        mesh.face([at(i, -depth / 2) for i in (a, b, c)], face)
        mesh.face([at(i, depth / 2) for i in (a, c, b)], face)
    for i in range(len(profile)):
        mesh.face(
            [
                at(i - 1, -depth / 2),
                at(i - 1, depth / 2),
                at(i, depth / 2),
                at(i, -depth / 2),
            ],
            edge,
        )


def heart():
    right = []
    for a, b, c, d in [
        ((0, 0), (0.163, 0.136), (0.492, 0.421), (0.525, 0.66)),
        ((0.525, 0.66), (0.58, 0.955), (0.247, 1.114), (0, 0.915)),
    ]:
        for i in range(11):
            t = i / 11
            right.append(
                tuple(
                    u * (1 - t) ** 3
                    + 3 * v * t * (1 - t) ** 2
                    + 3 * w * t * t * (1 - t)
                    + s * t**3
                    for u, v, w, s in zip(a, b, c, d, strict=True)
                )
            )
    loop = right + [(0, 0.915)] + [(-x, h) for x, h in reversed(right[1:])]
    return [(x - 1.049, h) for x, h in loop]


def civil_sign(ground, site):
    frame = Frame(*site['center'], math.pi / 2)
    slab = Mesh()
    top = ground(*site['center']) + 0.328
    slab.box(0, 0, top - 0.284, 3.846, 0.418, 0.553, 'b5b5ac')
    slab.box(0, 0, top - 0.179, 3.869, 0.434, 0.358, 'e9e9de')
    letter(slab, heart(), top - 0.008, 'e12324', 'b2171a', 0.296)
    white, side = 'f7f5ed', 'd0cfc6'
    # 土 and 木 have wide slab stems and fine horizontal bars. The feet
    # on 木 splay out from the crossbar as on the freestanding sign.
    letter(
        slab,
        [
            (-0.491, 0),
            (0.486, 0),
            (0.486, 0.091),
            (0.131, 0.091),
            (0.131, 0.606),
            (0.434, 0.606),
            (0.434, 0.687),
            (0.131, 0.687),
            (0.131, 0.965),
            (-0.144, 0.965),
            (-0.144, 0.687),
            (-0.437, 0.687),
            (-0.437, 0.606),
            (-0.144, 0.606),
            (-0.144, 0.091),
            (-0.491, 0.091),
        ],
        top - 0.003,
        white,
        side,
    )
    letter(
        slab,
        [
            (0.539, 0),
            (0.811, 0),
            (0.933, 0.599),
            (0.946, 0.599),
            (0.946, 0),
            (1.2, 0),
            (1.2, 0.599),
            (1.221, 0.599),
            (1.358, 0),
            (1.618, 0),
            (1.478, 0.599),
            (1.586, 0.599),
            (1.586, 0.676),
            (1.2, 0.676),
            (1.2, 0.941),
            (0.946, 0.941),
            (0.946, 0.676),
            (0.571, 0.676),
            (0.571, 0.599),
            (0.678, 0.599),
        ],
        top - 0.003,
        white,
        side,
    )
    for i, char in enumerate('建设世界一流学科'):
        slab.extend(
            inscription(
                char,
                0.079 + (i - 3.5) * 0.239,
                -0.224,
                top - 0.151,
                0.194,
                0.187,
                '19243b',
                False,
                font_path=FONT,
                flat=True,
                curve_resolution=1,
            )
        )
    for x, tint in ((-1.02, '268db3'), (1.15, 'ad3030')):
        for y, r, c in (
            (-0.223, 0.099, tint),
            (-0.233, 0.073, 'f1f1e4'),
            (-0.241, 0.044, tint),
        ):
            slab.line(
                (x, y + 0.008, top - 0.155), (x, y - 0.003, top - 0.155), r, c, 16
            )
    return frame.place(slab)


def rock(ground):
    """A split limestone crown with a flared base. No invented text on the tablet."""
    x, n = -468.16, -862.25
    rng = seed(x, n)
    stone = Mesh()
    z = ground(x, n)

    # Two lobes meet in a saddle, leaving a thin ridge above the stem.
    def lobe(rings):
        prev = None
        for level, u, v, a, b in rings:
            rim = []
            for i in range(16):
                t = math.tau * i / 16 + 0.069 * level
                r = rng.uniform(0.88, 1.13) * (1 + 0.136 * math.cos(5 * t))
                rim.append(
                    (
                        x + u + r * a * math.cos(t),
                        n + v + r * b * math.sin(t),
                        z + level + rng.uniform(-0.049, 0.049),
                    )
                )
            if prev:
                for i in range(16):
                    color = rng.choice(
                        ('c6c4bc', 'bbbbb9', 'c8c9c5', 'bfbeba', 'c3c1bb')
                        if level > 0.6
                        else ('929084', 'a7a28f', 'aba693')
                    )
                    stone.face([prev[i - 1], prev[i], rim[i]], color)
                    stone.face([prev[i - 1], rim[i], rim[i - 1]], color)
            else:
                stone.face(rim[::-1], '726f61')
            prev = rim
        stone.face(prev, 'cfcdc6')

    lobe(
        [
            (-0.21, 0, 0, 0.522, 0.465),
            (0.08, -0.04, 0, 0.54, 0.464),
            (0.49, -0.025, 0.04, 0.354, 0.326),
            (0.862, 0.12, -0.016, 0.278, 0.282),
            (1.189, 0.032, 0, 0.361, 0.366),
            (1.472, -0.037, 0.008, 0.501, 0.467),
            (1.757, -0.16, 0.051, 0.483, 0.346),
            (1.947, -0.131, 0.104, 0.258, 0.189),
            (2.114, -0.19, 0.125, 0.352, 0.257),
            (2.329, -0.218, 0.169, 0.136, 0.132),
        ]
    )
    lobe(
        [
            (1.081, 0.14, 0, 0.18, 0.138),
            (1.4, 0.323, -0.147, 0.317, 0.316),
            (1.667, 0.514, -0.26, 0.349, 0.269),
            (1.849, 0.613, -0.316, 0.175, 0.191),
        ]
    )
    lobe(
        [
            (1.039, 0.031, 0.143, 0.139, 0.159),
            (1.4, -0.152, 0.241, 0.33, 0.352),
            (1.639, -0.288, 0.403, 0.26, 0.324),
            (1.817, -0.304, 0.473, 0.106, 0.192),
        ]
    )
    he = ground(x + 0.21, n - 0.824)
    stone.box(x + 0.21, n - 0.824, he + 0.05, 0.695, 0.47, 0.375, '424345')

    def rim(d):
        w = 0.355 - d
        return [
            (*point(x + 0.21, n - 0.824, 0, u, v), he + 0.367 + v * 0.43 + d * 0.4)
            for u, v in ((-w, -0.24 + d), (w, -0.24 + d), (w, 0.24 - d), (-w, 0.24 - d))
        ]

    cap = rim(0)
    for i, b in enumerate(cap):
        a = cap[i - 1]
        stone.face([(*a[:2], he + 0.208), (*b[:2], he + 0.208), b, a], '4c4e4a')
    stone.face(cap, '565754')
    stone.face(rim(0.029), 'dbd8cb')
    return stone
