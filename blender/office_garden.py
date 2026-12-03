"""西校园校长楼东侧草地，按校内 FPV、2019 街景与 Wayback 对位。"""

import math

from geometry import Mesh
from tree_terrain_changes import tree_surface_heights

TOWER = 'office-garden-water-tower'
PAVILION = 'office-garden-lawn-shelter'
FEATURES = {
    TOWER: {
        'layer': 'buildings',
        'featureId': 'node/13529597862',
        'nameZh': '西区水塔',
    },
    PAVILION: {'layer': 'buildings', 'nameZh': '校长楼东草坪方亭'},
}


def in_lawn(x, y, ring):
    inside = False
    for (ax, ay), (bx, by) in zip(ring, ring[1:] + ring[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            inside = not inside
    return inside


def garden_trees(rows, profile):
    kept = [r for r in rows if not in_lawn(*r[:2], profile['mask'])]
    # Broadleaf near template spans approximately 7 m at nominal height 9 m.
    return kept + [
        [*tree['center'], round(tree['diameter'] * 9 / 7, 1), 0]
        for tree in profile['crowns']
    ]


def water_tower(x, y, z, C):
    m = Mesh()

    def drum(base, top, radius, top_radius, color):
        m.cylinder(
            x,
            y,
            z + (base + top) / 2,
            radius,
            top - base,
            C[color],
            40,
            topr=top_radius,
        )

    drum(-0.5, 0.45, 2.25, 2.25, 'dark')
    drum(0.45, 17.9, 2.07, 1.76, 'stone')
    drum(17.9, 18.25, 1.8, 2.62, 'stone')
    drum(18.25, 18.46, 2.62, 2.62, 'stone')
    drum(18.46, 21.25, 1.65, 1.65, 'stone')
    drum(21.25, 22.02, 1.72, 2.36, 'stone')
    drum(22.02, 22.23, 2.40, 2.40, 'dark')
    drum(22.23, 24.17, 2.30, 2.30, 'stone')
    drum(24.17, 24.40, 2.69, 2.69, 'dark')
    drum(24.40, 25.05, 2.66, 0.30, 'slate')
    for i in range(32):
        a = i * math.tau / 32
        b = (i + 1) * math.tau / 32

        def rail(angle, h):
            return (x + 2.48 * math.cos(angle), y + 2.48 * math.sin(angle), z + h)

        m.line(rail(a, 18.46), rail(a, 19.28), 0.032, C['metal'], 5)
        for h in (18.88, 19.28):
            m.line(rail(a, h), rail(b, h), 0.031, C['metal'], 5)
        if i % 2 == 0:
            m.line(
                (x + 1.78 * math.cos(a), y + 1.78 * math.sin(a), z + 21.25),
                (x + 2.38 * math.cos(a), y + 2.38 * math.sin(a), z + 22.00),
                0.08,
                C['dark'],
                5,
            )
    for h, angle, r in [
        (6.5, 0.88, 2),
        (12.9, 0.88, 1.87),
        (16.9, 0.88, 1.80),
        (20.0, 0.88, 1.65),
    ]:
        m.box(
            x + r * math.cos(angle),
            y + r * math.sin(angle),
            z + h,
            0.08,
            0.36,
            0.85,
            C['dark'],
            angle,
        )
    drum(25.05, 27.10, 0.065, 0.045, 'metal')
    for i in range(3):
        a = i * math.tau / 3
        m.line(
            (x, y, z + 25.75),
            (x + 0.38 * math.cos(a), y + 0.38 * math.sin(a), z + 26.42),
            0.038,
            C['metal'],
            5,
        )
    return m


def pavilion(x, y, floor, low, C):
    m = Mesh()

    def box(u, v, h, w, d, t, color):
        m.box(x + u, y + v, floor + h, w, d, t, C[color])

    def beam(a, b, width, color, depth=None):
        # Rectangular slats keep the visible gaps on the sky line.
        ax, ay, az = a
        bx, by, bz = b
        length = math.hypot(bx - ax, by - ay)
        nx, ny = -(by - ay) / length * width / 2, (bx - ax) / length * width / 2
        ends = [
            (x + ax + nx, y + ay + ny, floor + az),
            (x + ax - nx, y + ay - ny, floor + az),
            (x + bx - nx, y + by - ny, floor + bz),
            (x + bx + nx, y + by + ny, floor + bz),
        ]
        top = [(u, v, z + (depth or 0.085)) for u, v, z in ends]
        m.face(top, C[color])
        m.face(ends[::-1], C[color])
        for i in range(4):
            j = (i + 1) % 4
            m.face([ends[i], ends[j], top[j], top[i]], C[color])

    m.box(x, y, (low + floor) / 2, 8.7, 8.7, floor - low, C['path'])
    for u in (-4.0, 4.0):
        for v in (-4.0, 4.0):
            box(u, v, 1.64, 0.26, 0.26, 3.28, 'dark')
    box(0, 0, 1.62, 5.42, 5.48, 3.24, 'white')
    box(0, 0, 0.095, 5.46, 5.52, 0.19, 'stone')
    for u in (-2.72, 2.72):
        box(u, 0, 2.13, 0.075, 2.25, 0.82, 'dark')
    # Round ochre double door, clipped by the sill as seen from the south.
    radius = 1.30
    cz = 1.08
    ds = math.asin(cz / radius)
    pts = [
        (
            x + radius * math.cos(-ds + i * (math.pi + 2 * ds) / 48),
            y - 2.79,
            floor + cz + radius * math.sin(-ds + i * (math.pi + 2 * ds) / 48),
        )
        for i in range(49)
    ]
    m.face(pts, C['wood'])
    box(0, -2.80, 1.19, 0.024, 0.022, 2.37, 'dark')
    for s in (-1, 1):
        box(0, s * 4, 3.17, 8.35, 0.21, 0.25, 'dark')
        box(s * 4, 0, 3.17, 0.21, 8.35, 0.25, 'dark')
        # Lower hip apron. Shorten the outer slats at the mitred corners.
        for i in range(-23, 24):
            t = i * 0.22
            inner = max(3.74, abs(t) + 0.025)
            for a, b in [
                ((t, s * 5.25, 3.16), (t, s * inner, 3.16 + 0.31 * (5.25 - inner))),
                ((s * 5.25, t, 3.16), (s * inner, t, 3.16 + 0.31 * (5.25 - inner))),
            ]:
                beam(a, b, 0.139, 'paleRoof')
        # Upper gable slopes run the full east-west ridge. The end skirts stop
        # below the gable triangle and leave the through-opening in both views.
        for i in range(-16, 17):
            t = i * 0.22
            beam((t, 0, 5.48), (t, s * 4.34, 3.81), 0.142, 'paleRoof')
        for i in range(-19, 20):
            t = i * 0.22
            end = max(3.12, abs(t) * 0.97)
            beam(
                (s * 4.54, t, 3.77),
                (s * end, t, 3.77 + (4.54 - end) * 0.58),
                0.143,
                'paleRoof',
            )
        beam((s * 3.62, -4.34, 3.81), (s * 3.62, 0, 5.48), 0.17, 'paleRoof', 0.13)
        beam((s * 3.62, 0, 5.48), (s * 3.62, 4.34, 3.81), 0.17, 'paleRoof', 0.13)
    box(0, 0, 5.54, 7.42, 0.19, 0.18, 'paleRoof')
    return m


def garden_meshes(profile, terrain, C):
    x, y = profile['pavilion']
    tx, ty = profile['tower']
    corners = [(x + dx, y + dy) for dx in (-4.35, 4.35) for dy in (-4.35, 4.35)]
    path = [(x - 4.72 - i * 0.74, y) for i in range(26)]
    z = tree_surface_heights([*corners, (tx, ty), *path], terrain)
    floor = max(z[:4]) + 0.12
    m = pavilion(x, y, floor, min(z[:4]) - 0.10, C)
    # Upper and lower bounds of the visible lawn/terrain over each footprint,
    # measured in both editable and published geometry. Allow 5 mm for export.
    supports = profile['pavingSupport']['rows']
    for step, ((px, py), pz, support) in enumerate(
        zip(path, z[5:], supports, strict=True), 1
    ):
        top = max(pz + 0.060, support['maxU'] + 0.005)
        # FPV 00:36: steps 3–6 have two slabs separated by an 8 cm grass seam.
        offsets, width = ((-0.28, 0.28), 0.48) if 3 <= step <= 6 else ((0.0,), 1.04)
        for offset, low_u in zip(offsets, support['minU'], strict=True):
            bottom = min(top - 0.07, low_u - 0.005)
            m.box(
                px,
                py + offset,
                (top + bottom) / 2,
                0.49,
                width,
                top - bottom,
                C['path'],
            )
    return {PAVILION: m, TOWER: water_tower(tx, ty, z[4], C)}
