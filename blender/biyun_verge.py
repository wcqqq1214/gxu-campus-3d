"""Remove folded grass faces at the north-west Biyun Lake walk."""

import numpy as np

# The graded bank already covers this edge. Six extra triangles join
# consecutive stations to the same tip and stand across the walk.
_BANK = np.array(
    [
        [174.096, 37.699],
        [174.128, 37.936],
        [174.160, 38.173],
        [174.225, 38.647],
        [174.257, 38.884],
        [174.289, 39.121],
        [174.482, 40.543],
    ]
)
_TIP = np.array([174.579, 41.254])


def keep(triangles: np.ndarray) -> np.ndarray:
    """Return a boolean per site-biyun-lake grass face in ENU metres."""
    retain = np.ones(len(triangles), dtype=bool)
    # The incremental native pass also submits batches of quads.
    if triangles.shape[1] != 3:
        return retain

    # Ignore grade changes and allow 1 cm per axis for Draco quantization.
    xy = triangles[:, :, :2]
    at_tip = (np.abs(xy - _TIP) < 0.01).all(axis=2).any(axis=1)
    matches = (np.abs(xy[at_tip, :, None] - _BANK) < 0.01).all(axis=3)
    stations = matches.any(axis=1)
    retain[at_tip] = ~(stations[:, :-1] & stations[:, 1:]).any(axis=1)
    return retain


# Generator stations along graded edges: endpoints in EN and subdivision
# count. Only triangles with all three corners on one edge are folds.
# This excludes the small infill triangles between adjacent profiles.
_EDGES = (
    (172.7013, 36.1280, 172.9416, 39.4107, 14),
    (174.0960, 37.6986, 172.9416, 39.4107, 9),
    (174.0960, 37.6986, 175.1807, 38.9202, 7),
    (174.0960, 37.6986, 174.2890, 39.1209, 6),
    (175.8275, 35.1304, 175.4906, 39.2692, 17),
    (176.8587, 36.2917, 175.4906, 39.2692, 14),
    (176.8587, 36.2917, 177.2297, 39.2983, 13),
    (178.2437, 36.3148, 177.3857, 38.8393, 11),
    (178.2437, 36.3148, 178.9687, 39.3274, 13),
    (179.6287, 36.3380, 178.9687, 39.3274, 13),
    (179.6287, 36.3380, 180.7078, 39.3564, 13),
    (181.0137, 36.3611, 180.8725, 37.7436, 6),
    (181.0137, 36.3611, 182.4468, 39.3855, 14),
    (182.3988, 36.3843, 182.4468, 39.3855, 13),
    (182.3988, 36.3843, 184.1859, 39.4146, 15),
    (183.7838, 36.4074, 185.9052, 39.3652, 15),
    # Folded edges east of the retaining wall.
    (190.3155, 33.5622, 192.5029, 35.7775, 13),
    (190.4496, 34.0158, 191.1873, 36.5108, 11),
    (192.5029, 35.7775, 194.3851, 36.8214, 4),
    (192.6531, 36.2663, 192.9533, 37.2438, 2),
    (193.8185, 35.0443, 194.3851, 36.8214, 3),
    (195.1341, 34.3111, 195.6135, 35.7612, 3),
    (171.6320, 37.9359, 172.9416, 39.4107, 8),  # western outer edge
)

# No second slope backs the western fan. Slide five stations along its
# line (at most 12 mm) so float32 and 15-bit export cover the old rim.
# Original EN rounded to millimetres -> new EN. Keep the graded heights.
WEST_RIM = {
    (171796, 38120): (171.789996, 38.113825),
    (172287, 38673): (172.292379, 38.679594),
    (172451, 38858): (172.458211, 38.866349),
    (172614, 39042): (172.614201, 39.042020),
    (172778, 39226): (172.781362, 39.230272),
}


def keep_graded(triangles: np.ndarray) -> np.ndarray:
    """Trim the original walk fan and the graded folds before export."""
    retain = keep(triangles)
    for x, y, u, v, count in _EDGES:
        step = np.array([u - x, v - y]) / count
        delta = triangles[:, :, :2] - (x, y)
        station = np.rint((delta @ step) / (step @ step)).clip(0, count)
        error = delta - station[:, :, None] * step
        retain[np.abs(error).max(axis=(1, 2)) < 0.0001] = False
    return retain
