"""Access roads at the west and north ends of graduate residence 1."""

import numpy as np

# Retain the two approaches of way/759187867 up to the transverse mesh
# edges before the two wings. The bend between the wings has no outlet.
APPROACHES = (
    (
        (539.543, -208.730),
        (541.415, -208.164),
        (542.632, -204.781),
        (548.761, -208.868),
        (548.153, -210.560),
        (547.217, -210.843),
        (546.333, -213.258),
    ),
    (
        (608.486, -156.824),
        (613.481, -156.608),
        (613.970, -167.893),
        (610.223, -168.055),
        (608.951, -167.576),
    ),
)


def approaches():
    vertices = [v for poly in APPROACHES for v in poly]
    west = [0, 5, 1, 0, 6, 5, 1, 5, 4, 1, 4, 2, 2, 4, 3]
    north = [7, 10, 8, 8, 10, 9, 7, 11, 10]
    return vertices, west + north


def seat(x, y, z):
    # The west landing follows a plane fitted just above the terrain. The
    # north edge crosses a slope break and needs a separate western station.
    west = (x > 541.7) & (x < 549) & (y > -214) & (y < -205)
    north = (x > 608.8) & (x < 614.1) & (y > -168.2) & (y < -167.4)
    out = z.copy()
    out[west] = np.minimum(
        z[west], 4.019 + 0.013 * (x[west] - 546.33) + 0.009 * (y[west] + 213.26)
    )
    out[north] = np.minimum(
        z[north], np.interp(x[north], [608.95, 610.22, 611.47], [5.76, 5.83, 5.84])
    )
    return out
