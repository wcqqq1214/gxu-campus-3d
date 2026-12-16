"""School of Arts courtyard. See the school group photographs (1158/4545)
and the 2024 cleaning record (1011/3224). Retain the two existing trees,
their actual soil levels, the paved opening and the circular stair access.
Bed sizes, branch forms and the worn patch of yellow paving are estimates.
"""

import math

from court_garden import leaf_cluster, planter, point, seed
from court_surfaces import Frame, existing_deck, stations
from geometry import Mesh


def bough(mesh, spine, widths, color, sides=8):
    """Round a tapered branch at each fork. Keep one connected bark surface."""
    from mathutils import Vector

    control = [(Vector(p), r) for p, r in zip(spine, widths, strict=True)]
    line = [control[0]]
    for (a, r), (b, s) in zip(control, control[1:]):
        for t in (0.21, 0.79):
            line.append((a.lerp(b, t), r + (s - r) * t))
    line.append(control[-1])
    prev = None
    u = None
    for j, (origin, radius) in enumerate(line):
        t = (line[min(j + 1, len(line) - 1)][0] - line[max(0, j - 1)][0]).normalized()
        u = (
            t.orthogonal().normalized()
            if u is None
            else (u - t * t.dot(u)).normalized()
        )
        v = t.cross(u)
        circle = []
        for i in range(sides):
            a = math.tau * i / sides
            circle.append(tuple(origin + radius * (u * math.cos(a) + v * math.sin(a))))
        if prev:
            for i in range(sides):
                mesh.face([prev[i - 1], prev[i], circle[i], circle[i - 1]], color)
        prev = circle
    mesh.face(prev, color)


def shade_tree(bark, leaves, x, y, z, scale):
    """Fluted root flare and spreading scaffold around the existing trunk."""
    rng = seed(x, y)

    def at(angle, r, h):
        return (
            x + scale * r * math.cos(angle),
            y + scale * r * math.sin(angle),
            z + scale * h,
        )

    tints = ('544434', '6b5743', '72614c', '564735', '645241')
    # Angular buttresses merge with the soil and disappear into the
    # taper of the real template before the first fork.
    previous = None
    for h, r, flute in (
        (-0.11, 0.702, 0.44),
        (0.12, 0.583, 0.327),
        (0.48, 0.427, 0.173),
        (1.35, 0.368, 0.087),
        (2.54, 0.302, 0.048),
        (3.28, 0.205, 0.029),
        (4.06, 0.086, 0.015),
    ):
        row = [
            at(
                i * math.tau / 28 + h * 0.077,
                r + (i % 2) * flute * (0.85 + 0.15 * math.cos(i * 3)),
                h,
            )
            for i in range(28)
        ]
        if previous:
            for j in range(28):
                bark.face(
                    [previous[j - 1], previous[j], row[j], row[j - 1]],
                    tints[(j + 2 * (j % 2)) % 5],
                )
        previous = row
    for i in range(7):
        a = i * 2.4 + rng.uniform(-0.16, 0.16)
        p = at(a, 0.116, 1.456 + 0.215 * (i % 4))
        elbow = at(a, 0.824, 2.882 + 0.283 * (i % 3))
        b = a + rng.uniform(-0.31, 0.21)
        fork = at(b, 2.472, 3.211 + 0.35 * (i % 4))
        knee = at(a - 0.063, 0.518, 2.37 + 0.293 * (i % 3))
        bend = at(b + 0.1, 1.81, 2.907 + 0.269 * (i % 4))
        bough(
            bark,
            [p, knee, elbow, bend, fork],
            [v * scale for v in (0.27, 0.223, 0.196, 0.131, 0.094)],
            tints[i % 5],
        )
        for s in (-1, 1):
            branch = b + s * 0.226
            tip = at(branch, rng.uniform(3.17, 4.35), rng.uniform(4.42, 5.943))
            join = at(branch - 0.09 * s, 3.075, (fork[2] - z) / scale + 0.267)
            bough(
                bark,
                [fork, join, tip],
                [0.092 * scale, 0.072 * scale, 0.029 * scale],
                '594d3c',
                6,
            )
            leaf_cluster(
                leaves,
                *tip,
                scale * rng.uniform(1.33, 1.998),
                scale * rng.uniform(1.12, 1.834),
            )
    for i in range(8):
        a = i * math.pi / 4 + 0.26
        bough(
            bark,
            [
                at(a, 0.218, 0.83),
                at(a + 0.127, 0.434, 0.232),
                at(a, 0.89, 0.107),
                at(a - 0.12, 1.307, -0.069),
            ],
            [d * scale for d in (0.161, 0.135, 0.079, 0.048)],
            tints[(i + 2) % 5],
            6,
        )
    for i in range(6):
        a = math.tau * i / 6
        leaf_cluster(
            leaves, *at(a, 2.91, 6.145 + 0.204 * (i % 3)), 1.884 * scale, 1.86 * scale
        )


def seat(frame, deck, ground, trim, bark, plants, row, pit):
    x, y, height, _ = row
    radius = pit['pitRadius']
    half = radius + 0.461
    base = ground(x, y)
    at = Frame(x, y, frame.angle)
    grades = [deck.height(*at.xy(i * half, j * half)) for i in (-1, 1) for j in (-1, 1)]
    top = max(grades) + 0.376
    surround = Mesh()
    # A continuous red face with individually jointed pale coping stones.
    # Leave the centre open, including the roots of the original tree.
    for i in range(4):
        theta = i * math.pi / 2

        def side(a, b, lo, hi, h, t, tint):
            cx, cy = point(0, 0, theta, (a + b) * 0.5, (lo + hi) * 0.5)
            surround.box(cx, cy, h, b - a, hi - lo, t, tint, theta)

        side(-half, half - 0.334, half - 0.334, half, top - 0.395, 0.676, '913f32')
        side(-half, half - 0.371, half - 0.371, half, top - 0.115, 0.092, 'bd5542')
        side(
            -half + 0.019,
            half - 0.357,
            half - 0.337,
            half - 0.018,
            top - 0.454,
            0.199,
            '693d34',
        )
        xs = stations(-half - 0.043, half - 0.426, 0.804)
        for j, (a, b) in enumerate(zip(xs, xs[1:])):
            side(
                a + 0.003,
                b - 0.003,
                half - 0.426,
                half + 0.043,
                top - 0.036,
                0.072,
                ('ae9b89', 'b5a28e', 'aa9886')[(i + j) % 3],
            )
        side(
            -half,
            half - 0.426,
            half - 0.048,
            half,
            0.5 * (top + base) - 0.01,
            0.023,
            'a14436',
        )
    trim.extend(at.place(surround))
    for i in range(24):
        a = i * math.tau / 24
        cx, cy = at.xy(math.cos(a) * radius * 0.888, math.sin(a) * radius * 0.888)
        leaf_cluster(
            plants, cx, cy, ground(cx, cy) + 0.135, 0.202, 0.219 + 0.035 * (i % 4)
        )
    shade_tree(bark, plants, x, y, base, height / 11)


def yellow_court(frame, deck, tiles):
    # The cleaning photograph shows worn ochre tiles offset towards the
    # north half. Preserve the square 180 mm bond and the original joints.
    rng = seed(*frame.xy(10, 18))
    palette = ('b89a46', 'b29549', 'b39952', 'b79b49', 'b19855', 'b6903b')
    for i in range(46, 84):
        for j in range(95, 143):
            a = i * 0.18 + 0.006
            b = j * 0.18 + 0.006
            wear = rng.random()
            if wear < 0.037:
                continue
            tint = (
                palette[(i * 3 + j + int(wear * 10)) % 6] if wear > 0.117 else 'a59973'
            )
            outline = [
                frame.xy(a + u, b + v)
                for u, v in ((0, 0), (0.169, 0), (0.169, 0.169), (0, 0.169))
            ]
            tiles.extend(deck.patch.cut(outline, lambda *_: tint, 0.009, convex=True))


def courtyard(scene, site, ground, trim, plants, bark):
    court = existing_deck(
        scene.objects['site-arts-east-courtyard'], {'artsCourtPavers'}
    )
    frame = Frame(*site['origin'], site['angle'])
    for row, pit in zip(site['treeCandidates'], site['trees'], strict=True):
        seat(frame, court, ground, trim, bark, plants, row, pit)
    yellow_court(frame, court, trim)
    # Two clusters at the base of the studio wings. Do not obstruct
    # the open area for events or the connection to the stair landings.
    for j, (u, v) in enumerate(
        (
            (2.17, 30.961),
            (2.953, 30.85),
            (4.802, 30.976),
            (7.939, 0.982),
            (8.783, 0.915),
            (23.67, 30.93),
            (26.84, 27.64),
            (26.954, 26.762),
        )
    ):
        x, y = frame.xy(u, v)
        planter(
            trim,
            plants,
            x,
            y,
            court.height(x, y) - 0.012,
            (1.09, 0.79, 1.21)[j % 3],
            tall=j % 3 != 1,
            lime=j % 3 == 1,
        )
