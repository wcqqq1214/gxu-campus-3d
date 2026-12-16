"""Visible landscape between the library's south entrance and the road.

A 2019 view from the south (station 09007200121903051019354099B)
and the contractor's southwest elevation show parking beside the masonry
cheeks, green terrace rails and a line of young street trees. The locations,
numbers and heights are estimates adapted to the current terrain.
"""

import math
from bisect import bisect_right

from court_garden import hedge, seed
from court_surfaces import Deck, grid
from geometry import Mesh
from library_avenue import street
from library_facades import exterior_evidence, forecourt_section
from library_south_entry import CENTRE


def wing_parking(frame, trim, z, side):
    pad = Mesh()
    left, right = sorted([CENTRE + side * 16.24, CENTRE + side * 21.78])
    south, north = -44.293, -41.78
    grid(
        pad,
        [left, right],
        [south, north],
        lambda x, y: z + 0.022,
        lambda x, y: 'ada89b',
    )
    deck = Deck(pad)
    rng = seed(left, south)
    cycles = []
    for i in range(5):
        x = left + 0.651 + 1.054 * i + rng.uniform(-0.055, 0.066)
        y = south + 1.215 + rng.uniform(-0.109, 0.117)
        angle = math.pi * (0.5 if rng.random() > 0.6 else -0.5) + rng.uniform(
            -0.143, 0.142
        )
        cycles.append(deck.parking(frame, x, y, angle, rng.choice([0, 1, 2, 2, 3, 4])))
    for y in (south + 0.04, north - 0.04):
        deck.stripe(trim, (left + 0.011, y), (right - 0.011, y), 0.055, 'd9d6ca')
    return frame.place(pad), {'GXU_Parking': {'cycles': cycles, 'island': []}}


def verge(plants, z):
    """Follow the planted strip from the mapped terrace to the east walk-in."""
    profile = exterior_evidence()['southForecourt']['pathEdgeXYZ']

    def at(u):
        i = bisect_right(profile, u, key=lambda p: p[0])
        a, b = profile[i - 1 : i + 1]
        t = (u - a[0]) / (b[0] - a[0])
        y, h = (a[k] + t * (b[k] - a[k]) for k in (1, 2))
        left, right = forecourt_section(u, y, h, z)[2:4]
        return tuple((v + w) * 0.5 for v, w in zip(left, right))

    for x1, x2 in [
        (-19.85, -12.68),
        (-12.18, -5.68),
        (-5.20, 6.89),
        (7.53, 13.99),
        (14.52, 20.28),
        (20.74, 23.71),
    ]:
        pts = [at(x1 + (x2 - x1) * i / 12) for i in range(13)]
        hedge(
            plants,
            pts,
            0.39 if x1 > 13 else 0.63,
            0.48 if x1 < 7 else 0.42,
            lime=x1 > 13,
        )


def terrace(scene, frame, ground, z, plants):
    trim = Mesh()
    verge(plants, z)
    for side in (-1, 1):
        pad, places = wing_parking(frame, trim, z, side)
        yield (
            'library-se' if side > 0 else 'library-sw',
            '南阶两侧停放区' + ('东' if side > 0 else '西'),
            pad,
            'roads',
            places,
        )
    yield from street(scene, frame, ground, plants, frame.place(trim))
