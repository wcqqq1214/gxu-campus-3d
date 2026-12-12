"""West tennis entrance and the open court east of the three-court bank."""

from math import dist, pi

from college_details import ellipse, sign
from geometry import Mesh
from west_sport_courts import FINISH, RIM, CourtBank, court_model

ENTRANCE = 'way/1076517238'
COURT = 'way/957503106'
IDS = {ENTRANCE, COURT}


def facade(length, bays, C, detail, *, entrance, east):
    """Local -Y faces out. The grey street finish stops at the lower white band."""
    m = Mesh()
    white, red, dark = C['white'], C['track'], C['dark']
    lower_band = 3.46
    split = lower_band if east else 3.96
    for left, right, width in bays:
        x = (left + right) / 2
        door = entrance and x == 0
        for level, sill, head in [(0, 0.14 if door else 1.08, 3.18), (1, 4.67, 7.08)]:
            lo, hi = (0, split) if not level else (split, 7.65)
            finish = C['bridgeConcrete'] if east and not level else red
            a, b = x - width / 2, x + width / 2
            for u, v, p, q in [
                (left, a, lo, hi),
                (b, right, lo, hi),
                (a, b, lo, sill),
                (a, b, head, hi),
            ]:
                m.face([(u, 0, p), (v, 0, p), (v, 0, q), (u, 0, q)], finish)
            entry = door and not level
            depth = 0.54 if entry else 0.16
            front = [(a, 0, sill), (b, 0, sill), (b, 0, head), (a, 0, head)]
            back = [(u, depth, h) for u, _, h in front]
            for i in range(4):
                m.face([front[i - 1], front[i], back[i], back[i - 1]], finish)
            m.face(back, dark if entry else C['glass'])
            m.box(
                x,
                depth - 0.035,
                head - 0.48,
                width,
                0.07,
                0.085,
                dark if not entry else C['metal'],
            )
            if detail:
                for t in (-0.25, 0, 0.25):
                    m.box(
                        x + width * t,
                        depth - 0.045,
                        (sill + head) / 2,
                        0.066,
                        0.09,
                        head - sill,
                        C['metal'] if entry else dark,
                    )
                if entry:
                    for dx in (-0.14, 0.14):
                        m.box(dx, depth - 0.14, 1.31, 0.048, 0.056, 0.78, white)
                        for h in (1.01, 1.61):
                            m.box(dx, depth - 0.073, h, 0.045, 0.15, 0.045, white)
                else:
                    m.box(x, -0.035, sill - 0.045, width + 0.14, 0.16, 0.09, white)
        m.box(left + 0.18, -0.07, 3.83, 0.36, 0.16, 7.66, white)
    for h, t in [(lower_band, 0.19), (4.27, 0.32)]:
        m.box(0, -0.085, h, length, 0.18, t, white)
    return m


def entry_block(w, d, C, detail):
    m = Mesh()
    white = C['white']
    core = Mesh()
    core.box(0, 0, -0.125, w + 0.064, d + 0.064, 0.35, C['stone'])
    core.box(0, 0, 7.76, w + 1.12, d + 1.52, 0.26, white)
    core.box(0, 0, 7.935, w + 1.24, d + 1.64, 0.09, C['paleRoof'])
    core.box(0, 0, 8.01, w - 0.48, d - 0.48, 0.09, C['dark'])
    for s in (-1, 1):
        core.box(0, s * (d / 2 - 0.09), 8.16, w, 0.18, 0.42, white)
        core.box(s * (w / 2 - 0.09), 0, 8.16, 0.18, d - 0.36, 0.42, white)
    # Three dark strips visible on the east part of the roof in the orthophoto.
    for y in (-3.2, 0, 3.2):
        core.box(4.2, y, 8.16, 18.6, 2.45, 0.24, C['slate'])
        if detail:
            for i in range(1, 12):
                core.box(-5.1 + i * 1.55, y, 8.3, 0.04, 2.45, 0.05, C['metal'])
    m.add_part('门楼 · 平檐与屋面阵列', core)

    # The guide shows the white portal on the courtyard side. Street station 12
    # sees four bays on the east return, with wider windows at the ends.
    front = [
        (-w / 2, -10, 2.64),
        (-10, -5, 2.85),
        (-5, 5, 5.6),
        (5, 10, 2.85),
        (10, w / 2, 2.64),
    ]
    side = [(-d / 2, -3, 3.6), (-3, 0, 1.78), (0, 3, 1.78), (3, d / 2, 3.6)]
    for i, (length, depth, bays) in enumerate(
        [(w, d, front), (d, w, side), (w, d, front), (d, w, side)]
    ):
        wall = facade(length, bays, C, detail, entrance=i == 0, east=i == 1)
        wall.v = [(x, y - depth / 2, h) for x, y, h in wall.v]
        wall.rotate_z(0, 0, i * pi / 2)
        m.add_part(('南入口', '榕江路东窗', '北侧场地窗', '西侧廊窗')[i], wall)

    p = Mesh()
    y = -d / 2
    p.box(0, y - 2.03, -0.13, 11.2, 4.06, 0.54, C['paleRoof'])
    p.box(0, y - 4.27, -0.19, 11.9, 0.44, 0.46, C['stone'])
    for s in (-1, 1):
        x = s * 4.62
        p.box(x, y - 3.25, 2.84, 0.76, 0.82, 5.44, white)
        p.box(x, y - 1.68, 4.22, 0.72, 3.36, 0.62, white)
        p.box(x, y - 3.25, 0.36, 0.9, 0.96, 0.44, C['paleRoof'])
    p.box(0, y - 1.85, 4.02, 10.12, 3.72, 0.4, white)
    p.box(0, y - 3.45, 4.48, 10.16, 0.52, 0.56, white)
    p.box(0, y - 3.47, 5.64, 10.36, 0.6, 0.28, white)
    for i in range(-6, 7):
        p.box(i * 0.73, y - 3.45, 5.12, 0.24, 0.32, 0.82, white)
    p.box(4.62, y - 3.7, 2.46, 0.62, 0.095, 3.56, C['metal'])
    if detail:
        ellipse(p, 4.62, y - 3.77, 3.8, 0.42, 0.42, (0, -1), C['track'])
        for i, char in enumerate('网球中心'):
            sign(p, char, 4.62, y - 3.77, 3.06 - i * 0.57, 0.46, 0.47, C['dark'], 0)
        for x in (-3.4, 0, 3.4):
            p.box(x, y - 2, 3.79, 0.52, 0.34, 0.08, white)
    m.add_part('南门 · 双柱挑廊与透空栏板', p)
    return m


def open_court(w, d, z, C, detail):
    m = Mesh()
    a, b = w / 2, d / 2
    ring = [(-a, -b), (a, -b), (a, b), (-a, b)]
    bank = CourtBank('tennis', -FINISH, [ring])
    surface = court_model(
        [bank], dict(C, courtGreen=C['blueRoof'], courtApron=C['tentBlue'])
    )
    # The inset playing apron shares the same plane as the painted lines.
    # Close its perimeter down to soil and meet the existing north walk at 3.595.
    inner = bank.ring(RIM)
    edge = [(*p, 3.595 - z - 0.0035 * b if p[1] > 0 else -0.064) for p in ring]
    for i in range(4):
        u, v = edge[i - 1], edge[i]
        surface.face([u, v, (*inner[i], 0), (*inner[i - 1], 0)], C['tentBlue'])
        surface.face([(*u[:2], -0.42), (*v[:2], -0.42), v, u], C['paleRoof'])
    m.add_part('九号场 · 蓝色面层与中网', surface)
    for s in (-1, 1):
        seats = Mesh()
        for row in range(5):
            x = s * (a - 4.095 + row * 0.83)
            h = 0.35 * (row + 1)
            for end in (-1, 1):
                seats.box(
                    x, end * 9.3, (h - 0.32) / 2, 0.83, 17, h + 0.32, C['paleRoof']
                )
            for y in (-9, 9):
                seats.box(x - s * 0.13, y, h + 0.07, 0.50, 16.3, 0.15, C['blueRoof'])
                if detail:
                    seats.box(
                        x + s * 0.09, y, h + 0.25, 0.075, 16.3, 0.3, C['blueRoof']
                    )
            for step in (-1, 1):
                top = h if step == 1 else h - 0.175
                seats.box(
                    x + s * step * 0.2075,
                    0,
                    (top - 0.32) / 2,
                    0.415,
                    1.6,
                    top + 0.32,
                    C['white'],
                )
        x = s * (a - 0.42)
        for y in range(-18, 19, 3):
            seats.box(x, y, 1.43, 0.09, 0.09, 3.22, C['dark'])
        for h in (2.39, 3.04):
            seats.box(x, 0, h, 0.075, 36.08, 0.075, C['dark'])
        seats.box(s * (a - 0.18), 0, 0.79, 0.36, 36.6, 2.22, C['track'])
        m.add_part('东看台' if s > 0 else '西看台', seats)
    fence = Mesh()
    for s in (-1, 1):
        y = s * (b - 1.16)
        for i in range(-4, 5):
            fence.box(i * 2.6, y, 1.62, 0.085, 0.085, 3.72, C['courtFrame'])
        for h in (0.2, 1.82, 3.46):
            fence.box(0, y, h, 20.88, 0.07, 0.07, C['courtFrame'])
        if detail:
            for i in range(-4, 4):
                fence.line(
                    (2.6 * i, y, 0.2),
                    (2.6 * (i + 1), y, 3.46),
                    0.018,
                    C['courtFrame'],
                    4,
                )
    m.add_part('两端挡网骨架', fence)
    m.v = [(x, y, h + z + 0.0035 * y) for x, y, h in m.v]
    return m


def build(building, z, C, detail):
    ring = building['polygons'][0][0]
    if building['id'] == COURT:
        se, sw, nw, ne = ring[:4]
    else:
        sw, nw, ne, se = ring[:4]
    w, d = dist(sw, se), dist(sw, nw)
    if building['id'] == COURT:
        mesh = open_court(w, d, z + 0.065, C, detail)
    else:
        mesh = entry_block(w, d, C, detail)
        mesh.v = [(x, y, h + z) for x, y, h in mesh.v]

    def world(x, y, h):
        u, v = x / w + 0.5, y / d + 0.5
        return (
            *(
                (1 - v) * ((1 - u) * sw[i] + u * se[i])
                + v * ((1 - u) * nw[i] + u * ne[i])
                for i in (0, 1)
            ),
            h,
        )

    mesh.v = [world(*p) for p in mesh.v]
    return mesh
