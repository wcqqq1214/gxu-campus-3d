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


def tower_bed(x, y, z):
    """Seat the grass below the kerb west of the old water tower.

    The curb and asphalt have independent triangle edges. Target heights
    clear the intersections on both native and quantized meshes without
    touching adjacent trees, the road crown or the brick pavement.
    """
    local = np.flatnonzero((x > 221) & (x < 231) & (y > 47) & (y < 63))
    if not local.size:
        return z
    east, north, height = x[local], y[local], z[local]
    out = z.copy()
    for e, n, h, level in _SURVEY['tower']:
        mask = (
            (abs(east - e) < _TOL) & (abs(north - n) < _TOL) & (abs(height - h) < _TOL)
        )
        out[local[mask]] = level
    return out


def fit(x, y, z):
    """Return ENU metres for one terrain batch, matching the original vertices."""
    z = tower_bed(x, y, z)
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


def fan_stations(start, x, y):
    """Collect every copy of the three native seam stations during grading."""
    for label, (east, north) in (
        ('west', _SURVEY['fan_native'][0][3:5]),
        ('mid', _SURVEY['fan_native'][-1][3:5]),
        ('east', (118.13967, 333.48486)),
    ):
        mask = (abs(x - east) < _ANCHOR_TOL) & (abs(y - north) < _ANCHOR_TOL)
        for i in np.flatnonzero(mask):
            yield start + int(i), label


def join_native_fan(mesh, stations):
    """Split the long side at the opposite bank's actual middle vertex."""
    # Adjacent source triangles can have separate indices at the same point.
    # Keep directed edges so the two new faces inherit the parent's winding.
    matches = []
    vertices = stations.keys()
    for i, face in enumerate(mesh.f):
        if len(face) != 3 or vertices.isdisjoint(face):
            continue
        for j, b in enumerate(face):
            a = face[j - 1]
            if a in stations and b in stations:
                edge = stations[a], stations[b]
                matches.append((edge, (i, a, b, face[j - 2])))

    edges = dict(matches)
    expected = {('east', 'west'), ('west', 'mid'), ('mid', 'east')}
    if len(matches) != 3 or edges.keys() != expected:
        raise ValueError(f'Unexpected lakeside terrain edges: {matches}')

    i, east, west, tip = edges['east', 'west']
    first, mid, _, _ = edges['mid', 'east']
    second = edges['west', 'mid'][0]
    mesh.f[i] = (tip, east, mid)
    mesh.f.append((tip, mid, west))
    mesh.m.append(mesh.m[i])
    # The surveyed grass faces use EN/4, including the moved seam corners.
    for index in (i, first, second, len(mesh.f) - 1):
        mesh.face_uvs[index] = [
            (mesh.v[k][0] / 4, mesh.v[k][1] / 4) for k in mesh.f[index]
        ]
