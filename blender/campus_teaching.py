"""Low teaching wings, mechanical labs and the original Nanyuan dining hall.

Bay counts and projections are estimates. Keep the catalogue's heights, flat
roofs, doors and construction/disuse flags. All four rings run clockwise.
"""

import math

from computing_bays import BayWall
from geometry import Mesh

FOUR = 'way/880036326'
LAB = 'way/759090376'
TRAINING = 'way/759132931'
DINING = 'way/759147049'
IDS = {FOUR, LAB, TRAINING, DINING}


def _trim(w, left, right, bottom, top, projection, mat):
    w.reveal(left, right, bottom, top, -projection, mat)
    w.panel(left, right, bottom, top, mat, -projection)


def _lights(
    w,
    C,
    left,
    right,
    count,
    levels,
    *,
    width,
    sill,
    head,
    panes,
    door=None,
    frame='white',
    first=0,
    transom=True,
):
    pitch = (right - left) / count
    for i in range(count):
        x = left + (i + 0.5) * pitch
        a, b = x - pitch * width / 2, x + pitch * width / 2
        for floor in range(first, levels):
            if not floor and i == door:
                continue
            low, high = floor * 3.3 + sill, floor * 3.3 + head
            glass = C['shadeGlass' if (i + floor * 3) % 5 == 2 else 'glass']
            if w.detail:
                w.reveal(a, b, low, high, -0.09, C[frame])
            w.glazing(
                a,
                b,
                low,
                high,
                -0.09,
                C[frame],
                glass,
                panes,
                (high - 0.48,) if transom else (),
            )


def _four_south(w, C):
    # March 2019 street sequence 686131236: pale upper fins, a perforated
    # link, then the cylindrical west colonnade. Retain the mapped centre door.
    mid = w.length / 2
    pitch = mid / 12.5
    end = 18 * pitch
    _lights(
        w,
        C,
        0,
        end,
        18,
        2,
        width=0.63,
        sill=0.93,
        head=2.9,
        panes=3,
        frame='dark',
        door=12,
    )
    for i in range(19):
        x = max(0.23, i * pitch)
        _trim(w, x - 0.12, x + 0.12, 3.14, 6.39, 0.48, C['white'])
    for a, b in ((0.15, mid - 1.52), (mid + 1.52, end)):
        _trim(w, a, b, 0.06, 0.86, 0.12, C['stone'])
        if w.detail:
            for h in (0.28, 0.55):
                w.panel(a, b, h, h + 0.028, C['wood'], -0.14)
    screen = end + 0.4
    _trim(w, screen, 70, 0.34, 3.27, 0.14, C['stone'])
    _trim(w, screen, 70, 3.27, 3.48, 0.23, C['white'])
    w.panel(screen, 70, 3.48, 6.39, C['dark'], -0.06)
    if w.detail:
        for j in range(8):
            for i in range(9 - j % 2):
                x = screen + 0.12 + (i + 0.5 * (j % 2)) * 0.62
                h = 0.54 + j * 0.33
                w.panel(x, x + 0.46, h, h + 0.15, C['dark'], -0.16)
        for i in range(5):
            x = screen + 0.16 + 1.12 * i
            _trim(w, x, x + 0.21, 3.48, 6.39, 0.27, C['white'])
    end = w.length - 0.35
    _lights(
        w,
        C,
        70,
        end,
        6,
        2,
        width=0.72,
        sill=0.8,
        head=2.88,
        panes=2,
        first=1,
        frame='dark',
    )
    _lights(
        w, C, 70, end, 4, 1, width=0.88, sill=0.31, head=2.68, panes=4, frame='dark'
    )
    _trim(w, 70, end, 2.94, 3.28, 1.61, C['white'])
    _trim(w, 70, end, -0.35, 0.24, 1.88, C['stone'])
    for i in range(4):
        x = 70.5 + i * (end - 71) / 3
        w.mesh.cylinder(
            *w.point(x, 1.59, -1.19),
            0.275,
            2.3 if w.detail else 2.7,
            C['stone'],
            12 if w.detail else 6,
        )
        if w.detail:
            for h in (0.34, 2.84):
                w.mesh.cylinder(*w.point(x, h, -1.19), 0.33, 0.2, C['pink'], 12)


def _four(w, edge, C):
    length = w.length
    # Northern connections to the computing tower and the taller west block.
    if edge in (3, 9):
        return
    if edge == 5:
        _four_south(w, C)
    elif edge in (4, 6):
        # Mostly blind gables in the bridge and running-track views.
        _trim(w, 0.32, length - 0.32, 0.04, 0.88, 0.13, C['stone'])
        if edge == 4:
            _lights(
                w,
                C,
                0.45,
                11.8,
                3,
                2,
                width=0.43,
                sill=1.7,
                head=2.74,
                panes=2,
                frame='dark',
            )
    else:
        # Leave the uphill ends of the two links clear at grade.
        a = 3.9 if edge == 0 else 0.55
        b = length - (3.9 if edge in (2, 8) else 0.55)
        count = round((b - a) / 3.8)
        _lights(
            w, C, a, b, count, 2, width=0.69, sill=0.94, head=2.8, panes=3, frame='dark'
        )
        if edge == 1:
            _gallery(w, C, a, b, count, 1.32)
    _trim(w, 0.5, length - 0.5, 6.39, 6.59, 0.49, C['white'])


def _lab(w, edge, C):
    # Unverified construction status. Use nearby lab strip lights and a
    # masonry base, keeping five storeys even on the angled west projection.
    length = w.length
    long = length > 25
    count = 13 if edge == 4 else round(length / 5.1)
    spine = edge in (1, 10, 11, 12, 16)
    _lights(
        w,
        C,
        0.55,
        length - 0.55,
        count,
        5,
        width=0.44 if spine else 0.76,
        sill=0.65 if spine else 1.03,
        head=2.82,
        panes=2 if spine else 3,
        door=6 if edge == 4 else None,
        transom=False,
        frame='metal',
    )
    if long:
        for h in (3.13, 16.28):
            _trim(w, 0.35, length - 0.35, h, h + 0.2, 0.29, C['white'])
        if w.detail:
            for h in (6.6, 9.9, 13.2):
                w.panel(0.35, length - 0.35, h - 0.08, h + 0.08, C['metal'], -0.04)
            for a, b in (
                ((0.35, length / 2 - 1.55), (length / 2 + 1.55, length - 0.35))
                if edge == 4
                else ((0.35, length - 0.35),)
            ):
                _trim(w, a, b, 0.04, 0.84, 0.1, C['stone'])
        if edge in (4, 15, 18):
            for i in range(1, count):
                x = 0.55 + i * (length - 1.1) / count
                _trim(w, x - 0.19, x + 0.19, -0.25, 3.13, 0.42, C['white'])
    elif spine:
        for x in (0.42, length - 0.42):
            _trim(w, x - 0.15, x + 0.15, 0.2, 16.45, 0.28, C['white'])


def _training(w, edge, C):
    # Low rose-coloured block with a projecting, stepped cornice beside
    # the office wing in 759337784-0 and 686131227-4. Bay rhythm estimated.
    front = edge == 1
    long = edge in (1, 3)
    count = 5 if long else 4
    _lights(
        w,
        C,
        0.55,
        w.length - 0.55,
        count,
        2,
        width=0.69 if long else 0.59,
        sill=0.97,
        head=2.78,
        panes=3 if long else 2,
        door=2 if front else None,
        frame='dark',
    )
    for h, depth in ((3.17, 0.31), (6.43, 0.54)):
        _trim(w, 0.12, w.length - 0.12, h, h + 0.16, depth, C['pink'])
        if w.detail:
            _trim(w, 0.12, w.length - 0.12, h - 0.08, h, 0.16, C['white'])
    if front:
        _gallery(w, C, 0.55, w.length - 0.55, 5, 1.58)
    elif edge == 3:
        for i in range(1, count):
            x = 0.55 + i * (w.length - 1.1) / count
            _trim(w, x - 0.105, x + 0.105, 3.33, 6.35, 0.26, C['pink'])


def _gallery(w, C, a, b, n, depth):
    # Slab and rail mounted below the second-storey windows. The inner
    # edge of the deck starts at the wall, beyond any existing canopy.
    _trim(w, a, b, 3.37, 3.53, depth, C['white'])
    _trim(w, a, b, 6.16, 6.34, depth + 0.07, C['white'])
    for i in range(n + 1):
        x = a + 0.1 + i * (b - a - 0.2) / n
        w.mesh.box(
            *w.point(x, 4.845, -depth + 0.15),
            0.19,
            0.21,
            2.63,
            C['stone'],
            math.atan2(w.ty, w.tx),
        )
    _rail(w, C, a, b, depth, 3.53, 3.53)


def _rail(w, C, a, b, depth, h0, h1):
    def strip(x, y, lo, hi):
        def p(u, h):
            return w.point(u, h0 + (u - a) * (h1 - h0) / (b - a) + h, -depth)

        w.mesh.face([p(x, lo), p(x, hi), p(y, hi), p(y, lo)], C['dark'])

    strip(a, b, 0.95, 1.03)
    if w.detail:
        strip(a, b, 0.12, 0.18)
        strip(a, b, 0.73, 0.78)
    count = math.ceil((b - a) / (1.18 if w.detail else 2.5))
    for i in range(count + 1):
        x = a + (b - a - 0.06) * i / count
        base = 0
        if w.detail:
            if h0 != h1:
                t = (x + 0.03 - a) / (b - a)
                h = h0 + t * (h1 - h0)
                base = 0.165 * math.floor(h / 0.165) - h
            strip(x, x + 0.06, 0.18, 0.73)
            strip(x, x + 0.06, 0.78, 0.95)
        strip(x, x + 0.06, base, 0.12 if w.detail else 0.95)


def _dining(w, edge, C, entry):
    if edge in (1, 4, 9):
        return
    if edge in (3, 5, 8):
        _terrace(w, C, edge)
        return
    left, right = 0.45, w.length - 0.45
    if edge == 11:
        # The west half abuts way/880669502. Centre the first of five
        # exposed bays on the catalogue entrance and glaze only its upper floor.
        centre = math.dist(w.a, entry['center'])
        count = 5
        pitch = (right - centre) / (count - 0.5)
        left = centre - pitch / 2
        # Stop short of the projecting brows on the neighbour's east wall.
        trim_left = centre - entry['width'] / 2 - 0.35
    else:
        count = round((right - left) / 4.6)
        trim_left = left
    hall = edge in (0, 11)
    _lights(
        w,
        C,
        left,
        right,
        count,
        2,
        width=0.8 if hall else 0.59,
        sill=0.62 if hall else 1.46,
        head=2.79,
        panes=4 if hall else 2,
        door=0 if edge == 11 else None,
    )
    for h in (3.15, 6.41):
        _trim(w, trim_left, right, h, h + 0.18, 0.4, C['white'])


def _terrace(w, C, edge):
    # Street views 760093706-0/-3 and 759147084-2 show the stairs rising
    # towards the hall from both ends, a thin red belt and open steel rails.
    end = w.length - 0.42
    if edge == 8:
        _lights(
            w,
            C,
            0.5,
            end,
            5,
            2,
            width=0.79,
            sill=0.68,
            head=2.84,
            panes=4,
            frame='metal',
        )
        _gallery(w, C, 0.5, end, 5, 1.46)
        return
    if edge == 5:
        a, b = 21.1, end - 6
        _lights(
            w,
            C,
            0.5,
            a - 0.24,
            4,
            2,
            width=0.85,
            sill=0.73,
            head=2.81,
            panes=5,
            frame='metal',
        )
        _trim(w, 0.5, a - 0.24, 3.24, 3.34, 0.12, C['red'])
        _flight(w, C, b, 1)
    else:
        a, b = 6.42, end
        _flight(w, C, a, -1)
    _lights(
        w,
        C,
        a,
        b,
        3 if edge == 5 else 2,
        2,
        width=0.84,
        sill=0.39,
        head=2.82,
        panes=4,
        frame='dark',
    )
    _trim(w, a, b, 3.06, 3.3, 1.65, C['white'])
    _trim(w, 0.38, end, 6.24, 6.5, 1.91, C['white'])
    _trim(w, 0.38, end, 6.5, 6.6, 1.93, C['red'])
    _rail(w, C, a, b, 1.56, 3.3, 3.3)
    for x in (a + 0.2, b - 0.2):
        w.mesh.cylinder(*w.point(x, 4.77, -1.27), 0.13, 2.94, C['stone'], 8)


def _flight(w, C, landing, direction):
    # One continuous soffit and a folded walking surface instead of stacked boxes.
    def point(i, h, d):
        return w.point(landing + direction * 0.30 * i, h, -d)

    def face(points):
        w.mesh.face(points if direction == 1 else points[::-1], C['stone'])

    n = 20 if w.detail else 1
    for i in range(n):
        x, y = i * 20 / n, (i + 1) * 20 / n
        h, k = 3.3 * (1 - i / n), 3.3 * (1 - (i + 1) / n)
        step = k if w.detail else h
        if w.detail and i:
            face([point(x, k, 0), point(x, k, 1.65), point(x, h, 1.65), point(x, h, 0)])
        face(
            [point(x, step, 0), point(y, k, 0), point(y, k, 1.65), point(x, step, 1.65)]
        )
        face(
            [
                point(x, h - 0.24, 1.65),
                point(x, step, 1.65),
                point(y, k, 1.65),
                point(y, k - 0.24, 1.65),
            ]
        )
    face(
        [
            point(0, 3.06, 0),
            point(0, 3.06, 1.65),
            point(20, -0.24, 1.65),
            point(20, -0.24, 0),
        ]
    )
    a, b = sorted((landing, landing + direction * 6))
    _rail(w, C, a, b, 1.56, 3.3 if direction == 1 else 0, 0 if direction == 1 else 3.3)


_FACADES = {FOUR: _four, LAB: _lab, TRAINING: _training}


def facade(b, edge, segment, z, C, detail, windows):
    wall = BayWall(windows, segment['start'], segment['end'], z, detail)
    if b['id'] == DINING:
        _dining(wall, edge, C, b['form']['entrances'][0])
    else:
        _FACADES[b['id']](wall, edge, C)
    return True


def _roof(m, b, z, C, detail):
    # Estimates on the existing slab, in metres along and inward from each
    # wing. Keep the roof planes exposed between the service groups.
    ring = b['polygons'][0][0]
    roof = z + b['form']['height']

    def wing(i):
        return BayWall(m, ring[i], ring[i + 1], roof, detail)

    def block(w, u, d, width, depth, base, h, mat, *, overhang=False):
        m.box(
            *w.point(u, base + h / 2, d),
            width,
            depth,
            h,
            C[mat],
            math.atan2(w.ty, w.tx),
            bottom=overhang,
        )

    def stairs(w, u, d):
        block(w, u, d, 5.6, 3.65, 0, 2.44, 'stone')
        block(w, u, d, 6.05, 4.04, 2.44, 0.18, 'white', overhang=True)
        if detail:
            w.panel(u - 1.98, u - 0.94, 0.04, 2.13, C['dark'], d - 1.86)
            w.glazing(
                u - 0.3, u + 2.14, 1.28, 2.09, d - 1.86, C['white'], C['glass'], 3, ()
            )
            block(w, u, d, 5.5, 3.55, 2.62, 0.055, 'metal')

    def plant(w, u, d, count):
        span = count * 2.3
        block(w, u, d, span, 2.45, 0, 0.24, 'stone')
        for i in range(count):
            x = u - span / 2 + 1.15 + 2.3 * i
            block(w, x, d, 1.78, 1.77, 0.24, 1.03, 'metal')
            if detail:
                m.cylinder(*w.point(x, 1.33, d), 0.61, 0.12, C['dark'], 10)
                for h in (0.53, 0.74, 0.95):
                    w.panel(x - 0.7, x + 0.7, h, h + 0.095, C['slate'], d - 0.92)

    if b['id'] == FOUR:
        w = wing(5)
        stairs(w, 64, 7.5)
        block(w, 32, 10.9, 47, 0.21, 0, 0.31, 'white')
        for u in (11, 31, 53):
            block(w, u, 9.9, 1.32, 1.36, 0, 0.72, 'stone')
            block(w, u, 9.9, 1.53, 1.57, 0.72, 0.12, 'metal', overhang=True)
    elif b['id'] == LAB:
        north, south = wing(15), wing(4)
        stairs(north, 11, 12)
        stairs(south, 12, 23)
        plant(north, 24, 18, 3)
        plant(south, 36, 14, 4)
        for w, u, d, length in ((north, 24, 20, 24), (south, 32, 16, 36)):
            block(w, u, d, length, 0.56, 0, 0.5, 'metal')
            if detail:
                block(w, u, d + 0.65, length, 0.23, 0, 0.26, 'white')
    elif b['id'] == TRAINING:
        # A shallow double-pitched cover along the middle of the short wing.
        w = wing(0)
        block(w, 8.08, 12, 3.6, 17, 0, 0.32, 'pink')
        for sign in (-1, 1):
            side = 8.08 + sign * 1.8
            a, bottom = w.point(side, 0.32, 3.5), w.point(side, 0.32, 20.5)
            p, q = w.point(8.08, 0.93, 3.5), w.point(8.08, 0.93, 20.5)
            m.face([a, bottom, q, p] if sign == -1 else [p, q, bottom, a], C['red'])
        for d in (3.5, 20.5):
            points = [
                w.point(6.28, 0.32, d),
                w.point(8.08, 0.93, d),
                w.point(9.88, 0.32, d),
            ]
            m.face(points if d == 3.5 else points[::-1], C['pink'])
        block(w, 8.08, 12, 0.24, 17, 0.93, 0.09, 'pink')
        plant(w, 12.87, 6.5, 1)
    else:
        w = wing(0)
        stairs(w, 7, 39)
        block(w, 26, 20, 0.95, 22, 0, 0.63, 'metal')
        for d in (11, 17, 23, 29):
            m.cylinder(*w.point(26, 0.99, d), 0.43, 0.72, C['slate'], 8)
            m.cylinder(*w.point(26, 1.43, d), 0.66, 0.16, C['metal'], 8, topr=0.46)
        plant(w, 7, 11, 2)


def finish_building(b, z, C, detail):
    m = Mesh()
    e = b['form']['entrances'][0]
    x, y = e['center']
    angle = -math.radians(e['bearing'])
    tx, ty = math.cos(angle), math.sin(angle)
    # The existing door glass ends at 0.175 m, canopy soffit at 2.775 m.
    half = e['width'] / 2
    for u in (-half - 0.09, half + 0.09):
        m.box(
            x + tx * u - ty * 0.18,
            y + ty * u + tx * 0.18,
            z + 1.4975,
            0.18,
            0.36,
            2.555,
            C['white'],
            angle,
        )
    m.box(
        x - ty * 1.29,
        y + tx * 1.29,
        z + 2.9,
        e['width'] + 1.3,
        0.08,
        0.25,
        C['metal'],
        angle,
    )
    if detail:

        def bar(u, width, h, height):
            m.box(
                x + tx * u - ty * 0.202,
                y + ty * u + tx * 0.202,
                z + h,
                width,
                0.054,
                height,
                C['metal'],
                angle,
            )

        bar(0, e['width'], 2.17, 0.08)
        bar(0, 0.078, 1.175, 1.91)
        bar(0, 0.078, 2.405, 0.39)
    _roof(m, b, z, C, detail)
    return m
