"""Materials College street frontage, matching the two March 2019 curb views."""

from functools import lru_cache

from court_surfaces import flush_grille, open_tree_wells, stations
from geometry import Mesh
from materials_plaza import (
    BAY_END,
    NORTH,
    SOUTH,
    WALL,
    east_edge,
    grade,
    local,
    parking,
)
from second_lane import stone_ball


@lru_cache(maxsize=24000)
def deck(w, v):
    return float(grade(w, v)) + 0.006


def course(u):
    # Narrow darker granite bands run out perpendicular to the entrance.
    return abs((u + 2.4) % 4.8 - 2.4) < 0.225


def tiles():
    walls = {NORTH, WALL, -16, 16, SOUTH}
    # Columns meet the native apron at all its 2 m grade changes.
    walls.update(range(-16, 17, 2))
    walls.update([-20, -19.5, -19, -18.5, -18, -17.5, -17, -16.5, *range(17, 27)])
    for i in range(-5, 6):
        walls.update(i * 4.8 + x for x in (-2.4, -1.2, -0.225, 0.225, 1.2, 2.4))
    return sorted({round(x, 5) for x in walls if NORTH <= x <= SOUTH})


def north_edge(m, w, a, b, depth):
    points = [(w, v, deck(w, v)) for v in (a, b)]
    lo = [(w, v, h - depth) for _, v, h in points]
    m.face([*points, *reversed(lo)], 'a59c8e')


def granite(m):
    # Site paving only. Preserve the authored inner stair and its stone joints.
    cols = tiles()
    rows = [
        20,
        21,
        22,
        23,
        24,
        25,
        26,
        27,
        28,
        29,
        30,
        31,
        BAY_END,
        33,
        34,
        35,
        36,
        37,
        38,
        39,
        40,
        41,
        42,
        43,
        44,
        45,
        46,
        47,
    ]
    shades = ('ccc3b6', 'cfc8ba', 'c9c2b6', 'c8c0b4', 'd0c8bd')
    for i, (a, b) in enumerate(zip(cols, cols[1:])):
        u = (a + b) / 2
        start = BAY_END if u < WALL else 24 if -16 < u < 16 else 20
        paving = [v for v in rows if v >= start] + [49]
        for j, (v0, v1) in enumerate(zip(paving, paving[1:])):

            def at(w, v):
                y = min(v, east_edge(w))
                z = float(parking(w, y)) + 0.006 if w < WALL else deck(w, y)
                return (w, y, z)

            p, q, r, s = at(a, v0), at(b, v0), at(b, v1), at(a, v1)
            if v1 == 49:
                m.face([r, s, (a, s[1], s[2] - 0.22), (b, r[1], r[2] - 0.22)], '9f988f')
            if i == 0 or b == SOUTH:
                l, h = (p, s) if i == 0 else (r, q)
                m.face([l, h, (*h[:2], h[2] - 0.46), (*l[:2], l[2] - 0.46)], 'a59c8e')
            color = (
                'a0978e'
                if course(u)
                else shades[(i * 11 + j * 7 + i * j) % len(shades)]
            )
            if v0 in (42, 47):
                color = 'aca399' if not course(u) else '998d82'
            m.face([p, q, r], color)
            m.face([p, r, s], color)
    # The short gap at the two-piece connection is closed vertically.
    for end in (-16, 16):
        for a, b in zip(rows[:4], rows[1:5]):
            north_edge(m, end, a, b, 0.15)
    for a, b in zip(cols, cols[1:]):
        if (a >= WALL and b <= -16) or a >= 16:
            za, zb = deck(a, 20), deck(b, 20)
            m.face(
                [(a, 20, za), (a, 20, za - 0.13), (b, 20, zb - 0.13), (b, 20, zb)],
                'b3aa9e',
            )
        if a >= -16 and b <= 16:
            za, zb = deck(a, 24), deck(b, 24)
            m.face(
                [(a, 24, za), (a, 24, za - 0.14), (b, 24, zb - 0.14), (b, 24, zb)],
                'b3aa9e',
            )


def retaining_wall(m):
    # Continue the stair cheek to the end of the lower parking. Step the
    # backing down gradually as the two grades meet beside the outer tree.
    stations_v = stations(20, 24, 0.5) + stations(24, BAY_END, 0.56)[1:]
    for j, (a, b) in enumerate(zip(stations_v, stations_v[1:])):

        def p(v, t):
            low = float(parking(WALL, v)) - 0.108
            high = deck(WALL, v)
            return (WALL, v, low + t * (high - low))

        for k in range(5):
            face = [p(a, k / 5), p(a, (k + 1) / 5), p(b, (k + 1) / 5), p(b, k / 5)]
            m.face(face, ('b8aa94', 'a89782', 'bcad95', 'b1a18b')[(j + 3 * k) % 4])
        h = deck(WALL, a)
        hh = deck(WALL, b)
        m.face(
            [
                (WALL, a, h + 0.03),
                (WALL + 0.19, a, h + 0.03),
                (WALL + 0.19, b, hh + 0.03),
                (WALL, b, hh + 0.03),
            ],
            'd7ccbc',
        )
        m.face([p(a, 1), (WALL, a, h + 0.03), (WALL, b, hh + 0.03), p(b, 1)], '9f9280')


def north_bays(m):
    """Extend the grass-block strip along the same gutter, not into the lane."""
    pavers = Mesh()
    vs = [19.75, 20, 22, 25, 27, 28, 31, BAY_END]
    us = sorted({*stations(NORTH, WALL, 0.8), -22.8, -22.14, -22.07})
    for a, b in zip(us, us[1:]):
        for c, d in zip(vs, vs[1:]):
            pts = [
                (w, v, float(parking(w, v)))
                for w, v in ((a, c), (b, c), (b, d), (a, d))
            ]
            uv = [((w - NORTH) / 0.21, (19.75 - v + 0.105) / 2.52) for w, v, _ in pts]
            for ii in ((0, 1, 2), (0, 2, 3)):
                pavers.face(
                    [pts[i] for i in ii], 'materialsGrassPaver', [uv[i] for i in ii]
                )
            if a == NORTH:
                p, q = pts[0], pts[-1]
                m.face([p, q, (*q[:2], q[2] - 0.13), (*p[:2], p[2] - 0.13)], '99988c')
            if c == vs[0]:
                p, q = pts[:2]
                m.face([q, p, (*p[:2], p[2] - 0.13), (*q[:2], q[2] - 0.13)], '99988c')
    # Alternating yellow and dark rubber stops at the back of each bay.
    for center in [13.423, 15.935, 18.42] + [21.01 + 2.52 * i for i in range(5)]:
        w = WALL - 0.87
        for i in range(-3, 4):
            v = center + i * 0.202
            z = float(parking(w, v)) if center >= 20 else 1.281
            m.box(w, v, z + 0.047, 0.147, 0.204, 0.108, 'd8a12f' if i % 2 else '393933')
    return pavers


def materials_front(frame):
    m = Mesh()
    granite(m)
    # Seat the existing broadleaves on the original soil below the grilles.
    roots = [
        local(x, n) for x, n in ((-465.6, -913.8), (-465.4, -887.2), (-467.5, -881.2))
    ]
    radius = 1.295
    m = open_tree_wells(m, [(w, v, 3 * radius / 7) for w, v in roots])
    retaining_wall(m)
    pavers = north_bays(m)
    for step in range(-5, 6):
        x, v = step * 2.28, 43.23
        stone_ball(m, x, v, deck(x, v) - 0.008)
    for w, v in roots:
        flush_grille(m, w, v, deck, radius, open_root=True)
    yield (
        'materials-plaza',
        '东门广场 · 花岗岩分带、挡车石与树篦',
        frame.place(m),
        'roads',
        {},
    )
    yield (
        'materials-bays',
        '北侧停车坪 · 植草砖与车位黄线',
        frame.place(pavers),
        'roads',
        {},
    )
