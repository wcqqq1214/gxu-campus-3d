"""Level campus soil and lawns after the existing pavement bedding pass."""

from pathlib import Path

import numpy as np

from campus_road_repairs import _apply, _fields


def heights(name, x, y, z):
    """Apply the shared cut and fill once, in ENU metres."""
    if name.removesuffix('.001') not in ('terrain', 'green'):
        return z
    # Same metre grid and millimetre offsets as the pavement bedding fields.
    result = _apply(_fields(Path(__file__))['ground'], x, y, z)

    # Cut only the narrow terrain ridges crossing the three red decks.
    for east, north, ceiling in (
        (183.994, 36.001, 1.40),
        (184.252, 36.014, 1.17),
        (184.485, 36.100, 1.40),
        (185.050, 35.977, 1.40),
        (191.468, 36.578, 1.20),
        (191.726, 36.590, 1.19),
        (192.487, 36.627, 1.16),
        (93.313, 347.980, -0.486),
    ):
        peak = (abs(x - east) < 0.010) & (abs(y - north) < 0.010)
        result[peak] = np.minimum(result[peak], ceiling)
    diagonal = (x > 83.65) & (x < 83.93) & (abs(y - x - 274.33) < 0.04)
    result[diagonal] = np.minimum(result[diagonal], -0.67)
    ridge = (x > 559.65) & (x < 563.65) & (abs(y - x - 96) < 0.03)
    result[ridge] = np.minimum(result[ridge], -0.61)

    # Leave 10 mm under the adjacent road curb at the east walk corner.
    corner = (x > 466.45) & (x < 467.30) & (y > -499.55) & (y < -498.4)
    result[corner] = np.maximum(result[corner], 2.4714)
    return result
