"""Crossings from the west market ramp across Huixian West Road and its north spur."""

import numpy as np

from shore_geometry import bounds, overlaps
from west22_ground import split

# ENU metres. Local x follows the upper edge of the market ramp.
LIP = (-586.0295, -235.9686)
FRAME = np.array([[1, 0.00885], [-0.00885, 1]]) / np.hypot(1, 0.00885)
LIFT = 0.014


def _stripe(roads, white, deck, left, bottom, right, top):
    for triangle in deck:
        # Interpolate the graded road height at each cut, including facet seams.
        poly, _ = split(triangle, lambda p: p[0] - left)
        poly, _ = split(poly, lambda p: p[1] - bottom)
        poly, _ = split(poly, lambda p: right - p[0])
        poly, _ = split(poly, lambda p: top - p[1])
        if len(poly) < 3:
            continue
        points = np.asarray(poly)
        points[:, :2] = points[:, :2] @ FRAME + LIP
        points[:, 2] += LIFT
        corners = list(map(tuple, points.astype(np.float32)))
        for i in range(1, len(poly) - 1):
            tri = [corners[0], corners[i], corners[i + 1]]
            roads.face(tri, white, [(x / 4, y / 4) for x, y, _ in tri])


def add_market_crossing(roads, colors):
    """Append paint to the two existing surfaces after pavement grading."""
    main, spur = [], []
    decks = {colors['asphalt']: main, colors['road']: spur}
    for face, material in zip(roads.f, roads.m):
        if material not in decks or len(face) != 3:
            continue
        points = [roads.v[k] for k in face]
        if not overlaps(bounds(points), (-591, -236, -584, -225)):
            continue
        # Match the float32 host corners that Blender stores before welding.
        tri = np.asarray(points, dtype=np.float32).astype(float)
        tri[:, :2] = (tri[:, :2] - LIP) @ FRAME.T
        decks[material].append(tri.tolist())

    white = colors['roadWhite']
    for i in range(9):
        y = 0.34 + i * 0.84
        _stripe(roads, white, main, -1.18, y, 1.18, y + 0.40)
    # The eastern bar stops short at the rounded red-brick corner.
    for i in range(5):
        x = -3.64 + i * 0.92
        _stripe(roads, white, spur, x, 8.26, x + 0.40, 9.40 if i == 4 else 10.92)
