"""Existing East High faculty apartments. Heights and roof crowns are estimates."""

import math

from college_facades import attach, wall_frame
from courtyard_homes import grille
from geometry import Mesh
from humanities_facades import finish

IDS = frozenset(
    'east-north/old-high-' + station
    for station in (
        '9',
        '6',
        'mid-n-center',
        'mid-n-east',
        'mid-s-west',
        'mid-s-east',
        'south-west',
        'south-center',
        'south-east',
    )
)


# The two views along the north lane show paired arched shelters. The
# eastern tower is visible from the opposite lane, including its west return.
NORTH = {'east-north/old-high-6', 'east-north/old-high-mid-n-center'}
EAST = 'east-north/old-high-mid-n-east'


def shelter(m, width, C):
    radius = width * 0.39
    for x in (-radius, radius):
        for y in (-1.54, -0.06):
            m.box(x, y, 1.34, 0.085, 0.085, 2.74, C['metal'])
    for i in range(10):
        a = radius * (i / 5 - 1)
        b = radius * ((i + 1) / 5 - 1)
        za, zb = [3.07 - 0.40 * (x / radius) ** 2 for x in (a, b)]
        m.face([(a, -1.65, za), (b, -1.65, zb), (b, 0, zb), (a, 0, za)], C['slate'])
        m.face(
            [
                (a, -1.65, za - 0.07),
                (b, -1.65, zb - 0.07),
                (b, -1.65, zb),
                (a, -1.65, za),
            ],
            C['metal'],
        )


def lane(mesh, b, z, C, detail):
    ring = b['polygons'][0][0]
    east = b['id'] == EAST
    h = b['height']
    wall = finish(C, 'eastHighPlaster', (0.70, 0.56, 0.50), 0.83)
    shade = finish(C, 'eastHighShadow', (0.105, 0.111, 0.119), 0.51)
    clear = 3.20
    mesh.extrude(
        b['polygons'], b['roofTriangles'], z + clear, h - clear, wall, C['slate']
    )
    # Close the soffit and carry the unobserved wings down to the original line.
    tri = b['roofTriangles'][0]
    for i in range(0, len(tri), 3):
        mesh.face([(*ring[k], z + clear) for k in reversed(tri[i : i + 3])], C['stone'])
    core = ring[13:-1] + ring[:7] if east else ring[3:17]
    mesh.extrude([[core + [core[0]]]], [[]], z, clear, wall)
    spans = {7: 2, 9: 2, 11: 2} if east else {19: 1, 21: 1, 23: 1, 31: 1, 33: 1, 35: 1}
    for edge, n in spans.items():
        frame = wall_frame(ring, edge)
        m = Mesh()
        width = frame[3]
        w = width / n
        for k in range(n + 1):
            x = (k - n / 2) * (width - 0.48) / n
            m.box(x, 0.40, clear / 2, 0.40, 0.84, clear, wall)
            m.box(x, -0.09, (h + clear) / 2, 0.24, 0.23, h - clear, C['pink'])
        m.box(0, 0.15, clear + 0.12, width, 0.56, 0.25, wall)
        if not east and edge in (23, 31):
            shelter(m, width, C)
        for k in range(n):
            x = (k + 0.5 - n / 2) * w
            for j in range(1, b['levels']):
                bottom = j * 3 + 0.66
                m.box(x, -0.044, bottom + 1.02, w - 0.82, 0.12, 2.04, shade)
                if detail:
                    m.box(x, -0.15, bottom - 0.09, w - 0.60, 0.38, 0.18, C['pink'])
                    grille(
                        m,
                        x,
                        -0.245,
                        bottom,
                        w - 0.76,
                        2.04,
                        C['paleRoof'],
                        0.22 if j < 6 else 0.42,
                    )
        attach(mesh, m, frame, z)
    if east:
        frame = wall_frame(ring, 6)
        m = Mesh()
        for j in range(1, b['levels']):
            m.box(1.3, -0.05, 3 * j + 1.63, 0.87, 0.14, 1.06, shade)
            m.box(3.1, -0.10, 3 * j + 1.63, 1.81, 0.26, 1.94, shade)
            if detail:
                grille(m, 3.1, -0.29, 3 * j + 0.66, 1.81, 1.94, C['metal'], 0.23)
        attach(mesh, m, frame, z)
        # The short west wing behind the end wall appears at the left of
        # the southern view. Its two returns carry separate screened stacks.
        for edge in (1, 3):
            frame = wall_frame(ring, edge)
            m = Mesh()
            w = frame[3] - 0.62
            for j in range(1, b['levels']):
                m.box(0, -0.075, 3 * j + 1.64, w, 0.19, 1.84, shade)
                m.box(0, -0.14, 3 * j + 0.61, w + 0.24, 0.32, 0.22, wall)
                if detail:
                    grille(m, 0, -0.23, 3 * j + 0.72, w, 1.84, C['metal'], 0.3)
            attach(mesh, m, frame, z)
        return {6, 7, 9, 11}
    units = (
        {25: (1, 2), 29: (1,)}
        if b['id'] == 'east-north/old-high-6'
        else {25: (2,), 29: (1, 2)}
    )
    for edge in (25, 27, 29):
        frame = wall_frame(ring, edge)
        m = Mesh()
        for j in range(1, b['levels']):
            m.box(
                0,
                -0.045,
                3 * j + 1.56,
                frame[3] - 0.48,
                0.13,
                2.52 if edge == 27 else 1.08,
                shade,
            )
            if detail and j in units.get(edge, ()):
                m.box(0, -0.20, 3 * j + 0.63, 0.77, 0.44, 0.5, C['paleRoof'])
                m.box(0, -0.43, 3 * j + 0.63, 0.39, 0.05, 0.38, C['metal'])
        attach(mesh, m, frame, z)
    return set()


def build(b, z, C, detail):
    mesh = Mesh()
    ring = b['polygons'][0][0]
    h = b['height']
    if b['id'] in NORTH or b['id'] == EAST:
        replaced = lane(mesh, b, z, C, detail)
    else:
        replaced = set()
        mesh.extrude(b['polygons'], b['roofTriangles'], z, h, C['white'], C['slate'])
    # Represent the repeated horizontal openings on long faces as recessed bands.
    for edge, (a, end) in enumerate(zip(ring, ring[1:])):
        dx, dy = end[0] - a[0], end[1] - a[1]
        width = math.hypot(dx, dy)
        if width < 6 or edge in replaced:
            continue
        ux, uy = dx / width, dy / width
        left = (a[0] + ux + uy * 0.04, a[1] + uy - ux * 0.04)
        right = (end[0] - ux + uy * 0.04, end[1] - uy - ux * 0.04)
        for level in range(1, b['levels'], 1 if detail else 2):
            sill = z + level * h / b['levels'] + 0.8
            mesh.face(
                [
                    (*left, sill),
                    (*right, sill),
                    (*right, sill + 1.25),
                    (*left, sill + 1.25),
                ],
                C['glass'],
            )
    # Each of the nine roofs shows a central reddish pyramidal crown.
    x, y = b['center']
    longest = max(zip(ring, ring[1:]), key=lambda edge: math.dist(*edge))
    angle = math.atan2(longest[1][1] - longest[0][1], longest[1][0] - longest[0][0])
    c, s = math.cos(angle), math.sin(angle)
    mesh.box(x, y, z + h + 0.7, 8, 7, 1.4, C['stone'], angle, bottom=False)
    corners = [
        (x + u * c - v * s, y + u * s + v * c, z + h + 1.4)
        for u, v in ((-4.6, -4), (4.6, -4), (4.6, 4), (-4.6, 4))
    ]
    for a, end in zip(corners, corners[1:] + corners[:1]):
        mesh.face([a, end, (x, y, z + h + 4)], C['red'])
    return mesh
