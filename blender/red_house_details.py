"""West end and tiled hips of the two-storey building between Teaching 2 and 3.

The measured office facade supplies the west door, short cheeks, three steps
and raised bargeboard. Extend these existing silhouettes back to the hipped
roof and the road. Tile spacing, service fittings and planting are estimates.
"""

import math

from court_garden import planter, seed
from entry_hardware import Span
from geometry import Mesh
from teaching_lane import outside_unit, pipe

LOW_HOUSE = 'way/759132932'
BRICK = ('894333', '8e4936', '904739', '9a5140', '9f513a', '8c4233', '974b36', '965041')


def lerp(a, b, k):
    return tuple(u + (v - u) * k for u, v in zip(a, b, strict=True))


def shift(p, h):
    return (*p[:2], p[2] + h)


def fascia(m, a, b, h, tone):
    m.face([shift(a, -h), shift(b, -h), b, a], tone)


def hip(m, a, b, c, d, number):
    """Draw each tile course between the same two sloped corner ridges."""
    rng = seed(*a[:2])
    step = 0.286
    for j in range(number):
        lo = j / number
        hi = (j + 1) / number
        e, f = lerp(a, c, lo), lerp(b, d, lo)
        g, h = lerp(a, c, hi), lerp(b, d, hi)
        count = max(1, round(math.dist(e, f) / step))
        for i in range(count):
            x, y = lerp(e, f, i / count), lerp(e, f, (i + 1) / count)
            u, v = lerp(g, h, i / count), lerp(g, h, (i + 1) / count)
            # The leading lip tucks the top of the preceding course under
            # the next one. Keep the sides stitched along the sloping hips.
            x, y = shift(x, 0.018), shift(y, 0.018)
            m.face(
                [x, y, v, u] if c != d or j < number - 1 else [x, y, c],
                rng.choice(BRICK),
            )
        fascia(m, shift(e, 0.018), shift(f, 0.018), 0.018, '743e33')
    # A dark drip edge, weatherboard and pale splayed soffit. The existing
    # west bargeboard is retained and still forms the end of the canopy.
    fascia(m, a, b, 0.138, '633e34')
    fascia(m, shift(a, -0.138), shift(b, -0.138), 0.069, '95715a')
    m.line(shift(a, -0.178), shift(b, -0.178), 0.034, 'd5bb95', 6)
    m.line(shift(a, 0.057), shift(c, 0.057), 0.107, '844131', 8)
    for t in range(number):
        x = shift(lerp(a, c, t / number), 0.059)
        y = shift(lerp(a, c, (t + 0.11) / number), 0.059)
        m.line(x, y, 0.116, 'ab6044', 8)


def roof(m, b):
    spec = b['form']['roof']
    assert spec['type'] == 'hipped'
    z = b['elevation'] + b['height']
    vertices = spec['geometry']['vertices']
    ne, nw, west, east, _, sw, _, _, se = vertices[:9]
    w, e = shift(west, z + 0.095), shift(east, z + 0.095)
    corners = [
        (x + dx, y + dy, z + 1.052)
        for (x, y, _), dx, dy in [
            (ne, 0.704, 0.652),
            (nw, -0.737, 0.652),
            (sw, -0.737, -0.652),
            (se, 0.704, -0.652),
        ]
    ]
    # The four planes rise from the surveyed top of the cornice to the
    # same ridge and have continuous soffits, including behind the gable.
    for i, (c, d) in enumerate(((e, w), (w, w), (w, e), (e, e))):
        a, b1 = corners[i], corners[(i + 1) % 4]
        hip(m, a, b1, c, d, 17)

        def foot(n):
            x, y, _ = (ne, nw, sw, se)[n % 4]
            dx = 0.104 if n % 4 in (0, 3) else -0.298
            dy = 0.174 if n % 4 in (0, 1) else -0.174
            return x + dx, y + dy, z + 0.019

        f, g = foot(i), foot(i + 1)
        m.face([shift(a, -0.207), f, g, shift(b1, -0.207)], 'dec49b')
        fascia(m, f, g, 0.178, 'bd9e7f')
        fascia(m, shift(f, -0.178), shift(g, -0.178), 0.089, 'd2b496')
    m.line(shift(w, 0.087), shift(e, 0.087), 0.142, '844939', 9)
    # Cover the open ends where three half-round ridge tiles meet.
    for x, y, h in (w, e):
        m.cylinder(x, y, h + 0.072, 0.162, 0.226, '874432', 12, 0.141)
        m.cylinder(x, y, h + 0.214, 0.146, 0.074, 'a35b43', 12, 0.072)
    count = round(math.dist(w, e) / 0.449)
    for i in range(count):
        a, b1 = lerp(w, e, i / count), lerp(w, e, (i + 0.076) / count)
        m.line(shift(a, 0.087), shift(b1, 0.087), 0.151, 'a75c41', 9)
    # A small raised triangle visible over the middle of the west eaves.
    sy = -729.398
    x0, x1 = -130.767, -126.368
    for s in (-1, 1):
        p = (x0, sy, z + 1.907)
        q = (x0, sy + s * 1.25, z + 1.04)
        r = (x1, sy + s * 1.25, z + 1.04)
        t = (x1, sy, z + 1.907)
        m.face([p, q, r, t][::-s], '7c4938')
        m.line(p, q, 0.073, '6c4c39', 7)
        m.face([q, r, (x1, sy, z + 0.921), (x0, sy, z + 0.921)], 'a38b6c')
    for x in (x0, x1):
        m.face(
            [(x, sy + 1.11, z + 1.049), (x, sy - 1.11, z + 1.049), (x, sy, z + 1.829)][
                :: 1 if x == x0 else -1
            ],
            'ceac84',
        )
    m.line((x0 - 0.042, sy, z + 1.89), (x1, sy, z + 1.89), 0.081, '915640', 8)


def west_door(m, lamps, leaves, z):
    # Offset from the surveyed end of the ochre render, facing the canal.
    door = Span(m, (-130.25, -723.685), (-130.25, -734.941))
    for sign in (-1, 1):
        door.box(sign * 0.753, 0.445, z + 1.735, 0.105, 0.363, 2.64, '937761')
        door.box(sign * 0.665, 0.579, z + 1.735, 0.076, 0.139, 2.58, '674539')
        door.box(sign * 0.344, 0.535, z + 1.714, 0.611, 0.026, 2.46, '422e26')
        for j, w, h in ((1.087, 0.482, 0.729), (2.224, 0.482, 1.234)):
            door.box(sign * 0.344, 0.562, z + j, w, 0.032, h, '533b2e')
            door.box(sign * 0.344, 0.584, z + j, w - 0.061, 0.021, h - 0.087, '41342e')
        door.box(sign * 0.055, 0.576, z + 1.677, 0.039, 0.063, 2.45, '745641')
        door.pull(sign * 0.135, 0.599, z + 1.464, length=0.443, finish='b39566')
        door.box(sign * 0.354, 0.575, z + 0.593, 0.606, 0.031, 0.113, '635044')
        # Low stone ends, each seated on the street slope and carrying a pot.
        top = z + 0.578
        h = 0.923
        door.box(sign * 1.121, 0.555, top - h / 2, 0.424, 0.534, h, '93826a')
        door.box(sign * 1.121, 0.56, top - 0.024, 0.458, 0.566, 0.088, 'b6a894')
        planter(
            m, leaves, *door.xyz(sign * 1.121, 0.556, top + 0.019), 0.728, tall=False
        )
        # Retain the distinct narrow vertical panels. No synthetic writing.
        door.box(sign * 1.036, 0.364, z + 2.035, 0.316, 0.194, 2.138, '776653')
        door.box(sign * 1.036, 0.462, z + 2.035, 0.264, 0.028, 2.047, '91846b')
        for k in (0.119, 1.915):
            for r in (-0.089, 0.089):
                m.cylinder(
                    *door.xyz(sign * 1.036 + r, 0.473, z + 1.021 + k),
                    0.019,
                    0.043,
                    'd3ba8b',
                    6,
                )
    door.box(0, 0.534, z + 2.979, 1.557, 0.293, 0.132, '755444')
    door.box(0, 0.532, z + 0.425, 1.536, 0.163, 0.08, '948b7d')
    # Return the shallow rain hood to the outer face and add the drip.
    door.box(0, 0.764, z + 3.189, 2.478, 0.923, 0.211, '897667')
    door.box(0, 0.809, z + 3.31, 2.653, 1.07, 0.085, '63594d')
    door.box(0, 1.288, z + 3.222, 2.588, 0.109, 0.144, '766a5a')
    for s in (-1, 1):
        door.box(s * 1.113, 0.524, z + 3.024, 0.139, 0.471, 0.142, 'a38a6f')
    door.box(0, 0.899, z + 3.052, 0.62, 0.182, 0.072, '706556')
    lamps.box(*door.xyz(0, 0.899, z + 3.006), 0.15, 0.555, 0.042, 'fdefca')
    for k in (0, 1):
        door.box(-1.664, 0.316, z + 1.78 + 0.511 * k, 0.756, 0.076, 0.489, '735d46')
        door.box(
            -1.664,
            0.365,
            z + 1.78 + 0.511 * k,
            0.696,
            0.025,
            0.429,
            'b08a51' if not k else 'b9b5a3',
        )
    # Five light bars cross the already modelled upright grille.
    for h in (4.733, 5.2, 5.582, 5.963, 6.357):
        door.box(0.082, 0.588, z + h, 1.393, 0.034, 0.034, '777975')
    for s in (-1, 1):
        door.box(0.082 + s * 0.701, 0.478, z + 5.534, 0.069, 0.301, 1.734, '796759')
    door.box(0.082, 0.456, z + 4.679, 1.518, 0.384, 0.082, 'ad9678')


def long_sides(m, b, ground):
    from facade_joinery import grille

    z = b['elevation']
    ring = b['polygons'][0][0]
    for side, (a, b1) in [(1, (ring[3], ring[0])), (-1, (ring[2], ring[1]))]:

        def ordinate(x):
            return a[1] + (b1[1] - a[1]) * (x - a[0]) / (b1[0] - a[0])

        span = Span(m, a, b1) if side < 0 else Span(m, b1, a)
        # Ground-floor window heads, warm iron guards and white-painted
        # cement sills follow the same 14 structural bays as the school sash.
        for j in range(1, 14):
            x = a[0] + (b1[0] - a[0]) * (j + 0.5) / 14
            y = ordinate(x)
            bars = grille()
            bars.v = [
                (x - side * u, y + side * (0.321 - v), z + 1.849 + h)
                for u, v, h in bars.v
            ]
            m.extend(bars)
            for k in (0, 1):
                span.box(
                    -side * (x - span.x),
                    0.256,
                    z + 0.767 + 3.3 * k,
                    2.492,
                    0.36,
                    0.091,
                    'cec4ac',
                )
            if j in ((2, 5, 9, 11) if side == 1 else (1, 2, 6, 8, 11, 12)):
                q = x - 2.014
                outside_unit(m, q, ordinate(q) + side * 0.678, z + 2.722, side)
                if j in (2, 6, 9, 11):
                    outside_unit(m, q, ordinate(q) + side * 0.658, z + 0.591, side)
        for x in (-129.48, -114.13, -93.962, -74.399):
            y = ordinate(x) + side * 0.349
            h = ground(x, y)
            pipe(m, x, y, h + 0.198, z + 6.92)
            m.line(
                (x, y, z + 6.89), (x, y + side * 0.281, z + 7.155), 0.058, '937968', 7
            )
            m.cylinder(x, y, h + 0.359, 0.075, 0.467, '887869', 8)
            m.line(
                (x, y, h + 0.164), (x, y + side * 0.268, h + 0.092), 0.071, '75675b', 7
            )
    # Warm base course on the short east face. Keep its paired windows.
    # The original render ends 50 cm below datum. The grade falls farther
    # at the SE corner. Turn the lower base course into the new pavement.
    for x, y, w, d in [
        (-73.809, -729.409, 0.148, 11.325),
        (-102.044, -735.013, 56.33, 0.211),
        (-102.044, -723.731, 56.33, 0.211),
    ]:
        m.box(x, y, z - 0.54, w, d, 1.486, '706454')
    m.box(-73.791, -729.41, z + 0.183, 0.157, 11.31, 0.471, '796858')
    for y in (-734.91, -723.866):
        m.box(-73.805, y, z + 3.316, 0.092, 0.205, 6.125, 'dab991')
    for y in (-726.592, -732.23):
        for level in (0.795, 4.095):
            m.box(-73.619, y, z + level, 0.429, 2.611, 0.117, 'cdc3af')


def aprons(scene, ground, m):
    """The south alley connects to the lower footpath. At the west door the
    ground follows the crowned road, 45 cm higher at its north corner."""
    from court_surfaces import Deck, lit_surface, stations
    from third_lane import patch

    road = scene.objects['roads']
    from rongjiang_courts import apron_height

    paving = Mesh()

    def level(x, y):
        base = ground(x, y) + 0.061
        if x < -126.8:
            base = max(base, apron_height(road, ground, x, y) + 0.013)
        if x < -128.16:
            factor = min(1, (-128.16 - x) / 1.86)
            rise = lit_surface(road, -131.66, y) + 0.028
            base = max(base, rise * factor + base * (1 - factor))
        return base

    west = -131.228
    south = -739.207
    east = -70.533
    patch(
        paving,
        m,
        stations(west, -130.134, 0.31),
        stations(-735.161, -723.515, 0.375),
        level,
    )
    patch(
        paving, m, stations(west, east, 0.471), stations(south, -735.161, 0.46), level
    )
    patch(
        paving,
        m,
        stations(-73.927, east, 0.49),
        stations(-735.161, -723.413, 0.509),
        level,
    )
    # Narrow return just under the north windows, on the building side of
    # the existing line of trees and the street lamp.
    patch(
        paving,
        m,
        stations(-130.134, -73.927, 0.511),
        stations(-723.515, -721.891, 0.412),
        level,
    )
    patch(
        paving,
        m,
        stations(-73.927, east, 0.49),
        stations(-723.413, -721.891, 0.412),
        level,
    )
    deck = Deck(paving)
    for y in (-735.549, -735.69, -738.89):
        deck.stripe(m, (-130.915, y), (-70.764, y), 0.047, '968d7a', 0.016)
    for x in stations(-130.177, -71.174, 2.98):
        deck.stripe(m, (x, -738.84), (x, -735.78), 0.026, '9c9486', 0.014)
    for y in stations(-734.48, -722.26, 2.61):
        deck.stripe(m, (-73.51, y), (-70.67, y), 0.026, '9c9486', 0.014)
    for x in stations(-129.64, -74.417, 2.54):
        deck.stripe(m, (x, -723.197), (x, -721.975), 0.026, '9c9486', 0.014)
    return paving


def details(scene, b, ground):
    masonry, light, plants = Mesh(), Mesh(), Mesh()
    roof(masonry, b)
    entry = Mesh()
    west_door(entry, light, plants, b['elevation'])
    yield 'red-house-entry', '小红楼 · 西门雨篷和门扇', entry, 'buildings', {}
    long_sides(masonry, b, ground)
    path = aprons(scene, ground, masonry)
    yield 'red-house-walk', '小红楼 · 西门接坡与楼间小道', path, 'roads', {}
    yield 'red-house', '小红楼 · 斜脊瓦面、墙脚与窗下格栅', masonry, 'buildings', {}
    yield 'red-house-lights', '小红楼 · 西门雨篷灯', light, 'buildings', {}
    yield 'red-house-pots', '小红楼 · 门边盆栽', plants, 'vegetation', {}
