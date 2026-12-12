"""New East Garden No. 1. Split north facade, two stair entries and the street."""

from generic_buildings import facade_segments
from new_east_neighbours import ensure_materials, shop_layout, shopfront_details

from .garden import beam


def _porch(r, w, u, ochre, *, steps, toe):
    # Relative toe levels follow the two ends of the GLB terrain at the nosing.
    # Ease in the crossfall from the level landing, staying planar on each tread.
    left, right = u - 3.33, u + 3.33
    floor = r.z + 0.52
    x, y = u - 3.18, u + 3.18
    foot = r.z + min(toe) - 0.31
    back = 0
    prev_a = prev_b = floor
    for i in range(steps):
        front = 0.87 + 0.32 * i
        a, b = (floor + (h - 0.52) * i / (steps - 1) for h in toe)
        w.face(
            r.entry,
            [(x, front, a), (y, front, b), (y, back, b), (x, back, a)],
            r.stone,
        )
        if i:
            w.face(
                r.entry,
                [(x, back, a), (y, back, b), (y, back, prev_b), (x, back, prev_a)],
                r.stone,
            )
        for pos, height in ((x, a), (y, b)):
            side = [
                (pos, back, foot),
                (pos, front, foot),
                (pos, front, height),
                (pos, back, height),
            ]
            w.face(r.entry, side if pos == x else side[::-1], r.stone)
        prev_a, prev_b = a, b
        back = front
    w.face(
        r.entry,
        [(x, front, foot), (y, front, foot), (y, front, b), (x, front, a)],
        r.stone,
    )
    w.face(
        r.entry,
        [(y, front, foot), (x, front, foot), (x, 0, foot), (y, 0, foot)],
        r.stone,
    )
    # The two rounded concrete eyebrows cover a split glazed door / open stair.
    shape = [
        (0, 3.06),
        (1.19, 3.06),
        (1.54, 3.14),
        (1.77, 3.36),
        (1.84, 3.61),
        (0, 3.61),
    ]
    for (d, a), (e, b) in zip(shape, shape[1:]):
        w.face(
            r.entry,
            [
                (left, d, r.z + a),
                (right, d, r.z + a),
                (right, e, r.z + b),
                (left, e, r.z + b),
            ],
            r.ivory,
        )
    for x in (left, right):
        w.face(
            r.entry,
            [(x, d, r.z + a) for d, a in (shape if x == left else reversed(shape))],
            r.ivory,
        )
    holes = [
        (left + 0.32, u - 0.16, floor, r.z + 2.87, 'stair'),
        (u + 0.17, right - 0.31, floor, r.z + 2.87, 'door'),
    ]
    r.row(w, left, right, r.z + 0.06, r.z + 3.3, ochre, holes)
    return left, right


def _pair(r, w, x, y, floor, ochre):
    pitch = y - x
    holes = []
    for left, right, kind in (
        (0.045, 0.151, 'light'),
        (0.196, 0.482, 'balcony'),
        (0.518, 0.804, 'balcony'),
        (0.849, 0.955, 'light'),
    ):
        lo = floor + (1.96 if kind == 'light' else 0.27)
        holes.append(
            (
                x + left * pitch,
                x + right * pitch,
                lo,
                floor + (2.67 if kind == 'light' else 3.07),
                kind,
            )
        )
    r.row(w, x, y, floor + 0.21, floor + 3.3, ochre, holes)
    beam(
        w,
        r.rails,
        x + 0.175 * pitch,
        y - 0.175 * pitch,
        floor + 0.02,
        floor + 0.34,
        0,
        0.34,
        r.white,
        back=False,
    )
    if floor > r.z + 15:
        beam(
            w,
            r.rails,
            x + 0.163 * pitch,
            y - 0.163 * pitch,
            floor + 3.11,
            floor + 3.27,
            0,
            0.42,
            r.ivory,
            back=False,
        )


def _north_west(r, ochre):
    w = r.edges[4]
    # West jamb to east jamb. The stair strip interrupts two + three twin bays.
    stair = 17.92
    left, right = _porch(r, w, stair, r.ivory, steps=5, toe=(-0.025, -0.025))
    for x, y, n in ((0, left, 4), (right, w.length, 5)):
        pitch = (y - x) / n
        for i in range(n):
            a = x + i * pitch
            r.row(
                w,
                a,
                a + pitch,
                r.z + 0.06,
                r.z + 2.37,
                ochre,
                [(a + 0.41, a + pitch - 0.41, r.z + 0.72, r.z + 2.22, 'guard')],
            )
            r.row(
                w,
                a,
                a + pitch,
                r.z + 2.37,
                r.z + 3.3,
                ochre,
                [(a + 0.34, a + pitch - 0.34, r.z + 2.48, r.z + 2.92, 'window')],
            )
    for k in range(1, 6):
        floor = r.z + k * 3.3
        w.rect(r.body, 0, w.length, floor, floor + 0.21, 0, r.ivory)
        r.row(
            w,
            stair - 1.51,
            stair + 1.51,
            floor + 0.21,
            floor + 3.3,
            ochre if k < 5 else r.ivory,
            [(stair - 0.87, stair + 0.87, floor + 0.62, floor + 1.99, 'window')],
        )
        for x, y, n in ((0, stair - 1.51, 2), (stair + 1.51, w.length, 3)):
            pitch = (y - x) / n
            for i in range(n):
                a = x + i * pitch
                b = a + pitch
                if k < 3:
                    r.row(
                        w,
                        a,
                        b,
                        floor + 0.21,
                        floor + 3.3,
                        ochre,
                        [
                            (
                                a + 0.27,
                                a + 0.5 * pitch - 0.165,
                                floor + 0.79,
                                floor + 2.85,
                                'guard',
                            ),
                            (
                                a + 0.5 * pitch + 0.165,
                                b - 0.27,
                                floor + 0.79,
                                floor + 2.85,
                                'guard',
                            ),
                        ],
                    )
                else:
                    _pair(r, w, a, b, floor, ochre if k < 5 else r.ivory)
    for x, y, n in ((0, stair - 1.51, 2), (stair + 1.51, w.length, 3)):
        pitch = (y - x) / n
        for i in range(n + 1):
            a = x + i * pitch
            left = max(0.04, a - 0.13)
            right = min(w.length - 0.04, a + 0.13)
            beam(
                w,
                r.body,
                left,
                right,
                r.z + 3.66,
                r.top + 0.74,
                0,
                0.40,
                r.white,
                back=False,
            )
            if i < n:
                u = a + pitch / 2
                beam(
                    w,
                    r.body,
                    u - 0.111,
                    u + 0.111,
                    r.z + 3.66,
                    r.z + 9.87,
                    0,
                    0.39,
                    r.white,
                    back=False,
                )
                if abs(u - stair) > 4:
                    r.pipe(w, u + 0.205, r.z + 3.25, r.top + 1.59, 0.085)
                    r.condenser(w, u - 0.54, r.z + 3.46)
                    r.condenser(w, u - 0.54, r.z + 4.07)
        r.crown(w, x + 0.26, y - 0.26, 2 * n, 1.37, True)
    beam(
        w,
        r.roof,
        stair - 1.49,
        stair + 1.49,
        r.top,
        r.top + 1.89,
        -4.15,
        -0.25,
        r.ivory,
        bottom=False,
    )


def _north_east(r, ochre):
    w = r.edges[6]
    x = w.length - 7.73
    stair = x + 1.46
    left, right = _porch(r, w, w.length - 3.60, r.ivory, steps=8, toe=(-0.40, -0.51))
    w.rect(r.body, right, w.length, r.z + 0.06, r.z + 3.3, 0, r.ivory)
    pitch = left / 6
    for j in range(6):
        a = j * pitch
        r.row(
            w,
            a,
            a + pitch,
            r.z + 0.06,
            r.z + 3.3,
            ochre,
            [(a + 0.47, a + pitch - 0.47, r.z + 0.67, r.z + 2.51, 'window')],
        )
        beam(
            w,
            r.body,
            a + 0.10,
            a + 0.35,
            r.z - 0.45,
            r.z + 3.24,
            0,
            0.36,
            ochre,
            back=False,
            lid=False,
        )
    for k in range(1, 6):
        floor = r.z + k * 3.3
        w.rect(r.body, 0, w.length, floor, floor + 0.21, 0, r.ivory)
        r.row(
            w,
            x,
            x + 2.92,
            floor + 0.21,
            floor + 3.3,
            ochre if k < 5 else r.ivory,
            [(stair - 0.88, stair + 0.88, floor + 0.68, floor + 2.02, 'window')],
        )
        if k < 3:
            r.row(
                w,
                0,
                x,
                floor + 0.21,
                floor + 3.3,
                ochre,
                [(0.23, x - 0.25, floor + 0.25, floor + 3.11, 'gallery')],
            )
            beam(
                w,
                r.rails,
                0.07,
                x - 0.09,
                floor - 0.06,
                floor + 0.19,
                0,
                0.52,
                r.ivory,
                back=False,
            )
            w.rect(r.body, x + 2.92, w.length, floor + 0.21, floor + 3.3, 0, ochre)
        else:
            for i in range(3):
                _pair(
                    r, w, x * i / 3, x * (i + 1) / 3, floor, ochre if k < 5 else r.ivory
                )
            r.row(
                w,
                x + 2.92,
                w.length,
                floor + 0.21,
                floor + 3.3,
                ochre,
                [
                    (x + 3.34, x + 4.04, floor + 1.97, floor + 2.67, 'light'),
                    (x + 4.52, w.length - 0.28, floor + 0.31, floor + 3.05, 'balcony'),
                ],
            )
    beam(
        w, r.rails, 0.06, x - 0.06, r.z + 9.73, r.z + 9.90, 0, 0.76, r.white, back=False
    )
    for u in (x - 0.07, x + 2.98):
        r.pipe(w, u, r.z + 3.66, r.top + 0.73, 0.061)
    r.crown(w, 0.29, x - 0.15, 7, 1.32, True)
    r.crown(w, x + 3.12, w.length - 0.28, 2, 1.32, True)
    beam(
        w,
        r.roof,
        x + 0.04,
        x + 2.88,
        r.top,
        r.top + 1.74,
        -4.16,
        -0.24,
        r.ivory,
        bottom=False,
    )


def _street(r, b, C, ochre):
    w = r.edges[2]
    edge = facade_segments(b)[2]
    start, count, pitch = shop_layout(b, edge)
    # Reuse the exact draped apron and joints. The shop fronts themselves are
    # built into the wall openings, including the additional 2023 street bays.
    source = shopfront_details(b, r.z, C, r.detail, [edge])
    for face, mat in zip(source.f, source.m):
        if mat in (C['eastShopPaving'], C['eastShopPavingJoint']):
            r.shops.face([source.v[j] for j in face], mat)
    mid = w.length / 2
    r.landing(w, mid, 2.76)
    r.row(
        w,
        mid - 1.84,
        mid + 1.84,
        r.z + 0.06,
        r.z + 3.3,
        r.ivory,
        [(mid - 1.38, mid + 1.38, r.z + 0.22, r.z + 2.85, 'door')],
    )
    beam(
        w,
        r.entry,
        mid - 1.81,
        mid + 1.81,
        r.z + 2.94,
        r.z + 3.14,
        0,
        1.32,
        r.white,
        back=False,
    )
    for left, right, n in (
        (0.36, mid - 1.84, 9),
        (mid + 1.84, start, 4),
        (start, start + count * pitch, count),
    ):
        step = (right - left) / n
        for j in range(n):
            x = left + j * step
            y = x + step
            split = y - 1.25
            r.row(
                w,
                x,
                y,
                r.z + 0.06,
                r.z + 3.3,
                r.ivory,
                [
                    (x + 0.16, split - 0.075, r.z + 0.28, r.z + 2.54, 'window'),
                    (split, y - 0.155, r.z + 0.12, r.z + 2.54, 'door'),
                ],
            )
            color = C['eastShopNeutral'] if j % 4 else r.base
            beam(
                w,
                r.shops,
                x + 0.055,
                y - 0.055,
                r.z + 2.63,
                r.z + 3.27,
                0,
                0.17,
                color,
                back=False,
            )
            beam(
                w,
                r.shops,
                x + 0.014,
                y - 0.014,
                r.z + 2.54,
                r.z + 2.62,
                0,
                0.47,
                r.white,
                back=False,
            )
            beam(
                w,
                r.shops,
                x + 0.10,
                y - 0.10,
                r.z - 0.50,
                r.z + 0.12,
                0,
                0.31,
                r.stone,
                back=False,
            )
    for x, y in ((0, 0.36), (start + count * pitch, w.length)):
        w.rect(r.body, x, y, r.z + 0.06, r.z + 3.3, 0, r.ivory)
    # Tall transomed ribbon glazing, with a rail at the west corner and
    # smaller upper openings behind the white end frame.
    pitch = w.length / 19
    for k in range(1, 6):
        floor = r.z + 3.3 * k
        w.rect(r.body, 0, w.length, floor, floor + 0.23, 0, r.white)
        for j in range(19):
            a = j * pitch
            last = j == 18
            half = 1.63 if not last or k < 4 else 1.11
            u = a + pitch / 2
            style = 'enclosed' if last and k in (2, 3) else 'window'
            r.row(
                w,
                a,
                a + pitch,
                floor + 0.23,
                floor + 3.3,
                r.white if last else ochre,
                [(u - half, u + half, floor + 0.55, floor + 2.94, style)],
            )
    for j in range(20):
        u = max(0.23, min(w.length - 0.23, j * pitch))
        t = 0.19 if j in (0, 17, 18, 19) else 0.105
        beam(
            w,
            r.body,
            u - t,
            u + t,
            r.z + 3.31,
            r.top - 0.22,
            0,
            0.18,
            r.white,
            back=False,
            lid=False,
        )
    beam(
        w,
        r.roof,
        0.04,
        w.length - 0.04,
        r.top - 0.22,
        r.top - 0.02,
        0,
        0.52,
        r.ivory,
        back=False,
    )
    u = 0.58 * w.length
    width = 0.54 * w.length
    beam(
        w,
        r.roof,
        u - width / 2,
        u + width / 2,
        r.top,
        r.top + 0.7,
        -3.74,
        -0.49,
        r.shade,
        bottom=False,
    )
    for j in range(26 if r.detail else 13):
        a = u - width / 2 + width * (j + 0.5) / (26 if r.detail else 13)
        beam(
            w,
            r.roof,
            a - 0.062,
            a + 0.062,
            r.top + 0.7,
            r.top + 0.78,
            -3.69,
            -0.53,
            r.deck,
            bottom=False,
        )


def north_and_street(r, b, C):
    ensure_materials(C)
    ochre = C['eastNeighbourOchre']
    r.parapet = ochre
    _north_west(r, ochre)
    _north_east(r, ochre)
    _street(r, b, C, ochre)
    for i in (0, 1, 3, 5, 7):
        w = r.edges[i]
        for k in range(6):
            floor = r.z + k * 3.3
            lo = r.courses(w, 0, w.length, floor, ochre) if k else floor + 0.06
            holes = []
            if i == 3:
                holes = [
                    (
                        1.26,
                        3.16,
                        floor + 0.71,
                        floor + 2.84,
                        'guard' if k < 3 else 'balcony',
                    ),
                    (
                        11.73,
                        14.06,
                        floor + 0.69,
                        floor + 2.84,
                        'enclosed' if k >= 2 else 'guard',
                    ),
                ]
            if i == 7:
                holes = [(3.71, 5.12, floor + 1.42, floor + 2.67, 'light')]
            r.row(w, 0, w.length, lo, floor + 3.3, ochre if k < 5 else r.ivory, holes)
        if i == 3:
            for u in (0.27, 3.47, 11.43, w.length - 0.25):
                beam(
                    w,
                    r.body,
                    u - 0.15,
                    u + 0.15,
                    r.z + 0.13,
                    r.top + 0.75,
                    0,
                    0.115,
                    r.white,
                    back=False,
                )
            r.crown(w, 0.38, w.length - 0.39, 5, 1.32, True)
