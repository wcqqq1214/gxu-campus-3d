"""Fair thin terrain triangles after campus_leveling, in ENU metres."""

import json
from functools import cache
from pathlib import Path

import numpy as np


def _cell(x, y):
    # Pack 4 cm cells with room for the full northing range.
    return np.floor(x * 25).astype(np.int64) * 100_000 + np.floor(y * 25).astype(
        np.int64
    )


@cache
def _survey(filename):
    # Decoded east, north, height and fitted vertical displacement, all in mm.
    rows = np.asarray(json.loads(Path(__file__).with_name(filename).read_text())) / 1000
    x, y = rows[:, :2].T
    # Index every cell within the Draco rounding tolerance of each sample.
    keys = _cell(
        x[:, None] + [-0.009, -0.009, 0.009, 0.009],
        y[:, None] + [-0.009, 0.009, -0.009, 0.009],
    )
    cells, indices = np.unique(
        np.column_stack((keys.ravel(), np.arange(len(rows)).repeat(4))), axis=0
    ).T
    return cells, rows[indices]


def heights(name, x, y, z):
    """Adjust only surveyed soil vertices. Preserve separate lawn overlays."""
    if name.removesuffix('.001') != 'terrain':
        return z
    z = _adjust(x, y, z, 'campus_banks.json')
    return finish(name, x, y, z)


def finish(name, x, y, z):
    """Apply the second pass to terrain already graded by the first survey."""
    if name.removesuffix('.001') != 'terrain':
        return z
    return _adjust(x, y, z, 'campus_bank_finish.json')


def _adjust(x, y, z, filename):
    cells, rows = _survey(filename)
    keys = _cell(x, y)
    first = np.searchsorted(cells, keys)
    count = np.searchsorted(cells, keys, side='right') - first
    result = z.astype(float)
    tolerance = np.full(len(z), 0.010)
    # A vertical face can have several distinct elevations at the same XY.
    for slot in range(count.max(initial=0)):
        i = np.flatnonzero(count > slot)
        east, north, level, dz = rows[first[i] + slot].T
        error = abs(z[i] - level)
        match = (
            (abs(x[i] - east) < 0.009)
            & (abs(y[i] - north) < 0.009)
            & (error < tolerance[i])
        )
        tolerance[i[match]] = error[match]
        result[i[match]] = z[i[match]] + dz[match]
    return result
