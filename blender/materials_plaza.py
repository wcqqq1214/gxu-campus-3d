"""Continuous paving from the materials steps to the east carriageway.

Entrance coordinates are metres south (w), east (v) from the recessed doorway.
The two street gutters and existing stair toes are the fixed control lines.
Intermediate heights and the courses are estimates from the entrance, lateral
and reverse views, not survey elevations.
"""

import math

import numpy as np

ORIGIN = (-510.2119989537961, -899.4934300003906)
ANGLE = math.radians(89.76435021213877)
C, S = math.cos(ANGLE), math.sin(ANGLE)
WALKS = ('site-mainwalk--1--2', 'site-west-walk-grid-1-2')
NORTH = -25.39
WALL = -20.15
SOUTH = 26.5
BAY_END = 32.35
APRON = np.arange(-16, 18, 2)
# Original control rows are kept only for migrating existing editable meshes.
# The source data already contains the corrected rows.
_PREVIOUS = [
    5.27386,
    5.21808,
    5.16229,
    5.10651,
    5.05073,
    4.99495,
    4.93917,
    4.85767,
    4.75172,
    4.64578,
    4.56436,
    4.50634,
    4.44832,
    4.39029,
    4.33227,
    4.27424,
    4.21621,
]
ROW20 = np.array(
    [
        3.05924,
        3.022053,
        2.98486,
        2.72,
        2.38,
        2.08,
        1.89,
        1.78,
        1.748,
        1.76,
        1.785,
        1.824,
        1.89,
        1.984,
        2.10,
        2.22,
        2.35414,
    ]
)
ROW24 = np.array(
    [
        2.954,
        2.916,
        2.812,
        2.633,
        2.416,
        2.19,
        2.016,
        1.94,
        1.91,
        1.92,
        1.954,
        1.995,
        2.064,
        2.15,
        2.241,
        2.32,
        2.406,
    ]
)

# East kerb. The stone meets the inside of the kerb, short of its asphalt edge.
_KERB_W = [-25.39, -23, -20.15, -16, -12, -8, -4, 0, 4, 8, 12, 16, 20, 24, 26.5]
_KERB_Z = [
    2.044,
    2.022,
    2.11,
    2.24,
    2.35,
    2.46,
    2.57,
    2.66,
    2.74,
    2.79,
    2.84,
    2.89,
    2.93,
    2.97,
    3.017,
]
_SIDE = [17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 26.5]
_SHOULDER = [2.315, 2.27, 2.23, 2.18, 2.12, 2.13, 2.14, 2.27, 2.39, 2.52, 2.58]


def local(x, n):
    dx, dn = x - ORIGIN[0], n - ORIGIN[1]
    return dx * C - dn * S, dx * S + dn * C


def east_edge(w):
    return 47.87 + 0.00411 * w


def mix(a, b, t):
    return a + (b - a) * np.clip(t, 0, 1)


def parking(w, v):
    z = np.interp(
        v,
        [19.75, 22, 25, 28, 31, 34, 37, 40, 43, 46, 48],
        [1.093, 1.15, 1.25, 1.35, 1.44, 1.54, 1.65, 1.76, 1.88, 2.01, 2.04],
    )
    crossfall = mix(0.046, 0.009, (v - 27) / 10)
    surface = z + 0.022 + (w - NORTH) * crossfall
    surface += 0.024 * np.clip((v - 46) / 1.5, 0, 1)
    # Flush transition at the eight original grout-line control points.
    shoulder = np.interp(
        w,
        [NORTH, -25, -24.5, -24, -23, -22, -21, WALL],
        [1.086, 1.096, 1.114, 1.135, 1.184, 1.232, 1.280, 1.323],
    )
    lip = 0.009 + 0.013 * np.clip((w + 24.7) / 1.6, 0, 1)
    # A short inlay crosses the high side of the old bay at the joint.
    rise = 0.066 * np.clip((w + 22.8) / 0.66, 0, 1) * np.clip((v - 19.75) / 0.25, 0, 1)
    return mix(shoulder + lip + rise, surface, (v - 19.75) / 2.25)


def grade(w, v):
    """The upper pedestrian court, in absolute elevation."""
    shoulder = np.interp(
        w,
        [WALL, -20, -19.5, -19, -18.5, -18, -17.5, -17, -16.5, *APRON, *_SIDE],
        [
            1.389,
            1.469,
            1.73,
            1.964,
            2.188,
            2.395,
            2.576,
            2.756,
            2.916,
            *ROW20,
            *_SHOULDER,
        ],
    )
    front = np.interp(
        w,
        [WALL, *APRON, 18, 21, 23, 25, SOUTH],
        [2.77, *ROW24, 2.36, 2.276, 2.29, 2.52, 2.80],
    )
    alley = np.interp(w, _KERB_W, _KERB_Z) + 0.058
    mid = mix(front, alley, (v - 24) / (east_edge(w) - 24))
    # The low strip rejoins the upper court at the end of the stone wall.
    join = parking(WALL, v)
    weight = np.clip((-16 - w) / (-16 - WALL), 0, 1) * np.clip(
        (v - 24) / (BAY_END - 24), 0, 1
    )
    mid = mix(mid, join, weight)
    return mix(shoulder, mid, (v - 20) / 4)


def old_to_new(w, v):
    """Piecewise-linear displacement on precisely the old apron diagonals."""
    old24 = np.array(_PREVIOUS) - 1.39
    old20 = np.round(1.41 + (old24 - 1.41) * (2 / 3), 6)
    change = np.stack([ROW24 - old24, ROW20 - old20, np.zeros(len(APRON))])
    u = np.clip((w + 16) / 2, 0, 16)
    j = np.minimum(u.astype(int), 15)
    k = (v < 20).astype(int)
    t = np.where(k == 0, (24 - v) / 4, (20 - v) / 8)
    s = u - j
    # The strip's diagonal goes from (w0, v1) to (w1, v0).
    return (
        change[k, j] * (1 - np.maximum(s, t))
        + change[k + 1, j + 1] * np.minimum(s, t)
        + change[k, j + 1] * np.maximum(0, s - t)
        + change[k + 1, j] * np.maximum(0, t - s)
    )


def transform(vertices, kind, *, migrated=False):
    """Change only local vertex elevations. UVs and topology stay as authored."""
    if kind not in {'terrain', 'entry', 'walk'}:
        raise ValueError(kind)
    result = vertices.copy()
    indices = np.flatnonzero(
        (vertices[:, 0] > -499)
        & (vertices[:, 0] < -461)
        & (vertices[:, 1] > -927)
        & (vertices[:, 1] < -873)
        & (vertices[:, 2] < 5.75)
    )
    x, n, z = result[indices].T
    w, v = local(x, n)
    apron = (abs(w) <= 16.015) & (v >= 11.99) & (v <= 24.015)
    if not migrated and kind != 'walk':
        z[apron] += old_to_new(w[apron], np.clip(v[apron], 12, 24))
    if kind != 'entry':
        patch = (
            (w >= NORTH - 0.01)
            & (w <= SOUTH + 0.03)
            & (v >= 19.745)
            & (v <= east_edge(w) + 0.22)
            & ~apron
        )
        a, b = w[patch], v[patch]
        top = grade(a, b)
        # Below the masonry the soil follows the lower parking gutter. This
        # prevents the old embankment breaking through the retaining wall.
        curb = parking(a, b)
        top = np.where(a <= WALL + 0.15, curb, top)
        if kind == 'terrain':
            # Preserve the original graded bed at the stair and road seams.
            top = mix(z[patch], top - 0.082 + 0.016 * (z[patch] - 3.0), (b - 20) / 0.75)
            top = np.where(a < -22.05, np.minimum(z[patch], top), top)
            z[patch] = top
            # The original apron and its terrain used different diagonals.
            # Leave bedding clearance between their interpolated corners.
            z[apron] -= 0.028 * np.clip((v[apron] - 17) / 2, 0, 1)

        else:
            z[patch] = np.minimum(z[patch], top - 0.072 + 0.075 * (z[patch] - 3.1))
        # Seat crossing ground triangles out to the first row beyond the
        # south and east fascia. Leave the carriageway and its levels alone.
        edge = (
            (w >= 23.8)
            & (w < 27.7)
            & (v >= 24)
            & (v < 48.73)
            & ((w > 26.28) | (v > 47.75))
        )
        top = grade(np.minimum(SOUTH, w[edge]), np.minimum(east_edge(w[edge]), v[edge]))
        z[edge] = np.minimum(z[edge], top - 0.085 + 0.018 * (z[edge] - 3))
        if kind == 'terrain':
            gutter = (w > 23.4) & (w < 27.6) & (v > 47.2) & (v < 49.2)
            z[gutter] -= 0.069
    result[indices, 2] = z
    return result, result[:, 2] != vertices[:, 2]


def apply(base):
    """New builds read the entrance control heights directly from the data."""
    for name in ('terrain', *WALKS):
        mesh = base[name]
        points = np.asarray(mesh.v, dtype=float)
        updated, mask = transform(
            points, 'terrain' if name == 'terrain' else 'walk', migrated=True
        )
        for index in np.flatnonzero(mask):
            mesh.v[index] = tuple(updated[index])


def apply_native(scene):
    """One-time migration of a source with the earlier, short apron."""
    results = {}
    for name in ('资源环境与材料学院', 'terrain', *WALKS):
        obj = scene.objects[name]
        if not np.allclose(obj.matrix_world, np.eye(4)):
            raise ValueError(f'Expected world-aligned mesh: {name}')
        mesh = obj.data
        vertices = np.empty(3 * len(mesh.vertices), dtype=np.float32)
        mesh.vertices.foreach_get('co', vertices)
        kind = 'walk' if name in WALKS else 'terrain' if name == 'terrain' else 'entry'
        new, mask = transform(vertices.reshape(-1, 3).astype(float), kind)
        if not mask.any():
            raise ValueError(f'Missing plaza geometry: {name}')
        mesh.vertices.foreach_set('co', new.astype(np.float32).ravel())
        mesh.update()
        results[name] = int(mask.sum())
    return results
