"""Finished court, service drives and verges of the structural laboratory."""

import json
from pathlib import Path

import numpy as np

FEATURE = 'way/957404988'
DATUM = 2.00
_ORIGINAL_DATUM = -4.76
BOUNDS = (-800, -798, -620, -665)
_SERVICE = 'paving-civil-platform-service-export'
_ENTRY = 'site-civil-platform-personnel-connection'
# The service road is split from the editable roads only during GLB export.
BLEND_NODES = frozenset(('terrain', 'roads', _ENTRY))
NODES = frozenset(('terrain', _SERVICE, _ENTRY))
_WALK = 'site-west-walk-physics'
EXTRA_MATERIALS = {'terrain': 'grass', _WALK: 'yucaiSidewalkAggregate'}


def _mix(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)


def _ground(x, y):
    # The north office and low wing share a level court. Keep the two truck
    # landings on the hall's other sides at 3.60 and 1.00 above that court.
    south = np.interp(
        x,
        [-724, -705, -696, -680, -660, -654, -641, -632],
        [3.93, 5.533, 5.507, 5.74, 5.74, 5.31, 4.39, 4.19],
    )
    street = np.interp(
        x,
        [-723, -716, -705, -695, -675, -655, -650, -645, -635, -631],
        [4.49, 4.99, 5.76, 6.13, 6.44, 6.44, 6.30, 5.98, 4.87, 4.36],
    )
    court = DATUM - 0.035
    hall = _mix(court, south, (-y - 765.1) / 23)
    toe = 2.966 + 0.019 * np.clip(x + 656.45, 0, 5)
    east = _mix(court, toe, (-y - 760.5) / 7.3)
    east = _mix(east, south, (-y - 774) / 14.1)
    hall = _mix(hall, east, (x + 673) / 16)
    bank = _mix(south, street, (-y - 788.1) / 8.5)
    level = np.where(y < -788.1, bank, hall)
    # Long, thin faces on the west drive need the same longitudinal
    # profile at both edges. Carry the grade to the junction at -798.
    west = np.interp(y, [-798, -788, -770, -750], [4.553, 3.96, 2.38, court])
    level = _mix(level, west, (-x - 716) / 5)
    # Roll the east turn out to the fixed crossfall of Physics' north road.
    turn = _mix(toe, 5.58 - 0.08 * (x + 640), (-y - 774) / 24)
    level = _mix(
        level, turn, np.clip((x + 655) / 10, 0, 1) * np.clip((-y - 768) / 6, 0, 1)
    )
    shoulder = np.interp(
        y, [-790, -777, -767, -725, -665], [4.19, 2.52, 1.65, 1.5, -0.25]
    )
    level = _mix(
        level, shoulder, np.clip((x + 644) / 17, 0, 1) * np.clip((y + 790) / 12, 0, 1)
    )
    level = _mix(level, -0.22, (y + 706) / 47)
    return level


def _junction(x, y):
    # Shared tangent at the diagonal turn below the north sidewalk.
    return 5.535 - 0.076 * (x + 640) - 0.115 * (y + 798)


def heights(name, x, y, z):
    """Return finished Z for original campus coordinates (east, north, up).

    Pass all in-bounds road vertices together so edge tops and feet pair up.
    Ground and the personnel connector may also be transformed in batches.
    """
    result = np.array(z, dtype=float)
    if name not in NODES and name != 'roads':
        return result
    a, b, c, d = BOUNDS
    inside = (a < x) & (x < c) & (b < y) & (y < d)
    if not inside.any():
        return result
    x, y, old = x[inside].astype(float), y[inside].astype(float), result[inside]
    # The stair connector is built against the original DEM before the final
    # grade. Carry its skirts and buried road overlap with the stair foot.
    raised = old + (DATUM - _ORIGINAL_DATUM)
    if name == _ENTRY:
        result[inside] = raised
        return result

    target = _ground(x, y)
    # Several long, nearly collinear cuts cross the verge. A single plane
    # keeps the intermediate vertices on the straight edge across each cut.
    plane = _junction(x, y)
    blend = np.minimum.reduce(
        [(x + 654) / 5, (-628 - x) / 4, (y + 798) / 1.25, (-782 - y) / 5]
    )
    # Retain the road lip against the existing southeast walk.
    approach = np.maximum((-635.2 - x) / 4, (y + 796.4) / 3)
    blend = np.minimum(blend, approach)
    if name != 'terrain':
        # Include all road vertices in the window together. An edge skirt
        # shares XY with its top, and must keep its original burial depth.
        points, group = np.unique(np.column_stack((x, y)), axis=0, return_inverse=True)
        group = group.ravel()
        top = np.full(len(points), -np.inf)
        np.maximum.at(top, group, old)
        # The east loading sill almost reaches the diagonal service drive.
        # Lower the verge across that opening, returning to the 8 cm kerb.
        loading = np.maximum(abs(y + 771) - 2.7, abs(x + 652) - 3)
        depth = top[group] - old
        target += _mix(0.03, 0.08, loading / 5) - depth
        plane += 0.08 - depth
        blend *= np.clip((-632 - x) / 2, 0, 1)
    # Retain a trace of the original profile on vertically cut triangles.
    target = _mix(target, old, 0.0002)
    # Keep the actual road contacts alongside the personnel stair.
    contact = np.maximum(abs(x + 691) - 2.5, abs(y + 742.4) - 6.8)
    target = _mix(raised, target, contact / 3)

    # Stop short of the lake and the two through roads. Leave the physics
    # sidewalk and its formed northern kerb on their existing line.
    west = (x + 800) / 55
    north = (-665 - y) / 13
    edge = _mix(-631.9, -620, (y + 788) / 10)
    east = (edge - x) / 4
    drive = np.clip((x + 650) / 7, 0, 1)
    south = (y + 798 - 1.6 * drive) / (1.5 + 2.5 * drive)
    south = _mix(np.clip(south, 0, 1), np.clip((y + 798) / 0.25, 0, 1), (-x - 718) / 2)
    weight = np.clip(west, 0, 1) * np.clip(north, 0, 1)
    weight *= np.clip(east, 0, 1) * south
    result[inside] = _mix(_mix(old, target, weight), plane, np.minimum(blend, 0.9998))
    return result


def apply(base):
    a, b, c, d = BOUNDS
    for name in BLEND_NODES:
        mesh = base[name]
        ids = [i for i, (x, y, _) in enumerate(mesh.v) if a < x < c and b < y < d]
        if not ids:
            continue
        x, y, z = np.asarray([mesh.v[i] for i in ids]).T
        levels = heights(name, x, y, z)
        for i in np.flatnonzero(levels != z):
            mesh.v[ids[i]] = (*mesh.v[ids[i]][:2], float(levels[i]))


def extra_faces(name):
    """Additional finished triangles in campus ENU, also used for replay."""
    if name == 'terrain':
        # The exported triangle edges round to different XY stations. Back
        # the open cuts with grass below the verge, clear of the road bed.
        x = np.array([-651, -627, -627, -651])
        y = np.array([-798, -798, -781, -781])
        z = _junction(x, y) - np.array([0.24, 0.24, 0.65, 0.65])
        return np.column_stack((x, y, z))[[[0, 1, 2], [0, 2, 3]]]
    if name != _WALK:
        return np.empty((0, 3, 3))

    # Close four empty recesses along the physics walk at their existing
    # millimetre stations, keeping the textured deck and kerb aligned.
    data = json.loads(Path(__file__).with_name('west_walk_network.json').read_text())
    points = np.asarray(data['physics']['mm'], dtype=float) / 1000
    triangles = []
    for ids, center in (
        ([*range(1079, 1095), *range(941, 954)], (-649.433, -796.587, 6.454)),
        (range(955, 968), (-645.52, -796.436, 6.17)),
        (range(968, 984), (-645.013, -796.459, 6.131)),
        (range(996, 1005), (-649.658, -797.983, 6.46)),
    ):
        rim = points[list(ids)]
        for a, b in zip(rim, np.roll(rim, -1, axis=0)):
            triangles.append((a[:3], b[:3], center))
        a, b = rim[0], rim[-1]
        low_a, low_b = a[[0, 1, 3]], b[[0, 1, 3]]
        triangles.extend([(a[:3], b[:3], low_b), (a[:3], low_b, low_a)])
    return np.asarray(triangles)


def add_repairs(base, colors):
    for name, material in EXTRA_MATERIALS.items():
        scale = 4 if name == 'terrain' else 0.8
        for face in extra_faces(name):
            base[name].face(
                [tuple(v) for v in face],
                colors[material],
                [tuple(p[:2] / scale) for p in face],
            )
