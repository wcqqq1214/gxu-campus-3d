"""Agriculture west elevation and roof, in metres from the NW return.

Baidu street stations 09007200121903051145228639B, ...45258429B,
...45278269B and ...45291639B face east at 77 degrees. In order they
show high sills, bars and split ACs, the blind strip and inset five bays,
then the green side door. The north return is 09007200011605171750014178P.
GXU Agriculture anniversary film 04:15 locates the two roof steps and the
dark raised strips. Dimensions and obscured upper openings are estimates.
Retain the existing 13.2/9.9 m split and the calibrated south portal.
"""

import math

from agr_facades import strip
from geometry import Mesh


def panel(m, a, b, lo, hi):
    """Run the south portal's 72 cm square tile map around each reveal."""
    x, y = a
    u, v = b
    s, t = (x, u) if x != u else (y, v)
    m.face(
        [(x, y, lo), (u, v, lo), (u, v, hi), (x, y, hi)],
        'dongWestTile',
        uvs=[(a / 0.72, h / 0.72) for a, h in ((s, lo), (t, lo), (t, hi), (s, hi))],
    )


def base(m, a, b, y):
    # The bottoms of the blocks descend below the uneven terrain.
    m.box((a + b) / 2, y + 0.34, -0.34, b - a, 0.8, 2.48, '766454')
    stone = ['967c62', '9d836b', '927761', 'a3896f', 'a99073', '917d6a']
    for k in range(6):
        x = a
        i = k
        while x < b:
            w = min(b - x, 0.47 if x == a and k % 2 else 0.95)
            if w > 0.07:
                hue = stone[(3 * k + i * i + i // 3) % len(stone)]
                strip(m, x + w / 2, y - 0.085, 0.715 - 0.354 * k, w - 0.026, 0.322, hue)
            x += w
            i += 1
    m.box((a + b) / 2, y - 0.042, 0.887, b - a, 0.199, 0.091, 'b09273')


def light(m, tile, u, y, lo, hi, width, number, barred):
    """Window with inset jambs. The old generic mullion reaches -0.32 m."""
    x0, x1 = u - width / 2, u + width / 2
    z, h = (lo + hi) * 0.5, hi - lo
    back = y + 0.161
    panel(tile, (x0, y), (x0, back), lo, hi)
    panel(tile, (x1, back), (x1, y), lo, hi)
    m.face([(x0, y, hi), (x0, back, hi), (x1, back, hi), (x1, y, hi)], '8c7e71')
    tone = ('405459', '637270', '394d50', '4e6265', '45565a', '415358', '536163')
    strip(m, u, back, z, width, h, 'cccbc2')
    strip(m, u, back - 0.023, z, width - 0.097, h - 0.105, tone[number % len(tone)])
    # An occasional drawn curtain catches the light through the sash.
    if number % 7 in (1, 4):
        strip(
            m,
            u - width * 0.235,
            back - 0.043,
            z - h * 0.105,
            width * 0.42,
            h * 0.70,
            '8b918b',
        )
    strip(m, u, back - 0.067, z, width * 0.035, h, 'dedcd1')
    strip(m, u, back - 0.083, z + h * 0.238, width, 0.052, 'dddcd0')
    m.box(u, y + 0.016, lo - 0.05, width + 0.13, 0.322, 0.11, '8a9393')
    if barred:
        count = 10 if width > 1.6 else 8
        for i in range(1, count):
            if i != count // 2:
                strip(m, u + width * (i / count - 0.5), y + 0.04, z, 0.023, h, 'a1a5a0')
        strip(m, u, y + 0.021, z - h * 0.134, width, 0.035, 'babeb7')


def labs(m, tile, a, b, y, cols, height):
    base(m, a, b, y)
    for level in range(4):
        bottom = 0.90 if not level else 3.30 * level
        top = height if level == 3 else (level + 1) * 3.30
        left = a
        for i, (x, width) in enumerate(cols):
            small = x < 7 or level == 3
            lo = 3.30 * level + (1.69 if small else 1.036)
            hi = 3.30 * level + 2.871
            l, r = x - width / 2, x + width / 2
            panel(tile, (left, y), (l, y), bottom, top)
            panel(tile, (l, y), (r, y), bottom, lo)
            panel(tile, (l, y), (r, y), hi, top)
            light(m, tile, x, y, lo, hi, width, i + level * 5, level < 2)
            left = r
        panel(tile, (left, y), (b, y), bottom, top)
        # Separate the shallow north hoods from the much deeper lab canopy.
        d = 1.07 if a > 30 and level == 1 else (0.5 if level == 3 else 0.364)
        m.box(
            (a + b) / 2,
            y - d / 2 + 0.061,
            top - 0.184,
            b - a + 0.028,
            d + 0.15,
            0.128,
            'bda992',
        )
        strip(
            m, (a + b) / 2, y - d - 0.034, top - 0.139, b - a + 0.034, 0.038, '8c7767'
        )


def air(m, x, y, h):
    # In the older west-side view many units are fixed between the windows.
    m.box(x, y - 0.212, h, 0.750, 0.406, 0.505, 'cecec3')
    m.box(x, y - 0.189, h - 0.276, 0.807, 0.427, 0.054, '786b60')
    m.face(
        [
            (x - 0.103 + 0.206 * math.cos(t), y - 0.433, h + 0.206 * math.sin(t))
            for t in (i * math.tau / 10 for i in range(10))
        ],
        '5c6663',
    )
    for j in (-1, 0, 1):
        strip(m, x - 0.103, y - 0.45, h + j * 0.085, 0.369, 0.023, 'a6aaa1')
    strip(m, x + 0.24, y - 0.431, h + 0.114, 0.145, 0.067, '62878e')


def entrance(m, tile, x, y, datum):
    # Colour and doorway proportions from ...45291639B, not the east door.
    left, right = x - 1.22, x + 1.22
    z = datum + 0.466
    head = z + 2.835
    back = -0.401
    panel(tile, (left, y), (left, back), datum, head)
    panel(tile, (right, back), (right, y), datum, head)
    m.face(
        [(left, y, head), (left, back, head), (right, back, head), (right, y, head)],
        'a4998b',
    )
    strip(m, x, back, (z + head) / 2, 2.44, head - z, '635344')
    for side in (-1, 1):
        strip(m, x + side * 0.44, back - 0.022, z + 1.132, 0.851, 2.26, '24554e')
        strip(m, x + side * 0.44, back - 0.043, z + 1.603, 0.726, 1.053, '345652')
        m.box(x + side * 0.09, back - 0.1, z + 1.009, 0.036, 0.055, 0.27, 'b9b2a0')
    strip(m, x, back - 0.046, z + 2.456, 1.76, 0.249, '34423c')
    m.box(x, y + 0.316, head - 0.029, 0.68, 0.158, 0.081, 'ece0c8')
    for i in range(3):
        # Three risers, with the top landing recessed as far as the door.
        high = z - i * 0.155
        rear = -0.35 if not i else y - 0.32 * i
        front = y - 0.32 * (i + 1)
        m.box(
            x,
            (rear + front) / 2,
            (high + datum - 0.32) / 2,
            2.45,
            rear - front,
            high - datum + 0.32,
            'a69d8b',
        )
        m.box(x, front, high - 0.042, 2.437, 0.077, 0.074, 'cfbfab')
    for u in (left - 0.088, right + 0.088):
        m.box(u, y - 0.49, datum + 0.025, 0.198, 1.047, 0.905, '8b8172')
    # Meet the existing west curb just beyond the bottom step. Surveyed ends
    # of this curb in the same NW frame are (42.284,-3.321) and (50.477,-3.358).
    for i in range(8):
        points = []
        for j in (i, i + 1):
            u = x + (j - 4) * 0.37
            v = -3.321 - 0.00451 * (u - 42.284)
            h = -0.6926 - 0.0398 * (u - 42.284)
            points.extend([(u, v - 0.024, h + 0.038), (u, -2.026, datum + 0.03)])
        a, b, c, d = points
        m.face([a, c, d, b], ('a37868', '986e61', 'a97d6b')[i % 3])

        def drop(p):
            return (*p[:2], p[2] - 0.245)

        m.face([drop(a), drop(c), c, a], '857060')
        if not i:
            m.face([drop(b), drop(a), a, b], '866e5f')
        if i == 7:
            m.face([drop(c), drop(d), d, c], '866e5f')
    lo, hi = 4.24, 6.159
    panel(tile, (left, y), (right, y), head, lo)
    panel(tile, (left, y), (right, y), hi, 9.9)
    for a, b in ((left, x - 1.022), (x + 1.022, right)):
        panel(tile, (a, y), (b, y), lo, hi)
    light(m, tile, x, y, lo, hi, 2.044, 3, True)


def west(m, tile, length, split, high, low, datum):
    # The two leftmost windows sit high over the rusticated stone footing.
    north = [
        (1.84, 1.89),
        (5.39, 1.89),
        (8.75, 1.72),
        (11.81, 1.70),
        (14.92, 1.77),
        (18.06, 1.79),
        (21.24, 1.79),
        (24.29, 1.71),
        (26.61, 1.28),
    ]
    south = [(35.46 + i * 2.423, 1.268) for i in range(5)]
    a, b, c = 27.866, 34.129, 46.71
    labs(m, tile, 0, a, -0.588, north, high)
    labs(m, tile, b, c, -0.551, south, high)
    base(m, a, b, -0.853)
    panel(tile, (a, -0.853), (b, -0.853), 0.9, high)
    panel(tile, (a, -0.588), (a, -0.853), 0.88, high)
    panel(tile, (b, -0.853), (b, -0.551), 0.88, high)
    panel(tile, (0, 0.02), (0, -0.588), 0.88, high)
    # Return over the green side entrance, with a tiled blind end at the turn.
    panel(tile, (c, -0.551), (c, -1.106), datum, low)
    jamb = c + 0.221
    panel(tile, (c, -1.106), (jamb, -1.106), datum, low)
    entrance(m, tile, jamb + 1.22, -1.106, datum)
    end = jamb + 2.44
    base(m, end, length, -1.106)
    panel(tile, (end, -1.106), (length, -1.106), 0.9, low)
    panel(tile, (length, -1.106), (length, 0.092), 0.89, low)
    panel(tile, (c, -0.551), (split, -0.551), low, high)
    panel(tile, (split, -0.551), (split, 0.02), low, high)
    # Close the reveal bands under both original parapets.
    for start, stop, z, reach in ((0, split, high, 0.926), (split, length, low, 1.187)):
        m.box(
            (start + stop) / 2,
            -reach / 2,
            z - 0.082,
            stop - start,
            reach + 0.072,
            0.185,
            'd2c4af',
        )
        strip(
            m,
            (start + stop) / 2,
            -reach - 0.064,
            z - 0.066,
            stop - start,
            0.053,
            '9e9386',
        )
    m.box((c + length) / 2, -0.778, low - 0.237, length - c, 0.96, 0.167, 'cdb9a4')
    # Wall-mounted drain stacks and the smaller vertical feeds in the recess.
    for x, y, r in [
        (0.41, -0.693, 0.078),
        (13.013, -0.701, 0.082),
        (25.541, -0.691, 0.078),
        (33.55, -0.962, 0.089),
        (33.88, -0.953, 0.06),
        (39.333, -0.617, 0.043),
        (41.036, -0.617, 0.043),
        (46.006, -0.651, 0.068),
    ]:
        m.cylinder(x, y, (high - 1.48) / 2, r, high + 0.88, 'dfd7c5', 7)
        for h in (1.018, 4.021, 7.332, 10.592):
            m.cylinder(x, y, h, r + 0.012, 0.086, 'a99c86', 6)
    for x, z in [
        (13.604, 1.783),
        (19.636, 2.09),
        (19.636, 1.44),
        (13.637, 5.178),
        (16.437, 4.948),
        (19.92, 7.49),
        (23.056, 8.18),
        (27.349, 7.188),
    ]:
        air(m, x, -0.588, z)
    air(m, 31.32, -0.853, 1.76)
    for x, z in [
        (36.66, 1.808),
        (41.522, 1.779),
        (43.955, 1.78),
        (34.47, 5.10),
        (36.683, 5.216),
        (36.825, 8.058),
    ]:
        air(m, x, -0.551, z)


def returns(m, length):
    # The four northern escape landings and handrails already exist.
    # Add only the downpipe, underside lights and outer pilaster caps.
    m.cylinder(-0.21, 7.732, 6.409, 0.068, 13.42, 'cebea6', 6)
    for k in range(1, 5):
        h = k * 3.3
        m.box(-0.776, 7.434, h - 0.356, 1.49, 0.205, 0.159, 'c4b29a')
        m.cylinder(-1.083, 7.434, h - 0.46, 0.133, 0.072, 'ebe2c9', 8)
    # South end of the low terrace. Its existing three window axes stay exposed.
    m.box(length + 0.082, 7.931, -0.422, 0.317, 15.841, 2.368, '90775f')
    for i in range(4):
        m.box(length + 0.37, i * 5.271, 4.235, 0.841, 0.332, 11.271, 'd6bda8')
        m.box(length + 0.39, i * 5.271, -0.54, 0.858, 0.414, 2.136, '9c8770')
    for h in (3.172, 6.472, 9.772):
        m.box(length + 0.306, 7.962, h, 0.969, 16.443, 0.16, 'c4ae98')
    for i in (0, 1, 2):
        x = length + 0.36
        y = 2.637 + i * 5.271
        for j in range(1, 9):
            offset = (j / 9 - 0.5) * 2.1
            m.face(
                [
                    (x, y + offset - 0.017, 0.954),
                    (x, y + offset + 0.017, 0.954),
                    (x, y + offset + 0.017, 2.764),
                    (x, y + offset - 0.017, 2.764),
                ],
                'a7a89e',
            )


def rooftop(m, split, high):
    # One elevated narrow walkway over the dark west roof. Keep the actual
    # waterproof surface exposed and maintain the step at the front terrace.
    for x in (1.42, 6.88, 12.62, 18.36, 24.1, 29.84, 35.58, 41.32, 46.51):
        for y in (7.436, 8.706):
            m.box(x, y, high + 0.201, 0.24, 0.254, 0.414, 'b7ab98')
    m.box(23.979, 8.071, high + 0.463, 45.591, 1.74, 0.172, '615e58')
    for y in (7.272, 8.871):
        m.box(23.979, y, high + 0.542, 45.59, 0.099, 0.119, '968e82')
    for i in range(8):
        m.box(4.35 + 5.63 * i, 8.071, high + 0.578, 0.053, 1.477, 0.057, '7d7971')
    # Small access head visible near the north-east edge in the anniversary film.
    x, y = 12.714, 12.627
    m.box(x, y, high + 1.305, 3.092, 4.27, 2.568, 'cbbba5')
    m.box(x, y, high + 2.634, 3.541, 4.69, 0.189, 'a59887')
    m.box(x, y, high + 2.78, 3.29, 4.422, 0.141, '797470')
    m.box(x + 1.565, y - 0.8, high + 1.108, 0.124, 1.126, 2.059, '534f47')
    for i in range(3):
        m.box(
            x - 1.58, y - 0.887 + 0.74 * i, high + 2.054, 0.128, 0.552, 0.465, '746f64'
        )
    for i in range(6):
        m.box(1.55 + i * 1.628, 14.279, high + 0.372, 0.157, 1.077, 0.685, 'a89785')
    m.box(5.616, 14.279, high + 0.768, 8.631, 0.923, 0.173, 'bcae99')
    m.box(5.616, 14.279, high + 0.952, 8.612, 0.935, 0.225, '797873')
    for x, y in ((23.689, 4.16), (24.872, 4.16), (45.23, 4.63), (31.795, 12.632)):
        m.cylinder(x, y, high + 0.474, 0.061, 0.958, 'ccc3b2', 6)
        m.cylinder(x, y, high + 0.964, 0.104, 0.074, '948b79', 6)
    # The older aerial shows a dark rust west roof and a cooler east range.
    # Keep the existing, higher white central eave and the portal axis clear.
    for y0, y1 in ((17.749, 32.196), (32.513, 47.655), (68.6, 84.94), (85.29, 101.6)):
        cy = (y0 + y1) / 2
        tones = (
            ('70544c', '775851', '99847a')
            if cy < 60
            else ('665f59', '69615c', '8e887d')
        )
        for i in range(4):
            u = 42.055 + i * 3.415
            m.box(u, cy, 16.915, 0.345, y1 - y0 - 0.484, 0.965, '887969')
        for i in range(6):
            y = y0 + 0.37 + i * (y1 - y0 - 0.74) / 5
            m.box(46.882, y, 17.384, 11.657, 0.132, 0.192, '63544a')
        for i in range(6):
            u = 41.954 + i * 1.974
            m.box(u, cy, 17.545, 1.872, y1 - y0, 0.203, tones[i % 2])
            m.box(u + 0.879, cy, 17.667, 0.079, y1 - y0, 0.085, tones[2])
    # Frame the step and the pair of existing small dark terrace covers.
    for y in (2.706, 7.751, 12.782):
        m.box(split + 0.163, y, 11.503, 0.387, 0.5, 3.183, 'dbcebb')
        m.box(split + 0.069, y + 1.327, 11.465, 0.168, 1.813, 2.257, '635f57')
    m.box(split + 0.213, 8.103, 13.094, 0.789, 16.147, 0.214, 'd7c5b1')


def agriculture_wing(scene, b, ground):
    ring = b['polygons'][0][0]
    start = ring[15]
    dx, dy = (b0 - a0 for a0, b0 in zip(start, ring[14]))
    length = math.hypot(dx, dy)
    split_wall = next(
        f
        for f in b['form']['facades']
        if f['edge'] == 14 and f['part'] == 'west-four-storeys'
    )
    split = math.dist(start, split_wall['start'])
    high = split_wall['height']
    low = next(
        p['height'] for p in b['form']['parts'] if p['id'] == 'west-front-terrace'
    )
    z = b['elevation']

    def xy(x, y):
        return (
            start[0] + (x * dx - y * dy) / length,
            start[1] + (x * dy + y * dx) / length,
        )

    def place(m):
        m.v = [(*xy(x, y), z + h) for x, y, h in m.v]
        return m

    tile, wall, roof = Mesh(), Mesh(), Mesh()
    datum = max(ground(*xy(x, -2.064)) for x in (46.931, 48.151, 49.371)) - z
    west(wall, tile, length, split, high, low, datum)
    returns(wall, length)
    rooftop(roof, split, high)
    yield 'agriculture-tile', '西翼外墙与内凹窗洞小方砖', place(tile), 'buildings', {}
    yield (
        'agriculture-wing',
        '西侧实验室窗、侧门与两端挑檐',
        place(wall),
        'buildings',
        {},
    )
    yield 'agriculture-roof', '退台柱廊、西翼屋面及隔热层', place(roof), 'buildings', {}
