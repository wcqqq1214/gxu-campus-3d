"""Fittings traced from the east and west 2019 street views.

Measurements below are fitted to the current per-wing envelope. Marking
and cover locations are indicative, including the partly faded yellow ends.
"""

import math
import random

from court_garden import hedge
from court_surfaces import Deck, panel, stations
from geometry import Mesh


def split_stone(mesh, a, b, low, high, rng):
    """Pitched stone. A shallow rough face is bounded by dressed margins."""
    width = math.dist(a, b)
    if width < 0.072:
        return
    dx, dy = ((q - p) / width for p, q in zip(a, b, strict=True))
    face = rng.choice(('ae9679', 'b49e81', 'ab9374', 'a58d70', 'bea887', 'bda486'))
    weather = rng.uniform(0.92, 1.02) if low > 4.04 else rng.uniform(0.70, 0.90)

    def shade(scale):
        return bytes(round(v * weather * scale) for v in bytes.fromhex(face)).hex()

    def point(t, z, d):
        return a[0] + t * dx + d * dy, a[1] + t * dy - d * dx, z

    edge = []
    center = []
    for t, z, s, h in [
        (0, low, 1, 1),
        (width, low, -1, 1),
        (width, high, -1, -1),
        (0, high, 1, -1),
    ]:
        edge.append(point(t, z, -0.004))
        inset = min(width * 0.17, rng.uniform(0.028, 0.077))
        center.append(
            point(
                t + s * inset,
                z + h * rng.uniform(0.024, 0.058),
                rng.uniform(0.016, 0.033),
            )
        )
    crest = point(
        width * rng.uniform(0.29, 0.71),
        low + (high - low) * rng.uniform(0.37, 0.68),
        rng.uniform(0.035, 0.048),
    )
    for i in range(4):
        j = (i + 1) % 4
        mesh.face(
            [edge[i], edge[j], center[j], center[i]],
            shade((0.852, 0.95, 1.053, 0.94)[i]),
        )
        mesh.face([center[i], center[j], crest], shade(rng.uniform(0.957, 1.037)))


def gallery_stones(roof, frame, trim):
    # Read the masonry faces directly. Their lower edges and coursing
    # break at every small window and at the loading shutter.
    data = roof.data
    stone = {i for i, m in enumerate(data.materials) if m.name == 'libraryCourtStone'}
    rng = random.Random(223)
    for f in data.polygons:
        if f.material_index not in stone or len(f.vertices) != 4:
            continue
        points = [frame.local(*data.vertices[i].co) for i in f.vertices]
        xs, ys, zs = zip(*points)
        if min(ys) < -1.85 or max(ys) > -1.80 or min(zs) < 3.59 or max(zs) > 5.23:
            continue
        if max(ys) - min(ys) > 0.004 or max(zs) - min(zs) < 0.1:
            continue
        a, b = min(points)[:2], max(points)[:2]
        split_stone(trim, a, b, min(zs), max(zs), rng)


def east_landing(deck, trim, metal):
    # In the view looking in from the east the short stair is on the left,
    # running at right angles to the existing library gallery flight.
    x0, x1 = 38.781, 54.387
    y0, y1 = -9.539, -3.638
    toe, pitch = 58.437, 0.27
    height = 5.598
    trim.box((x0 + x1) / 2, (y0 + y1) / 2, 4.406, x1 - x0, y1 - y0, 2.247, '817567')
    trim.box(
        (x0 + x1) / 2,
        (y0 + y1) / 2,
        height - 0.051,
        x1 - x0 + 0.125,
        y1 - y0 + 0.125,
        0.102,
        'c6b495',
    )
    # Staggered courses of rusticated stone, slightly darker at the foot.
    # The stone return is visible on the left of the stair in the
    # head-on view and on the left of the lane looking north. Keep the
    # far end short of the modelled east-facing service doorway.
    wall, south, inner = 60.286, -13.924, 53.695
    for z, height_band, over, tint in [
        (4.406, 2.247, 0, '817567'),
        (height - 0.057, 0.102, 0.054, 'c6b495'),
    ]:
        trim.box(
            (inner + wall) / 2,
            (south + y0) / 2,
            z,
            wall - inner + over * 2,
            y0 - south + over,
            height_band,
            tint,
        )

    rng = random.Random(803)
    for i in range(7):
        z = 3.549 + i * 0.285

        def dress(a, b, edge, side=False, reverse=False):
            pos = a
            while pos < b - 0.01:
                span = 0.35 if i % 2 and pos == a else rng.uniform(0.595, 0.819)
                stop = b if b - pos - span < 0.263 else pos + span
                if side:
                    p, q = (edge, pos + 0.005), (edge, stop - 0.005)
                else:
                    p, q = (stop - 0.005, edge), (pos + 0.005, edge)
                if reverse:
                    p, q = q, p
                split_stone(trim, p, q, z + 0.006, z + 0.279, rng)
                pos = stop

        dress(y0, y1, x1, side=True)
        dress(x0, x1, y1)
        dress(x1, wall, y0)
        dress(south, y0, wall, side=True)
        dress(inner, wall, south, reverse=True)
    for a, b in [
        ((x0, y1 + 0.043), (x1 + 0.045, y1 + 0.043)),
        ((x1 + 0.045, y1 + 0.043), (x1 + 0.045, -7.69)),
        ((x1, y0 + 0.038), (wall + 0.044, y0 + 0.038)),
        ((wall + 0.044, y0 + 0.038), (wall + 0.044, south - 0.038)),
        ((wall + 0.044, south - 0.038), (inner, south - 0.038)),
    ]:
        trim.line((*a, height - 0.065), (*b, height - 0.065), 0.064, 'bca888', 8)
    start, end = -9.495, -7.676
    stair_h = deck.height(toe + 0.043, (start + end) / 2)
    count = 15
    # Fifteen visible nosings and a low stone threshold below them.
    trim.box(
        toe + 0.226,
        (start + end) / 2,
        stair_h - 0.021,
        0.461,
        end - start + 0.033,
        0.101,
        'bfb49f',
    )
    stair_h += 0.0295
    rise = (height - stair_h) / count
    for j in range(count):
        x = toe - (j + 0.5) * pitch
        h = stair_h + (j + 1) * rise
        trim.box(
            x, (start + end) / 2, (h + 3.26) / 2, pitch, end - start, h - 3.26, 'b8b19f'
        )
        trim.box(
            x + 0.008,
            (start + end) / 2,
            h - 0.017,
            pitch + 0.016,
            end - start + 0.017,
            0.034,
            'd4ccb9',
        )
        metal.box(
            x + 0.101,
            (start + end) / 2,
            h + 0.002,
            0.027,
            end - start - 0.053,
            0.005,
            '9d967e',
        )

    # Narrow solid stringer below the tubular rail. Its lower end meets
    # the threshold, leaving the clear width and all tread heights intact.
    def stringer(x, z):
        return [
            (x, end - 0.012, z - 0.384),
            (x, end + 0.081, z - 0.384),
            (x, end + 0.081, z),
            (x, end - 0.012, z),
        ]

    foot = stringer(toe - 0.016, stair_h + rise * 0.81)
    head = stringer(x1, height + 0.061)
    for i in range(4):
        j = (i + 1) % 4
        trim.face([head[i], head[j], foot[j], foot[i]], 'a79681')
    trim.face(foot, '9b8c79')
    y = end - 0.053
    for h in (0.217, 0.437, 0.663, 0.927):
        metal.line(
            (toe - 0.139, y, stair_h + rise + h),
            (x1 + 0.154, y, height + h),
            0.031,
            'b4b8b7',
            8,
        )
    for i in (0, 3, 6, 9, 12, 14):
        x = toe - (i + 0.5) * pitch
        h = stair_h + (i + 1) * rise
        metal.line((x, y, h), (x, y, h + 0.921), 0.037, 'a5aaab', 8)

    def lattice(a, b, bays):
        def point(t, z):
            return (
                a[0] + (b[0] - a[0]) * t / bays,
                a[1] + (b[1] - a[1]) * t / bays,
                height + z,
            )

        for i in range(bays + 1):
            metal.line(point(i, 0), point(i, 0.967), 0.033, '858584', 7)
            if i:
                for offset in (-0.344, -0.25, 0.25, 0.344):
                    t = i - 0.5 + offset
                    metal.line(point(t, 0.108), point(t, 0.958), 0.014, '797e78', 5)
                for r in [0.189, 0.103]:
                    knots = [
                        point(i - 0.5 + x, 0.525 + h * 1.87)
                        for x, h in ((-r, 0), (0, r), (r, 0), (0, -r))
                    ]
                    for p, q in zip(knots, knots[1:] + knots[:1]):
                        metal.line(p, q, 0.015, '787974', 5)
        for lift in [0.11, 0.81, 0.967]:
            metal.line(point(0, lift), point(bays, lift), 0.032, '9a9d98', 7)

    lattice((x1 - 0.061, end), (x1 - 0.061, y1 - 0.066), 2)
    lattice((x0 + 0.13, y1 - 0.066), (x1 - 0.061, y1 - 0.066), 9)
    lattice((x1 - 0.061, y0 - 0.083), (wall - 0.078, y0 - 0.083), 3)
    lattice((wall - 0.078, y0 - 0.083), (wall - 0.078, south + 0.083), 2)
    lattice((wall - 0.078, south + 0.083), (inner + 0.018, south + 0.083), 3)
    # The narrow gutter and red standpipe appear together in east-drive.
    x = wall + 0.206
    y = -12.296
    deck.stripe(trim, (x, south + 0.018), (x, y0 - 0.009), 0.264, '827a68', 0.009)
    deck.stripe(
        trim,
        (x - 0.117, south + 0.018),
        (x - 0.117, y0 - 0.009),
        0.023,
        '594f43',
        0.016,
    )
    z = deck.height(x, y)
    for h, r, size, tint in [
        (0.24, 0.072, 0.48, '594b42'),
        (0.367, 0.118, 0.041, '453733'),
        (0.536, 0.093, 0.312, '9d433d'),
        (0.707, 0.117, 0.048, 'a34b45'),
        (0.745, 0.041, 0.04, '8a453e'),
    ]:
        metal.cylinder(x, y, z + h, r, size, tint, 10)
    for s in (-1, 1):
        metal.line((x, y, z + 0.544), (x, y + s * 0.165, z + 0.58), 0.068, '94443b', 10)
        metal.line(
            (x, y + s * 0.137, z + 0.579),
            (x, y + s * 0.177, z + 0.588),
            0.078,
            'ad5043',
            10,
        )
    # The two yellow car outlines sit between the stairs. No permanent
    # bicycle bay crosses the northern entrance.
    trim.extend(
        deck.patch.cut(
            [(58.115, -4.62), (58.464, -4.419), (58.115, -4.217)],
            lambda *_: 'caa966',
            0.011,
        )
    )
    for x in (54.76, 59.52):
        for a, b in [(-7.34, -6.68), (-5.916, -4.916), (-4.058, -3.354)]:
            deck.stripe(trim, (x, a), (x, b), 0.085, 'd3a44c')
    for y in (-7.309, -5.33, -3.387):
        deck.stripe(trim, (54.723, y), (59.57, y), 0.102, 'd7a751')


def repeat_to_grade(deck, m, x, y, draw):
    # Use the receiver's local slopes even where the west drive falls
    # towards the shutter. The rim and the inner cover share one plane.
    tmp = Mesh()
    draw(tmp)
    z = deck.height(x, y)
    dx = (deck.height(x + 0.24, y) - deck.height(x - 0.24, y)) / 0.48
    dy = (deck.height(x, y + 0.24) - deck.height(x, y - 0.24)) / 0.48
    tmp.v = [(x + a, y + b, z + h + a * dx + b * dy) for a, b, h in tmp.v]
    m.extend(tmp)


def cover(m):
    m.cylinder(0, 0, 0.005, 0.379, 0.033, '65584b', 24)
    m.cylinder(0, 0, 0.022, 0.328, 0.009, '887460', 24)
    for i in range(-3, 4):
        size = math.sqrt(0.309**2 - (i * 0.079) ** 2) * 2
        m.box(i * 0.079, 0, 0.028, 0.014, size, 0.007, '716354', 0)
        m.box(0, i * 0.079, 0.028, size, 0.014, 0.007, '716354', 0)
    for sign in (-1, 1):
        m.box(0.231 * sign, 0, 0.031, 0.033, 0.071, 0.013, '413d36')


def grate(m):
    m.box(0, 0, 0.002, 0.518, 0.52, 0.045, '726854')
    m.box(0, 0, 0.024, 0.463, 0.471, 0.004, '302f2c')
    for i in range(-5, 6):
        m.box(i * 0.043, 0, 0.033, 0.022, 0.476, 0.016, '827971')
    m.box(0, 0, 0.033, 0.463, 0.029, 0.016, '827971')


def fittings(stone, drive, trim, metal):
    for x, y in [(55.629, -5.63), (58.83, -6.31), (55.878, -2.831), (60.26, -7.364)]:
        repeat_to_grade(stone, metal, x, y, cover)
    for x, y in [(65.26, -6.26), (-68.333, -5.991)]:
        repeat_to_grade(drive, metal, x, y, cover)
    for x, y in [
        (67.05, -3.53),
        (66.85, -6.54),
        (66.73, -11.8),
        (64.54, -26.097),
        (-71.19, 6.78),
        (-70.972, 14.213),
    ]:
        repeat_to_grade(drive, metal, x, y, grate)
    repeat_to_grade(stone, metal, 57.31, -3.391, grate)
    for x in [-61.65, -61.01, -60.37]:
        drive.stripe(trim, (x, -5.82), (x, -4.678), 0.619, '908372', 0.013)
    for x in [-61.65, -61.01, -60.37]:
        for y in [-5.661, -4.811]:
            metal.box(x, y, drive.height(x, y) + 0.025, 0.086, 0.035, 0.018, '5c5246')

    # Curved concrete edge up the tree side of the eastern drive.
    line = [
        (65.106, -27.36),
        (65.889, -23.1),
        (67.211, -15.5),
        (67.763, -9.54),
        (67.904, -6.86),
        (68.223, 0),
        (68.016, 16.92),
        (67.842, 21.96),
        (66.95, 35),
        (66.111, 49.623),
    ]
    for a, b in zip(line, line[1:]):
        drive.stripe(trim, a, b, 0.209, '817968', 0.025)
    for y in [-3.792, 1.532, 6.353, 11.691, 16.534, 21.547, 26.319, 31.181, 35.916]:
        drive.stripe(trim, (62.924, y), (68.421, y), 0.017, '887f6b', 0.009)


def planting(frame, level, plants):
    green = Mesh()

    def bed(lo, hi, start, stop):
        panel(
            green,
            green,
            stations(lo, hi, 0.832),
            stations(start, stop, 0.81),
            lambda x, y: (x, y, level(x, y) + 0.048),
            lambda i, j, *_: ('717d44', '74804a', '778348')[(3 * i + j) % 3],
            depth=0.25,
        )

    bed(68.44, 73.3, -8.456, 31.22)
    deck = Deck.on_walk(green)
    roots = [
        frame.tree(x, y, h, 0, deck.height(x, y))
        for x, y, h in [
            (70.49, -5.66, 9.8),
            (71.13, 2.41, 10.63),
            (70.45, 10.92, 12.72),
            (70.96, 18.88, 9.79),
            (69.74, 26.873, 10.09),
        ]
    ]
    for y in (-7.87, 3.09, 13.38, 20.42):
        points = [
            (69.179, y + i * 0.851, deck.height(69.179, y + i * 0.851))
            for i in range(7)
        ]
        hedge(plants, points, 0.817, 0.432, burgundy=True)
    return green, roots
