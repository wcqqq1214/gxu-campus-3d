"""Surveyed frames of the west campus Second and Third Teaching Buildings."""

import math

SECOND = 'way/759129522'
THIRD = 'way/759132933'
THIRD_WEST_LEVELS = 6


def east_flights(ring):
    """Centre line, inner and outer stringer ends and single flight width."""
    east, north = ring[4]
    return (north + ring[5][1]) / 2, east + 2.2, east + 6.55, 2.12


def west_flights(ring, z, story):
    """From the low verge to the half landing, then to the gable door."""
    west, south = ring[10]
    north = ring[11][1]
    mid = (north + south) / 2 + 1
    x = west - 1.08
    half = z + story / 2
    # The shipped ground is 0.39 m below the foundation at the toe centre.
    return (
        ((x, north - 0.48, z - 0.39), (x, mid + 0.7, half)),
        ((x, mid - 0.7, half), (x, south + 1.50, z + story)),
    )


def tread_count(rise):
    return max(2, round(abs(rise) / 0.17))


def architectural_frame(building):
    outline = building['polygons'][0][0]
    ring = outline[:-1] if outline[0] == outline[-1] else outline[:]
    second = building['id'] == SECOND
    if building['id'] not in (SECOND, THIRD) or len(ring) != (16 if second else 12):
        raise ValueError('Surveyed footprint topology has changed')

    # The longest edge is the south classroom frontage of both buildings.
    # Walk it westward so returns, galleries and stairs keep their surveyed roles.
    a, b = max(zip(ring, ring[1:] + ring[:1]), key=lambda e: math.dist(*e))
    if a[0] < b[0]:
        ring = ring[::-1]
        a, b = b, a
    frontage = 7 if second else 5
    start = (ring.index(a) - frontage) % len(ring)
    ring = ring[start:] + ring[:start]
    angle = math.atan2(b[1] - a[1], b[0] - a[0]) % math.pi
    if angle > math.pi / 2:
        angle -= math.pi
    c, s = math.cos(angle), math.sin(angle)
    cx, cy = building['center']
    raw = [((x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c) for x, y in ring]

    def aligned(value, axis):
        cluster = [p[axis] for p in raw if abs(p[axis] - value) < 0.10]
        return sum(cluster) / len(cluster)

    return [(aligned(x, 0), aligned(y, 1)) for x, y in raw], angle


def roof_layout(building):
    """Clockwise local wall ring, rotation to EN, and west/east roof division in metres."""
    ring, angle = architectural_frame(building)
    if building['id'] == SECOND:
        return ring, angle, min(x for x, _ in ring)
    # The mapped east extremity includes the exterior switchback, outside the roof.
    for corner in (4, 5):
        x, y = ring[corner]
        ring[corner] = (x - 8.15, y)
    return ring, angle, ring[8][0]
