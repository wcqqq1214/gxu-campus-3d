"""Small planted beds at the teaching courts. All dimensions are in metres."""

import math
import random


def point(x, y, theta, u, v):
    c, s = math.cos(theta), math.sin(theta)
    return x + c * u - s * v, y + s * u + c * v


def seed(x, y):
    return random.Random(round(x * 100) * 1000003 + round(y * 100))


def shrub(m, x, y, z, r, h, *, lime=False):
    """A clipped, broadleaf shrub. Three irregular tiers and exterior shoots."""
    rng = seed(x, y)
    colors = (
        ('394d2c', '4f6e33', '5d822e', '72933d', '86a73f', 'a7bf59')
        if lime
        else ('2e492c', '3b632e', '4b7534', '638739', '729646', '91ac52')
    )
    h *= rng.uniform(0.93, 1.08)

    def at(a, rad, lift):
        return x + r * math.cos(a) * rad, y + r * math.sin(a) * rad, z + lift * h

    # Keep the indices of the base ring through rotations and site transforms.
    m.shrub_guides.append((len(m.v), r, h, int(lime)))
    base = [at(i * math.tau / 11, 0.39, -0.06) for i in range(11)]
    for tier, (rad, level) in enumerate(
        ((0.758, 0.19), (0.913, 0.54), (0.737, 0.85), (0.319, 0.956))
    ):
        edge = [
            at(
                (i + 0.12 * tier) * math.tau / 11,
                rad * rng.uniform(0.889, 1.103),
                level + rng.uniform(-0.065, 0.055),
            )
            for i in range(11)
        ]
        for i in range(11):
            color = colors[tier + rng.randrange(2)]
            m.face([base[i - 1], base[i], edge[i], edge[i - 1]], color)
        base = edge
    m.face(base, colors[4])
    # Subordinate sprays break up the outline without enlarging the bed.
    for i in range(round(43 * r + 10)):
        a = i * 2.39996 + rng.random() * 0.34
        t = (i + 0.5) / (round(43 * r + 10))
        f = math.sin(t * 1.95)
        x0, y0, z0 = at(
            a, f * rng.uniform(0.877, 0.998), 0.565 + 0.445 * math.cos(t * 1.95)
        )
        for side in (-1, 1):
            b = a + side * rng.uniform(0.26, 1.03)
            c, s = math.cos(b), math.sin(b)
            w = min(0.034, r * 0.067) * rng.uniform(0.7, 1.22)
            length = w * 2.65
            delta = h * 0.071
            m.face(
                [
                    (x0, y0, z0 - 0.028),
                    (
                        x0 + 0.5 * length * c + w * s,
                        y0 + 0.5 * length * s - w * c,
                        z0 + delta,
                    ),
                    (x0 + length * c, y0 + length * s, z0 + 1.5 * delta),
                    (
                        x0 + 0.45 * length * c - w * s,
                        y0 + 0.45 * length * s + w * c,
                        z0 + delta * 0.62,
                    ),
                ],
                colors[rng.randint(1, 5) if t < 0.72 else rng.randint(0, 3)],
            )


def shrub_placements(mesh):
    for first, radius, height, lime in mesh.shrub_guides:
        # Every quad stores the next base vertex at corner 1. The mean
        # remains the true planting centre, including after a rotated portico.
        ring = [mesh.v[first + i * 4 + 1] for i in range(11)]
        x, n, z = (sum(c) / len(c) for c in zip(*ring, strict=True))
        yield [
            round(x, 5),
            round(n, 5),
            round(z + height * 0.06, 5),
            round(radius, 5),
            round(height, 5),
            lime,
        ]


def cycad(m, x, y, z, scale):
    rng = seed(x, y)
    m.cylinder(
        x, y, z + 0.126 * scale, 0.085 * scale, 0.32 * scale, '635839', 7, 0.112 * scale
    )
    for i in range(13):
        a = i * 2.40
        c, s = math.cos(a), math.sin(a)
        length = scale * rng.uniform(0.46, 0.68)
        rise = scale * (0.18 + 0.4 * (i % 5) / 4)

        def fan(t, d=0):
            return (
                x + c * length * t - s * d,
                y + s * length * t + c * d,
                z + scale * (0.21 + 0.18 * math.sin(t * math.pi)) + rise * t,
            )

        for j in range(6):
            t = j / 6
            m.line(fan(t), fan(t + 1 / 6), 0.009 * scale, '77954b', 4)
            for sign in (-1, 1):
                side = sign * scale * (0.048 + 0.116 * math.sin(math.pi * t))
                pts = [
                    fan(t),
                    fan(t + 0.085),
                    fan(t + 0.27, side * 0.81),
                    fan(t + 0.21, side),
                ]
                m.face(
                    pts if sign > 0 else pts[::-1],
                    rng.choice(('386333', '4f7938', '64893e', '7f9d4c')),
                )


def trough(
    base, plants, x, y, z, length, width, height, angle=0, *, deep=0.43, accent=False
):
    """Honed stone coping on four sides and a recessed bed of dark soil."""

    def box(u, v, level, w, d, h, tint):
        base.box(*point(x, y, angle, u, v), level, w, d, h, tint, angle)

    top = z + height
    box(
        0,
        0,
        (top + z - deep - 0.105) / 2,
        length - 0.092,
        width - 0.092,
        height + deep - 0.105,
        '827f73',
    )
    box(0, 0, top - 0.112, length - 0.208, width - 0.208, 0.075, '554433')
    for side in (-1, 1):
        for span in (0, 1):
            size = length if not span else width - 0.29
            n = max(1, round(size / 0.91))
            for i in range(n):
                v = (i + 0.5) * size / n - size * 0.5
                if not span:
                    box(
                        v,
                        side * (width - 0.144) * 0.5,
                        top - 0.055,
                        size / n - 0.012,
                        0.144,
                        0.11,
                        'd3cdbd' if i % 3 else 'c5c1af',
                    )
                else:
                    box(
                        side * (length - 0.144) * 0.5,
                        v,
                        top - 0.055,
                        0.144,
                        size / n - 0.012,
                        0.11,
                        'ccc9bc',
                    )
        box(
            0,
            side * (width - 0.125) / 2,
            top - 0.176,
            length - 0.072,
            0.065,
            0.111,
            'a6a593',
        )
    radius = min((width - 0.33) * 0.5, 0.43)
    count = max(1, round((length - 0.38) / (radius * 1.62)))
    for i in range(count):
        x0, y0 = point(x, y, angle, (length - 0.34) * ((i + 0.5) / count - 0.5), 0)
        if accent and i % 4 == 2:
            cycad(plants, x0, y0, top - 0.073, 1.18)
        else:
            shrub(
                plants,
                x0,
                y0,
                top - 0.096,
                radius,
                0.49 + 0.06 * (i % 3),
                lime=not accent,
            )


def solid_step(m, x, y, z, width, depth, drop, color, angle=0):
    """Single dressed tread with its leading edge relieved, facing local +Y."""
    m.box(
        x,
        y,
        z - (drop + 0.048) / 2,
        width - 0.008,
        depth - 0.012,
        drop - 0.048,
        color,
        angle,
    )
    m.box(x, y, z - 0.023, width, depth, 0.046, 'c7c4b9', angle)
    for inset in (0.053, 0.094):
        m.box(
            *point(x, y, angle, 0, depth * 0.5 - inset),
            z + 0.004,
            width - 0.042,
            0.017,
            0.009,
            '828680',
            angle,
        )


def hedge(m, path, width, height, *, lime=False, flowers=False, burgundy=False):
    """A continuous hedge with uneven crown edges and small folded leaf sprays.
    Sample the path in plan, keeping each station on its own ground elevation.
    """
    rng = seed(*path[0][:2])
    points = []
    for a, b in zip(path, path[1:]):
        count = max(1, math.ceil(math.dist(a, b) / 0.38))
        points.extend(
            tuple(u + (v - u) * i / count for u, v in zip(a, b, strict=True))
            for i in range(count)
        )
    points.append(path[-1])
    dark, mid, light, tip = (
        ('3b4e21', '617b2d', '84a636', 'a0bd54')
        if lime
        else ('273d25', '42632d', '60813a', '83a14e')
    )
    if burgundy:
        dark, mid, light, tip = ('462f29', '643634', '874346', 'ad5754')
    last = None
    for i, (x, y, z) in enumerate(points):
        xa, ya, _ = points[max(i - 1, 0)]
        xb, yb, _ = points[min(i + 1, len(points) - 1)]
        theta = math.atan2(yb - ya, xb - xa)
        w = width * rng.uniform(0.44, 0.53)
        h = height * rng.uniform(0.936, 1.08)

        def p(offset, level, u=0):
            return *point(x, y, theta, u, w * offset), z + h * level

        row = [
            p(-0.69, -0.109),
            p(-1, 0.52),
            p(-0.85, 0.895),
            p(0.042, 1),
            p(0.822, 0.885),
            p(1, 0.55),
            p(0.721, -0.113),
        ]
        if last:
            for j, c in enumerate((dark, mid, light, light, mid, dark)):
                m.face([last[j], row[j], row[j + 1], last[j + 1]], c)
        else:
            m.face(row, dark)
        last = row
        for j in range(6):
            v = rng.uniform(-1, 1)
            y0 = 1 - v * v * 0.25
            u = rng.uniform(-0.132, 0.132)
            for sign in (-1, 1):
                d = 0.29 * sign
                m.face(
                    [
                        p(v, y0 - 0.092, u),
                        p(v + d * 0.52, y0 + 0.007, u + 0.053),
                        p(v + d, y0 + rng.uniform(0.047, 0.127), u + 0.081),
                        p(v + d * 0.53, y0 + 0.016, u - 0.05),
                    ],
                    rng.choice((mid, light, tip)),
                )
        if flowers and rng.random() < 0.58:
            for _ in range(5):
                u = rng.uniform(-0.17, 0.17)
                d = rng.uniform(-0.59, 0.59)
                a, b, c = p(d, 1.043 - d * d * 0.22, u)
                for j in range(3):
                    angle = j * 2.094 + theta
                    e, n = math.cos(angle), math.sin(angle)
                    m.face(
                        [
                            (a, b, c - 0.045),
                            (
                                a + 0.03 * e + 0.041 * n,
                                b + 0.03 * n - 0.041 * e,
                                c + 0.034,
                            ),
                            (a + 0.081 * e, b + 0.081 * n, c + 0.046),
                            (
                                a + 0.03 * e - 0.041 * n,
                                b + 0.03 * n + 0.041 * e,
                                c + 0.023,
                            ),
                        ],
                        rng.choice(('aa2658', 'b52c68', 'dc4882', 'cd5671')),
                    )
    m.face(last[::-1], dark)


def garden_lantern(post, light, x, y, z):
    """Tapered, green, four-sided garden light visible at the edge of Buyu Garden."""
    post.cylinder(x, y, z + 0.083, 0.154, 0.207, '51534c', 8, 0.133)
    post.cylinder(x, y, z + 1.299, 0.068, 2.37, '2f5242', 8, 0.049)
    for h, r, depth in (
        (0.262, 0.099, 0.13),
        (2.234, 0.069, 0.048),
        (2.47, 0.137, 0.122),
    ):
        post.cylinder(x, y, z + h, r, depth, '304a42', 8)
    low, high = z + 2.513, z + 2.974
    for j in range(4):

        def rim(i, h, r):
            a = (i + 0.5) * math.pi * 0.5
            return x + r * math.cos(a), y + r * math.sin(a), h

        a, b, c, d = (
            rim(j, low, 0.161),
            rim(j + 1, low, 0.161),
            rim(j + 1, high, 0.291),
            rim(j, high, 0.291),
        )
        light.face([a, b, c, d], 'eadfb9')
        post.line(a, d, 0.018, '273c32', 5)
        post.line(a, b, 0.019, '334e43', 5)
        post.line(d, c, 0.022, '2c4138', 5)
        post.face(
            [rim(j, high, 0.364), rim(j + 1, high, 0.364), (x, y, high + 0.189)],
            '314c43',
        )
    post.cylinder(x, y, high + 0.218, 0.053, 0.127, '2b493b', 7, 0.019)


def leaf_cluster(m, x, y, z, radius, rise):
    """Small leafy sprays around a structural crown, preserving the trunk and stakes."""
    rng = seed(x, y)
    n = 8
    rings = []
    for t, level in enumerate((-0.894, -0.39, 0.134, 0.675, 0.892)):
        ring = []
        for j in range(n):
            angle = (j + 0.219 * t) * math.tau / n
            r = math.sqrt(1 - level * level) * radius * rng.uniform(0.833, 1.164)
            ring.append(
                (
                    x + r * math.cos(angle),
                    y + r * math.sin(angle),
                    z + rise * (level + rng.uniform(-0.092, 0.105)),
                )
            )
        rings.append(ring)
    m.face(rings[0][::-1], '304432')
    colors = ('284331', '345735', '446631', '5d803b', '729749', '85a948')
    for t, (a, b) in enumerate(zip(rings, rings[1:])):
        for j in range(n):
            m.face([a[j - 1], a[j], b[j], b[j - 1]], colors[t + rng.randrange(2)])
    m.face(rings[-1], colors[4])
    for j in range(21):
        ring = rings[1 + j % 4]
        u, v, h = ring[j % n]
        a = math.atan2(v - y, u - x) + rng.uniform(-0.94, 0.94)
        c, s = math.cos(a), math.sin(a)
        t = rng.uniform(0.098, 0.204)
        m.face(
            [
                (u - c * 0.102, v - s * 0.102, h - 0.038),
                (u + s * 0.085, v - c * 0.085, h + 0.031),
                (u + t * c, v + t * s, h + 0.107),
                (u - s * 0.071, v + c * 0.071, h + 0.033),
            ],
            colors[1 + j % 4],
        )


def planter(trim, leaves, x, y, z, size=1, *, tall=True, lime=False):
    """Tapered, rolled-rim terracotta planter with a rooted broadleaf or shrub."""
    rng = seed(x, y)

    def ring(h, r, depth, tint, r2=None):
        trim.cylinder(
            x,
            y,
            z + size * h,
            size * r,
            size * depth,
            tint,
            14,
            size * r2 if r2 else None,
        )

    ring(0.029, 0.201, 0.068, '554438')
    ring(0.237, 0.184, 0.39, '875f47', 0.269)
    ring(0.438, 0.287, 0.064, 'af7050')
    ring(0.48, 0.269, 0.024, '805139')
    ring(0.499, 0.239, 0.017, '58432e')
    if tall:
        high = rng.uniform(0.994, 1.29)
        start = (x, y, z + 0.479 * size)
        for i in range(3):
            theta = 2.094 * i
            center = (
                x + 0.19 * size * math.cos(theta),
                y + 0.19 * size * math.sin(theta),
                z + (high + i * 0.103) * size,
            )
            trim.line(start, center, 0.027 * size, '645437', 5)
            leaf_cluster(leaves, *center, 0.295 * size, (0.45 + i * 0.098) * size)
    else:
        shrub(leaves, x, y, z + size * 0.494, 0.438 * size, 0.656 * size, lime=lime)


def traffic_cone(mesh, x, y, z, *, amber=False):
    """Two reflective bands over a fitted, weighted rubber foot."""
    main = 'c7781d' if amber else 'ba4531'
    mesh.box(x, y, z + 0.016, 0.368, 0.368, 0.059, '323132', 0.08)
    for low, high, c in (
        (0.042, 0.116, '292729'),
        (0.116, 0.271, main),
        (0.271, 0.342, 'eee5ca'),
        (0.342, 0.419, main),
        (0.419, 0.467, 'e3e1c7'),
        (0.467, 0.534, main),
    ):
        mesh.cylinder(
            x,
            y,
            z + (low + high) * 0.5,
            0.143 - 0.202 * low,
            high - low,
            c,
            10,
            0.143 - 0.202 * high,
        )
    mesh.cylinder(x, y, z + 0.535, 0.023, 0.006, '402d21', 9)
