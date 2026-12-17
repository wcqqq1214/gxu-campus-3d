"""Biyun Lake east walk, between Biyun Road and the Dongyuan access.

The mapped 8 m envelope of way/699156912 enters the west side of the
linked residences (way/759191492). Retain the building survey. The 2016
walk down the lane and 2019 junction view show a narrow threshold, an
unmarked carriageway and a shaded brick walk on the lake side. Dimensions
are estimates in campus ENU metres, not station coordinates or a survey.
"""

import numpy as np

WALK = 'site-mainwalk-1--1'
LINK = 'way/699156912'
WALL = (587.401, -0.03136)
SHOULDER = 1.64
WIDTH = 6.60


def wall(y):
    return WALL[0] + WALL[1] * y


def on_link(x, y):
    """Only reassign yellow faces in the short link, never either avenue."""
    return (y > -152) & (y < -9) & (x > 578) & (x < 597)


def _shift(x, y):
    old = 586.4183 - 0.029995 * y
    west = old - 4.0018
    east = old + 4.0018
    left, right = edges(y)
    t = np.clip((x - west) / (east - west), 0, 1)
    dx = (left - west) * (1 - t) + (right - east) * t
    return dx * np.clip(1 - np.maximum(west - x, x - east) / 12, 0, 1)


def edges(y):
    """Match both street mouths, then run parallel to the west wall."""
    old = 586.4183 - 0.029995 * y
    weight = np.interp(y, [-154, -152, -148, -144, -32, -16], [0, 0.14, 0.74, 1, 1, 0])
    right = wall(y) - SHOULDER
    return (
        (old - 4.0018) * (1 - weight) + (right - WIDTH) * weight,
        (old + 4.0018) * (1 - weight) + right * weight,
    )


def _rise(x, y):
    # The western crown of the grass verge is higher than the old road
    # bed. Take most of this crossfall out before the doorway threshold.
    left, right = edges(y)
    lift = np.interp(
        y,
        [-152, -115, -104, -96, -80, -64, -56, -48, -40, -32, -24, -16, -10],
        [0, 0, 0.095, 0.195, 0.265, 0.255, 0.25, 0.215, 0.19, 0.155, 0.13, 0.052, 0],
    )
    return lift * np.clip((right - x) / (right - left), 0, 1)


def reposition(vertices):
    """Carry all shared asphalt, paint and kerb vertices together."""
    xyz = np.array(vertices, dtype=float, copy=True)
    x, y, z = xyz.T
    mask = (x > 578) & (x < 598) & (y > -154) & (y < -10)
    x[mask] += _shift(x[mask], y[mask])
    z[mask] += _rise(x[mask], y[mask])
    return xyz, mask


def walk_vertices(vertices):
    """Move the two existing brick strips with their street-side kerbs."""
    xyz = np.array(vertices, dtype=float, copy=True)
    x, y, z = xyz.T
    west = (x > 579) & (x < 585) & (y > -55) & (y < -27)
    east = (x > 590) & (x < 595) & (y > -34) & (y < -6)
    # The kerb changes direction at the -32 and -16 m sections. Move
    # full cross-sections to the bends, keeping the bottom skirts intact.
    old = y.copy()
    y[(west | east) & (old < -33) & (old > -34)] = -32
    y[east & (old < -15) & (old > -16)] = -16
    left, right = edges(y)
    x[west] += left[west] - (582.4165 - 0.029995 * old[west]) + 0.079
    x[east] += right[east] - (590.4201 - 0.029995 * old[east]) - 0.079
    z[west] += _rise(x[west], y[west]) + 0.101
    z[east] += 0.122
    z += (old - y) * 0.039
    return xyz, west | east


def apply(base, colors):
    """Apply once, after the original road and pedestrian grading."""
    road = base['roads']
    xyz, _ = reposition(road.v)
    road.v = list(map(tuple, xyz))
    for index in np.flatnonzero(np.asarray(road.m) == colors['roadYellow']):
        center = xyz[list(road.f[index])].mean(axis=0)
        if on_link(*center[:2]):
            road.m[index] = colors['asphalt']
    walk = base[WALK]
    xyz, _ = walk_vertices(walk.v)
    walk.v = list(map(tuple, xyz))


def apply_native(scene):
    """Incremental equivalent for an uncorrected editable source copy."""
    result = {}
    for name, transform in (('roads', reposition), (WALK, walk_vertices)):
        obj = scene.objects[name]
        mesh = obj.data
        if mesh.users != 1 or not np.array_equal(obj.matrix_world, np.eye(4)):
            raise ValueError(('Expected untransformed single-user mesh', name))
        vertices = np.empty((len(mesh.vertices), 3), dtype=np.float32)
        mesh.vertices.foreach_get('co', vertices.ravel())
        updated, mask = transform(vertices)
        if name == 'roads':
            palette = {mat.name: i for i, mat in enumerate(mesh.materials)}
            paint = palette['roadYellow']
            indices = np.empty(len(mesh.polygons), dtype=np.int32)
            mesh.polygons.foreach_get('material_index', indices)
            link = [
                i
                for i in np.flatnonzero(indices == paint)
                if on_link(*mesh.polygons[int(i)].center[:2])
            ]
            if not link:
                raise ValueError(
                    'No original link stripe. Is the correction already applied?'
                )
            indices[link] = palette['asphalt']
            mesh.polygons.foreach_set('material_index', indices)
        mesh.vertices.foreach_set('co', updated.astype(np.float32).ravel())
        mesh.update()
        result[name] = int(mask.sum())
    scene.view_layers[0].update()
    return result
