"""The First Teaching Building on the west campus.

teachingOneWest and teachingOneSouth (March 2019) show a recessed landing,
two shallow risers, the low hedge along the red path, projecting floors, and
a pair of cars at the end of the south gallery. Retain the original glazing.
Opening widths and the exact garden paths in the shade are estimates.
"""

import math

from campus_parking import parked_car
from court_garden import hedge
from court_surfaces import Deck, Frame, landing_walk, lit_surface, stations, tree_square
from entry_hardware import Span
from geometry import Mesh
from teaching_lane import outside_unit, pipe
from third_lane import flagstone, patch

WEST = Frame(-283.37, -938.20, -math.pi / 2)
GARDEN = 'paving-campus-verge-m1-m3'
WALL = 1.42
PLINTH = '8b897d'


def gable(z, rise):
    m, lights = Mesh(), Mesh()
    wall = Span(m, (-7.58, WALL), (2.526, WALL))
    # The west cutaway contains a stair opening, then one window. The short
    # return to its right is faced in pale rectangular blocks at the foot.
    for lo, hi, back in [(-7.57, -0.68, WALL), (0.68, 2.51, WALL), (2.54, 7.71, 0)]:
        m.box((lo + hi) / 2, back - 0.034, z + 0.216, hi - lo, 0.051, 0.785, 'a6a498')
        for i in range(4):
            m.box(
                (lo + hi) / 2,
                back - 0.064,
                z + 0.602 - i * 0.2,
                hi - lo,
                0.013,
                0.012,
                '706d60',
            )
            x = lo + 0.25 + 0.32 * (i % 2)
            while x < hi - 0.021:
                m.box(
                    x, back - 0.064, z + 0.502 - i * 0.2, 0.012, 0.014, 0.194, '787466'
                )
                x += 0.64
    for j in range(5):
        f = z + j * rise
        for s in (-1, 1):
            m.box(0.687 * s, 1.372, f + 1.225, 0.079, 0.147, 2.251, 'cdc9bc')
            m.box(0.635 * s, 1.335, f + 1.225, 0.043, 0.074, 2.198, '695a49')
        m.box(0, 1.349, f + 2.349, 1.427, 0.171, 0.078, 'ded8c6')
        sill = f + (0.2 if j in (1, 2) else 0.14 if not j else 0.09)
        m.box(0, 1.295, sill + 0.012, 1.333, 0.262, 0.036, '807361')
        for u in (-0.634, 0.634):
            m.box(u, 3.31, sill + 0.071, 0.052, 3.753, 0.147, '7a7466')
            m.box(u, 3.846, f + 1.241, 0.071, 0.132, 2.197, '6e624f')
        for v in (1.859, 2.613, 3.367, 4.121, 4.875):
            m.box(0, v, sill + 0.006, 1.246, 0.015, 0.013, '746c5a')
        m.box(0, 3.285, f + 2.303, 0.324, 0.522, 0.081, '887f6c')
        lights.box(0, 3.285, f + 2.252, 0.247, 0.445, 0.022, 'fae7bf')
        m.box(-5.053, 1.345, f + 0.865, 2.204, 0.244, 0.084, 'c6bda9')
        wall.bottom_rail(
            -5.053 - wall.x, 0.172, f + 0.89, 2.06, divisions=16, high=1.55
        )
        if j == 0:
            for x in (-6.82, -5.077, -3.362, -1.788, -0.806, 0.778, 1.96):
                m.box(x, 0.579, z + 0.142, 0.02, 1.399, 0.013, '736c63')
            for v in (-0.113, 0.576):
                m.box(-2.537, v, z + 0.145, 10.039, 0.025, 0.012, '736c63')
        if j in (1, 2):
            outside_unit(m, 1.829, 1.012, f + 2.039)
        # The first two balcony edges project further out than the top pair.
        ceiling = f + rise - (0.09 if j < 4 else 0.127)
        for u in (-5.012, -0.271):
            v = -0.094 if j < 2 else 0.573
            m.box(u, v, ceiling - 0.035, 0.47, 0.179, 0.084, '867f70')
            lights.box(u, v, ceiling - 0.085, 0.394, 0.145, 0.025, 'f7edd6')
    m.box(-2.53, 0.591, z + rise * 5 - 0.068, 10.123, 1.754, 0.136, 'e1d9c6')
    pipe(m, 2.34, 1.273, z - 0.087, z + rise * 5 - 0.089)
    # Brass building number on the solid end wall.
    m.box(4.07, -0.044, z + 2.671, 0.518, 0.105, 0.54, '58462e')
    m.box(4.07, -0.107, z + 2.671, 0.481, 0.032, 0.505, 'ae9155')
    m.box(4.091, -0.141, z + 2.669, 0.06, 0.044, 0.322, '463b2a')
    m.line((3.989, -0.139, z + 2.746), (4.091, -0.139, z + 2.815), 0.029, '463b2a', 6)
    # The road sits above the foot of the steps. Keep the western path's
    # transverse fall and let the landing extend back to the recess.
    m.box(-2.53, 0.658, z - 0.192, 10.093, 1.609, 0.66, PLINTH)
    for j, (v, d, top) in enumerate([(-0.279, 0.284, 0.14), (-0.609, 0.382, 0.037)]):
        m.box(0, v, z + top - 0.224, 2.74 + 0.31 * j, d, 0.448, 'aca493')
        m.box(
            0,
            v - d * 0.5 + 0.019,
            z + top - 0.007,
            2.74 + 0.31 * j,
            0.071,
            0.031,
            'cec5b3',
        )
    return WEST.place(m), WEST.place(lights)


def west_walk(scene, z, ground, paving, leaves):
    paving.extend(
        landing_walk(
            scene,
            ground,
            WEST,
            'roads',
            start=0.794,
            near=3,
            far=5.73,
            width=3.352,
            end_width=4.257,
            top=z - 0.061,
            skew=-0.147,
            shoulders=(GARDEN,),
            tint=('c3b9a6', 'c5baa6', 'bfb4a0'),
        )
    )
    for lo, hi in [(-945.8, -940.78), (-935.687, -931.166)]:
        row = []
        for y in stations(lo, hi, 0.624):
            x = -286.784
            h = max(ground(x, y), lit_surface(scene.objects[GARDEN], x, y))
            row.append((x, y, h - 0.037))
        hedge(leaves, row, 1.574, 0.488)


def gallery(ring, z, rise):
    a, b = ring[10], ring[9]
    span = math.dist(a, b)
    frame = Frame(*a, math.atan2(b[1] - a[1], b[0] - a[0]))
    m, glass, lights = Mesh(), Mesh(), Mesh()
    pitch = span / 11
    wall = Span(m, (0, WALL), (span, WALL))
    # Exposed soffits seen below the long pink bands. The top floor also
    # needs a soffit; the original roof is a single plane facing upwards.
    m.box(span / 2, 0.425, z + 5 * rise - 0.095, span, 2.05, 0.19, 'dbd7c9')
    m.box(span / 2, -0.589, z + 5 * rise - 0.072, span, 0.123, 0.176, 'efe5d4')
    for j in range(5):
        f = z + j * rise
        if j:
            m.box(span / 2, -0.068, f + 0.093, span, 0.077, 0.098, 'e1dac9')
            m.box(span / 2, -0.083, f + 0.857, span, 0.047, 0.036, 'a47667')
        for i in range(11):
            x = pitch * (i + 0.5)
            if j <= 1:
                wall.bottom_rail(
                    x - span / 2, 0.188, f + 0.898, 2.07, divisions=13, high=1.531
                )
            if (i * 9 + j * 5) % 8 == 2:
                wall.hinged(
                    glass,
                    x - span / 2 - 0.738,
                    0.112,
                    f + 2.411,
                    0.476,
                    0.476,
                    0.05 if j < 2 else 0.219,
                )
            if i not in (1, 3, 5, 6, 8, 10):
                continue
            x = pitch * i
            # Door recesses occupy the solid piers between window bays.
            bottom = f + (0.127 if not j else 0.095)
            m.box(x, 1.368, bottom + 1.111, 1.116, 0.139, 2.244, '6a5a4a')
            m.box(
                x,
                1.288,
                bottom + 0.965,
                0.959,
                0.042,
                1.931,
                '513e31' if (i + j) % 4 else '403731',
            )
            m.box(x, 1.283, bottom + 2.048, 0.943, 0.052, 0.192, '465458')
            m.box(x + 0.384, 1.24, bottom + 0.887, 0.081, 0.065, 0.155, 'c0b595')
            m.box(x - 0.738, 1.364, bottom + 1.687, 0.251, 0.124, 0.114, '888677')
            h = f + rise - (0.19 if j == 4 else 0.09)
            m.box(x, 0.67, h - 0.034, 0.655, 0.151, 0.079, '918e85')
            lights.box(x, 0.67, h - 0.083, 0.583, 0.117, 0.024, 'fff0ce')
    # Downpipes and brackets stop outside the guard-rail line.
    for x in (0.203, span - 0.201):
        pipe(m, x, -0.192, z - 0.015, z + rise * 5 - 0.096)
    # The SE approach shows units on the end wall beyond the gallery.
    for j in (1, 2, 3):
        outside_unit(m, span + 0.994, -3.843, z + j * rise + 1.671)
    return frame.place(m), frame.place(glass), frame.place(lights)


def south_walk(scene, z, ground, paving, trim, leaves):
    front = -940.842

    def top(x, y):
        return z + 0.124 - (-936.602 - y) * 0.011

    patch(
        paving,
        trim,
        stations(-261.314, -210.637, 1.14),
        stations(front, -936.602, 0.627),
        top,
    )
    deck = Deck(paving)
    for y in (front + 0.096, -938.151, -937.983):
        deck.stripe(trim, (-261.22, y), (-210.73, y), 0.034, 'a59786')
    for x in stations(-261.173, -210.806, 4.602):
        deck.stripe(trim, (x, front + 0.141), (x, -936.752), 0.024, 'ada18d')
    # The breaks in the hedge face door openings. Keep the existing line
    # of trees, grates, street lights and bedding along the carriageway.
    for x in (-256.622, -238.364):
        paving.extend(
            landing_walk(
                scene,
                ground,
                Frame(x, front, 0),
                'roads',
                start=0,
                near=14,
                far=17.92,
                width=2.626,
                end_width=3.059,
                top=top(x, front),
                shoulders=(GARDEN,),
            )
        )
    for lo, hi in [(-253.86, -240.572), (-236.128, -218.065)]:
        y = front - 0.759
        hedge(
            leaves,
            [(x, y, ground(x, y) - 0.026) for x in stations(lo, hi, 0.792)],
            1.016,
            0.426,
        )
    # Bay on the east end. The passage between it and the building is
    # narrower than the bay itself. Keep a gap for walkers behind the cars.
    x0, x1 = -217.486, -212.313
    bay = -948.821
    walk = landing_walk(
        scene,
        ground,
        Frame((x0 + x1) / 2, bay, 0),
        'roads',
        start=0,
        near=6.38,
        far=9.783,
        width=x1 - x0,
        top=z + 0.005,
        shoulders=(GARDEN,),
        tint=('c6b9a3', 'c8bca8', 'c6bba6'),
    )

    def spur(x, y):
        return top(x, front) + (z + 0.005 - top(x, front)) * (y - front) / (bay - front)

    patch(
        paving,
        trim,
        stations(-216.537, -214.073, 0.568),
        stations(bay, front, 0.614),
        spur,
        flagstone,
    )
    deck = Deck.on_walk(walk)
    cars, wheels = Mesh(), []
    for x, y, angle, body in [
        (-216.23, -953.489, 0.042, 'ink'),
        (-213.627, -953.221, -0.056, 'silver'),
    ]:
        parked_car(cars, wheels, deck.height, x, y, angle, body)
        for s in (-1, 1):
            u = x + s * 0.691
            trim.box(
                u,
                -951.837,
                deck.height(u, -951.837) + 0.061,
                0.505,
                0.146,
                0.136,
                '928878',
            )
    for x in (x0 + 0.107, x1 - 0.112):
        deck.stripe(trim, (x, bay - 0.08), (x, -956.628), 0.038, '968c79')
    for y in (-950.366, -953.608, -955.763):
        deck.stripe(trim, (x0 + 0.138, y), (x1 - 0.167, y), 0.025, 'a69886')
    paving.extend(walk)
    return cars, {'GXU_CarSeats': wheels}


def returns(ring, z, rise, m, glass):
    """Repeat the existing bay pitch around the ends and the lawn elevation."""
    for edge, count in [
        (1, 15),
        (3, 3),
        (4, 2),
        (5, 3),
        (7, 2),
        (11, 2),
        (13, 3),
        (15, 3),
    ]:
        wall = Span(m, ring[edge + 1], ring[edge])
        pitch = wall.width / count
        for j in range(5):
            f = z + j * rise
            for i in range(count):
                x = pitch * (i + 0.5) - wall.width / 2
                wall.box(x, 0.116, f + 0.864, 2.212, 0.267, 0.082, 'c7c3b5')
                if j < (1 if edge == 1 else 2):
                    wall.bottom_rail(x, 0.191, f + 0.899, 2.09, divisions=13, high=1.53)
                if (i * 17 + j * 7 + edge) % 11 == 1:
                    wall.hinged(
                        glass,
                        x + 0.739,
                        0.115,
                        f + 2.413,
                        0.469,
                        0.458,
                        0.047 if j < 2 else 0.198,
                    )
        for x in (
            (-pitch * 6, -pitch * 2, pitch * 2, pitch * 6)
            if edge == 1
            else (-wall.width / 2 + 0.292,)
        ):
            m.line(
                wall.xyz(x, 0.122, z - 0.27),
                wall.xyz(x, 0.122, z + 5 * rise + 0.061),
                0.059,
                'babaaa',
                8,
            )
            for j in range(10):
                wall.box(
                    x, 0.102, z + 0.251 + rise * j / 2, 0.144, 0.218, 0.066, '959587'
                )


def service_corner(scene, z, ground, paving, trim, leaves):
    # Looking back from the energy centre, a sunken tree well and green
    # bins sit on a buff concrete surface. Omit the temporary cable reels.
    x0, x1 = -201.145, -191.584
    y = -946.754
    walk = landing_walk(
        scene,
        ground,
        Frame((x0 + x1) / 2, y, 0),
        'roads',
        start=0,
        near=8.47,
        far=11.2,
        width=x1 - x0,
        top=z - 0.017,
        shoulders=(GARDEN,),
        tint=('c5b499', 'c4b59c', 'bfaf98'),
    )
    deck = Deck.on_walk(walk)
    x, n = -197, -952
    seat = tree_square(trim, x, n, deck.height(x, n) + 0.147, 1.91, 0.48)
    for x in (-200.41, -198.534, -195.441, -192.316):
        deck.stripe(trim, (x, y - 0.24), (x, -956.344), 0.021, 'a89981')
    for n in (-948.65, -950.536, -953.401, -955.267):
        deck.stripe(trim, (x0 + 0.139, n), (x1 - 0.122, n), 0.024, '9d907c')
    for j in range(3):
        x, n = -199.907 + 0.789 * j, -947.276
        h = deck.height(x, n)
        body = ('315747', '36664e', '3e6952')[j]
        trim.box(x, n, h + 0.506, 0.566, 0.618, 0.876, body)
        trim.box(x, n, h + 0.954, 0.631, 0.693, 0.092, '4f705a')
        trim.box(x, n - 0.035, h + 1.006, 0.482, 0.477, 0.026, '51755a')
        trim.box(x, n - 0.32, h + 0.686, 0.217, 0.017, 0.106, 'b9c8b0')
        trim.box(x, n - 0.267, h + 0.052, 0.563, 0.063, 0.124, body)
        for side in (-1, 1):
            trim.line(
                (x + side * 0.274, n + 0.216, h + 0.085),
                (x + side * 0.332, n + 0.216, h + 0.085),
                0.09,
                '373937',
                9,
            )
    # Low stone planter on the lane edge. It remains separate from the
    # existing red flowering bed beside the eastern road.
    u, v = -194.012, -955.353
    h = deck.height(u, v)
    trim.box(u, v, h + 0.102, 3.169, 0.794, 0.37, '8e8879')
    trim.box(u, v, h + 0.291, 3.24, 0.864, 0.062, 'c4bbaa')
    hedge(
        leaves,
        [(a, v, h + 0.304) for a in stations(u - 1.339, u + 1.339, 0.64)],
        0.73,
        0.49,
        lime=True,
    )
    paving.extend(walk)
    return [[-197, -952, 9.9, 0, round(seat, 5)]]


def first(scene, b, ground):
    z = b['elevation']
    ring = b['polygons'][0][0]
    if (
        b['levels'] != 5
        or math.dist(ring[14], (-283.374, -945.93)) > 0.05
        or math.dist(ring[9], (-210.64, -938.038)) > 0.05
    ):
        raise ValueError('Review Teaching 1 against the west and SE street views')
    rise = b['height'] / 5
    m, lights = gable(z, rise)
    fascia, glass, soffit = gallery(ring, z, rise)
    lights.extend(soffit)
    returns(ring, z, rise, fascia, glass)
    paving, trim, leaves = Mesh(), Mesh(), Mesh()
    cars, guide = south_walk(scene, z, ground, paving, trim, leaves)
    west_walk(scene, z, ground, paving, leaves)
    roots = service_corner(scene, z, ground, paving, trim, leaves)
    yield 'one-entry', '西门 · 门边石脚、两级踏步和窗栅', m, 'buildings', {}
    yield 'one-gallery', '南廊 · 门、出檐与栏板收边', fascia, 'buildings', {}
    yield 'one/glass', '教室 · 上悬气窗', glass, 'buildings', {}
    yield 'one-lights', '西门与南廊 · 廊灯', lights, 'buildings', {}
    yield 'one-walk', '西门与南廊 · 人行道、廊下与停车地', paving, 'roads', {}
    yield 'one-cars', '东南侧 · 树下停放车辆', cars, 'roads', guide
    yield (
        'one-curb',
        '东南侧 · 道牙、树池及花槽',
        trim,
        'roads',
        {'GXU_CourtTrees': roots},
    )
    yield 'one-hedge', '西门与南廊 · 低绿篱', leaves, 'vegetation', {}
