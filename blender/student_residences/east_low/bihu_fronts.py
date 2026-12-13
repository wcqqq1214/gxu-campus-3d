"""Campus street elevations facing the mapped service road and north lane."""

from mathutils import Vector

from geometry import Mesh
from site_geometry import split_convex

from .walls import Edge, sash


def through_passage(mesh, ring, z, finish, discard):
    # Frozen way/760176669, extended past both sides of the elevated building.
    axis = Edge((421.553755, -2.062781), (418.801423, 32.117797))
    half_width, head = 4.45, z + 5.3
    mask = [
        (-half_width, z - 3),
        (half_width, z - 3),
        (half_width, head),
        (-half_width, head),
    ]
    retained = Mesh()
    removed = set()
    for i, face in enumerate(mesh.f):
        points = [mesh.v[k] for k in face]
        local = [
            (
                (x - axis.a[0]) * axis.nx + (y - axis.a[1]) * axis.ny,
                h,
                (x - axis.a[0]) * axis.ux + (y - axis.a[1]) * axis.uy,
            )
            for x, y, h in points
        ]
        if (
            min(p[1] for p in local) >= head
            or min(p[0] for p in local) >= half_width
            or max(p[0] for p in local) <= -half_width
        ):
            continue
        inside, outside = split_convex(local, mask)
        if len(inside) < 3:
            continue
        assert i not in mesh.face_uvs
        removed.add(i)
        for polygon in outside:
            xyz = [axis.p(t, d, h) for d, h, t in polygon]
            if any(
                (Vector(xyz[j]) - Vector(xyz[0]))
                .cross(Vector(xyz[j + 1]) - Vector(xyz[0]))
                .length
                > 1e-6
                for j in range(1, len(xyz) - 1)
            ):
                retained.face(xyz, mesh.m[i])
    discard(mesh, removed)
    mesh.extend(retained)

    def ends(offset):
        at = axis.p(0, offset, 0)
        hits = []
        for a, b in zip(ring, ring[1:]):
            da = (a[0] - at[0]) * axis.nx + (a[1] - at[1]) * axis.ny
            db = (b[0] - at[0]) * axis.nx + (b[1] - at[1]) * axis.ny
            if da * db < 0:
                f = da / (da - db)
                hits.append((a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])))
        south, north = sorted(hits, key=lambda pt: pt[1])
        return south, north

    left, right = ends(half_width), ends(-half_width)
    bottom = z - 0.5
    mesh.face(
        [(*left[0], bottom), (*left[1], bottom), (*left[1], head), (*left[0], head)],
        finish,
    )
    mesh.face(
        [
            (*right[1], bottom),
            (*right[0], bottom),
            (*right[0], head),
            (*right[1], head),
        ],
        finish,
    )
    mesh.face([(*p, head) for p in (left[0], left[1], right[1], right[0])], finish)


def north_bays(mesh, edge, z, height, finishes, near):
    from .lane_details import screen

    edge.beam(
        mesh,
        0,
        edge.length,
        z + height - 0.16,
        z + height,
        0.26,
        0.68,
        finishes['render'],
    )
    count = round(edge.length / 4.4)
    pitch = edge.length / count
    step = height / 6
    for floor in range(6):
        low = z + step * floor
        for i in range(count):
            a, b = i * pitch, (i + 1) * pitch
            u, v = a + 0.15 * pitch, b - 0.15 * pitch
            if i == count - 1:
                # The strip at camera left faces north at the eastern corner.
                end = b - 0.22
                b, v = end - 1.10, end - 1.32
                top = low + step
                edge.rect(mesh, end, edge.length, low, top, 0, finishes['cream'])
                edge.rect(mesh, b, end, low, low + 0.26, 0, finishes['cream'])
                edge.rect(mesh, b, end, top - 0.25, top, 0, finishes['cream'])
                screen(mesh, edge, b, end, low + 0.26, top - 0.25, finishes, 5, 11)
            sill, head = low + 1.04, low + step - 0.34
            for l, r, bot, top in [
                (a, u, low, low + step),
                (v, b, low, low + step),
                (u, v, low, sill),
                (u, v, head, low + step),
            ]:
                edge.rect(mesh, l, r, bot, top, 0, finishes['cream'])
            edge.reveal(mesh, u, v, sill, head, 0, -0.47, finishes['cream'])
            sash(mesh, edge, u, v, sill, head, -0.47, finishes, near)
            edge.beam(
                mesh, u - 0.08, v + 0.08, sill - 0.1, sill, 0.08, 0.22, finishes['band']
            )
            if floor:
                spacing = 0.18 if near else 0.36
                divisions = round((v - u) / spacing)
                for bar in range(1, divisions):
                    t = u + (v - u) * bar / divisions
                    edge.rect(
                        mesh,
                        t - 0.014,
                        t + 0.014,
                        sill,
                        head,
                        -0.045,
                        finishes['metal'],
                    )
                edge.rect(
                    mesh, u, v, sill + 0.57, sill + 0.595, -0.06, finishes['metal']
                )
            edge.beam(
                mesh,
                u - 0.12,
                v + 0.12,
                head + 0.01,
                head + 0.14,
                0.12,
                0.31,
                finishes['band'],
            )
