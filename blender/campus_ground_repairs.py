"""Local earthworks after east_gate_grade, in ENU metres."""

import json
from functools import cache
from pathlib import Path

import numpy as np


@cache
def _patches():
    # Each square stores millimetres of cut/fill on a south-to-north grid.
    return [
        (layer, west, south, step, np.asarray(rows) * 0.001)
        for layer, west, south, step, rows in json.loads(
            Path(__file__).with_suffix('.json').read_text()
        )
    ]


def heights(name, x, y, z):
    """Apply the same displacement to all copies of each ground vertex."""
    out = np.array(z, dtype=float)
    surface = name.removesuffix('.001')
    if surface not in ('terrain', 'green'):
        return out
    for layer, west, south, step, grid in _patches():
        if surface != layer:
            continue
        width = (len(grid) - 1) * step
        idx = np.flatnonzero(
            (x > west) & (x < west + width) & (y > south) & (y < south + width)
        )
        if not idx.size:
            continue
        u = (x[idx].astype(float) - west) / step
        v = (y[idx].astype(float) - south) / step
        i, j = u.astype(int), v.astype(int)
        u -= i
        v -= j
        out[idx] += (1 - v) * ((1 - u) * grid[j, i] + u * grid[j, i + 1]) + v * (
            (1 - u) * grid[j + 1, i] + u * grid[j + 1, i + 1]
        )
    return out
