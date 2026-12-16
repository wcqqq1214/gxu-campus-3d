"""Architectural relief for the former Xingjian teaching courts.

Bays, portal widths and stair clearances follow the existing calibrated frames.
Shared cream fins and grey infill are based on the teaching courts.
The court-facing entrance to Teaching Building 16 has its own measured
ratios in sixteen_passage. Secondary wings do not inherit its sign.
"""

import math

from geometry import Mesh
from north_campus_architecture import Frame
from north_stair_court import SOUTH, south_apron
from sixteen_passage import SIXTEEN

IVORY = 'edeada'
CAP = 'dddcd1'
GRAY = '888e90'
SHADOW = '525d62'
SILL = 'bdbdb2'


def teaching_details(b):
    f = Frame(b)
    mesh = Mesh()
    levels = int(b['levels'])
    h = f.form['bodyHeight']
    floor = h / levels
    count = max(4, round(f.w / 5.4))
    pitch = f.w / count
    gap = f.form.get('portalWidth', 0)
    stair = f.form.get('openStair')
    tablet = b['id'] == SIXTEEN
    for v, side in [(f.v0, -1), (f.v1, 1)]:

        def clear(x, width):
            return not (
                stair
                and side < 0
                and abs(x - stair['centerFraction'] * f.w)
                < (width + stair['width']) / 2
            )

        # Actual glazed openings start 1 m above the slab. Recess the grey
        # spandrels behind the white returns, never cover the lower glass.
        for i in range(count):
            x = f.u0 + (i + 0.5) * pitch
            if not clear(x, pitch - 0.38):
                continue
            for j in range(levels):
                if gap and j <= 1 and abs(x) < gap / 2 + pitch * 0.49:
                    continue
                width = pitch * 0.789
                z = floor * j
                f.window(
                    mesh, x, v + side * 0.078, z + 0.30, width, 0.68, GRAY, side > 0
                )
                f.box(
                    mesh,
                    x,
                    v + side * 0.103,
                    z + 0.956,
                    width + 0.095,
                    0.191,
                    0.08,
                    SILL,
                )
                f.window(
                    mesh, x, v + side * 0.089, z + 0.84, width, 0.043, SHADOW, side > 0
                )
                if j:
                    f.window(
                        mesh,
                        x,
                        v + side * 0.082,
                        z - 0.30,
                        width,
                        0.295,
                        '959996',
                        side > 0,
                    )
        for i in range(count + 1):
            x = f.u0 + i * pitch
            width = 0.47 if i not in (0, count) else 0.31
            if i == 0:
                x += 0.38
            elif i == count:
                x -= 0.38
            if not clear(x, width):
                continue
            start = 4.31 if gap and abs(x) < gap / 2 + 0.36 else 0.0
            if tablet and side < 0 and abs(x) < gap / 2 + 0.36:
                start = 7.738
            if b['id'] == SOUTH and side < 0 and -10.068 < x < 9.846:
                start = 10.405
            f.box(
                mesh, x, v + 0.16 * side, (h + start) / 2, width, 0.46, h - start, IVORY
            )
            f.box(
                mesh,
                x,
                v + 0.37 * side,
                (h + start) / 2,
                width * 0.72,
                0.084,
                h - start,
                'f6f1df',
            )
            if not start:
                f.box(
                    mesh, x, v + 0.13 * side, 0.29, width + 0.064, 0.58, 0.58, 'a2a296'
                )
        f.box(mesh, 0, v + side * 0.14, h - 0.19, f.w, 0.55, 0.26, CAP)
        f.box(mesh, 0, v + side * 0.18, h + 0.055, f.w + 0.14, 0.69, 0.115, IVORY)
        for x in (f.u0 + 0.81, f.u1 - 0.81):
            if not clear(x, 0.16):
                continue
            p = f.point(x, v + 0.226 * side, h / 2)
            mesh.cylinder(*p, 0.078, h - 0.27, 'bebeb4', 8)
            for j in range(levels):
                f.box(
                    mesh,
                    x,
                    v + 0.166 * side,
                    j * floor + 1,
                    0.185,
                    0.31,
                    0.085,
                    '858580',
                )
    return mesh


def portal_paving(buildings, ground):
    """Drape the circulation strips on the existing, non-flat courtyard terrain."""
    frames = {
        b['id'].split('/')[-1]: Frame(b)
        for b in buildings
        if b.get('northForm', {}).get('portalWidth')
    }
    mesh = Mesh()
    for south, north in [
        ('teaching-south-middle', 'teaching-north-middle'),
        ('teaching-se', 'teaching-ne'),
        ('lab-east', None),
    ]:
        a = frames[south]
        b = frames[north] if north else a
        centres = [(a, a.v0 - (6.65 if north else 3.5)), (a, a.v0), (a, a.v1)]
        if a.b['id'] == SOUTH:
            south_apron(a, ground, mesh)
            centres = centres[1:]
        if north:
            centres += [(b, b.v0), (b, b.v1)]
        centres.append((b, b.v1 + 3.9))
        spans = (-2.47, -2.2, -1.93, -0.965, 0, 0.965, 1.93, 2.2, 2.47)
        for (f, v), (g, w) in zip(centres, centres[1:]):
            n = max(1, round(math.dist(f.point(0, v, 0), g.point(0, w, 0)) / 0.86))

            def row(t):
                result = []
                for x in spans:
                    p = f.point(x, v, 0)
                    q = g.point(x, w, 0)
                    east, northing = [p[i] + (q[i] - p[i]) * t for i in (0, 1)]
                    result.append((east, northing, ground(east, northing) + 0.062))
                return result

            prev = row(0)
            for i in range(1, n + 1):
                curr = row(i / n)
                for j in range(len(spans) - 1):
                    col = (
                        '808684'
                        if j in (1, 6)
                        else 'b4b09e'
                        if j in (0, 7)
                        else ['c6c5b9', 'c9c8bd', 'ceccc1', 'c3c3b7'][
                            (j * 3 + i + (i * j) % 5) % 4
                        ]
                    )
                    mesh.face((prev[j], prev[j + 1], curr[j + 1], curr[j]), col)
                prev = curr
    return mesh
