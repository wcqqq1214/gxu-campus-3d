"""Grade the two parking entrances of the materials college.

The walls and parking cells keep their authored footprint and elevations.
Here w points south, d west, in the original recessed-stair frame. Bed control
levels follow the existing north-parking and south-access ground patches.
The profiles below are model-space estimates, in metres.
"""

import numpy as np

from materials_plaza import local


def _ramp(t):
    return np.clip(t, 0, 1)


def _height(w, d, widths, depths, heights):
    j = np.clip(np.searchsorted(widths, w) - 1, 0, len(widths) - 2)
    h = np.array([np.interp(d, depths, row) for row in heights])
    step = np.asarray(widths)
    t = _ramp((w - step[j]) / (step[j + 1] - step[j]))
    k = np.arange(len(w))
    return h[j, k] * (1 - t) + h[j + 1, k] * t


def _grade(w, d):
    # Rows trace the original pavers from the outer edge to the rear lane.
    north = _height(
        w,
        d,
        [-21.89, -20, -18],
        [-4, -2, -0.9, -0.3],
        [
            [1.859, 1.587, 1.438, 1.356],
            [1.652, 1.428, 1.293, 1.213],
            [1.443, 1.263, 1.14, 1.06],
        ],
    )

    south = _height(
        w,
        d,
        [25, 27, 29, 29.45],
        [-6, -4, -2, -0.9, -0.3],
        [
            [1.33, 1.152, 0.908, 0.737, 0.625],
            [1.57, 1.326, 1.036, 0.852, 0.739],
            [1.814, 1.515, 1.155, 0.977, 0.901],
            [1.875, 1.545, 1.216, 1.034, 0.935],
        ],
    )
    return north, south


def _bed(w, d, z):
    # Keep 48 mm beneath the retained finish. Blend into the original soil,
    # leaving the perimeter channels and northeast stair bedding intact.
    north, south = _grade(w, d)
    n = (
        _ramp((w + 21.88) / 0.14)
        * _ramp((-18 - w) / 1.5)
        * _ramp((d + 4.61) / 0.61)
        * _ramp((-0.18 - d) / 0.12)
    )
    s = (
        _ramp((w - 25) / 1)
        * _ramp((29.6 - w) / 0.13)
        * _ramp((d + 6.3) / 0.6)
        * _ramp((-0.18 - d) / 0.12)
    )
    return n * np.maximum(0, north - 0.048 - z) + s * np.maximum(0, south - 0.048 - z)


def _road(w, d, z):
    # Raise the sunken north approach and ease the south crown down to the
    # original paving. Stop at the adjoining straight curb above the bend.
    n = _ramp((w + 23.4) / 1.28) * _ramp((-21.5 - w) / 0.4)
    dr = n * np.interp(
        d,
        [-5.45, -4.5, -3.9, -2.27, -2, -1.46, -1.13],
        [0, 0.103, 0.222, 0.222, 0.042, 0.026, 0],
    )
    end = np.interp(d, [-6.09, -5.48], [29.737, 30.5])
    s = _ramp((w - 28.72) / 0.75) * _ramp((end - w) / (end - 29.59))
    dr -= s * np.interp(
        d,
        [-24, -22, -14, -6.09, -5.48, 0.22, 1.1],
        [0, 0.055, 0.06, 0.086, 0.135, 0.238, 0],
    )
    # The narrow lane behind the southern parking row should meet the
    # transverse slope of the rear pavers over the entire blended width.
    dz = np.interp(w, [21, 23, 25, 26.8], [0, 0.047, 0.031, 0])
    dr -= dz * (d + 0.22) * _ramp((0.41 - abs(d + 0.22)) / 0.25)
    s = (
        _ramp((w - 28.8) / 0.5)
        * _ramp((29.7 - w) / 0.18)
        * _ramp((d + 5.5) / 0.35)
        * _ramp((0.65 - d) / 0.4)
    )
    line = np.interp(
        d,
        [-5.14, -4, -2, -1.4, -0.9, -0.3, 0.3],
        [1.483, 1.28, 1.03, 0.956, 0.931, 0.975, 0.98],
    )
    # The inner lip dips below the taller road crown at the bend. Match the
    # lip separately, keeping the vertical return of the curb at full depth.
    lip = np.interp(
        d,
        [-5.14, -4, -2, -1.4, -0.9, -0.3, 0.3],
        [0.242, 0.25, 0.172, 0.135, 0.097, -0.043, -0.043],
    )
    weight = s * _ramp((line + 0.165 - z) / 0.14)
    dr += weight * np.maximum(0, lip - dr)
    # Maintain a small reveal above the bed where the two surfaces meet.
    _, south = _grade(w, d)
    dr += s * _ramp((-1 - d) / 0.55) * np.maximum(0, south - 0.014 - z - dr)
    return dr


def transform(vertices, kind):
    """Apply to terrain, road, and coincident walk / navigation vertices."""
    result = vertices.copy()
    x, n, z = vertices.T
    chosen = np.flatnonzero(
        (z < 5.75)
        & (x > -511.0)
        & (x < -485)
        & (((n > -930) & (n < -920)) | ((n > -882) & (n < -875)))
    )
    w, v = local(x[chosen], n[chosen])
    if kind == 'terrain':
        change = _bed(w, -v, z[chosen])
    elif kind in ('roads', 'walk'):
        change = _road(w, -v, z[chosen])
    else:
        raise ValueError(kind)
    result[chosen, 2] += change
    return result, result[:, 2] != z


KINDS = {
    'terrain': 'terrain',
    'roads': 'roads',
    'site-west-walk-grid-1-2': 'walk',
    'navigation-west-walk-grid-1-2': 'walk',
}


def apply(base):
    """Run once after materials_plaza.apply on a fresh campus build."""
    for name, kind in KINDS.items():
        mesh = base[name]
        updated, mask = transform(np.asarray(mesh.v, dtype=float), kind)
        for index in np.flatnonzero(mask):
            mesh.v[index] = tuple(updated[index])


def apply_native(scene):
    """Migrate an existing source once, without changing topology or UVs."""
    counts = {}
    for name, kind in KINDS.items():
        obj = scene.objects[name]
        if not np.allclose(obj.matrix_world, np.eye(4)):
            raise ValueError(f'Expected world-aligned mesh: {name}')
        mesh = obj.data
        vertices = np.empty(3 * len(mesh.vertices), dtype=np.float32)
        mesh.vertices.foreach_get('co', vertices)
        new, mask = transform(vertices.reshape(-1, 3).astype(float), kind)
        if not mask.any():
            raise ValueError(f'Missing road approach: {name}')
        mesh.vertices.foreach_set('co', new.astype(np.float32).ravel())
        mesh.update()
        counts[name] = int(mask.sum())
    return counts
