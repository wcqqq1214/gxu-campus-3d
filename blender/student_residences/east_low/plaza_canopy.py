"""Open plaza roof mapped against the two walls of the East 16 re-entrant corner."""

import math

from geometry import Mesh

from .walls import Edge


def canopy(building, z, colors):
    (part,) = building['form']['parts']
    assert part['id'] == 'plaza-canopy'
    opening = part['openBelow']
    mesh = Mesh()
    # Ordinal edges refer to the original OSM ring, protected by footprintRevision.
    ring = building['polygons'][0][0][:-1]
    assert len(ring) == 5
    indices = building['roofTriangles'][0]
    floor = z + opening['floorHeight']
    soffit = z + opening['clearHeight']
    roof = z + part['height']
    for low, high, finish, cover in [
        (z - 0.15, floor, colors['stone'], colors['stone']),
        (soffit, roof, colors['white'], colors['paleRoof']),
    ]:
        for i in range(0, len(indices), 3):
            corners = [ring[k] for k in indices[i : i + 3]]
            mesh.face([(*p, high) for p in corners], cover)
            if low == soffit:
                mesh.face([(*p, low) for p in reversed(corners)], finish)
        # The north and east slab ends abut the host building. Its wall provides
        # the contact surface; closing these two edges would double that plane.
        for i in (1, 3) if low < floor else (1, 2, 3):
            a, b = ring[i], ring[i + 1]
            mesh.face([(*b, low), (*a, low), (*a, high), (*b, high)], finish)
    # The broad flight faces the plaza along the diagonal free edge. The landing
    # and the top riser share a boundary; there is no slab end behind the treads.
    edge = Edge(ring[2], ring[3])
    risers = 6
    rise = (floor - z) / risers
    going = 0.36
    for j in range(risers):
        out = j * going
        low = floor - (j + 1) * rise
        edge.rect(
            mesh,
            0,
            edge.length,
            low if j < risers - 1 else z - 0.15,
            low + rise,
            out,
            colors['stone'],
        )
        if j == risers - 1:
            break
        edge.strip(mesh, 0, edge.length, out + going, out, low, colors['stone'])
        for t in (0, edge.length):
            side = [
                edge.p(t, out, z - 0.15),
                edge.p(t, out + going, z - 0.15),
                edge.p(t, out + going, low),
                edge.p(t, out, low),
            ]
            mesh.face(side[::-1] if t == 0 else side, colors['stone'])
    for column in opening['columns']:
        x, y = column['center']
        radius = column['width'] / 2
        points = [
            (
                x + radius * math.cos(j * math.tau / 20),
                y + radius * math.sin(j * math.tau / 20),
            )
            for j in range(20)
        ]
        for a, b in zip(points, points[1:] + points[:1]):
            mesh.face(
                [(*a, floor), (*b, floor), (*b, soffit), (*a, soffit)], colors['white']
            )
    return mesh
