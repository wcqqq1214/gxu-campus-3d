"""Survey axes and limits of the kerbs beside Huixue Hall's east lawn.

The carriageway and its inlaid markings continue through both junctions
using the original campus road layers. Only the kerbs stop here.
"""

NORTH = -464
SOUTH = -568
SLOPE = -0.020518
CENTER = -139.48865  # at northing -512


def centre(n):
    return CENTER + SLOPE * (n + 512)
