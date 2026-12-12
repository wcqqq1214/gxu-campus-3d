"""Fit the lakeside walk and its grass verges after campus grading."""

import json
from pathlib import Path

import numpy as np

_SURVEY = json.loads(Path(__file__).with_suffix('.json').read_text())
# Height profiles tolerate the decoded terrain lattice's 6.2 mm half-step.
_TOL = 0.009
# Horizontal edits require the actual native or decoded XY pair. Quantization
# reverses some of the thin triangles, so their two fits cannot be exchanged.
_ANCHOR_TOL = 0.0001


def fit(x, y, z):
    """Return ENU metres for one terrain batch, matching the original vertices."""
    local = np.flatnonzero((x > 98) & (x < 114) & (y > 314) & (y < 347))
    if not local.size:
        return x, y, z

    east, north, height = x[local], y[local], z[local]
    out = np.column_stack((east, north, height))

    def match(e, n, low, high, radius=_TOL):
        return (
            (abs(east - e) < radius)
            & (abs(north - n) < radius)
            & (height > low - _TOL)
            & (height < high + _TOL)
        )

    for e, n, h, level in _SURVEY['slope']:
        out[match(e, n, h, h), 2] = level

    # Each fan includes its long edge's T-junction. Targets follow the
    # same profile while preserving each mesh's XY winding in float32.
    for group in ('fan_glb', 'fan_native', 'stacks'):
        for e, n, h, new_e, new_n, level in _SURVEY[group]:
            mask = match(e, n, h, h, _ANCHOR_TOL)
            out[mask] = new_e, new_n, level
            if group == 'stacks':
                out[mask, 2] += (height[mask] - h) * 0.02

    # South seam endpoints sit at -1.1507 m. The tightest native column
    # has a 23 µm step. At 1/128 scale it still exceeds one float32 ULP.
    for e, n, low, high in _SURVEY['south']:
        mask = match(e, n, low, high)
        out[mask, 2] = -1.1507 + (height[mask] + 1.1507) / 128

    result = x.copy(), y.copy(), z.copy()
    for axis, values in zip(result, out.T):
        axis[local] = values
    return result
