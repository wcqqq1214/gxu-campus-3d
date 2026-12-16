"""Library corner courts and the arcing drive above the Bocui steps.

The outer drive covers the old 2 m path; the two are on different grades.
The inner edge was read against three dated overhead views, using the trees
as a check. The worn surface below the south canopy is interpolated.
"""

import math

from court_garden import shrub
from court_surfaces import open_tree_wells, panel, stations, tree_square

# From the west gallery around to the tip of the south terrace. Each
# cross-section is an outer edge paired with its matching inner shoulder.
# At the turn the drive fans out a little towards the top of the steps.
WEST = [
    ((-71.442, -23.61), (-64.71, -23.61)),
    ((-71.112, -27.84), (-64.61, -27.84)),
    ((-70.435, -32.21), (-63.69, -31.78)),
    ((-69.23, -36.68), (-61.97, -36.38)),
    ((-67.298, -40.13), (-59.86, -40.04)),
    ((-64.314, -44.318), (-57.47, -43.5)),
    ((-60.61, -47.889), (-54.735, -46.2)),
    ((-57.007, -50.872), (-51.197, -48.71)),
    ((-52.804, -53.25), (-47.379, -50.7)),
    ((-48.266, -55.321), (-43.594, -52.11)),
    ((-43.357, -56.764), (-39.463, -53.117)),
    ((-38.139, -57.878), (-35.791, -53.677)),
    ((-33.0, -58.452), (-31.448, -54.108)),
    ((-26.889, -58.553), (-26.889, -54.108)),
    ((-20.193, -58.565), (-20.193, -54.108)),
]
# The eastern terrace meets a narrower curve. Leave the two existing
# trees at x=52.41 and 61.45 to the south of the kerb.
EAST = [
    ((54.68, -36.92), (47.84, -36.92)),
    ((50.242, -40.156), (44.23, -38.548)),
    ((45.581, -43.20), (40.17, -39.545)),
    ((41.368, -44.794), (37.71, -39.968)),
    ((35.409, -45.891), (35.409, -40.23)),
]


def mix(a, b, t):
    return tuple(x + t * (y - x) for x, y in zip(a, b, strict=True))


def bend(sections, cast, trim, level, color):
    stations_by_width = []
    for first, last in zip(sections, sections[1:]):
        run = max(math.dist(p, q) for p, q in zip(first, last, strict=True))
        for r in stations(0, run, 0.43)[:-1]:
            stations_by_width.append(
                [mix(p, q, r / run) for p, q in zip(first, last, strict=True)]
            )
    stations_by_width.append(sections[-1])
    west = sections is WEST

    def at(t, line):
        x, y = mix(*line, t)
        return x, y, level(x, y)

    ts = stations(0, 1, 0.047)
    panel(
        cast, cast, ts[::-1] if west else ts, stations_by_width, at, color, depth=1.46
    )
    # A pale concrete upstand and a narrow dark channel follow the curb.
    # The top strip is segmented to avoid projecting over the lawn when
    # cross-sections rotate through the tighter part of the turn.
    for i, (line, next_line) in enumerate(
        zip(stations_by_width, stations_by_width[1:])
    ):
        a = at(0, line)
        # The 2019 view shows open connections, one to the broad stone
        # flight, the other to the narrow path on the far side of the lane.
        if west and (-60.21 < a[0] < -51.09 or -28.87 < a[1] < -25.53):
            continue

        def edge(line, w, lift):
            x, y, z = at(w / math.dist(*line), line)
            return x, y, z + lift

        def face(points, tint):
            trim.face(points if west else points[::-1], tint)

        low, high = 0.012, 0.051
        inner, outer = 0.244, 0.178
        for w, h, v, k, tint in [
            (inner, low, outer, low, '675f50'),
            (outer, low, outer - 0.012, high, '807666'),
            (outer - 0.012, high, 0, high, 'ab9e88' if i % 5 else 'afa08c'),
            (0, high, 0, 0, '716b5b'),
        ]:
            face(
                [
                    edge(line, w, h),
                    edge(line, v, k),
                    edge(next_line, v, k),
                    edge(next_line, w, h),
                ],
                tint,
            )


def island_edge(trim, level, ground, outline):
    """Mitred stone edging along the inner sweep and both sides of the lawn."""
    directions = []
    corners = outline + [outline[0]]
    for a, b in zip(corners, corners[1:]):
        span = math.dist(a, b)
        directions.append(((a[1] - b[1]) / span, (b[0] - a[0]) / span))

    def inset(i):
        a, b = directions[i - 1], directions[i]
        scale = 1 / (1 + a[0] * b[0] + a[1] * b[1])
        return tuple((p + q) * scale for p, q in zip(a, b, strict=True))

    joints = [inset(i) for i in range(len(outline))]
    joints.append(joints[0])
    prev = None
    for i, (a, b) in enumerate(zip(corners, corners[1:])):
        span = math.dist(a, b)
        for j, d in enumerate(stations(0, span, 0.547)):
            if i and not j:
                continue
            x, y = mix(a, b, d / span)
            dx, dy = mix(joints[i], joints[i + 1], d / span)
            z = level(x, y)

            def point(w, rise):
                return x + dx * w, y + dy * w, z + rise

            top = point(0.151, 0.061)
            row = [
                point(-0.061, 0.014),
                point(-0.018, 0.014),
                point(-0.006, 0.061),
                top,
                (*top[:2], ground(*top[:2]) - 0.036),
            ]
            if prev:
                for k, tint in enumerate(
                    ('796e5f', 'a0937e', 'bfb5a0' if j % 3 else 'b8ad9a', '817567')
                ):
                    trim.face([prev[k], row[k], row[k + 1], prev[k + 1]], tint)
            prev = row


def shoulder(green, level, ground):
    # The old path rides a narrow embankment above the bridge abutment.
    # Ease the exposed bank down to the terrain on the outside of the bend.
    edges = []
    for first, last in zip(WEST[1:6], WEST[2:7]):
        span = math.dist(first[0], last[0])
        for d in stations(0, span, 0.453)[:-1]:
            p, q = (mix(a, b, d / span) for a, b in zip(first, last, strict=True))
            scale = min(1, (-p[1] - 27.84) * 0.44, (-p[0] - 60.61) * 0.39)
            dx, dy = p[0] - q[0], p[1] - q[1]
            edges.append((p, dx - 0.31 * dy, dy + 0.31 * dx, scale))

    def at(t, edge):
        p, dx, dy, scale = edge
        w = (0.006 + (0.06 + 3.09 * scale) * t) / math.hypot(dx, dy)
        x, y = p[0] + dx * w, p[1] + dy * w
        z = ground(x, y)
        crown = level(*p) - 0.052
        return x, y, z - 0.036 + (1 - t) ** 1.4 * scale * max(0, crown - z)

    panel(
        green,
        green,
        stations(0, 1, 0.163),
        edges,
        at,
        lambda i, j, *_: ('707e48', '78854e', '74844b')[(i + j * 3 + i * j) % 3],
        depth=0.18,
    )


def south_corners(cast, flags, trim, strip, level, shade, ground, green):
    bend(WEST, cast, trim, level, shade)
    bend(EAST, cast, trim, level, shade)
    # The lawn is bounded on two sides by paving; its third side opens
    # toward the shutter on the west wing. The upper and lower reaches
    # touch at a single point near the gallery return.
    shoulder(green, level, ground)
    arc = [inner for outer, inner in WEST]
    border = [
        (-48.071, -49.117),
        (-47.783, -46.213),
        (-46.93, -40.68),
        (-46.572, -35.169),
        (-47.174, -33.108),
        (-49.08, -31.126),
        (-53.17, -29.63),
        (-58.659, -27.8),
    ]
    island_edge(trim, level, ground, arc[:9] + border)

    def to_wall(points, wall):
        return [(n, x, wall) for x, n in points]

    strip(flags, to_wall([border[-1], arc[0]], -52.016))
    strip(flags, to_wall(border[3:], -31.682))
    strip(flags, to_wall(arc[12:7:-1] + border[:4], -20.193), 0.535)

    # Carry the eastern landing across to the solid sloping cheek.
    # Its original sharp-edged patch left a line of green around the
    # entrance and a diagonal gap below the stone forecourt.
    def stone(i, j, *_):
        return ('aaa795', 'aca696', 'ada99b')[(i + j * 3 + i * j) % 3]

    # The lower boundary of this triangular infill is almost horizontal.
    # Run courses across it, so no triangles stretch across the changing
    # grade at its tip.
    outline = [end for start, end in EAST[::-1]]
    edge = []
    for a, b in zip(outline, outline[1:]):
        edge.extend(
            mix(a, b, (x - a[0]) / (b[0] - a[0]))
            for x in stations(a[0], b[0], 0.458)[:-1]
        )
    apex = outline[-1]

    def course(t, start):
        x, y = start
        y = y + (apex[1] - y) * t
        return x, y, level(x, y)

    ts = stations(0, 1, 0.128)[::-1]
    panel(flags, flags, ts, edge, course, stone, depth=0.56)
    tip = (*apex, level(*apex))
    for i, (a, b) in enumerate(zip(ts, ts[1:])):
        flags.face([course(a, edge[-1]), course(b, edge[-1]), tip], stone(i, 0))

    def patch(x0, x1, edge):
        def at(x, t):
            y = edge(x) + (-35.148 - edge(x)) * t
            return x, y, level(x, y)

        panel(
            flags,
            flags,
            stations(x0, x1, 0.423),
            stations(0, 1, 0.041),
            at,
            stone,
            depth=0.719,
        )

    patch(23.8, 32, lambda x: -45.3 + 0.14 * (x - 23.8))
    patch(32, 35.409, lambda x: -46.31837 + 0.42737 * (x - 32) / 3.409)


def lawn(frame, plants, ground, flags, slabs, trim, green):
    # The original large tree remains on bare earth inside the turn.
    # Its neighbour at the east edge of the curve stands on a square
    # well cut in the stone apron, well clear of the two bicycle rows.
    x, y, _ = frame.local(186.9, -542.5, 0)
    tree_square(trim, x, y, slabs.height(x, y) + 0.092, 1.944, 0.55, opening=0.494)
    flags = open_tree_wells(flags, [(x, y, 0.918)])
    for x, y, r, h in [
        (-61.73, -29.015, 0.81, 0.745),
        (-60.422, -29.95, 0.854, 0.726),
        (-58.962, -30.628, 0.794, 0.662),
        (-55.302, -32.49, 0.867, 0.957),
        (-53.913, -33.33, 0.906, 0.774),
        (-53.528, -41.97, 0.915, 0.725),
        (-52.07, -42.3, 0.775, 0.728),
    ]:
        shrub(plants, x, y, ground(x, y) - 0.028, r, h, lime=x > -54)
    roots = []
    for x, y, h in [(-59.27, -33.732, 10.18), (-50.276, -39.923, 8.94)]:
        z = ground(x, y) + 0.027
        green.cylinder(x, y, z - 0.078, 0.537, 0.156, '71654a', 12, topr=0.488)
        roots.append(frame.tree(x, y, h, 0, z))
    return flags, roots
