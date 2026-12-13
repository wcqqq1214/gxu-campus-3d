"""Seat the terrain below the south end of Yucai Plaza after campus grading."""

import json
from pathlib import Path

import numpy as np

# ENU metres. Each row caps one terrain location, including shared vertices.
# Fitted at terrain/paving triangle intersections across all five finishes.
# The west rim uses less clearance to keep the adjacent lawn at grade.
_CAPS = json.loads(Path(__file__).with_suffix('.json').read_text())


def heights(x, y, z):
    """Return terrain elevations with the plaza caps applied once or repeatedly."""
    local = (x > -386) & (x < -370) & (y > -1126) & (y < -1097)
    if not local.any():
        return z

    east, north, bed = x[local], y[local], z[local]
    for e, n, ceiling in _CAPS:
        match = (abs(east - e) < 0.007) & (abs(north - n) < 0.007)
        bed[match] = np.minimum(bed[match], ceiling)
    result = z.copy()
    result[local] = bed
    return result
