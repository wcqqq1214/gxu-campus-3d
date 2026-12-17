"""Student centre, east door to the lane by East 12 and East 15.

The two drives, fan of grey paving, triangular lawn and split parking
are visible on the 2022 architecture aerial and the World Imagery
mosaics. Widths, pavement bonds and parked vehicles are illustrative.
All dimensions here are in the campus frame, not slippy-map pixels.
"""

import math
from functools import lru_cache

from activity_drive import BAYS, axis, lane, width
from campus_parking import parked_car
from court_surfaces import Deck, lit_surface, skirt, stations
from geometry import Mesh

SEAM = ((325.101, 31.65, 3.952), (325.816, 41.75, 3.936))
STONE = ('b8b7b2', 'bdbcb6', 'b8b9b6', 'bfbfb8', 'b9bbb9', 'b8b7b2', 'c3c2bb')
RIM = ('bbbcb6', 'c0c1b9', 'c2c1ba', 'b7bab4', 'bbbcb6')
PARK = ('ab8170', 'ad8474', 'b08a75', 'b78e78', 'b08470', 'b38c7c')


def mix(a, b, t):
    return tuple(x + t * (y - x) for x, y in zip(a, b))


def triangles(mesh, p, q, r, s, shade):
    for a, b, c in ((p, q, r), (p, r, s)):
        if (b[0] - a[0]) * (c[1] - a[1]) < (b[1] - a[1]) * (c[0] - a[0]):
            b, c = c, b
        uv = [(x / 4, y / 4) for x, y, _ in (a, b, c)] if shade is None else None
        mesh.face([a, b, c], shade, uv)


def east_drive(scene, ground, pavement, detail):
    from student_lakeside import causeway

    bridge = causeway(scene)
    roads = scene.objects['roads']
    lane_surface = Mesh()
    curb = Mesh()

    @lru_cache(maxsize=None)
    def course(n):
        x = axis(n)
        # Pick up the existing street's grade. Span, rather than copy, the
        # triangulation at the end of the old narrow footway.
        samples = [lit_surface(roads, x + d, n) for d in (-2.2, -1.1, 0, 1.1, 2.2)]
        middle = samples[2]
        if not math.isfinite(middle):
            raise ValueError(('Lost access road', x, n))
        cross = max(-0.022, min(0.022, (samples[-1] - samples[0]) / 4.4))
        z = max(v - cross * d for v, d in zip(samples, (-2.2, -1.1, 0, 1.1, 2.2)))
        z += 0.034
        # The causeway is a separate, higher surface here. Match its
        # transverse slope as the road broadens into the centre grounds.
        if n <= 11.1:
            h0, h1 = [lit_surface(bridge, x + dx, n, {'asphalt'}) for dx in (-1.8, 1.8)]
            if not math.isfinite(h0 + h1):
                raise ValueError(('Open bridge tie', x, n))
            cross = (h1 - h0) / 3.6
            z = max(z, (h0 + h1) / 2 + 0.024)
        return x, z, cross

    def at(n, t):
        x, h, k = course(n)
        u = t * width(n)
        return (x + u, n, h + k * u + 0.018 * (1 - abs(t)))

    def lip(n, side):
        x, y, z = at(n, side)
        taper = min(1, (n - 5.75) / 2, (89.35 - n) / 2)
        # Flush at the accessible approach and crossing.
        if side < 0:
            taper = min(taper, max(0, (25.95 - n) / 0.95, (n - 49.1) / 1.2))
        if side > 0:
            taper = min(taper, max(0, (44.2 - n) / 1.05, (n - 49.1) / 1.05))
        return x, y, z + 0.017 + 0.098 * taper

    # Road, gutters and turnout use exactly the same transverse stations.
    ns = [5.75]
    for end in (
        15.75,
        24.8,
        25.95,
        31.35,
        42.35,
        44.2,
        45.95,
        49.1,
        50.15,
        57.2,
        72.7,
        78.35,
        87.35,
        89.35,
    ):
        ns.extend(stations(ns[-1], end, 0.49)[1:])
    for i, (a, b) in enumerate(zip(ns, ns[1:])):
        for left, right in ((-1, 0), (0, 1)):
            triangles(
                lane_surface, at(a, left), at(a, right), at(b, right), at(b, left), None
            )
        for side in (-1, 1):
            pa, pb = at(a, side), at(b, side)
            la, lb = lip(a, side), lip(b, side)

            def outer(p, d):
                return (p[0] + side * d, p[1], p[2])

            # Short segmented coping over a shadowed plinth. Flush joints
            # beside the door leave room for the fan and its edge course.
            shade = RIM[(i // 2) % len(RIM)]
            curb.face([pa, pb, lb, la], '838580')
            ca, cb = outer(la, 0.216), outer(lb, 0.216)
            triangles(curb, la, lb, cb, ca, shade)
            ga, gb = [(x, y, z + 0.009) for x, y, z in (pa, pb)]
            triangles(curb, ga, outer(ga, -0.108), outer(gb, -0.108), gb, '676a69')
            # Taper to the adjacent lawn. At the east door the stone
            # forecourt itself replaces this shoulder.
            if side < 0 and 25.95 <= a < 49.1:
                skirt(curb, [ca, cb], 0.72, '868782')
            else:
                edge = []
                for pt in (ca, cb):
                    x, n, z = outer(pt, 0.82 if side > 0 else 1.15)
                    h = ground(x, n)
                    edge.append((x, n, h - 0.035))
                skirt(curb, [ca, cb], 0.18, '93928c')
                c0, c1 = ((x, y, z - 0.094) for x, y, z in (ca, cb))
                triangles(curb, c0, c1, edge[1], edge[0], '72914e')
    for n in (5.75, 89.35):
        skirt(curb, [at(n, side) for side in (-1, 0, 1)], 0.72, '62656a')
    at_door(scene, pavement, detail, lip, ns)
    crossing_apron(roads, pavement, detail, lip, ns)
    # The short crossing is on the north side of the drop-off. The
    # existing crosswalk on the bridge remains a separate fitted mesh.
    road = Deck(lane_surface)
    for i in range(9):
        x = axis(46.72) + (i - 4) * 0.764
        road.stripe(
            detail, (x + 0.295, 45.12), (x - 0.36, 48.31), 0.342, 'dbdbcc', 0.011
        )
    for n in (16, 23, 58, 73, 82):
        for side in (-1, 1):

            def mark(d):
                return axis(n + d) + (width(n + d) - 0.323) * side, n + d

            road.stripe(detail, mark(-0.32), mark(0.32), 0.29, '4a4c48', 0.012)
            for j in range(-3, 4):
                x, y = mark(0.081 * j)
                road.stripe(
                    detail, (x - 0.124, y), (x + 0.124, y), 0.029, '787c73', 0.019
                )
    detail.extend(curb)
    return lane_surface


def at_door(scene, pad, details, lip, ns):
    """The flared apron follows the actual arc of the kerb up to the door."""
    road = scene.objects['roads']
    start, end = 25.95, 49.1
    across = [n for n in ns if start <= n <= end]
    us = [0, 0.014] + stations(0.035, 0.955, 0.048) + [0.975, 1.0]

    def point(u, n):
        t = (n - start) / (end - start)
        a = mix(*SEAM, t)
        x, y, h = lip(n, -1)
        b = (x - 0.197, y, h + 0.006)
        # Shallow reverse curves bring both ends into the planting.
        x, y, z = mix(a, b, u)
        y -= 2.15 * math.sin(math.pi * u) * t
        if u > 0 and u < 1:
            z = max(z, lit_surface(road, x, y) + 0.022)
        return (x, y, z)

    rows = [[point(u, n) for u in us] for n in across]
    for j, (p, q) in enumerate(zip(rows, rows[1:])):
        for i in range(len(us) - 1):
            color = STONE[(i * 5 + j * 3 + i * j) % len(STONE)]
            if i == len(us) - 2 or j in (0, len(rows) - 2):
                color = '90928d'
            if i in (1, 16):
                color = 'a1a49e'
            triangles(pad, p[i], p[i + 1], q[i + 1], q[i], color)
    for ends in (rows[0], rows[-1], [r[0] for r in rows], [r[-1] for r in rows]):
        skirt(details, ends, 1.05, '888982')
    # Expansion strips follow the fanned paving instead of cutting across
    # the straight edge of the retained porch.
    for j in range(4, len(rows) - 1, 5):
        for left, right in zip(rows[j], rows[j][1:]):
            p, q = ((x, y, z + 0.008) for x, y, z in (left, right))
            r, s = ((x, y + 0.023, z + 0.008) for x, y, z in (right, left))
            triangles(details, p, q, r, s, '92958f')


def crossing_apron(roads, pad, details, lip, ns):
    """Join the crossing to the secondary lane between the two tree pockets."""
    previous = None
    for n in ns:
        if not 44.2 <= n <= 49.1:
            continue
        x, y, z = lip(n, 1)
        start = (x + 0.198, y, z + 0.005)
        cx = lane(n) - 2.485
        end = (cx, n, lit_surface(roads, cx, n) + 0.018)
        if not math.isfinite(end[2]):
            raise ValueError(('Missing east landing', end))
        row = [mix(start, end, u / 8) for u in range(9)]
        if previous:
            for j, (a, b) in enumerate(zip(previous, previous[1:])):
                shade = '94958f' if j in (0, 7) else STONE[j % len(STONE)]
                triangles(pad, a, b, row[j + 1], row[j], shade)
        if n in (44.2, 49.1):
            skirt(details, row, 0.74, '84837e')
        previous = row


def bays(scene, ground, pad, details):
    """Two banks perpendicular to the secondary lane. Keep the central
    opening from the zebra to the housing and the two tree pockets clear.
    """
    roads = scene.objects['roads']
    rows = BAYS
    centers = []
    for side, lo, count in rows:
        step = 2.62
        hi = lo + step * count

        def point(u, n):
            x = lane(n) + side * (2.485 + u)
            lip = lit_surface(roads, lane(n) + side * 2.42, n)
            if not math.isfinite(lip):
                raise ValueError(('Detached bay', x, n))
            return x, n, lip + 0.024 + u * (0.019 if side < 0 else -0.010)

        cuts = [0, 0.22, 1.1, 2.0, 2.85, 3.75, 4.58, 5.15, 5.35]
        sections = stations(lo, hi, 0.67)
        paths = [[point(u, n) for u in cuts] for n in sections]
        for j, (p, q) in enumerate(zip(paths, paths[1:])):
            for i in range(len(cuts) - 1):
                shade = (
                    RIM[(j // 2) % 5]
                    if i in (0, len(cuts) - 2)
                    else PARK[(i + j * 5 + i * j) % len(PARK)]
                )
                triangles(pad, p[i], p[i + 1], q[i + 1], q[i], shade)
        for strip in [
            paths[0],
            paths[-1],
            [r[0] for r in paths],
            [r[-1] for r in paths],
        ]:
            skirt(details, strip, 1.01, '827864')
        for n0, n1 in zip(sections, sections[1:]):
            a, b = point(5.35, n0), point(5.35, n1)
            c, d = [(x + side * 0.174, y, z + 0.105) for x, y, z in (a, b)]
            p, q = [(x, y, z + 0.105) for x, y, z in (a, b)]
            triangles(details, p, c, d, q, RIM[math.floor(n0) % len(RIM)])
            details.face([a, b, q, p], '858379')
            skirt(details, [c, d], 0.81, '858379')
            # Narrow band tying the raised pavers into the retained bank.
            e, f = [
                (x + side * 0.51, n, ground(x + side * 0.51, n) - 0.019)
                for x, n, z in (c, d)
            ]
            triangles(details, a, e, f, b, '75894f')
        for j in range(count + 1):
            n = lo + 0.065 + (step * count - 0.13) * j / count
            a, b = point(0.28, n), point(4.96, n)
            centers.append((a[:2], b[:2]))
    result, cars = [], Mesh()
    deck = Deck(pad)
    for a, b in centers:
        deck.stripe(details, a, b, 0.078, 'e4dfce')
    for row, j, paint, flip in (
        (0, 0, 'pearl', 0),
        (0, 2, 'ink', 1),
        (0, 3, 'silver', 0),
        (0, 5, 'blue', 1),
        (1, 1, 'silver', 1),
        (1, 2, 'pearl', 0),
        (1, 4, 'claret', 0),
    ):
        side, lo, _ = rows[row]
        n = lo + (j + 0.50) * 2.62
        x = lane(n) + side * 5.14
        parked_car(
            cars,
            result,
            deck.height,
            x,
            n,
            side * math.pi / 2 + flip * math.pi + 0.014 * math.sin(n),
            paint,
            hatch=j == 2,
        )
    return cars, result


def eastern_court(scene, ground):
    flags, detail, parking = Mesh(), Mesh(), Mesh()
    lane_surface = east_drive(scene, ground, flags, detail)
    cars, seats = bays(scene, ground, parking, detail)
    yield 'student-asphalt', '东侧弧形车道', lane_surface, 'roads', {}
    yield 'student-fan', '东门扇形灰石铺地', flags, 'roads', {}
    yield 'student-curb', '支路路缘、泄水篦与斑马线', detail, 'roads', {}
    yield 'student-bays', '东侧支路两列停车铺地', parking, 'roads', {}
    yield 'student-cars', '东侧停车区车辆', cars, 'roads', {'GXU_CarSeats': seats}
