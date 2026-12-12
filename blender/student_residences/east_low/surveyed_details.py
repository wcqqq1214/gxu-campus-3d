"""Features identifiable in the south plaza and the two lane panoramas."""

from math import cos, pi, sin

from .walls import Edge, sash


def street_shops(m, e, left, right, z, height, p, near, sign_finishes):
    """Separate street-level glazing and fascia; keep the two window rows above."""
    pitch = (right - left) / 2
    for shop, finish in enumerate(sign_finishes):
        a = left + shop * pitch
        b = a + pitch
        for i in range(4):
            u = a + i * pitch / 4
            v = a + (i + 1) * pitch / 4
            opening_l, opening_r = u + 0.12, v - 0.12
            sill = z + (0.05 if i == 1 else 0.32)
            head = z + 2.44
            e.rect(m, u, opening_l, z, head, 0, p['cream'])
            e.rect(m, opening_r, v, z, head, 0, p['cream'])
            e.rect(m, opening_l, opening_r, z, sill, 0, p['plinth'])
            e.reveal(m, opening_l, opening_r, sill, head, 0, -0.32, p['band'])
            sash(m, e, opening_l, opening_r, sill, head, -0.32, p, near)
            for row in range(2):
                low = z + 3.25 + row * (height - 3.25) / 2
                high = low + (height - 3.25) / 2
                bot, top = low + 0.61, high - 0.31
                e.rect(m, u, opening_l, low, high, 0, p['cream'])
                e.rect(m, opening_r, v, low, high, 0, p['cream'])
                e.rect(m, opening_l, opening_r, low, bot, 0, p['cream'])
                e.rect(m, opening_l, opening_r, top, high, 0, p['cream'])
                e.reveal(m, opening_l, opening_r, bot, top, 0, -0.19, p['cream'])
                sash(m, e, opening_l, opening_r, bot, top, -0.19, p, near)
        # Projecting fascia has its own outside face and complete exposed edges.
        e.rect(m, a, b, z + 2.44, z + 3.25, 0, p['band'])
        e.beam(m, a + 0.05, b - 0.05, z + 2.47, z + 3.20, 0.092, 0.21, finish)


def shop_elevation(m, edge, z, height, p, near):
    storey = height / 7
    axis = Edge((421.553755, -2.062781), (418.801423, 32.117797))
    delta = (edge.a[0] - axis.a[0]) * axis.nx + (edge.a[1] - axis.a[1]) * axis.ny
    slope = edge.ux * axis.nx + edge.uy * axis.ny
    left, right = sorted((offset - delta) / slope for offset in (-4.45, 4.45))
    # The photographed fasciae immediately east and west of the portal.
    street_shops(m, edge, 0, left, z, 3 * storey, p, near, (p['blueGrey'], p['render']))
    street_shops(
        m, edge, right, edge.length, z, 3 * storey, p, near, (p['render'], p['brick'])
    )
    bottom = z + 5.30
    for t in (left - 0.55, right + 0.55):
        edge.beam(m, t - 0.55, t + 0.55, z, bottom + 3.15, 0.12, 0.28, p['band'])
        for k in range(5):
            low = z + k * 0.36
            edge.beam(m, t - 0.56, t + 0.56, low, low + 0.34, 0.2, 0.36, p['shade'])
    sill = bottom + 0.48
    edge.rect(m, left, right, bottom, sill, 0, p['cream'])
    segments = 16

    def head(t):
        return z + 7.58 + 0.62 * (1 - (2 * t - 1) ** 2)

    for i in range(segments):
        a, b = i / segments, (i + 1) / segments
        u, v = left + (right - left) * a, left + (right - left) * b
        hu, hv = head(a), head(b)
        # Closed masonry spandrel cut to the intrados and a recessed clerestory.
        m.face(
            [
                edge.p(v, 0, hv),
                edge.p(u, 0, hu),
                edge.p(u, 0, z + 3 * storey),
                edge.p(v, 0, z + 3 * storey),
            ],
            p['cream'],
        )
        m.face(
            [
                edge.p(u, 0, hu),
                edge.p(v, 0, hv),
                edge.p(v, -0.27, hv),
                edge.p(u, -0.27, hu),
            ],
            p['band'],
        )
        m.face(
            [
                edge.p(v, -0.27, sill),
                edge.p(u, -0.27, sill),
                edge.p(u, -0.27, hu),
                edge.p(v, -0.27, hv),
            ],
            p['glass'],
        )
        if i:
            w = 0.105 if i % 4 == 0 else 0.026
            edge.beam(m, u - w / 2, u + w / 2, sill, hu, -0.19, 0.10, p['sash'])
    edge.strip(m, left, right, 0, -0.27, sill, p['band'])
    for t, back in [(left, False), (right, True)]:
        pts = [
            edge.p(t, 0, sill),
            edge.p(t, -0.27, sill),
            edge.p(t, -0.27, head(0)),
            edge.p(t, 0, head(0)),
        ]
        m.face(pts[::-1] if back else pts, p['cream'])


def condenser(m, e, mid, center, p, near):
    """Light rectangular cabinet and recessed-looking circular fan grille."""
    w, h = 0.83, 0.56
    e.beam(
        m,
        mid - w / 2,
        mid + w / 2,
        center - h / 2,
        center + h / 2,
        0.19,
        0.40,
        p['render'],
    )
    radius = 0.208
    circle = [
        e.p(
            mid - 0.085 + radius * cos(2 * pi * j / 16),
            0.395,
            center + radius * sin(2 * pi * j / 16),
        )
        for j in range(16)
    ]
    m.face(circle[::-1], p['blueGrey'])
    if near:
        for j in (-2, -1, 0, 1, 2):
            offset = j * 0.071
            half = (radius**2 - offset**2) ** 0.5
            e.rect(
                m,
                mid - 0.085 - half,
                mid - 0.085 + half,
                center + offset - 0.009,
                center + offset + 0.009,
                0.402,
                p['metal'],
            )


def north_units(m, e, z, h, p, near):
    # 185° lane view: cabinets on alternate piers, starting at the east end.
    pitch = e.length / round(e.length / 4.4)
    for gap, floors in [
        (5, (1, 2)),
        (7, (1, 2, 3)),
        (9, (1, 2, 3, 5)),
        (11, (1, 2, 3)),
    ]:
        for floor in floors:
            center = z + floor * h / 6 + 1.35
            e.beam(
                m,
                gap * pitch - 0.49,
                gap * pitch + 0.49,
                center - 0.67,
                center - 0.58,
                0.18,
                0.49,
                p['metal'],
            )
            for off in (-0.305, 0.305):
                condenser(m, e, gap * pitch, center + off, p, near)


def roof_frames(m, e, z, h, p):
    """Five separate open crowns; the westmost group has a wider, divided front."""
    deck = z + h
    for i, (fraction, width) in enumerate(
        ((0.075, 6.75), (0.312, 2.55), (0.51, 2.48), (0.708, 2.48), (0.904, 2.52))
    ):
        t = e.length * (1 - fraction)  # edge runs east to west
        left, right = t - width / 2, t + width / 2
        top = deck + 2.20
        for at in (left + 0.10, right - 0.10):
            e.beam(m, at - 0.10, at + 0.10, deck, top - 0.21, -1.25, 1.00, p['render'])
        e.beam(m, left, right, top - 0.21, top, -1.25, 1.00, p['band'])
        count = 13 if i == 0 else 5
        for j in range(1, count):
            at = left + width * j / count
            e.beam(
                m,
                at - 0.038,
                at + 0.038,
                deck + 0.77,
                top - 0.21,
                -0.99,
                0.16,
                p['cream'],
            )
        e.beam(
            m,
            left + 0.20,
            right - 0.20,
            deck + 0.60,
            deck + 0.77,
            -0.99,
            0.20,
            p['render'],
        )
