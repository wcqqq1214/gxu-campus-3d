"""Fit the east residence corridor to surveyed edges and rejoin both ends."""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

PROFILE = json.loads(Path(__file__).with_suffix('.json').read_text())
SECTIONS = np.asarray(PROFILE['sections'], dtype=float)
OLD_AXIS = np.array([(95, 478.485), (374.77, 470.378), (470.52, 468.165)])


def reposition(vertices, *, vertical=True):
    out = np.asarray(vertices, dtype=float).copy()
    x, y = out[:, 0], out[:, 1]
    axis = np.interp(y, OLD_AXIS[:, 0], OLD_AXIS[:, 1])
    # Hard bounds keep adjacent entrances fixed beyond their tie-in distance.
    selected = (
        (y > SECTIONS[0, 0]) & (y < SECTIONS[-1, 0]) & (abs(x - axis) < 19)
    )
    if not selected.any():
        return out, selected
    station = y[selected]
    old = axis[selected]
    west = np.interp(station, SECTIONS[:, 0], SECTIONS[:, 1])
    east = np.interp(station, SECTIONS[:, 0], SECTIONS[:, 2])
    end_weight = np.minimum(
        1, np.minimum((station - SECTIONS[0, 0]) / 12, (SECTIONS[-1, 0] - station) / 12)
    )
    west_walk = PROFILE['westWalkWidth']
    source = (-19, -7.03, -4.03, -4.0, 0.0, 4.0, 19)
    target = (
        old - 19,
        west - 0.03 - west_walk,
        west - 0.03,
        west,
        (west + east) / 2,
        east,
        old + 19,
    )
    offset = x[selected] - old
    corrected = x[selected].copy()
    for lo, hi, a, b in zip(source, source[1:], target, target[1:]):
        segment = (offset >= lo) & (offset < hi)
        t = (offset[segment] - lo) / (hi - lo)
        corrected[segment] = a[segment] + t * (b[segment] - a[segment])
    out[selected, 0] = x[selected] + end_weight * (corrected - x[selected])
    if vertical:
        out[selected, 2] += vertical_delta(station, offset, end_weight)
    return out, selected


def vertical_delta(north, offset, weight):
    stations, offsets, deltas = grade_data()
    i = np.searchsorted(stations, north, side='right') - 1
    j = np.searchsorted(offsets, offset, side='right') - 1
    t = (north - stations[i]) / (stations[i + 1] - stations[i])
    u = (offset - offsets[j]) / (offsets[j + 1] - offsets[j])
    a = deltas[i, j] * (1 - u) + deltas[i, j + 1] * u
    b = deltas[i + 1, j] * (1 - u) + deltas[i + 1, j + 1] * u
    # Retain the existing road-to-terrain clearance over the new subgrade.
    # A small central allowance covers interpolation across triangles.
    margin = 0.045 * weight * np.clip((8 - abs(offset)) / 4, 0, 1)
    return a * (1 - t) + b * t + margin


@lru_cache(maxsize=1)
def grade_data():
    raw = json.loads(Path(__file__).with_name('east_residence_grade.json').read_text())
    return tuple(np.asarray(raw[key], dtype=float) for key in ('stations', 'offsets', 'deltas'))


def apply(base):
    # The same corridor transform feeds the editable roads, render and pick mesh.
    for key in ('roads', 'site-mainwalk-0-0', 'site-mainwalk-1-0'):
        mesh = base.get(key)
        if mesh is not None and mesh.v:
            points, _ = reposition(mesh.v)
            mesh.v = list(map(tuple, points))
