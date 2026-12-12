"""East gate dormitories. Local coordinates run clockwise around each wing."""

from .surveyed_details import condenser
from .walls import Edge, cap, cell, clockwise, gallery


def grille(m, e, a, b, lo, hi, p, near):
    n = round((b - a) / (0.17 if near else 0.33))
    for i in range(1, n):
        t = a + i * (b - a) / n
        e.rect(m, t - 0.014, t + 0.014, lo, hi, -0.035, p['metal'])
    e.rect(m, a, b, lo + 0.72, lo + 0.75, -0.026, p['metal'])


def recessed(
    m, e, a, b, low, high, wall, p, near, *, barred=False, rail=False, vents=False
):
    u, v = a + 0.13, b - 0.13
    sill, head = low + (0.49 if rail else 1.02), high - 0.29
    e.rect(m, a, u, low, high, 0, wall)
    e.rect(m, v, b, low, high, 0, wall)
    if vents:
        mid = (u + v) / 2
        for left, right, center in [(u, mid, mid - 0.64), (mid, v, mid + 0.64)]:
            x, y = center - 0.26, center + 0.26
            e.rect(m, left, x, low, sill, 0, wall)
            e.rect(m, y, right, low, sill, 0, wall)
            e.rect(m, x, y, low, low + 0.27, 0, wall)
            e.rect(m, x, y, low + 0.79, sill, 0, wall)
            e.reveal(m, x, y, low + 0.27, low + 0.79, 0, -0.12, wall)
            e.rect(m, x, y, low + 0.27, low + 0.79, -0.12, p['plinth'])
            e.rect(
                m,
                center - 0.02,
                center + 0.02,
                low + 0.27,
                low + 0.79,
                -0.03,
                p['metal'],
            )
    else:
        e.rect(m, u, v, low, sill, 0, wall)
    e.rect(m, u, v, head, high, 0, wall)
    if rail:
        e.reveal(m, u, v, sill, head, 0, -1.32, wall)
        count = round((v - u) / 4.1)
        for i in range(count):
            l = u + i * (v - u) / count
            r = u + (i + 1) * (v - u) / count
            cell(
                m,
                e,
                l,
                r,
                sill,
                head,
                l + 0.68,
                r - 0.68,
                sill + 0.32,
                head - 0.13,
                -1.32,
                0.12,
                p['shellPink'],
                p,
                near,
            )
    else:
        gallery(m, e.subsection(u, v), sill, head, 1.32, wall, wall, p, near, False)
    if barred:
        grille(m, e, u, v, sill, head, p, near)
    if rail:
        for i in range(4):
            h = sill + 0.14 * (i + 1)
            e.beam(m, u, v, h, h + 0.04, -0.065, 0.05, p['sash'])


def crown(m, ring, top, p, height):
    cap(m, ring, top, p['roof'])
    for a, b in zip(ring, ring[1:] + ring[:1]):
        e = Edge(a, b)
        e.beam(m, 0, e.length, top, top + height, -0.09, 0.18, p['render'])


def east_one(m, ring, z, height, p, near):
    # Seven rows on the southwest end. Preserve the catalogue roof datum.
    ring = clockwise(ring)
    crown(m, ring, z + height, p, 1.05)
    step = height / 7
    pink, white = p['shellPink'], p['render']
    for start, end in zip(ring, ring[1:] + ring[:1]):
        e = Edge(start, end)
        w = e.length
        for j in range(7):
            lo = z + j * step
            hi = lo + step
            if w < 12:
                if e.nx < 0:
                    cell(
                        m,
                        e,
                        0,
                        w,
                        lo,
                        hi,
                        w * 0.58,
                        w * 0.69,
                        lo + 1.12,
                        hi - 0.65,
                        0,
                        0.15,
                        pink,
                        p,
                        near,
                    )
                else:
                    e.rect(m, 0, 1.42, lo, hi, 0, white)
                    e.rect(m, 4.52, w, lo, hi, 0, pink)
                    recessed(m, e, 1.42, 4.52, lo, hi, white, p, near, rail=True)
            elif e.ny > 0:
                if j == 0:
                    for i in range(15):
                        l, r = i * w / 15, (i + 1) * w / 15
                        cell(
                            m,
                            e,
                            l,
                            r,
                            lo,
                            hi,
                            l + 0.61,
                            r - 0.61,
                            lo + 0.88,
                            hi - 0.5,
                            0,
                            0.22,
                            white,
                            p,
                            near,
                        )
                        grille(m, e, l + 0.61, r - 0.61, lo + 0.88, hi - 0.5, p, near)
                else:
                    for i in range(4):
                        recessed(
                            m,
                            e,
                            i * (w - 12) / 4,
                            (i + 1) * (w - 12) / 4,
                            lo,
                            hi,
                            white,
                            p,
                            near,
                            rail=i % 2 == 0,
                        )
                    cell(
                        m,
                        e,
                        w - 12,
                        w - 6,
                        lo,
                        hi,
                        w - 11.6,
                        w - 6.45,
                        lo + 0.87,
                        hi - 0.32,
                        0,
                        0.17,
                        white,
                        p,
                        near,
                    )
                    cell(
                        m,
                        e,
                        w - 6,
                        w - 3.4,
                        lo,
                        hi,
                        w - 5.43,
                        w - 4.3,
                        lo + 0.87,
                        hi - 0.32,
                        0,
                        0.17,
                        white,
                        p,
                        near,
                    )
                    recessed(m, e, w - 3.4, w, lo, hi, white, p, near, rail=True)
            else:
                pitch = (w - 4.2) / 8
                for i in range(8):
                    l, r = i * pitch, (i + 1) * pitch
                    mid = (l + r) / 2
                    for a, b in [(l, l + 0.28 * pitch), (r - 0.28 * pitch, r)]:
                        recessed(m, e, a, b, lo, hi, white, p, near, barred=j < 2)
                        if j != 1:
                            condenser(m, e, (a + b) / 2, lo + 0.6, p, near)
                    for a, b in [(l + 0.28 * pitch, mid), (mid, r - 0.28 * pitch)]:
                        cell(
                            m,
                            e,
                            a,
                            b,
                            lo,
                            hi,
                            a + 0.37,
                            b - 0.37,
                            hi - 1.2,
                            hi - 0.55,
                            0,
                            0.16,
                            pink,
                            p,
                            near,
                        )
                cell(
                    m,
                    e,
                    w - 4.2,
                    w,
                    lo,
                    hi,
                    w - 3.4,
                    w - 1.2,
                    lo + 0.72,
                    lo + 1.55,
                    0,
                    0.17,
                    pink,
                    p,
                    near,
                )
            if j and e.ny < 0.8:
                e.beam(m, 0, w, lo - 0.12, lo + 0.22, 0.04, 0.14, white)


def entrance(m, e, z, p, near):
    """Three glazed fields above the north drive between 1B and 1A."""
    pitch = e.length / 3
    for j in range(6):
        lo = z + j * 3.3
        for i in range(3):
            a = i * pitch
            if i == 1 and j == 0:
                continue
            for k in range(3):
                l, r = a + k * pitch / 3, a + (k + 1) * pitch / 3
                cell(
                    m,
                    e,
                    l,
                    r,
                    lo,
                    lo + 3.3,
                    l + (0.76 if k == 0 else 0.03),
                    r - (0.76 if k == 2 else 0.03),
                    lo + (0.28 if j else 0.05),
                    lo + 2.91,
                    0,
                    0.2,
                    p['render'],
                    p,
                    near,
                )
    for t in (1, e.length - 1):
        e.beam(m, t - 0.19, t + 0.19, z + 19.8, z + 22.6, -1.4, 1.6, p['render'])
    e.beam(m, 0, e.length, z + 22.6, z + 22.92, -1.4, 1.9, p['render'])


def wing(m, ring, z, p, near, main):
    ring = clockwise(ring)
    crown(m, ring, z + 19.8, p, 0.54)
    if main:
        front, back = Edge(ring[2], ring[3]), Edge(ring[6], ring[7])
        entrance(m, front, z, p, near)
        half = front.length / 6
        center = front.p(3 * half, 0, 0)
        t = sum((center[i] - back.a[i]) * u for i, u in enumerate((back.ux, back.uy)))
        west, east = front.p(2 * half, 0, z), front.p(4 * half, 0, z)
        sw, se = back.p(t + half, 0, z), back.p(t - half, 0, z)
        for a, b in [(west, sw), (se, east)]:
            side = Edge(a, b)
            side.rect(m, 0, side.length, z - 0.45, z + 3.3, 0, p['render'])
        m.face([(*a[:2], z + 3.3) for a in (west, east, se, sw)], p['shade'])
    for index, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
        if main and index == 2:
            continue
        e = Edge(a, b)
        w = e.length
        for j in range(6):
            lo = z + 3.3 * j
            hi = lo + 3.3
            wall = p['shellPink'] if j < 3 else p['render']
            if abs(e.ny) < 0.8 or w < 7:
                e.rect(m, 0, w, lo, hi, 0, wall)
                continue
            spans = [(0, w)]
            if main and index == 6 and j == 0:
                spans = [(0, t - half), (t + half, w)]
            for start, end in spans:
                n = round((end - start) / 4.1)
                if e.ny > 0 and j >= 2:
                    n = round(n / 3) or 1
                for i in range(n):
                    l = start + i * (end - start) / n
                    r = start + (i + 1) * (end - start) / n
                    if e.ny > 0 and j < 2:
                        cell(
                            m,
                            e,
                            l,
                            r,
                            lo,
                            hi,
                            l + 0.76,
                            r - 0.76,
                            lo + 0.86,
                            hi - 0.43,
                            0,
                            0.48,
                            wall,
                            p,
                            near,
                        )
                        if not j:
                            grille(
                                m, e, l + 0.76, r - 0.76, lo + 0.86, hi - 0.43, p, near
                            )
                    else:
                        recessed(
                            m,
                            e,
                            l,
                            r,
                            lo,
                            hi,
                            wall,
                            p,
                            near,
                            barred=not j,
                            vents=j in (3, 4) and i % 2 and e.ny < 0,
                        )
                e.beam(m, start, end, hi - 0.18, hi, 0.018, 0.07, p['render'])


def west_lobby(m, e, z, p, near):
    mid = e.length / 2
    for j in range(2):
        lo = z + 3.3 * j
        for i in range(5):
            l, r = i * e.length / 5, (i + 1) * e.length / 5
            door = i == 2 and not j
            inset = 0.16 if door else 0.88
            sill = lo + (0.08 if door else 0.86)
            cell(
                m,
                e,
                l,
                r,
                lo,
                lo + 3.3,
                l + inset,
                r - inset,
                sill,
                lo + 2.83,
                0,
                0.21,
                p['shellPink'],
                p,
                near,
            )
            if not j and not door:
                grille(m, e, l + inset, r - inset, sill, lo + 2.83, p, near)
    e.beam(m, mid - 2.5, mid + 2.5, z + 2.93, z + 3.15, 0.71, 1.48, p['band'])
