"""Raised stone galleries on the two court-facing ends of the north wing."""

import math

from geometry import Mesh
from library_west_entry import shutter_approach, west_court_paving, west_landing


def side_gallery(a, b, length, angle, nx, ny, z, C, detail):
    """a is the outer corner, b the connector end, out points into the court."""
    mesh = Mesh()
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    east = a[0] > 0
    landing = 1.80
    edge = 2.24
    stone, glass, rail = (C[k] for k in ('libraryStone', 'libraryLobbyGlass', 'metal'))

    def point(t, out, level):
        return (a[0] + t * dx + out * nx, a[1] + t * dy + out * ny, z + level)

    def block(start, end, inner, outer, bottom, top, material):
        center = point((start + end) / 2, (inner + outer) / 2, (bottom + top) / 2)
        mesh.box(*center, end - start, outer - inner, top - bottom, material, angle)

    def rod(p, q, radius):
        mesh.line(point(*p), point(*q), radius, rail, 6 if detail else 4)

    # Pack each opening between solid jambs so the glass sits behind the wall face.
    if east:
        openings = [
            (length * s, 0.84) for s in (0.14, 0.25, 0.36, 0.47, 0.58, 0.69, 0.80, 0.91)
        ]
    else:
        openings = [
            (length * s, w)
            for s, w in (
                (0.10, 0.85),
                (0.20, 0.85),
                (0.30, 0.85),
                (0.40, 0.85),
                (0.55, 3.28),
                (0.77, 0.85),
                (0.87, 0.85),
            )
        ]

    def face_stones():
        # Interrupted courses follow the openings; reveals remain bare stone.
        joints = [
            (
                center - width / 2,
                center + width / 2,
                0.04 if width > 1 else 0.49,
                1.54 if width > 1 else 1.36,
            )
            for center, width in openings
        ]
        levels = (0.02, 0.49, 0.89, 1.36, 1.66)
        for row, (low, high) in enumerate(zip(levels, levels[1:])):
            start = -0.64 if row % 2 else 0
            while start < length:
                l, r = max(0, start) + 0.01, min(length, start + 1.30) - 0.01
                # With these course lines, small windows remove entire stone rows.
                for u, v, sill, head in joints:
                    if u >= r or v <= l or high <= sill or low >= head:
                        continue
                    if l < u:
                        block(
                            l,
                            u,
                            edge,
                            edge + 0.038,
                            low + 0.01,
                            high - 0.01,
                            C['libraryCourtStone'],
                        )
                    l = max(l, v)
                if r > l:
                    block(
                        l,
                        r,
                        edge,
                        edge + 0.038,
                        low + 0.01,
                        high - 0.01,
                        C['libraryCourtStone'],
                    )
                start += 1.30

    face_stones()
    left = 0.0
    for center, width in openings:
        start, end = center - width / 2, center + width / 2
        wide = width > 1
        sill, head, recess = (0.04, 1.54, 1.06) if wide else (0.49, 1.36, 0.22)
        block(left, start, 0, edge, -0.15, landing - 0.12, stone)
        block(start, end, 0, edge, -0.15, sill, stone)
        block(start, end, 0, edge, head, landing - 0.12, stone)
        if wide:
            shutter_approach(
                mesh, point, block, center, width, edge, sill, head, C, detail
            )
        else:
            block(start, end, 0, edge - recess, sill, head, glass)
        left = end
    block(left, length, 0, edge, -0.15, landing - 0.12, stone)
    block(0, length, 0, edge + 0.06, landing - 0.12, landing, stone)

    # The east view exposes the stair approach. Leave an opening in its top rail.
    stair_width = 2.48
    rail_start = stair_width if east else 1.38
    line = edge - 0.12
    spans = math.ceil((length - rail_start) / 2.1)
    for j in range(spans + 1):
        t = rail_start + (length - rail_start) * j / spans
        rod((t, line, landing), (t, line, landing + 0.94), 0.039)
    for height in (0.12, 0.75, 0.94):
        rod(
            (rail_start, line, landing + height),
            (length, line, landing + height),
            0.032,
        )
    if detail:
        for j in range(spans):
            t = rail_start + (length - rail_start) * (j + 0.5) / spans
            diamond = [(t - 0.28, 0.45), (t, 0.75), (t + 0.28, 0.45), (t, 0.14)]
            for (u, h), (v, k) in zip(diamond, diamond[1:] + diamond[:1]):
                rod((u, line, landing + h), (v, line, landing + k), 0.019)
    if east:
        # Keep the photographed paving strip close to the gallery. Heights are
        # relative to its datum, sampled from the shipped terrain triangles.
        sections = [
            (-0.35, (0.023, 0.029, 0.037)),
            (3.55, (0.017, 0.017, 0.025)),
            (9.50, (0.010, 0.010)),
            (16.0, (0.004, 0.004)),
            (length, (0.004, 0.004)),
        ]
        depths = (edge - 0.012, 4.0, 6.68)
        boundary = {}
        for (t0, h0), (t1, h1) in zip(sections, sections[1:]):
            for k in range(min(len(h0), len(h1)) - 1):
                quad = [
                    point(t0, depths[k], h0[k] + 0.018),
                    point(t1, depths[k], h1[k] + 0.018),
                    point(t1, depths[k + 1], h1[k + 1] + 0.018),
                    point(t0, depths[k + 1], h0[k + 1] + 0.018),
                ]
                mesh.face(quad[:3], C['libraryCourtPaving'])
                mesh.face([quad[0], quad[2], quad[3]], C['libraryCourtPaving'])
                for u, v in zip(quad, quad[1:] + quad[:1]):
                    if (v, u) in boundary:
                        del boundary[v, u]
                    else:
                        boundary[u, v] = True
        for u, v in boundary:
            mesh.face(
                [v, u, (u[0], u[1], z - 0.15), (v[0], v[1], z - 0.15)],
                C['libraryCourtPaving'],
            )

        steps, run = 11, 0.28
        for j in range(steps):
            inner = edge + 0.06 + j * run
            height = landing * (steps - j) / (steps + 1)
            block(0, stair_width, inner, inner + run, -0.15, height, stone)
        for t in (0.08, stair_width - 0.08):
            outer = edge + 0.06 + (steps - 0.5) * run
            for rise in (0.46, 0.94):
                rod(
                    (t, line, landing + rise),
                    (t, outer, landing / (steps + 1) + rise),
                    0.035,
                )
            for j in (0, 5, 10):
                out = edge + 0.06 + (j + 0.5) * run
                top = landing * (steps - j) / (steps + 1)
                rod((t, out, top), (t, out, top + 0.94), 0.039)
    else:
        west_landing(mesh, point, block, rod, landing, stone)
        west_court_paving(mesh, point, C['libraryCourtPaving'])
    return mesh, landing
