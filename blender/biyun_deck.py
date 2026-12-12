"""Invisible walking surface for the west Biyun crossing and its junction (ENU)."""

from math import dist

from east_lake_bridges import CROSSINGS, WEST, deck_axis
from east_lake_junctions import NORTH_ARMS, mix
from geometry import Mesh
from road_review_west import _sampler

NAV = 'navigation-biyun-deck'


def strip(rows):
    # Shared toes at forks and walks tapering to zero width leave one triangle.
    for a, b in zip(rows, rows[1:]):
        for p, q, r, s in zip(a, a[1:], b, b[1:]):
            if p != r and p != q:
                yield p, r, q
            if s != q and s != r:
                yield q, r, s


def main_span(surface, crossing):
    start, end, (dx, dy) = deck_axis(crossing)
    length = dist(start, end)
    profile = CROSSINGS[WEST]
    shore = profile.landings[0]
    half = profile.width / 2
    kerb = half - profile.walk

    def at(s, u):
        return start[0] + dx * s - dy * u, start[1] + dy * s + dx * u

    # Sample both finishes. Spread each kerb across one metre, narrowing
    # with the walk until it meets the flush western landing.
    rows = []
    for t in (0, 0.09, 0.18, 0.5, 0.82, 0.91, 1):
        row = []
        for sign in (-1, 1):

            def point(u, v):
                return mix(shore.point(-sign * u)[:2], at(0, sign * v), t)

            def edge(v):
                return point(shore.half, v)

            probe = point(shore.half - 0.1, kerb - 0.2)
            low = surface(*mix(probe, start, 0.001 if t == 0 else 0))
            high = surface(*edge(kerb + profile.walk / 2)) if t else low
            side = [
                (*edge(kerb - 0.5), low),
                (*edge(kerb + 0.5), high),
                (*edge(half), high),
                (*point(7, 15), 2.89),
            ]
            row.extend(side[::-1] if sign < 0 else side)
        rows.append(row)
    rows.insert(0, [(x - 4, y - 1.232, 2.80) for x, y, _ in rows[0]])

    for s in (10, 22, 35, 47, 58, 67, 75, length):
        sample = min(s, length - 0.05)
        low = surface(*at(sample, 0))
        row = []
        for sign in (-1, 1):
            high = surface(*at(sample, sign * 6.3))
            foot = (*at(s, sign * 15), 2.92)
            if sign > 0 and s >= 67:
                # Both skirts converge below the narrow fork at the NW arm.
                foot = (298, -10.6, 2.96)
            if sign < 0 and s == length:
                foot = (317, -35, 2.92)
            side = [
                (*at(s, sign * (kerb - 0.5)), low),
                (*at(s, sign * (kerb + 0.5)), high),
                (*at(s, sign * half), high),
                foot,
            ]
            row.extend(side[::-1] if sign < 0 else side)
        rows.append(row)
    return rows


def arm(surface, branch, stations, tail):
    start, end, _ = branch
    dx, dy = (b - a for a, b in zip(start, end.xy))
    length = dist(start, end.xy)
    rows = []
    for t, right, left in stations:
        row = [right]
        sample = max(0.005, min(t, 0.995))
        for u in (-end.half, end.half):
            a = start[0] - dy * u / length, start[1] + dx * u / length
            b = end.point(u)[:2]
            probe = mix(mix(a, b, sample), mix(start, end.xy, sample), 0.02)
            # Match the approach bed 10.5 cm below the finish at E355.
            z = surface(*probe) - 0.105 * min(1, t * 5)
            row.append((*mix(a, b, t), z))
        rows.append([*row, left])
    dx, dy, z = tail
    rows.append([(x + dx, y + dy, min(h, z)) for x, y, h in rows[-1]])
    return rows


def triangles(surface, crossing):
    west = main_span(surface, crossing)
    fork = west[-1][-1]
    east = arm(
        surface,
        NORTH_ARMS[0],
        [
            (0, (350, -25, 2.94), (348, -6, 3.04)),
            (0.2, (353, -24, 2.94), (351, -7, 3.08)),
            (0.5, (361, -23, 2.96), (360, -6, 3.24)),
            (0.82, (370, -22, 3), (369, -6, 3.62)),
            (1, (375, -21, 3), (375, -6, 3.64)),
        ],
        (4, 0.32, 3.03),
    )
    north = arm(
        surface,
        NORTH_ARMS[1],
        [
            (0, east[0][-1], (334, -1, 3.01)),
            (0.24, (348.5, -1, 3.23), (335, 0, 3.02)),
            (0.8, (349, 8, 3.4), (337, 8, 3.16)),
            (1, (349, 11.5, 3.45), (338, 12, 3.25)),
        ],
        (0.4, 4, 3.25),
    )
    nw = arm(
        surface,
        NORTH_ARMS[2],
        [
            (0, (320, 0, 3.17), fork),
            (0.25, (315, 2, 3.33), fork),
            (0.8, (306, 5, 3.41), fork),
            (1, (301, 6, 3.42), fork),
        ],
        (-4, 1.7, 3.24),
    )
    # Bury the south edge before the shared section with way/845251806.
    south = [
        [(323, -33, 2.94), (326, -24, 4.54), (342, -23, 4.50), east[0][0]],
        [(323, -33, 2.94), (327.6, -28.54, 2.94), (342.4, -31.52, 2.94), east[0][0]],
    ]
    for rows in (west, south, east, north, nw):
        yield from strip(rows)

    # Outward-facing sections in counterclockwise order around the hub.
    ring = [west[-1][::-1], south[0], east[0], north[0], nw[0]]
    hub = (335.84, -16.73, 4.50)
    for a, b in zip(ring, ring[1:] + ring[:1]):
        for p, q in zip(a[1:-2], a[2:-1]):
            yield hub, p, q
        yield hub, a[-2], b[1]
        yield a[-2], a[-1], b[1]
        if a[-1] != b[0]:
            yield b[1], a[-1], b[0]


def apply(base, colors, crossing):
    bridge = base['infra-' + crossing['id']]
    pavement = Mesh()
    finishes = {colors[k] for k in ('asphalt', 'road', 'pavingRed')}
    for face, material in zip(bridge.f, bridge.m):
        if material in finishes:
            pavement.face([bridge.v[i] for i in face], material)
    surface = _sampler(pavement, (197, -58, 376, 12))
    nav = Mesh()
    vertices = {}
    for tri in triangles(surface, crossing):
        nav.f.append(tuple(vertices.setdefault(p, len(vertices)) for p in tri))
        nav.m.append(colors['bridgeConcrete'])
    nav.v = list(vertices)
    base[NAV] = nav
