"""Classroom lane between Nanning Hall (Teaching Two) and Yulin.

2019-03-05 street views from both ends of the lane show the concrete,
stone spheres, palms, grilled windows and changes of grade. Cross-sections
interpolate between the existing slab, bicycle apron and surveyed road mesh.
"""

import math

from bicycle_parking import BAYS, DEPTH, STEP, edge
from court_garden import hedge, trough
from court_surfaces import Deck, Frame, lit_surface, skirt, stations, tree_square
from facade_joinery import condenser, grille, sash
from geometry import Mesh
from teaching_lane import outside_unit, pipe
from teaching_two_three import roof_layout

CONCRETE = ('c6bfb3', 'c7c2b5', 'c3beb2', 'c6c1b6', 'c8c2b4')


def stone_ball(m, x, y, z):
    m.cylinder(x, y, z + 0.037, 0.216, 0.095, '9a9a92', 12, 0.193)
    m.cylinder(x, y, z + 0.112, 0.138, 0.064, '817f7a', 10)
    # Two clipped caps sit on a turned plinth.
    for i in range(-2, 3):
        a, b = i * 0.063, (i + 1) * 0.063
        m.cylinder(
            x,
            y,
            z + 0.268 + (a + b) / 2,
            math.sqrt(0.193**2 - a * a),
            0.063,
            'c4c2b7',
            12,
            math.sqrt(0.193**2 - b * b),
        )


def strip(mesh, fascia, columns, tones=None):
    """Walk a cross section downhill. Equal northings form a riser."""
    prev = None
    for j, row in enumerate(columns):
        if prev is not None:
            for i, (a, b, c, d) in enumerate(zip(prev, prev[1:], row[1:], row)):
                if a[1] == b[1]:
                    points = [a, b, c, d]
                    fascia.face(points if a[2] > b[2] else points[::-1], 'a5a39a')
                    continue
                color = (tones or {}).get(i, CONCRETE[(j * 3 + i * 2) % len(CONCRETE)])
                mesh.face([a, b, c], color)
                mesh.face([a, c, d], color)
        prev = row
    # Close only the exposed edges; no turned-under apron fills.
    for row in (columns[0], list(reversed(columns[-1]))):
        for a, b in zip(row, row[1:]):
            if a[1] != b[1]:
                skirt(fascia, [a, b], 0.94)
    for i in (0, -1):
        rim = [row[i] for row in columns]
        skirt(fascia, rim[::-1] if not i else rim, 0.94)


def slotted_drain(trim, x, y, z, angle):
    trim.box(x, y, z + 0.007, 0.547, 0.176, 0.02, '50585a', angle)
    for i in range(-6, 7):
        dx = i * 0.0415
        trim.box(
            x + dx * math.cos(angle),
            y + dx * math.sin(angle),
            z + 0.022,
            0.02,
            0.164,
            0.014,
            '929894',
            angle,
        )


def south(scene, building, ground):
    ring, angle, _ = roof_layout(building)
    base = Frame(*building['center'], angle)
    pad = Mesh()
    trim = Mesh()
    z = building['elevation']
    road = scene.objects['roads']

    def toe(x, k):
        left, y = base.xy(*ring[k])
        # End of the third step, measured in the normal of this facade.
        return y + math.tan(angle) * (x - left) - 1.019 / math.cos(angle)

    def join(v, top):
        # One shallow linear drain outside the footing. The two risers
        # take up the difference to the cycle court and avoid a steep ramp.
        return [
            (v, z - 0.224),
            (v - 0.336, z - 0.241),
            (v - 0.525, z - 0.241),
            (v - 1.22, z - 0.198),
            (v - 1.22, top - 0.172),
            (v - 1.59, top - 0.152),
            (v - 1.59, top - 0.024),
        ]

    _, _, start, n, side, count, _ = next(s for s in BAYS if s[0] == 'north')
    xs = [start + i * STEP for i in range(count + 1)]

    def cross(x):
        v = toe(x, 7)
        back, h = edge(road, x, n, side)
        target = back + DEPTH
        if v - target < 1.91:
            raise ValueError('cycle strip meets steps')
        return [
            (x, y, q)
            for y, q in join(v, h) + [(v - 1.634, h - 0.021), (target + 0.004, h)]
        ]

    strip(pad, trim, [cross(x) for x in xs], {1: '767973', 4: 'b8b5aa', 6: 'a6a89e'})
    # The non-recessed east classrooms have no treads. Continue the foot
    # strip back to the tiled plinth, ending at the gallery return.
    jamb = base.xy(*ring[7])[0] - 15.8 * math.cos(angle)
    strip(
        pad,
        trim,
        [
            [(x, toe(x, 7) + 1.018, z - 0.211), (x, toe(x, 7), z - 0.224)]
            for x in stations(jamb + 0.014, xs[-1], 0.932)
        ],
    )

    # A slightly raised island and a pedestrian crossing at each break.
    # A small terrain crest spans two central window bays. Follow it
    # without lowering the editable terrain or breaking the slot channel.
    def rise(x):
        v = toe(x, 7)
        return max(0, max(ground(x, y) + 0.022 - h for y, h in join(v, 2.78)[:4]))

    walk = []
    for x in stations(base.xy(*ring[8])[0] + 0.027, start, 0.536):
        v = toe(x, 7)
        lift = rise(x)
        walk.append([(x, y, h + lift) for y, h in join(v, 2.78)[:4]])
    strip(pad, trim, walk, {1: '737879'})
    for a, b in ((-90.02, -86.33), (-74.82, -71.24)):
        rows = []
        for x in stations(a, b, 0.662):
            end, h = edge(road, x, -768, 1)
            v = toe(x, 7)
            profile = join(v, h)[3:]
            profile += [(v - 2.23, h - 0.011), (v - 3.18, h - 0.009), (end + 0.004, h)]
            rows.append([(x, y, t) for y, t in profile])
        strip(pad, trim, rows, {1: 'b7b4aa', 3: 'c0bbae'})
    for x in (
        -93.186,
        -88.427,
        -82.747,
        -76.345,
        -70.177,
        -65.696,
        -59.06,
        -53.17,
        -46.07,
    ):
        slotted_drain(
            trim, x, toe(x, 7) - 0.434, z - 0.241 + (rise(x) if x < start else 0), angle
        )

    # The west forecourt meets the road where it turns at the projecting
    # lobby. Use the existing palm's position without filling its planting well.
    court = Mesh()
    west, east = -126.88, -112.19
    columns = []
    for x in sorted({*stations(west, east, 1.62), -115.76, -114.24}):
        end, h = edge(road, x, -775, 1)
        v = toe(x, 11)

        def grade(y, end=end, h=h, v=v):
            return z - 0.223 + (h - z + 0.223) * (y - v) / (end - v)

        ys = (v, -762.954, -764.92, -766.619, -768.24, -769.76, -771.58, end + 0.002)
        columns.append([(x, y, grade(y)) for y in ys])
    strip(court, trim, columns)
    deck = Deck(court)
    for x in (-125.866, -124.108, -122.35, -120.592, -117.384, -113.415):
        y = -768.18 + (x + 120) * 0.014
        stone_ball(trim, x, y, deck.height(x, y))
    seat = tree_square(trim, -115, -769, deck.height(-115, -769) + 0.117, 1.456, 0.34)
    trees = [[-115, -769, 6.94, 2, round(seat, 5)]]
    # Retain the three other tree centres at their newly formed ground level.
    seat = tree_square(trim, -125, -770, deck.height(-125, -770) + 0.119, 1.597, 0.45)
    trees.append([-125, -770, 7.5, 1, round(seat, 5)])
    hedgework = Mesh()
    verge = scene.objects['paving-campus-verge-m1-m3']

    def soil(x, y):
        return max(ground(x, y), lit_surface(verge, x, y))

    for x, y, h in ((-94, -765, 9.4), (-81, -764, 7.8)):
        top = (
            max(soil(x + u, y + v) for u in (-0.68, 0.68) for v in (-0.68, 0.68))
            + 0.095
        )
        seat = tree_square(trim, x, y, top, 1.377, 0.573)
        trees.append([x, y, h, 1, round(seat, 5)])
    for i, (lo, hi) in enumerate(
        (
            (-96.78, -95.19),
            (-92.86, -90.52),
            (-85.82, -82.32),
            (-79.73, -75.443),
            (-70.762, -68.147),
        )
    ):
        row = [(x, -764.63, soil(x, -764.63) - 0.02) for x in stations(lo, hi, 0.61)]
        hedge(hedgework, row, 0.87, 0.727 if i % 2 else 0.69, lime=i % 2 == 0)
    # Narrow return at the end of the lane, stopping short of the lamp.
    trough(
        trim,
        hedgework,
        -96.483,
        -767.465,
        2.751,
        3.063,
        1.355,
        0.386,
        math.pi / 2,
        deep=0.81,
        accent=True,
    )
    yield 'two-hedge', '南侧 · 树下短绿篱', hedgework, 'vegetation', {}
    pad.extend(court)
    yield 'two-walk', '南侧 · 连廊踏步与停车带接路', pad, 'roads', {}
    yield (
        'two-apron',
        '南侧 · 西庭石球、棕榈树池与排水篦',
        trim,
        'roads',
        {'GXU_CourtTrees': trees},
    )


def yulin(b):
    """The north elevation faces the two rows of bikes. Reuse the measured
    upper sash section. Floors four and five already have it instanced."""
    a, b0 = b['polygons'][0][0][:2]
    length = math.dist(a, b0)
    assert abs(length - 52.32) < 0.02
    frame = Frame(*a, math.atan2(b0[1] - a[1], b0[0] - a[0]))
    m = Mesh()
    steel = grille()
    school = sash('school')

    def insert(section, x, h):
        j = len(m.v)
        m.extend(section)
        m.v[j:] = [(x - u, 0.245 - v, h + q) for u, v, q in m.v[j:]]

    pitch = length / 13
    z = b['elevation']
    for i in range(13):
        x = (i + 0.5) * pitch
        for f in (0, 1, 2):
            h = z + 1.848 + f * 3.3
            insert(school, x, h)
            if not f:
                insert(steel, x, h)
    for i in (1, 3, 6, 8, 10, 12):
        x = i * pitch
        outside_unit(m, x, 0.448, z + 2.397 if i in (1, 3, 8, 12) else z + 3.901, 1)
        if i in (3, 8, 12):
            outside_unit(m, x, 0.448, z + 7.33, 1)
        if i in (1, 6, 10):
            pipe(m, x - 0.706, 0.139, z - 0.42, z + 19.842)
    # Ground-storey plinth and the shallow horizontal return seen at the east end.
    m.box(length / 2, 0.083, z + 3.134, length, 0.176, 0.147, '9da29c')
    m.box(length / 2, 0.012, z + 0.223, length, 0.034, 0.612, '8e9291')
    m.box(length / 2, 0.058, z + 0.54, length, 0.128, 0.044, 'a4a59e')
    return frame.place(m)


def gallery(b):
    ring, angle, _ = roof_layout(b)
    frame = Frame(*b['center'], angle)
    m, lights = Mesh(), Mesh()
    z = b['elevation']
    east, y = ring[7]
    west = ring[8][0]
    # Return no farther than the change of wall finish at 15.8 m.
    fan = condenser()
    for f in range(1, int(b['levels'])):
        first = len(m.v)
        m.extend(fan)
        m.v[first:] = [
            (east - 0.68 + x, y - 0.554 + v, z + 0.647 + f * 3.3 + h)
            for x, v, h in m.v[first:]
        ]
    threshold = east - 15.8
    for x, end, v, bays in (
        (west, threshold, y, 12),
        (ring[12][0], ring[11][0], ring[11][1], 4),
        (ring[10][0], ring[9][0], ring[9][1], 6),
    ):
        # The 150 mm risers are in the body mesh. Add dark kerfs and the
        # silvery nosings only at the exposed surfaces, inside the porch returns.
        porch = bays == 6
        margin = (end - x) * 0.048 if porch else 0.018
        for j in range(3):
            h = z + 0.11 - j * 0.15
            m.box(
                (x + end) * 0.5,
                v - 0.347 - j * 0.32,
                h + 0.004,
                end - x - 2 * margin,
                0.059,
                0.012,
                'b1b2a8',
            )
            m.box(
                (x + end) * 0.5,
                v - 0.289 - j * 0.32,
                h + 0.004,
                end - x - 2 * margin,
                0.023,
                0.009,
                '797f7a',
            )
        # Recessed corridor lights and architraves. Keep every door unobstructed.
        ceiling = z + 3.3 - (0.25 if porch else 0.105)
        for i in range(bays):
            u = end - (end - x) * (i + 0.5) / bays
            if i % 2 == 0:
                m.box(u, v + 0.956, ceiling - 0.049, 0.945, 0.245, 0.091, '747d7d')
                lights.box(u, v + 0.956, ceiling - 0.101, 0.863, 0.193, 0.024, 'eee8d7')
            if i in (1, 4) if porch else i % 4 in (0, 3):
                w = 1.86 if porch else 1.12
                for s in (-1, 1):
                    m.box(
                        u + s * (w * 0.5 + 0.027),
                        v + 1.812,
                        z + 1.324,
                        0.079,
                        0.088,
                        2.431,
                        '86786b',
                    )
                m.box(u, v + 1.801, z + 2.541, w + 0.153, 0.117, 0.087, '78746f')
                m.box(u, v + 1.878, z + 0.146, w - 0.009, 0.516, 0.016, '817c71')
        if not porch:
            pipe(m, x + 0.167, v - 0.012, z + 0.129, z + 3.3 * 7 - 0.1)
    return frame.place(m), frame.place(lights)


def second(scene, b, ground):
    from campus_fitments import read

    opposite = next(
        item for item in read('buildings') if item['id'] == 'relation/11970573'
    )
    trim, lights = gallery(b)
    yield 'two-east', '南廊 · 楼梯嵌条、门套与窗下外机', trim, 'buildings', {}
    yield 'two-lights', '南廊 · 廊下条灯', lights, 'buildings', {}
    yield (
        'yulin-lane',
        '南巷对面 · 育林楼下层窗扇与防护栏',
        yulin(opposite),
        'buildings',
        {},
    )

    yield from south(scene, b, ground)
