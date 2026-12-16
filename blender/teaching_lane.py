"""Teaching Four and the north return of Five, along road 686131236.

Read together, the five 2019 street views show the vertical cream fins, rough
courses, screen, round west columns, brick and ochre bands opposite, low beds
and bikes. The road rises roughly 70 cm along the portico in the campus model.
Ease the exposed step ends into that grade. Do not change the road or levels.
"""

import math

from campus_parking import parked_car
from court_garden import hedge, traffic_cone
from court_surfaces import Deck, Frame, lit_surface, skirt, stations
from entrance_paving import Approach
from facade_joinery import condenser
from geometry import Mesh
from teaching_finishes import FIVE


def outside_unit(trim, x, y, z, side=-1):
    """The same bracket, fan cage and slatted grille as the wall templates."""
    m = condenser()
    m.box(0, 0.175, 0.007, 0.842, 0.372, 0.489, 'd6d1bf')
    m.box(0.108, -0.019, 0.012, 0.389, 0.025, 0.386, '56615e')
    for i in range(7):
        m.box(-0.314, -0.022, -0.161 + 0.054 * i, 0.208, 0.024, 0.023, '6e766d')
    # Short service loop dives into the wall behind the bracket.
    tube = [
        (0.416, 0.078, -0.144),
        (0.539, 0.054, -0.225),
        (0.597, 0.136, -0.281),
        (0.602, 0.591, -0.298),
    ]
    for a, b in zip(tube, tube[1:]):
        m.line(a, b, 0.031, 'aaa597', 6)
    m.v = [(x - side * u, y - side * v, z + h) for u, v, h in m.v]
    trim.extend(m)


def pipe(m, x, y, lo, top):
    m.cylinder(x, y, (top + lo) / 2, 0.052, top - lo, 'd9cab3', 8)
    for t in stations(lo + 0.234, top - 0.187, 1.619):
        m.cylinder(x, y, t, 0.066, 0.074, 'b7af9b', 8)
        m.box(x, y, t, 0.086, 0.33, 0.04, 'a39d8b')


def rear_five(trim, ref):
    # Back wall from the end of the gallery to the end of the two-storey wing.
    # Its north-facing normal is opposite that of the entrance facade.
    a, b = ref['polygons'][0][0][-2:]
    if a[0] > b[0]:
        a, b = b, a
    assert abs(a[0] + 284.84) < 0.1 and abs(b[1] + 837.27) < 0.1
    frame = Frame(a[0], a[1], math.atan2(b[1] - a[1], b[0] - a[0]))
    length = math.dist(a, b)
    m = Mesh()
    for lo, hi, floors in ((0, 32.44, 3), (32.44, 36.75, 3), (36.75, length, 2)):
        w = hi - lo
        u = (lo + hi) * 0.5
        m.box(u, 0.037, 0.368, w, 0.12, 0.869, 'c8a378')
        m.box(u, 0.089, 0.787, w, 0.066, 0.066, 'e0bf8d')
        for k in range(1, floors):
            z = 3.3 * k + 0.188
            m.box(u, 0.024, z, w, 0.153, 1.083, 'd9b47f')
            m.box(u, 0.082, z - 0.532, w, 0.069, 0.062, 'af895e')
            m.box(u, 0.092, z + 0.546, w, 0.084, 0.055, 'e7c798')
        if lo != 32.44:
            z = floors * 3.3 + 0.02
            m.box(u, 0.229, z - 0.067, w, 0.537, 0.144, 'f0dcbd')
            m.box(u, 0.493, z + 0.002, w, 0.111, 0.14, '853c2d')
            m.box(u, 0.525, z + 0.091, w, 0.084, 0.062, 'ae573e')
    for x in (0.317, 16.275, 32.649, 37.006, 57.961, 74.584, length - 0.24):
        pipe(m, x, 0.183, 0.038, 9.84 if x < 37 else 6.591)
    # On this elevation the condenser units are concentrated beside
    # the sill and the first-storey spandrel. No units over the gallery.
    for x, z in (
        (2.9, 0.511),
        (4.14, 0.536),
        (10.915, 0.514),
        (17.834, 0.519),
        (20.28, 3.624),
        (29.831, 0.532),
        (32.09, 0.574),
        (40.3, 3.563),
        (41.397, 3.563),
        (49.116, 0.558),
        (58.992, 3.549),
        (60.081, 3.549),
        (65.114, 0.577),
        (66.301, 0.577),
        (79.165, 0.594),
        (84.48, 3.55),
    ):
        outside_unit(m, x, 0.518, z, 1)
    trim.extend(frame.place(m))


def four_details(m, lights, glazing, w):
    # Frame x=0 at the east gable, negative x walks west.
    pitch = w / 25
    for i in range(18):
        u = -(i + 0.5) * pitch
        for k in range(2):
            if i == 12 and k == 0:
                continue
            for j in range(1, 11):
                x = u + pitch * 0.629 * (j / 11 - 0.5)
                m.box(x, -0.119, 1.776 + 3.3 * k, 0.018, 0.028, 1.907, '454745')
            m.box(u, -0.136, 1.38 + 3.3 * k, pitch * 0.613, 0.025, 0.027, '58544a')
        # Staggered courses over the old stone dado. Keep each block
        # individually raised, with fully modelled corner returns.
        for k in range(3):
            if i == 12:
                continue
            pts = (
                [0, 0.256, 0.521, 0.747, 1]
                if k == 1
                else [0, 0.149, 0.405, 0.654, 0.914, 1]
            )
            for j, (s, t) in enumerate(zip(pts, pts[1:])):
                m.box(
                    -pitch * (i + (s + t) / 2),
                    -0.158,
                    0.068 + k * 0.278,
                    pitch * (t - s) - 0.011,
                    0.079 + 0.023 * math.sin(j + 4 * i + k),
                    0.261,
                    ('ba9b7b', 'b2916d', 'c9ab87', 'ceb08e', 'ba9870')[
                        (i + j + 3 * k) % 5
                    ],
                )
    for i in (1, 6, 10, 16):
        pipe(m, -pitch * i - 0.286, -0.231, -0.074, 3.172)
        m.line(
            (-pitch * i - 0.286, -0.231, 3.091),
            (-pitch * i, -0.231, 3.091),
            0.048,
            'd8c7ac',
            8,
        )
    pipe(m, -0.523, -0.21, -0.072, 6.47)
    for i in (3, 7, 9, 13, 15):
        outside_unit(m, -pitch * i, -0.478, 1.232 if i % 3 else 1.299)
    for i in (2, 4, 8, 14, 16):
        outside_unit(m, -pitch * i, -0.594, 0.466)
    # Perforated link: give the existing alternating dark slots a light
    # concrete lattice and recessed jamb shadows.
    start = pitch * 18 + 0.4
    center = -(start + 70) / 2
    m.box(center, -0.203, 1.575, 70 - start, 0.081, 2.797, 'a6987c')
    for j in range(8):
        z = 0.475 + j * 0.33
        for k in range(9 - j % 2):
            x = -(start + 0.35 + (k + j % 2 * 0.5) * 0.62)
            m.box(x, -0.261, z, 0.469, 0.054, 0.179, '424439')
            m.box(x, -0.307, z - 0.089, 0.522, 0.143, 0.049, 'dfd3af')
            for s in (-1, 1):
                m.box(x + s * 0.25, -0.299, z + 0.024, 0.052, 0.125, 0.184, 'd9cca8')
    for j in range(9):
        m.box(center, -0.302, 0.306 + 0.33 * j, 70 - start, 0.157, 0.105, 'ded2b6')
    # West canopy and the four original full-round columns.
    edge = w - 0.35
    for i in range(4):
        x = -70.5 - i * (edge - 71) / 3
        m.cylinder(x, -1.19, 1.754, 0.29, 2.105, 'b18a68', 20)
        for h, r, t, c in (
            (0.759, 0.368, 0.151, '987255'),
            (0.854, 0.347, 0.069, 'cdab80'),
            (2.608, 0.31, 0.059, 'c8a47a'),
            (2.711, 0.352, 0.138, 'b5936e'),
        ):
            m.cylinder(x, -1.19, h, r, t, c, 20)
    for i in range(3):
        x = -70.5 - (i + 0.5) * (edge - 71) / 3
        m.cylinder(x, -0.911, 2.788, 0.184, 0.053, '887963', 14)
        lights.cylinder(x, -0.911, 2.749, 0.149, 0.044, 'ffe7c7', 14)
    for z in (3.22, 3.318):
        m.box(-(70 + edge) / 2, -0.084, z, edge - 70, 0.254, 0.041, 'b68e67')
    # Doors on the old central axis and at the colonnade: kick plates,
    # rails, handles and the original canopy. No inferred department name.
    for x, z, bays in ((-w / 2, 0.08, 1), (-(70 + edge) / 2, 0.683, 2)):
        for k in range(bays):
            u = x + 1.754 * (k - (bays - 1) / 2)
            if bays == 2:
                for s in (-1, 1):
                    p = u + 0.439 * s
                    glazing.face(
                        [
                            (p + a, -0.154, z + h)
                            for a, h in (
                                (-0.413, 0.246),
                                (0.413, 0.246),
                                (0.413, 1.944),
                                (-0.413, 1.944),
                            )
                        ],
                        '476378',
                    )
                m.box(u, -0.107, z + 2.066, 1.755, 0.211, 0.117, '604e39')
            m.box(u, -0.169, z + 0.134, 1.735, 0.12, 0.269, '59554a')
            m.box(u, -0.159, z + 1.967, 1.748, 0.13, 0.092, '534d43')
            for s in (-1, 1):
                for d in (0.049, 0.845):
                    m.box(u + d * s, -0.163, z + 1.014, 0.072, 0.122, 2.027, '654f39')
                m.cylinder(u + s * 0.137, -0.291, z + 0.965, 0.021, 0.574, 'c6b898', 6)
                for t in (0.703, 1.234):
                    m.box(u + s * 0.137, -0.228, z + t, 0.024, 0.154, 0.036, 'afa385')
    x = -w / 2
    m.box(x, -1.254, 2.841, 3.561, 0.117, 0.088, 'd0bc9c')
    for h, dy in ((0.082, 1.438), (-0.052, 1.884)):
        m.box(x, -dy, h, 3.39, 0.089, 0.015, 'd3cbbb')
    m.cylinder(x, -0.877, 2.608, 0.196, 0.074, '8a857b', 14)
    lights.cylinder(x, -0.877, 2.562, 0.16, 0.041, 'ffe4ae', 14)


def west_steps(road, w, steps, trim):
    """A raised threshold. Individual landings disappear into the uphill kerb."""
    # With 2.12 m clear below the cantilever, the existing supports and
    # panels can stay in their original mesh. Allow one level return at west.
    x0 = -(w - 0.35)
    top = 0.683
    depths = (0.026, 1.889, 2.172, 2.455, 2.738)
    shades = ['c6bba9', 'cfc2ae', 'bcae98', 'c2b39d']

    def shelf(x, d):
        end, edge = road.kerb(x)
        t = max(0, (d - depths[1]) / (end - depths[1]))
        return max(0.158, min(top, edge - 0.036) * (1 - t) + (edge + 0.018) * t)

    def station(d, z):
        # A single continuous cut: where the nosing dies into the grade,
        # the upper and lower bands share the same corner.
        a, b = x0, -70
        if shelf(a, d) <= z:
            return a
        for _ in range(20):
            x = (a + b) * 0.5
            if shelf(x, d) > z:
                a = x
            else:
                b = x
        return b

    xs = sorted(
        set(
            stations(x0, -70, 0.464)
            + [station(d, top - k * 0.134) for k in range(1, 5) for d in depths[1:]]
        )
    )
    xs = [x for i, x in enumerate(xs) if not i or x - xs[i - 1] > 0.00045]

    def corner(x, d, k):
        return x, -d, max(top - k * 0.134, shelf(x, d))

    for k in range(4):
        d0, d1 = depths[k : k + 2]
        z = top - k * 0.134
        for j, (a, b) in enumerate(zip(xs, xs[1:])):
            p, q = corner(a, d1, k), corner(b, d1, k)
            t, u = corner(a, d0, k), corner(b, d0, k)
            color = shades[(k * 3 + j) % 4]
            steps.face([p, q, u], color)
            steps.face([p, u, t], color)
            low = corner(a, d1, k + 1)
            high = corner(b, d1, k + 1)
            if q[2] > high[2] + 0.00015:
                steps.face([low, high, q], 'a99a86')
            if p[2] > low[2] + 0.00015:
                steps.face([low, q, p], 'a99a86')
        for x in (x0, -70):
            skirt(steps, [corner(x, d0, k), corner(x, d1, k)], 1.076, 'b09d84')
        for d in (0.037, 0.089):
            west = station(d1 - d, z)
            trim.box(
                (west - 70) / 2, -d1 + d, z + 0.005, -70 - west, 0.018, 0.011, '867d72'
            )

    def toe(x, t):
        d = depths[-1] + (road.kerb(x)[0] - depths[-1]) * t
        return corner(x, d, 4)

    strip(
        steps,
        xs,
        [1, 0.5, 0],
        toe,
        lambda x, t: 'b0a593' if t < 0.12 else 'c0b39f',
        0.874,
    )
    for x in (-87.48, -70.589):
        trim_depth = 2.942
        traffic_cone(trim, *corner(x, trim_depth, 4), amber=True)


def strip(m, xs, ys, point, color, deep):
    prev = None
    for v in ys:
        row = [point(x, v) for x in xs]
        if prev:
            for a, b, c, d in zip(prev, prev[1:], row, row[1:]):
                tint = color((a[0] + b[0]) / 2, v)
                m.face([a, b, d], tint)
                m.face([a, d, c], tint)
        prev = row
    rim = [point(x, ys[0]) for x in xs]
    rim.extend(point(xs[-1], v) for v in ys[1:])
    rim.extend(point(x, ys[-1]) for x in xs[-2::-1])
    rim.extend(point(xs[0], v) for v in ys[-2::-1])
    for a, b in zip(rim, rim[1:]):
        low_a, low_b = (*a[:2], a[2] - deep), (*b[:2], b[2] - deep)
        m.face([a, low_a, low_b], '968b72')
        m.face([a, low_b, b], '968b72')


def roadside(scene, ground, frame, w, trim, plants):
    road = Approach(frame.x, frame.n, frame.angle, scene.objects['roads'], 1.72, 4.67)
    verge = scene.objects['paving-campus-verge-m1-m3']

    def surface(u, t):
        end, h = road.kerb(u)
        if u < -59:
            inner = 0.241 + 0.917 * max(0, (u + 61) / 2)
        elif abs(u + w / 2) < 2.742:
            inner = 1.158 + 0.718 * min(1, 2.742 - abs(u + w / 2))
        else:
            inner = 1.158
        d = inner + (end - inner) * t
        x, n = frame.xy(u, -d)
        z = lit_surface(verge, x, n)
        entry = max(0, min(1, 2.74 - abs(u + w / 2)))
        low = h - 0.027 + entry * (-0.022 - h)
        return u, -d, max(ground(x, n) + 0.048, z + 0.039, low + (h + 0.022 - low) * t)

    m = Mesh()
    xs = stations(-70, -0.38, 0.461)
    xs = sorted(set(xs + [-w / 2 + d for d in (-2.74, -1.9, 1.9, 2.74)]))
    strip(
        m,
        xs,
        [1, 0.936, 0.891, 0.717, 0.531, 0.338, 0.15, 0.054, 0],
        surface,
        lambda u, t: (
            'b2a79a'
            if t <= 0.06 or t == 0.891
            else '948675'
            if t > 0.92
            else ('c0b3a0', 'c9bfb0', 'c8bca8')[round(u * 12 + t * 17) % 3]
        ),
        0.776,
    )
    deck = Deck(m)
    lines = Mesh()
    for j in range(9):
        u = -69.331 + j * 1.089
        deck.stripe(lines, (u, -0.419), (u, -2.676), 0.047, 'e7d594', 0.014)
    for v in (-0.419, -2.676):
        deck.stripe(lines, (-69.352, v), (-60.598, v), 0.05, 'e6d295', 0.014)
    cycles = []
    for i, kind in enumerate([2, 3, 1, 4, None, 3, 0, 2]):
        if kind is None:
            continue
        x = -68.78 + 1.089 * i
        angle = (0.5 if i != 2 else -0.5) * math.pi + 0.093 * math.sin(i * 1.43)
        cycles.append(
            deck.parking(frame, x, -1.557 + 0.111 * math.sin(i * 4), angle, kind)
        )
    for u in (-55.73, -46.852, -40.673, -26.33, -6.291):
        # Drain channel before the outer kerb, with open slots.
        end, _ = road.kerb(u)
        for i in range(10):
            x = u + 0.093 * i
            v = -end + 0.169
            z = deck.height(x, v)
            trim.box(x, v, z + 0.008, 0.063, 0.189, 0.018, '56554b')
    for a, b in (
        (-58.58, -47.21),
        (-41.33, -25.656),
        (-25.264, -12.821),
        (-12.516, -0.81),
    ):
        row = []
        for x in stations(a, b, 0.759):
            p = frame.xy(x, -0.796)
            row.append((x, -0.796, max(ground(*p), lit_surface(verge, *p)) - 0.083))
        hedge(plants, row, 0.679, 0.533, lime=a > -25.3)
    steps = Mesh()
    west_steps(road, w, steps, trim)
    return frame.place(m), frame.place(steps), frame.place(lines), cycles


def back_shoulder(scene, ground, ref):
    a, b = ref['polygons'][0][0][-2:]
    angle = math.atan2(b[1] - a[1], b[0] - a[0])
    frame = Frame(*a, angle)
    road = Approach(*a, angle + math.pi, scene.objects['roads'], 2.6, 8.497)
    verge = scene.objects['paving-campus-verge-m1-m3']
    m, plants, trim, cars = Mesh(), Mesh(), Mesh(), Mesh()

    def side(x, f):
        end, h = road.kerb(-x)
        n = 1.568 + (end - 1.568) * f
        east, north = frame.xy(x, n)
        base = max(0.056, h - 0.323)
        return (
            x,
            n,
            max(
                ground(east, north) + 0.061,
                lit_surface(verge, east, north) + 0.046,
                base + (h + 0.026 - base) * f,
            ),
        )

    strip(
        m,
        stations(0.41, math.dist(a, b) - 0.591, 0.578),
        [0, 0.066, 0.232, 0.416, 0.574, 0.769, 0.903, 0.954, 1],
        side,
        lambda x, t: (
            'a29a87'
            if t in (0.066, 0.954)
            else ('b8ad99', 'bcb29f', 'bfb39f')[round(x * 29) % 3]
        ),
        0.799,
    )
    seats = []
    deck = Deck(m)
    parked_car(cars, seats, deck.height, 11.52, 3.481, 1.584, 'ink')
    seats = [
        [[round(v, 5) for v in (*frame.xy(u, v), h)] for u, v, h in group]
        for group in seats
    ]
    for u in (26.771, 44.18, 71.267):
        v = road.kerb(-u)[0] - 0.334
        for i in range(12):
            x = u + i * 0.062
            trim.box(x, v, deck.height(x, v) + 0.007, 0.028, 0.158, 0.018, '47473e')
    for v0, v1 in (
        (0.624, 12.544),
        (12.877, 35.14),
        (35.493, 53.732),
        (54.12, 71.24),
        (71.615, 86.991),
    ):
        row = []
        for u in stations(v0, v1, 0.712):
            p = frame.xy(u, 1.081)
            row.append((u, 1.081, ground(*p) - 0.042))
        hedge(plants, row, 0.784, 0.653, flowers=v0 == 12.877)
    return (
        frame.place(m),
        frame.place(trim),
        frame.place(plants),
        frame.place(cars),
        seats,
    )


def teaching_lane(scene, b, ground):
    from campus_fitments import read

    fifth = next(item for item in read('buildings') if item['id'] == FIVE)
    a, c = b['polygons'][0][0][5:7]
    frame = Frame(*a, math.atan2(a[1] - c[1], a[0] - c[0]))
    w = math.dist(a, c)
    trim, plants, lights = Mesh(), Mesh(), Mesh()
    glazing = Mesh()
    four_details(trim, lights, glazing, w)
    curb, stairs, marks, cycles = roadside(scene, ground, frame, w, trim, plants)
    trim = frame.place(trim)
    plants = frame.place(plants)
    shoulder, other, beds, cars, seats = back_shoulder(scene, ground, fifth)
    trim.extend(other)
    plants.extend(beds)
    rear_five(trim, fifth)
    yield (
        'four-curb',
        '沿街步道、自行车泊位',
        curb,
        'roads',
        {'GXU_Parking': {'cycles': cycles, 'island': []}},
    )
    yield 'four-steps', '西段柱廊 · 依道路渐收的踏步', stairs, 'roads', {}
    yield 'four-lines', '非机动车泊位线', marks, 'roads', {}
    yield 'five-shoulder', '五教北沿石板路', shoulder, 'roads', {}
    yield (
        'four-trim',
        '四教南面和五教北面 · 柱廊、花格、砌石与窗栏',
        trim,
        'buildings',
        {},
    )
    yield 'four-planting', '南北两条修剪绿篱', plants, 'vegetation', {}
    yield 'four/glass', '西门上槛和双开玻璃门', frame.place(glazing), 'buildings', {}
    yield 'four-lights', '沿街廊灯', frame.place(lights), 'buildings', {}
    yield 'five-cars', '五教北沿停车带', cars, 'roads', {'GXU_CarSeats': seats}
