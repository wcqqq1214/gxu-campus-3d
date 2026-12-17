"""Graded road and pedestrian connections around the east campus lakes, in metres."""

import math
from dataclasses import dataclass

from mathutils import Vector
from mathutils.geometry import tessellate_polygon


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def grade(t):
    """Constant running grade between two short parabolic vertical curves."""
    transition = 0.18
    if t < transition:
        return t * t / (2 * transition * (1 - transition))
    if t > 1 - transition:
        return 1 - grade(1 - t)
    return (t - transition / 2) / (1 - transition)


@dataclass(frozen=True)
class Section:
    # Travel bearing points away from a junction, or from the bridge to shore.
    xy: tuple
    direction: tuple
    half: float
    # Right, centre and left elevations from the decoded road surface.
    levels: tuple
    walk: float = 0
    kerb: float = 0
    paving: str = 'stone'

    def point(self, offset, lift=0):
        dx, dy = self.direction
        length = math.hypot(dx, dy)
        z = self.levels[1]
        edge = self.levels[2 if offset > 0 else 0]
        return (
            self.xy[0] - dy / length * offset,
            self.xy[1] + dx / length * offset,
            z + (edge - z) * abs(offset) / self.half + lift,
        )


def top_face(mesh, vertices, material):
    # A sidewalk ending in a flush tie reduces to a triangle.
    pts = list(dict.fromkeys(vertices))
    if len(pts) < 3:
        return
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    if abs(area) > 1e-8:
        mesh.face(pts if area > 0 else pts[::-1], material)


def fascia(mesh, a, b, za, zb, mat):
    mesh.face([(*a[:2], za), (*b[:2], zb), b, a], mat)


def approach(mesh, C, start, end, material, floor, *, slope=0):
    count = max(4, math.ceil(math.dist(start.xy, end.xy) / 1.2))
    for side in (-1, 1):

        def section(t):
            s = grade(t)

            def at(a, b):
                xy = mix(a, b, t)
                if slope:
                    # Cubic starts tangent to the deck and levels out at the street.
                    dz = (b[2] - a[2]) * t * t * (3 - 2 * t) + math.dist(
                        a[:2], b[:2]
                    ) * slope * t * (1 - t) ** 2
                else:
                    dz = (b[2] - a[2]) * s
                return (*xy[:2], a[2] + dz)

            def vertices(row):
                curb = side * (row.half - row.walk)
                return (
                    row.point(0),
                    row.point(curb),
                    row.point(curb, row.kerb),
                    row.point(side * row.half, row.kerb),
                )

            return [at(a, b) for a, b in zip(vertices(start), vertices(end))]

        prev = section(0)
        for i in range(1, count + 1):
            row = section(i / count)
            top_face(mesh, [prev[0], row[0], row[1], prev[1]], C[material])
            if start.walk or end.walk:
                top_face(mesh, [prev[2], row[2], row[3], prev[3]], C[start.paving])
                face = [prev[1], row[1], row[2], prev[2]]
                mesh.face(face if side > 0 else face[::-1], C['curb'])
            a, b = (prev[3], row[3]) if side < 0 else (row[3], prev[3])
            fascia(mesh, a, b, floor, floor, C['bridgeEdge'])
            if material in ('asphalt', 'road'):
                # On the landward road approaches, feather the verge below the
                # existing terrain beyond a low kerb. Pinch it out at each tie.
                def shoulder(p, t):
                    nx, ny = mix(start.direction, end.direction, t)
                    length = math.hypot(nx, ny)
                    width = 2.2 * min(1, t * 5, (1 - t) * 5)
                    return (
                        p[0] - side * ny / length * width,
                        p[1] + side * nx / length * width,
                        p[2] - 0.14 - 0.9 * width,
                    )

                old, new = prev[3], row[3]
                top_face(
                    mesh,
                    [
                        (*old[:2], old[2] - 0.14),
                        shoulder(old, (i - 1) / count),
                        shoulder(new, i / count),
                        (*new[:2], new[2] - 0.14),
                    ],
                    C['grass'],
                )
                if (
                    material == 'asphalt'
                    # Two-lane approaches only. The activity centre service
                    # drive runs through a pedestrian crossing at the bridge.
                    and start.half >= 3
                    and side == 1
                    and 1 < i < count - 1
                    and i % 7 in (2, 3)
                ):
                    # Paint sits on this graded surface through the approach.
                    line = [
                        mix(p[0], p[1], f)
                        for p, f in ((prev, 0), (row, 0), (row, 0.035), (prev, 0.035))
                    ]
                    top_face(
                        mesh, [(x, y, z + 0.013) for x, y, z in line], C['roadYellow']
                    )
            prev = row


# Inner sections follow the mapped branches. Outer sections span the adjoining
# road, including its crossfall. The shared junction belongs to one LOD owner.
NORTH_ARMS = (
    (
        (346.2, -15.9),
        Section((375, -13.5), (1, 0.081), 3.8, (3.677, 3.892, 4.098)),
        'asphalt',
    ),
    (
        (340.9, -5.6),
        Section((343.6, 11.5), (0.10, 1), 2.15, (3.997, 3.943, 3.889)),
        'asphalt',
    ),
    (
        (315.5, -8.16),
        Section((300, -1.57), (-1, 0.422), 3.8, (3.995, 3.941, 3.847)),
        'asphalt',
    ),
)
SOUTH_ARMS = (
    (
        (335, -75.9),
        Section((354, -78.9), (1, -0.14), 0.85, (3.45, 3.466, 3.464)),
        'path',
    ),
    (
        (315.3, -78.1),
        Section((292, -82.55), (-1, -0.192), 3.80, (3.447, 3.387, 3.327)),
        'asphalt',
    ),
    (
        (327.2, -84.5),
        Section((334, -118), (0.198, -0.98), 3.80, (3.146, 3.143, 3.146)),
        'asphalt',
    ),
)


ISLAND_ARMS = (
    (
        (224, 155),
        Section((238.2, 185), (0.427, 0.904), 2.15, (1.275, 1.328, 1.389)),
        'road',
    ),
    (
        (216, 155),
        Section((209.5, 170.4), (-0.40, 0.917), 2.15, (2.013, 2.11, 2.266)),
        'road',
    ),
    (
        (210, 144.8),
        Section((200.5, 143.3), (-0.988, -0.157), 2.15, (2.77, 2.743, 2.721)),
        'road',
    ),
)


def junction(mesh, C, centre, bridge_sections, arms, floor, *, surface='asphalt'):
    rows = list(bridge_sections)
    for xy, end, mat in arms:
        direction = (end.xy[0] - xy[0], end.xy[1] - xy[1])
        start = Section(xy, direction, end.half, (centre[2],) * 3)
        approach(mesh, C, start, end, mat, floor)
        rows.append(start)
    rows.sort(key=lambda s: math.atan2(s.xy[1] - centre[1], s.xy[0] - centre[0]))
    perimeter = []
    for a, b in zip(rows, rows[1:] + rows[:1]):
        # Road fans share the exact deck edges, then a curved corner carries
        # both the carriageway edge and the outer sidewalk around the turn.
        inner = a.half - a.walk
        perimeter.extend((a.point(-inner), a.point(0), a.point(inner)))

        if arms is NORTH_ARMS and a.paving == 'stone' and a.walk:
            for i in range(-3, 4):
                # The crossing lies on the roadway immediately north of the
                # pale stone bridge, visible in the panorama from the junction.
                pts = [
                    tuple(
                        c + v - b0
                        for c, v, b0 in zip(
                            mix(centre, a.point(0), t),
                            a.point(i * 0.84 + off),
                            a.point(0),
                        )
                    )
                    for off, t in (
                        (-0.22, 0.63),
                        (0.22, 0.63),
                        (0.22, 0.96),
                        (-0.22, 0.96),
                    )
                ]
                top_face(mesh, [(x, y, z + 0.013) for x, y, z in pts], C['roadWhite'])

        # Both edges leave the deck perpendicular to its end section. A curve
        # pulled straight toward the hub can fold back over the wider sidewalk.
        handle = min(3.6, 0.3 * math.dist(a.point(a.half)[:2], b.point(-b.half)[:2]))

        def tangent_point(p, direction, turn):
            rx, ry = p[0] - centre[0], p[1] - centre[1]
            dx, dy = -direction[0], -direction[1]
            if turn * (rx * dy - ry * dx) < 0:
                # A very acute side path would turn back into its own road fan.
                dx, dy = -rx - turn * 0.15 * ry, -ry + turn * 0.15 * rx
            scale = handle / math.hypot(dx, dy)
            return (p[0] + scale * dx, p[1] + scale * dy, p[2])

        def corner(p, q, t):
            if min(a.half, b.half) <= 1.1 or (a.xy == NORTH_ARMS[2][0] and b.walk):
                # The bank footpaths meet the pavement at a flush splay.
                return (*mix(p, q, t)[:2], p[2] + grade(t) * (q[2] - p[2]))
            p1, q1 = tangent_point(p, a.direction, 1), tangent_point(q, b.direction, -1)
            mid = mix(p1, q1, t)
            xyz = mix(mix(mix(p, p1, t), mid, t), mix(mid, mix(q1, q, t), t), t)
            return (*xyz[:2], p[2] + grade(t) * (q[2] - p[2]))

        def arc(t):
            inside = corner(a.point(inner), b.point(b.walk - b.half), t)
            outer = corner(a.point(a.half, a.kerb), b.point(-b.half, b.kerb), t)
            curb = (*inside[:2], inside[2] + a.kerb + (b.kerb - a.kerb) * grade(t))
            return inside, curb, outer

        prev = arc(0)
        for i in range(1, 9):
            row = arc(i / 8)
            if i < 8:
                perimeter.append(row[0])
            if a.walk or b.walk:
                paving = a.paving if a.walk and (i <= 4 or not b.walk) else b.paving
                top_face(mesh, [prev[1], prev[2], row[2], row[1]], C[paving])
                mesh.face([row[0], prev[0], prev[1], row[1]], C['curb'])
            fascia(mesh, prev[2], row[2], floor, floor, C['bridgeEdge'])
            prev = row

    # The narrow west-bank path enters obliquely. Triangulating the whole
    # carriageway respects its concave edge without drawing under its walk.
    plan = [Vector((x, y, 0)) for x, y, z in perimeter]
    for tri in tessellate_polygon([plan]):
        top_face(mesh, [perimeter[i] for i in tri], C[surface])
