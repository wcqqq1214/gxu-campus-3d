"""Join recessed campus entrances to the actual road and footway triangles.

Use campus metres. The pale court and eastern red brick band at Teaching 10
are visible in the entrance footage. Joint pitch, widths, tree wells, and
the two shorter landings are inferred. None of these is a navigation survey.
"""

import math
from functools import lru_cache

from geometry import Mesh


class Approach:
    def __init__(self, x, north, angle, street, near, far):
        self.m = Mesh()
        self.x, self.north = x, north
        self.c, self.s = math.cos(angle), math.sin(angle)
        self.street = street
        self.near, self.far = near, far

    def xy(self, u, d):
        return self.x + self.c * u + self.s * d, self.north + self.s * u - self.c * d

    @lru_cache(maxsize=1024)
    def kerb(self, u):
        def hit(d):
            ok, p, _, _ = self.street.ray_cast((*self.xy(u, d), 8), (0, 0, -1))
            return p.z if ok else None

        lo, hi = self.near, self.far
        # On the east frontage the far side of the path turns along the
        # road. Bracket its first triangle even when the far end misses it.
        while hi > lo and hit(hi) is None:
            hi -= 0.1
        if hit(lo) is not None or hit(hi) is None:
            raise ValueError(('Missing edge at', self.xy(u, lo), self.street.name))
        for _ in range(15):
            mid = (lo + hi) / 2
            if hit(mid) is None:
                lo = mid
            else:
                hi = mid
        return hi + 0.013, hit(hi + 0.013)

    def tile(self, a, b, d, e, profile, tint, sides=(), footing=0.55):
        points = [profile(a, d), profile(a, e), profile(b, e), profile(b, d)]
        self.m.face(points, tint)
        for i in sides:
            p, q = points[i], points[(i + 1) % 4]
            self.m.face(
                [p, (*p[:2], p[2] - footing), (*q[:2], q[2] - footing), q], '99978e'
            )


def ten(scene, ground, site):
    """Coursed concrete and brick stopping at both existing tree trunks."""
    x, y = site['origin']
    court = Approach(x, y, site['angle'], scene.objects['site-mainwalk-0--1'], 53, 55)
    stone = ('cdc5b7', 'd0c9bb', 'cbc5b9', 'cec7ba', 'c9c3b7')
    red = ('aa7868', 'aa7463', 'a17164', '98695f', 'ab7867', 'a36d5e')
    # Local clear openings in metres around the palm and broadleaf. Keep
    # both the old trees and their seats on the original grass.
    wells = [(2.16, 4.24, 36.24, 38.4), (-3.48, -1.32, 48.8, 51)]
    # Modular joints, with a slender, flush edging between the brick and stone.
    us = sorted(
        {
            -6.7,
            -5.7,
            -4.7,
            -4.5,
            -2.25,
            0,
            2.25,
            4.5,
            4.7,
            5.7,
            6.7,
            *(u for l, r, _, _ in wells for u in (l, l + 0.095, r - 0.095, r)),
        }
    )
    ds = sorted(
        {
            20.33,
            21.65,
            52.0,
            54.4,
            *(23.9 + 2.25 * i for i in range(13)),
            *(v for _, _, f, b in wells for v in (f, f + 0.095, b - 0.095, b)),
        }
    )

    @lru_cache(maxsize=3000)
    def point(u, d):
        end, curb_z = court.kerb(u)
        weight = max(0, (d - 52) / 2.4)
        xy = court.xy(u, d + (end - 54.4) * weight)
        cover = 0.019 if d < 20.4 else 0.036
        z = (ground(*xy) + cover) * (1 - weight) + (curb_z + 0.009) * weight
        return *xy, z

    def trim(u, d):
        x, n, z = point(u, d)
        return x, n, z + 0.045

    for i, (a, b) in enumerate(zip(us, us[1:])):
        for j, (d, e) in enumerate(zip(ds, ds[1:])):
            u, t = (a + b) / 2, (d + e) / 2
            well = next(
                ((l, r, f, h) for l, r, f, h in wells if l < u < r and f < t < h), None
            )
            if well:
                l, r, f, h = well
                if l + 0.095 < u < r - 0.095 and f + 0.095 < t < h - 0.095:
                    continue
                court.tile(a, b, d, e, trim, 'b5afa1', range(4))
                continue
            border = ([0] if i == 0 else [2] if i == len(us) - 2 else []) + (
                [3] if j == 0 else []
            )
            if abs(u) >= 4.7:
                # Staggered pavers along the gallery edge. No texture imagery.
                rows = max(1, round((e - d) / 0.22))
                for k in range(rows):
                    f = d + (e - d) * k / rows
                    g = d + (e - d) * (k + 1) / rows
                    split = a + (0.24 if k % 2 else 0.50) * (b - a)
                    for left, right in ((a, split), (split, b)):
                        court.tile(
                            left,
                            right,
                            f,
                            g,
                            point,
                            red[(i + 3 * j + 2 * k + int(left == a) * 3) % len(red)],
                            [0] if left == -6.7 else [2] if right == 6.7 else [],
                        )
            elif abs(u) > 4.5:
                court.tile(a, b, d, e, point, '8c8a7d', border)
            else:
                v = 0.018 if a in (-2.25, 0, 2.25) else 0
                h = 0.018 if 21 < d < 52 and b - a > 0.15 and e - d > 0.15 else 0
                if v:
                    court.tile(a, a + v, d, e, point, '8d887f')
                if h:
                    court.tile(a + v, b, d, d + h, point, '9b968d')
                color = stone[(round(u / 2.25) * 7 + round(t / 2.25) * 3) % len(stone)]
                court.tile(a + v, b, d + h, e, point, color, border)
    return court.m


def two(scene):
    # The road is ~0.43 m higher than the bottom tread. Retain the shallow
    # existing porch, then step back up to the road across a drained landing.
    court = Approach(-104.748, -770.631, -0.0012, scene.objects['roads'], 1.55, 2.65)
    strips = [
        (0, 0.32, 0),
        (0.32, 0.49, 0),
        (0.49, 0.86, 0),
        (0.86, 1.20, 1),
        (1.20, 1.54, 2),
        (1.54, 2.08, 3),
    ]
    for i in range(12):
        a = -6.76 + 13.52 * i / 12
        b = -6.76 + 13.52 * (i + 1) / 12
        for d, e, k in strips:

            def top(u, t, step=k):
                end, z = court.kerb(u)
                # The independent grass verge rises towards the first
                # riser. Run both halves of the apron into the linear drain.
                base = 2.425 + 0.05 * max(0, (t - 0.49) / 0.37) if not step else 2.475
                return *court.xy(u, end if t == 2.08 else t), base + step * (
                    z + 0.01 - base
                ) / 3

            sides = [3] if k else []
            if not i:
                sides.append(0)
            if i == 11:
                sides.append(2)
            if d == 0.32:
                for l in range(16):
                    left = a + (b - a) * l / 16
                    right = a + (b - a) * (l + 1) / 16
                    court.tile(left, right, d, e, top, '555e60' if l % 2 else '868987')
            else:
                court.tile(a, b, d, e, top, ('b3b0a6', 'bab7ae')[(i + k) % 2], sides)
    return court.m


def auditorium_apron(scene, ground, west_edge):
    """Cut square paving against the tapered border instead of warping the joints.

    A course starts at the foot of the eighth riser. Only the last few rows
    absorb the curve of the bridge road. The planting bed shares the outer
    vertices of the kerb, including those on the curved section.
    """
    from auditorium_portico import TOE
    from south_gate_site import clip_edge

    court = Approach(-380.51, -671.696, 0, scene.objects['roads'], 18, 22.25)
    stone = ('c5bdae', 'c0b9ac', 'c4bbaa', 'bdb9ad', 'c4beb0')

    def width(t):
        a = min(1.0, max(0.0, (t - 0.16) / 0.39))
        return 16.3 - 9.3 * a * a * (3 - 2 * a)

    def rim(t):
        return 0.34 * math.hypot(
            1, (width(t + 1 / 48) - width(t - 1 / 48)) * 24 / 19.16
        )

    @lru_cache(maxsize=4096)
    def point(x, t):
        # At the narrow end the road edge is asymmetric. Keep the first
        # sixteen courses square to the steps and distribute the skew.
        end, z = court.kerb(max(-7, min(7, x)))
        # Leave 57 mm of overlap at the crown, where chords across two
        # road triangles can otherwise expose a slim crescent of grass.
        end += 0.044
        d = t * 19.16 + max(0, 3 * t - 2) * (end - 19.16)
        xy = court.xy(x, d)
        if t == 1:
            z = court.street.ray_cast((*xy, 8), (0, 0, -1))[1].z
        return *xy, max(TOE + t * (z + 0.011 - TOE), ground(*xy) + 0.032)

    def tile(poly, tint):
        if len(poly) < 3:
            return
        pts = [point(*a) for a in poly]
        court.m.face(pts, tint)
        for a, b, p, q in zip(poly, poly[1:] + poly[:1], pts, pts[1:] + pts[:1]):
            if a[1] == b[1] == 1:
                skirt(p, q)

    def skirt(p, q):
        court.m.face([p, (*p[:2], p[2] - 1.05), (*q[:2], q[2] - 1.05), q], '99978e')

    steps = [j / 24 for j in range(25)]
    if west_edge is not None:
        west_edge.extend(point(-width(t), t) for t in steps)
    for j, (d, e) in enumerate(zip(steps, steps[1:])):
        start, finish = width(d), width(e)
        for side in (-1, 1):
            a, b = side * start, side * finish
            p, q = point(a, d), point(b, e)
            if side < 0:
                skirt(p, q)
            else:
                skirt(q, p)
        # Offset the inner arris along the normal, so the curb reads
        # as a constant-width course even where the path turns sharply.
        for low, high, grout in ((d, d + 0.0008, True), (d + 0.0008, e, False)):

            def border(t):
                blend = (t - d) / (e - d)
                outer = start + (finish - start) * blend
                return outer, outer - rim(d) * (1 - blend) - rim(e) * blend

            l, a = border(low)
            h, b = border(high)
            trim = '807e75' if grout else '9a968a'
            tile([(-l, low), (-h, high), (-b, high), (-a, low)], trim)
            tile([(a, low), (b, high), (h, high), (l, low)], trim)
            band = [(-a, low), (-b, high), (b, high), (a, low)]
            for i in range(-20, 20):
                x = i * 0.802
                tint = 'aca699' if j in (2, 21) else stone[(i * 7 + 3 * j) % len(stone)]
                for u, v, col in (
                    (x, x + 0.014, '908a80'),
                    (x + 0.014, x + 0.802, tint),
                ):
                    if u >= max(a, b) or v <= -max(a, b):
                        continue
                    poly = clip_edge(band, (u, 1), (u, 0), True)
                    tile(
                        clip_edge(poly, (v, 0), (v, 1), True),
                        '938e84' if grout else col,
                    )
    return court.m


def hall_court(scene, ground, east, *, west_edge=None):
    """Broad forecourt at Huixue Hall and narrowing walk at the auditorium.

    Extents follow the aerial views. Fit the walk to the 4 m landing at
    Huixue Hall and the eight granite risers at the original auditorium.
    """
    if not east:
        return auditorium_apron(scene, ground, west_edge)
    court = Approach(
        -163.898, -510.725, math.pi / 2, scene.objects['site-mainwalk--1--2'], 16, 20.3
    )
    width = 16.5

    @lru_cache(maxsize=1500)
    def point(u, t):
        end, z = court.kerb(u)
        xy = court.xy(u, end * t)
        # Reveal the entire pale toe, even on the more steeply graded north.
        height = 2.328 + t * (z + 0.011 - 2.328)
        return *xy, max(height, ground(*xy) + 0.032)

    us = [i * width / 20 for i in range(-20, 21)]
    ts = [i / 24 for i in range(25)]
    tint = ('c1b8a8', 'c6bdae', 'bfb8ad', 'c3bbac', 'c4bcae')
    for i, (start, b) in enumerate(zip(us, us[1:])):
        for j, (d, e) in enumerate(zip(ts, ts[1:])):
            a = start
            mid, t = (a + b) / 2, (d + e) / 2
            sides = []
            if i == 0:
                sides.append(0)
            if i == len(us) - 2:
                sides.append(2)
            if e == 1:
                sides.append(1)
            edge = sides and e < 1
            course = abs(mid) > width - 0.85 or (0.075 < t < 0.118 or 0.87 < t < 0.91)
            color = (
                '908e85'
                if edge
                else 'a8a498'
                if course
                else tint[(i * 7 + 3 * j) % len(tint)]
            )
            # Granite pavers. Cut joints into the actual grid, retaining
            # the exact edge profile where it contacts the red sidewalk.
            seam = '938e84' if not course else '847e76'
            if i:
                court.tile(
                    a,
                    a + 0.014,
                    d,
                    e,
                    point,
                    seam,
                    [1] if e == 1 else [],
                    footing=1.05,
                )
                a += 0.014
            if j:
                court.tile(
                    a,
                    b,
                    d,
                    d + 0.00083,
                    point,
                    seam,
                    [s for s in sides if s != 1],
                    footing=1.05,
                )
                d += 0.00083
            court.tile(a, b, d, e, point, color, sides, footing=1.05)
    if west_edge is not None:
        west_edge.extend(point(-width, t) for t in ts)
    return court.m


def approaches(scene, buildings, ground):
    site = next(
        b['architecture'] for b in buildings if b.get('landmark') == 'teaching-ten'
    )
    yield 'ten', '十教 · 水泥广场与砖边带', ten(scene, ground, site)
    yield 'two', '二教 · 门廊接路与截水沟', two(scene)
    from student_court import lake_walk

    centre = next(b for b in buildings if b.get('landmark') == 'student-center')
    yield 'center', '大学生活动中心 · 弧面门前铺装', lake_walk(scene, centre, ground)
    yield 'huixue', '汇学堂 · 东阶前场', hall_court(scene, ground, True)
    yield 'auditorium', '大礼堂 · 南阶前场', hall_court(scene, ground, False)
