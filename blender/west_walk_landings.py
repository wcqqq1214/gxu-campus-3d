"""Seat the west dormitory landings on the carriageway edges, in ENU metres."""

import numpy as np

# Native road edges (northing, easting, elevation), in increasing northing.
_NORTH = (
    (-864.34222, 124.83147, 1.45563),
    (-860.68494, 124.83536, 1.48531),
    (-858.85632, 124.83731, 1.52637),
    (-857.02765, 124.83926, 1.61283),
    (-853.37036, 124.84315, 1.73743),
    (-849.71307, 124.84705, 1.74902),
)
_SOUTH = ((-898.61768, 124.65630, 0.41462), (-887.47156, 124.67159, 0.42432))
_LAP = 0.04
_BED = 0.012


def _edge(profile, y):
    north, east, level = zip(*profile)
    h = np.interp(y, north, level) - _BED
    # The long inner chord of 870 crosses a dip at the second road
    # station. Seat that span below the dip, including the join to 871.
    if profile is _NORTH:
        h -= np.interp(y, north[:4], [0.0, 0.019, 0.006, 0.0])
    return np.interp(y, north, east) - _LAP, h


def keep_faces(xyz, faces):
    """Only the fully buried west bay of each southern landing is redundant."""
    x, y = xyz[faces, :2].transpose(2, 0, 1)
    south = (abs(y + 888.634) < 1.12).all(axis=1) | (abs(y + 896.115) < 1.12).all(
        axis=1
    )
    return ~(south & (x > 122.1).all(axis=1) & (x < 123.51).all(axis=1))


def fit(x, y, z):
    """Return new path coordinates from the original path vertices."""
    east, north, level = x.copy(), y.copy(), z.copy()

    # 962220870 runs between the two northern landings. Trim its inner
    # rail too, keeping the outer rail and the approach from the east.
    rail = (abs(x - 124.371) < 0.01) & (y > -862) & (y < -852)
    # Align the inside bend with the change in carriageway slope.
    north[rail] = _NORTH[2][0]

    # 962220872 / 871. The inner half of each stub already lies on 870.
    # Continue the end crossfall out to the free side of the landing.
    for end, side, outer_z in ((-852.210, 1, 2.112), (-861.851, -1, 1.785)):
        # Snap both representations to the same end station despite Draco rounding.
        ends = (rail | (abs(x - 126.371) < 0.01)) & (abs(y - end) < 0.02)
        north[ends] = end
        stub = (x > 122.30) & (x < 125.40) & (abs(y - end) < 1.13) & ~rail
        # A separate northbound walk terminates on the centreline of 872.
        if side == 1:
            stub &= (x > 123.5) | (abs(y - end) > 0.02)
        t = np.clip((x[stub] - 122.35) / 3.01, 0, 1)
        distance = 0.5 * (side * (y[stub] - end) + 1.10)
        # Keep the graded fan just inside the rim clear of the join.
        if side == 1:
            distance = np.interp(distance, [0, 0.07, 0.28, 1.09], [0, 0.22, 0.4, 1.11])
        else:
            # The 871 fan follows the diagonal instead of the rim.
            distance = np.interp(
                distance,
                [0.02, 0.36, 0.42, 0.74, 0.84, 1.08],
                [0, 0.40, 0.53, 0.80, 0.96, 1.11],
            )
        north[stub] = end + side * distance
        start, h = _edge(_NORTH, north[stub])
        east[stub] = start + t * (125.38 - start)
        level[stub] = h + (east[stub] - start) * (outer_z - h) / (126.371 - start)

    east[rail], level[rail] = _edge(_NORTH, north[rail])

    # The northbound walk crosses the same junction at right angles to
    # 872. Retain the 10 cm beyond the north kerb. The carriageway has
    # a narrow diagonal split at the junction, so leave backing beneath
    # that seam and pull the remaining corner up to the kerb.
    walk = (x > 121.2) & (x < 123.47)
    tip = walk & (abs(y + 852.21) < 0.02)
    rim = walk & (abs(y + 849.605) < 0.02)
    north[tip] = -849.70319 - 0.00112 * (x[tip] - 116.028) - _LAP
    backing = tip & (x > 122.3)
    north[backing] = np.maximum(y[backing], -852.34 + (x[backing] - 122.344))
    level[tip] = 1.81753 - 0.00777 * (x[tip] - 116.028) - 0.009
    level[backing] = 1.717
    level[rim] = 1.81753 - 0.00777 * (x[rim] - 116.028) - 0.012

    # 962220875 / 876 sit under the separate upper courts. Keep the
    # lower path (869) and the modelled stair flight at their own grade.
    for end in (-888.634, -896.115):
        stub = (x > 123.47) & (x < 125.24) & (abs(y - end) < 1.12)
        stub &= abs(y - end) > 0.02
        start, h = _edge(_SOUTH, y[stub])
        t = (x[stub] - 123.4875) / (125.227 - 123.4875)
        east[stub] = start + t * (125.23 - start)
        level[stub] = h

    # 1456747460. Project along the skew approach. The independent 6B
    # plaza has a vertical front face, so tuck the toe behind that face.
    six = (x > 11.95) & (x < 14.35) & (y > -644.4) & (y < -640.95)
    road = six & (y > -643)
    toe = six & ~road
    north[road] = -643.53326 - 0.00131 * (x[road] - 11.326) + _LAP
    north[toe] = -644.331 - 0.05
    east[six] += 0.0403 * (north[six] - y[six])
    level[road] = 4.95072 - 0.04546 * (east[road] - 11.326) - _BED
    return east, north, level
