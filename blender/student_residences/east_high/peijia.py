"""Stepped red residence and the two unequal wings across the bicycle lane."""

from .garden import beam


def _return(r, w, left, right, levels, paint, count, door=False, pairs=False):
    step = r.h / levels
    pitch = (right - left) / max(1, count)
    for k in range(levels):
        floor = r.z + k * step
        mat = r.ivory if k == levels - 1 else paint
        lo = r.courses(w, left, right, floor, mat) if k else r.z + 0.06
        holes = []
        for i in range(count):
            mid = left + (i + 0.5) * pitch
            if door and not k and i == count // 2:
                holes.append(
                    (mid - 1.17, mid + 1.17, floor + 0.22, floor + 2.82, 'door')
                )
                r.landing(w, mid, 2.34)
                beam(
                    w,
                    r.entry,
                    mid - 1.85,
                    mid + 1.85,
                    floor + 2.89,
                    floor + 3.10,
                    0,
                    1.26,
                    r.ivory,
                    back=False,
                )
                continue
            half = min(1.15, pitch * 0.32)
            holes.append(
                (
                    mid - half,
                    mid + half,
                    floor + step * 0.235,
                    floor + step * 0.77,
                    'guard' if k == 0 else 'window',
                )
            )
            if pairs and i % 2 == 0 and i + 1 < count and k:
                for height in (0.26, 0.44):
                    r.condenser(w, mid + pitch * 0.5, floor + step * height)
        r.row(w, left, right, lo, floor + step, mat, holes)


def _balconies(r, w, number, bays):
    # Three sets of balcony / twin ventilators / balcony, between white fins.
    # The offset stair return is on the western edge of the north elevation.
    end = w.length - 0.19
    start = w.length / 7 if number == 5 else 0.19
    pitch = (end - start) / bays
    step = r.h / 7
    door = number in (5, 15)
    n = 7 if door else max(4, bays - 2)
    door_index = n // 2 if number == 5 else 0
    ground = []
    for j in range(n):
        mid = w.length * (j + 0.5) / n
        if door and j == door_index:
            ground.append((mid - 1.43, mid + 1.43, r.z + 0.22, r.z + 2.91, 'door'))
            r.landing(w, mid, 2.86)
        else:
            width = 0.40 * w.length / n
            ground.append((mid - width, mid + width, r.z + 0.69, r.z + 2.75, 'guard'))
    w.rect(r.body, 0, w.length, r.z + 0.06, r.z + 0.22, 0, r.base)
    r.row(w, 0, w.length, r.z + 0.22, r.z + step, r.red, ground)
    for k in range(1, 7):
        floor = r.z + k * step
        mat = r.ivory if k == 6 else r.red
        lo = r.courses(w, 0, w.length, floor, mat)
        if number == 5:
            sill = floor + 0.76
            w.rect(r.body, 0, start, lo, sill, 0, mat)
            r.row(
                w,
                0,
                start,
                sill,
                floor + step,
                r.ivory if k >= 5 else mat,
                [(start * 0.26, start * 0.73, sill, floor + 2.47, 'window')],
            )
        else:
            w.rect(r.body, 0, start, lo, floor + step, 0, mat)
        for j in range(bays):
            x = start + j * pitch
            y = x + pitch
            if j % 3 == 1:
                holes = []
                for delta in (0.24, 0.76):
                    u = x + pitch * delta
                    holes.append(
                        (u - 0.34, u + 0.34, floor + 1.57, floor + 2.70, 'light')
                    )
                    r.condenser(w, u, floor + 1.24)
                r.row(w, x, y, lo, floor + step, mat, holes)
            else:
                r.row(
                    w,
                    x,
                    y,
                    lo,
                    floor + step,
                    r.white,
                    [(x + 0.121, y - 0.121, lo, floor + step - 0.27, 'balcony')],
                )
                beam(
                    w,
                    r.rails,
                    x + 0.025,
                    y - 0.025,
                    floor - 0.06,
                    floor + 0.28,
                    0,
                    0.32,
                    r.white,
                    back=False,
                )
                if k == 6:
                    beam(
                        w,
                        r.rails,
                        x + 0.04,
                        y - 0.04,
                        floor + step - 0.24,
                        floor + step - 0.07,
                        0,
                        0.48,
                        r.ivory,
                        back=False,
                    )
        w.rect(r.body, end, w.length, lo, floor + step, 0, mat)
    # Front and rear rails are tied by thin overhead slats visible against the sky.
    span = 6 if bays == 9 else 4
    r.crown(w, start, end, span, 2.382, True)
    beam(w, r.roof, start, end, r.top + 2.952, r.top + 3.182, -2.13, -1.92, r.white)
    for i in range(span + 1):
        u = start + 0.123 + (end - start - 0.246) * i / span
        beam(
            w,
            r.roof,
            u - 0.105,
            u + 0.105,
            r.top,
            r.top + 2.952,
            -2.115,
            -1.935,
            r.white,
            bottom=False,
            lid=False,
        )
        if r.detail and i < span:
            for j in (1, 2, 3):
                mid = u + (end - start - 0.246) * j / (4 * span)
                beam(
                    w,
                    r.roof,
                    mid - 0.053,
                    mid + 0.053,
                    r.top + 3.018,
                    r.top + 3.158,
                    -1.92,
                    -0.235,
                    r.ivory,
                    back=False,
                    front=False,
                )
        beam(
            w,
            r.roof,
            u - 0.094,
            u + 0.094,
            r.top + 2.98,
            r.top + 3.16,
            -1.92,
            -0.235,
            r.white,
            back=False,
            front=False,
        )


def east19(r):
    # The six long elevations are staggered, not a single continuous frontage.
    fronts = {1: 6, 3: 9, 5: 9, 7: 6, 11: 9, 15: 9}
    returns = {0: 2, 2: 2, 4: 1, 6: 3, 8: 1, 9: 0, 10: 1, 12: 1, 13: 0, 14: 0}
    for i, w in enumerate(r.edges):
        if i in fronts:
            _balconies(r, w, i, fronts[i])
        else:
            _return(r, w, 0, w.length, 7, r.pink if i == 6 else r.red, returns[i])
            if w.length > 7:
                r.pipe(w, 0.46, r.z + 0.12, r.top + 0.68)
    # Small raised landings at the inner elbows of the three flat decks.
    for i in (3, 5):
        w = r.edges[i]
        beam(
            w,
            r.roof,
            0.45,
            3.84,
            r.top,
            r.top + 0.86,
            -6.8,
            -2.56,
            r.ivory,
            bottom=False,
        )
        beam(
            w,
            r.roof,
            0.34,
            3.95,
            r.top + 0.86,
            r.top + 1.01,
            -6.91,
            -2.45,
            r.deck,
            bottom=False,
        )


def _lane(r, w, x, y, east):
    # The east end has a single pale storey over five red rows. At the
    # opposite end the top two rows are white and the lights change order.
    levels = 6 if east else 7
    step = r.h / levels
    pitch = (y - x) / 5
    for k in range(levels):
        floor = r.z + k * step
        mat = r.ivory if k >= 5 else r.red
        lo = r.courses(w, x, y, floor, mat) if k else r.z + 0.06
        holes = []
        for j in range(5):
            a = x + j * pitch
            if east:
                layout = ((0.155, False), (0.39, True), (0.61, True), (0.845, False))
            else:
                layout = ((0.105, True), (0.301, False), (0.699, False), (0.895, True))
            for frac, small in layout:
                u = a + frac * pitch
                if not k and (u < w.length / 2 + 1.58 and u > w.length / 2 - 1.58):
                    continue
                half = 0.326 if small else 0.805
                head = floor + step * 0.78
                holes.append(
                    (
                        u - half,
                        u + half,
                        head - step * (0.27 if small else 0.53),
                        head,
                        'light' if small else 'guard' if k < 2 else 'window',
                    )
                )
                if small and east and k:
                    r.condenser(w, u, head - step * 0.27 - 0.32)
            if not east and k:
                for h in (0.33, 0.52):
                    r.condenser(w, a + 0.5 * pitch, floor + step * h)
        r.row(w, x, y, lo, floor + step, mat, holes)
    for i in range(5):
        for f in (0.314, 0.686) if east else (0.425,):
            r.pipe(w, x + pitch * (i + f), r.z + 0.14, r.top + 0.73, 0.043)


def east20_21(r):
    street = r.edges[15]
    mid = street.length / 2
    _lane(r, street, 0, mid - 1.56, True)
    _lane(r, street, mid + 1.56, street.length, False)
    # The estimated entrance axis remains on the catalogue platform.
    _return(r, street, mid - 1.56, mid + 1.56, 7, r.red, 1, door=True)
    for i in (0, 14):
        w = r.edges[i]
        levels = 6 if i == 14 else 7
        for k in range(levels):
            mat = r.ivory if k >= 5 else r.red
            floor = r.z + k * r.h / levels
            lo = r.courses(w, 0, w.length, floor, mat) if k else r.z + 0.06
            w.rect(r.body, 0, w.length, lo, r.z + (k + 1) * r.h / levels, 0, mat)
        r.pipe(w, 1.28 if i == 0 else w.length - 1.28, r.z + 0.1, r.top + 0.71, 0.071)
    # The pale dog-leg behind the east gable has wider transomed windows,
    # paired compressors on solid piers and narrow lights in the short returns.
    for i, count in {
        4: 5,
        5: 3,
        6: 5,
        7: 3,
        8: 3,
        9: 1,
        10: 2,
        11: 1,
        12: 5,
        13: 1,
    }.items():
        w = r.edges[i]
        _return(r, w, 0, w.length, 6, r.pink, count, pairs=i in (6, 8, 12))
    for i in (1, 3):
        w = r.edges[i]
        levels = 7 if i == 1 else 6
        step = r.h / levels
        bays = round(w.length / 7.3)
        pitch = w.length / bays
        for k in range(levels):
            floor = r.z + k * step
            holes = []
            for j in range(bays):
                x = j * pitch
                if k:
                    holes.append(
                        (
                            x + 0.27,
                            x + pitch - 0.27,
                            floor + 0.34,
                            floor + step - 0.28,
                            'gallery',
                        )
                    )
                else:
                    for frac in (0.25, 0.75):
                        u = x + frac * pitch
                        holes.append(
                            (u - 1.11, u + 1.11, floor + 0.81, floor + 2.67, 'guard')
                        )
            lo = r.courses(w, 0, w.length, floor, r.red) if k else r.z + 0.06
            r.row(w, 0, w.length, lo, floor + step, r.ivory if k >= 5 else r.red, holes)
    w = r.edges[2]
    w.rect(r.body, 0, w.length, r.z + 0.06, r.top, 0, r.ivory)
    # Shallow rectangular roof breaks above the west, middle and east runs.
    for left, right, depth in (
        (0.61, 20.8, 9.50),
        (25.72, 45.9, 8.97),
        (49.3, street.length - 0.76, 10.55),
    ):
        for a in (left, right - 0.22):
            beam(
                street,
                r.roof,
                a,
                a + 0.22,
                r.top,
                r.top + 0.45,
                -depth,
                -0.56,
                r.stone,
                bottom=False,
            )
        for back in (-depth, -0.74):
            beam(
                street,
                r.roof,
                left + 0.22,
                right - 0.22,
                r.top,
                r.top + 0.32,
                back,
                back + 0.18,
                r.stone,
                bottom=False,
                ends=False,
            )
    for i in (6, 12):
        w = r.edges[i]
        beam(
            w,
            r.roof,
            4.1,
            8.45,
            r.top,
            r.top + 0.67,
            -7.6,
            -2.58,
            r.ivory,
            bottom=False,
        )
