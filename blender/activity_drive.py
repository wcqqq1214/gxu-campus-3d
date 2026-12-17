"""Student centre kerbs, in the same ENU frame as mainwalk_profiles.

The lake junction and north bridge of way/760193720 are fixed. The
intermediate bend at the service entrance is not apparent on the aerial.
Keep the wall-side edges of the two tower landings in their original places.
The pale ground follows the building, stopping at the red causeway approach.
"""

import numpy as np

STONE = 'eastGateGranite'
RED = 'yucaiSidewalkAggregate'
WALKS = ('site-mainwalk-0-0', 'site-mainwalk-0--1')
GRADES = (
    'roads',
    'paving-lake-road-verge',
    'paving-campus-verge-0-0',
    'paving-campus-verge-sides',
    'paving-lake-road-rim',
)
# Centreline of the west road. Keep both of the surveyed end intersections.
SOUTH = (211.03022, 36.01202)
SIDE = (238.47205, 86.00583)
NORTH = (248.98714, 110.47397)


# way/760095242 and way/948683808. Preserve the north entrance and
# causeway junction. Radii are fitted to the intervening surveyed points.
AXIS = (
    (-5.2543, 341.15065),
    (11.53275, 343.63323),
    (31.34771, 345.56186),
    (45.10686, 344.45393),
    (57.20735, 341.70461),
    (72.69196, 336.91383),
    (92.615, 333.80),
)
BAYS = ((-1, 59.88, 6), (1, 53.21, 6))


def axis(n):
    # Circular-looking returns at the corners, without overshoot.
    def exact(y):
        for (a, x), (b, u) in zip(AXIS, AXIS[1:]):
            if y <= b:
                return x + (y - a) * (u - x) / (b - a)
        return AXIS[-1][1]

    return (
        sum(exact(n + i) * w for i, w in ((-4, 1), (-2, 4), (0, 6), (2, 4), (4, 1)))
        / 16
    )


def lane(n):
    return 354.63333 + (n + 12) * 0.007416


def width(n):
    return 2.56 + 1.05 * max(0, min(1, (n - 5.75) / 10, (89.35 - n) / 11))


def west_axis(n):
    x, y = SOUTH
    return x + (n - y) * (NORTH[0] - x) / (NORTH[1] - y)


def previous(n):
    return np.interp(n, [SOUTH[1], SIDE[1], NORTH[1]], [SOUTH[0], SIDE[0], NORTH[0]])


def shift(vertices, name):
    """Translate the road, paint, upstands and bedding together, once.

    Stone slabs grow toward the new road, tapering to zero displacement
    at the last column. The short cross street stays tied at the junction.
    """
    xyz = np.array(vertices, dtype=float, copy=True)
    x, n, z = xyz.T
    axis = previous(n)
    # Ease the former mitre across the service mouth. A sharp change in
    # shear here would invert the sliver on the inside of its asphalt fan.
    radius = 4.0
    t = np.maximum(0, radius - np.abs(n - SIDE[1]))
    slopes = (SIDE[0] - SOUTH[0]) / (SIDE[1] - SOUTH[1]) - (NORTH[0] - SIDE[0]) / (
        NORTH[1] - SIDE[1]
    )
    dx = west_axis(n) - axis + slopes * t * t / (4 * radius)
    lateral = x - axis
    if name in WALKS:
        weight = np.clip((7.96 - lateral) / 3.40, 0, 1)
        weight *= np.clip((n - 40.8) / 2, 0, 1)
    else:
        weight = np.clip((12.4 - np.abs(lateral)) / 6.9, 0, 1)
    mask = (n > 36.01202) & (n < 110.47397) & (abs(lateral) < 12.4) & (weight > 0)
    x[mask] += dx[mask] * weight[mask]
    return xyz, mask


def forecourt(e, n):
    """Select only the centre's existing walk runs. Exclude both bridges."""
    along = (e - 280.4307) * 0.38915 + (n - 11.065) * 0.92118
    return ((e > 216) & (e < 301) & (along > -11.5) & (along < 3.55)) | (
        (n > 39)
        & (n < 80)
        & (e > 211)
        & (e < 244)
        & (e - previous(n) > 3.5)
        & (e - previous(n) < 8.25)
    )


def apply(base, colors):
    for name in (*GRADES, *WALKS):
        m = base[name]
        if name in WALKS:
            v = np.asarray(m.v)
            for i in np.flatnonzero(np.asarray(m.m) == colors[RED]):
                x, n, _ = v[list(m.f[i])].mean(axis=0)
                if forecourt(x, n):
                    m.m[i] = colors[STONE]
        moved, _ = shift(m.v, name)
        m.v = list(map(tuple, moved))


def apply_native(scene):
    """Same operation on an existing scene. Do not change any other layers."""
    import bpy

    result = {}
    for name in (*GRADES, *WALKS):
        obj = scene.objects[name]
        mesh = obj.data
        if mesh.users != 1 or not np.array_equal(obj.matrix_world, np.eye(4)):
            raise ValueError(('Expected an untransformed unique mesh', name))
        if obj.get('GXU_ActivityDrive'):
            raise ValueError(('Already adjusted', name))
        v = np.empty((len(mesh.vertices), 3), np.float32)
        mesh.vertices.foreach_get('co', v.ravel())
        count = 0
        if name in WALKS:
            red = mesh.materials.find(RED)
            if red < 0:
                raise ValueError(('Missing path finish', name))
            if mesh.materials.find(STONE) < 0:
                mesh.materials.append(bpy.data.materials[STONE])
            stone = mesh.materials.find(STONE)
            for face in mesh.polygons:
                if face.material_index == red and forecourt(*face.center[:2]):
                    face.material_index = stone
                    count += 1
            if not count:
                raise ValueError(('Missing original flags', name))
        moved, mask = shift(v, name)
        mesh.vertices.foreach_set('co', moved.astype(np.float32).ravel())
        mesh.update()
        obj['GXU_ActivityDrive'] = 1
        result[name] = [int(mask.sum()), count]
    return result
