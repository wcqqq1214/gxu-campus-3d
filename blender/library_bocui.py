"""Library-side exit of the Bocui underpass, from the flight to the red walk.

Coordinates follow the measured 2019 road section series in library_south_road.
Use actual carriageway edges and top faces on both sides. The purple and red
brick meet at a stone dropped kerb. Only the north bank has a retaining wall.
"""

import math
from bisect import bisect_right
from functools import cache

from court_surfaces import skirt, stations
from geometry import Mesh
from library_south_road import APPROACH, profile

# Projected limits of the existing walk on the inside of the bend.
WEST = 156.53
DROP = (225.64, 230.97)
EAST = 295.186
CROSSING = (252.757, 257.423)


def blend(a, b, x):
    return max(0.0, min(1.0, (x - a) / (b - a)))


def along(x):
    rows, xs = profile()
    i = min(len(xs) - 2, max(0, bisect_right(xs, x) - 1))
    a, b = rows[i : i + 2]
    return a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])


def section(x):
    # Centre the normal over the mitre. An abrupt change in heading
    # reverses the order of consecutive rows on the inside of the bend.
    angle = math.atan2(along(x + 4) - along(x - 4), 8)
    return x, along(x), math.cos(angle), math.sin(angle)


def offset(frame, d):
    x, y, c, s = frame
    return x - d * s, y + d * c


class Bank:
    def __init__(self, scene, side):
        self.side = side
        self.approach = scene.objects[APPROACH]
        self.road = scene.objects['roads']
        self.rows = {}

    def get(self, x):
        if x not in self.rows:
            self.rows[x] = self.measure(x)
        return self.rows[x]

    def measure(self, x):
        frame = section(x)
        side = self.side

        @cache
        def sample(d):
            pt = offset(frame, d * side)
            for obj in (self.approach, self.road):
                ok, hit, _, i = obj.ray_cast((*pt, 9), (0, 0, -1))
                if ok:
                    m = obj.data.materials[obj.data.polygons[i].material_index].name
                    if m not in {'grass', 'bridgeConcrete', 'wallStone'}:
                        return m, hit.z
            return '', -math.inf

        # Never include the white arrow, raised kerb or bank in the
        # measured width of asphalt. The bridge deck is 10 m, narrowing
        # to the surveyed 7.5 m east of the ramp.
        a, b = 2.39, 5.91
        for _ in range(12):
            d = (a + b) / 2
            if sample(d)[0] in {'asphalt', 'kerbTactile', 'roadWhite', 'roadYellow'}:
                a = d
            else:
                b = d
        if side > 0 and 266.85 < x < 267.26:
            # The underpass mesh meets the general road inside a short
            # diagonal seam. Its two asphalt faces overlap the old sill.
            b = 3.75
        if not 3.55 < a < 5.23:
            raise ValueError(('Library road edge', x, side, a, sample(a)))
        track = sample(b - 0.065)[1]
        lip = max(sample(b + 0.094)[1], track)
        inner = b + 0.263
        if side > 0:
            inner += 0.035 * blend(292, EAST, x)
        width = 2.538 + 0.967 * blend(214.67, 221.04, x)
        # Stay at the foot of the wall. East of it the grade breaks over
        # a short stone ramp, then there is space for the whole tree row.
        if side > 0 and 215.5 < x < 240.29:
            lo, hi = b + 0.4, 9.21
            for _ in range(10):
                d = (lo + hi) / 2
                if sample(d)[0] in {'path', 'pavingRed', 'tactile', 'curb'}:
                    lo = d
                else:
                    hi = d
            limit = lo - 0.052
            # The final block projects into the turn just past the ramp.
            if 230.5 < x < 232.1:
                limit = min(limit, 6.556 + 1.863 * max(0, 230.931 - x))
            if x > 235.52:
                limit = (1 - blend(235.52, 240.29, x)) * limit + blend(
                    235.52, 240.29, x
                ) * (inner + width)
        else:
            limit = 9.1
        if side > 0:
            width -= 0.502 * blend(271, 278, x)
        outer = min(inner + width, limit)
        if outer - inner < 1.25:
            raise ValueError(('Library pavement', x, side, inner, outer))
        finish = blend(289.94, EAST, x) if side > 0 else 0
        z0 = max(lip, track + 0.126 * blend(231.1, 238.15, x)) + 0.018
        # Drop the kerbs and both ends of the pedestrian crossing. Keep
        # enough height to cover the original stone edge on the outside.
        ramp = 1 - blend(2.99, 4.687, abs(x - 255.5))
        z0 = max(lip + 0.017, z0 - 0.12 * ramp)
        if 214.83 < x < 216.43:
            # The bridge kerb and approach meet at a 27 mm lip. Ease the
            # last two paver courses into the slightly higher approach.
            z0 = max(z0, 3.048 - 0.059 * abs(x - 215.844))
        z1 = z0 + 0.018
        if x < 238.35:
            h = sample(outer - 0.062)[1]
            if math.isfinite(h) and abs(h - lip) < 0.119:
                z1 = max(z1, h + 0.019)
        if side > 0:
            # Ease up to the cap of the short wall, widening the path
            # across its tail. The road and approach have separate grades.
            if 229.12 < x < 241:
                z0 = max(z0, 3.368 - 0.051 * abs(x - 235.64))
                z1 = max(z1, 3.505 - 0.066 * abs(x - 235.54))
            if 263 < x < 271:
                z0 = max(z0, 3.35 - 0.045 * max(0, x - 266.63))
                z1 = max(z1, z0 + 0.018)
            # The last part lands on the earlier red paving, which slopes
            # away from the kerb. Match both heights at this seam.
            z0 = z0 * (1 - finish) + 3.146 * finish
            z1 = z1 * (1 - finish) + 2.947 * finish

        def at(t):
            return (
                *offset(frame, side * (inner + (outer - inner) * t)),
                z0 + (z1 - z0) * t,
            )

        return at, inner, outer, track

    def position(self, x, from_curb):
        at, a, b, _ = self.get(x)
        return at((from_curb - 0.263) / (b - a))

    def curb(self, trim, x0, x1):
        a, _, _, road = self.get(x0)
        b, _, _, edge = self.get(x1)
        q = a(0)
        r = b(0)
        p = (*self.position(x0, -0.012)[:2], q[2] + 0.003)
        s = (*self.position(x1, -0.012)[:2], r[2] + 0.003)

        # The stone is deliberately a hair lower than the top of the
        # paver at the crossing, with a short chamfer over the gutter.
        def bead(outer, top):
            x, y, h = outer
            return x + 0.186 * (top[0] - x), y + 0.186 * (top[1] - y), h

        u = bead(p, q)
        v = bead(s, r)

        def face(points, tint):
            trim.face(points if self.side > 0 else points[::-1], tint)

        top = [u, v, r, q]
        face(top, 'c3bdae')
        face(
            [
                (*p[:2], max(road - 0.017, p[2] - 0.042)),
                (*s[:2], max(edge - 0.017, s[2] - 0.042)),
                v,
                u,
            ],
            'cdc8b9',
        )
        face(
            [
                (*p[:2], road - 0.22),
                (*s[:2], edge - 0.22),
                (*s[:2], edge),
                (*p[:2], road),
            ],
            '847e72',
        )
        face(
            [
                (*p[:2], road - 0.002),
                (*s[:2], edge - 0.002),
                (*s[:2], max(edge - 0.016, s[2] - 0.041)),
                (*p[:2], max(road - 0.016, p[2] - 0.041)),
            ],
            '9c9689',
        )


def cross_stations():
    # Include each real seam and both ends of the oblique footpath.
    keys = [
        WEST,
        165,
        173,
        214.93,
        215.774,
        215.844,
        215.962,
        DROP[0],
        230.61,
        230.75,
        230.91,
        DROP[1],
        231.06,
        231.34,
        232.12,
        235.16,
        235.52,
        238.347,
        238.39,
        243.48,
        250.81,
        *CROSSING,
        260.2,
        265,
        274.8,
        277.59,
        282.07,
        289.94,
        EAST,
    ]
    rows = [WEST]
    for a, b in zip(keys, keys[1:]):
        rows.extend(stations(a, b, 0.42)[1:])
    return rows


def piece(mesh, points, coords=None, tint=None):
    from terrain_overlay import winding

    if winding(points) < 0:
        points = points[::-1]
        if coords:
            coords = coords[::-1]
    mesh.face(points, tint, coords)


def weave(mesh, a, b, widths, distance, color):
    """Two fixed triangles per paving bay. Retain metric UVs through curves."""
    t0, t1 = widths
    first, last = distance
    n = 8
    for i in range(n):
        u, v = i / n, (i + 1) / n
        ps = [a(u), b(u), b(v), a(v)]
        uv = None
        if color is None:
            uv = [
                (x / 0.8, y / 0.8)
                for x, y in [
                    (first, u * t0),
                    (last, u * t1),
                    (last, v * t1),
                    (first, v * t0),
                ]
            ]
        for tri in [(0, 1, 2), (0, 2, 3)]:
            piece(
                mesh, [ps[i] for i in tri], [uv[i] for i in tri] if uv else None, color
            )


def brick_runs(bank, red, purple, trim, stone, rows):
    accumulated = 0
    for k, (x, y) in enumerate(zip(rows, rows[1:])):
        a, p, q, _ = bank.get(x)
        b, u, v, _ = bank.get(y)
        length = math.dist(a(0.48), b(0.48))
        if x < DROP[0]:
            mesh, color = purple, ('a47c73', 'a37b74', 'a37e77', 'a27c74')[k % 4]
        elif y <= DROP[1]:
            mesh, color = stone, 'c0bcae'
        else:
            mesh, color = red, None
        weave(mesh, a, b, (q - p, v - u), (accumulated, accumulated + length), color)
        accumulated += length
        if x >= 215.774:
            bank.curb(trim, x, y)
        # The north red path opens towards the library across the width
        # of the zebra crossing. Close every other edge into the bank.
        if bank.side < 0 or x < CROSSING[0] or y > CROSSING[1]:
            side = [a(1), b(1)]
            if bank.side > 0:
                side.reverse()
            skirt(trim, side, 0.852, '918879')
    for x in [rows[0], rows[-1]]:
        a = bank.get(x)[0]
        skirt(trim, [a(0), a(1)], 0.26, '898475')


def landing(frame, bank, u):
    # The path along the library terrace is a separate, sloping repair.
    # Read it from both road objects right up to the edge of the return.
    from court_surfaces import lit_surface

    x = 26.17 + 5.195 * u

    def level(y):
        pt = frame.xy(x, y)
        return max(
            lit_surface(obj, *pt, {'path', 'curb'})
            for obj in (bank.road, bank.approach)
        )

    a, b = -54.5, -51.08 + (x - 26.17) * 0.571
    if not math.isfinite(level(b)):
        b += 0.476
    if not math.isfinite(level(b)):
        raise ValueError(('Library south landing', x, b))
    for _ in range(11):
        middle = (a + b) / 2
        if math.isfinite(level(middle)):
            b = middle
        else:
            a = middle
    return (*frame.xy(x, b + 0.087), level(b + 0.087) + 0.026)


def branch(frame, bank, red, trim, rows):
    # This path is perpendicular to the kerb and reaches the entrance east
    # of the railing. Follow the exact cut edge in the longitudinal mesh.
    lo, hi = CROSSING
    course = [x for x in rows if lo <= x <= hi]
    sides = []
    profile = []
    for x in course:
        u = (x - lo) / (hi - lo)
        start = bank.get(x)[0](1)
        end = landing(frame, bank, u)
        profile.append((start, end))
    length = math.dist(*profile[len(course) // 2])
    for i, ((a, b), (c, d)) in enumerate(zip(profile, profile[1:])):

        def mix(s, t, r):
            return tuple(p + (q - p) * r for p, q in zip(s, t))

        across = stations(0, 1, 0.055)
        for t, r in zip(across, across[1:]):
            points = [mix(a, b, t), mix(c, d, t), mix(c, d, r), mix(a, b, r)]
            uv = [
                (p * length / 0.8, (course[k] - lo) * 1.373)
                for k, p in [(i, t), (i + 1, t), (i + 1, r), (i, r)]
            ]
            for tri in [(0, 1, 2), (0, 2, 3)]:
                piece(red, [points[k] for k in tri], [uv[k] for k in tri])
        if i == 0 or i == len(profile) - 2:
            side = profile[0] if not i else profile[-1]
            sides.append(side)
            ux, uy = side[1][0] - side[0][0], side[1][1] - side[0][1]
            scale = (-1 if not i else 1) * 0.136 / math.hypot(ux, uy)
            other = [(x + uy * scale, y - ux * scale, h + 0.009) for x, y, h in side]
            piece(trim, [*side, *other[::-1]], tint='c8c3b6')
            skirt(trim, other if not i else other[::-1], 0.68, '8d867d')
    return sides


def walks(scene, frame):
    red, purple, trim, stone = Mesh(), Mesh(), Mesh(), Mesh()
    rows = cross_stations()
    north, south = Bank(scene, 1), Bank(scene, -1)
    for bank in (north, south):
        brick_runs(bank, red, purple, trim, stone, rows)
    edges = branch(frame, north, red, trim, rows)
    return (north, south), edges, red, purple, trim, stone
