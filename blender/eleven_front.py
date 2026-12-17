"""Street-facing stone base, window guards and two different porches at Teaching 11."""

from court_garden import seed
from eleven_classrooms import LANDING, PARAPET, edge_frame, portals, windows
from geometry import Mesh

LIGHT = 'c0c0b3'
DARK = '657274'
STEPS = ('bbb7ac', 'b4b1a8', 'b8b6ad')


def stone_base(m, length, top):
    """Stagger the dressed courses and recess the mortar under a narrow coping."""
    rng = seed(length, top)
    for j in range(6):
        z = top - 0.092 - 0.37 * (j + 1)
        a = 0
        while a < length:
            b = min(
                length, a + (0.385 if not a and j % 2 else rng.uniform(0.663, 0.851))
            )
            if length - b < 0.203:
                b = length
            m.box(
                (a + b) / 2,
                0.017,
                z + 0.182,
                b - a - 0.014,
                rng.uniform(0.06, 0.106),
                0.349,
                rng.choice(
                    ('a68b73', 'b29b83', 'a69281', 'a28b7a', 'baa28b', 'af977f')
                ),
            )
            a = b


def grills(m, b, i, length, entry, z):
    step = (b['height'] - LANDING - PARAPET) / b['levels']
    for level in range(int(b['levels'])):
        for u, w, sill, head, door in windows(i, length, level, entry, step):
            if door:
                continue
            h = head - sill - 0.047
            count = round(w / 0.127)
            for j in range(count):
                a = u - w / 2 + (j + 0.5) * w / count
                m.box(a, 0.034, z + (sill + head) / 2, 0.019, 0.022, h + 0.026, LIGHT)
            for j in range(5):
                m.box(
                    u,
                    0.029,
                    z + sill + 0.024 + j * h / 4,
                    w + 0.068,
                    0.031,
                    0.027,
                    'a4ada6',
                )
            for d in (-1, 1):
                m.box(
                    u + d * (w / 2 + 0.014),
                    0.02,
                    z + (sill + head) / 2,
                    0.035,
                    0.058,
                    h + 0.082,
                    DARK,
                )


def entrance(m, u, z, w, *, north=False):
    """Recessed double leaf in an open jamb. Folding grille at the north portal."""
    height = 2.58 if north else 2.34
    for sign in (-1, 1):
        a = u + sign * w / 4
        m.box(a, -0.66, z + height / 2, w / 2 - 0.036, 0.068, height - 0.032, '4a4b3f')
        m.box(a, -0.623, z + 1.368, w / 2 - 0.118, 0.023, 1.307, '303f43')
        m.box(a, -0.629, z + 0.352, w / 2 - 0.132, 0.021, 0.547, '766550')
        m.box(u + sign * 0.077, -0.561, z + 1.13, 0.033, 0.092, 0.396, 'c4a86a')
        m.box(
            u + sign * (w / 2 - 0.025),
            -0.619,
            z + height / 2,
            0.066,
            0.14,
            height,
            '856f57',
        )
    m.box(u, -0.617, z + height - 0.126, w, 0.044, 0.179, '475551')
    m.box(u, -0.566, z + 2.092, w, 0.047, 0.064, 'aa9579')
    if not north:
        return
    for i in range(18):
        a = u + (i - 8.5) * 0.123
        m.box(a, -0.125, z + 1.275, 0.025, 0.049, 2.546, LIGHT)
        if i and i != 9:
            for j in (0, 1, 2):
                t = z + j * 0.845 + 0.19
                m.line(
                    (a - 0.123, -0.096, t), (a, -0.096, t + 0.491), 0.009, '7d8783', 4
                )
                m.line(
                    (a, -0.096, t), (a - 0.123, -0.096, t + 0.491), 0.009, '7d8783', 4
                )
    for h in (0.049, 1.01, 1.71, 2.523):
        m.box(u, -0.124, z + h, w, 0.061, 0.046, '87928c')


def north_hood(m, lights, u, h):
    """Shallow barrel awning with fixed ribs, wall anchors and a warm strip."""

    def pos(i, v):
        a = (i - 9) / 9
        return u + 2.146 * a, v, h + 2.85 + 0.41 * (1 - a * a)

    for v in (0.067, 0.764, 1.425):
        for i in range(18):
            m.line(pos(i, v), pos(i + 1, v), 0.033, '535e5f')
    for i in range(18):
        m.face(
            [pos(i, 0), pos(i + 1, 0), pos(i + 1, 1.428), pos(i, 1.428)],
            '7b8786' if i % 2 else '87928d',
        )
        if i % 2 == 0:
            m.line(pos(i, 0), pos(i, 1.42), 0.024, DARK)
    for sign in (-1, 1):
        a = u + sign * 2.127
        m.line((a, 0, h + 2.85), (a, 1.421, h + 2.85), 0.049, DARK)
        m.line((a, 0, h + 2.263), (a, 1.223, h + 2.85), 0.032, DARK)
        m.box(a, 0.041, h + 2.528, 0.137, 0.104, 0.766, '4e5552')
    m.box(u, 0.6, h + 3.174, 1.24, 0.18, 0.108, '797f7c')
    lights.box(u, 0.61, h + 3.109, 1.13, 0.134, 0.031, 'ffedc9')
    m.box(u + 1.712, 0.041, h + 1.795, 0.624, 0.065, 0.265, '3b796b')
    for j in range(2):
        m.box(
            u + 1.709,
            0.078,
            h + 1.736 + j * 0.079,
            0.328 + j * 0.12,
            0.017,
            0.026,
            'deeadb',
        )


def east_hood(m, lights, trim, u, h):
    """Single square pier on the outer corner of the rose ceramic canopy."""
    rose = 'c89d8d'
    m.box(u, 1.077, h + 2.729, 3.916, 2.222, 0.47, rose)
    m.box(u, 1.068, h + 2.977, 3.957, 2.302, 0.068, '968878')
    m.box(u, 1.055, h + 2.483, 3.832, 2.112, 0.04, 'd4c0a7')
    for j in range(-14, 15):
        m.box(u + j * 0.135, 2.192, h + 2.723, 0.012, 0.013, 0.461, 'a67c6d')
    a = u + 1.067
    m.box(a, 1.411, h + 1.256, 0.492, 0.44, 2.512, rose)
    m.box(a, 1.411, h + 0.091, 0.521, 0.472, 0.187, '9f9080')
    m.box(u, 0.931, h + 2.441, 1.13, 0.21, 0.086, '898681')
    lights.box(u, 0.931, h + 2.387, 1.018, 0.156, 0.042, 'ffeed0')
    a = u - 3.24
    trim.box(a, 0.044, h + 6.897, 2.353, 0.091, 13.709, '8b8882')
    for j in range(-9, 10):
        trim.box(a + j * 0.124, 0.136, h + 6.937, 0.069, 0.166, 13.685, 'c5bfb5')
    for j in range(5):
        trim.box(a, 0.181, h + 0.122 + j * 3.39, 2.395, 0.087, 0.061, '968f83')


def facade(b, z):
    lights, trim, porch = Mesh(), Mesh(), Mesh()
    for i, door in portals(b).items():
        frame, length = edge_frame(b, i)
        m, l, low = Mesh(), Mesh(), Mesh()
        u = length * door['t']
        top = z + LANDING
        stone_base(m, length, top)
        grills(m, b, i, length, door, z)
        entrance(low, u, top, door['width'], north=i == 6)
        if i == 6:
            north_hood(low, l, u, top)
            for x, foot in ((4.849, z + 0.058), (30.373, z + 0.933)):
                end = z + b['height'] - 0.263
                m.cylinder(
                    x,
                    0.475,
                    (foot + end) / 2,
                    0.067,
                    end - foot,
                    'd1cbbc',
                    9,
                )
                m.cylinder(x, 0.475, foot + 0.166, 0.081, 0.128, '999a8e', 9)
                for j in range(5):
                    m.cylinder(x, 0.476, top + j * 3.335, 0.085, 0.072, '909283', 9)
            m.box(length - 1.04, 0.039, top + 1.465, 0.856, 0.079, 0.452, '584e41')
        else:
            east_hood(low, l, m, u, top)
        porch.extend(frame.place(low))
        trim.extend(frame.place(m))
        lights.extend(frame.place(l))
    return trim, lights, porch
