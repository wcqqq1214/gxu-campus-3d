"""Trace the finished Bocui sidewalk. Coordinates are east, north, up."""

from itertools import pairwise
from math import dist

# Original row stations. The gaps retain the flight and straight wall bays.
SPANS = ((159, 165), (181, 195), (201, 213), (215, 239))


def outlines(faces, rows):
    """Return the north boundary of the brick strip and the outer apron kerb."""
    edges = set()
    for face in faces:
        for a, b in zip(face, face[1:] + face[:1]):
            edges.add((a, b))
    front = [r[0] for r in rows]
    links = {}
    for a, b in edges:
        # The northern edge of an upward surface runs west.
        if a[0] <= b[0] or (b, a) in edges:
            continue
        if not (front[0][0] - 2 < b[0] < front[-1][0] + 1):
            continue
        if all(abs(p[1] - interpolate(front, p[0])[1]) < 0.6 for p in (a, b)):
            links[b] = a
    # At the taper both kerbs enter the window. Stay on one continuous rim.
    if not links:
        return []
    edge = [min(links)]
    while edge[-1] in links:
        edge.append(links[edge[-1]])
    if edge[-1][0] < front[-1][0]:
        raise ValueError('Incomplete Bocui pavement boundary')
    return edge


def interpolate(line, x):
    for a, b in pairwise(line):
        if x <= b[0]:
            break
    t = (x - a[0]) / (b[0] - a[0])
    return (x, *(p + t * (q - p) for p, q in zip(a[1:], b[1:])))


def grass_strip(near, far):
    """Connect two ordered polylines without subdividing the far lawn seam."""
    i = j = 0
    while i + 1 < len(near) or j + 1 < len(far):
        if j + 1 == len(far) or (
            i + 1 < len(near) and dist(near[i + 1], far[j]) < dist(near[i], far[j + 1])
        ):
            yield near[i], near[i + 1], far[j]
            i += 1
        else:
            yield near[i], far[j + 1], far[j]
            j += 1


def fit(start, rows, brick, kerb, cheek):
    base, crest, far = map(list, zip(*rows))
    west, east = base[0][0], base[-1][0]
    if start == 159:
        # The west cheek stays on its existing plane. Intersect it with the brick.
        p, q = cheek
        for a, b in zip(brick, brick[1:]):
            if a[0] <= east <= b[0]:
                slope = (b[1] - a[1]) / (b[0] - a[0])
                dx = (q[0] - east) / (q[1] - p[1])
                east += dx * (a[1] - p[1] + slope * (east - a[0])) / (1 - dx * slope)
                break
    if start == 215:
        # The short return between the two finishes goes slightly back to the west.
        rim = [brick[-1], *kerb]
    else:
        rim = brick
    trace = [p for p in rim if west < p[0] < east]
    if start in (159, 215):
        trace.append(interpolate(rim, east))
    # Keep the original changes of grade along the crown.
    for a, (x, y, z), b in zip(crest, crest[1:], crest[2:]):
        if z == a[2] == b[2]:
            continue
        if min(abs(x - p[0]) for p in rim) > 0.01:
            pos = next((i for i, p in enumerate(trace) if p[0] > x), len(trace))
            trace.insert(pos, interpolate(rim, x))
    bottom = [base[0]] + [(x, y, z - 0.02) for x, y, z in trace]
    top = [crest[0]] + [(x, y, interpolate(crest, x)[2]) for x, y, z in trace]
    if start in (159, 215):
        top[-1] = (*top[-1][:2], crest[-1][2])
    else:
        bottom.append(base[-1])
        top.append(crest[-1])
    # The very end is open to the unraised terrain below the kerb.
    if start == 215:
        bottom[-1] = (*bottom[-1][:2], bottom[-1][2] - 0.10)
    wall = []
    for a, b, c, d in zip(bottom, bottom[1:], top[1:], top):
        wall.extend(((a, b, c), (a, c, d)))
    if start == 159:
        # Close only the newly exposed underside of the first tread, up to
        # the existing cheek's lower edge, without moving the staircase.
        a, b = bottom[-1], base[-1]
        c, d = cheek
        t = dist(a[:2], b[:2]) / dist(c[:2], d[:2])
        e = (*a[:2], c[2] + t * (d[2] - c[2]))
        # Split the vertical end at the soffit so both faces share this edge.
        u, v, w = wall[-2]
        wall[-2:-1] = [(u, v, e), (u, e, w)]
        wall.extend(((a, b, c), (a, c, e)))
    if start == 215:
        # Close the exposed end down into the lawn behind the taper.
        a, b = bottom[-1], far[-1]
        wall.extend(((a, (*b[:2], b[2] - 0.15), b), (a, b, top[-1])))
    return wall, list(grass_strip(top, far))


def wall_uvs(faces):
    """Unfold returns instead of changing projection axes at a shared corner."""
    offsets = {}
    last = None
    shift = 0.0
    for face in faces:
        # The strip is emitted in order, with one new plan point per panel.
        for x, y, z in face:
            if (x, y) not in offsets:
                if last is not None:
                    dx = x - last[0]
                    if dx < abs(y - last[1]):
                        shift += dist(last, (x, y)) - dx
                last = x, y
                offsets[last] = (x + shift) / 4
        yield [(offsets[x, y], z / 4) for x, y, z in face]


def replacement(approach, rows, colors, risers, tread, nosing):
    """Use the actual post-grade mesh before adding wall and flight geometry."""
    sections = {}
    for r in rows:
        if r is not None:
            xy = r['xy'](r['outer'])
            sections[r['station']] = (
                (*xy, r['edge'] - 0.02),
                (*xy, r['top']),
                (*r['far'], r['ribbon']),
            )

    def boundary(name, lo, hi):
        faces = [
            [tuple(approach.v[i]) for i in f]
            for f, m in zip(approach.f, approach.m)
            if m == colors[name]
        ]
        return outlines(faces, [sections[k] for k in range(lo, hi + 1, 2)])

    # A continuous straight sidewalk has no separate return to trace.
    kerb = boundary('curb', 217, 239)
    if not kerb:
        return
    brick = boundary('pavingRed', 159, 215)
    west = next(r for r in rows if r and r['station'] == 165)
    base = west['edge'] - 0.02
    tread_z = base + (west['lawn'] - base) / risers
    cheek = (
        (*west['xy'](west['outer']), tread_z - nosing),
        (*west['xy'](west['outer'] + tread), tread_z),
    )
    for start, end in SPANS:
        span = [sections[k] for k in range(start, end + 1, 2)]
        concrete, grass = fit(start, span, brick, kerb, cheek)
        for tri, uv in zip(concrete, wall_uvs(concrete)):
            yield tri, colors['bridgeConcrete'], uv
        for tri in grass:
            yield tri, colors['grass'], [(x / 4, y / 4) for x, y, z in tri]
