"""Plasterwork on the auditorium, modelled as low relief.

Use the 2021 civil engineering summer school photo for the spacing between
the ten rosettes, five swags and sills. The scroll contours and small
pediment motif are approximate. No photographic image is used as a map.
"""

import math


def spray(p, x, y, z, angle, size, width, depth, tint):
    """One folded leaf. The central vein stands proud of the curled edges."""
    c, s = math.cos(angle), math.sin(angle)

    def at(t, w, h):
        return (
            x + c * t * size - s * w * width,
            y - depth * h,
            z + s * t * size + c * w * width,
        )

    base, tip = at(0, 0, 0), at(1, 0, 0.36)
    spine = at(0.48, 0, 1)
    for side in (-1, 1):
        a, b = at(0.31, side, 0.49), at(0.64, side * 0.88, 0.57)
        for face in [(base, spine, a), (spine, b, a), (spine, tip, b)]:
            p.m.face(face if side > 0 else face[::-1], tint)


def flower(p, x, y, z, r, pitch=8):
    m = p.m
    for j in range(pitch):
        a = math.tau * (j + 0.5) / pitch
        spray(p, x, y, z, a, r, 0.29 * r, 0.43 * r, p.bright)
    m.line((x, y, z), (x, y - 0.52 * r, z), 0.277 * r, p.light, 10)
    m.face(
        [
            (
                x + 0.277 * r * math.cos(math.tau * j / 10),
                y - 0.52 * r,
                z + 0.277 * r * math.sin(math.tau * j / 10),
            )
            for j in range(10)
        ],
        p.bright,
    )


def bow(p, x, z):
    # A short, folded ribbon above each second-floor window.
    y = 2.053
    curve = []
    for k in range(21):
        t = (k - 10) / 10
        h = z + 0.317 * t * t
        dx = 0.75 * t
        curve.append(
            [
                (x + dx, y, h - 0.058),
                (x + dx, y - 0.092, h - 0.042),
                (x + dx, y - 0.107, h + 0.026),
                (x + dx, y, h + 0.052),
            ]
        )
    for a, b in zip(curve, curve[1:]):
        for j in range(3):
            p.m.face([a[j], b[j], b[j + 1], a[j + 1]], p.bright)
    for sign in (-1, 1):
        u = x + sign * 0.73
        flower(p, u, y - 0.018, z + 0.32, 0.122, 6)
        spray(p, u, y, z + 0.315, -1.57 + sign * 0.65, 0.247, 0.059, 0.068, p.light)
        spray(p, u, y, z + 0.315, -1.57 + sign * 1.24, 0.192, 0.066, 0.065, p.bright)


def crest(p):
    """Round central boss and a symmetrical tapering plaster scroll."""
    centre = 12.594
    for r, y0, y1, tint in (
        (0.634, 0.257, 0.184, p.stone),
        (0.567, 0.18, 0.121, p.bright),
        (0.492, 0.115, 0.096, p.light),
    ):
        p.m.line((0, y0, centre), (0, y1, centre), r, tint, 36)
        p.m.face(
            [
                (
                    r * math.cos(j * math.tau / 36),
                    y1,
                    centre + r * math.sin(j * math.tau / 36),
                )
                for j in range(36)
            ],
            tint,
        )
    flower(p, 0, 0.095, centre, 0.421, 12)
    for side in (-1, 1):

        def at(t):
            return (
                side * (0.51 + t * 3.923),
                0.193 + t * 0.026,
                12.127 + 0.229 * (1 - t) + 0.086 * math.sin(3 * math.tau * t) * (1 - t),
            )

        a = at(0)
        for k in range(1, 29):
            t = k / 28
            b = at(t)
            p.m.line(a, b, 0.051 - 0.025 * t, p.light, 5)
            a = b
            if k % 2:
                continue
            for sign in (-1, 1):
                direction = sign * (0.66 + 0.451 * math.cos(t * math.tau * 2))
                if sign < 0:
                    direction *= 0.25
                leaf = direction if side > 0 else math.pi - direction
                spray(
                    p,
                    *b,
                    leaf,
                    (0.66 if sign > 0 else 0.412) * (1 - 0.786 * t),
                    0.173 * (1 - 0.769 * t),
                    0.11,
                    p.stone if sign < 0 else p.light,
                )
        for k in range(7):
            a = (k - 1) * 0.269
            angle = a if side > 0 else math.pi - a
            spray(
                p,
                0.57 * math.cos(angle),
                0.222,
                centre + 0.57 * math.sin(angle),
                angle,
                0.39,
                0.103,
                0.122,
                p.light,
            )


def cornice(p, x, y, z, span, count):
    for advance, dz, h, extra, colour in (
        (0.114, -0.503, 0.046, -0.113, p.joint),
        (0.165, -0.451, 0.066, -0.063, p.light),
        (0.202, -0.371, 0.037, -0.023, p.bright),
        (0.163, -0.297, 0.099, 0, p.wall),
        (0.241, -0.136, 0.068, 0.045, p.light),
        (0.302, -0.058, 0.109, 0.156, p.bright),
        (0.35, 0.025, 0.05, 0.189, p.joint),
    ):
        p.block(x, y - advance, y + 0.028, z + dz, z + dz + h, span + extra * 2, colour)
    # Dentils sit in front of the dark recessed band.
    spacing = span / count
    for i in range(count):
        u = x + spacing * (i + 0.5 - count / 2)
        p.block(u, y - 0.233, y - 0.125, z - 0.263, z - 0.129, 0.54 * spacing, p.light)


def rake(p):
    # Raking moulding along each slope. Each dentil is a small extrusion.
    for side in (-1, 1):

        def edge(t, h=0):
            return side * t, 14.591 - t * (2.85 / 7.85) + h

        def prism(a, b, lo, hi, y0, y1, tint):
            if side < 0:
                a, b = b, a
            lower = [
                (x, y0, z)
                for x, z in (edge(a, lo), edge(b, lo), edge(b, hi), edge(a, hi))
            ]
            rear = [(x, y1, z) for x, _, z in lower]
            p.m.face(lower, tint)
            for k in (0, 1, 2, 3):
                p.m.face([lower[k - 1], rear[k - 1], rear[k], lower[k]], tint)

        for lo, hi, y, tint in (
            (-0.492, -0.429, -0.279, p.light),
            (-0.431, -0.269, -0.23, p.joint),
            (-0.279, -0.214, -0.281, p.bright),
            (-0.21, -0.035, -0.245, p.light),
            (-0.048, 0.027, -0.301, p.joint),
            (0.029, 0.132, -0.334, p.wall),
        ):
            end = min(7.905, (14.591 + lo - 11.81) * 7.85 / 2.85)
            prism(0, end, lo, hi, y, -0.19, tint)
        for i in range(35):
            u = i * 0.172 + 0.068
            prism(u, u + 0.089, -0.408, -0.264, -0.288, -0.19, p.bright)


def ornaments(p, bay):
    # The stepped returns, not just the cornice line, catch the low sun.
    cornice(p, 0, -0.2, 11.75, 15.7, 79)
    for sign in (-1, 1):
        x = sign * 11.525
        cornice(p, x, 1.81, 10.53, 7.353, 36)
        for u, w in ((14.55, 0.9), (11.85, 0.5), (10, 0.5), (8.25, 0.6)):
            for z, width, h, shade in (
                (0.04, 0.053, 0.17, p.joint),
                (0.226, 0.096, 0.068, p.light),
                (9.286, 0.033, 0.067, p.wall),
                (9.441, 0.046, 0.091, p.light),
                (9.565, 0.091, 0.182, p.bright),
                (9.806, 0.144, 0.082, p.light),
            ):
                p.block(u * sign, 1.954 - width, 2.065, z, z + h, w + width * 2, shade)
    rake(p)
    crest(p)
    # Slim mast at the apex, visible in the front view after repair.
    p.m.cylinder(0, 0.237, 14.728, 0.112, 0.227, p.wall, 8)
    p.m.cylinder(0, 0.237, 16.259, 0.039, 2.968, p.joint, 8, 0.023)
    for i in range(5):
        x = (i - 2) * bay
        flower(p, x, 2.054, 3.091, 0.267)
        flower(p, x, 2.052, 6.128, 0.194)
        bow(p, x, 5.706)
    p.finish('04 · 檐口齿饰、山花浮雕和窗间花环')
