"""East 22/23. Five visible tiers around the west gate and open court."""

import math

from .garden import beam


def _oculus(r, w):
    # Four corners of the slab and a circular hole through its soffit, not a decal.
    n = 24 if r.detail else 12
    mid = w.length / 2
    low = r.top - 0.48
    high = low + 0.20
    ring = []
    for i in range(n):
        angle = 2 * math.pi * i / n
        c, s = math.cos(angle), math.sin(angle)
        t = 1 / max(abs(c), abs(s))
        ring.append(
            (
                (mid + 0.61 * c, 1.46 + 0.61 * s),
                (mid + 2.11 * t * c, 1.46 + 1.46 * t * s),
            )
        )
    for i, (a, b) in enumerate(ring):
        p, q = ring[i - 1]
        w.face(r.entry, [(*a, high), (*b, high), (*q, high), (*p, high)], r.white)
        w.face(r.entry, [(*p, low), (*q, low), (*b, low), (*a, low)], r.ivory)
        w.face(r.entry, [(*a, low), (*a, high), (*p, high), (*p, low)], r.ivory)
        if max(q[1], b[1]) > 0.001:
            w.face(r.entry, [(*q, high), (*b, high), (*b, low), (*q, low)], r.white)


def _lattice(r, w, x, y, a, b):
    w.reveal(r.entry, x, y, a, b, -0.34, r.white)
    w.rect(r.entry, x, y, a, b, -0.34, r.shade)
    for i in range(1, round((y - x) / 0.36)):
        mid = x + i * (y - x) / round((y - x) / 0.36)
        beam(
            w,
            r.entry,
            mid - 0.04,
            mid + 0.04,
            a,
            b,
            -0.123,
            -0.015,
            r.ivory,
            ends=True,
            lid=False,
            bottom=False,
        )
    n = 6 if r.detail else 4
    for i in range(1, n):
        z = a + i * (b - a) / n
        beam(
            w,
            r.entry,
            x,
            y,
            z - 0.04,
            z + 0.04,
            -0.204,
            -0.102,
            r.ivory,
            ends=False,
            back=False,
        )


def _portal(r, step):
    w, inner = r.edges[5], r.edges[21]
    # The two rings have opposite traversal at the gate. Cut both walls to
    # the same passage and span the gap with the actual jambs and soffit.
    z = r.z + 0.06
    lintel = r.z + step - 0.46
    left, right = 0.42, w.length - 0.42
    mid = inner.local(w.point(w.length / 2, 0, z))[0]
    x, y = mid - (right - left) / 2, mid + (right - left) / 2
    for wall, a, b in ((w, left, right), (inner, x, y)):
        wall.rect(r.entry, a, b, lintel, r.z + step, 0, r.red)
        for l, h in ((0, a), (b, wall.length)):
            if wall is inner:
                r.row(
                    wall,
                    l,
                    h,
                    z,
                    r.z + step,
                    r.pink,
                    [(l + 0.95, h - 0.95, z + 0.80, z + 2.93, 'guard')],
                )
            else:
                wall.rect(r.entry, l, h, z, r.z + step, 0, r.pink)
    front = [
        w.point(u, 0, h)
        for u, h in ((left, z), (right, z), (right, lintel), (left, lintel))
    ]
    rear = [inner.point(u, 0, h) for u, h in ((y, z), (x, z), (x, lintel), (y, lintel))]
    for i in range(4):
        j = (i + 1) % 4
        r.entry.face(
            [front[i], rear[i], rear[j], front[j]], r.stone if i == 0 else r.ivory
        )
    for a in (left + 0.07, right - 0.25):
        beam(
            w,
            r.entry,
            a,
            a + 0.18,
            z,
            lintel,
            -3.93,
            -3.54,
            r.pink,
            lid=False,
            bottom=False,
        )
    for a in (0.035, w.length - 0.425):
        beam(
            w,
            r.entry,
            a,
            a + 0.39,
            r.z - 0.45,
            r.top - 0.44,
            0,
            0.32,
            r.pink,
            back=False,
        )
    for k in range(1, 5):
        a = r.z + k * step
        b = a + step
        l, h = 0.47, w.length - 0.47
        w.rect(r.entry, 0, w.length, a, a + 0.29, 0, r.ivory)
        w.rect(r.entry, 0, l, a + 0.29, b, 0, r.ivory)
        w.rect(r.entry, h, w.length, a + 0.29, b, 0, r.ivory)
        end = b - (0.64 if k == 4 else 0.17)
        w.rect(r.entry, l, h, end, b, 0, r.ivory)
        if k == 4:
            _lattice(r, w, l, h, a + 0.29, end)
        else:
            _lattice(r, w, l, l + 1.14, a + 0.29, end)
            _lattice(r, w, h - 1.14, h, a + 0.29, end)
            w.rect(r.entry, l + 1.14, h - 1.14, a + 0.29, end, 0, r.pink)
    _oculus(r, w)
    r.crown(w, 0.13, w.length - 0.13, 3, 1.23)


def _west(r, step):
    _portal(r, step)
    # North gable terminates in horizontal vents which wrap the stair corner.
    for i in (9, 8):
        w = r.edges[i]
        left = w.length if i == 8 else 1.61
        for k in range(5):
            floor = r.z + k * step
            mat = r.ivory if k == 4 else r.pink if k else r.red
            lo = r.courses(w, 0, w.length, floor, mat) if k else floor + 0.06
            for j in range(3):
                a = floor + j * step / 3
                bottom = max(lo, a)
                r.row(
                    w,
                    0,
                    left,
                    bottom,
                    a + step / 3,
                    r.ivory,
                    [(0.26, left - 0.26, bottom + 0.085, a + step / 3 - 0.126, 'vent')],
                )
            if i == 9:
                holes = [] if k else [(3.09, 6.86, floor + 0.18, floor + 2.54, 'door')]
                r.row(w, left, w.length, lo, floor + step, mat, holes)
                if not k:
                    beam(
                        w,
                        r.entry,
                        2.88,
                        7.07,
                        floor + 2.58,
                        floor + 2.76,
                        0,
                        0.87,
                        r.base,
                        back=False,
                    )
        if i == 9:
            r.pipe(w, 5.93, r.z + step + 0.13, r.top + 0.72)
            r.crown(w, 1.67, w.length - 0.29, 5, 1.28)
    for i in (3, 7):
        w = r.edges[i]
        for k in range(5):
            floor = r.z + k * step
            lo = r.courses(w, 0, w.length, floor, r.pink) if k else floor + 0.06
            x = 1.25 if i == 3 else w.length - 4.94
            y = x + 3.69
            u = y + 0.83 if i == 3 else x - 0.83
            holes = [
                (u - 0.39, u + 0.39, floor + 1.63, floor + 2.48, 'light'),
                (
                    x,
                    y,
                    lo + 0.12,
                    floor + step - 0.30,
                    'slot' if k > 1 else 'enclosed' if k else 'guard',
                ),
            ]
            r.row(
                w,
                0,
                w.length,
                lo,
                floor + step,
                r.ivory if k == 4 else r.pink,
                sorted(holes),
            )
        r.crown(w, 0.33, w.length - 0.33, 4, 1.23)
    # The blank south end faces the narrow lane. Its north return is a gallery.
    w = r.edges[1]
    for k in range(5):
        floor = r.z + k * step
        mat = r.ivory if k == 4 else r.pink if k else r.red
        lo = r.courses(w, 0, w.length, floor, mat) if k else floor + 0.06
        w.rect(r.body, 0, w.length, lo, floor + step, 0, mat)
    w = r.edges[2]
    for k in range(5):
        floor = r.z + k * step
        lo = r.courses(w, 0, w.length, floor, r.pink) if k else floor + 0.06
        holes = [
            (0.98, 2.51, floor + 0.91, floor + 2.92, 'guard'),
            (
                3.32,
                w.length - 0.27,
                lo + 0.04,
                floor + step - 0.25,
                'gallery' if k else 'guard',
            ),
        ]
        r.row(w, 0, w.length, lo, floor + step, r.pink, holes)
    beam(
        w,
        r.roof,
        0.09,
        w.length - 0.25,
        r.top - 0.14,
        r.top,
        0,
        0.72,
        r.ivory,
        back=False,
    )


def _paired(r, w, count, step, slot=None, door=False):
    pitch = w.length / count
    for k in range(5):
        floor = r.z + k * step
        mat = r.ivory if k == 4 else r.pink
        lo = r.courses(w, 0, w.length, floor, mat) if k else floor + 0.06
        holes = []
        for j in range(count):
            mid = (j + 0.5) * pitch
            if j == slot:
                holes.append(
                    (
                        mid - 1.28,
                        mid + 1.28,
                        lo + 0.04,
                        floor + step - 0.39,
                        'landing' if k else 'door',
                    )
                )
                continue
            if door and k == 0 and j in (count // 2 - 1, count // 2):
                if j == count // 2:
                    u = w.length / 2
                    holes.append(
                        (u - 1.34, u + 1.34, floor + 0.22, floor + 2.85, 'door')
                    )
                    r.landing(w, u, 2.68)
                    beam(
                        w,
                        r.entry,
                        u - 2.02,
                        u + 2.02,
                        floor + 2.94,
                        floor + 3.19,
                        0,
                        1.32,
                        r.white,
                        back=False,
                    )
                continue
            side = 1 if (j + (slot is not None and j > slot)) % 2 else -1
            for off, half, low, kind in (
                (-0.166, 0.218, 0.24, 'guard' if k < 1 else 'window'),
                (0.292, 0.077, 0.42, 'light'),
            ):
                u = mid + side * off * pitch
                holes.append(
                    (
                        u - half * pitch,
                        u + half * pitch,
                        floor + step * low,
                        floor + step * (0.746 if kind == 'light' else 0.803),
                        kind,
                    )
                )
                if kind != 'light':
                    beam(
                        w,
                        r.windows,
                        u - half * pitch - 0.085,
                        u + half * pitch + 0.085,
                        floor + step * low - 0.14,
                        floor + step * low,
                        0,
                        0.16,
                        r.ivory,
                        back=False,
                    )
        r.row(w, 0, w.length, lo, floor + step, mat, sorted(holes))
    if slot is not None:
        u = (slot + 0.5) * pitch
        beam(
            w,
            r.roof,
            u - 1.64,
            u + 1.64,
            r.top,
            r.top + 1.43,
            -4.8,
            -0.23,
            r.ivory,
            bottom=False,
        )
    for j in range(2, count, 4):
        r.pipe(w, j * pitch, r.z + 0.15, r.top + 0.73)


def courtyard(r):
    # The west photograph resolves ground + glazed tier + three open tiers.
    # Keep the mapped roof datum even though the catalogue assumes six floors.
    step = r.h / 5
    _west(r, step)
    for i, count, slot in ((0, 11, 5), (14, 8, None), (10, 16, None), (11, 8, None)):
        _paired(r, r.edges[i], count, step, slot, door=i == 10)
    for i in (4, 6, 12, 13, 15, 17):
        w = r.edges[i]
        for k in range(5):
            floor = r.z + k * step
            lo = r.courses(w, 0, w.length, floor, r.pink) if k else floor + 0.06
            holes = []
            if i == 12:
                holes = [
                    (0.54, w.length - 0.58, lo + 0.19, floor + step - 0.39, 'gallery')
                ]
            r.row(
                w, 0, w.length, lo, floor + step, r.ivory if k == 4 else r.pink, holes
            )
    for i in (16, 18, 19, 20, 21):
        w = r.edges[i]
        count = round(w.length / 5.8)
        pitch = w.length / count
        for k in range(int(i == 21), 5):
            floor = r.z + k * step
            holes = []
            for j in range(count):
                a = j * pitch
                x = a + (0.52 if not j else 0.14)
                y = a + pitch - (0.52 if j == count - 1 else 0.14)
                holes.append(
                    (
                        x,
                        y,
                        floor + (0.28 if k else 0.09),
                        floor + step - 0.26,
                        'gallery' if k else 'landing',
                    )
                )
            r.row(
                w,
                0,
                w.length,
                floor + (0.06 if not k else 0),
                floor + step,
                r.pink,
                holes,
            )
    for i in (16, 18, 20):
        w = r.edges[i]
        beam(
            w,
            r.roof,
            0.58,
            w.length - 0.58,
            r.top,
            r.top + 0.22,
            -1.86,
            -0.34,
            r.stone,
            bottom=False,
        )
