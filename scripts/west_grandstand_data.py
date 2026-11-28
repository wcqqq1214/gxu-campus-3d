"""Dimensions shared by the west grandstand mesh and its published catalogue."""

NORTH_EXTENSION = 24
SOUTH_EXTENSION = 26
PARAPET_HEIGHT = 11.60
FIXTURE_HEIGHT = 12.09
FLIGHT_REFS = ['westStandWingFlight', 'westStandRearFlight']


def track_contacts(bounds, ground):
    """Where the front corners of the forecourt meet the eastern straight."""
    _, south, _, north = bounds
    return [
        (
            max(
                a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
                for a, b in zip(ground, ground[1:])
                if min(a[1], b[1]) <= y < max(a[1], b[1])
            ),
            y,
        )
        for y in (south - SOUTH_EXTENSION, north + NORTH_EXTENSION)
    ]


def model_bounds(bounds, ground):
    south, north = track_contacts(bounds, ground)
    return [min(bounds[0], south[0], north[0]), south[1], bounds[2], north[1]]
