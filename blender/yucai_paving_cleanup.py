"""Retire the pedestrian area beneath the dedicated Yucai Plaza paving."""

import numpy as np

# South to north along way/685682491. The neck opens into the forecourt
# where the garden paths meet it. The north limit is the last whole row
# before the separately graded landing and the laboratory stairs.
_WEST = (
    (-1158.841, -386.637),
    (-1055.681, -386.853),
    (-992.730, -386.525),
    (-985.115, -394.619),
    (-971.646, -400.866),
    (-935.077, -401.153),
)
_EAST = (
    (-1158.875, -363.299),
    (-1134.240, -364.571),
    (-1054.891, -365.915),
    (-993.408, -367.423),
    (-984.570, -359.401),
    (-970.944, -353.440),
    (-935.132, -353.317),
)


def keep_faces(xyz, faces):
    """Return the retention mask for roads/path triangles in ENU metres."""
    east, north = xyz[faces, :2].transpose(2, 0, 1)
    # Allow for centimetre-scale position quantization in the roads export.
    inside = (
        (north > -1158.89)
        & (north < -949.6)
        & (east >= np.interp(north, *zip(*_WEST)) - 0.015)
        & (east <= np.interp(north, *zip(*_EAST)) + 0.015)
    )
    return ~inside.all(axis=1)
