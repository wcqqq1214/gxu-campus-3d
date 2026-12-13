"""Surveyed frontages along the medical school lane and north of the lake."""

from math import cos, dist, pi, sin

from geometry import Mesh

COURT = 'relation/20510973'
GALLERY = 'way/1076517224'
SHED = 'way/1076517225'
HIP = 'way/1076517226'
PAIR = 'way/759191483'
IDS = {COURT, GALLERY, SHED, HIP, PAIR}


class Side(Mesh):
    """The viewer's right is +x, into the building is +y. Both rings use this convention."""

    def __init__(self, ring, edge, colors, detail):
        super().__init__()
        self.origin = ring[edge + 1]
        self.width = dist(self.origin, ring[edge])
        self.axis = tuple((a - b) / self.width for a, b in zip(ring[edge], self.origin))
        self.c = colors
        self.detail = detail

    def attach(self, result, label):
        a, b = self.origin
        u, v = self.axis
        self.v = [(a + x * u - y * v, b + x * v + y * u, h) for x, y, h in self.v]
        result.add_part(label, self)

    def panel(self, a, b, lo, hi, mat, y=0):
        if b > a and hi > lo:
            self.face([(a, y, lo), (b, y, lo), (b, y, hi), (a, y, hi)], self.c[mat])

    def row(
        self,
        a,
        b,
        lo,
        hi,
        openings,
        finish='white',
        *,
        y=0,
        frame='white',
        depth=0.16,
        door_depth=None,
    ):
        """Cut each opening through its own wall strip, returning the four reveals."""
        left = a
        for x, w, sill, head, lights in openings:
            l, r = x - w / 2, x + w / 2
            self.panel(left, l, lo, hi, finish, y)
            self.panel(l, r, lo, sill, finish, y)
            self.panel(l, r, head, hi, finish, y)
            left = r
            d = y + (depth if lights or door_depth is None else door_depth)
            front = [(l, y, sill), (r, y, sill), (r, y, head), (l, y, head)]
            back = [(u, d, h) for u, _, h in front]
            for k in range(4):
                self.face([front[k - 1], front[k], back[k], back[k - 1]], self.c[frame])
            self.face(back, self.c['shadeGlass' if lights else 'dormWindow'])
            if not lights:
                if self.detail:
                    self.panel(
                        r - 0.18, r - 0.125, sill + 0.86, sill + 1.14, 'metal', d - 0.05
                    )
                continue
            if self.detail or lights >= 4:
                for i in range(1, lights):
                    u = l + i * w / lights
                    self.panel(u - 0.032, u + 0.032, sill, head, frame, d - 0.049)
            if self.detail and head - sill > 1.35:
                h = head - min(0.48, (head - sill) * 0.27)
                self.panel(l, r, h - 0.038, h + 0.038, frame, d - 0.081)
        self.panel(left, b, lo, hi, finish, y)

    def apron(self, x, w, reach=2.05, bottom=-1.095):
        self.box(
            x,
            -reach / 2 + 0.04,
            (bottom + 0.075) / 2,
            w,
            reach + 0.08,
            0.075 - bottom,
            self.c['path'],
            bottom=False,
        )

    def vent(self, x, h, r):
        ring = [
            (x + r * cos(i * pi / 6), -0.042, h + r * sin(i * pi / 6))
            for i in range(12)
        ]
        self.face(ring, self.c['dormWindow'])
        if self.detail:
            self.panel(x - r * 0.8, x + r * 0.8, h - 0.025, h + 0.025, 'metal', -0.078)
            self.panel(x - 0.024, x + 0.024, h - r * 0.8, h + r * 0.8, 'metal', -0.112)


def flat_roof(b, out, c, finish, curb):
    cap = Mesh()
    poly = b['polygons'][0]
    h = b['height']
    pts = [(*p, h) for ring in poly for p in ring[:-1]]
    ids = b['roofTriangles'][0]
    for i in range(0, len(ids), 3):
        cap.face([pts[k] for k in ids[i : i + 3]], c[finish])
    # Miter both the outer parapet and the returns around the light well.
    for ring in poly:
        outer = ring[:-1]
        normals = [
            ((v - y) / dist((x, y), (u, v)), (x - u) / dist((x, y), (u, v)))
            for (x, y), (u, v) in zip(ring, ring[1:])
        ]
        inside = []
        for i, (x, y) in enumerate(outer):
            a, b0 = normals[i - 1]
            u, v = normals[i]
            k = 0.18 / (1 + a * u + b0 * v)
            inside.append((x + k * (a + u), y + k * (b0 + v)))
        for i, p in enumerate(outer):
            q = outer[i - 1]
            s, t = inside[i], inside[i - 1]
            for a, d in ((p, q), (t, s)):
                cap.face([(*a, h), (*d, h), (*d, h + curb), (*a, h + curb)], c['white'])
            cap.face(
                [(*p, h + curb), (*q, h + curb), (*t, h + curb), (*s, h + curb)],
                c['white'],
            )
    out.add_part('屋面 · 折线压顶', cap)


def porch(m, north):
    """Double-height corner under the last bay, open on two streets."""
    c = m.c
    w = m.width
    a = w - 4.3
    m.row(
        a,
        w,
        0.44,
        6.45,
        [(w - 2.15, 2.9, 0.475, 5.8, 4)],
        'stoneCool',
        y=4.1,
        depth=0.28,
    )
    m.panel(w - 3.6, w - 0.7, 2.91, 3.05, 'metal', 4.26)
    m.face([(a, 0, 0.44), (a, 4.1, 0.44), (a, 4.1, 6.45), (a, 0, 6.45)], c['white'])
    m.face([(a, 0, 6.45), (a, 4.1, 6.45), (w, 4.1, 6.45), (w, 0, 6.45)], c['stoneCool'])
    m.panel(a, w, 6.45, 6.6, 'track')
    m.box(w - 0.32, 0.30, 3.38, 0.52, 0.52, 6.3, c['white'])
    m.box(w - 2.15, 2.0, -0.29, 4.37, 4.31, 1.46, c['stone'], bottom=False)
    if north:
        # The lane drops by over 1.5 m to the north, but the west side
        # remains at -0.38 m. Face the descent towards the level ground.
        m.box(w - 2.15, -0.305, -0.5, 4.21, 0.33, 1.51, c['stoneCool'], bottom=False)
        for i in range(4):
            m.box(
                w + 0.18 + i * 0.31,
                2.19,
                -0.44 - 0.085 * i,
                0.32,
                3.52 - 0.024 * i,
                1.39 - 0.17 * i,
                c['stoneCool'],
                bottom=False,
            )
        return
    for i in range(4):
        m.box(
            w - 2.15,
            -0.31 - 0.31 * i,
            -0.44 - 0.085 * i,
            4.20 - 0.024 * i,
            0.32,
            1.39 - 0.17 * i,
            c['stoneCool'],
            bottom=False,
        )


def tiled_front(m, north):
    c = m.c
    w = m.width
    bays = 11 if north else 10
    pitch = (w - 4.3) / (bays - 1)
    lines = [i * pitch for i in range(bays)] + [w]
    m.panel(0, w - 4.3, -1, 0.30, 'dormWindow')
    for level in range(5):
        z = level * 3.3
        cells = []
        for i, (a, b) in enumerate(zip(lines, lines[1:])):
            if i == bays - 1 and level < 2:
                continue
            slit = north and i < 2 and level < 4
            cells.append(
                (
                    (a + b) / 2,
                    b - a - 0.52,
                    z + (1.59 if slit else 0.85),
                    z + (2.4 if slit else 2.76),
                    4,
                )
            )
        m.row(
            0,
            w - 4.3 if level < 2 else w,
            max(0.3, z),
            z + 3.3,
            cells,
            'white' if level == 4 else 'track',
        )
    for i, x in enumerate(lines):
        base = 6.42 if i == bays else 0.22
        m.box(
            min(w - 0.21, max(0.21, x)),
            -0.073,
            (base + 16.52) / 2,
            0.42,
            0.29,
            16.52 - base,
            c['white'],
        )
    m.box(w / 2, -0.105, 13.27, w + 0.09, 0.32, 0.27, c['white'])
    if north:
        for i in range(2, 8):
            m.vent((i + 0.5) * pitch, 3.56, 0.225)
        # Continue the paved strip up to the corner steps. The upper storeys
        # carry a few projecting metal racks, not a second gallery.
        m.apron(w / 2, w - 0.23, 1.85, bottom=-2.16)
        if m.detail:
            for i in range(2, bays - 1):
                left, right = lines[i] + 0.26, lines[i + 1] - 0.26
                for k in range(1, 7):
                    m.panel(
                        left, right, 0.85 + 0.26 * k, 0.88 + 0.26 * k, 'metal', 0.034
                    )
            for i, floor in ((2, 2), (3, 2), (5, 3), (9, 2), (10, 3)):
                x = (lines[i] + lines[i + 1]) / 2
                h = floor * 3.3 + 0.56
                m.box(x, -0.42, h, 1.65, 0.07, 0.07, c['dormWindow'])
                for dx in (-0.75, 0.75):
                    m.box(x + dx, -0.2, h, 0.052, 0.45, 0.095, c['dormWindow'])
    porch(m, north)


def court(b, out, c, detail):
    ring, well = b['polygons'][0]
    for i, title in [(8, '北街'), (2, '南翼')]:
        m = Side(ring, i, c, detail)
        tiled_front(m, i == 8)
        m.attach(out, title + ' · 橙砖窗带与架空角厅')
    for i, title in [(7, '西北'), (1, '东南'), (9, '东北'), (3, '西南')]:
        m = Side(ring, i, c, detail)
        w = m.width
        start = 4.1 if i in (7, 1) else 0
        m.panel(start, w, -1, 0.31, 'dormWindow')
        if i == 9:
            for j in range(5):
                z = j * 3.3
                m.row(
                    0,
                    w,
                    max(0.31, z),
                    z + 3.3,
                    [(x, 1.64, z + 1.59, z + 2.38, 3) for x in (5.3, 10.9)],
                )
            if detail:
                for j in (1, 2, 3):
                    m.box(8.2, -0.22, 3.3 * j + 1.9, 0.99, 0.48, 0.72, c['paleRoof'])
                    m.panel(7.81, 8.59, 3.3 * j + 1.65, 3.3 * j + 2.15, 'metal', -0.48)
        else:
            count = 5 if i == 7 else 3
            m.row(
                start,
                w,
                0.31,
                6.45,
                [(start + 1.4 + 1.84 * k, 1.05, 1.1, 2.74, 2) for k in range(count)],
            )
            m.panel(0, w, 6.45, 16.5, 'white')
            if i == 7:
                m.box(w - 2.45, -0.075, 1.28, 4.25, 0.2, 1.83, c['stone'])
                m.panel(w - 4.32, w - 0.58, 0.58, 1.98, 'dormRose', -0.21)
        m.attach(out, title + ' · 白砖山墙')
    for boundary, indices, label in [
        (ring, (0, 4, 5, 6), '翼间'),
        (well, range(6), '内院'),
    ]:
        walls = Mesh()
        for i in indices:
            m = Side(boundary, i, c, detail)
            w = m.width
            n = max(1, round(w / 3.55))
            m.panel(0, w, -0.72, 0.28, 'stoneCool')
            for j in range(5):
                z = j * 3.3
                cells = [
                    ((k + 0.5) * w / n, min(w / n - 0.85, 2.18), z + 0.99, z + 2.68, 2)
                    for k in range(n)
                ]
                if not j and (
                    (boundary is well and i == 4) or (boundary is ring and i == 5)
                ):
                    cells[n // 2] = (cells[n // 2][0], 1.65, 0.28, 2.71, 0)
                m.row(
                    0,
                    w,
                    max(0.28, z),
                    z + 3.3,
                    cells,
                    'white' if i % 2 else 'tenTrim',
                    frame='metal',
                )
            m.attach(walls, label)
        out.add_part(label + ' · 连桥与采光窗', walls)
    flat_roof(b, out, c, 'paleRoof', 0.34)
    roof = Side(ring, 2, c, detail)
    for x, y, w, d in [
        (13.4, 30.3, 3.55, 8.2),
        (34.1, 8.3, 6.3, 5.4),
        (16, 12, 3.8, 2.8),
    ]:
        roof.box(x, y, 16.88, w, d, 0.86, c['stoneCool'], bottom=False)
        roof.box(x, y, 17.34, w + 0.32, d + 0.31, 0.13, c['slate'])
    for x in (18.9, 34.6):
        roof.box(x, 25.8, 16.59, 0.24, 16.5, 0.24, c['dormConcrete'], bottom=False)
    roof.attach(out, '屋顶 · 梯间与分隔墙')


def railing(m, a, b, z, posts):
    for t in (0.34, 0.62, 0.91) if m.detail else (0.46, 0.91):
        m.box((a + b) / 2, 0.085, z + t, b - a, 0.077, 0.069, m.c['dormWindow'])
    for i in range(posts + 1):
        x = a + 0.065 + (b - a - 0.13) * i / posts
        m.box(x, 0.09, z + 0.44, 0.082, 0.106, 0.94, m.c['dormWindow'])


def flights(m):
    """Dogleg at the east end. Sloping soffits are continuous between landings."""
    w = m.width
    c = m.c
    for floor in range(3):
        base = 0.15 + floor * 3.3
        m.box(w - 1.43, 5.68, base + 1.54, 2.9, 1.48, 0.22, c['white'])
        for flight in range(2):
            x = w - 1.42 * (1 + flight)
            y = 1.73 if not flight else 4.94
            step = (1 if not flight else -1) * 3.21 / 10
            h = base + flight * 1.65
            for i in range(10):
                t = y + i * step
                z = h + i * 0.165
                m.face(
                    [
                        (x, t, z),
                        (x + 1.4, t, z),
                        (x + 1.4, t, z + 0.165),
                        (x, t, z + 0.165),
                    ][:: 1 - 2 * flight],
                    c['stoneCool'],
                )
                m.face(
                    [
                        (x, t, z + 0.165),
                        (x + 1.4, t, z + 0.165),
                        (x + 1.4, t + step, z + 0.165),
                        (x, t + step, z + 0.165),
                    ][:: 1 - 2 * flight],
                    c['path'],
                )
            end = y + 10 * step
            for u in (x, x + 1.4):
                m.face(
                    [
                        (u, y, h - 0.16),
                        (u, end, h + 1.49),
                        (u, end, h + 1.81),
                        (u, y, h + 0.16),
                    ][:: 1 if (u == x) == bool(flight) else -1],
                    c['white'],
                )
            m.face(
                [
                    (x, y, h - 0.16),
                    (x, end, h + 1.49),
                    (x + 1.4, end, h + 1.49),
                    (x + 1.4, y, h - 0.16),
                ][:: 1 - 2 * flight],
                c['stoneCool'],
            )
            u = x + 1.34
            for t in (0.52, 1.0):
                m.line((u, y, h + t), (u, end, h + t + 1.65), 0.047, c['dormWindow'], 4)
            for j in range(4):
                m.box(
                    u,
                    y + step * (0.2 + 3.2 * j),
                    h + 0.49 + 0.528 * j,
                    0.075,
                    0.075,
                    1.07,
                    c['dormWindow'],
                )
        for t in (0.52, 1.0):
            m.box(w - 0.08, 5.65, base + 1.65 + t, 0.093, 1.54, 0.076, c['dormWindow'])
        m.box(w - 0.08, 6.35, base + 2.12, 0.087, 0.084, 1.1, c['dormWindow'])


def gallery(b, out, c, detail):
    ring = b['polygons'][0][0]
    m = Side(ring, 0, c, detail)
    w = m.width
    a, d = 18.6, 29.9
    for left, right, count in [(0, a, 5), (d, w - 2.86, 9)]:
        pitch = (right - left) / count
        end = w if left == d else a
        for j in range(4):
            z = 0.15 + j * 3.3
            cells = []
            for i in range(count):
                x = left + pitch * i
                cells.extend(
                    [
                        (x + 0.74, 0.94, z + 0.034, z + 2.48, 0),
                        (x + pitch * 0.68, 1.62, z + 0.85, z + 2.49, 3),
                    ]
                )
            m.row(left, right, z, z + 3.15, cells, y=1.7)
            m.box(
                (left + end) / 2,
                0.84,
                z - 0.145,
                end - left,
                1.78,
                0.29,
                c['white'] if j else c['stoneCool'],
            )
            rail_end = end - 2.86 if not j and left == d else end
            railing(m, left + 0.025, rail_end - 0.025, z, count * (2 if detail else 1))
            if detail and j:
                for k in range(1, count):
                    m.box(
                        left + pitch * k, 0.88, z - 0.36, 0.15, 1.72, 0.2, c['tenTrim']
                    )
        m.panel(left, end, -0.95, -0.14, 'dormConcrete', -0.05)
        x = 0 if left == 0 else w
        sign = -1 if not x else 1
        m.face(
            [(x, -0.05, -0.95), (x, 1.73, -0.95), (x, 1.73, -0.14), (x, -0.05, -0.14)][
                ::sign
            ],
            c['dormConcrete'],
        )
        if left == d:
            m.box(w - 2.97, 1.78, 6.55, 0.27, 0.3, 13.15, c['white'])
    m.attach(out, '南廊 · 分户门窗与四层黑栏杆')
    m = Side(ring, 0, c, detail)
    flights(m)
    m.face(
        [
            (w - 2.86, 1.7, -0.83),
            (w - 2.86, 6.46, -0.83),
            (w - 2.86, 6.46, 13.2),
            (w - 2.86, 1.7, 13.2),
        ],
        c['white'],
    )
    m.panel(w - 2.86, w, -0.86, 13.2, 'tenTrim', 6.46)
    m.box(w - 1.35, 0.18, 6.58, 0.28, 0.29, 13.23, c['white'])
    for j in range(1, 4):
        z = 0.15 + 3.3 * j
        for h in (0.35, 0.63, 0.91):
            m.box(w - 0.06, 0.82, z + h, 0.086, 1.52, 0.078, c['dormWindow'])
        m.box(w - 0.06, 1.53, z + 0.44, 0.11, 0.109, 0.96, c['dormWindow'])
    m.attach(out, '东端 · 折返梯与半平台')
    m = Side(ring, 0, c, detail)
    mid = (a + d) / 2
    m.row(
        a,
        d,
        0.15,
        3.45,
        [
            (a + 2.18, 2.93, 0.86, 2.8, 4),
            (mid, 2.54, 0.19, 2.94, 0),
            (d - 2.18, 2.93, 0.86, 2.8, 4),
        ],
        'metal',
        y=0.48,
        door_depth=2.65,
    )
    m.box(mid, -0.28, 3.32, d - a + 0.81, 1.75, 0.54, c['metal'])
    m.box(mid, -0.45, -0.439, d - a + 0.52, 2.04, 1.13, c['path'], bottom=False)
    for x in (a + 0.1, d - 0.1):
        m.box(x, 0.33, 1.63, 0.24, 2.26, 3.13, c['metal'])
    lines = [a, a + 1.97, a + 3.94, a + 5.91, a + 7.88, d]
    for j in range(1, 4):
        z = 0.15 + 3.3 * j
        m.row(
            a,
            d,
            z,
            z + 3.15 if j == 3 else z + 3.3,
            [
                ((x + y) / 2, y - x - 0.24, z + 0.67, z + 2.67, 2 if y - x < 3 else 4)
                for x, y in zip(lines, lines[1:])
            ],
            'metal',
            y=0.18,
        )
    for x in lines:
        m.box(x, 0.07, 8.43, 0.3, 0.62, 9.72, c['white'])
    for x, sign in ((a + 0.036, -1), (d - 0.036, 1)):
        m.face(
            [(x, 0.18, 3.45), (x, 1.7, 3.45), (x, 1.7, 13.2), (x, 0.18, 13.2)][::sign],
            c['white'],
        )
    for j in (1, 2, 3):
        m.box(a + 0.93, -0.16, j * 3.3 + 0.56, 0.92, 0.74, 0.57, c['paleRoof'])
        m.panel(
            a + 0.57, a + 1.29, j * 3.3 + 0.4, j * 3.3 + 0.76, 'dormConcrete', -0.56
        )
    m.attach(out, '入口 · 凹厅与不等宽竖窗')
    m = Side(ring, 2, c, detail)
    m.panel(0, w, -1, 0.31, 'dormConcrete')
    for j in range(4):
        z = 3.3 * j
        cells = [((i + 0.5) * w / 18, 2.08, z + 0.97, z + 2.66, 3) for i in range(18)]
        if not j:
            cells[9] = (cells[9][0], 1.64, 0.31, 2.72, 0)
        m.row(0, w, max(z, 0.31), z + 3.3, cells, frame='metal')
    m.apron(w / 2 + 1.32, 5.36)
    m.box(w / 2 + 1.82, -0.31, -0.23, 2.34, 0.76, 0.99, c['stone'], bottom=False)
    m.attach(out, '北墙 · 连排窗与后门')
    for i, label in [(1, '西'), (3, '东')]:
        m = Side(ring, i, c, detail)
        left, right = (0, m.width - 1.7) if i == 1 else (6.46, m.width)
        m.panel(left, right, -0.92, 13.2, 'white')
        m.attach(out, label + '山墙')
    m = Side(ring, 0, c, detail)
    m.box(w / 2, 4.27, 13.076, w + 0.58, 9.95, 0.19, c['white'])
    m.box(w / 2, 4.29, 13.17, w + 0.67, 10.05, 0.06, c['dormCollector'])
    m.box(mid, 0.19, 13.33, d - a + 0.42, 1.12, 0.41, c['paleRoof'])
    for x in (a + 0.12, d - 0.12):
        m.box(x, 4.75, 13.32, 0.23, 8.23, 0.32, c['white'])
    m.attach(out, '长檐 · 中段抬高')


def shed(b, out, c, detail):
    ring = b['polygons'][0][0]
    m = Side(ring, 0, c, detail)
    w = m.width
    depth = dist(ring[1], ring[2])
    # The blue-edged barrel runs east-west. Its shoulders meet the catalogue datum.
    profile = [
        (-0.35, 5.68),
        (0, 5.8),
        (depth / 6, 6.28),
        (depth / 3, 6.6),
        (depth / 2, 6.71),
        (2 * depth / 3, 6.6),
        (5 * depth / 6, 6.28),
        (depth, 5.8),
        (depth + 0.35, 5.68),
    ]
    for (y, h), (v, k) in zip(profile, profile[1:]):
        m.face(
            [(-0.27, y, h), (w + 0.27, y, h), (w + 0.27, v, k), (-0.27, v, k)],
            c['dormConcrete'],
        )
        for x, sign in ((-0.27, -1), (w + 0.27, 1)):
            m.face(
                [(x, y, h - 0.21), (x, v, k - 0.21), (x, v, k), (x, y, h)][::sign],
                c['blueRoof'],
            )
    for y, sign in [(-0.35, 1), (depth + 0.35, -1)]:
        m.face(
            [
                (-0.27, y, 5.47),
                (w + 0.27, y, 5.47),
                (w + 0.27, y, 5.68),
                (-0.27, y, 5.68),
            ][::sign],
            c['blueRoof'],
        )
    if detail:
        for i in range(1, 17):
            x = w * i / 17
            for (y, h), (v, k) in zip(profile, profile[1:]):
                m.face(
                    [
                        (x - 0.035, y, h + 0.033),
                        (x + 0.035, y, h + 0.033),
                        (x + 0.035, v, k + 0.033),
                        (x - 0.035, v, k + 0.033),
                    ],
                    c['metal'],
                )
    m.attach(out, '弧形屋盖 · 金属咬缝与蓝封边')
    for i, label in [(1, '西'), (3, '东')]:
        m = Side(ring, i, c, detail)
        m.panel(0, m.width, -0.95, 1.48, 'dormConcrete')
        m.row(
            0,
            m.width,
            1.48,
            5.49,
            [(1.77, 1.58, 1.55, 3.28, 2), (m.width - 1.77, 1.58, 1.55, 3.28, 2)],
            'white',
            frame='metal',
        )
        for (x, h), (v, k) in zip(profile[1:-2], profile[2:-1]):
            m.face([(x, 0, 5.49), (v, 0, 5.49), (v, 0, k), (x, 0, h)], c['white'])
        for x in (3.1, 6.6, 10.1):
            m.vent(x, 4.23, 0.14)
        if i == 1:
            m.box(
                m.width / 2, -1.12, 0.89, 8.77, 2.32, 3.4, c['stoneCool'], bottom=False
            )
            m.box(m.width / 2, -1.19, 2.63, 9.02, 2.53, 0.13, c['slate'])
            m.panel(5.8, 6.89, 0.13, 2.19, 'dormWindow', -2.32)
        m.attach(out, label + '端 · 圆风口与矮窗')
    m = Side(ring, 2, c, detail)
    m.panel(0, w, -0.9, 1.46, 'dormConcrete')
    m.row(
        0,
        w,
        1.46,
        5.8,
        [(2 + 4 * i, 1.88, 1.55, 3.22, 2) for i in range(6)],
        frame='metal',
    )
    m.attach(out, '背街采光面')
    m = Side(ring, 0, c, detail)
    a, r = 9.05, 13.55
    for l, u, xs in [(0, a, [3.9]), (r, w, [16.1, 21.83])]:
        m.panel(l, u, -0.95, 2.37, 'dormConcrete')
        m.row(l, u, 2.37, 5.8, [(x, 1.71, 2.37, 4.18, 2) for x in xs], frame='metal')
    m.panel(a, r, 4.83, 5.8, 'white')
    m.panel(a, r, -1, 1.53, 'dormConcrete')
    m.panel(a, r, 1.53, 4.83, 'dormWindow', 3.6)
    for x, sign in ((a, 1), (r, -1)):
        m.face(
            [(x, 0, 1.53), (x, 3.6, 1.53), (x, 3.6, 4.83), (x, 0, 4.83)][::sign],
            c['stoneCool'],
        )
        u = x - sign * 0.95
        m.box((x + u) / 2, -1.02, 3.2, 0.093, 2.27, 3.32, c['blueRoof'], -sign * 0.436)
        if detail:
            for h in (1.65, 3.21, 4.77):
                m.box(
                    (x + u) / 2,
                    -1.02,
                    h,
                    0.132,
                    2.21,
                    0.069,
                    c['tentBlue'],
                    -sign * 0.436,
                )
    m.face([(a, 0, 4.83), (a, 3.6, 4.83), (r, 3.6, 4.83), (r, 0, 4.83)], c['metal'])
    m.box((a + r) / 2, 1.13, 0.395, r - a + 0.09, 5.02, 2.27, c['stone'])
    m.box((a + r) / 2, -0.37, 4.91, r - a + 0.6, 0.85, 0.11, c['slate'])
    m.apron((a + r) / 2, 6.08, 2.44)
    for x in (0.22, w - 0.22, 18.04):
        m.box(x, -0.1, 3.36, 0.14, 0.24, 4.62, c['paleRoof'])
    if detail:
        for j in range(1, 56):
            x = j * w / 56
            bottom = (
                4.98
                if a - 0.1 < x < r + 0.1
                else 4.21
                if min(abs(x - p) for p in (3.9, 16.1, 21.83)) < 0.92
                else 2.4
            )
            m.box(
                x,
                -0.014,
                (bottom + 5.65) / 2,
                0.041,
                0.062,
                5.65 - bottom,
                c['paleRoof'],
            )
    m.attach(out, '南侧 · 高台、开启双扇与压型板')


def hip(b, out, c, detail):
    ring = b['polygons'][0][0]
    for i, name in enumerate(('南', '西', '北', '东')):
        m = Side(ring, i, c, detail)
        w = m.width
        m.panel(0, w, -0.98, 0.37 if not i else 0.75, 'dormWindow')
        if not i:
            for a, r in [(0, 10.1), (11.9, 12.98), (14.78, w)]:
                m.panel(a, r, 0.37, 0.75, 'dormWindow')
        m.panel(0, w, 3.1, 3.33, 'white')
        low = (
            [(4.54, 3.04, 2.02, 2.76, 4), (8.04, 3.03, 2.02, 2.76, 4)]
            if i in (0, 2)
            else []
        )
        high = (
            [(4.6, 3.02, 4.68, 5.41, 4), (8.18, 3.02, 4.68, 5.41, 4)]
            if i in (0, 2)
            else []
        )
        if i == 0:
            for x in [11.0, 13.88]:
                low.append((x, 1.8, 0.37, 2.62, 0))
                m.box(x, 0.036, 1.49, 1.77, 0.11, 2.23, c['metal'])
                m.panel(x - 0.02, x + 0.02, 0.39, 2.59, 'dormWindow', -0.049)
                if detail:
                    for s in (-1, 1):
                        m.box(
                            x + s * 0.118,
                            -0.061,
                            1.36,
                            0.039,
                            0.106,
                            0.27,
                            c['dormWindow'],
                        )
            m.box(12.29, -0.73, 3.012, 6.61, 1.58, 0.14, c['tenWall'])
            # The bank rises past the east jamb. End the stone just beyond
            # the door and pitch the approach east of the level west landing.
            m.box(12.1725, -0.71, -0.36, 5.475, 1.49, 1.42, c['stone'], bottom=False)
            profile = [(4.35, 0.075), (8.05, 0.075), (14.68, 0.33)]
            for (a, h), (r, k) in zip(profile, profile[1:]):
                m.face(
                    [(a, -2.21, h), (r, -2.21, k), (r, 0.08, k), (a, 0.08, h)],
                    c['path'],
                )
                for y, sign in ((-2.21, 1), (0.08, -1)):
                    m.face(
                        [(a, y, -1.095), (r, y, -1.095), (r, y, k), (a, y, h)][::sign],
                        c['path'],
                    )
            for (u, h), sign in ((profile[0], -1), (profile[-1], 1)):
                m.face(
                    [
                        (u, -2.21, -1.095),
                        (u, 0.08, -1.095),
                        (u, 0.08, h),
                        (u, -2.21, h),
                    ][::sign],
                    c['path'],
                )
        m.row(0, w, 0.75, 3.1, low, 'tenWall', frame='dormWindow')
        m.row(0, w, 3.33, 5.78, high, 'tenWall', frame='dormWindow')
        if detail and i in (1, 3):
            m.box(w - 0.17, -0.036, 3.06, 0.09, 0.118, 5.3, c['white'])
        m.attach(out, name + '面 · 横腰线与深色勒脚')
    m = Side(ring, 0, c, detail)
    w = m.width
    d = dist(ring[1], ring[2])
    m.box(w / 2, d / 2, 5.76, w + 1.22, d + 1.22, 0.23, c['white'])

    def corners(t, h):
        return [(t, t, h), (w - t, t, h), (w - t, d - t, h), (t, d - t, h)]

    # Four short slopes surrounding the flat centre visible from overhead.
    def slope(t):
        return corners(-0.65 + 1.76 * t, 5.87 + 0.73 * t)

    l, r = slope(0), slope(1)
    for i in range(4):
        m.face([l[i - 1], l[i], r[i], r[i - 1]], c['lodgePlaster'])
        if detail:
            for j in range(1, 6):
                line = slope(j / 6)
                m.line(line[i - 1], line[i], 0.027, c['lodgeRoof'], 4)
    m.face(corners(1.11, 6.6), c['paleRoof'])
    m.attach(out, '四坡瓦檐与平顶')


def pair(b, out, c, detail):
    ring = b['polygons'][0][0]
    # Six visible storeys, including the white attic band, within the fixed height.
    for i, label in [
        (1, '东北'),
        (7, '西北'),
        (3, '东南'),
        (5, '西南'),
        (0, '北错口'),
        (4, '南错口'),
        (2, '东'),
        (6, '西'),
    ]:
        m = Side(ring, i, c, detail)
        w = m.width
        x = w / 2
        front = i in (1, 7)
        # At the NE stair the road reaches world +0.362 m (datum -0.82).
        # Raise the portal and the first stair window sill, keeping the
        # foundation toes and the other wing on their original levels.
        lift = 1.03 if i == 1 else 0
        m.panel(0, w, -0.87, 0.6, 'dormBrickClay')
        for j in range(6):
            z = 0.6 + j * 2.65
            raised_bay = lift and j < 2
            if not raised_bay:
                m.panel(0, w, z + 2.49, z + 2.65, 'white')
            cells = []
            if front:
                cells = [
                    (1.4, 1.41, z + 0.56, z + 2.16, 2),
                    (x - 3.13, 3.23, z + 0.65, z + 2.39, 3),
                    (
                        x,
                        1.86,
                        z if j else 0.675,
                        z + 1.59 if j else 2.41,
                        2 if j else 0,
                    ),
                    (x + 3.13, 3.23, z + 0.65, z + 2.39, 3),
                    (w - 1.4, 1.41, z + 0.56, z + 2.16, 2),
                ]
                for u in (1.4, w - 1.4):
                    # Only the outer ground-floor surround meets the road edge.
                    tight = i == 1 and not j and u == 1.4
                    for s in (-1, 1):
                        m.box(
                            u + s * 0.769,
                            0.004 if tight else -0.068,
                            z + 1.36,
                            0.14,
                            0.068 if tight else 0.21,
                            1.83,
                            c['white'],
                        )
                        m.box(
                            u,
                            -0.003 if tight and s == -1 else -0.079,
                            z + 1.36 + s * 0.86,
                            1.43,
                            0.078 if tight and s == -1 else 0.23,
                            0.125,
                            c['white'],
                        )
                if detail:
                    for u in (x - 3.13, x + 3.13):
                        for k in range(-6, 7):
                            t = u + k * 0.24
                            m.panel(
                                t - 0.019, t + 0.019, z + 0.65, z + 2.39, 'metal', 0.045
                            )
                        m.panel(
                            u - 1.614, u + 1.614, z + 1.65, z + 1.703, 'metal', 0.019
                        )
            elif i in (3, 5):
                cells = [
                    ((k + 0.5) * w / 5, 2.23, z + 0.55, z + 2.2, 3) for k in range(5)
                ]
                if i == 5 and not j:
                    cells[2] = (x, 1.86, z, 2.92, 0)
            elif i in (0, 4):
                cells = [(w * 0.5, 0.81, z + 1.23, z + 2.20, 2)]
            if raised_bay:
                left, right = x - 1.19, x + 1.19
                for a, end, windows in ((0, left, cells[:2]), (right, w, cells[3:])):
                    m.row(
                        a,
                        end,
                        z,
                        z + 2.49,
                        windows,
                        'dormRose',
                        frame='huicuiFrame',
                        depth=0.31,
                    )
                    m.panel(a, end, z + 2.49, z + 2.65, 'white')
                _, width, sill, head, lights = cells[2]
                top = z + 2.49 if j else z + 2.49 + lift
                m.row(
                    left,
                    right,
                    z + lift if j else z,
                    top,
                    [
                        (
                            x,
                            width,
                            sill + lift + (0.10 if j else 0),
                            head if j else head + lift,
                            lights,
                        )
                    ],
                    'dormRose',
                    frame='huicuiFrame',
                    depth=0.31,
                )
                m.panel(left, right, top, top + 0.16, 'white')
                continue
            m.row(
                0,
                w,
                z,
                z + 2.49,
                cells,
                'white' if j == 5 else 'dormRose',
                frame='huicuiFrame',
                depth=0.31 if front else 0.16,
            )
        if front:
            m.box(x, -0.84, 3.07 + lift, 3.23, 1.82, 0.38, c['white'])
            m.box(
                x,
                -0.45,
                -0.1 + lift / 2,
                2.41,
                1.05,
                1.48 + lift,
                c['stoneCool'],
                bottom=False,
            )
            for j in range(3):
                m.box(
                    x,
                    -1.13 - j * 0.31,
                    -0.21 - j * 0.068 + lift / 2,
                    2.35 - j * 0.055,
                    0.32,
                    1.43 - j * 0.14 + lift,
                    c['stone'],
                    bottom=False,
                )
            rail = 1.04 if lift else 1.14
            for s in (-1, 1):
                m.box(x + s * 0.96, -0.1, 1.78 + lift, 0.11, 0.22, 2.37, c['wood'])
                m.line(
                    (x + s * rail, -0.82, 1.47 + lift),
                    (x + s * rail, -1.86, 1.06 + lift),
                    0.048,
                    c['metal'],
                    4,
                )
                for y, h in ((-0.84, 1.46), (-1.80, 1.09)):
                    m.box(
                        x + s * rail, y, h - 0.48 + lift, 0.071, 0.067, 1.02, c['metal']
                    )
            if detail:
                for j in range(-6, 7):
                    m.panel(
                        x + j * 0.137 - 0.022,
                        x + j * 0.137 + 0.022,
                        0.65 + lift,
                        3.01 + lift,
                        'metal',
                        0.085,
                    )
            m.box(x, 0.47, 16.84, 3.51, 1.43, 0.99, c['white'])
            m.panel(x - 0.97, x + 0.97, 16.24, 16.94, 'dormRose', -0.28)
            m.box(x, 3.14, 16.83, 3.14, 4.51, 0.79, c['dormConcrete'])
            m.box(x, 3.07, 17.26, 3.37, 4.67, 0.14, c['paleRoof'])
        elif i in (3, 5):
            m.box(x, -0.18, 3.17, w * 0.67, 0.51, 0.16, c['white'])
            if i == 5:
                m.apron(x, 3.41)
                m.box(x, -0.38, 0.294, 2.6, 0.93, 0.58, c['stoneCool'], bottom=False)
                m.box(x, -0.97, 0.197, 2.48, 0.31, 0.39, c['stone'], bottom=False)
                m.box(x, -0.57, 3.28, 3.14, 1.34, 0.17, c['white'])
            for j in range(1, 6):
                m.box(x, -0.285, 0.97 + 2.65 * j, w * 0.69, 0.69, 0.137, c['white'])
                if detail:
                    for s in (-1, 1):
                        m.box(
                            x + s * w * 0.29,
                            -0.24,
                            1.36 + 2.65 * j,
                            0.91,
                            0.52,
                            0.73,
                            c['paleRoof'],
                        )
        m.attach(out, label + ' · 双翼窗墙')
    flat_roof(b, out, c, 'dormConcrete', 0.31)


def build(b, z, colors, detail) -> Mesh:
    result = Mesh()
    builders = {COURT: court, GALLERY: gallery, SHED: shed, HIP: hip, PAIR: pair}
    builders[b['id']](b, result, colors, detail)
    result.v = [(x, y, z + h) for x, y, h in result.v]
    return result
