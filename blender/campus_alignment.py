"""Local plan corrections in ENU metres, applied once after vertical grading."""

import json
from functools import cache
from pathlib import Path

import numpy as np


def applies(name):
    return name in (
        'roads',
        'north-campus-roads',
        'site-yucai-sidewalks',
        'site-sidewalk-west-market-north',
    ) or name.startswith(('site-mainwalk-', 'site-west-walk-', 'site-road-'))


@cache
def _bends():
    # Each OSM way-vertex key identifies a centre, tangent bisector, half-length,
    # half-width and equally spaced lateral offsets (metres, zero at both ends).
    records = json.loads(Path(__file__).with_suffix('.json').read_text())
    return [
        (cx, cy, ux, uy, width, np.linspace(-length, length, len(offsets)), offsets)
        for cx, cy, ux, uy, length, width, offsets in records.values()
    ]


def xy(name, x, y):
    """Translate whole cross sections, always evaluating on the original XY."""
    if not applies(name):
        return x, y
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    east, north = x.copy(), y.copy()
    for cx, cy, ux, uy, width, stations, offsets in _bends():
        reach = width + 5
        idx = np.flatnonzero(
            (np.abs(x - cx) < abs(ux) * stations[-1] + abs(uy) * reach)
            & (np.abs(y - cy) < abs(uy) * stations[-1] + abs(ux) * reach)
        )
        if not idx.size:
            continue
        dx, dy = x[idx] - cx, y[idx] - cy
        along = dx * ux + dy * uy
        lateral = np.abs(dy * ux - dx * uy)
        # Carry the curb and sidewalk with the lane, then ease out across 5 m.
        fade = np.clip((reach - lateral) / 5, 0, 1)
        move = np.interp(along, stations, offsets) * fade * fade * (3 - 2 * fade)
        east[idx] -= move * uy
        north[idx] += move * ux
    return east, north
