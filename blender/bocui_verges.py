"""Seat the Bocui approach and Nongyuan Road verges below existing walks."""

import numpy as np

_APPROACH = 'infra-approach-bocui-bridge'
_CORRIDOR = 'infra-road-02'

# Surveyed ENU and finished U, metres. Match height too so the retaining
# wall follows the bank at its crown while its foot stays on the lower road.
_LEVELS = {
    _APPROACH: (
        # West path at the portal, then the next row up the slope.
        (131.098, -574.015, 4.701, 3.805),
        (130.019, -571.216, 4.738, 4.053),
        (128.941, -568.416, 4.893, 4.210),
        (127.347, -564.279, 5.004, 4.305),
        (125.909, -560.547, 5.096, 4.400),
        (132.872, -573.315, 5.617, 5.190),
        (131.770, -570.524, 5.650, 5.300),
        (130.669, -567.734, 5.752, 5.520),
        # Library South roadbed at the end of the Yucai paving.
        (274.279, -531.703, 3.100, 3.030),
        (276.449, -530.031, 3.090, 3.065),
        (278.279, -527.992, 3.093, 2.995),
        (280.279, -526.136, 3.109, 3.000),
        (272.776, -526.072, 2.691, 2.650),
        (274.776, -524.217, 2.760, 2.670),
        (276.776, -522.361, 2.835, 2.720),
    ),
    _CORRIDOR: (
        # Paired toe and shoulder below the west residence fence.
        (115.118, -530.067, 4.102, 3.44),
        (116.407, -529.262, 6.606, 5.80),
        (116.620, -532.503, 4.050, 3.43),
        (117.920, -531.715, 6.836, 5.96),
        (118.066, -534.928, 4.013, 3.45),
        (119.379, -534.162, 7.066, 6.14),
        (119.456, -537.361, 3.962, 3.31),
        (120.783, -536.620, 7.307, 6.26),
        (120.810, -539.842, 3.907, 3.14),
        (122.149, -539.123, 7.544, 6.39),
        (122.140, -542.359, 3.848, 3.44),
        (123.490, -541.659, 7.775, 7.14),
    ),
}


def fit(name, x, y, z):
    """Return absolute heights for native or decoded ENU arrays, in metres."""
    if name == '农院路 · 路段 infra-road-02':
        name = _CORRIDOR
    if name not in _LEVELS:
        return z
    result = z.copy()
    for east, north, old, new in _LEVELS[name]:
        # Allow for independent Draco grids on grass and concrete.
        match = (
            (np.abs(x - east) < 0.01)
            & (np.abs(y - north) < 0.01)
            & (np.abs(z - old) < 0.01)
        )
        result[match] = new
    return result


def apply(name, mesh, colors):
    """Grade only the finished verge faces, including their split vertices."""
    if name not in _LEVELS:
        return
    materials = {colors['grass']}
    if name == _APPROACH:
        materials.add(colors['bridgeConcrete'])
    ids = [i for face, mat in zip(mesh.f, mesh.m) if mat in materials for i in face]
    x, y, z = np.asarray([mesh.v[i] for i in ids]).T
    heights = fit(name, x, y, z)
    for j in np.flatnonzero(heights != z):
        mesh.v[ids[j]] = (x[j], y[j], heights[j])
