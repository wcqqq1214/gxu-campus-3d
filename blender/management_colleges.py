"""MBA building shared by 工商管理学院 and 公共管理学院.

Clockwise frontage, in campus metres. GXU gallery 12/19/22, the two schools'
home pages and the School of Business aerial film (15 s) show different eras.
The plan's 6F and 2F denote the long teaching bars and the curved annex.
The album records seven storeys. The extent of the roof pavilions is estimated.
"""

import math

from building_finishes import rgb
from geometry import Mesh
from humanities_facades import finish
from south_gate import inscription


def palette(colors):
    def paint(name, hex_color, roughness=0.79, metal=0):
        return finish(colors, 'mba' + name, rgb(hex_color), roughness, metal)

    return dict(
        stone=paint('Limestone', '#ddcfc0'),
        light=paint('Coping', '#eee2d2'),
        trim=paint('Sandstone', '#b7a38f'),
        joint=paint('StoneJoint', '#a39486'),
        shade=paint('Reveal', '#887566'),
        granite=paint('Granite', '#756964'),
        roof=paint('Roof', '#65645f'),
        pale=paint('Terrace', '#d2c6b1'),
        glass=paint('Glass', '#425459', 0.25, 0.28),
        sky=paint('Curtains', '#91a8ad', 0.33, 0.22),
        smoke=paint('Tint', '#28343a', 0.22, 0.33),
        metal=paint('Aluminium', '#a6a29a', 0.38, 0.38),
        ink=paint('Navy', '#172946', 0.48, 0.18),
        red=paint('Vermilion', '#ba3028', 0.48, 0.18),
    )


class Front:
    """Local distances along one wall, measured from its right end as seen outside."""

    def __init__(self, mesh, a, b, colors, detail):
        self.mesh, self.a, self.c, self.detail = mesh, a, colors, detail
        dx, dy = b[0] - a[0], b[1] - a[1]
        self.length = math.hypot(dx, dy)
        self.u, self.v = dx / self.length, dy / self.length
        self.angle = math.atan2(dy, dx)

    def at(self, s, d, h):
        return (
            self.a[0] + self.u * s - self.v * d,
            self.a[1] + self.v * s + self.u * d,
            h,
        )

    def panel(self, x, y, low, high, color, d=0):
        p = self.at
        self.mesh.face(
            [p(y, d, low), p(x, d, low), p(x, d, high), p(y, d, high)], self.c[color]
        )

    def box(self, x, d, h, w, depth, height, color):
        self.mesh.box(*self.at(x, d, h), w, depth, height, self.c[color], self.angle)

    def course(self, h, depth, height, color, offset=0):
        self.box(
            self.length / 2,
            offset + depth / 2 - 0.02,
            h,
            self.length,
            depth,
            height,
            color,
        )

    def frame(self, l, r, low, high, d, w, color):
        self.panel(l - w, r + w, low - w, low, color, d)
        self.panel(l - w, r + w, high, high + w, color, d)
        for x in (l - w, r):
            self.panel(x, x + w, low, high, color, d)

    def window(self, x, width, low, high, index):
        l, r = x - width / 2, x + width / 2
        glass = ('glass', 'glass', 'smoke', 'glass', 'sky', 'glass', 'smoke')[index % 7]
        if not self.detail:
            self.panel(l, r, low, high, glass)
            return
        p = self.at
        # Continuous recessed opening with four returns, projecting stone head and sill.
        rect = [(l, low), (r, low), (r, high), (l, high)]
        for i, (u, v) in enumerate(rect):
            a, b = rect[i - 1]
            self.mesh.face(
                [p(a, -0.23, b), p(u, -0.23, v), p(u, 0, v), p(a, 0, b)],
                self.c['trim' if i == 1 else 'shade'],
            )
        self.panel(l, r, low, high, glass, -0.23)
        self.frame(l, r, low, high, 0.014, 0.105, 'trim')
        self.frame(l + 0.07, r - 0.07, low + 0.07, high - 0.07, -0.19, 0.07, 'metal')
        self.box(x, 0.035, high + 0.085, width + 0.22, 0.16, 0.13, 'stone')
        self.box(x, 0.045, low - 0.055, width + 0.24, 0.20, 0.10, 'trim')
        bars = 3 if width > 2.18 else 2
        for j in range(1, bars):
            s = l + width * j / bars
            self.panel(s - 0.027, s + 0.027, low, high, 'metal', -0.165)
        self.panel(l, r, high - 0.49, high - 0.435, 'metal', -0.16)
        if index % 5 == 2:
            self.panel(
                l + 0.07,
                l + width / bars - 0.04,
                low + 0.08,
                high - 0.49,
                'smoke',
                -0.18,
            )
        if low < 1.3:
            for j in range(1, round(width / 0.18)):
                s = l + width * j / round(width / 0.18)
                self.panel(s - 0.012, s + 0.012, low, high - 0.51, 'metal', -0.105)

    def joints(self, lo, hi, bays=(), sill=0, head=0, pitch=0.95):
        if not self.detail:
            return
        n = max(1, round(self.length / pitch))
        for i in range(1, n):
            x = self.length * i / n
            if any(abs(x - t) < w / 2 for t, w in bays):
                self.panel(x - 0.008, x + 0.008, lo, sill, 'joint', 0.007)
                self.panel(x - 0.008, x + 0.008, head, hi, 'joint', 0.007)
            else:
                self.panel(x - 0.008, x + 0.008, lo, hi, 'joint', 0.007)
        for i in range(1, round((hi - lo) / 0.86)):
            h = lo + (hi - lo) * i / round((hi - lo) / 0.86)
            start = 0
            if sill < h < head:
                for t, w in bays:
                    self.panel(start, t - w / 2, h - 0.009, h + 0.009, 'joint', 0.008)
                    start = t + w / 2
            self.panel(start, self.length, h - 0.009, h + 0.009, 'joint', 0.008)

    def facade(self, bays, floors=6, *, bottom=0, tall=False, seams=False, cap=True):
        length = self.length
        if isinstance(bays, int):
            pitch = length / max(1, bays)
            bays = [((i + 0.5) * pitch, min(2.72, pitch * 0.7)) for i in range(bays)]
        if bottom == 0:
            self.panel(0, length, -0.5, 0.32, 'granite')
            self.course(0.35, 0.14, 0.13, 'trim')
        for floor in range(bottom, floors):
            z = floor * 3.3
            lo = z + (0.32 if floor == 0 else 0)
            hi = z + 3.3
            sill, head = z + (0.48 if tall else 0.84), z + (2.95 if tall else 2.59)
            if bays:
                self.panel(0, length, lo, sill, 'stone')
                self.panel(0, length, head, hi, 'stone')
                start = 0
                for i, (x, w) in enumerate(bays):
                    self.panel(start, x - w / 2, sill, head, 'stone')
                    self.window(x, w, sill, head, 3 * floor + i)
                    start = x + w / 2
                self.panel(start, length, sill, head, 'stone')
            else:
                self.panel(0, length, lo, hi, 'stone')
            if seams:
                self.joints(lo, hi, bays, sill, head)
            if not tall:
                self.course(hi - 0.06, 0.23, 0.22, 'trim')
                if self.detail:
                    self.course(hi + 0.045, 0.28, 0.085, 'light')
                    self.course(hi - 0.18, 0.17, 0.07, 'shade')
        if cap:
            h = floors * 3.3
            self.course(h + 0.33, 0.26, 0.68, 'stone', -0.18)
            self.course(h + 0.69, 0.46, 0.13, 'light', -0.24)
            if not tall:
                self.course(h + 0.45, 0.42, 0.13, 'trim', -0.16)


def roof(mesh, ring, h, material):
    # Blender tessellates this single concave boundary, including the courtyard returns.
    mesh.face([(*p, h) for p in reversed(ring)], material)


def offices(mesh, deck, c, detail, p, court):
    # Break the main C at the east link. The trim continues round the return
    # above its low roof. The west end of gallery 19 is out of frame.
    j = (-476.79, -1173.36)
    ring = [*p[26:41], p[6], p[7], court[1], court[2], court[3], court[0], j, p[10]]
    roof(deck, ring, 19.8, c['roof'])
    for i in range(26, 40):
        f = Front(mesh, p[i], p[i + 1], c, detail)
        if i == 34:
            bays = [(2, 1.95), (5.35, 1.65), (9.95, 2.56), (13.28, 2.56)]
        elif i == 36:
            bays = [
                (f.length * (i + 0.5) / 5 + d, 2.83)
                for i in range(5)
                for d in (-1.86, 1.86)
            ]
        elif i == 38:
            bays = [(3.58, 2.95), (7.32, 2.95)]
        elif i == 29:
            bays = [(5.45, 1.48)]
        else:
            bays = {26: 5, 27: 1, 28: 2, 30: 5, 31: 5, 32: 4, 33: 2}.get(i, 0)
        f.facade(bays, seams=i in (29, 33, 34, 36, 38, 39), cap=i not in (34, 38, 39))
        if i == 36 and detail:
            # A light guard above the main roof line, visible on the BS masthead.
            for n in range(26):
                f.box(f.length * n / 25, -0.17, 20.74, 0.045, 0.05, 0.55, 'metal')
            for h in (20.82, 21.02):
                f.box(f.length / 2, -0.17, h, f.length, 0.053, 0.045, 'metal')
        if i == 29:
            f.box(5.45, 0.12, 1.62, 2.02, 0.27, 2.58, 'smoke')
            f.box(5.45, 0.72, 3.01, 3.48, 1.6, 0.24, 'stone')
        if i in (34, 36, 38):
            for start, stop in zip(bays[::2], bays[1::2]):
                for t in (start[0] - start[1] / 2 - 0.45, stop[0] + stop[1] / 2 + 0.45):
                    f.box(t, 0.12, 1.7, 0.27, 0.26, 2.75, 'stone')
            f.course(3.26, 0.36, 0.78, 'trim')
            if detail and i != 38:
                for x, w in bays[::3]:
                    f.box(x, 0.31, 0.66, 0.91, 0.44, 0.60, 'metal')
                    f.box(x, 0.55, 0.66, 0.63, 0.05, 0.44, 'shade')
                    for k in range(5):
                        f.box(x, 0.585, 0.49 + 0.083 * k, 0.61, 0.032, 0.027, 'metal')
    for a, b, n, first in [
        (p[6], p[7], 0, 0),
        (p[7], court[1], 1, 2),
        (court[1], court[2], 12, 0),
        (court[2], court[3], 3, 0),
        (court[3], court[0], 12, 0),
        (court[0], j, 4, 2),
    ]:
        Front(mesh, a, b, c, detail).facade(n, bottom=first)
    # The pale rectangular inner roof and the two west caps are distinct
    # from the dark longitudinal strips in the overhead image.
    for x, y, w, d in [(-522, -1152.7, 31.4, 11.8), (-563, -1173.0, 19.1, 13.3)]:
        deck.box(x, y, 19.88, w, d, 0.17, c['pale'])
    deck.box(-563, -1173, 20.23, 4.3, 2.55, 0.56, c['roof'])
    for x in (-548, -536, -524, -512):
        deck.box(x, -1141, 19.89, 0.18, 10.42, 0.18, c['trim'])
    # Short east end, single window above the two-storey classroom return.
    east = Front(mesh, j, p[10], c, detail)
    east.facade([(2.21, 1.73)], seams=True, cap=False)
    Front(mesh, p[10], p[26], c, detail).facade(18, seams=True)
    low = [p[7], p[8], p[9], j, court[0], court[1]]
    roof(deck, low, 6.6, c['pale'])
    for i, n in [(0, 0), (1, 2), (2, 4), (4, 4)]:
        Front(mesh, low[i], low[i + 1], c, detail).facade(n, 2, tall=True, seams=True)


def crowns(mesh, c, detail):
    # GXU 22 and the ggxy masthead show the extensions above the end pairs.
    for x, y, w, d in [
        (-560.65, -1140.52, 15.34, 11.95),
        (-500.25, -1144.8, 10.86, 20.58),
        (-482.6, -1179.27, 11.57, 11.78),
        (-533.1, -1179.8, 10.8, 9.9),
    ]:
        se = x > -490
        mesh.box(x, y, 21.24, w, d, 2.9, c['stone'])
        for h, o, t, k in [
            (19.94, 0.26, 0.22, 'trim'),
            (20.13, 0.38, 0.13, 'light'),
            (22.6, 0.24, 0.22, 'trim'),
            (22.84, 0.51, 0.26, 'light'),
        ]:
            mesh.box(x, y, h, w + 2 * o, d + 2 * o, t, c[k])
        mesh.box(x, y, 22.99, w - 0.5, d - 0.5, 0.09, c['pale' if se else 'roof'])
        f = Front(mesh, (x - w / 2, y + d / 2), (x + w / 2, y + d / 2), c, detail)
        for t in (-1.88, 1.88):
            f.box(w / 2 + t, 0.04, 21.28, 2.94, 0.10, 1.68, 'glass')
            if detail:
                f.box(w / 2 + t, 0.11, 21.67, 2.94, 0.08, 0.06, 'metal')
                f.box(w / 2 + t, 0.11, 21.28, 0.06, 0.08, 1.68, 'metal')
        if se:
            f = Front(mesh, (x + w / 2, y + d / 2), (x + w / 2, y - d / 2), c, detail)
            f.box(2.22, 0.045, 21.29, 1.75, 0.12, 1.72, 'glass')
            f.box(2.22, 0.14, 21.29, 0.06, 0.07, 1.72, 'metal')
            f.box(2.22, 0.14, 21.72, 1.75, 0.07, 0.06, 'metal')
            f = Front(mesh, (x + w / 2, y - d / 2), (x - w / 2, y - d / 2), c, detail)
            f.box(w / 2, 0.06, 21.36, w - 1.4, 0.15, 1.33, 'glass')
            for i in range(13):
                f.box(0.7 + (w - 1.4) * i / 12, 0.16, 21.36, 0.06, 0.08, 1.32, 'metal')
        else:
            for s in (-1, 1):
                mesh.box(
                    x + s * (w / 2 - 1),
                    y + d / 2 - 0.95,
                    23.58,
                    0.48,
                    0.64,
                    1.12,
                    c['light'],
                )


def glyph(mesh, text, x, y, h, angle, size, mat):
    letters = inscription(
        text, x, y, h, size, size, mat, False, flat=True, curve_resolution=2
    )
    letters.rotate_z(x, y, angle)
    mesh.extend(letters)


def business(lobby, windows, c, detail, p):
    # On the arc surveyed by OSM, retain the bearings of the paired-storey
    # piers. Split each chord into three lights like the school's drone pass.
    cx, cy = -486.30, -1146.30
    arc = p[40:47] + p[:7]

    def radial(angle, r):
        return cx + r * math.cos(angle), cy + r * math.sin(angle)

    def angle(pt):
        return math.atan2(pt[1] - cy, pt[0] - cx)

    def section(a, b, r, m=windows):
        return Front(m, radial(a, r), radial(b, r), c, detail)

    bearings = list(map(angle, arc))
    # Close the sector at the back of the drum, above the six-storey bar.
    west, south = arc[0], arc[-1]
    rear = Front(windows, south, west, c, detail)
    rear.panel(0, rear.length, 19.8, 22.65, 'stone')
    windows.face([(*west, 22.3), (*south, 22.3), (cx, cy, 22.3)], c['roof'])
    for t in (bearings[0], bearings[-1]):
        f = Front(windows, radial(t, 8.82), radial(t, 10.82), c, detail)
        f.panel(0, f.length, 20.65, 22.65, 'stone')
    # Recesses extend back to solid wall ends, both at ground and in the gallery.
    for i, t in enumerate((bearings[0], bearings[-1])):
        for r, lo, hi in [(7.85, -0.5, 6.75), (9.0, 17.6, 20.7)]:
            ends = [radial(t, 10.23), radial(t, r)]
            f = Front(lobby, *(ends if not i else ends[::-1]), c, detail)
            f.panel(0, f.length, lo, hi, 'stone')
    for i, (a, b) in enumerate(zip(bearings, bearings[1:])):
        t = (a + b) / 2
        f = section(a, b, 7.85, lobby)
        w = f.length
        f.panel(0, w, -0.5, 6.76, 'smoke')
        f.box(w / 2, 0.01, 3.37, w + 0.035, 0.23, 0.63, 'ink')
        for h in (2.76, 3.83, 5.64):
            f.box(w / 2, 0.04, h, w, 0.14, 0.074, 'metal')
        for j in range(2):
            f.box(w * j / 2, 0.04, 3.4, 0.067, 0.14, 6.61, 'metal')
        if i in (3, 5, 7):
            f.box(w / 2, 0.09, 1.47, w - 0.12, 0.11, 2.62, 'glass')
            for s in (-1, 1):
                f.box(w / 2 + s * 0.155, 0.21, 1.39, 0.055, 0.09, 0.72, 'light')
                f.box(w / 2 + s * 0.042, 0.16, 1.49, 0.056, 0.09, 2.57, 'metal')
            f.box(w / 2, 0.32, 2.94, w + 0.18, 0.78, 0.31, 'trim')
        if i % 2 == 0:
            lobby.box(*radial(t, 9.70), 3.1, 0.94, 1.02, 7.25, c['stone'], t)
            lobby.box(*radial(t, 9.70), 0.16, 1.03, 1.14, 0.62, c['granite'], t)
            if detail:
                for k in range(1, 8):
                    lobby.box(
                        *radial(t, 9.70),
                        0.41 + 0.78 * k,
                        0.955,
                        1.035,
                        0.022,
                        c['joint'],
                        t,
                    )
            windows.box(*radial(t, 9.64), 19.15, 1.11, 0.74, 3.18, c['stone'], t)
        if detail and i in (1, 2, 6, 7, 9, 11):
            windows.box(*radial(t, 10.66), 7.22, 0.52, 0.95, 0.66, c['light'], t)
            windows.box(*radial(t, 10.94), 7.22, 0.05, 0.64, 0.51, c['metal'], t)
            for k in range(5):
                windows.box(
                    *radial(t, 10.98), 7.02 + k * 0.10, 0.036, 0.61, 0.022, c['trim'], t
                )

        # Sweep ledges, balcony floor, soffit and double coping. Shared radial
        # stations keep the inner and outer corners closed on the curved wall.
        for j in range(3):
            u = a + (b - a) * j / 3
            v = a + (b - a) * (j + 1) / 3

            def sweep(profile):
                for (r, h, color), (s, k, _) in zip(profile, profile[1:]):
                    windows.face(
                        [
                            (*radial(v, r), h),
                            (*radial(u, r), h),
                            (*radial(u, s), k),
                            (*radial(v, s), k),
                        ],
                        c[color],
                    )

            sweep(
                [
                    (7.6, 6.6, 'trim'),
                    (11.38, 6.6, 'stone'),
                    (11.38, 6.94, 'roof'),
                    (10.23, 6.94, 'stone'),
                    (10.23, 7.68, None),
                ]
            )
            sweep(
                [
                    (10.23, 17.57, 'stone'),
                    (10.38, 17.57, 'stone'),
                    (10.38, 18.29, 'light'),
                    (10.14, 18.29, 'stone'),
                    (10.14, 17.72, 'trim'),
                    (8.83, 17.72, None),
                ]
            )
            sweep(
                [
                    (8.85, 20.65, 'trim'),
                    (10.62, 20.65, 'stone'),
                    (10.62, 22.21, 'trim'),
                    (10.82, 22.21, 'light'),
                    (10.82, 22.34, 'stone'),
                    (10.65, 22.34, 'trim'),
                    (10.65, 22.51, 'light'),
                    (10.92, 22.51, 'light'),
                    (10.92, 22.68, 'light'),
                    (10.31, 22.68, 'stone'),
                    (10.31, 22.3, None),
                ]
            )
            windows.face(
                [(*radial(v, 10.31), 22.3), (*radial(u, 10.31), 22.3), (cx, cy, 22.3)],
                c['roof'],
            )
            g = section(u, v, 10.17)
            n = 3 * i + j
            for floor, (lo, hi) in enumerate(
                ((7.68, 10.69), (11, 14.12), (14.43, 17.57))
            ):
                pane = 'glass' if (n + floor * 3) % 8 in (0, 2, 7) else 'sky'
                g.panel(0, g.length, lo, hi, pane)
                g.panel(
                    0, g.length, lo, lo + 1.12, 'smoke' if floor == 1 else pane, 0.024
                )
                g.box(g.length / 2, 0.066, lo + 1.12, g.length, 0.097, 0.064, 'metal')
                if detail and n % 2 == 0:
                    g.frame(
                        0.08,
                        g.length - 0.08,
                        lo + 1.3,
                        hi - 0.72,
                        0.087,
                        0.055,
                        'metal',
                    )
                    g.panel(0, g.length, hi - 0.65, hi - 0.6, 'metal', 0.08)
                if floor != 2:
                    sweep(
                        [
                            (10.11, hi, 'trim'),
                            (10.41, hi, 'stone'),
                            (10.41, hi + 0.31, 'trim'),
                            (10.11, hi + 0.31, None),
                        ]
                    )
            g.box(0, 0.055, 12.62, 0.078, 0.135, 9.92, 'metal')
            g.box(0, 0.085, 21.46, 0.02, 0.025, 1.55, 'trim')
            top = section(u, v, 8.97)
            top.panel(0, top.length, 17.69, 20.69, 'glass')
            top.box(0, 0.045, 19.15, 0.075, 0.14, 2.92, 'metal')
            top.box(top.length / 2, 0.06, 19.87, top.length, 0.15, 0.068, 'metal')
            for h in (18.81, 18.98):
                g.box(g.length / 2, 0.06, h, g.length + 0.014, 0.065, 0.062, 'metal')
            g.box(0, 0.06, 18.62, 0.05, 0.063, 0.71, 'metal')
            g.panel(0, g.length, 18.26, 18.78, 'sky', -0.035)
            a0, a1 = radial(u, 7.65), radial(v, 7.65)
            b0, b1 = radial(u, 10.55), radial(v, 10.55)
            lobby.face(
                [(*a0, 0.13), (*a1, 0.13), (*b1, 0.13), (*b0, 0.13)], c['granite']
            )
            Front(lobby, b0, b1, c, detail).panel(
                0, math.dist(b0, b1), -0.5, 0.13, 'trim'
            )
    if detail:
        for i, ch in enumerate('工商管理学院'):
            t = math.radians(34 + (i - 2.5) * 7.5)
            glyph(windows, ch, *radial(t, 11.10), 7.65, t + math.pi / 2, 1.18, c['ink'])
            windows.box(*radial(t, 11.02), 7.35, 0.08, 0.065, 0.87, c['smoke'], t)
            windows.box(*radial(t, 11.08), 7.03, 0.12, 1.50, 0.095, c['ink'], t)


def public_affairs(annex, links, c, detail, p, holes):
    # The two light courts stop at the curved rear wall. Three short covered
    # passages cross the gap to the main block, not six-storey projections.
    left, right = holes
    inner = left[:4] + right[3:6] + [right[0]]
    ring = p[13:25] + [p[25]] + inner + [p[12]]
    roof(annex, ring, 7.28, c['pale'])
    for a, b in [(p[25], left[0]), (right[0], p[12])]:
        f = Front(annex, a, b, c, detail)
        f.panel(0, f.length, -0.5, 7.28, 'stone')
        f.box(f.length / 2, 0.06, 1.54, 2.36, 0.16, 2.82, 'glass')
        f.box(f.length / 2, 0.16, 1.54, 0.09, 0.09, 2.82, 'metal')
    for a, b in zip(inner, inner[1:]):
        f = Front(annex, a, b, c, detail)
        f.facade(round(f.length / 3.05), 2, tall=True, cap=False)
        f.course(7.13, 0.27, 1.08, 'stone', -0.19)
    for a, b in ((p[24], p[25]), (p[12], p[13])):
        f = Front(annex, a, b, c, detail)
        f.facade(4, 2, tall=True, seams=True, cap=False)
        f.course(7.12, 0.34, 1.11, 'stone', -0.26)
        f.course(8.15, 0.33, 1.01, 'stone', -0.25)
        f.course(8.66, 0.39, 0.11, 'light', -0.27)
    for i in range(13, 24):
        f = Front(annex, p[i], p[i + 1], c, detail)
        w = f.length
        # Gallery 12 shows a tall blind end and three tall punched lights
        # before the recessed central colonnade.
        if i in (13, 23):
            f.facade(0, 2, tall=True, seams=True, cap=False)
        elif 17 <= i <= 19:
            for k in range(4):
                x = (k + 0.5) * w / 4
                f.box(
                    x,
                    -1.82,
                    1.94,
                    w / 4 + 0.01,
                    0.18,
                    4.06,
                    'smoke' if k in (1, 2) else 'glass',
                )
                f.box(x - w / 8, -1.68, 1.98, 0.087, 0.14, 3.96, 'metal')
                if i == 18 and k in (1, 2):
                    s = 1 if k == 1 else -1
                    f.box(
                        x + s * (w / 8 - 0.14), -1.58, 1.27, 0.056, 0.08, 0.77, 'light'
                    )
            if i in (17, 19):
                f.box(0 if i == 17 else w, -0.94, 1.61, 0.16, 1.95, 3.71, 'stone')
            f.box(w / 2, -1.69, 2.76, w, 0.18, 0.12, 'metal')
            f.box(w / 2, -0.82, 3.62, w + 0.16, 2.28, 0.58, 'granite')
            f.box(w / 2, -0.86, 5.24, w + 0.12, 2.2, 2.7, 'stone')
            for x in (0.25 * w, 0.75 * w):
                f.box(x, 0.25, 5.2, 1.67, 0.06, 2.18, 'glass')
                f.box(x, 0.31, 5.2, 0.065, 0.08, 2.18, 'metal')
                f.box(x, 0.31, 5.8, 1.68, 0.08, 0.075, 'metal')
            for x in (0, w / 2, w) if i == 19 else (0, w / 2):
                annex.cylinder(*f.at(x, -0.32, 1.71), 0.42, 3.68, c['stone'], 16)
                annex.cylinder(*f.at(x, -0.32, 0.18), 0.49, 0.38, c['granite'], 16)
            f.box(w / 2, -0.61, 0.015, w + 0.19, 2.64, 0.37, 'granite')
            f.box(w / 2, 0.91, -0.025, w + 0.21, 0.53, 0.24, 'trim')
        else:
            f.facade([(w / 2, 1.94)], 2, tall=True, seams=True, cap=False)
            f.course(3.43, 0.18, 0.32, 'trim')
        f.course(7.58, 0.42, 2.08, 'stone', -0.32)
        f.course(8.66, 0.52, 0.105, 'light', -0.36)
        if detail:
            for j in range(1, round(w / 0.95)):
                x = w * j / round(w / 0.95)
                f.panel(x - 0.008, x + 0.008, 6.57, 8.62, 'joint', 0.09)
            for h in (7.24, 7.93):
                f.panel(0, w, h - 0.012, h + 0.012, 'joint', 0.091)
    for i, (a, b, u, v) in enumerate(
        [
            (p[25], left[0], p[26], left[5]),
            (left[3], right[3], left[4], right[2]),
            (right[0], p[12], right[1], p[11]),
        ]
    ):
        x = (a[0] + b[0]) / 2
        y = (a[1] + b[1] + u[1] + v[1]) / 4
        w, d = b[0] - a[0], (u[1] + v[1] - a[1] - b[1]) / 2
        for h in (0.09, 3.41, 6.63):
            links.box(x, y, h, w, d + 0.22, 0.29, c['pale' if h > 6 else 'trim'])
        for side in (-1, 1):
            xx = x + side * (w / 2 - 0.24)
            links.box(xx, y, 4.07, 0.32, d, 0.96, c['stone'])
            links.box(xx, y, 6.23, 0.42, d, 0.78, c['stone'])
            for j in range(4):
                links.box(
                    xx, y + (j - 1.5) * (d - 0.5) / 3, 3.25, 0.5, 0.51, 6.71, c['stone']
                )
            if detail:
                for j in range(1, round(d / 0.23)):
                    links.box(
                        xx, y - d / 2 + j * 0.23, 5.2, 0.044, 0.042, 1.46, c['metal']
                    )
        if i == 1:
            links.box(x, y, 3.42, w - 1.47, d, 6.61, c['glass'])
    if detail:
        for j, ch in enumerate('公共管理学院'):
            y = -1183.60 + 1.72 * j
            glyph(links, ch, -476.5, y, 23.95, math.pi / 2, 1.50, c['red'])
            for t in (-0.36, 0.36):
                links.box(-476.6, y + t, 23.56, 0.075, 0.067, 1.32, c['roof'])


def build(building, z, colors, detail):
    c = palette(colors)
    p, left, right, court = building['polygons'][0]
    main, deck, towers, lobby, windows, annex, links = (Mesh() for _ in range(7))
    offices(main, deck, c, detail, p, court)
    crowns(towers, c, detail)
    business(lobby, windows, c, detail, p)
    public_affairs(annex, links, c, detail, p, (left, right))
    mesh = Mesh()
    for label, part in [
        ('工商与公管 · 六层主楼及东侧低翼', main),
        ('主楼与东翼屋面', deck),
        ('局部七层及檐口', towers),
        ('工商 · 双层门厅与柱廊', lobby),
        ('工商 · 弧形幕墙及顶廊', windows),
        ('公管 · 南侧弧楼与门廊', annex),
        ('公管 · 三座连廊及东山墙字', links),
    ]:
        mesh.add_part(label, part)
    mesh.v = [(x, y, h + z) for x, y, h in mesh.v]
    return mesh
