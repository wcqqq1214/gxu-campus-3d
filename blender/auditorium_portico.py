"""Southern entry of the original Yucai School hall.

The 2025 repair bulletin (ghjjc.gxu.edu.cn/info/1011/3543.htm) shows
the red transoms, reliefs and grey granite. In the graduation photograph
published by China News on 17 April 2026, eight risers can be followed
at the left edge. Step depth, joints and relief profiles are estimates.

Work in local coordinates. Y=0 is the mapped south edge, Z=0 the threshold.
"""

import math

from geometry import Mesh

TOE = 1.292
STEPS = 8
RISE = 0.165
GOING = 0.424
PLAZA_EDGE = -4.5
WALL = 2.06
SPAN = 16.3


class Portico:
    def __init__(self, body, axis, south, colors, detail):
        self.body = body
        self.origin = (axis, south, TOE + STEPS * RISE)
        self.detail = detail
        self.wall = colors['auditoriumGranite']
        self.light = colors['auditoriumAshlar']
        self.frame = colors['auditoriumFrame']
        self.joint = colors['auditoriumBase']
        self.shadow = colors['auditoriumFlat']
        self.bright = colors['auditoriumIvory']
        self.stone = colors['auditoriumStone']
        self.brass = colors['auditoriumBrass']
        self.glass = colors['glass']
        self.m = Mesh()

    def finish(self, name):
        x, y, z = self.origin
        self.m.v = [(x + u, y + v, z + h) for u, v, h in self.m.v]
        self.body.add_part(name, self.m)
        self.m = Mesh()

    def block(self, x, left, right, bottom, top, width, mat):
        self.m.box(
            x,
            (left + right) / 2,
            (bottom + top) / 2,
            width,
            right - left,
            top - bottom,
            mat,
        )

    def face(self, x0, x1, y, z0, z1, mat):
        self.m.face([(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], mat)

    def flight(self, base):
        """Lay out the same eight risers at both levels of detail."""
        m = self.m
        width = SPAN
        m.box(
            0,
            (WALL + PLAZA_EDGE) / 2,
            (base - STEPS * RISE) / 2,
            2 * width,
            WALL - PLAZA_EDGE,
            -STEPS * RISE - base,
            self.joint,
            bottom=False,
        )
        for i in range(STEPS):
            front = PLAZA_EDGE + i * GOING
            back = front + GOING if i + 1 < STEPS else WALL
            top = (i + 1 - STEPS) * RISE
            mat = self.light if i + 1 == STEPS else self.wall
            if not self.detail:
                self.face(-width, width, front, top - RISE, top, self.joint)
                m.face(
                    [
                        (-width, front, top),
                        (width, front, top),
                        (width, back, top),
                        (-width, back, top),
                    ],
                    mat,
                )
            else:
                # Alternating full and half stones. Narrow vertical joints
                # continue across the tread and up the face of the nosing.
                n = 29
                cut = (
                    [-width]
                    + [
                        width * (2 * (k + (i % 2) * 0.5) / n - 1)
                        for k in range(0 if i % 2 else 1, n)
                    ]
                    + [width]
                )
                edge = top - 0.032
                self.face(-width, width, front, top - RISE, edge, self.joint)
                self.block(
                    0, front - 0.019, front + 0.014, edge, top, 2 * width, self.light
                )
                for k, (a, b) in enumerate(zip(cut, cut[1:])):
                    y = front + 0.014

                    def flag(x0, x1, y0, y1, finish):
                        m.face(
                            [
                                (x0, y0, top),
                                (x1, y0, top),
                                (x1, y1, top),
                                (x0, y1, top),
                            ],
                            finish,
                        )

                    end = b if k == len(cut) - 2 else b - 0.009
                    strips = 6 if i + 1 == STEPS else 1
                    for r in range(strips):
                        y0 = y + (back - y) * r / strips
                        y1 = y + (back - y) * (r + 1) / strips
                        if r:
                            flag(a, end, y0, y0 + 0.009, self.joint)
                            y0 += 0.009
                        flag(a, end, y0, y1, mat)
                    if end != b:
                        flag(end, b, y, back, self.joint)
                        self.face(end, b, front - 0.003, top - RISE, edge, self.shadow)
            for side in (-1, 1):
                x = side * width
                profile = [
                    (x, front, -STEPS * RISE),
                    (x, back, -STEPS * RISE),
                    (x, back, top),
                    (x, front, top),
                ]
                m.face(profile if side > 0 else profile[::-1], self.joint)
        if self.detail:
            self.cheeks(base, width)
        self.finish('01 · 八级花岗岩与门前平台')

    def cheeks(self, base, width):
        """Coursed granite on the ends of the stair overlooking each garden."""
        for side in (-1, 1):
            # Four courses below the terrace, then the eight stepped edges.
            for k in range(-4, STEPS):
                a = PLAZA_EDGE + max(0, k) * GOING
                h1 = (k + 1 - STEPS) * RISE
                h0 = h1 - RISE
                if k < 0:
                    h0 = -STEPS * RISE + k * 0.254
                    h1 = h0 + 0.254
                if h1 < base:
                    continue
                n = math.ceil((WALL - a) / 0.914)
                for j in range(n):
                    lo = a + (WALL - a) * j / n + 0.006
                    hi = a + (WALL - a) * (j + 1) / n - 0.006
                    pale = k < 0 or j == 0 or k + 1 == STEPS
                    self.block(
                        side * (width + 0.021),
                        lo,
                        hi,
                        max(h0, base) + 0.004,
                        h1 - 0.005,
                        0.064,
                        self.wall if not pale else self.light,
                    )

    def case(self, x, width, h0, h1, door=False):
        """Tall upper pane and two operable leaves in a deep reveal."""
        w = WALL
        # Toplight above the paired leaves. Set both sashes behind the
        # stonework, leaving the sides of the opening visible in raking light.
        lintel = h1 - (0.54 if door else 0.421)
        if not self.detail:
            # The distant silhouette keeps the glass and dark transoms.
            # Model the recessed timber sections only in the close asset.
            a, b = x - width / 2, x + width / 2
            self.face(a, b, w + 0.14, h0, h1, self.frame)
            for low, high in (
                (h0 + (0.64 if door else 0.072), lintel - 0.043),
                (lintel + 0.043, h1 - 0.08),
            ):
                self.face(a + 0.087, b - 0.087, w + 0.114, low, high, self.glass)
            self.face(x - 0.04, x + 0.04, w + 0.087, h0, lintel, self.frame)
            return
        self.face(x - width / 2, x + width / 2, w + 0.114, h0, h1, self.glass)
        for j in (-1, 1):
            t = x + j * (width / 2 - 0.045)
            self.block(t, w + 0.011, w + 0.168, h0, h1, 0.09, self.frame)
        for h in (h1 - 0.042, lintel, h0 + 0.042):
            self.block(x, w + 0.006, w + 0.159, h - 0.042, h + 0.042, width, self.frame)
        self.block(x, w + 0.018, w + 0.144, h0, lintel, 0.084, self.frame)
        if not door:
            self.block(
                x, w - 0.133, w + 0.165, h0 - 0.107, h0 + 0.01, width + 0.21, self.light
            )
        if not door:
            self.block(
                x,
                w - 0.045,
                w + 0.02,
                h0 - 0.167,
                h0 - 0.107,
                width + 0.117,
                self.joint,
            )
            self.block(
                x, w + 0.021, w + 0.121, lintel + 0.03, h1 - 0.04, 0.037, self.frame
            )
            return
        for side in (-1, 1):
            u = x + side * width * 0.25
            # Moulded bottom rail and panel with small brass plate.
            self.block(
                u, w + 0.008, w + 0.15, h0, h0 + 0.71, width / 2 - 0.097, self.frame
            )
            self.face(
                u - 0.357, u + 0.357, w + 0.004, h0 + 0.171, h0 + 0.616, self.shadow
            )
            self.face(
                u - 0.333, u + 0.333, w + 0.001, h0 + 0.195, h0 + 0.593, self.frame
            )
            for h in (0.12, 0.67, 1.821):
                self.block(
                    u,
                    w - 0.011,
                    w + 0.092,
                    h - 0.026,
                    h + 0.026,
                    width / 2 - 0.104,
                    self.frame,
                )
            self.block(u, w + 0.008, w + 0.117, 0.668, lintel, 0.048, self.frame)
            self.block(
                u, w - 0.015, w + 0.028, 0.033, 0.096, width / 2 - 0.154, self.brass
            )
            u = x + side * 0.114
            self.block(u, w - 0.026, w + 0.114, 0.71, lintel - 0.044, 0.074, self.frame)
            for h in (0.92, 1.43):
                self.m.line((u, w - 0.08, h), (u, w, h), 0.023, self.brass, 8)
            self.m.line(
                (u, w - 0.081, 0.887), (u, w - 0.081, 1.46), 0.021, self.brass, 10
            )
        for s in (-1, 1):
            self.m.line(
                (x, w + 0.046, lintel + 0.04),
                (x + s * 0.7, w + 0.046, h1 - 0.032),
                0.013,
                self.frame,
                5,
            )

    def facade(self, bay, half):
        w = WALL
        for i in range(5):
            x = (i - 2) * bay
            left = x - bay / 2 if i else -half
            right = x + bay / 2 if i < 4 else half
            width = 2.114
            for a, b in ((left, x - width / 2), (x + width / 2, right)):
                self.block((a + b) / 2, w, w + 0.247, 0, 10.302, b - a, self.wall)
            h = 0
            for low, high in ((0, 2.734), (3.571, 5.34), (6.637, 8.532)):
                if low > h:
                    self.block(x, w, w + 0.241, h, low, width, self.wall)
                self.case(x, width, low, high, low == 0)
                h = high
            self.block(x, w, w + 0.246, h, 10.302, width, self.wall)
        if self.detail:
            # Recesses in the pale ceiling, visible from the foot of the steps.
            for i in range(9):
                x = (i - 4) * 1.598
                self.block(x, 0.329, w + 0.005, 10.261, 10.32, 1.574, self.light)
                if i % 2:
                    self.block(x, 0.844, 1.76, 10.249, 10.26, 0.95, self.bright)
        self.finish('02 · 五开间门窗和雨篷底板')

    def columns(self, bay):
        for i in range(6):
            u = (i - 2.5) * bay
            if not self.detail:
                self.block(u, 0.312, 1.688, 0, 0.34, 1.376, self.light)
                self.m.cylinder(u, 1, 4.68, 0.525, 8.68, self.light, 12, topr=0.427)
                self.m.cylinder(u, 1, 9.57, 0.427, 1.1, self.bright, 12, topr=0.656)
                self.block(u, 0.323, 1.677, 10.094, 10.30, 1.354, self.light)
                continue
            self.block(u, 0.285, 1.715, 0, 0.16, 1.43, self.light)
            self.block(u, 0.321, 1.679, 0.16, 0.229, 1.358, self.joint)
            self.block(u, 0.337, 1.663, 0.229, 0.314, 1.326, self.light)
            self.turn(
                u,
                [
                    (0.307, 0.598),
                    (0.336, 0.667),
                    (0.382, 0.667),
                    (0.422, 0.569),
                    (0.513, 0.548),
                    (0.526, 0.591),
                    (0.563, 0.611),
                    (0.606, 0.609),
                    (0.654, 0.524),
                    (0.69, 0.51),
                ],
            )

            # Shallow concave flutes, interrupted by a narrow fillet.
            def ring(h, r):
                result = []
                for k in range(20):
                    for j, sag in (
                        (0, 0),
                        (0.19, 0.026),
                        (0.444, 0.041),
                        (0.70, 0.026),
                        (0.89, 0),
                    ):
                        a = (k + j) * math.tau / 20
                        result.append(
                            (
                                u + (r - sag) * math.cos(a),
                                1 + (r - sag) * math.sin(a),
                                h,
                            )
                        )
                return result

            row = ring(0.674, 0.509)
            for h, r in [(3.64, 0.502), (7.57, 0.464), (8.946, 0.443)]:
                top = ring(h, r)
                for k in range(len(row)):
                    self.m.face([row[k - 1], row[k], top[k], top[k - 1]], self.light)
                row = top
            self.turn(
                u,
                [
                    (8.933, 0.444),
                    (8.977, 0.491),
                    (9.055, 0.491),
                    (9.09, 0.459),
                    (9.153, 0.465),
                    (9.182, 0.484),
                    (9.73, 0.532),
                    (10.051, 0.624),
                ],
            )
            self.capital(u)
        self.finish('03 · 六柱基座、凹槽和卷叶柱头')

    def turn(self, x, profile):
        prev = None
        for h, r in profile:
            ring = [
                (
                    x + r * math.cos(k * math.tau / 32),
                    1 + r * math.sin(k * math.tau / 32),
                    h,
                )
                for k in range(32)
            ]
            if prev:
                for k in range(32):
                    self.m.face(
                        [prev[k - 1], prev[k], ring[k], ring[k - 1]], self.light
                    )
            prev = ring

    def capital(self, x):
        m = self.m
        for lower in (False, True):
            for i in range(8):
                a = (i + (0.5 if lower else 0)) * math.tau / 8
                c, s = math.cos(a), math.sin(a)
                start = 9.093 if lower else 9.425

                def point(r, w, h):
                    return x + r * c - w * s, 1 + r * s + w * c, start + h

                prev = None
                for r, w, h in (
                    (0.45, 0.064, 0),
                    (0.521, 0.127, 0.127),
                    (0.585, 0.152, 0.256),
                    (0.655, 0.101, 0.323),
                    (0.675, 0.022, 0.272),
                ):
                    if not lower:
                        r += 0.036
                    row = [
                        point(r - 0.047, -w, h),
                        point(r, 0, h + 0.018),
                        point(r - 0.047, w, h),
                    ]
                    if prev:
                        for j in (0, 1):
                            m.face(
                                [prev[j], prev[j + 1], row[j + 1], row[j]], self.bright
                            )
                    prev = row
        # Paired scrolls at the corners support the abacus.
        for a in range(4):
            c, s = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2)

            def volute(t, r, h):
                return x + t * c + r * s, 1 + t * s - r * c, h

            for j in (-1, 1):
                m.line(
                    volute(0.266 * j, 0.493, 9.537),
                    volute(0.546 * j, 0.544, 9.932),
                    0.073,
                    self.light,
                    5,
                )
                m.line(
                    volute(0.547 * j, 0.445, 9.92),
                    volute(0.547 * j, 0.666, 9.92),
                    0.128,
                    self.bright,
                    10,
                )
                m.line(
                    volute(0.547 * j, 0.657, 9.92),
                    volute(0.547 * j, 0.689, 9.92),
                    0.069,
                    self.stone,
                    8,
                )
        self.block(x, 0.332, 1.668, 10.019, 10.112, 1.336, self.light)
        self.block(x, 0.294, 1.706, 10.112, 10.184, 1.412, self.bright)
        self.block(x, 0.319, 1.681, 10.184, 10.302, 1.362, self.light)
