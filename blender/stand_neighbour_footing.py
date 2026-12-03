"""Foundation return and entrance landing of the halls immediately east of the stand."""

import math

from geometry import Mesh
from student_center import ccw

# Relative to the building datum. Footings extend below the lowest sampled wall edge.
DEPTH = {'way/957503104': 3.4, 'way/948683814': 1.15}


def footing(building, datum, colors):
    mesh = Mesh()
    material = colors['stone']
    ring = ccw(building['polygons'][0][0])
    bottom = datum - DEPTH[building['id']]
    # The generic wall begins at datum - 0.50. Place its foundation 2 cm
    # behind the face, with an inward top ledge under the shell.
    from student_center import inset

    inner = inset(ring, 0.025)
    for i, a in enumerate(ring):
        j = (i + 1) % len(ring)
        z = datum - 0.5
        mesh.face(
            [(*inner[i], bottom), (*inner[j], bottom), (*inner[j], z), (*inner[i], z)],
            material,
        )
        mesh.face([(*a, z), (*ring[j], z), (*inner[j], z), (*inner[i], z)], material)
    entry = building['form']['entrances'][0]
    x, y = entry['center']
    angle = math.radians(entry['bearing'])
    normal = (math.sin(angle), math.cos(angle))
    tangent = (-normal[1], normal[0])

    def point(u, v, height):
        return (
            x + u * tangent[0] + v * normal[0],
            y + u * tangent[1] + v * normal[1],
            height,
        )

    half = (entry['width'] + 1.6) / 2
    ledge = [
        (-half + 0.012, 0.005),
        (-half + 0.012, 1.89),
        (half - 0.012, 1.89),
        (half - 0.012, 0.005),
    ]
    for a, b in zip(ledge, ledge[1:] + ledge[:1]):
        mesh.face(
            [
                point(*a, bottom),
                point(*b, bottom),
                point(*b, datum + 0.002),
                point(*a, datum + 0.002),
            ],
            material,
        )
    # Return the long flight along the facade to keep the rear passage open.
    west = building['id'] == 'way/957503104'
    count, rise, width = (16, 0.165, 1.50) if west else (3, 0.14, 2.75)

    def step(s, across, height):
        if west:
            return point(-half - s, 1.05 + across, height)
        return point(across, 1.90 + s, height)

    for i in range(count):
        start, end = i * 0.30, (i + 1) * 0.30
        h = datum + 0.075 - (i + 1) * rise
        top = [
            step(start, -width / 2, h),
            step(end, -width / 2, h),
            step(end, width / 2, h),
            step(start, width / 2, h),
        ]
        # Orient the horizontal tread upward, then use the same perimeter
        # winding for its exposed sides. Internal box faces are omitted.
        a, b, c = top[:3]
        if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) < 0:
            top.reverse()
        mesh.face(top, material)
        for side in (-width / 2, width / 2):
            a, b = step(start, side, h), step(end, side, h)
            if top.index(a) != (top.index(b) - 1) % 4:
                a, b = b, a
            mesh.face([(*a[:2], bottom), (*b[:2], bottom), b, a], material)
        a, b = step(end, -width / 2, h), step(end, width / 2, h)
        if top.index(a) != (top.index(b) - 1) % 4:
            a, b = b, a
        lower = h - rise if i + 1 < count else bottom
        mesh.face([(*a[:2], lower), (*b[:2], lower), b, a], material)
    return mesh
