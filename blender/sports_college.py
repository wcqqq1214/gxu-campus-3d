"""体育学院 · way/948683812. The taller training hall beyond edge 7 is a separate building."""

import math

from mathutils import Vector

from college_facades import attach, wall_frame
from geometry import Mesh
from humanities_facades import finish
from south_gate import inscription


def _panel(m, a, b, bottom, top, depth, mat):
    m.face(
        [(a, depth, bottom), (b, depth, bottom), (b, depth, top), (a, depth, top)], mat
    )


def _reveal(m, a, b, bottom, top, front, back, mat):
    rim = [(a, front, bottom), (b, front, bottom), (b, front, top), (a, front, top)]
    inner = [(x, back, h) for x, _, h in rim]
    for i in range(4):
        j = (i + 1) % 4
        m.face([rim[i], rim[j], inner[j], inner[i]], mat)


def _lights(m, a, b, sill, head, depth, c, detail):
    """Glazing set behind the reveals, divided transom and external security grille."""
    _panel(m, a, b, sill, head, depth, c['pane'])
    bar = c['frame']
    x = (a + b) / 2
    w = b - a
    count = max(1, round(w / 0.78))
    for i in range(1, count):
        u = a + i * w / count
        m.box(u, depth - 0.035, (sill + head) / 2, 0.052, 0.075, head - sill, bar)
    m.box(x, depth - 0.046, head - 0.46, w, 0.08, 0.062, bar)
    if detail:
        for i in range(1, count * 4):
            u = a + w * i / (count * 4)
            _panel(m, u - 0.012, u + 0.012, sill, head, depth - 0.124, bar)
        for h in (sill + 0.28, sill + 0.68, head - 0.39):
            _panel(m, a, b, h - 0.016, h + 0.016, depth - 0.142, bar)


def _row(m, left, right, bottom, top, openings, depth, wall, c, detail):
    cursor = left
    for x, w, mid, height in openings:
        a, b = x - w / 2, x + w / 2
        sill, head = mid - height / 2, mid + height / 2
        _panel(m, cursor, a, bottom, top, depth, wall)
        _panel(m, a, b, bottom, sill, depth, wall)
        _panel(m, a, b, head, top, depth, wall)
        _reveal(m, a, b, sill, head, depth, depth + 0.21, c['trim'])
        _lights(m, a, b, sill, head, depth + 0.21, c, detail)
        m.box(x, depth - 0.07, sill - 0.05, w + 0.18, 0.29, 0.10, c['trim'])
        cursor = b
    _panel(m, cursor, right, bottom, top, depth, wall)


def _entry(m, half, c, detail):
    # The grille and doors are at the back of the porch. The clear opening
    # between the tiled returns is considerably wider than the door pair.
    tile, wall, frame = c['trim'], c['upper'], c['frame']
    for a, b in ((-half, -2.32), (2.32, half)):
        _panel(m, a, b, -0.55, 3.74, 0, tile)
        if detail:
            for i in range(1, 11):
                h = i * 0.29
                _panel(m, a, b, h, h + 0.016, -0.021, frame)
            for i in range(1, 5):
                u = a + (b - a) * i / 5
                _panel(m, u - 0.008, u + 0.008, -0.32, 2.93, -0.012, frame)
    _reveal(m, -2.32, 2.32, 0.04, 2.94, 0, 1.54, tile)
    _panel(m, -2.32, 2.32, 0.04, 2.94, 1.54, c['pane'])
    m.box(0, -0.23, -0.19, 4.65, 0.47, 0.46, c['paleRoof'])
    m.box(0, -0.64, -0.26, 4.78, 0.36, 0.33, c['paleRoof'])
    for u in (-1.375, 0, 1.375):
        m.box(u, 1.49, 1.46, 0.085, 0.11, 2.87, frame)
    m.box(0, 1.46, 2.34, 4.64, 0.13, 0.095, frame)
    if detail:
        for sign in (-1, 1):
            for i in range(7):
                u = sign * (1.43 + i * 0.137)
                m.box(u, 1.31, 1.18, 0.048, 0.15, 2.28, c['paleRoof'])
            m.box(sign * 0.12, 1.39, 1.15, 0.045, 0.20, 0.65, tile)
    _panel(m, -2.32, 2.32, 2.94, 3.74, 0, tile)
    m.box(0, -0.038, 3.34, 4.82, 0.14, 0.80, tile)
    # The compact web view uses the same four glyphs as the editable facade.
    m.extend(
        inscription(
            '体育学院',
            0,
            -0.14,
            3.34,
            3.50,
            0.62,
            c['ink'],
            False,
            flat=True,
            curve_resolution=2,
        )
    )

    # The upper light is a single stepped outline, with no wall between the lights.
    outline = [
        (-1.59, 3.99),
        (1.59, 3.99),
        (1.59, 5.69),
        (0.54, 5.69),
        (0.54, 6.25),
        (-0.54, 6.25),
        (-0.54, 5.69),
        (-1.59, 5.69),
    ]
    for a, b in ((-half, -1.59), (1.59, half)):
        _panel(m, a, b, 3.74, 6.6, 0, wall)
    _panel(m, -1.59, 1.59, 3.74, 3.99, 0, wall)
    for a, b, h in ((-1.59, -0.54, 5.69), (-0.54, 0.54, 6.25), (0.54, 1.59, 5.69)):
        _panel(m, a, b, h, 6.6, 0, wall)
        _lights(m, a, b, 3.99, h, 0.26, c, detail)
    for (a, h), (b, k) in zip(outline, outline[1:] + outline[:1]):
        m.face([(a, -0.06, h), (b, -0.06, k), (b, 0.26, k), (a, 0.26, h)], tile)
        m.box(
            (a + b) / 2,
            -0.04,
            (h + k) / 2,
            abs(a - b) + 0.105,
            0.14,
            abs(h - k) + 0.105,
            c['rust'],
        )
    for u in (-0.54, 0.54):
        m.box(u, 0.16, 4.84, 0.065, 0.22, 1.70, frame)


def _east(m, half, c, detail):
    # The cream floor projects over the lower rust-coloured wall. Return
    # both ends within the footprint, including the joint to the training hall.
    recess = 0.68
    _reveal(m, -half, half, -0.55, 2.73, 0, recess, c['plaster'])
    lower = [
        (t * half, width, 1.51, 1.65)
        for t, width in ((-0.64, 2.5), (-0.30, 1.05), (0.02, 1.65), (0.60, 1.1))
    ]
    _row(m, -half, half, -0.55, 2.73, lower, recess, c['plaster'], c, detail)
    for x, w, mid, height in lower:
        for sign in (-1, 1):
            m.box(
                x + sign * (w / 2 + 0.06),
                recess - 0.05,
                mid,
                0.12,
                0.16,
                height,
                c['trim'],
            )
        m.box(
            x, recess - 0.05, mid + height / 2 + 0.06, w + 0.24, 0.16, 0.12, c['trim']
        )
    _panel(m, -half, half, 2.73, 3.24, 0, c['plaster'])
    # Dark masonry edging below the east windows follows the rising lawn.
    a, b = -8.92, 6.85
    low, high = 0.10, 0.57
    m.face(
        [(a, 0.04, -0.4), (b, 0.04, -0.4), (b, 0.04, high), (a, 0.04, low)], c['frame']
    )
    m.face(
        [(a, 0.04, low), (b, 0.04, high), (b, recess, high), (a, recess, low)],
        c['trim'],
    )
    for u, h, sign in ((a, low, -1), (b, high, 1)):
        m.face(
            [(u, 0.04, -0.4), (u, recess, -0.4), (u, recess, h), (u, 0.04, h)][::sign],
            c['frame'],
        )
    step = -half * 0.73
    _panel(m, -half, step, 3.24, 4.02, 0, c['upper'])
    _panel(m, -half, step, 5.96, 6.60, 0, c['upper'])
    _reveal(m, -half, step, 4.02, 5.96, 0, 1.14, c['upper'])
    _panel(m, -half, step, 4.02, 5.96, 1.14, c['pane'])
    m.box((step - half) / 2, 0.03, 4.04, step + half, 0.38, 0.13, c['trim'])
    upper = [(t * half, 1.90, 4.93, 1.74) for t in (-0.54, -0.14, 0.30, 0.74)]
    _row(m, step, half, 3.24, 6.60, upper, 0, c['upper'], c, detail)
    for x, w, mid, height in upper:
        h = mid + height / 2
        hood = [(x - 1.06, -0.14, h), (x + 1.06, -0.14, h), (x, -0.14, h + 0.36)]
        m.face(hood, c['rust'])
        for i, a in enumerate(hood):
            b = hood[(i + 1) % 3]
            m.face([b, a, (a[0], 0, a[2]), (b[0], 0, b[2])], c['rust'])
        for sign in (-1, 1):
            m.box(x + sign, -0.047, mid, 0.10, 0.13, height, c['rust'])
    if detail:
        for x, d, h in ((-7.64, 0.38, 5.21), (0.52, -0.29, 3.08), (8.18, -0.29, 3.08)):
            m.box(x, d, h, 0.91, 0.52, 0.64, c['paleRoof'])
            for j in range(6):
                u = x - 0.32 + j * 0.09
                _panel(m, u, u + 0.052, h - 0.23, h + 0.23, d - 0.272, c['frame'])
            for u in (x - 0.32, x + 0.32):
                m.box(u, d + 0.28, h - 0.35, 0.06, 1.04, 0.07, c['frame'])


def _south(m, half, c, detail):
    # Keep the four calibrated street-view window centres in the original
    # frame. The westernmost opening is beyond the photographed sector.
    openings = [
        (-1.5 * half * 2 / 4.55, 1.68, 1.66, 1.28),
        (0.88, 0.87, 1.20, 1.72),
        (2.76, 0.92, 1.23, 1.66),
        (6.34, 0.94, 1.29, 1.68),
        (8.67, 2.30, 1.34, 1.65),
    ]
    _row(m, -half, half, -0.55, 3.24, openings, 0, c['plaster'], c, detail)
    m.box((half - 3.4) / 2, -0.19, 2.81, half + 3.4, 0.48, 0.72, c['plaster'])
    upper = [((i - 1.5) * half * 2 / 4.55, 1.65, 4.8, 1.48) for i in range(4)]
    _row(m, -half, half, 3.24, 6.60, upper, 0, c['upper'], c, detail)


def _court_marker(m, c, detail):
    # College gallery 13 and the southeast street station both show the
    # bronze sweeps in twin hoops. Position and section estimated from the
    # four east bays. Local ground at the centre of the plinth is z + 0.03.
    bronze, rail = c['bronze'], c['metal']
    m.box(0, 0, 0.035, 2.30, 1.61, 0.36, c['frame'])
    m.box(0, 0, 0.90, 0.91, 0.86, 1.39, c['rust'])
    m.box(0, 0, 1.61, 1.01, 0.95, 0.09, bronze)
    n = 28 if detail else 16
    for d in (-0.27, 0.27):
        circle = [
            (
                1.27 * math.cos(i * math.tau / n),
                d,
                2.95 + 1.27 * math.sin(i * math.tau / n),
            )
            for i in range(n)
        ]
        for a, b in zip(circle, circle[1:] + circle[:1]):
            m.line(a, b, 0.032, rail, 5 if detail else 3)
    # Cross sections through two tapered, curved blades in elevation.
    for path in (
        [
            (-0.22, 1.63, 0.22),
            (-0.58, 2.02, 0.27),
            (-0.85, 2.57, 0.21),
            (-0.85, 3.04, 0.16),
            (-0.64, 3.46, 0.17),
            (-0.11, 3.91, 0.06),
        ],
        [
            (0.15, 1.63, 0.11),
            (-0.23, 2.23, 0.26),
            (-0.32, 2.68, 0.34),
            (-0.14, 3.08, 0.29),
            (0.29, 3.42, 0.21),
            (0.98, 3.78, 0.055),
        ],
    ):
        if detail:
            # Round the blade profile without softening the two pointed ends.
            path = (
                [path[0]]
                + [
                    tuple((1 - t) * u + t * v for u, v in zip(a, b))
                    for a, b in zip(path, path[1:])
                    for t in (0.25, 0.75)
                ]
                + [path[-1]]
            )
        prev = None
        for x, h, r in path:
            ring = [(x + r, 0, h), (x, r * 0.78, h), (x - r, 0, h), (x, -r * 0.78, h)]
            if prev:
                for j in range(4):
                    m.face([prev[j - 1], prev[j], ring[j], ring[j - 1]], bronze)
            else:
                m.face(ring[::-1], bronze)
            prev = ring
        m.face(ring, bronze)
        m.ellipsoid(x, 0, h, 0.145, 0.145, 0.145, bronze, 10 if detail else 6, 5)
    m.line((-0.11, 0, 3.91), (0.98, 0, 3.78), 0.075, bronze)
    lip = [(-0.46, 0, 2.32), (0.02, 0, 2.24), (0.53, 0, 2.26), (0.98, 0, 2.46)]
    for a, b in zip(lip, lip[1:]):
        m.line(a, b, 0.12, bronze)
    for d in (-0.27, 0.27):
        m.line((0, 0, 1.62), (0, d, 1.68), 0.055, rail)


def _parapet(m, ring, z, mat):
    # Clockwise plan with one extra vertex above the recessed bay. Mitre the
    # coping at both convex and re-entrant corners, exposing only the steps.
    points = [Vector(p) for p in ring[:-1]]
    points.insert(1, points[0].lerp(points[1], 0.865))
    heights = [7.92, 6.84, 7.41, 7.41, 7.05, 7.05, 7.05, 7.05, 7.05]
    normals = []
    for a, b in zip(points, points[1:] + points[:1]):
        dx, dy = (b - a).normalized()
        normals.append(Vector((dy, -dx)))
    inside = []
    for i, p in enumerate(points):
        a, b = normals[i - 1], normals[i]
        inside.append(p + (a + b) * (0.20 / (1 + a.dot(b))))
    for i, h in enumerate(heights):
        j = (i + 1) % len(points)
        a, b, u, v = points[i], points[j], inside[i], inside[j]
        low, top = z + 6.6, z + h
        m.face([(*b, low), (*a, low), (*a, top), (*b, top)], mat)
        m.face([(*u, low), (*v, low), (*v, top), (*u, top)], mat)
        m.face([(*a, top), (*u, top), (*v, top), (*b, top)], mat)
        if h != heights[i - 1]:
            prev = z + heights[i - 1]
            m.face([(*a, prev), (*u, prev), (*u, top), (*a, top)], mat)


def sports_college(b, z, colors, detail):
    c = dict(colors)
    c.update(
        plaster=finish(colors, 'sportsCollegeTerracotta', (0.46, 0.235, 0.173), 0.82),
        upper=finish(colors, 'sportsCollegeUpperStone', (0.53, 0.498, 0.454), 0.83),
        trim=finish(colors, 'sportsCollegeCreamStone', (0.64, 0.60, 0.51), 0.76),
        pane=finish(colors, 'sportsCollegeGlazing', (0.052, 0.084, 0.107), 0.30, 0.19),
        frame=finish(colors, 'sportsCollegeFrames', (0.22, 0.216, 0.20), 0.61),
        rust=finish(colors, 'sportsCollegeBrickRed', (0.36, 0.094, 0.064), 0.85),
        ink=finish(colors, 'sportsCollegeLettering', (0.024, 0.021, 0.019), 0.58),
        bronze=finish(colors, 'sportsCollegeBronze', (0.65, 0.32, 0.068), 0.30, 0.65),
    )
    ring = b['polygons'][0][0]
    mesh = Mesh()
    roof = Mesh()
    tri = b['roofTriangles'][0]
    for i in range(0, len(tri), 3):
        roof.face([(*ring[j], z + 6.60) for j in tri[i : i + 3]], c['paleRoof'])
    _parapet(roof, ring, z, c['upper'])
    mesh.add_part('L形平屋面与错层女儿墙', roof)
    for edge in range(8):
        frame = wall_frame(ring, edge)
        half = frame[3] / 2
        m = Mesh()
        if edge == 0:
            _east(m, half, c, detail)
        elif edge == 1:
            _entry(m, half, c, detail)
        elif edge == 2:
            _south(m, half, c, detail)
        else:
            # The short northern edge abuts the training hall. The unobserved
            # courtyard repeats the existing two-storey rhythm only on long walls.
            count = round(half * 2 / 3.6) if edge in (3, 4, 6) else 0
            for base, top, mat in ((-0.55, 3.24, 'plaster'), (3.24, 6.60, 'upper')):
                windows = [
                    (
                        (2 * i + 1 - count) * half / count,
                        1.52,
                        1.64 if base < 0 else 4.88,
                        1.50,
                    )
                    for i in range(count)
                ]
                _row(m, -half, half, base, top, windows, 0, c[mat], c, False)

        part = Mesh()
        attach(part, m, frame, z)
        mesh.add_part(
            ('东立面挑廊', '斜角门厅与阶梯窗', '南侧窗区')[edge]
            if edge < 3
            else f'内院及端墙 {edge}',
            part,
        )
    marker = Mesh()
    _court_marker(marker, c, detail)
    part = Mesh()
    attach(part, marker, (-156.0, -431.0, math.radians(52), 0), z)
    mesh.add_part('东庭体育雕塑', part)
    return mesh
