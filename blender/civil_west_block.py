"""The apartment block west of the civil annex, from the 2019 Baidu street views.

South front: stacks of projecting beige balconies with two window columns
between them, and one more stack at the west end of the west wing's short
south wall. East front: the stairwell wall with a column of landing windows.
North front: paired windows either side of a central balcony stack, with the
stair headhouse at the east end whose beige top rises above the parapet.
West front: a blank tiled gable. Only the storey height comes from the
catalogue; bay positions are estimated from the photographs.
"""

import math

from geometry import Mesh

IDS = frozenset({'way/759096576'})

STOREY = 3.3
PLINTH = 0.45
PARAPET = 0.6
# Balcony: width along the wall, projection, slab thickness, parapet height.
BALCONY = (2.4, 1.2, 0.14, 1.05)
# Window: width, height, sill above the floor.
WINDOW = (1.2, 1.5, 0.9)
LANDING = (0.7, 1.1)
# Ring edges from the south-east corner, clockwise. Balcony stack centres and
# window centres in metres from the edge start.
SOUTH = (0, [1.5, 7.4, 13.3, 19.2], [3.75, 5.15, 9.65, 11.05, 15.55, 16.95, 21.9])
WING_SOUTH = (2, [1.5], [4.4, 6.2])
WING_NORTH = (4, [], [2.4, 5.75, 9.1])
NORTH = (6, [10.0], [4.0, 6.2, 12.9, 14.7])
EAST = 7
BAYS = {
    edge: (stacks, windows)
    for edge, stacks, windows in (SOUTH, WING_SOUTH, WING_NORTH, NORTH)
}
# Stair headhouse over the north-east corner: width, depth, height.
HEADHOUSE = (4.2, 5.2, 3.3)


def walls(ring):
    """Edges of the ring with unit direction, length and outward normal.

    Catalogued rings run clockwise, so the outward side is on the left of the
    direction of travel; counter-clockwise rings take the other side.
    """
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:]))
    side = -1.0 if area < 0 else 1.0
    for a, end in zip(ring, ring[1:]):
        dx, dy = end[0] - a[0], end[1] - a[1]
        length = math.hypot(dx, dy)
        ux, uy = dx / length, dy / length
        yield a, (ux, uy), length, (side * uy, -side * ux), math.atan2(uy, ux)


def build(b, z, C, detail):
    mesh = Mesh()
    h = b['height']
    floors = round(h / STOREY)
    edges = list(walls(b['polygons'][0][0]))

    def box(edge, s, out, height, w, d, ht, mat):
        a, u, _, n, angle = edge
        mesh.box(
            a[0] + u[0] * s + n[0] * out,
            a[1] + u[1] * s + n[1] * out,
            z + height,
            w,
            d,
            ht,
            C[mat],
            angle,
        )

    def window(edge, s, floor, size=WINDOW):
        w, ht, sill = size
        mid = floor * STOREY + sill + ht / 2
        if detail:
            box(edge, s, 0.0, mid, w, 0.06, ht, 'dark')
            box(edge, s, 0.02, mid, w - 0.1, 0.06, ht - 0.1, 'residenceGlass')
            box(edge, s, 0.03, mid, 0.05, 0.06, ht - 0.1, 'white')
        else:
            box(edge, s, 0.03, mid, w, 0.06, ht, 'residenceGlass')

    def balcony(edge, s, floor):
        w, p, t, ph = BALCONY
        base = floor * STOREY
        box(edge, s, p / 2, base - t / 2, w, p, t, 'stone')
        box(edge, s, p - 0.06, base + ph / 2, w, 0.12, ph, 'stone')
        for side in (-1, 1):
            box(
                edge,
                s + side * (w / 2 - 0.06),
                (p - 0.12) / 2,
                base + ph / 2,
                0.12,
                p - 0.12,
                ph,
                'stone',
            )
        box(edge, s, 0.03, base + 1.15, 1.4, 0.06, 2.2, 'residenceGlass')

    for poly, triangles in zip(b['polygons'], b['roofTriangles']):
        flat = [v for ring in poly for v in ring[:-1]]
        for i in range(0, len(triangles), 3):
            tri = triangles[i : i + 3]
            p, q, r = (flat[k] for k in tri)
            # Roof triangles are catalogued counter-clockwise; keep them facing up.
            if (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]) < 0:
                tri = tri[::-1]
            mesh.face([(flat[k][0], flat[k][1], z + h) for k in tri], C['paleRoof'])

    for index, edge in enumerate(edges):
        a, u, length, n, _ = edge
        end = (a[0] + u[0] * length, a[1] + u[1] * length)
        for low, high, mat in ((0.0, PLINTH, 'stone'), (PLINTH, h, 'white')):
            quad = [
                (a[0], a[1], z + low),
                (end[0], end[1], z + low),
                (end[0], end[1], z + high),
                (a[0], a[1], z + high),
            ]
            mesh.face(quad if n[0] * u[1] - n[1] * u[0] > 0 else quad[::-1], C[mat])
        # The headhouse walls continue the wall line above the roof, so the
        # parapet stops at them instead of sharing their outer faces.
        start, stop = 0.0, length
        if index == NORTH[0]:
            stop = length - HEADHOUSE[0]
        elif index == EAST:
            start = HEADHOUSE[1]
        box(
            edge,
            (start + stop) / 2,
            -0.12,
            h + PARAPET / 2,
            stop - start,
            0.24,
            PARAPET,
            'white',
        )
        plan = BAYS.get(index)
        if plan:
            stacks, windows = plan
            for floor in range(floors):
                for s in windows:
                    window(edge, s, floor)
                if floor:
                    for s in stacks:
                        balcony(edge, s, floor)
        elif index == EAST:
            for floor in range(floors - 1):
                window(
                    edge,
                    5.0,
                    floor,
                    (LANDING[0], LANDING[1], STOREY / 2 - LANDING[1] / 2),
                )

    # Stair headhouse over the north-east corner, with a window to the north
    # and to the east.
    a, u, length, n, angle = edges[NORTH[0]]
    cx = a[0] + u[0] * (length - HEADHOUSE[0] / 2) + n[0] * (-HEADHOUSE[1] / 2)
    cy = a[1] + u[1] * (length - HEADHOUSE[0] / 2) + n[1] * (-HEADHOUSE[1] / 2)
    mesh.box(
        cx,
        cy,
        z + h + HEADHOUSE[2] / 2,
        HEADHOUSE[0],
        HEADHOUSE[1],
        HEADHOUSE[2],
        C['stone'],
        angle,
        bottom=False,
    )
    mesh.box(
        cx + n[0] * HEADHOUSE[1] / 2,
        cy + n[1] * HEADHOUSE[1] / 2,
        z + h + 1.75,
        HEADHOUSE[0] - 1.6,
        0.06,
        1.5,
        C['residenceGlass'],
        angle,
    )
    mesh.box(
        cx + u[0] * HEADHOUSE[0] / 2,
        cy + u[1] * HEADHOUSE[0] / 2,
        z + h + 1.75,
        HEADHOUSE[1] - 1.6,
        0.06,
        1.5,
        C['residenceGlass'],
        angle + math.pi / 2,
    )
    return mesh
