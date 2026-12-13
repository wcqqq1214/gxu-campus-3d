"""Finish the existing red sidewalks after campus grading, in ENU metres."""

import json
from functools import cache
from pathlib import Path

import numpy as np


@cache
def _profiles():
    data = json.loads(Path(__file__).with_suffix('.json').read_text())
    profiles = {}
    for name, (rows, points) in data.items():
        # Grid rows are [i, j, dz_mm, ...] at 2 m spacing. Point rows are
        # original [east, north, up, drop] in mm, with signed drop.
        controls = {}
        for i, j, *values in rows:
            for offset, value in enumerate(values):
                controls[i + offset, j] = value * 0.001
        points = np.asarray(points).reshape(-1, 4) * 0.001
        profiles[name] = controls, points[points[:, 0].argsort()]
    return profiles


def applies(name):
    return name in _profiles()


def lakeside_walk(x, y, z):
    """Finish way/760193719 left at 196.168 m, keeping both ends and skirt feet."""
    # Project along (-3, 2) and across (2, 3) without scaling. The two deck
    # edges lie at 1247.53 and 1236.72 on both native and Draco grids.
    along = 2 * y - 3 * x
    across = 2 * x + 3 * y
    deck = (
        (400 < along) & (along < 525) & (1236 < across) & (across < 1248) & (z > -0.9)
    )
    # Interior sections project to 402, 413, 423, ..., 523. Curb and bank
    # heights in mm clear the grass crests between sections.
    row = np.rint((along[deck] - 403) / 10).astype(int)
    levels = np.array(
        [
            [-641, -766],
            [-634, -670],
            [-633, -647],
            [-632, -636],
            [-625, -628],
            [-612, -614],
            [-597, -598],
            [-582, -585],
            [-569, -582],
            [-555, -592],
            [-542, -615],
            [-532, -652],
            [-528, -701],
        ]
    )
    result = z.copy()
    result[deck] = levels[row, (across[deck] < 1242).astype(int)] * 0.001
    return result


def heights(name, x, y, z):
    """Grade shared decks, then seat exposed feet and navigation crossings."""
    if not applies(name):
        return z
    controls, points = _profiles()[name]
    i, j = np.floor(x / 2).astype(int), np.floor(y / 2).astype(int)
    u, v = x / 2 - i, y / 2 - j
    result = z.astype(float)
    # The old civil approach was below both the road and the Physics join.
    if name == 'site-mainwalk--2--2':
        on_ramp = (-594 < x) & (x < -584) & (y > -790) & (y < -783) & (z > 1)
        result[on_ramp] = (
            2.106 - 0.077 * (x[on_ramp] + 593.52) - 0.031 * (y[on_ramp] + 788.37)
        )
    for di, a in ((0, 1 - u), (1, u)):
        for dj, b in ((0, 1 - v), (1, v)):
            dz = np.fromiter(
                (controls.get(key, 0) for key in zip(i + di, j + dj)),
                dtype=float,
                count=len(z),
            )
            result += a * b * dz

    # Skirt feet and hidden crossing links have their own corrections. Use
    # the original XYZ to distinguish them from the visible surface above
    # or below. The larger mainwalk tiles have coarser Draco coordinates.
    radius = 0.018 if name.startswith('site-mainwalk-') else 0.004
    start = np.searchsorted(points[:, 0], x - radius)
    stop = np.searchsorted(points[:, 0], x + radius)
    best = np.full(len(z), radius**2)
    correction = np.zeros(len(z))
    for offset in range((stop - start).max(initial=0)):
        idx = np.flatnonzero(start + offset < stop)
        east, north, level, depth = points[start[idx] + offset].T
        distance = (x[idx] - east) ** 2 + (y[idx] - north) ** 2 + (z[idx] - level) ** 2
        closer = distance < best[idx]
        best[idx[closer]] = distance[closer]
        correction[idx[closer]] = depth[closer]
    result -= correction
    # The red corner turns onto the main walk above a separate crossing link.
    # Fit the top to one plane without moving the buried skirt or the link.
    if name == 'site-west-walk-grid-2-1':
        turn = (
            (-134.33 < x)
            & (x < -133.63)
            & (-470.61 < y)
            & (y < -470.17)
            & (abs(z - 1.61) < 0.03)
        )
        result[turn] = 1.602 + 0.060 * (x[turn] + 134.31) + 0.036 * (y[turn] + 470.42)
    # One open deck edge spans two tiles with different prior grades.
    # Match its two copies and the narrow return on the west tile.
    if name in ('site-west-walk-grid-1-1', 'site-west-walk-grid-2-1'):
        level = 1.37 if name == 'site-west-walk-grid-1-1' else 1.54
        seam = (
            (abs(x + 150.035) < 0.04)
            & (abs(y + 441.78) < 0.05)
            & (abs(z - level) < 0.03)
        )
        result[seam] = 1.620 + 0.040 * (x[seam] + 150.012) - 0.044 * (y[seam] + 441.756)
    # The east corner shares a deck vertex with the skirt foot. Seat both
    # on the local fill, leaving the 2.55 m curb lip intact.
    if name == 'site-mainwalk-0--2':
        corner = (
            (abs(x - 466.736) < 0.018)
            & (abs(y + 499.295) < 0.018)
            & (abs(z - 2.509) < 0.018)
        )
        result[corner] = 2.472
    if name == 'site-mainwalk-0-0':
        return lakeside_walk(x, y, result)
    return result
