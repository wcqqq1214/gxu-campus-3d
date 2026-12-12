"""Finish the dry plots between fixed roads, building pads and water margins."""

import json
from functools import cache
from pathlib import Path

import numpy as np

# Each run gives east, north and millimetres of cut/fill at 4 m intervals eastward.
# A missing station is a fixed point. Keep the displacements continuous across
# UV splits and duplicated corners of adjoining site meshes.
STEP = 4


@cache
def _grid():
    rows = json.loads(Path(__file__).with_suffix('.json').read_text())
    west = min(row[0] for row in rows) - STEP
    south = min(row[1] for row in rows) - STEP
    east = max(row[0] + STEP * (len(row) - 2) for row in rows)
    north = max(row[1] for row in rows) + STEP
    grid = np.zeros(((north - south) // STEP + 1, (east - west) // STEP + 1))
    for e, n, *mm in rows:
        i = (e - west) // STEP
        grid[(n - south) // STEP, i : i + len(mm)] = mm

    return grid, west, south, east, north


def grade_offsets(x, y):
    grid, west, south, east, north = _grid()

    def station(values, low, high):
        f = (np.clip(values, low, high) - low) / STEP
        i = np.minimum(f.astype(int), (high - low) // STEP - 1)
        return i, f - i

    i, a = station(x, west, east)
    j, b = station(y, south, north)
    return (
        (1 - b) * ((1 - a) * grid[j, i] + a * grid[j, i + 1])
        + b * ((1 - a) * grid[j + 1, i] + a * grid[j + 1, i + 1])
    ) / 1000


def grade_dry_plats(terrain):
    """Apply once after the final pond bank pass, before seam and tree checks."""
    for start in range(0, len(terrain.v), 250_000):
        chunk = np.asarray(terrain.v[start : start + 250_000])
        dz = grade_offsets(chunk[:, 0], chunk[:, 1])
        for i in np.flatnonzero(dz):
            x, y, z = terrain.v[start + i]
            terrain.v[start + i] = (x, y, z + float(dz[i]))
