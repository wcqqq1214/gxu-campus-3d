"""Biyun Lake flags, crossing and the inside bank of the turn.

The 2022 aerial (BV1US4y1V7dg, 00:31) and World Imagery epochs 45134,
13192 and 3692 distinguish the pale court from the red bridge walks.
Edges below the tree canopy and the crossfalls are approximate.
"""

import json
import math
from functools import lru_cache

from activity_drive import WALKS, shift
from court_surfaces import Frame, lit_surface, skirt, stations
from geometry import Mesh
from mainwalk import PROFILES
from student_court import mix

ORIGIN = (280.4307, 11.065)
PLAN = Frame(*ORIGIN, math.atan2(-14.9012, 35.2736))
ANGLE = PLAN.angle
WEST = Frame(231.028, 64.07, math.atan2(-17.498, -9.605))


def local(point):
    x, y = point[0] - PLAN.x, point[1] - PLAN.n
    return x * math.cos(ANGLE) + y * math.sin(ANGLE), y * math.cos(
        ANGLE
    ) - x * math.sin(ANGLE)


def walk(scene, ground):
    """Fit the granite to the cut triangles of the existing paving."""
    walk = scene.objects['site-mainwalk-0-0']
    road = scene.objects['roads']
    verge = [
        scene.objects[k]
        for k in (
            'paving-campus-verge-0-0',
            'paving-campus-verge-0-m1',
            'paving-lake-road-verge',
            'paving-campus-verge-sides',
        )
    ]
    rows = [
        r
        for run in json.loads(PROFILES.read_text())
        for r in (run['rows'][0], run['rows'][-1])
    ]
    bricks, trim = Mesh(), Mesh()

    def seam(x, y, sign, frame=PLAN):
        # Overlap the existing mesh by 11 mm longitudinally. Keep the
        # original width, including the tapered cuts at both ends of the wing.
        r = min(rows, key=lambda row: math.dist((x, y), row[:2]))
        if math.dist((x, y), r[:2]) > 0.012:
            raise ValueError(('Moved lakeside junction', x, y))
        u = (r[0] - frame.x) * math.cos(frame.angle) + (r[1] - frame.n) * math.sin(
            frame.angle
        )

        ends = (r[:3], mix(r[:3], r[3:6], 0.5), r[3:6])
        if frame is WEST:
            # The graded edge in the base has a midpoint as well as both
            # end vertices. Interpolate on the two post-grading triangles.
            ends, _ = shift(ends, WALKS[0])

        def section(t):
            j = int(t > 0.5)
            x, y, _ = mix(ends[j], ends[j + 1], 2 * t - j)
            x += sign * 0.011 * math.cos(frame.angle)
            y += sign * 0.011 * math.sin(frame.angle)
            return x, y

        return u + sign * 0.011, section

    def bridge(first, last, frame=PLAN):
        u0, left = seam(*first, -1, frame)
        u1, right = seam(*last, 1, frame)
        xs = stations(u0, u1, 0.421)
        vs = [0, 0.025, 0.128, 0.245, 0.369, 0.5, 0.65, 0.79, 0.94, 0.98, 1]

        def edge(fn, t):
            p = fn(max(0.009, min(0.991, t)))
            h = lit_surface(walk, *p)
            if not math.isfinite(h):
                raise ValueError(('Open paving return', p))
            return h + 0.012

        @lru_cache(maxsize=None)
        def sample(u, t):
            k = (u - u0) / (u1 - u0)
            x, y = mix(left(t), right(t), k)
            if frame is WEST:
                # Pinch past the convex arcade without entering the column bases.
                p = mix(left(0), right(0), k)
                limit = 1.877 + max(0, (10.85 - u) * 0.136, (u - 14) * 0.066)
                # Hold the inside edge against the columns. The outside
                # edge now follows the straightened road, and the walk fans
                # out between the two without moving the tower approach.
                target = mix(p, frame.xy(u, limit), t)
                if x > target[0] and u0 < u < u1:
                    x, y = target
            h = (
                max(
                    ground(x, y),
                    *[lit_surface(obj, x, y) for obj in verge],
                    lit_surface(road, x, y),
                )
                + 0.043
            )
            if u == u0:
                return x, y, edge(left, t)
            if u == u1:
                return x, y, edge(right, t)
            rim = lit_surface(road, *frame.xy(u, -0.066))
            h = max(h, rim - 0.046 - 0.137 * t)
            h = max(h, edge(left, t) * (1 - k) + edge(right, t) * k)
            return x, y, h

        # Resolve small depressions of the terrain and approach the road
        # shelf gradually. Both cut profiles are fixed endpoints.
        @lru_cache(maxsize=None)
        def point(u, t):
            x, y, h = sample(u, t)
            if u != u0 and u != u1:
                pitch = 0.183 if u0 < -55 or frame is WEST else 0.075
                h = max(
                    h,
                    max(
                        sample(v, k)[2] - pitch * abs(v - u) - 0.191 * abs(t - k)
                        for v in xs
                        if abs(v - u) < 8
                        for k in vs
                    ),
                )
            return x, y, h

        for a, b in zip(xs, xs[1:]):
            for c, d in zip(vs, vs[1:]):
                uv = [(a, c), (b, c), (b, d), (a, d)]
                ps = [point(u, t) for u, t in uv]
                for ids in ((0, 1, 2), (0, 2, 3)):
                    bricks.face(
                        [ps[i] for i in ids],
                        None,
                        [(uv[i][0] / 0.8, uv[i][1] * 3.505) for i in ids],
                    )
            for t in (0, 1):
                ends = [point(a, t), point(b, t)]
                skirt(trim, ends[::-1] if t else ends, 0.697, '8c8982')
        for u in (u0, u1):
            skirt(
                trim,
                [point(u, t) for t in (vs if u == u1 else vs[::-1])],
                0.68,
                '8c8982',
            )

    bridge((223.451, 35.139), (228.878, 32.846))
    bridge((239.731, 28.259), (245.157, 25.966))
    bridge(ORIGIN, (291.285, 6.483))
    bridge((231.028, 64.07), (221.423, 46.572), WEST)
    upper = seam(239.2564, 79.0696, 1, WEST)[1]
    north_return(upper, walk, road, ground, bricks, trim)
    west_bend(walk, bricks, trim)
    turn(scene, bricks, trim, seam(299.426, 3.045, -1)[1], ground)
    from student_shore import shore_walk

    shore_walk(scene, bricks, trim)
    return bricks, trim


def north_return(upper, walk, road, ground, bricks, trim):
    """Continue the widened stone strip to the edge of the dormitory access."""
    rows = []
    for step in range(17):
        t = step / 16
        row = []
        for j in range(11):
            v = j / 10
            x, y = upper(v)
            start = (x, y, lit_surface(walk, *upper(0.01 + 0.98 * v)) + 0.012)
            u, n = 239.985 + 2.43 * v, 83.927 + 0.175 * v
            end = (u, n, lit_surface(road, u, n) + 0.018)
            if not math.isfinite(start[2] + end[2]):
                raise ValueError(('Lost upper return', start, end))
            x, y, z = mix(start, end, t)
            # Round off the inside of the lawn and keep a flush final course.
            x -= 0.37 * v * math.sin(math.pi * t)
            if 0 < step < 16:
                z = max(z, ground(x, y) + 0.032)
            row.append((x, y, z))
        rows.append(row)
    for p, q in zip(rows, rows[1:]):
        for i in range(10):
            for a, b, c in ((p[i], p[i + 1], q[i + 1]), (p[i], q[i + 1], q[i])):
                bricks.face(
                    [a, b, c], None, [(x / 0.8, y / 0.8) for x, y, _ in (a, b, c)]
                )
    for edge in (rows[0], rows[-1], [r[0] for r in rows], [r[-1] for r in rows]):
        skirt(trim, edge, 0.84, '898680')


def west_bend(walk, bricks, trim):
    """Fill the L-shaped corner cut between the two old brick runs."""

    def flag(x, y):
        h = lit_surface(walk, x, y)
        if not math.isfinite(h):
            raise ValueError(('Moved west bend', x, y))
        return x, y, h + 0.013

    def uv(x, y, _):
        dx, dy = x - WEST.x, y - WEST.n
        return (
            (dx * math.cos(WEST.angle) + dy * math.sin(WEST.angle)) / 0.8,
            (dy * math.cos(WEST.angle) - dx * math.sin(WEST.angle)) / 0.8,
        )

    corner = (216.716, 38.011, 2.671)
    inside = (219.136, 40.972, 2.818)
    outline = [
        corner,
        flag(218.046, 37.434),
        flag(219.20, 40.179),
        flag(220.942, 39.452),
        flag(221.302, 40.141),
        flag(218.704, 41.579),
        corner,
    ]
    for i, (p, q) in enumerate(zip(outline, outline[1:])):
        line = [mix(p, q, k) for k in stations(0, 1, 0.254 / math.dist(p, q))]
        if i in (1, 2, 4):
            line = [flag(*r[:2]) for r in line]
        for a, b in zip(line, line[1:]):
            tri = [inside, a, b]
            bricks.face(tri, None, [uv(*p) for p in tri])
        skirt(trim, line, 0.612, '8e8983')


def causeway(scene):
    return next(
        o for o in scene.objects if o.name.endswith('infra-lake-bridge-822812181')
    )


def section(k):
    from east_lake_junctions import NORTH_ARMS, Section

    xy, shore, _ = NORTH_ARMS[k]
    start = Section(
        xy, (shore.xy[0] - xy[0], shore.xy[1] - xy[1]), shore.half, (4.5,) * 3
    )
    return start, shore


def turn(scene, bricks, trim, left, ground):
    """Follow the top road of the stacked junction, not the road underneath."""
    # The curved corner consists of eight chords of the existing junction.
    # These plan stations come from the decoded west causeway. Elevations
    # follow the higher mesh, including the two short vertical curves.
    start, shore = section(2)
    first_height = shore.point(-shore.half)[2]
    a, b = shore.point(-shore.half)[:2], start.point(-start.half)[:2]
    arc = [mix(a, b, k / 15) for k in range(15)]
    arc.extend(
        [
            b,
            (318.817, -5.229),
            (321.592, -5.818),
            (324.968, -6.347),
            (328.599, -6.736),
            (332.14, -6.903),
            (335.247, -6.768),
            (337.574, -6.249),
        ]
    )
    start, shore = section(1)
    arc.extend(
        mix(start.point(start.half)[:2], shore.point(shore.half)[:2], i / 15)
        for i in range(11)
    )
    bridge = causeway(scene)
    parts = {'road', 'asphalt'}
    ts = stations(0, 1, 0.2)
    rows = []
    original = scene.objects['site-mainwalk-0-0']
    for t in ts:
        p = left(t)
        h = lit_surface(original, *left(max(0.012, min(0.988, t))))
        if not math.isfinite(h):
            raise ValueError(('Lost eastern approach', p))
        rows.append((*p, h + 0.011))

    def normal(p, q):
        d = math.dist(p, q)
        return ((p[1] - q[1]) / d, (q[0] - p[0]) / d)

    def bank(row):
        # A narrow stone edge over the graded grass bank. The shoulder
        # tapers towards the lamp and trees on the inside of the bend.
        x, y, z = row[-1]
        length = math.dist(row[0][:2], row[-1][:2])
        nx, ny = (x - row[0][0]) / length, (y - row[0][1]) / length

        def at(d, h):
            return x + d * nx, y + d * ny, h

        bx, by, _ = at(1.19, 0)
        h = ground(bx, by) - 0.078
        return [
            at(0, z + 0.023),
            at(0.141, z + 0.023),
            at(0.152, z - 0.052),
            at(0.51, z - 0.109),
            at(0.874, mix((z,), (h,), 0.57)[0]),
            at(1.19, h),
        ]

    def band(left, right, u, v):
        for i, (a, b, c, d) in enumerate(zip(left, right, right[1:], left[1:])):
            uv = [(u, ts[i]), (v, ts[i]), (v, ts[i + 1]), (u, ts[i + 1])]
            for indices in ((0, 1, 2), (0, 2, 3)):
                bricks.face(
                    [(a, b, c, d)[j] for j in indices],
                    None,
                    [(uv[j][0] / 0.8, uv[j][1] * 3.04) for j in indices],
                )
        skirt(trim, [left[0], right[0]], 1.82, 'acaaa1')
        skirt(trim, [right[-1], left[-1]], 1.82, '89887e')
        e, f = bank(left), bank(right)
        for j, c in enumerate(('b7b4a9', '939083', '819758', '78904e', '72854f')):
            trim.face([e[j], f[j], f[j + 1]], c)
            trim.face([e[j], f[j + 1], e[j + 1]], c)
        skirt(trim, [e[0], f[0]], 0.068, 'a3a092')

    u = 0
    prev = rows
    for i, p in enumerate(arc):
        nx, ny = normal(arc[max(i - 1, 0)], arc[min(i + 1, len(arc) - 1)])

        def xy(d):
            return p[0] + nx * d, p[1] + ny * d

        z = lit_surface(bridge, *xy(-0.049), parts) if i else first_height
        if not math.isfinite(z):
            raise ValueError(('Causeway corner moved', i, p))
        width = 2.37 if i < 19 else max(1.68, 2.37 - 0.183 * (i - 18))
        # At the crossing the paving lands almost flush with the road.
        rise = 0.018 if i >= 23 else 0.055
        outer_drop = 0.068 + 0.092 * max(0, 1 - i / 8)
        row = [(*xy(-0.012 + width * t), z + rise - outer_drop * t) for t in ts]
        j = max(1, math.ceil(math.dist(prev[0][:2], row[0][:2]) / 0.57))
        for k in range(1, j + 1):
            end = [mix(a, b, k / j) for a, b in zip(prev, row)]
            v = u + math.dist(rows[0][:2], end[0][:2])
            band(rows, end, u, v)
            rows = end
            u = v
        prev = row
    skirt(trim, rows, 1.41, '959387')


def zebra(scene):
    """Cross the narrow northern branch. Follow the junction crown exactly."""
    bridge = causeway(scene)
    start, shore = section(1)
    marks = Mesh()

    def at(w, d):
        x, y, _ = mix(start.point(w), shore.point(w), d / math.dist(start.xy, shore.xy))
        z = lit_surface(bridge, x, y, {'asphalt'})
        if not math.isfinite(z):
            raise ValueError(('Lost crossing', w, d))
        return x, y, z + 0.015

    for j in range(6):
        left = (j - 2.5) * 0.667 - 0.169
        xs = stations(1.4, 4.87, 0.25)
        for a, b in zip(xs, xs[1:]):
            # Increasing w is leftwards as seen from the junction.
            marks.face(
                [at(left, a), at(left, b), at(left + 0.338, b), at(left + 0.338, a)],
                'ede9d9',
            )
    return marks


def garden(scene, ground, trim):
    from court_garden import hedge

    plants = Mesh()
    entries = []
    verge = scene.objects['paving-campus-verge-0-0']

    def level(x, n):
        return max(ground(x, n), lit_surface(verge, x, n))

    # Keep the old shade trees either side of the entry and the opening
    # through which the name can be seen from the opposite bank.
    original_trees = [
        (244, 31, 7.8, 1),
        (253, 29, 7.1, 1),
        (286, 13, 10.2, 1),
        (317, 0, 8.7, 0),
        (323, 11, 7.1, 1),
        (325, -2, 8.9, 0),
        (326, 23, 7.8, 1),
        (335, -2, 8.7, 0),
        (338, 8, 7.5, 1),
    ]
    for u, v, h, kind in [
        *((*local((x, n)), h, kind) for x, n, h, kind in original_trees),
        (-50.26, 3.94, 7.18, 1),
        (-45.76, 4.38, 9.28, 0),
        (-36.81, 4.27, 8.39, 0),
        (-28.05, 3.94, 6.54, 1),
        (-13.36, 4.17, 8.43, 1),
        (9.36, 4.19, 8.2, 1),
        (32.38, 4.28, 7.83, 1),
        (42.01, 4.43, 8.24, 0),
        (50.74, 7.18, 7.81, 0),
    ]:
        x, y = PLAN.xy(u, v)
        h0 = level(x, y) + 0.073
        # Root flare over a low mulch disc, with a slightly lighter lip.
        trim.cylinder(x, y, h0 - 0.124, 0.684, 0.236, '788749', 14)
        trim.cylinder(x, y, h0 - 0.033, 0.583, 0.066, '665a42', 14)
        entries.append(PLAN.tree(u, v, h, kind, h0))

    from student_shore import shore_trees

    entries.extend(shore_trees(scene, trim))

    def ribbon(path, w, h, **kwargs):
        row = []
        for p, q in zip(path, path[1:]):
            for t in stations(0, 1, 0.584 / math.dist(p, q))[:-1]:
                x, y = PLAN.xy(*mix(p, q, t))
                row.append((x, y, level(x, y) + 0.012))
        x, y = PLAN.xy(*path[-1])
        row.append((x, y, level(x, y) + 0.012))
        hedge(plants, row, w, h, **kwargs)

    ribbon([(-52.1, 4.41), (-50.67, 4.91)], 0.95, 0.78, lime=True)
    ribbon(
        [(-45.53, 5.57), (-42.7, 5.61)],
        0.95,
        0.78,
        lime=True,
    )
    ribbon([(-39.7, 4.22), (-37, 5.71), (-34.18, 5.27)], 0.89, 0.59, flowers=True)
    ribbon([(-30.94, 4.02), (-29.63, 4.48), (-27.2, 5.18), (-25.51, 4.74)], 0.73, 0.704)
    ribbon(
        [(-26.4, 3.7), (-22.8, 3.69), (-19.3, 3.77), (-15.1, 4.17)],
        0.94,
        0.535,
        flowers=True,
    )
    ribbon(
        [(-24.93, 4.63), (-20, 4.71), (-15.8, 5.34), (-12.4, 5.75), (-10.81, 5.57)],
        0.99,
        0.897,
        lime=True,
    )
    ribbon([(-11.9, 4.23), (-11.28, 4.89), (-10.55, 6.42)], 0.67, 0.48, burgundy=True)
    ribbon(
        [(3.14, 5.46), (5.36, 5.33), (8.16, 5.59), (9.21, 5.23)],
        0.79,
        0.64,
        flowers=True,
    )
    ribbon([(5.63, 7.87), (7.48, 7.32), (9.72, 6.18), (12.48, 4.98)], 1.1, 0.79)
    ribbon([(10.65, 4.09), (12.34, 3.94), (14.72, 3.83)], 0.76, 0.51, lime=True)
    ribbon(
        [(30.44, 4.18), (31.32, 5.15), (33.3, 5.8), (35.62, 6.56)],
        0.97,
        0.83,
        flowers=True,
    )
    return plants, entries


def lakeside(scene, ground, outer, wall, lamps, z):
    from court_surfaces import Deck
    from student_arcade import tower_walk

    bricks, trim = walk(scene, ground)
    deck = Deck(bricks)
    seats = [
        [x, y, round(deck.height(x, y), 5), angle]
        for x, y, angle in (
            (306.0, 1.0, -1.907),
            (329.5, -6.0, -1.571),
            (300.5, -7.0, 1.19),
            (223.5, 49.0, 2.583),
        )
    ]
    plants, roots = garden(scene, ground, trim)
    floor, details, windows = tower_walk(scene, outer, wall, lamps, plants, z)
    yield 'student-floor', '老水塔旋梯平台和两侧入口', floor, 'roads', {}
    yield 'student-return', '塔下背廊、花钵和筒灯', details, 'buildings', {}
    yield 'student/glass', '西侧展廊窗扇', windows, 'buildings', {}
    yield (
        'student-walk',
        '湖畔步道和桥头转角',
        bricks,
        'roads',
        {'GXU_LampSeats': seats},
    )
    yield (
        'student-garden',
        '滨水树池与步道路肩',
        trim,
        'roads',
        {'GXU_CourtTrees': roots},
    )
    yield 'student-crossing', '东侧过街线', zebra(scene), 'roads', {}
    yield 'student-beds', '花篱和草坡', plants, 'vegetation', {}
