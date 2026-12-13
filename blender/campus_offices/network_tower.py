"""Curved communications tower; its separately mapped southern podium has its own ID."""

import json
import math
from functools import lru_cache
from pathlib import Path

from geometry import Mesh

from .masonry import Wall


# Each station resolves the opening onto its own finite brick face.
# Distances are from that face's start in campus metres; the glass is recessed 0.21 m.
# The east image resolves most upper rows. The west camera is cropped above floor five.
@lru_cache(maxsize=1)
def southeast_window_grid():
    return json.loads(Path(__file__).with_name('tower-balance.json').read_text())


def end_windows(w, edge, height, detail):
    if edge == 6:
        grid = southeast_window_grid()
        positions = grid['axes']
        width = grid['windowWidth']
        centers = grid['centers']
    else:
        positions = (1.02, 2.41)
        width = 0.75
        centers = (
            2.42,
            6.97,
            10.28,
            13.54,
            16.97,
            19.91,
            22.85,
            25.79,
            28.73,
            31.67,
            34.61,
        )
    last = 0.02
    for i, z in enumerate(centers):
        top = (centers[i + 1] + z) / 2 if i + 1 < len(centers) else height
        half = grid['windowHeight'] / 2 if edge == 6 else (0.86 if i == 0 else 0.77)
        gaps = [
            (x - width / 2, x + width / 2, z - half, z + half, 0.21, 'shadowGlass', 1)
            for x in positions
        ]
        w.row(last, top, gaps, 'porcelain')
        if detail:
            for x in positions:
                w.box(x, 0.174, z, 0.047, 0.078, 2 * half, 'alloy')
        last = top


def portico(ring, datum, paint, detail):
    """South street view 1309193139B. Wrap the separately mapped lobby, leaving its shell intact."""
    m = Mesh()
    # Offsets run due south so all three stretches share their mitres.
    for i in (7, 8, 9):
        a, b = ring[i], ring[i + 1]
        length = math.dist(a, b)
        normal = ((a[1] - b[1]) / length, (b[0] - a[0]) / length)

        def point(x, offset, z):
            return (
                a[0] + (b[0] - a[0]) * x / length,
                a[1] + (b[1] - a[1]) * x / length - offset,
                datum + z,
            )

        def band(front, back, low, high, kind, base, *, close_front=True):
            # Open at shared edges, closed at the two outside returns.
            p, q = [
                (
                    point(0, d, low),
                    point(length, d, low),
                    point(length, d, high),
                    point(0, d, high),
                )
                for d in (front, back)
            ]
            if close_front:
                m.face(p[::-1], paint[kind])
            m.face((q[3], q[2], p[2], p[3]), paint[kind])
            if i == 7:
                m.face(
                    (point(0, back, base), q[3], p[3], point(0, front, base)),
                    paint[kind],
                )
            if i == 9:
                m.face(
                    (p[2], q[2], point(length, back, base), point(length, front, base)),
                    paint[kind],
                )

        for j in range(8):
            band(
                7.65 - j * 0.31,
                7.34 - j * 0.31 if j < 7 else 2.72,
                j * 0.15 if j else -0.35,
                (j + 1) * 0.15,
                'floor',
                -0.35,
            )
        # Recessed curtain wall and double doors under the four flared columns.
        lobby = Wall(
            m, point(0, 4.28, 0)[:2], point(length, 4.28, 0)[:2], normal, datum, paint
        )
        mid = length / 2
        lobby.panel(0, length, 1.2, 5.14, 0, 'shadowGlass')
        if i != 8:
            x = 0 if i == 7 else length
            side = [
                point(x, d, z)
                for d, z in ((4.28, 1.2), (2.72, 1.2), (2.72, 5.14), (4.28, 5.14))
            ]
            m.face(side if i == 7 else side[::-1], paint['shadowGlass'])
        for x in (0.06, length / 3, 2 * length / 3, length - 0.06):
            lobby.box(x, -0.04, 3.17, 0.095, 0.12, 3.94, 'bar')
        lobby.box(mid, -0.04, 4.05, length, 0.14, 0.12, 'bar')
        if i == 8:
            lobby.box(mid, -0.11, 4.45, 5.44, 0.22, 0.64, 'terracotta')
            for x in (mid - 2.6, mid + 2.6):
                lobby.box(x, -0.11, 2.67, 0.24, 0.22, 2.94, 'bar')
            lobby.box(mid, -0.075, 2.63, 0.075, 0.12, 2.86, 'alloy')
            for side in (-1, 1):
                x = mid + side * 0.12
                lobby.box(x, -0.12, 2.47, 0.045, 0.045, 0.74, 'alloy')
                for z in (2.13, 2.81):
                    lobby.box(x, -0.055, z, 0.045, 0.12, 0.05, 'alloy')
        band(5.45, 2.68, 5.14, 10.48, 'porcelain', 5.14, close_front=False)
        m.face(
            [
                point(x, d, 5.14)
                for x, d in ((length, 5.45), (length, 2.68), (0, 2.68), (0, 5.45))
            ],
            paint['shell'],
        )
        w = Wall(
            m, point(0, 5.45, 0)[:2], point(length, 5.45, 0)[:2], normal, datum, paint
        )
        for x in (
            [0.32, length - 0.32] if i == 8 else [0.32 if i == 7 else length - 0.32]
        ):
            w.box(x, 0.39, 3.04, 0.56, 0.6, 3.68, 'shell')
            w.box(x, 0.39, 5.01, 0.86, 0.78, 0.28, 'brick')
        # Four paired windows per wing and a narrower pair under each X panel.
        # Keep solid tiled piers on either side of the central green panel.
        if i == 8:
            bays = [(mid - 3.18, mid - 2.02), (mid + 2.02, mid + 3.18)]
        else:
            jamb, pier = 0.27, 0.18
            pitch = (length - 2 * jamb + pier) / 4
            bays = [(jamb + j * pitch, jamb + (j + 1) * pitch - pier) for j in range(4)]
        w.row(
            5.14,
            10.48,
            [(l, r, 6.87, 8.77, 0.22, 'green', 2) for l, r in bays],
            'porcelain',
        )
        if i == 8:
            # Folded green centre light, with paired crossed panels either side.
            outline = [
                (mid - 1.65, 6.8),
                (mid + 1.65, 6.8),
                (mid + 1.65, 10.44),
                (mid, 11.74),
                (mid - 1.65, 10.44),
            ]
            front, rear = [[(x, d, z) for x, z in outline] for d in (-0.28, 0.01)]
            w.face(front, 'green')
            w.face(rear[::-1], 'shadowGlass')
            for k in range(len(outline)):
                w.face([front[k], front[k - 1], rear[k - 1], rear[k]], 'alloy')
            w.box(mid, -0.33, 9.27, 0.07, 0.11, 4.94, 'alloy')
            for side in (-1, 1):
                x = mid + side * 2.57
                w.box(x, -0.15, 9.62, 1.8, 0.34, 1.72, 'bar')
                for sign in (-1, 1):
                    w.member(
                        x - 0.88,
                        -0.39,
                        9.62 - sign * 0.84,
                        x + 0.88,
                        -0.33,
                        9.62 + sign * 0.84,
                        0.055,
                        'dark',
                    )
                for j in range(4):
                    z = 6.84 + 0.76 * j
                    w.member(
                        mid, -0.38, z, mid + side * 1.65, -0.31, z + 1.3, 0.065, 'alloy'
                    )
                w.member(
                    mid, -0.38, 11.74, mid + side * 1.65, -0.31, 10.44, 0.075, 'alloy'
                )
                if detail:
                    w.member(
                        mid,
                        -0.38,
                        9.88,
                        mid + side * 1.16,
                        -0.31,
                        10.79,
                        0.065,
                        'alloy',
                    )
                    w.member(
                        mid,
                        -0.38,
                        10.64,
                        mid + side * 0.68,
                        -0.31,
                        11.17,
                        0.065,
                        'alloy',
                    )
                    w.box(mid + side * 0.825, -0.32, 8.94, 0.05, 0.08, 4.24, 'alloy')
    return m


def tower(b, datum, paint, detail):
    form = b['form']
    part = form['parts'][0]
    ring = part['polygons'][0][0][:-1]
    h = part['height']
    storeys = int(form['levels'])
    step = h / storeys
    walls = Mesh()
    for facade in form['facades']:
        i = facade['edge']
        w = Wall(walls, facade['start'], facade['end'], facade['normal'], datum, paint)
        L = w.length
        w.panel(0, L, -0.5, 0.02, 0, 'joint')
        # The two street stations look onto opposite ends of the convex south wall.
        # North-band geometry is independently constrained by the northwest station.
        ribbons = i in (0, 1, 2, 3, 7, 8, 9)
        spine = i in (5, 12)
        if i in (6, 10):
            end_windows(w, i, h, detail)
        for level in range(0 if i in (6, 10) else storeys):
            bottom = 0.02 if level == 0 else step * level
            top = step * (level + 1)
            if ribbons:
                # Eight lights between white piers, paired sashes with a
                # heavier shared jamb. The lobby obscures the first three rows.
                if i >= 7 and level < 3:
                    # Keep a backing wall clear of the podium's coincident north face.
                    w.panel(0, L, bottom, top, 0.12, 'porcelain')
                    continue
                jamb = 0.28 if i >= 7 else 0.23
                sill, head = bottom + 0.87, top - 0.69
                w.row(
                    bottom,
                    top,
                    [(jamb, L - jamb, sill, head, 0.235, 'open', 1)],
                    'porcelain',
                )
                pitch = (L - 2 * jamb) / 8
                for j in range(8):
                    x = jamb + j * pitch
                    glass = (
                        'shadowGlass' if (j + 2 * i + level) % 7 in (0, 1) else 'green'
                    )
                    w.panel(x, x + pitch, sill, head, 0.235, glass)
                    if j and (detail or j % 2 == 0):
                        width = 0.095 if j % 2 == 0 else 0.047
                        w.box(
                            x,
                            0.19,
                            (sill + head) / 2,
                            width,
                            0.10,
                            head - sill,
                            'porcelain' if j % 2 == 0 else 'alloy',
                        )
                if detail:
                    w.box(
                        L / 2, 0.115, sill + 0.025, L - 2 * jamb, 0.27, 0.055, 'joint'
                    )
                continue
            elif spine:
                # The stair spine projects between two vertical green-glazed returns.
                # All sections share edges; neither channel is superimposed on a solid facade.
                left, right = 1.68, L - 1.48
                for l, r in [(0, left), (right, L)]:
                    w.panel(l, r, bottom, top - 0.075, 0.095, 'shadowGlass')
                    w.box(
                        (l + r) / 2,
                        0.056,
                        (bottom + top) / 2,
                        0.052,
                        0.09,
                        top - bottom,
                        'alloy',
                    )
                    w.box(
                        (l + r) / 2,
                        0.05,
                        (bottom + top) / 2,
                        r - l,
                        0.10,
                        0.082,
                        'alloy',
                    )
                    w.panel(l, r, top - 0.075, top, 0.095, 'alloy')
                w.panel(left, right, bottom, top, -0.31, 'porcelain')
                for x, direction in ((0, 1), (L, -1)):
                    w.face(
                        [
                            (x, 0, bottom),
                            (x, 0.095, bottom),
                            (x, 0.095, top),
                            (x, 0, top),
                        ][::direction],
                        'reveal',
                    )
                for l, direction in ((left, 1), (right, -1)):
                    w.face(
                        [
                            (l, 0.095, bottom),
                            (l, -0.31, bottom),
                            (l, -0.31, top),
                            (l, 0.095, top),
                        ][::direction],
                        'reveal',
                    )
                if level == storeys - 1:
                    w.face(
                        [
                            (left, 0.095, top),
                            (right, 0.095, top),
                            (right, -0.31, top),
                            (left, -0.31, top),
                        ],
                        'porcelain',
                    )
                continue
            elif i in (4, 13):
                # Pairs sit next to the horizontal ribbon, including on the two southeast photos.
                center = L * (0.74 if i == 13 else 0.26)
                gaps = [
                    (
                        center + o - 0.34,
                        center + o + 0.34,
                        bottom + 0.84,
                        top - 0.71,
                        0.21,
                        'shadowGlass',
                        1,
                    )
                    for o in (-0.65, 0.65)
                ]
            else:
                gaps = []
            w.row(bottom, top, gaps, 'porcelain')
        if ribbons:
            # Open roof screen between piers, solid high cheeks at the two ends.
            for rise in (0.55, 0.84, 1.13):
                w.box(L / 2, 0.17, h + rise, L, 0.055, 0.048, 'alloy')
            for x in (L * 0.33, L * 0.67):
                w.box(x, 0.17, h + 0.73, 0.052, 0.055, 0.84, 'alloy')
            w.box(L / 2, 0.165, h + 0.155, L, 0.33, 0.31, 'spandrel')
            w.box(L / 2, 0.17, h + 3.05, L, 0.34, 0.36, 'porcelain')
            w.box(0.16, 0.17, h + 1.59, 0.32, 0.34, 2.56, 'porcelain')
        else:
            w.panel(0, L, h, h + 3.23, 0, 'porcelain')
            w.face(
                [(L, 0.28, h), (0, 0.28, h), (0, 0.28, h + 3.23), (L, 0.28, h + 3.23)],
                'reveal',
            )
            w.face(
                [
                    (0, 0, h + 3.23),
                    (L, 0, h + 3.23),
                    (L, 0.28, h + 3.23),
                    (0, 0.28, h + 3.23),
                ],
                'porcelain',
            )
        # Slender rods on the cheeks, locations estimated from the oblique views.
        if i in (6, 10):
            walls.cylinder(
                *w.point(L * 0.52, 0.14, h + 4.01), 0.042, 1.58, paint['alloy'], 6
            )
    tris = part['triangles'][0]
    for j in range(0, len(tris), 3):
        xy = [ring[k] for k in tris[j : j + 3]]
        walls.face([(x, y, datum + h) for x, y in xy], paint['floor'])
        walls.face([(x, y, datum - 0.5) for x, y in xy[::-1]], paint['joint'])
    result = Mesh()
    result.add_part('C | 塔楼透空冠檐、凹入弧窗与端部双竖槽', walls)
    result.add_part(
        '南门廊 | 折线绿玻、四柱与弧阶', portico(ring, datum, paint, detail)
    )
    return result
