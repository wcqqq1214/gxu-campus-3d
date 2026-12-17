"""Animal Science courtyard memorial. A small architectural study of the
stationary bronze visible in the faculty's April remembrance photographs.
"""

import math

from court_surfaces import Frame
from geometry import Mesh
from south_gate import inscription

DARK = '39362b'
METAL = '766445'
PATINA = '5b5842'
EDGE = '87724b'


def sculpt(m):
    def shell(rows, col, n=18, pleat=0):
        prev = None
        for i, (x, y, h, w, d) in enumerate(rows):
            row = []
            for k in range(n):
                a = math.tau * k / n
                k1 = 1 + pleat * math.sin(8 * a + 0.42 * i)
                row.append((x + w * math.cos(a) * k1, y + d * math.sin(a) * k1, h))
            if prev:
                for k in range(n):
                    tint = col
                    m.face([prev[k - 1], prev[k], row[k], row[k - 1]], tint)
            else:
                m.face(row[::-1], DARK)
            prev = row
        m.face(prev, col)

    # Tailored coat with a flat cut at the shoulders. The raised lapels,
    # shirt and tie face the approach to the memorial.
    m.box(0, 0, 0.029, 0.718, 0.426, 0.064, PATINA)
    shell(
        [
            (0, 0, 0.042, 0.289, 0.19),
            (0, 0, 0.261, 0.307, 0.201),
            (0, -0.009, 0.438, 0.35, 0.215),
            (0, -0.006, 0.549, 0.331, 0.213),
            (0, 0, 0.666, 0.196, 0.154),
            (0, 0, 0.691, 0.119, 0.126),
        ],
        PATINA,
        24,
        0.042,
    )
    for s in (-1, 1):
        shell(
            [
                (s * 0.313, 0, 0.391, 0.103, 0.173),
                (s * 0.346, 0.002, 0.49, 0.118, 0.185),
                (s * 0.355, 0.007, 0.544, 0.094, 0.165),
                (s * 0.328, 0.011, 0.594, 0.082, 0.137),
                (s * 0.271, 0.01, 0.636, 0.079, 0.105),
                (s * 0.206, 0.012, 0.659, 0.046, 0.084),
            ],
            PATINA,
            13,
            0.034,
        )
        # Project both sides of the peaked lapel clear of the folded chest.
        a = (s * 0.135, -0.151, 0.665)
        b = (s * 0.263, -0.201, 0.517)
        c = (s * 0.177, -0.23, 0.483)
        d = (s * 0.228, -0.219, 0.449)
        e = (s * 0.033, -0.233, 0.147)
        f = (s * 0.067, -0.25, 0.393)
        g = (s * 0.097, -0.238, 0.527)
        lapel = [(a, b, c), (a, c, g), (g, c, f), (f, c, d), (f, d, e)]
        for p, q, r in lapel:
            m.face([p, r, q] if s > 0 else [p, q, r], METAL)
        for p, q in ((b, a), (c, b), (d, c), (e, d), (g, f), (f, e)):
            m.line(p, q, 0.006, EDGE, 6)
        # Collar falls from behind the neck over the upper fold.
        shirt = [
            (s * 0.133, -0.152, 0.679),
            (s * 0.102, -0.241, 0.504),
            (s * 0.023, -0.232, 0.584),
            (s * 0.104, -0.194, 0.639),
        ]
        m.face(shirt[::-1] if s > 0 else shirt, EDGE)
        m.line(shirt[1], shirt[2], 0.005, PATINA, 6)
        m.line((s * 0.279, -0.121, 0.114), (s * 0.31, -0.126, 0.388), 0.015, METAL, 7)
    shell(
        [
            (0, -0.224, 0.206, 0.026, 0.017),
            (0, -0.228, 0.434, 0.038, 0.03),
            (0, -0.22, 0.533, 0.023, 0.032),
            (0, -0.208, 0.577, 0.037, 0.041),
            (0, -0.201, 0.605, 0.021, 0.026),
        ],
        DARK,
        9,
    )
    for k in range(2):
        m.line(
            (0, -0.196, 0.097 + k * 0.074),
            (0, -0.219, 0.097 + k * 0.074),
            0.014,
            EDGE,
            9,
        )
    shell(
        [
            (0, 0, 0.54, 0.137, 0.164),
            (0, -0.024, 0.646, 0.128, 0.141),
            (0, -0.039, 0.768, 0.122, 0.12),
            (0, -0.041, 0.862, 0.126, 0.131),
        ],
        METAL,
    )
    shell(
        [
            (0, -0.118, 0.715, 0.061, 0.092),
            (0, -0.105, 0.74, 0.093, 0.126),
            (0, -0.088, 0.791, 0.132, 0.142),
            (0, -0.068, 0.859, 0.144, 0.165),
            (0, -0.069, 0.93, 0.153, 0.166),
            (0, -0.072, 0.973, 0.151, 0.166),
            (0, -0.066, 1.057, 0.14, 0.157),
            (0, -0.046, 1.099, 0.119, 0.134),
            (0, -0.037, 1.128, 0.077, 0.095),
            (0, -0.045, 1.139, 0.025, 0.036),
        ],
        METAL,
        24,
    )
    # A higher forehead, receding at the temples. Rear cap stops above
    # the collar. Eye rims wrap back above each ear.
    shell(
        [
            (0, 0.027, 0.818, 0.112, 0.107),
            (0, 0.021, 0.911, 0.154, 0.122),
            (0, 0.04, 0.993, 0.161, 0.108),
            (0, 0.024, 1.056, 0.149, 0.112),
            (0, 0.023, 1.108, 0.106, 0.085),
            (0, 0.013, 1.14, 0.04, 0.042),
        ],
        PATINA,
        18,
        0.025,
    )
    shell(
        [
            (0, -0.235, 0.848, 0.026, 0.018),
            (0, -0.243, 0.873, 0.037, 0.046),
            (0, -0.223, 0.923, 0.022, 0.042),
            (0, -0.212, 0.966, 0.016, 0.034),
        ],
        EDGE,
        9,
    )
    m.line((-0.021, -0.246, 0.926), (0.021, -0.246, 0.926), 0.006, DARK, 6)
    for s in (-1, 1):
        shell(
            [
                (s * 0.142, -0.038, 0.839, 0.013, 0.019),
                (s * 0.153, -0.044, 0.887, 0.024, 0.037),
                (s * 0.155, -0.036, 0.941, 0.028, 0.041),
                (s * 0.145, -0.03, 0.954, 0.021, 0.032),
            ],
            METAL,
            9,
        )
        shell(
            [
                (s * 0.134, 0, 0.922, 0.024, 0.059),
                (s * 0.154, -0.011, 1.001, 0.023, 0.081),
                (s * 0.13, -0.008, 1.06, 0.028, 0.086),
                (s * 0.094, 0.016, 1.104, 0.017, 0.021),
            ],
            PATINA,
            9,
        )
        m.line((s * 0.126, -0.196, 0.932), (s * 0.161, -0.03, 0.943), 0.006, DARK, 5)
        m.line((s * 0.032, -0.227, 0.963), (s * 0.107, -0.196, 0.964), 0.009, DARK, 6)
        m.line((s * 0.035, -0.231, 0.927), (s * 0.098, -0.214, 0.92), 0.007, PATINA, 5)
        m.line((s * 0.052, -0.224, 0.809), (0, -0.244, 0.814), 0.007, DARK, 6)
        m.line((s * 0.048, -0.22, 0.802), (0, -0.241, 0.797), 0.007, EDGE, 6)
        ring = []
        for j in range(14):
            a = math.tau * j / 14
            ring.append(
                (
                    s * (0.076 + 0.056 * math.cos(a)),
                    -0.232 + 0.0225 * math.cos(a),
                    0.918 + 0.036 * math.sin(a),
                )
            )
        for j, p in enumerate(ring):
            m.line(ring[j - 1], p, 0.0058, DARK, 5)


def monument(m, bronze, x, v, z):
    g = Mesh()
    for k, (w, d) in enumerate([(2.94, 2.773), (2.426, 2.241), (1.926, 1.738)]):
        h = k * 0.12
        g.box(0, 0, h + 0.054, w, d, 0.137, '393b38')
        g.box(0, 0, h + 0.101, w + 0.012, d + 0.012, 0.036, '484844')
        g.box(0, 0, h + 0.065, w + 0.009, d + 0.009, 0.017, '262a28')
    g.box(0, 0, 0.403, 1.048, 0.903, 0.095, '272a28')
    g.box(0, 0, 1.207, 0.9, 0.785, 1.533, '343735')
    g.box(0, 0, 1.964, 0.917, 0.801, 0.025, '41433d')
    for k, char in enumerate('王丕建先生'):
        g.extend(
            inscription(
                char,
                0,
                -0.401,
                1.758 - 0.269 * k,
                0.219,
                0.226,
                'e2b754',
                False,
                flat=True,
                curve_resolution=2,
            )
        )
    # The west panel has many short rows of gold lettering. Indicate its
    # rhythm at this scale, without inventing words on the biography panel.
    for k in range(37):
        d = 0.251 if k == 0 else 0.543 - 0.038 * ((13 * k) % 7)
        g.box(-0.451, 0.273 - d * 0.5, 1.867 - 0.037 * k, 0.004, d, 0.007, '8c7853')
    body = Mesh()
    sculpt(body)
    body.v = [(x + u, v + y, z + h + 1.976) for u, y, h in body.v]
    bronze.extend(body)
    g.v = [(u, y, h + z) for u, y, h in g.v]
    m.extend(Frame(x, v, 0).place(g))
