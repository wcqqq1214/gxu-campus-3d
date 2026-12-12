"""Exterior sections shared by the four stepped residence footprints."""

import math

from generic_buildings import facade_segments
from geometry import Mesh
from humanities_facades import finish

from .wall import Wall


class Residence:
    def __init__(self, b, z, C, detail):
        self.z = z
        self.h = b['height']
        self.top = z + self.h
        self.detail = detail
        self.edges = [Wall(e, 'garden') for e in facade_segments(b)]
        self.body = Mesh()
        self.roof = Mesh()
        self.entry = Mesh()
        self.windows = Mesh()
        self.rails = Mesh()
        self.plant = Mesh()
        self.shops = Mesh()
        self.white = C['white']
        self.stone = C['stone']
        self.ivory = finish(C, 'dormPeijiaIvory', (0.76, 0.70, 0.60), 0.88)
        self.red = finish(C, 'dormPeijiaTerracotta', (0.50, 0.161, 0.083), 0.87)
        self.pink = finish(C, 'peijiaShellPink', (0.78, 0.54, 0.42), 0.89)
        self.glass = finish(C, 'eastDormRecessGlass', (0.106, 0.149, 0.164), 0.45)
        self.shade = finish(C, 'peijiaReveal', (0.024, 0.023, 0.025), 0.83)
        self.metal = finish(C, 'peijiaRail', (0.028, 0.021, 0.018), 0.56, 0.18)
        self.sash = finish(C, 'peijiaAluminium', (0.52, 0.54, 0.52), 0.53, 0.24)
        self.deck = finish(C, 'dormPeijiaWeatheredDeck', (0.25, 0.235, 0.21), 0.94)
        self.base = finish(C, 'peijiaDado', (0.205, 0.069, 0.05), 0.91)
        self.parapet = self.pink
        self._shell(b)

    def _shell(self, b):
        # Keep the published roof tessellation, including the void in East 22/23.
        # Offset the inner parapet arris at the bisector, also at concave corners.
        top = self.top
        k = 0
        for poly, tris in zip(b['polygons'], b['roofTriangles']):
            points = [(*v, top) for ring in poly for v in ring[:-1]]
            for i in range(0, len(tris), 3):
                self.roof.face([points[t] for t in tris[i : i + 3]], self.deck)
            for ring in poly:
                walls = self.edges[k : k + len(ring) - 1]
                k += len(walls)
                inside = []
                for j, w in enumerate(walls):
                    p, q = walls[j - 1].n, w.n
                    scale = 0.21 / (1 + p[0] * q[0] + p[1] * q[1])
                    inside.append(
                        tuple(a - scale * (u + v) for a, u, v in zip(w.a, p, q))
                    )
                for j, w in enumerate(walls):
                    # The exposed plinth also supplies the terrain contact profile.
                    w.rect(
                        self.body,
                        0,
                        w.length,
                        self.z - 0.50,
                        self.z + 0.06,
                        0,
                        self.stone,
                    )
                    w.rect(self.roof, 0, w.length, top, top + 0.8, 0, self.ivory)
                    a, b0 = inside[j], inside[(j + 1) % len(walls)]
                    u, v = w.local(a), w.local(b0)
                    w.face(
                        self.roof,
                        [(*v, top), (*u, top), (*u, top + 0.8), (*v, top + 0.8)],
                        self.ivory,
                    )
                    w.face(
                        self.roof,
                        [
                            (0, 0, top + 0.8),
                            (w.length, 0, top + 0.8),
                            (*v, top + 0.8),
                            (*u, top + 0.8),
                        ],
                        self.white,
                    )

    def mesh(self):
        m = Mesh()
        for name, part in [
            ('01_主体轮廓', self.body),
            ('02_屋顶轮廓', self.roof),
            ('03_入口与平台', self.entry),
            ('04_立面窗格', self.windows),
            ('05_临街店面', self.shops),
            ('06_外廊及阳台栏板', self.rails),
            ('07_外机及立管', self.plant),
        ]:
            if part.f:
                m.add_part(name, part)
        return m

    def landing(self, w, u, width):
        # Lower and upper treads are consecutive and keep the catalogue datum.
        for d, depth, up, span in (
            (0.715, 1.43, 0.22, width + 0.95),
            (1.69, 0.52, 0.075, width + 1.42),
        ):
            beam(
                w,
                self.entry,
                u - span / 2,
                u + span / 2,
                self.z - 0.45,
                self.z + up,
                d - depth / 2,
                d + depth / 2,
                self.stone,
                back=False,
                bottom=False,
            )

    def panes(
        self, w, x, y, lo, hi, depth, count=2, *, transom=True, glass=None, frame=None
    ):
        # Divide the recessed plane itself. No glass hidden behind the mullions.
        m = self.windows
        frame = self.sash if frame is None else frame
        glass = self.glass if glass is None else glass
        if not self.detail:
            count = 1 if y - x < 2.55 else 2
        if transom and self.detail and hi - lo > 1.1:
            bar = hi - min(0.43, 0.24 * (hi - lo))
            w.rect(m, x, y, bar + 0.032, hi, depth, glass)
            w.rect(m, x, y, bar - 0.032, bar + 0.032, depth, frame)
            hi = bar - 0.032
        cursor = x
        for i in range(1, count):
            mid = x + (y - x) * i / count
            w.rect(m, cursor, mid - 0.032, lo, hi, depth, glass)
            w.rect(m, mid - 0.032, mid + 0.032, lo, hi, depth, frame)
            cursor = mid + 0.032
        w.rect(m, cursor, y, lo, hi, depth, glass)

    def opening(self, w, x, y, lo, hi, kind):
        if kind == 'vent':
            w.reveal(self.rails, x, y, lo, hi, -0.235, self.ivory)
            w.rect(self.rails, x, y, lo, hi, -0.235, self.shade)
            if self.detail:
                for h in (lo + 0.14, lo + 0.32):
                    w.rect(self.rails, x, y, h, h + 0.045, -0.073, self.metal)
            return
        if kind in ('balcony', 'gallery', 'slot', 'landing', 'enclosed'):
            self.gallery(w, x, y, lo, hi, kind)
            return
        door = kind in ('door', 'stair')
        depth = -1.68 if kind == 'stair' else -0.55 if door else -0.18
        w.reveal(self.entry if door else self.windows, x, y, lo, hi, depth, self.ivory)
        if kind == 'stair':
            w.rect(self.entry, x, y, lo, hi, depth, self.shade)
            for i in range(6):
                d = -0.28 * i
                z = lo + 0.157 * i
                w.rect(self.entry, x, y, z, z + 0.157, d, self.deck)
                w.face(
                    self.entry,
                    [
                        (x, d, z + 0.157),
                        (y, d, z + 0.157),
                        (y, d - 0.28, z + 0.157),
                        (x, d - 0.28, z + 0.157),
                    ],
                    self.stone,
                )
            return
        if door:
            w.rect(self.entry, x, y, lo, lo + 0.16, depth, self.metal)
            lo += 0.16
        self.panes(
            w,
            x,
            y,
            lo,
            hi,
            depth,
            1 if y - x < 1.1 else 4 if y - x > 2.55 else 2,
            glass=self.shade if door or kind == 'light' else self.glass,
        )
        if door:
            beam(
                w,
                self.entry,
                x,
                y,
                lo + 0.83,
                lo + 0.90,
                depth,
                depth + 0.095,
                self.sash,
                back=False,
                ends=False,
            )
        if kind == 'guard' and self.detail:
            n = max(4, round((y - x) / 0.23))
            for i in range(1, n):
                u = x + (y - x) * i / n
                w.rect(self.windows, u - 0.016, u + 0.016, lo, hi, -0.055, self.sash)
            w.rect(self.windows, x, y, lo + 0.53, lo + 0.566, -0.041, self.sash)

    def gallery(self, w, x, y, lo, hi, kind):
        # Recess the whole bay. The return and soffit are real faces even at distance.
        d = -1.47 if kind == 'gallery' else -1.13
        w.reveal(self.rails, x, y, lo, hi, d, self.ivory)
        if kind == 'gallery':
            n = max(1, round((y - x) / 3.45))
            step = (y - x) / n
            for i in range(n):
                a = x + step * i
                top = hi - 0.23
                w.rect(self.rails, a, a + step, top, hi, d, self.deck)
                w.rect(self.rails, a, a + 0.12 * step, lo, top, d, self.deck)
                w.rect(
                    self.rails, a + 0.12 * step, a + 0.38 * step, lo, top, d, self.shade
                )
                w.rect(
                    self.rails, a + 0.38 * step, a + 0.46 * step, lo, top, d, self.deck
                )
                self.panes(w, a + 0.46 * step, a + 0.93 * step, lo, top, d, 3)
                w.rect(self.rails, a + 0.93 * step, a + step, lo, top, d, self.deck)
        elif kind == 'slot':
            w.rect(self.rails, x, y, lo, hi, d, self.shade)
        else:
            self.panes(w, x, y, lo, hi, d, 2, glass=self.shade, frame=self.deck)
        if kind == 'landing':
            return
        if kind == 'enclosed':
            self.panes(w, x, y, lo + 0.92, hi, -0.24, 4, transom=False)
        solid = 0.98 if kind == 'gallery' else 0.26
        beam(
            w,
            self.rails,
            x,
            y,
            lo,
            lo + solid,
            -0.16,
            -0.025,
            self.parapet if kind == 'gallery' else self.white,
            ends=False,
            bottom=False,
        )
        if kind == 'gallery':
            return
        for h in (0.46, 0.67, 0.87, 1.07) if self.detail else (0.64, 1.07):
            # A folded angle rail reads from above and from street level.
            a = lo + h
            w.rect(self.rails, x, y, a, a + 0.076, -0.068, self.metal)
            if self.detail:
                w.face(
                    self.rails,
                    [
                        (x, -0.068, a + 0.076),
                        (y, -0.068, a + 0.076),
                        (y, -0.138, a + 0.076),
                        (x, -0.138, a + 0.076),
                    ],
                    self.metal,
                )
        if self.detail:
            n = max(2, round((y - x) / 1.28))
            for j in range(1, n):
                u = x + (y - x) * j / n
                w.rect(
                    self.rails,
                    u - 0.029,
                    u + 0.029,
                    lo + 0.26,
                    lo + 1.07,
                    -0.105,
                    self.metal,
                )

    def row(self, w, left, right, lo, hi, mat, holes):
        cursor = left
        for x, y, a, b, kind in holes:
            if (
                x < cursor - 0.0001
                or y > right + 0.0001
                or not lo <= a < b <= hi
                or x >= y
            ):
                raise ValueError((w.a, kind, cursor, x, y, right, lo, a, b, hi))
            w.rect(self.body, cursor, x, lo, hi, 0, mat)
            w.rect(self.body, x, y, lo, a, 0, mat)
            w.rect(self.body, x, y, b, hi, 0, mat)
            self.opening(w, x, y, a, b, kind)
            cursor = y
        w.rect(self.body, cursor, right, lo, hi, 0, mat)

    def courses(self, w, x, y, lo, mat):
        for a, b, c in (
            (0, 0.12, self.ivory),
            (0.12, 0.24, mat),
            (0.24, 0.31, self.ivory),
        ):
            w.rect(self.body, x, y, lo + a, lo + b, 0, c)
        return lo + 0.31

    def condenser(self, w, u, h):
        # Open back against masonry. Fan cutout is a face partition on the casing.
        m = self.plant
        x, y = u - 0.398, u + 0.398
        a, b = h - 0.27, h + 0.27
        d = 0.395
        if not self.detail:
            beam(w, m, x, y, a, b, 0, d, self.sash, back=False)
            return
        beam(w, m, x, y, a, b, 0, d, self.sash, back=False, front=False)
        cx = u - 0.105
        rim = [
            (
                cx + 0.218 * math.cos(i * math.pi / 4),
                d,
                h + 0.218 * math.sin(i * math.pi / 4),
            )
            for i in range(8)
        ]
        outside = [
            (y, d, h),
            (y, d, b),
            (cx, d, b),
            (x, d, b),
            (x, d, h),
            (x, d, a),
            (cx, d, a),
            (y, d, a),
        ]
        for i in range(8):
            w.face(m, [outside[i - 1], outside[i], rim[i], rim[i - 1]], self.ivory)
        w.face(m, rim, self.metal)

    def pipe(self, w, u, lo, hi, r=0.052):
        x, y, h = w.point(u, r * 0.91, (lo + hi) / 2)
        self.plant.cylinder(x, y, h, r, hi - lo, self.sash, 6 if self.detail else 4)

    def crown(self, w, x, y, count, rise, rails=False):
        t = 0.235
        pitch = (y - x - t) / count
        top = self.top + 0.80 + rise
        for i in range(count + 1):
            a = x + i * pitch
            beam(
                w,
                self.roof,
                a,
                a + t,
                self.top + 0.8,
                top - 0.23,
                -0.215,
                -0.006,
                self.white,
                bottom=False,
                lid=False,
            )
            if rails and i < count:
                for offset in (0.21, 0.42, 0.63, 0.84) if self.detail else (0.42, 0.84):
                    z = self.top + 0.80 + offset
                    beam(
                        w,
                        self.roof,
                        a + t,
                        a + pitch,
                        z,
                        z + 0.049,
                        -0.129,
                        -0.064,
                        self.metal,
                        ends=False,
                        bottom=self.detail,
                        lid=self.detail,
                    )
        beam(w, self.roof, x, y, top - 0.23, top, -0.235, 0.008, self.white)


def beam(
    w,
    m,
    x,
    y,
    a,
    b,
    back_d,
    d,
    mat,
    *,
    ends=True,
    back=True,
    bottom=True,
    lid=True,
    front=True,
):
    """A wall-aligned profile with optional open joints at abutting surfaces."""
    if front:
        w.rect(m, x, y, a, b, d, mat)
    if back:
        w.face(m, [(y, back_d, a), (x, back_d, a), (x, back_d, b), (y, back_d, b)], mat)
    if ends:
        w.face(m, [(x, back_d, a), (x, d, a), (x, d, b), (x, back_d, b)], mat)
        w.face(m, [(y, d, a), (y, back_d, a), (y, back_d, b), (y, d, b)], mat)
    if lid:
        w.face(m, [(x, d, b), (y, d, b), (y, back_d, b), (x, back_d, b)], mat)
    if bottom:
        w.face(m, [(y, d, a), (x, d, a), (x, back_d, a), (y, back_d, a)], mat)
