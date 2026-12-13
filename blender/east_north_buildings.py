"""East campus faculty housing, from the university site plan and construction aerial."""

import math

from geometry import Mesh

IDS = frozenset(f'east-north/faculty-{n}' for n in ('1', '2', '3', '3a', '5', '6', '7'))

# 3.9 m entrance storey and thirty 3 m storeys, per the construction contract.
WALL_COURSES = ((0, 12.9, 'red'), (12.9, 93.9, 'white'), (93.9, None, 'red'))
# The slate core strip of a bay, between the entrance plinth and the parapet.
CORE = (0.65, 93.5, 'slate')
# Roof headhouse, 8.6 m by 5.5 m by 3 m, under a terracotta cap that overhangs it.
HEADHOUSE = (8.6, 5.5)
# Distance kept between the headhouse and the wall lines. The parapet reaches
# 0.26 m in from the wall line, so the headhouse stands clear of it.
HEADHOUSE_CLEARANCE = 0.6


def bay_courses(detail):
    """Glazing and sill courses of a bay; the entrance sill lies below the core."""
    if not detail:
        return ()
    courses = []
    for floor in range(31):
        sill = 0.95 if floor == 0 else 3.9 + (floor - 1) * 3 + 0.85
        courses += [(sill - 0.7, sill - 0.47, 'stone'), (sill, sill + 1.65, 'glass')]
    return tuple(courses)


def point_gap(p, a, b):
    """Distance from the point p to the segment a-b, which may have no length."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = dx * dx + dy * dy
    if not length:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length
    t = min(1.0, max(0.0, t))
    return math.hypot(a[0] + dx * t - p[0], a[1] + dy * t - p[1])


def side_of(p, q, r):
    """Which side of the line p-q the point r lies on."""
    return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])


def segment_gap(p, q, a, b):
    """Distance between the segments p-q and a-b, zero when they meet."""
    if (
        side_of(p, q, a) * side_of(p, q, b) < 0
        and side_of(a, b, p) * side_of(a, b, q) < 0
    ):
        return 0.0
    return min(
        point_gap(p, a, b), point_gap(q, a, b), point_gap(a, p, q), point_gap(b, p, q)
    )


def side_gap(axis, index, t, extents, walls):
    """Smallest gap between one side of the box, set out by t from the centre,
    and the walls.

    The box is centred on the origin with extents `axis` (negative side,
    positive side) along each axis, and the side is the one at index 0 or 1 of
    the given axis.
    """
    low, high = extents['v' if axis == 'u' else 'u']
    if axis == 'u':
        p, q = ((t, -low), (t, high)) if index else ((-t, -low), (-t, high))
    else:
        p, q = ((-low, t), (high, t)) if index else ((-low, -t), (high, -t))
    return min(segment_gap(p, q, a, b) for a, b in walls)


def fit_headhouse(ring, centre, ux, uy):
    """Half-extents of the roof headhouse along (ux, uy) and across it, as
    {'u': (negative side, positive side), 'v': (negative side, positive side)}.

    The towers are H-shaped and the headhouse stands on the core between the
    wings, which is narrower than the headhouse. Left at its nominal size it
    overhangs the core and runs its walls beside the parapet in parallel
    planes. Each side is drawn in to the furthest position that keeps every
    wall at HEADHOUSE_CLEARANCE, which leaves the box, and with it the centre,
    inside the footprint.
    """
    walls = [
        tuple(
            (
                (x - centre[0]) * ux + (y - centre[1]) * uy,
                -(x - centre[0]) * uy + (y - centre[1]) * ux,
            )
            for x, y in pair
        )
        for pair in zip(ring, ring[1:])
    ]
    extents = {'u': [HEADHOUSE[0] / 2] * 2, 'v': [HEADHOUSE[1] / 2] * 2}
    for _ in range(8):
        before = {axis: extents[axis][:] for axis in extents}
        for axis in extents:
            for index in (0, 1):
                # The gap to the walls is convex in the position of the side,
                # so the positions that are too close to a wall form one span
                # between the centre and the nominal side.
                if side_gap(axis, index, 0.0, extents, walls) < HEADHOUSE_CLEARANCE:
                    continue
                near, far = 0.0, extents[axis][index]
                if side_gap(axis, index, far, extents, walls) >= HEADHOUSE_CLEARANCE:
                    continue
                for _ in range(40):
                    middle = (near + far) / 2
                    if (
                        side_gap(axis, index, middle, extents, walls)
                        >= HEADHOUSE_CLEARANCE
                    ):
                        near = middle
                    else:
                        far = middle
                extents[axis][index] = near
        if extents == before:
            break
    if any(
        side_gap(axis, index, extents[axis][index], extents, walls)
        < HEADHOUSE_CLEARANCE
        for axis in extents
        for index in (0, 1)
    ):
        raise ValueError(f'roof headhouse does not fit inside {centre}')
    return extents


def build(b, z, C, detail):
    mesh = Mesh()
    ring = b['polygons'][0][0]
    h = b['height']
    walls = [
        (low, h if high is None else min(high, h), finish)
        for low, high, finish in WALL_COURSES
    ]
    courses = bay_courses(detail)
    # Every strip of every wall is cut at the same heights, so piers, cores and
    # glazing share one plane per wall and stay watertight. A core strip drawn
    # a few centimetres in front of its wall z-fights with it in the far view,
    # where the depth buffer resolves only a few centimetres.
    levels = sorted(
        {0.0, h, CORE[0], CORE[1]}
        | {v for course in (*walls, *courses) for v in course[:2]}
    )
    levels = [v for v in levels if 0 <= v <= h]

    def finish(mid, bay):
        if bay:
            for low, high, name in courses:
                if low <= mid < high:
                    return name
            if CORE[0] <= mid < CORE[1]:
                return CORE[2]
        for low, high, name in walls:
            if low <= mid < high:
                return name
        raise ValueError(f'{b["id"]}: no wall course at {mid} m')

    for poly, triangles in zip(b['polygons'], b['roofTriangles']):
        flat = [v for ring in poly for v in ring[:-1]]
        for i in range(0, len(triangles), 3):
            mesh.face(
                [(flat[k][0], flat[k][1], z + h) for k in triangles[i : i + 3]],
                C['paleRoof'],
            )
        for index, ring in enumerate(poly):
            for a, end in zip(ring, ring[1:]):
                dx, dy = end[0] - a[0], end[1] - a[1]
                length = math.hypot(dx, dy)
                ux, uy = dx / length, dy / length
                angle = math.atan2(dy, dx)
                # A continuous terracotta parapet surrounds the pale roof terrace.
                mesh.box(
                    (a[0] + end[0]) / 2,
                    (a[1] + end[1]) / 2,
                    z + h + 0.22,
                    length,
                    0.52,
                    0.44,
                    C['red'],
                    angle,
                    bottom=False,
                )
                bays = max(1, round(length / 3.3)) if index == 0 and length >= 5 else 0
                cuts = [0.0]
                for bay in range(bays):
                    cuts += [length * (bay + 0.17) / bays, length * (bay + 0.83) / bays]
                cuts.append(length)
                for strip, (s0, s1) in enumerate(zip(cuts, cuts[1:])):
                    p0 = (a[0] + ux * s0, a[1] + uy * s0)
                    p1 = (a[0] + ux * s1, a[1] + uy * s1)
                    for low, high in zip(levels, levels[1:]):
                        mesh.face(
                            [
                                (p0[0], p0[1], z + low),
                                (p1[0], p1[1], z + low),
                                (p1[0], p1[1], z + high),
                                (p0[0], p0[1], z + high),
                            ],
                            C[finish((low + high) / 2, strip % 2 == 1)],
                        )
                if detail and bays and length > 8:
                    # Projected sill plates cast real shadows between the stacked bays.
                    for bay in range(bays):
                        start = length * (bay + 0.17) / bays
                        stop = length * (bay + 0.83) / bays
                        mid = (start + stop) * 0.5
                        for floor in range(1, 31):
                            mesh.box(
                                a[0] + ux * mid + uy * 0.16,
                                a[1] + uy * mid - ux * 0.16,
                                z + 3.9 + (floor - 1) * 3,
                                stop - start + 0.18,
                                0.38,
                                0.17,
                                C['stone'],
                                angle,
                                bottom=False,
                            )
    # Roof headhouse and terracotta cap seen above the pale terrace.
    x, y = b['center']
    a, end = max(zip(ring, ring[1:]), key=lambda pair: math.dist(*pair))
    rot = math.atan2(end[1] - a[1], end[0] - a[0])
    ux, uy = math.cos(rot), math.sin(rot)
    extents = fit_headhouse(ring, (x, y), ux, uy)
    length, depth = sum(extents['u']), sum(extents['v'])
    # The fitted sides are not equal on the two walls of the core, so the box
    # sits off the building centre by half the difference.
    along = (extents['u'][1] - extents['u'][0]) / 2
    across = (extents['v'][1] - extents['v'][0]) / 2
    x += along * ux - across * uy
    y += along * uy + across * ux
    mesh.box(x, y, z + h + 1.5, length, depth, 3, C['stone'], rot, bottom=False)
    mesh.box(
        x, y, z + h + 3.17, length + 0.8, depth + 0.8, 0.34, C['red'], rot, bottom=False
    )
    return mesh
