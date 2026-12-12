"""Remove the folded grass fan at the north-west Biyun Lake walk."""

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
