"""Rongjiang Road, between Huicui and the Law School.

East of the carriageway the classroom courts run flush to the gutter. Across
the road a square-paved walk follows the lake. Photos 685682492 (March 2019)
give the arrangement. The change of width at the benches is approximate.
"""

import math
from functools import cache

import numpy as np

from court_surfaces import lit_surface, panel, stations
from geometry import Mesh
from rongjiang_clearance import centre


def fade(a, b, x):
    return min(1, max(0, (x - a) / (b - a)))


def edge(road, n, side):
    x = centre(n)
    h = lit_surface(road, x + side * 3.664, n)
    if not math.isfinite(h):
        raise ValueError(('Rongjiang gutter', n, side))
    return h


def apron_height(road, ground, x, n):
    """Shared level for the three entrances and the connecting concrete."""
    dx = max(0, x - centre(n) - 3.71)
    h = edge(road, n, 1)
    # Keep the exposed concrete level with the road. The hotel stands on
    # a higher strip of ground, while the area by No. 2 slopes downhill.
    tilt = -0.008 - 0.019 * fade(-716, -719, n) * fade(-764, -758.6, n)
    road_z = h + 0.019 + dx * tilt
    if n > -675:
        # Join the two existing hotel terraces, passing above the hump on
        # the north return. The wall recedes around the glazed middle bay.
        fraction = min(1, dx / (hotel_wall(n) - centre(n) - 3.71))
        elevation = np.interp(
            n,
            [
                -672.85,
                -672,
                -671,
                -670,
                -667,
                -619,
                -611,
                -608,
                -606.2,
                -605.4,
                -605,
                -604,
                -602.0,
                -601,
            ],
            [
                4.914,
                4.936,
                5.003,
                5.046,
                5.169,
                5.166,
                5.19,
                5.132,
                4.92,
                4.783,
                4.735,
                4.573,
                4.454,
                4.388,
            ],
        )
        crown = fade(-614, -609, n) * fade(-604.7, -606.8, n)
        road_z = h + 0.019 + fraction * (elevation - h - 0.019)
        road_z += 0.111 * crown * math.sin(fraction * math.pi)
    elif -774 < n < -753.5:
        # At No. 2 the forecourt rises back towards the side street.
        toe = 2.435 - 0.0248 * (n + 762)
        road_z += fade(-130.47, -126.88, x) * fade(-755.8, -761.25, n) * (toe - road_z)
    elif n < -804.8:
        # This is the west end of the Law School parking apron. Leave
        # the inset grass pavers and the two beds north of it unaltered.
        drive = 3.022 + 0.03472 * (n + 807)
        road_z += fade(-127.1, -124.18, x) * fade(-803.1, -806.3, n) * (drive - road_z)
    return max(road_z, ground(x, n) + 0.044, lit_surface(road, x, n) + 0.014)


def hotel_wall(n):
    return -126.579 - 0.00916 * (n + 605.7)


def recess(hotel, road, ground, concrete, trim):
    """Continue to the surveyed arc instead of leaving a triangular lawn."""
    curve = sorted(
        (n, x)
        for x, n in hotel['polygons'][0][0]
        if -650.49 < n < -625.65 and -126 < x < -115
    )

    def at(t, n):
        wall = float(np.interp(n, *zip(*curve)))
        start = hotel_wall(n) - 0.047
        x = start + (wall + 0.13 - start) * t
        h = apron_height(road, ground, start, n)
        return x, n, max(h + 0.014 + 0.044 * (x - start), ground(x, n) + 0.058)

    rows = sorted(
        {*stations(-650.49, -625.811, 0.491), *(n for n, _ in curve if n < -625.811)}
    )
    panel(
        concrete, trim, stations(0, 1, 0.1), rows, at, lambda *_: 'beb6a6', depth=1.26
    )


def frontage(road, ground, concrete, trim):
    # Side roads interrupt the slabs. The two short wings of the red
    # house already include their west apron and its narrow garden.
    for lo, hi, wall in [
        (-672.86, -601.06, None),
        (-712.07, -677.82, -128.505),
        (-723.56, -717.025, -129.979),
        (-773.005, -739.162, -126.772),
        (-806.31, -777.966, -126.241),
        (-821.712, -806.31, -124.113),
    ]:

        def at(t, n):
            inner = centre(n) + 3.716
            limit = hotel_wall(n) if wall is None else wall
            x = inner + (limit - inner) * t
            # All but the last turning cross the street at a slight angle.
            y = n + (x - inner) * (0.0099 - 0.0109 * fade(-782, -805, n))
            h = apron_height(road, ground, x, y)
            return x, y, h

        panel(
            concrete,
            trim,
            stations(0, 1, 0.109),
            stations(lo, hi, 0.397 if wall is None else 0.578),
            at,
            lambda *_: 'beb6a6' if lo > -675 else 'c3bcad',
            depth=1.15,
        )


def shore(scene, ground, flags, turf, trim):
    road = scene.objects['roads']

    # The ground here falls nearly a metre to the existing lake. A low
    # grassy bank ties the path to the original trees and retained quay.
    @cache
    def section(n):
        shoulder = fade(-753.78, -763.74, n) * fade(-806.82, -801.16, n)
        near = 3.946 + shoulder * 2.039
        far = 6.787 + shoulder * 1.206
        h = edge(road, n, -1)
        x = centre(n)
        a = h + 0.058 - 0.287 * shoulder
        b = a - 0.035
        # On the bridge approach the existing concrete ends on a diagonal.
        # Match the original end levels without carpeting the bridge deck.
        b += 0.305 * fade(-802.32, -807.62, n) * fade(-816.03, -812.04, n)
        if n < -814:
            a = h + 0.079
            b = max(
                h + 0.104,
                2.993 - 0.079 * max(0, -818.51 - n) - 0.053 * max(0, n + 818.51),
            )
        b = max(b, ground(x - far, n) + 0.059)
        return x, near, far, h, a, b

    def top(t, n):
        x, near, far, h, a, b = section(n)
        d = far - (far - near) * t
        u = x - d
        z = b + (a - b) * t
        # Match the approach apron and the two drainage stones at the
        # bridge abutments. Their crossfalls reverse at the south joint.
        if n > -811:
            seat = h + 0.003 + 0.148 * max(0, d - 4.61)
            weight = fade(-804.19, -807.61, n)
        else:
            seat = h + 0.002 + 0.184 * max(0, d - 5.32)
            weight = fade(-818.46, -815.6, n)
        z = max(z + weight * (seat - z), ground(u, n) + 0.044)
        return u, n, z

    def verge(t, n):
        x, near, _, h, a, _ = section(n)
        u = x - near + (near - 3.934) * t
        return u, n, max(ground(u, n) + 0.034, a - 0.023 + t * (h - a + 0.048))

    def bank(t, n):
        x, _, far, _, _, b = section(n)
        width = 1.99 if n >= -736 else 1.425
        u = x - far - (1 - t) * width
        z = ground(u, n)
        return u, n, z - 0.055 + t * max(0, b + 0.019 - z)

    def grass(i, j, *_):
        return ('758547', '75864a', '738446', '77874b')[(3 * i + j) % 4]

    for lo, hi in [(-826.312, -815.577), (-807.642, -595.643)]:
        rows = stations(lo, hi, 0.587)
        panel(
            flags,
            trim,
            stations(0, 1, 0.18),
            rows,
            top,
            lambda *_: 'a6a6a0',
            depth=1.322,
        )
        if lo > -810:
            panel(turf, turf, [0, 0.49, 1], rows, bank, grass, depth=1.29)
            inset = [n for n in rows if -806.94 < n < -753.59]
            panel(turf, turf, [0, 0.47, 1], inset, verge, grass)
    return section


def courts(scene, ground, hotel):
    road = scene.objects['roads']
    concrete, flags, trim, turf = Mesh(), Mesh(), Mesh(), Mesh()
    frontage(road, ground, concrete, trim)
    recess(hotel, road, ground, concrete, trim)
    section = shore(scene, ground, flags, turf, trim)
    from rongjiang_details import fittings

    flags, concrete, lights, trees, green = fittings(
        road, section, flags, concrete, trim, turf
    )
    yield 'courts', '榕江路沿楼院坪', concrete, 'roads', {}
    yield 'lakeside', '榕江路临湖方砖', flags, 'roads', {'GXU_LampSeats': lights}
    yield (
        'drains',
        '榕江路过街线、树池、雨水篦与木座',
        trim,
        'roads',
        {'GXU_CourtTrees': trees},
    )
    yield 'shore', '榕江路草岸', turf, 'roads', {}
    yield 'bamboo', '榕江路临水竹丛', green, 'vegetation', {}
