"""Seat the residence apron and the adjoining streets in one local frame."""

import numpy as np

NODES = frozenset({'terrain', 'roads'})
BOUNDS = (370, -410, 490, -280)
DATUM = 0.81

# Local ENE and NNW metres from the origin of way/1076517227. Additional
# west stations resolve the parallel carriageway, service lane and stair toes.
_U = np.array(
    [
        -58,
        -53,
        -48,
        -44,
        -42,
        -38,
        -37,
        -36,
        -34,
        -33,
        -26,
        -12,
        4,
        18,
        30,
        38,
        42,
        46,
        51,
    ]
)
_V = np.array([-47, -38, -32, -28, -20, -10, 0, 10, 20, 26, 29, 32, 38, 44, 52])

# Finished pavement elevations, south to north. Fit to the existing road and
# terrain triangle intersections, preserving door clearances and limiting
# crossfall on long, thin faces. Keep 0.01 mm precision for narrow triangles.
# fmt: off
_PAVEMENT = np.array([
    [274429, 263401, 233026, 157681, 138491, 291909, 293503, 281678, 249565, 238426, 191318, 186340, 82996, 38714, -53461, -94986, -106824, -124275, -161065],
    [263551, 248195, 272957, 185726, 148996, 170870, 174957, 176872, 172851, 169318, 154035, 122135, 79477, 55706, 53621, 66255, 60389, 22110, -100177],
    [269311, 269836, 239341, 205945, 166718, 141576, 150871, 139096, 134319, 134052, 117044, 96515, 95615, 91945, 84955, 103234, 66231, 19943, -94945],
    [235461, 234157, 216120, 200869, 162512, 127194, 106167, 128142, 100363, 95550, 94280, 94460, 94880, 96616, 77016, 121442, 20706, -23828, -113882],
    [253100, 246575, 220633, 179710, 141317, 118381, 112490, 103453, 97704, 94800, 94591, 94500, 94501, 96934, 97511, 70223, 32527, -20360, -192605],
    [279019, 278814, 243815, 219525, 182328, 165767, 159442, 153014, 91310, 94706, 94274, 94485, 94500, 94541, 95149, 94724, 72058, 61945, 302400],
    [331148, 328536, 292193, 255046, 236435, 199158, 204339, 174267, 100131, 94306, 94534, 94496, 94500, 100448, 98647, 95684, 112806, 99408, 67697],
    [443092, 384043, 343700, 308680, 288903, 248815, 238686, 199904, 117521, 95489, 94434, 94456, 94500, 95169, 94993, 95884, 81501, 76872, -840],
    [510769, 441505, 400277, 361809, 341075, 297838, 286874, 239213, 154412, 94220, 94454, 94499, 96726, 95839, 94205, 96471, 115457, 96144, 133692],
    [522983, 478908, 430431, 393874, 354486, 313367, 288584, 281223, 179283, 95571, 94445, 94911, 99573, 97252, 98808, 96838, 91052, 100078, 132784],
    [518895, 425284, 446981, 417256, 362985, 320523, 313786, 297127, 220674, 141689, 136736, 112895, 73078, 89710, 126343, 115673, 57448, 81226, 123717],
    [531589, 470073, 466401, 445616, 362167, 329296, 316612, 313915, 283789, 261173, 228998, 153222, 86574, 73856, 118433, 87848, 57026, 80624, 123053],
    [543487, 478267, 510511, 497687, 407265, 331596, 325753, 301037, 317268, 316580, 284738, 224635, 155169, 146116, -351913, 70, 72577, 103210, 141857],
    [556056, 498702, 547436, 568470, 522102, 430969, 414642, 399370, 371276, 377073, 338505, 269162, 203614, 190677, -41521, 74326, 112525, 134653, 171637],
    [576585, 534012, 603599, 599792, 580709, 500130, 468041, 421043, 294769, 255645, 453420, 328955, 239849, 217558, 166768, 169235, 186221, 209337, 242661],
]) / 100_000
# fmt: on


def _station(axis, s):
    i = np.clip(np.searchsorted(axis, s) - 1, 0, len(axis) - 2)
    return i, np.clip((s - axis[i]) / (axis[i + 1] - axis[i]), 0, 1)


def _weight(u, v, x, y):
    # Fade to the original survey before the agricultural college, the
    # southwest main walk, and the dormitories along the east perimeter.
    x0, y0, _, y1 = BOUNDS
    margins = [
        (u + 59) / 6,
        (50 - u) / 7,
        (v + 48) / 10,
        (55 - v) / 11,
        (x - x0) / 5,
        (y - y0) / 7,
        (y1 - y) / 7,
        np.maximum((v + 39) / 10, (u + 44) / 8),
        np.maximum((26 - u) / 12, (30 - v) / 10),
        np.maximum((u + 51) / 6, (26 - v) / 7),
        np.maximum((40 - u) / 10, (v + 34) / 20),
    ]
    return np.clip(np.minimum.reduce(margins), 0, 1)


def heights(name, x, y, z):
    """Return absolute Up in metres for original campus East, North, Up arrays.

    Apply once, after road_surface_grade. Inputs may be split at any vertex.
    """
    out = np.array(z, dtype=float)
    if name not in NODES:
        return out
    x0, y0, x1, y1 = BOUNDS
    mask = (x > x0) & (x < x1) & (y > y0) & (y < y1)
    if not mask.any():
        return out
    x, y = x[mask].astype(float), y[mask].astype(float)
    east, north = x - 430.50175718711137, y + 339.29936253140625
    angle = 0.21051871374836484
    cs, sn = np.cos(angle), np.sin(angle)
    u, v = east * cs + north * sn, north * cs - east * sn
    weight = _weight(u, v, x, y)
    i, a = _station(_U, u)
    j, b = _station(_V, v)
    g = _PAVEMENT
    target = (1 - b) * ((1 - a) * g[j, i] + a * g[j, i + 1]) + b * (
        (1 - a) * g[j + 1, i] + a * g[j + 1, i + 1]
    )
    if name == 'terrain':
        # Leave a small fraction of the old relief so stacked bank vertices
        # with identical plan coordinates retain their vertical ordering.
        target -= 0.105
        weight *= 0.994
    out[mask] += weight * (target - out[mask])
    if name == 'terrain':
        # The two terrain triangulations span different parts of the taper
        # under tree 0581. Give both root triangles the same tangent plane.
        dx, dy = x - 400.1, y + 394.7
        blend = np.clip((5 - np.hypot(dx, dy)) / 2, 0, 1)
        out[mask] += blend * (2.45 - 0.057 * dx + 0.016 * dy - out[mask])
    return out


def apply(base):
    """Grade generator meshes without rebuilding faces, UVs or material slots."""
    for name in NODES:
        vertices = base[name].v
        for start in range(0, len(vertices), 100_000):
            x, y, z = np.asarray(vertices[start : start + 100_000], dtype=float).T
            updated = heights(name, x, y, z)
            for k in np.flatnonzero(updated != z):
                vertices[start + k] = (float(x[k]), float(y[k]), float(updated[k]))
