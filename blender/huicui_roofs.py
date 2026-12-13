"""Stepped plan from the four local World Imagery tiles, zoom 19.

The footprints and banks are visible from above. Heights and individual
equipment types are estimates. All measurements are local to relation 11970574.
"""

import math

from geometry import Mesh
from huicui_wings import window


def roofs(c, detail, half, front, rear, height):
    m = Mesh()
    trim = c['huicuiTrim']
    for sign in (-1, 1):
        mid = sign * (front + rear) / 2
        depth = front - rear
        m.box(0, mid, 30.415, 2 * half, depth, 0.045, c['huicuiWall'])
        for side in (-1, 1):
            for h, t, w in [(30.73, 0.67, 0.23), (height - 0.055, 0.11, 0.38)]:
                m.box(side * (half - 0.12), mid, h, w, depth, t, trim)
                m.box(
                    0, mid + side * (depth / 2 - 0.12), h, 2 * half - 0.48, w, t, trim
                )
    # Two large pale raised decks and the smaller darker service volumes.
    for x, y, w, d, top in [
        (12, 22, 32, 16.4, 31.27),
        (12, -22, 16, 16, 31.23),
        (35.3, 26, 7.9, 8.4, 32.48),
        (-8.5, 18, 8.8, 8.4, 31.61),
        (-18, 19.4, 4.3, 4.8, 31.38),
        (-8.5, -18, 8.65, 8.4, 31.62),
        (26, -26, 4.5, 8.4, 31.44),
    ]:
        m.box(x, y, (top + 30.41) / 2, w, d, top - 30.41, c['huiLimestone'])
        m.box(x, y, top + 0.04, w + 0.23, d + 0.23, 0.10, trim)
        m.box(
            x,
            y,
            top + 0.099,
            w - 0.52,
            d - 0.52,
            0.04,
            c['huicuiWall'] if w > 10 else c['huiSoffit'],
        )
        if detail and w > 10:
            for i in range(1, round(w / 4)):
                m.box(
                    x - w / 2 + 4 * i,
                    y,
                    top + 0.126,
                    0.025,
                    d - 0.52,
                    0.017,
                    c['huiJoint'],
                )
    for x, y, n, rows in [
        (-31.5, 21, 5, 2),
        (35, 17.6, 3, 2),
        (-28, -23, 7, 2),
        (-28, -28, 5, 1),
        (30, -16, 7, 2),
    ]:
        m.box(x, y, 30.55, n * 1.8 + 0.22, rows * 1.7 + 0.22, 0.25, c['huiJoint'])
        if not detail:
            m.box(x, y, 30.95, n * 1.8, rows * 1.7, 0.63, c['huiSoffit'])
            continue
        for i in range(n):
            for j in range(rows):
                px, py = x + (i - (n - 1) / 2) * 1.8, y + (j - (rows - 1) / 2) * 1.7
                m.box(px, py, 31.01, 1.56, 1.42, 0.72, c['huiAluminium'])
                m.cylinder(px, py, 31.395, 0.555, 0.067, c['huiSash'], 12)
                m.cylinder(px, py, 31.44, 0.15, 0.04, c['huiAluminium'], 8)
    return m


def connectors(c, detail, rear, footprint):
    """Lower west drum, east glazed link and its walk-through north bay."""
    west = Mesh()
    # The two neck points are inset from the rectangular gables.
    curve = sorted((v for v in footprint[:-1] if -41 < v[0] < -30), key=lambda v: v[1])
    outline = [
        (-4.11, -rear),
        (curve[0][0], -rear),
        *curve[1:-1],
        (curve[-1][0], rear),
        (-4.11, rear),
    ]
    for a, b in zip(outline, outline[1:] + outline[:1]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        angle = math.atan2(dy, dx)
        x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        west.face([(*b, -0.6), (*a, -0.6), (*a, 16.5), (*b, 16.5)], c['huiDiningGlass'])
        west.box(x, y, 16.61, length + 0.12, 0.36, 0.42, c['huiLimestone'], angle)
        if abs(y) >= rear:
            continue
        for h in (1.1, 4.3, 8.2, 12.45, 16.34):
            west.box(x, y, h, length + 0.05, 0.27, 0.18, c['huiSash'], angle)
        n = max(1, round(length / 1.55))
        for i in range(n):
            west.box(
                a[0] + dx * i / n,
                a[1] + dy * i / n,
                8.18,
                0.11,
                0.39,
                16.53,
                c['huiAluminium'],
                angle,
            )
    west.face([(x, y, 16.5) for x, y in reversed(outline)], c['huicuiWall'])
    if detail:
        for x in (-28, -20, -12):
            west.box(x, 0, 16.525, 0.045, 2 * rear - 0.35, 0.055, c['huiJoint'])
    east = Mesh()
    # The blue-grey strip and separate outer strip run between the two roofs.
    east.box(29.25, 0, 15.52, 25, 2 * rear, 14.74, c['pink'])
    east.box(26.05, 0, 22.97, 18.6, 2 * rear, 0.20, c['huiDiningGlass'])
    east.box(38.56, 0, 22.98, 6.35, 2 * rear, 0.24, c['huicuiWall'])
    for x in (16.9, 35.43, 41.56):
        east.box(x, 0, 23.19, 0.32, 2 * rear, 0.62, c['huiLimestone'])
    for i in range(1, 8):
        east.box(
            29.25, -rear + i * rear / 4, 23.14, 24.88, 0.11, 0.14, c['huiAluminium']
        )
    # Leave a through passage next to the northeast stairs.
    east.box(29.25, -2.5, 3.77, 25, 2 * rear - 5, 8.76, c['huiDiningGlass'])
    east.box(29.25, rear - 2.5, 7.17, 25, 5, 2.02, c['huicuiTrim'])
    glazing = Mesh()
    # Local positive X turns south when the elevation is rotated to face east.
    for x in (2.5 - (rear - 2.5) / 2, 2.5 + (rear - 2.5) / 2):
        window(glazing, c, detail, x, 41.75, 4.1, rear - 3.1, 7.26, 5, (0.33, 0.66))
    for i in range(3):
        glazing.box(
            5 - rear + i * (rear - 2.5), 41.86, 4, 0.63, 0.49, 8.26, c['huicuiTrim']
        )
    for i in range(1, 10):
        glazing.box(
            5 - rear + i * (2 * rear - 5) / 10,
            41.91,
            4,
            0.104,
            0.18,
            7.79,
            c['huiLimestone'],
        )
    for h in (2.95, 5.33):
        glazing.box(2.5, 41.91, h, 2 * rear - 5, 0.16, 0.114, c['huiLimestone'])
    for i in range(15):
        x = -rear + 0.76 + i * (2 * rear - 2.2) / 15
        glazing.box(x, 42.08, 15.61, 0.32, 0.84, 14.61, c['huiAluminium'])
        if detail:
            glazing.box(x, 42.52, 15.61, 0.34, 0.08, 14.61, c['huiEtch'])
    glazing.rotate_z(0, 0, -math.pi / 2)
    east.extend(glazing)
    return west, east
