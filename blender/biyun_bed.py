"""Grass fill under the Biyun concrete approach. Coordinates in model ENU metres."""

# Centre N, west/centre/east bed levels, west/east runs and buried toe levels.
# The middle stations follow way/948683808 roughly 105 mm under its finished top.
_SECTIONS = (
    (-22.60, 2.925, 2.925, 2.925, 1.80, 1.80, 2.95, 2.97),
    (-20.00, 3.215, 3.220, 3.210, 2.20, 2.00, 2.96, 2.96),
    (-16.90, 3.884, 3.855, 3.808, 3.20, 3.00, 2.96, 3.08),
    (-15.10, 4.183, 4.131, 4.074, 3.45, 3.10, 2.98, 3.17),
    (-13.00, 4.291, 4.250, 4.204, 3.50, 3.20, 3.00, 3.25),
    (-11.396, 4.339, 4.297, 4.256, 3.50, 3.20, 3.05, 3.31),
    (-9.791, 4.316, 4.277, 4.236, 3.40, 3.10, 3.11, 3.36),
    (-7.651, 4.230, 4.202, 4.166, 3.20, 2.90, 3.18, 3.43),
    (-1.767, 3.954, 3.959, 3.937, 2.60, 2.20, 3.39, 3.62),
    (0.372, 3.865, 3.881, 3.864, 2.30, 1.85, 3.46, 3.70),
    (1.977, 3.846, 3.864, 3.847, 2.15, 1.80, 3.48, 3.70),
    (8.543, 3.966, 3.969, 3.965, 2.10, 1.80, 3.53, 3.75),
    (15.109, 4.026, 4.035, 4.020, 2.10, 1.80, 3.60, 3.80),
    (17.750, 4.000, 4.012, 3.996, 2.00, 1.80, 3.63, 3.81),
    (20.550, 3.620, 3.690, 3.700, 1.80, 1.80, 3.59, 3.73),
)


def add_bed(terrain, grass):
    """Append the Biyun fill after grading, sharing vertices within the strip."""
    previous = None
    for n, west, centre, east, left, right, low_w, low_e in _SECTIONS:
        # Follow the model's service-road axis and skew of the bridge approach.
        x = 354.6378 + 0.007412 * (n + 11.396)
        offsets = (-2.52 - left, -2.52, 0, 2.52, 2.52 + right)
        levels = (low_w, west, centre, east, low_e)
        row = len(terrain.v)
        terrain.v.extend((x + d, n + d / 12, z) for d, z in zip(offsets, levels))
        if previous is not None:
            for i in range(len(offsets) - 1):
                a, b = previous + i, row + i
                terrain.f.extend(((a, a + 1, b), (a + 1, b + 1, b)))
                terrain.m.extend((grass, grass))
        previous = row
