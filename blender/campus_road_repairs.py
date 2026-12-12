"""Local pavement displacements in metres, after east_gate_grade."""

import json
from functools import cache
from pathlib import Path

import numpy as np


@cache
def _fields(path=Path(__file__)):
    # Rows store a west endpoint, northing and successive mm (weights in ‰)
    # on integer grids. A zero border tapers each patch into the street.
    fields = {}
    for name, rows in json.loads(path.with_suffix('.json').read_text()).items():
        west = min(row[0] for row in rows) - 1
        south = min(row[1] for row in rows) - 1
        width = max(row[0] + len(row) - 1 for row in rows) - west
        height = max(row[1] for row in rows) - south + 2
        grid = np.zeros((height, width))
        for x, y, *mm in rows:
            grid[y - south, x - west : x - west + len(mm)] = mm
        fields[name] = west, south, grid
    return fields


def _apply(field, x, y, z, *, attenuate=False):
    """Move all layers of a pavement together, including curb sides and paint."""
    if field is None:
        return z
    west, south, grid = field
    inside = (
        (x >= west)
        & (x < west + grid.shape[1] - 1)
        & (y >= south)
        & (y < south + grid.shape[0] - 1)
    )
    u, v = x[inside].astype(float) - west, y[inside].astype(float) - south
    i, j = u.astype(int), v.astype(int)
    a, b = u - i, v - j
    dz = (1 - b) * ((1 - a) * grid[j, i] + a * grid[j, i + 1]) + b * (
        (1 - a) * grid[j + 1, i] + a * grid[j + 1, i + 1]
    )
    result = z.astype(float)
    if attenuate:
        result[inside] *= 1 - dz * 0.001
    else:
        result[inside] += dz * 0.001
    return result


def heights(name, x, y, z):
    """Return corrected ENU heights without changing input arrays or topology."""
    name = name.removesuffix('.001')
    # The short exit bend needs half-metre controls to follow both edges.
    if name == 'north-campus-roads':
        z = _apply(_fields().get('north-campus-roads-detail'), 2 * x, 2 * y, z)
    # At overlapping paths, blend toward a common level before adding
    # the displacement. The stored level is already multiplied by its weight.
    if name == 'roads':
        z = _apply(_fields()['roads-weight'], x, y, z, attenuate=True)
        z = _apply(_fields()['roads-level'], x, y, z)
    return _apply(_fields().get(name), x, y, z)
