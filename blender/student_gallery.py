"""Clear ground-floor doors and return galleries below the white ribbons.

Widths follow the curtain-wall bays. Only the exterior is documented in the
group portrait. The shallow gallery and cases behind it suggest the exhibition
space described by GXU's School of Foreign Languages in its 2022 tour.
"""

import math

from entry_hardware import Span
from geometry import Mesh
from student_center import BAND, SETBACK, SLAB, inset, upper_outline

INK = '303737'
TRIM = '575c59'


def leaves(m, light, wall, outer, indices, z, high, counts, opening):
    base = z + high
    top = z + 4.4 - BAND
    transom = base + 2.16
    for k, (a, b, count) in enumerate(zip(indices, indices[1:], counts)):
        frame = Span(m, wall[a], wall[b])
        pitch = frame.width / count
        mid = (base + top) * 0.5
        for h, d in [(top - 0.049, 0.098), (transom, 0.112), (base + 0.059, 0.118)]:
            frame.box(0, 0, h, frame.width, 0.113, d, INK)
        frame.box(0, 0.065, transom - 0.018, frame.width, 0.023, 0.019, TRIM)
        frame.box(0, 0.028, base + 0.004, frame.width, 0.29, 0.013, 'a39e93')
        for j in range(count + 1):
            if j == count and k + 1 < len(counts):
                break
            u = (j - count / 2) * pitch
            frame.box(u, 0, mid, 0.083 if j % 2 else 0.103, 0.153, top - base, INK)
            frame.box(u, 0.078, mid, 0.039, 0.009, top - base, TRIM)
        for j in range(count):
            u = (j + 0.5 - count / 2) * pitch
            if (k, j) not in opening:
                frame.box(u, 0.03, base + 0.168, pitch - 0.073, 0.11, 0.106, '444843')
                continue
            # Paired glass leaves with bronze pulls, kick plates and stiles.
            frame.box(u, 0.037, base + 0.097, pitch - 0.069, 0.082, 0.139, '696963')
            frame.box(u, 0.084, base + 0.169, pitch - 0.092, 0.013, 0.013, 'b9b3a4')
            for side in (-1, 1):
                frame.box(
                    u + side * (pitch / 2 - 0.064),
                    0.025,
                    base + 1.11,
                    0.038,
                    0.093,
                    1.96,
                    TRIM,
                )
            position = u + (1 if j % 2 == 0 else -1) * (pitch / 2 - 0.158)
            frame.pull(position, 0.046, base + 1.115, length=0.906, finish='c2bcab')
            for t in range(5):
                frame.box(
                    u + 0.085 * (t - 2),
                    0.009,
                    base + 1.323,
                    0.053,
                    0.014,
                    0.018,
                    'b8b9ab',
                )
        # Three discs under the canopy on the lake side. The eastern
        # opening is narrower and is lit at the centre of each return.
        lamps = 2 if count == 10 else 1
        if k == len(counts) - 1 and high > 0.6:
            lamps = 0
        for j in range(lamps):
            u = frame.width * ((j + 0.5) / lamps - 0.5)
            if count == 10:
                u = (0.18 if j == 0 else 0.865) * frame.width - frame.width / 2
            p = frame.xyz(u, 0.86, top - 0.041)
            m.cylinder(*p, 0.254, 0.076, 'b6ae9c', 20)
            m.cylinder(*p[:2], p[2] - 0.041, 0.239, 0.025, '787468', 20)
            light.cylinder(*p[:2], p[2] - 0.066, 0.224, 0.04, 'fff2d2', 20)
        cornice = Span(m, outer[a], outer[b])
        for j in range(count):
            u = (j / count - 0.5) * cornice.width
            cornice.box(u, 0.137, top + BAND / 2, 0.012, 0.005, BAND - 0.014, 'bbb9b1')
        cornice.box(0, 0.14, top + 0.018, cornice.width, 0.013, 0.029, 'c6c3bb')
        cornice.box(0, 0.034, top - 0.017, cornice.width, 0.082, 0.039, 'b1b0ab')


def room(m, light, wall, outer, indices, z, high):
    # The floor of the gallery meets every mitre of the glazed wall. Keep
    # the ceiling below the actual underside of the existing balcony.
    back = inset(outer, SETBACK + 4.175)
    base = z + high
    ceiling = z + 4.4 - BAND - 0.102
    for i, (a, b) in enumerate(zip(indices, indices[1:])):
        front = wall[a], wall[b]
        rear = back[a], back[b]
        m.face([(*p, base) for p in (*front, *reversed(rear))], '8d8373')
        m.face([(*p, ceiling) for p in (*rear, *reversed(front))], '625f55')
        m.face(
            [
                (*front[1], base),
                (*front[0], base),
                (*front[0], base - 1.05),
                (*front[1], base - 1.05),
            ],
            '99978e',
        )
        width = math.dist(*rear)
        inside = Span(m, *rear)
        inside.box(
            0,
            -0.08,
            (base + ceiling) / 2,
            width + 0.062,
            0.16,
            ceiling - base,
            '414443',
        )
        for j in range(max(1, round(width / 2.6))):
            n = max(1, round(width / 2.6))
            x = width * ((j + 0.5) / n - 0.5)
            w = width / n - 0.185
            if i == 0 and j == n - 1:
                # Receding door at the far end. No invented lettering.
                inside.box(x, 0.056, base + 1.176, w, 0.11, 2.35, '202e30')
                for t in (-0.482, 0, 0.482):
                    inside.box(
                        x + w * t, 0.15, base + 1.112, 0.057, 0.107, 2.22, '6e6a60'
                    )
            else:
                inside.box(x, 0.157, base + 1.332, w, 0.29, 2.261, '775845')
                inside.box(x, 0.314, base + 1.469, w - 0.168, 0.056, 1.763, 'ad936c')
                inside.box(x, 0.45, base + 0.543, w - 0.054, 0.332, 0.14, '815b42')
                tone = ('77503c', '5a6f78', '78524c')[(i + j) % 3]
                inside.box(x, 0.371, base + 1.523, 0.473, 0.087, 1.289, tone)
                for side in (-1, 1):
                    inside.box(
                        x + side * w * 0.292,
                        0.379,
                        base + 1.46,
                        0.107,
                        0.084,
                        1.559,
                        '8e734d',
                    )
                light.box(
                    *inside.xyz(x, 0.39, base + 2.37),
                    w - 0.19,
                    0.097,
                    0.054,
                    'ffcc83',
                    inside.angle,
                )
            light.box(
                *inside.xyz(x, 2.68, ceiling - 0.025),
                w * 0.76,
                0.129,
                0.042,
                'ffebc4',
                inside.angle,
            )
    for j in (indices[0], indices[-1]):
        end = Span(m, wall[j], back[j])
        end.box(
            0,
            0,
            (base + ceiling) / 2,
            end.width + 0.03,
            0.152,
            ceiling - base,
            '6b5d4d',
        )


def galleries(m, b, outer, wall, z, openings):
    """Follow the real oblique piers, leaving the west stair and café clear."""
    upper = upper_outline(b)
    high = inset(upper, SETBACK)
    for level, ring in enumerate([wall, wall, high, high, high]):
        base = z + 4.4 * level
        clear = 4.4 - (BAND if level == 0 else 1.15 if level == 4 else SLAB)
        for i, (a, c) in enumerate(zip(ring, ring[1:] + ring[:1])):
            if (level < 2 and min(a[0], c[0]) < 256.3) or (not level and i in openings):
                continue
            f = Span(m, a, c)
            # Lower perimeter transom in front of the original uncut pane.
            if level < 2:
                f.box(
                    0, 0.009, base + clear - 0.669, f.width + 0.019, 0.105, 0.079, INK
                )
            f.box(
                0,
                0.047,
                base + (0.257 if level == 0 else 0.124),
                f.width + 0.03,
                0.108,
                0.148,
                '475050',
            )
            # Only the exposed side of each pier is drawn, tucked behind
            # the guard glass. Every third or fourth bay reads as a solid.
            if f.width > 3.35 or min(a[1], c[1]) < 20:
                f.box(
                    -f.width / 2, 0.086, base + clear / 2, 0.302, 0.32, clear, 'c9c9c1'
                )
                f.box(-f.width / 2, 0.253, base + 0.151, 0.318, 0.033, 0.285, '8c908b')
            if max(a[1], c[1]) > 49 or min(a[0], c[0]) < 252:
                continue
            # Operable top lights break the uniform blue band in the
            # lakeside and southeast bays visible from across the water.
            count = max(1, round(f.width / 1.59))
            for j in range(count):
                if (7 * i + 3 * j + level) % 4 != 0:
                    continue
                w = f.width / count
                x = w * (j + 0.5 - count / 2)
                f.box(x, 0.056, base + clear - 1.304, w - 0.063, 0.055, 0.054, INK)
                for side in (-1, 1):
                    f.box(
                        x + side * (w / 2 - 0.079),
                        0.064,
                        base + clear - 0.979,
                        0.042,
                        0.052,
                        0.631,
                        INK,
                    )


def lobby(b, z, outer, wall, south, east):
    m = Mesh()
    light = Mesh()
    gallery = Mesh()
    for indices, high, counts, doors in (
        (south, 0.72, (10, 5, 4), {(0, j) for j in range(6, 10)} | {(1, 0), (1, 1)}),
        (east, 0.36, (3, 3), {(0, 0), (0, 1), (1, 0), (1, 1)}),
    ):
        leaves(m, light, wall, outer, indices, z, high, counts, doors)
        room(gallery, light, wall, outer, indices, z, high)
    galleries(m, b, outer, wall, z, set(south[:-1] + east[:-1]))
    return m, light, gallery
