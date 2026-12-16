"""Locate seats for joinery on the actual, editable GXU buildings.

Only accept the glass of the original construction families, on its expected
side of the wall, paired with a matching transom or mullion. A modelled return,
balcony or party wall need not have a window at every catalogue grid point.
"""

import math
from collections import defaultdict

import numpy as np

from campus_neighbourhoods import GARAGE_ROWS, HOMES
from campus_neighbourhoods import IDS as NEIGHBOURS
from campus_residences import IDS as RESIDENCES
from campus_residences import LANES, ROWS, WEST


def points_for(building, quads, tags):
    """Yield (template, east, north, z, rotation, sx, sy, sz).

    The local X axis runs to the right as viewed from outside the building.
    Local -Y points into the street. All offsets and widths are in metres.
    """
    fid = building['id']
    row = fid in RESIDENCES
    neighbourhood = fid in NEIGHBOURS
    dwelling = row or fid in HOMES
    floor = building['elevation']
    height = building['form']['height']
    levels = int(building['form']['levels'])
    q = np.asarray(quads, dtype=np.float64)
    if not len(q) or not levels:
        return
    horizontal = q[:, 1] - q[:, 0]
    vertical = q[:, 2] - q[:, 1]
    upright = (
        (abs(horizontal[:, 2]) < 0.0005)
        & (vertical[:, 2] > 0.02)
        & (np.linalg.norm(vertical[:, :2], axis=1) < 0.0005)
        & (np.linalg.norm(q[:, 3] - q[:, 0] - vertical, axis=1) < 0.0005)
    )
    faces, tags = q[upright], np.asarray(tags)[upright]
    middles = faces.mean(axis=1)
    widths = np.linalg.norm(faces[:, 1] - faces[:, 0], axis=1)
    heights = faces[:, 2, 2] - faces[:, 1, 2]
    axes = (faces[:, 1, :2] - faces[:, 0, :2]) / np.maximum(widths[:, None], 1e-8)
    pane = np.isin(tags, ['glass', 'shadeGlass'])
    # Measure depth on the supporting edge, never on a world-axis bounding box.
    for poly in building['polygons']:
        for ring_index, ring in enumerate(poly):
            ccw = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:])) > 0
            for a, b in zip(ring, ring[1:]):
                length = math.dist(a, b)
                if length < 2.0:
                    continue
                if ccw == bool(ring_index):
                    a, b = b, a
                tangent = np.subtract(b, a) / length
                normal = np.array([tangent[1], -tangent[0]])
                angle = math.atan2(tangent[1], tangent[0])
                rel = middles[:, :2] - a
                station, depth = rel @ tangent, rel @ normal
                in_wall = (
                    (axes @ tangent > 0.99999)
                    & (station > 0.04)
                    & (station < length - 0.04)
                    & (depth > 0.005)
                    & (depth < 1.55)
                )
                if not in_wall.any():
                    continue

                def match(u, d, h, w, t):
                    return np.any(
                        in_wall
                        & (abs(station - u) < 0.001)
                        & (abs(depth - d) < 0.001)
                        & (abs(middles[:, 2] - h) < 0.001)
                        & (abs(widths - w) < 0.001)
                        & (abs(heights - t) < 0.001)
                    )

                def item(name, u, d, z, sx=1, sy=1, sz=1):
                    x, y = a + u * tangent + d * normal
                    return name, x, y, z, angle, sx, sy, sz

                fitted = []
                for j in np.flatnonzero(
                    in_wall & pane & (widths > 0.91) & (heights > 1.27)
                ):
                    u, d, w, h = station[j], depth[j], widths[j], heights[j]
                    z = middles[j, 2]
                    top = z + h / 2
                    if (
                        (dwelling or neighbourhood)
                        and abs(d - 0.175) < 0.001
                        and abs(h - 2.6) < 0.001
                    ):
                        if abs(w - 2.2) < 0.001 and match(
                            u,
                            0.195 if row else 0.202,
                            z + 0.11,
                            0.077 if row else 0.078,
                            2.38,
                        ):
                            yield item('door', u, d, z)
                        continue
                    if (
                        row
                        and abs(d - 0.046) < 0.001
                        and abs(h - 1.66) < 0.001
                        and match(u, 0.104, top - 0.3995, w, 0.061)
                    ):
                        screened = match(u, 0.083, z, 0.039, h)
                        hood = match(u, 0.36, top + 0.05, w + 0.16, 0.10)
                        yield item(
                            'hood' if hood else 'paired', u, d, z, w / 2.1, sz=h / 1.71
                        )
                    elif (
                        neighbourhood
                        and abs(d - 0.045) < 0.001
                        and match(u, 0.081, top - 0.4, w, 0.06)
                    ):
                        screened = match(u, 0.071, z, 0.043, h)
                        yield item(
                            'wide' if w > 2.55 else 'paired',
                            u,
                            d,
                            z,
                            w / (3.8 if w > 2.55 else 2.1),
                            sz=h / 1.71,
                        )
                    elif (
                        not (row or neighbourhood)
                        and abs(d - 0.25) < 0.001
                        and match(u, 0.32, z, 0.055, h)
                        and match(u, 0.18, z, w + 0.30, h + 0.30)
                    ):
                        # Includes only the ordinary bays retained on hand-modelled buildings.
                        yield item('school', u, d, z, w / 2.1, sz=h / 1.815)
                        continue
                    else:
                        continue
                    fitted.append(j)
                    if screened:
                        yield item('grille', u, d, z, w / 2.1, sz=h / 1.71)

                if not (neighbourhood or row):
                    continue
                if row:
                    # Only model the fan and bracket on an existing corbel and condenser.
                    for j in np.flatnonzero(
                        in_wall
                        & (tags == 'paleRoof')
                        & (abs(depth - 0.415) < 0.001)
                        & (abs(widths - 0.85) < 0.001)
                        & (abs(heights - 0.51) < 0.001)
                    ):
                        u, z = station[j], middles[j, 2]
                        if match(u, 0.46, z - 0.30, 0.95, 0.09):
                            yield item('condenser', u, depth[j], z)
                if not dwelling:
                    continue
                for j in np.flatnonzero(
                    in_wall
                    & (tags == 'shadeGlass')
                    & (depth > 0.6)
                    & (widths > 1.9)
                    & (widths < 4.1)
                    & (heights > 1.9)
                ):
                    u, d, w, h = station[j], depth[j], widths[j], heights[j]
                    z = middles[j, 2]
                    if row:
                        if abs(h - 2.12) > 0.001 or not match(
                            u, d + 0.022, z, 0.042, h
                        ):
                            continue
                    elif not match(u, d + 0.023, z, 0.046, h):
                        continue
                    yield item('enclosure', u, d, z, w / 3.4, d, h / 2.2)
                    # The west lanes show individual green canopies over some screened balconies.
                    if (
                        row
                        and ROWS[fid] in (WEST, LANES)
                        and ((round(u * 3) + round((z - floor) / 3.3)) % 4 == 1)
                    ):
                        yield item('sunshade', u, d, z + h / 2, w / 3.4)
                # Straight, full-height returns only. Avoid the tight courtyard
                # corners, garage doors and protruding ledges on the street wall.
                if (
                    len(fitted) < 4
                    or length < 9
                    or len(ring) != 5
                    or fid in GARAGE_ROWS
                ):
                    continue
                for side in (1, -1) if length > 28 else (1,):
                    u = 0.31 if side == 1 else length - 0.31
                    blocked = (
                        in_wall
                        & (abs(station - u) < widths / 2 + 0.11)
                        & (middles[:, 2] < floor + height - 0.30)
                        & (heights > 0.038)
                        & (depth < 0.34)
                    )
                    if blocked.any():
                        continue
                    # End the pipe above the plinth and just below the roof flashing.
                    for i in range(levels):
                        yield item(
                            'downpipe',
                            u,
                            0,
                            floor + 0.32 + i * (height - 0.59) / levels,
                            sz=(height - 0.59) / (levels * 3.3),
                        )
                    yield item('outlet', u, 0, floor + 0.32)
                    yield item('elbow', u, 0, floor + height - 0.27)


def stack_points(points):
    """Compact repeated floor stacks. Millimetres, 1e-5 rad and 1e-4 scale."""
    stacks = defaultdict(set)
    for kind, x, y, z, theta, sx, sy, sz in points:
        key = (
            kind,
            round(x * 1000),
            round(y * 1000),
            round(theta * 100000),
            round(sx * 10000),
            round(sy * 10000),
            round(sz * 10000),
        )
        stacks[key].add(round(z * 1000))
    return [[*key, *sorted(heights)] for key, heights in sorted(stacks.items())]
