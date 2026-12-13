"""Resources college, looking north from the south service road.

Street stations ending 39171199B through 39301519B show the continuous
podium and the split above the ribbon. Bay counts and depths are estimates.
"""

import math

from college_refinements import MaterialsWall
from geometry import Mesh

SOUTH_EDGES = {0, 1, 2, 3, 11}


def window_grid(w, count, podium, balcony, detail):
    """Grey piers stand proud of the lintels and the inset glazing."""
    lo, hi, rows = (4.88, 17.23, 3) if podium else (22.185, 47.1, 6)
    pitch = (w.length - 1.8) / count
    step = (hi - lo) / rows
    mid = (lo + hi) / 2
    for s in (0.45, w.length - 0.45):
        w.box(s, 0.31, mid, 0.9, 0.82, hi - lo, 'gateStone')
    for j in range(1, count):
        s = 0.9 + pitch * j
        w.box(s, 0.20, mid, 0.78, 0.60, hi - lo, 'metal')
        if detail and j % 3 == 0:
            w.box(s, 0.52, mid, 0.068, 0.09, hi - lo, 'stoneCool')
    end = w.length - 0.9 - balcony * pitch
    for row in range(rows):
        base = lo + row * step
        w.box((end + 0.9) / 2, 0.16, base + 0.33, end - 0.9, 0.54, 0.66, 'metal')
        for j in range(count):
            left = 0.9 + j * pitch + (0.39 if j else 0)
            right = 0.9 + (j + 1) * pitch - (0.39 if j + 1 < count else 0)
            s, width = (left + right) / 2, right - left
            if balcony and j == count - 1:
                w.face(s, 0.06, base + step / 2, width, step, 'dark')
                w.box(s, 0.42, base + 0.20, width, 1.04, 0.4, 'stoneCool')
                w.box(s, 0.82, base + 0.73, width, 0.12, 0.66, 'gateTrim')
                w.box(s, 0.82, base + 1.18, width, 0.08, 0.25, 'shadeGlass')
                w.box(s, 0.82, base + 1.34, width, 0.09, 0.07, 'huicuiFrame')
                continue
            tall = podium and j in (2, 3, 4, 5, 19, 20)
            bottom, top = base + 0.66, base + step
            w.face(
                s,
                0.09,
                (bottom + top) / 2,
                width,
                top - bottom,
                'glass' if not tall else 'residenceGlass',
            )
            if tall and detail:
                # Narrow vent leaf beside the large stairwell lights.
                for i in range(1, 4):
                    w.face(
                        s + width / 3, 0.21, bottom + i * 0.67, width / 3, 0.06, 'dark'
                    )
            if not tall:
                w.face(s, 0.22, top - 0.26, width, 0.52, 'huicuiFrame')
                if detail:
                    for n in range(3):
                        w.face(
                            s, 0.265, top - 0.1 - n * 0.15, width, 0.052, 'courtMetal'
                        )
                top -= 0.52
            if detail:
                for dx in (-1 / 6, 1 / 6):
                    w.face(
                        s + dx * width,
                        0.16,
                        (bottom + top) / 2,
                        0.075,
                        top - bottom,
                        'dark',
                    )
                w.face(s, 0.19, top - 0.64, width, 0.085, 'dark')
                w.face(s, 0.19, bottom + 0.69, width, 0.075, 'dark')
                if podium:
                    w.box(s, 0.36, bottom + 0.76, width, 0.065, 0.065, 'courtMetal')
                    for n in range(1, 13):
                        w.face(
                            left + width * n / 13,
                            0.36,
                            bottom + 0.37,
                            0.032,
                            0.74,
                            'huicuiFrame',
                        )


def entrance(w, s, width, west, detail):
    landing = 1.72
    # At 4.1 m out the terrain rises more under the west flight.
    rise = 0.14 if west else 0.15
    w.box(s, 0.72, 0.83, width, 1.64, 1.78, 'stoneCool')
    w.face(s, 0.095, 3.02, width, 2.6, 'shadeGlass')
    for i in range(-2, 3):
        w.box(s + i * width / 5, 0.13, 3.02, 0.075, 0.17, 2.6, 'dark')
    w.box(s, 0.15, 3.95, width, 0.17, 0.085, 'dark')
    for side in (-1, 1):
        x = s + side * (width / 2 - 0.12)
        w.box(x, 0.53, 3.02, 0.24, 1.21, 2.6, 'gateStone')
        if detail:
            w.box(s + side * 0.12, 0.17, 2.76, 0.04, 0.17, 0.58, 'stoneCool')
        rail = w.colors['courtMetal']
        for h in (0.47, 0.93) if detail else (0.93,):
            w.mesh.line(
                w.point(x, 1.54, landing + h),
                w.point(x, 4.1, landing + h - 8 * rise),
                0.038,
                rail,
            )
        for i in (0, 4, 8):
            w.box(x, 1.54 + i * 0.32, 2.17 - i * rise, 0.055, 0.055, 1.0, 'courtMetal')
    overhang = 2.05 if west else 1.24
    w.box(
        s,
        overhang / 2,
        4.3,
        width + 0.36,
        overhang,
        0.20,
        'stoneCool' if west else 'gateStone',
    )
    for i in range(1, 9):
        h = landing - i * rise
        w.box(s, 1.38 + i * 0.32, h / 2, width, 0.32, h, 'stone')


def podium(w, detail):
    span = w.length
    pitch = (span - 1.8) / 24
    for j in range(24):
        s = 0.9 + (j + 0.5) * pitch
        if j in (7, 20):
            entrance(w, s, pitch, j == 20, detail)
            continue
        width = pitch + (0.9 if j in (0, 23) else 0)
        center = s + (0.45 if j == 23 else -0.45 if j == 0 else 0)
        w.box(center, 0.12, 2.16, width, 0.44, 4.32, 'huicuiFrame')
        w.face(s, 0.37, 2.93, pitch - 0.72, 2.50, 'dark' if j == 3 else 'shadeGlass')
        if detail:
            for i in (-1, 0, 1):
                w.face(s + i * (pitch - 0.72) / 4, 0.42, 2.93, 0.075, 2.5, 'dark')
            w.face(s, 0.45, 3.65, pitch - 0.72, 0.08, 'dark')
            for i in range(1, 5):
                w.face(center, 0.36, i * 0.36, width, 0.024, 'gateJoint')
            if j == 3:
                for i in range(15):
                    w.face(s, 0.46, 1.8 + i * 0.15, pitch - 0.72, 0.054, 'huicuiFrame')
    for lo, hi in ((4.32, 4.88), (17.23, 17.87), (21.46, 22.185)):
        w.box(span / 2, 0.36, (lo + hi) / 2, span, 1.0, hi - lo, 'gateStone')
    window_grid(w, 24, True, False, detail)
    w.face(span / 2, 0.12, 19.665, span, 3.59, 'shadeGlass')
    for j in range(25):
        s = 0.13 + (span - 0.26) * j / 24
        w.box(s, 0.22, 19.665, 0.26, 0.55, 3.59, 'metal')
        if detail and j < 24:
            for k in (1, 2):
                w.face(s + k * (span - 0.26) / 72, 0.19, 19.665, 0.072, 3.59, 'dark')
    if detail:
        w.face(span / 2, 0.24, 20.55, span, 0.09, 'dark')
        for j in (6, 8, 12, 16, 19, 21):
            x = 0.9 + pitch * j
            w.box(x, 0.61, 10.95, 0.085, 0.085, 12.56, 'stoneCool')
            bottom = 0.78 if 8 <= j <= 19 else 0.0
            w.box(x, 0.46, (4.5 + bottom) / 2, 0.085, 0.085, 4.5 - bottom, 'stoneCool')
        w.box(0.9 + 13.5 * pitch, 0.46, 0.78, 11 * pitch, 0.085, 0.085, 'stoneCool')


def corner(w, east):
    """Close the outside quadrant between perpendicular projected fascias."""
    for bottom, top, depth, reach, finish in (
        (0, 4.32, 0.34, 0.36, 'huicuiFrame'),
        (4.32, 17.87, 0.72, 0.42 if east else 0.69, 'gateStone'),
        (17.87, 21.46, 0.38, 0.38, 'huicuiFrame'),
        (21.46, 48.30, 0.72, 0.42 if east else 0.69, 'gateStone'),
    ):
        s = -reach / 2 if east else w.length + reach / 2
        w.box(s, depth / 2, (top + bottom) / 2, reach, depth, top - bottom, finish)
    for h, height, reach in (
        (17.87, 0.98, 0.55) if east else (17.48, 0.78, 0.76),
        (21.86, 0.65, 0.88),
        (47.86, 0.93, 0.81),
    ):
        s = -reach / 2 if east else w.length + reach / 2
        w.box(s, 0.41, h, reach, 0.88, height, 'gateStone')


def south_front(b, z, colors, detail):
    mesh = Mesh()
    walls = {
        f['edge']: MaterialsWall(mesh, f, z, colors)
        for f in b['form']['facades']
        if f['ring'] == 0 and f['edge'] in SOUTH_EDGES
    }
    a, end = walls[11].a, walls[3].point(walls[3].length, 0, 0)[:2]
    span = math.dist(a, end)
    normal = ((a[1] - end[1]) / span, (end[0] - a[0]) / span)
    front = MaterialsWall(mesh, dict(start=a, end=end, normal=normal), z, colors)
    # The mapped notch starts at the sixth storey. Bridge only the outside
    # recess, leaving the separate court behind its back wall unobstructed.
    back = walls[1]
    back.box(back.length / 2, 4.32, 11.06, back.length + 0.12, 8.80, 22.12, 'stoneCool')
    back.box(back.length / 2, 8.63, 22.62, back.length, 0.08, 1.0, 'residenceGlass')
    back.box(back.length / 2, 8.63, 23.15, back.length, 0.10, 0.06, 'huicuiFrame')
    if detail:
        for i in range(1, 6):
            back.box(i * back.length / 6, 8.63, 22.62, 0.05, 0.10, 1.0, 'huicuiFrame')
    podium(front, detail)
    for edge, count in ((11, 17), (3, 6)):
        w = walls[edge]
        corner(w, edge == 11)
        window_grid(w, count, False, edge == 11, detail)
        w.box(w.length / 2, 0.35, 47.7, w.length, 0.98, 1.2, 'gateStone')
    for edge in (0, 2):
        w = walls[edge]
        w.box(w.length / 2, 0.08, 35.24, w.length, 0.24, 26.12, 'gateStone')
        if detail:
            for i in range(1, 18):
                w.face(
                    w.length / 2, 0.22, 22.18 + i * 1.45, w.length, 0.029, 'gateJoint'
                )
            for i in range(1, 6):
                w.face(i * w.length / 6, 0.23, 35.24, 0.025, 26.12, 'gateJoint')
    back.face(back.length / 2, 0.08, 35.15, back.length, 26.0, 'shadeGlass')
    for i in range(6):
        back.box(
            back.length / 2, 0.17, 22.7 + i * 4.32, back.length, 0.45, 1.04, 'metal'
        )
    for i in range(1, 6):
        back.face(back.length * i / 6, 0.15, 35.15, 0.095, 26.0, 'dark')
    return mesh
