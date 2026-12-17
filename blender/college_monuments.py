"""Planting and cut name stones of the colleges north and south of Teaching 10.

Geometry is a profile study from each faculty's own photographs. The rock
face is cut on a shallow plane so every stroke is physically on the stone.
"""

import math
import random

from court_surfaces import Frame, existing_deck
from geometry import Mesh
from south_gate import inscription

FOREST = [
    (0.202, -0.084, 1.008, 0.457),
    (0.48, -0.102, 0.983, 0.518),
    (0.93, -0.041, 0.955, 0.559),
    (1.74, 0.026, 0.846, 0.544),
    (2.13, 0.092, 0.793, 0.511),
    (2.61, 0.228, 0.632, 0.443),
    (2.979, 0.335, 0.536, 0.353),
    (3.193, 0.378, 0.344, 0.225),
    (3.291, 0.35, 0.111, 0.118),
]
FIELD = [
    (0.328, 0.062, 1.552, 0.563),
    (0.582, -0.178, 1.739, 0.687),
    (1.029, -0.38, 1.792, 0.714),
    (1.52, -0.311, 1.793, 0.762),
    (2.34, 0.168, 1.603, 0.684),
    (2.85, 0.598, 1.521, 0.598),
    (3.32, 0.78, 1.187, 0.431),
    (3.579, 0.934, 0.622, 0.288),
    (3.65, 1.013, 0.237, 0.12),
]


def incised_stone(m, x, y, z, *, forestry):
    g = Mesh()
    if forestry:
        profile = FOREST
        text = '林学院'
        base = (108, 88, 75)
        stairs = (
            (2.628, 1.61, 0, 0.535, '986355'),
            (2.675, 1.68, 0.24, 0.089, 'b0765e'),
        )
        tilt = -0.32
    else:
        profile = FIELD
        text = '农学院'
        base = (178, 156, 122)
        stairs = (
            (4.692, 2.18, -0.105, 0.564, '8e3d32'),
            (4.723, 2.189, 0.168, 0.048, 'be7860'),
            (4.149, 1.92, 0.269, 0.164, '9c493a'),
            (4.161, 1.929, 0.352, 0.033, 'bf775d'),
        )
        tilt = -0.104
    for w, d, h, t, col in stairs:
        g.box(0, 0, h, w, d, t, col)

    def cut(u, h):
        return (
            -0.352 + 0.12 * u + 0.043 * (h - 1.78)
            if forestry
            else -0.509 - 0.052 * u + 0.104 * (h - 1.78)
        )

    def patina(u, v, h):
        q = u + 0.119 * math.sin(1.71 * h + 2.5 * v) + 0.242 * v
        a = 12 * q + (1.43 if forestry else 4.82) * h
        r = math.sin(3.6 * q + 1.2 * h) + 0.463 * math.cos(7 * v + 0.54 * h)
        vein = math.sin(1.54 * a + 0.85 * math.sin(1.732 * h) + 0.32 * math.sin(9 * u))
        fleck = math.cos(27 * v + 49 * h + 18 * math.sin(5.2 * q))
        diff = (
            8.413 * r
            + 6.18 * math.cos(a)
            + 17.5 * max(0, vein) ** 5
            + 6.74 * fleck
            + 7 * h
            - 19
        )
        if not forestry:
            diff *= 0.764
        return bytes(
            round(c + diff + (k - 1) * r * 3) for k, c in enumerate(base)
        ).hex()

    def around(h, mid, w, d):
        row = []
        for i in range(56):
            a = math.tau * i / 56 + 0.04 * h + 0.014 * math.sin(3 * i + 5 * h)
            r = (
                1
                + 0.055 * math.cos(4 * a + 0.9 * h)
                + 0.046 * math.sin(9 * a + 1.25 * h)
                + 0.021 * math.cos(11 * a - 5 * h)
            )
            u = mid + w * math.cos(a) * r
            v = d * math.sin(a) * r
            level = h + 0.042 * math.sin(5 * a + 0.756 * h) + 0.036 * math.cos(3 * a)
            plane = cut(u, level)
            if not forestry and v < 0 and -0.27 < u < 0.83 and 0.591 < level < 2.996:
                # At the narrower foot the right edge of 院 used to project
                # past the angled rock. Carry the polished face to both
                # sides of the lettering before joining the rough shoulder.
                v = plane
            row.append((u, max(v, plane), level))
        return row

    prev = around(*profile[0])
    for lo, hi in zip(profile, profile[1:]):
        n = max(3, math.ceil((hi[0] - lo[0]) / 0.098))
        for j in range(1, n + 1):
            row = around(*(a + (b - a) * j / n for a, b in zip(lo, hi, strict=True)))
            for i in range(len(row)):
                quad = [prev[i - 1], prev[i], row[i], row[i - 1]]
                g.face(quad, tuple(patina(*p) for p in quad))
            prev = row
    g.face(prev, tuple(patina(*p) for p in prev))
    for i, char in enumerate(text):
        u, h, w = (
            (0.009, 2.224 - 0.557 * i, 0.481)
            if forestry
            else (0.277, 2.424 - 0.613 * i, 0.566)
        )
        glyph = inscription(
            char,
            u,
            0,
            h,
            w,
            w,
            'be3730' if forestry else 'bd3f31',
            False,
            flat=True,
            curve_resolution=2,
        )
        glyph.v = [(q, cut(q, p) - 0.014, p) for q, _, p in glyph.v]
        g.extend(glyph)
    g.v = [(u, v, z + h) for u, v, h in g.v]
    m.extend(Frame(x, y, tilt).place(g))


def bamboo(m, x, y, z, height, seed):
    """A compact clump. Slender jointed culms carry drooping leaf pairs."""
    rng = random.Random(seed)
    colours = ('395028', '344831', '5b742d', '769040', '7c9942', '476839')
    for i in range(9):
        a = i * 2.4
        reach = rng.uniform(0.45, 1.46)
        u = reach * math.cos(a)
        v = reach * math.sin(a)
        h = height * rng.uniform(0.723, 1.053)

        def branch(t):
            return (x + u * (0.168 + t * t), y + v * (0.168 + t * t), z + t * h)

        for k in range(4):
            m.line(
                branch(k * 0.26 - 0.022),
                branch((k + 1) * 0.26 - 0.021),
                0.031 - 0.003 * k,
                '637034',
                5,
            )
        for j in range(9):
            start = branch(0.292 + 0.088 * j)
            theta = a + (0.848 if j % 2 == 0 else -0.793)
            if j % 4 in (1, 2):
                theta += 1.693
            dr = 1.063 - 0.034 * j
            dx, dy = math.cos(theta), math.sin(theta)

            def at(t, across=0, dz=0):
                return (
                    start[0] + dr * dx * t - dy * across,
                    start[1] + dr * dy * t + dx * across,
                    start[2] + 0.467 * t - 0.27 * t * t + dz,
                )

            m.line(start, at(1), 0.014, '5e6e2f', 4)
            for k in range(9):
                t = 0.129 + 0.111 * k
                for sign in (-1, 1):
                    side = sign * rng.uniform(0.128, 0.376)
                    fall = rng.uniform(0.151, 0.569)
                    p = at(t)
                    mid = at(t + 0.165, side * 0.43, -0.205 * fall)
                    tip = at(t + 0.383, side, -fall)
                    m.face(
                        [
                            p,
                            (mid[0] - 0.062 * dx, mid[1] - 0.062 * dy, mid[2]),
                            tip,
                            (mid[0] + 0.062 * dx, mid[1] + 0.062 * dy, mid[2] + 0.044),
                        ],
                        rng.choice(colours),
                    )


def entrance(b):
    entry = next(e for e in b['form']['entrances'] if e.get('primary'))
    return Frame(
        *entry.get('outerCenter', entry['center']), math.radians(180 - entry['bearing'])
    )


def link_surface(scene, frame, name):
    """Keep paint, stone ends and drains on the existing triangular walk."""
    obj = scene.objects['site-' + name + '-south-front-connection']
    return existing_deck(obj, {'path', 'road'}, frame=frame)


def downlights(m, lights, xs, v, z, r=0.18):
    for x in xs:
        m.cylinder(x, v, z - 0.019, r + 0.04, 0.062, '716f65', 12)
        lights.cylinder(x, v, z - 0.061, r, 0.038, 'fff1d4', 12)


def plate(m, u, v, h, w, depth, letters='', *, silver=False):
    """Bronze edge, folded face and through bolts. Depth measured vertically."""
    light = 'd6d2bc' if silver else 'd6af62'
    ink = '483e2d' if silver else '3b3323'
    m.box(u, v + 0.017, h, w + 0.018, 0.056, depth + 0.015, '504837')
    m.box(u, v - 0.013, h, w, 0.019, depth, light)
    for i in (-1, 1):
        for j in (-1, 1):
            p, q = u + i * (w * 0.5 - 0.02), h + j * (depth * 0.5 - 0.046)
            m.line((p, v - 0.022, q), (p, v - 0.033, q), 0.011, ink, 6)
    if letters:
        pitch = min(0.85 * w, depth * 0.907 / len(letters))
        for i, char in enumerate(letters):
            z = h + (0.5 * (len(letters) - 1) - i) * pitch
            m.extend(
                inscription(
                    char,
                    u,
                    v - 0.028,
                    z,
                    pitch * 0.81,
                    pitch * 0.87,
                    ink,
                    False,
                    flat=True,
                    curve_resolution=1,
                )
            )


def notice(m, x, y, z):
    """Red freestanding panel under the canopy. Omit transient copy."""
    for side in (-1, 1):
        u = x + 0.394 * side
        m.box(u, y, z + 0.704, 0.034, 0.036, 1.367, 'aca397')
        m.box(u, y, z + 0.035, 0.051, 0.476, 0.048, '868177')
    m.box(x, y, z + 0.847, 0.817, 0.062, 1.085, 'c9b798')
    m.box(x, y - 0.029, z + 0.846, 0.775, 0.012, 1.045, 'a92f25')
    for i in range(12):
        m.box(
            x,
            y - 0.037,
            z + 1.256 - 0.068 * i,
            0.433 if i == 0 else (0.64 if i != 11 else 0.24),
            0.005,
            0.024 if i == 0 else 0.009,
            'dfb07a',
        )
