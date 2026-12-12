"""Fair short pavement humps after the surveyed grades have been seated."""

import json
from functools import cache
from pathlib import Path

import numpy as np

STEP = 3


@cache
def _corrections():
    # Eastward runs in micrometres keep the transverse limits on narrow faces
    # through interpolation. Missing controls lock the original level.
    rows = json.loads(Path(__file__).with_suffix('.json').read_text())
    x0 = min(r[0] for r in rows) - STEP
    y0 = min(r[1] for r in rows) - STEP
    nx = max((r[0] - x0) // STEP + len(r) - 2 for r in rows)
    ny = (max(r[1] for r in rows) - y0) // STEP + 1
    grid = np.zeros((ny + 1, nx + 1))
    for x, y, *rise in rows:
        i = (x - x0) // STEP
        grid[(y - y0) // STEP, i : i + len(rise)] = rise
    return x0, y0, grid


def offsets(x, y):
    """Sample one continuous displacement across coincident edges and UV splits."""
    x0, y0, grid = _corrections()
    s = np.clip((x - x0) / STEP, 0, grid.shape[1] - 1)
    t = np.clip((y - y0) / STEP, 0, grid.shape[0] - 1)
    i = np.minimum(s.astype(int), grid.shape[1] - 2)
    j = np.minimum(t.astype(int), grid.shape[0] - 2)
    a, b = s - i, t - j
    return (
        (1 - b) * ((1 - a) * grid[j, i] + a * grid[j, i + 1])
        + b * ((1 - a) * grid[j + 1, i] + a * grid[j + 1, i + 1])
    ) / 1_000_000


def fair_roads(mesh):
    for start in range(0, len(mesh.v), 100_000):
        xyz = np.asarray(mesh.v[start : start + 100_000])
        dz = offsets(xyz[:, 0], xyz[:, 1])
        for k in np.flatnonzero(dz):
            x, y, z = mesh.v[start + k]
            mesh.v[start + k] = (x, y, z + float(dz[k]))
