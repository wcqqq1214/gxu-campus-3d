"""East approach from the raised West 22 courtyard to the perimeter path."""

import math


def east_steps(mesh, length, depth, concrete, wall, riser, origin):
    # Match the outside edges of the landing and the foot in the southeast panorama.
    x0, y0 = length + 1.94, -8.01
    angle = math.radians(-2.45)
    cs, sn = math.cos(angle), math.sin(angle)

    def world(u, v, z):
        return (x0 + u * cs - v * sn, y0 + u * sn + v * cs, z)

    def flat(points, z, material):
        mesh.face([world(u, v, z) for u, v in points], material)

    def side(a, b, top_a, top_b, base, material):
        mesh.face(
            [world(*a, base), world(*b, base), world(*b, top_b), world(*a, top_a)],
            material,
        )

    w = 3.08
    half = w / 2
    run = 2.50
    count = 6
    east, north, datum = origin
    base = -0.30 - datum
    rise = -base / (count + 1)
    # The near retaining wall follows the court out to the next dormitory.
    # A curb runs down its left wing, while the right cheek continues into the east wall.
    left = [(-2.21, -14), (-1.80, -8), (-1.75, -4.3), (-half, 0)]
    right = half + 0.62
    # Partition the L-shaped court into convex strips for the glTF triangulator.
    far = -length - 5
    for a, b in zip(left, left[1:]):
        flat([(far, a[1]), a, b, (far, b[1])], 0, concrete)
        side(a, b, 0.035, 0.035, -1.35, wall)
        # Shallow coping with narrow inset joints along the edge.
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = max(1, round(math.hypot(dx, dy) / 1.7))
        for k in range(n):
            t0 = (k + 0.012) / n
            t1 = (k + 0.988) / n
            x, y = a[0] + t0 * dx, a[1] + t0 * dy
            xx, yy = a[0] + t1 * dx, a[1] + t1 * dy
            flat([(x - 0.17, y), (x, y), (xx, yy), (xx - 0.17, yy)], 0.035, concrete)
    back = depth + 10
    flat([(far, 0), (right, 0), (right, back), (far, back)], 0, concrete)
    side((right, 0), (right, back), 0, 0, -1.245, wall)
    side((-half, 0), (half, 0), 0, 0, -rise, riser)
    for k in range(count):
        v0 = -k * run / count
        v1 = -(k + 1) * run / count
        top = -(k + 1) * rise
        flat([(-half, v1), (half, v1), (half, v0), (-half, v0)], top, concrete)
        side((-half, v1), (half, v1), top, top, top - rise, riser)

    # The last tread and both cheeks share a level foot. The outer edge
    # follows the two decoded road segments, including their change of grade.
    def road(y):
        x = 129.5677490234375
        n = north + y
        a, b, c = (
            (-898.6998291015625, -0.42237550020217896),
            (-893.4803466796875, -0.2637607753276825),
            (-887.8004150390625, -0.019814394414424896),
        )
        (y1, z1), (y2, z2) = (a, b) if n < b[0] else (b, c)
        return (x - east, y, z1 + (z2 - z1) * (n - y1) / (y2 - y1) - datum)

    def edge(v):
        u = (129.5677490234375 - east - x0 + v * sn) / cs
        return road(world(u, v, 0)[1])

    def wing(v, segment):
        (u1, v1), (u2, v2) = left[segment : segment + 2]
        return world(u1 + (u2 - u1) * (v - v1) / (v2 - v1), v, base)

    sw, bend, nw = wing(-6.65, 1), world(*left[2], base), wing(-run, 2)
    se, ne = edge(-6.65), edge(-run)
    knee = road(-893.4803466796875 - north)
    a, b = world(half, -6.65, base), world(half, -run, base)
    c = world(right, -run, ne[2])
    for face in (
        (sw, a, bend),
        (bend, a, b),
        (bend, b, nw),
        (a, se, knee),
        (a, knee, b),
        (b, knee, c),
        (c, knee, ne),
    ):
        mesh.face(face, concrete)

    # Leave the existing path uncovered. Meet its north and south edges,
    # including the small drop from the walk to the road.
    def walk_edge(y, h0, h1):
        v = (y - north - y0 - right * sn) / cs

        def point(x):
            z = h0 + (h1 - h0) * (x - 128.50341797) / 1.09509277
            return (x - east, y - north, z - datum)

        return point(east + world(right, v, 0)[0]), point(east + ne[0])

    low, high = walk_edge(-893.34729004, -0.26067162, -0.24322148)
    lip = world(right, 0, 0)
    end = road(lip[1])
    lip = (*lip[:2], end[2])
    north_low, north_high = walk_edge(-891.14709473, -0.17879868, -0.15038434)
    for p, q, r, s in ((c, ne, high, low), (north_low, north_high, end, lip)):
        mesh.face([p, q, r], concrete)
        mesh.face([p, r, s], concrete)

    # Return the paving into soil. Across the road follow the exposed rim
    # of the existing path down through the asphalt, without a second deck.
    def rim(x, y, z):
        return x - east, y - north, z - datum

    crossing = [
        rim(129.59851074, -893.34729004, -0.24322148),
        rim(132.06494141, -893.34729004, -0.19782575),
        rim(132.07519531, -891.14709473, -0.11225109),
        rim(129.59851074, -891.14709473, -0.15038434),
    ]
    outline = [sw, a, se, knee, ne, high, *crossing, north_high, end, lip]

    def foot(p):
        return (*p[:2], p[2] - 0.06 if p in crossing else -1.35)

    for p, q in zip(outline, outline[1:]):
        mesh.face([foot(p), foot(q), q, p], wall)

    # Right sloping cheek is noticeably wider than the small left return.
    for u0, u1 in ((-half - 0.16, -half), (half, right)):
        top = 0.03
        toe = base + 0.10
        mesh.face(
            [
                world(u0, -run, toe),
                world(u1, -run, toe),
                world(u1, 0, top),
                world(u0, 0, top),
            ],
            concrete,
        )
        side((u0, -run), (u1, -run), toe, toe, base, wall)
        side((u1, -run), (u1, 0), toe, top, base, wall)
        side((u0, 0), (u0, -run), top, toe, base, wall)


def porch(mesh, left, right, depth, cement):
    # Local U faces west. Keep a continuous landing beyond the NE wall of
    # West 23 and stop the return under the high side of the retaining wall.
    outline = [
        (left + 0.7, -1),
        (left + 0.7, -7.4),
        (right + 1.2, -7.4),
        (right + 1.2, depth - 0.5),
        (left - 0.87, depth - 0.5),
        (left - 0.87, -1),
    ]
    top = [(u, v, 0) for u, v in outline]
    # The inside edge sits over the deep cut behind the retaining wall.
    # Keep the remote end of the slab and the facade datums fixed.
    depths = (1.35, 1.35, 0.075, 0.075, 0.40, 0.16)
    foot = [(u, v, -d) for (u, v), d in zip(outline, depths)]
    for i in range(1, 5):
        mesh.face([top[0], top[i], top[i + 1]], cement)
        mesh.face([foot[0], foot[i + 1], foot[i]], cement)
    for i in range(6):
        mesh.face([foot[i - 1], foot[i], top[i], top[i - 1]], cement)


def bed(x, y, z):
    # Fit the existing walkable terrain stations under the east landing.
    import numpy as np

    out = z.copy()
    lower = (x >= 124.98) & (x <= 129.61) & (y >= -897.37) & (y <= -893.22)
    u = np.clip((x[lower] - 128.74) / 0.83, 0, 1)
    road = -0.264 + 0.0304 * (y[lower] + 893.48)
    out[lower] = -0.375 + (road + 0.22) * u
    # Tie the southern bank into the landing without moving the next porch.
    edge = (x > 126.65) & (x < 129.61) & (y > -898.74) & (y < -897.37)
    out[edge] = np.clip(z[edge], -0.49, -0.36)
    # Terrain, the navigation surface, also follows the stair flight.
    flight = (x >= 124.98) & (x < 128.5) & (y > -893.22) & (y < -887.77)
    out[flight] = np.interp(
        y[flight], [-893.25, -890.52, -887.80], [-0.375, 0.33, 0.37]
    )
    return out
