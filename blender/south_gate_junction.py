"""South Gate curb returns and Daxue East Road, traced in gate-centred ENU.

The 2024-11-30 Esri image fixes plan positions. The 2025 front and 2026
east-oblique footage distinguish kerbs, markings and the ends of the medians.
"""

import math
from itertools import pairwise

import numpy as np

from geometry import Mesh
from south_gate_access import FILL, WALK
from south_gate_axis import ASPHALT, SOUTH, edit, rect, sample, split, tree, z_at
from south_gate_fork import (
    APRON_OUTSIDE,
    EAST,
    ISLAND,
    PAINT,
    PAVEMENT,
    WEST,
    ccw,
    curve,
    edging,
    grade_at,
    grid,
    paint_on_deck,
    parts,
    surface,
)
from south_gate_paving import STONE

WEST_LIMIT, EAST_LIMIT = -65.0, 103.0
JUNCTION_BOX = (WEST_LIMIT, EAST_LIMIT, -155.0, SOUTH)
EAST_GRADE = np.array(((20.0, -115.0), (103.0, -157.0), (103.0, -77.0), (20.0, -49.5)))
STONE_SEAM = -32.0
MATERIALS_TO_CUT = {
    'asphalt',
    'road',
    'roadWhite',
    'roadYellow',
    'path',
    'curb',
    'white',
}
IMAGE_ORIGIN = (465.0, 310.5)
PIXELS_PER_METER = 7.984

# Each return has its own control points. The city kerb resumes at the last
# point. Unobserved outer limits of the walks bridge to the existing ground.
WEST_RETURN = (
    (357, 575),
    (342, 582),
    (321, 586),
    (294, 590),
    (271, 597),
    (247, 615),
    (224, 636),
    (204, 651),
    (189, 658),
    (165, 656),
    (132, 649),
    (85, 635),
    (25, 617),
)
EAST_RETURN = (
    (552, 582),
    (558, 607),
    (564, 634),
    (571, 659),
    (581, 689),
    (596, 719),
    (615, 744),
    (640, 767),
    (674, 787),
    (720, 804),
    (775, 826),
    (825, 842),
    (871, 855),
    (913, 870),
    (948, 878),
    (974, 867),
    (987, 843),
    (1050, 850),
    (1068, 882),
    (1098, 936),
    (1148, 959),
    (1202, 1001),
    (1250, 1053),
)
WEST_BACK = (
    (281, 571),
    (262, 580),
    (239, 590),
    (215, 605),
    (195, 617),
    (172, 623),
    (140, 620),
    (89, 607),
    (25, 589),
)
EAST_BACK = (
    (611, 585),
    (614, 614),
    (622, 647),
    (639, 682),
    (658, 709),
    (682, 735),
    (715, 755),
    (757, 774),
    (796, 795),
    (828, 807),
    (864, 818),
    (900, 838),
    (925, 855),
)

WEST_MEDIAN = (
    (-29, 743),
    (-18, 743),
    (156, 802),
    (169, 810),
    (170, 817),
    (166, 823),
    (155, 824),
    (-23, 765),
    (-32, 754),
)
EAST_MEDIAN = (
    (665, 987),
    (674, 985),
    (837, 1038),
    (856, 1048),
    (862, 1057),
    (859, 1070),
    (849, 1074),
    (832, 1069),
    (669, 1014),
    (657, 1006),
    (656, 998),
)
CITY_HATCH = (
    (478, 908),
    (666, 973),
    (681, 986),
    (656, 998),
    (629, 991),
    (488, 943),
    (476, 934),
    (472, 922),
)

WEST_CROSSINGS = (
    ((169, 665), (213, 680), (-26, 76), 15, 0.51),
    ((105, 865), (149, 881), (-27, 78), 15, 0.51),
)
GATE_CROSSING = ((273, 590), (614, 731), (-3, 54), 49, 0.50)


def enu(pixel):
    u, v = pixel
    u0, v0 = IMAGE_ORIGIN
    return np.asarray(((u - u0) / PIXELS_PER_METER, (v0 - v) / PIXELS_PER_METER))


def trace(points, step=0.56):
    """Interpolate local control points without overshooting the traced intervals."""
    pts = np.asarray(points, dtype=float)
    result = [pts[0]]
    for i, (a, b) in enumerate(pairwise(pts)):
        d = b - a
        t0 = (b - pts[max(0, i - 1)]) / (2 if i else 1)
        t1 = (pts[min(len(pts) - 1, i + 2)] - a) / (2 if i + 2 < len(pts) else 1)
        for t in np.linspace(0, 1, math.ceil(np.linalg.norm(d) / step) + 1)[1:]:
            p = a + t * t * (3 - 2 * t) * d + t * (1 - t) * ((1 - t) * t0 - t * t1)
            result.append(np.clip(p, np.minimum(a, b), np.maximum(a, b)))
    return result


def trim_aprons(gate, colors):
    """Keep the gate stone and island. Cut the old overlapping tails at the new returns."""
    masks = [rect((a, b, -78, STONE_SEAM)) for a, b in ((-32, -8.5), (8.5, 32))]
    edit(gate, (-32, 32, -78, STONE_SEAM), masks, {colors[STONE], colors['curb']})


def road_edge(at, x, north):
    """Find the edge of the retained city carriageway at a splice section."""
    midpoint = -75 - 0.36 * x
    on = [
        y for y in np.arange(midpoint - 32, midpoint + 30, 0.25) if at(x, y) is not None
    ]
    edge = on[-1] if north else on[0]
    inner, outer = edge, edge + (0.25 if north else -0.25)
    for _ in range(10):
        y = (inner + outer) / 2
        if at(x, y) is None:
            outer = y
        else:
            inner = y
    return inner


def north_return(side, street_y):
    inner, outer, returns, backs, limit = (
        (WEST, APRON_OUTSIDE[0], WEST_RETURN, WEST_BACK, WEST_LIMIT)
        if side == 0
        else (EAST, APRON_OUTSIDE[1], EAST_RETURN, EAST_BACK, EAST_LIMIT)
    )
    head = [np.asarray(p) for p in curve(inner) if p[1] > STONE_SEAM]
    # Read the exact curve section where the retained apron meets the new walk.
    edge = np.asarray(curve(inner)[::-1])
    start = (np.interp(STONE_SEAM, edge[:, 1], edge[:, 0]), STONE_SEAM)
    tail = trace([start, *map(enu, returns), (limit, street_y)])
    back_edge = np.asarray(curve(outer)[::-1])
    back_start = (np.interp(STONE_SEAM, back_edge[:, 1], back_edge[:, 0]), STONE_SEAM)
    if side == 0:
        end = (limit, street_y + 3.4)
        walk_edge = tail
    else:
        # The short return by the booth meets the existing side street.
        end_x = enu((947, 880))[0]
        end_y = np.interp(end_x, np.asarray(tail)[:, 0], np.asarray(tail)[:, 1])
        end = (end_x, end_y + 0.12)
        walk_edge = [p for p in tail if p[0] < end_x] + [(end_x, end_y)]
    back = trace([back_start, *map(enu, backs), end])
    return [*head, *tail], walk_edge, back


def road_mark(mesh, line, width, color):
    """Lay out a constant-width line with shared joins; final Z comes from the road."""
    line = np.asarray(line)
    direction = np.diff(line, axis=0)
    direction /= np.linalg.norm(direction, axis=1)[:, None]
    normals = np.column_stack((-direction[:, 1], direction[:, 0]))
    tangents = [normals[0]]
    for a, b in pairwise(normals):
        n = a + b
        tangents.append(n / np.dot(n, a))
    tangents.append(normals[-1])
    delta = np.asarray(tangents) * width / 2
    for a, b, c, d in zip(
        line[:-1] - delta[:-1],
        line[:-1] + delta[:-1],
        line[1:] + delta[1:],
        line[1:] - delta[1:],
    ):
        surface(mesh, [ccw((a, b, c, d))], lambda x, y: 0.0, color)


def stripe_bands(spec):
    a, b, offset, count, duty = spec
    a, b = enu(a), enu(b)
    advance = (b - a) / count
    rise = enu(offset) - enu((0, 0))
    # Arterial crossing bars span the short axis. Gate bars run north–south.
    if spec in WEST_CROSSINGS:
        advance, rise = rise / count, b - a
    for i in range(count):
        start = a + i * advance
        stop = start + advance * duty
        yield (start, stop, stop + rise, start + rise)


def crossing_band_samples(on_deck):
    """Read the interior of each angled bar independently of its neighbours."""
    result = []
    for a, b, c, d in stripe_bands(GATE_CROSSING):
        length = d - a
        samples = []
        clipped = 0
        for t in np.linspace(0.04, 0.96, 17):
            p = (a + b) / 2 + t * length
            if on_deck(*p):
                samples.append(tuple(p))
            else:
                clipped += 1
        result.append((samples, clipped))
    assert all(samples for samples, _ in result), 'Incomplete gate crossing bed'
    return result


def hatch(mesh, outline, color, spacing, *, slope):
    ring = ccw(outline)
    road_mark(mesh, [*ring, ring[0]], 0.10, color)
    triangles = parts(ring)
    intercepts = ring[:, 0] - slope * ring[:, 1]
    for i in np.arange(min(intercepts) + spacing, max(intercepts), spacing):
        y0, y1 = ring[:, 1].min() - 1, ring[:, 1].max() + 1
        left, right = i - 0.053, i + 0.053
        bar = (
            (left + slope * y0, y0),
            (right + slope * y0, y0),
            (right + slope * y1, y1),
            (left + slope * y1, y1),
        )
        # Clipping against a tessellated outline also handles rounded ends.
        for triangle in triangles:
            _, clipped = split(np.asarray(bar), triangle)
            if clipped is not None:
                surface(mesh, [clipped], lambda x, y: 0.0, color)


def chevron(mesh, tip, tail, color, *, turn=None, scale=1.0):
    tip, tail = enu(tip), enu(tail)
    forward = tip - tail
    forward /= np.linalg.norm(forward)
    across = np.array((-forward[1], forward[0]))
    head = tip - forward * (0.80 * scale)
    road_mark(mesh, [tail, head], 0.16 * scale, color)
    if turn is not None:
        way = enu(turn) - head
        way /= np.linalg.norm(way)
        road_mark(mesh, [head, tip - way * (0.46 * scale)], 0.16 * scale, color)
        forward = way
        across = np.array((-way[1], way[0]))
    surround = tip - forward * (0.58 * scale)
    surface(
        mesh,
        [
            ccw(
                (
                    tip,
                    surround + 0.26 * scale * across,
                    surround - 0.26 * scale * across,
                )
            )
        ],
        lambda x, y: 0.0,
        color,
    )


def street_paint(colors):
    mesh = Mesh()
    white, yellow = colors['roadWhite'], colors['roadYellow']

    def line(points, width=0.135, color=white):
        road_mark(mesh, list(map(enu, points)), width, color)

    for crossing in (GATE_CROSSING, *WEST_CROSSINGS):
        surface(mesh, [ccw(p) for p in stripe_bands(crossing)], lambda x, y: 0.0, white)
    # Outbound solid and stop bar, inbound lane separators, then the low
    # outer-edge paint. The two white lane lines part company at the island.
    line(((325, 579), (358, 591), (395, 608), (439, 626)), 0.29)
    line(((397, 535), (393, 558), (382, 583), (369, 595)), 0.145)
    for dash in (
        ((413, 465), (409, 481)),
        ((407, 493), (404, 511)),
        ((402, 519), (398, 533)),
        ((497, 469), (502, 484)),
        ((506, 498), (510, 516)),
        ((515, 532), (519, 550)),
        ((524, 568), (527, 588)),
        ((531, 610), (534, 630)),
        ((539, 648), (541, 667)),
        ((15, 660), (26, 663)),
        ((47, 671), (59, 674)),
        ((79, 682), (91, 685)),
        ((111, 693), (123, 697)),
        ((141, 704), (151, 708)),
    ):
        line(dash)
    road_mark(
        mesh,
        trace(
            list(map(enu, ((381, 495), (378, 512), (372, 538), (366, 557), (360, 573))))
        ),
        0.12,
        white,
    )
    road_mark(
        mesh,
        trace(
            list(
                map(
                    enu,
                    (
                        (520, 495),
                        (531, 527),
                        (546, 565),
                        (552, 588),
                        (558, 619),
                        (561, 638),
                    ),
                )
            )
        ),
        0.13,
        white,
    )
    chevron(mesh, (351, 578), (373, 553), white, turn=(342, 575), scale=0.88)
    chevron(mesh, (414, 605), (422, 576), white, turn=(421, 600), scale=0.88)

    # The little painted basket is outside the existing stone apron.
    hatch(
        mesh,
        [
            (x, y)
            for x, y in map(
                enu,
                (
                    (433, 610),
                    (503, 608),
                    (503, 637),
                    (497, 648),
                    (484, 656),
                    (467, 659),
                    (450, 656),
                    (439, 648),
                    (431, 634),
                ),
            )
        ],
        yellow,
        0.72,
        slope=0.9,
    )

    # The city's eastern stop bars have separate stations and are angled
    # across the westbound carriageway. The short islands terminate them.
    for marker in (
        ((518, 796), (477, 909), 0.34),
        ((660, 877), (622, 985), 0.42),
        ((680, 1020), (654, 1092), 0.36),
    ):
        a, b, width = marker
        line((a, b), width)
    for a, b in (
        ((518, 796), (873, 920)),
        ((509, 821), (877, 949)),
        ((500, 849), (880, 981)),
        ((489, 878), (881, 1015)),
        ((477, 905), (663, 970)),
        ((622, 978), (857, 1058)),
        ((7, 798), (105, 832)),
        ((0, 828), (94, 862)),
        ((0, 857), (85, 887)),
    ):
        line((a, b), 0.13)
    for tip, tail in (
        ((520, 809), (543, 817)),
        ((515, 833), (545, 844)),
        ((507, 860), (537, 870)),
        ((496, 888), (530, 899)),
        ((676, 869), (705, 880)),
        ((665, 896), (697, 907)),
        ((653, 924), (683, 934)),
        ((643, 951), (670, 961)),
    ):
        chevron(mesh, tip, tail, white, scale=0.82)
    hatch(mesh, list(map(enu, CITY_HATCH)), yellow, 1.15, slope=0.67)
    return mesh


def ease(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def road_grade(stock, street_edge, axis):
    """Grade across the reconstructed corridor and meet stock at the two ends."""
    west, east = (
        road_edge(street_edge, x, True)
        for x in (WEST_LIMIT - 0.004, EAST_LIMIT + 0.004)
    )
    south = [
        (x, road_edge(street_edge, float(x), False))
        for x in np.linspace(WEST_LIMIT, EAST_LIMIT, 169)
    ]
    x_values, south_values = np.array(south).T
    # Sample continuously along the surviving road, safely inside the white
    # rim. The carriageway edge scan alone can end on the chrome/soil sliver.
    rim_heights = []
    for x, edge in south:
        measured = next(
            (
                value
                for inset in (1.6, 3.0, 5.0)
                if (value := stock(x, edge + inset)) is not None
            ),
            None,
        )
        rim_heights.append(grade_at(x, edge + 1.6) if measured is None else measured)
    design_x = (22, 28, 40, 55, 70, 85, 97, EAST_LIMIT)
    design_z = (-2.39, -2.30, -1.40, -0.19, 1.04, 2.30, 3.41, 3.80)

    def height(x, y):
        blend = ease((x - 19) / 12)
        crossfall = 0.008 * (-68 - 0.36 * x - y)
        street = float(np.interp(x, design_x, design_z)) + crossfall
        base = (1 - blend) * grade_at(x, y) + blend * street
        # Keep the original crossfall near the far (south) kerb. That is the
        # side of the city platform where the stock ground rises into the cut.
        outer = np.interp(x, x_values, south_values)
        south_blend = (1 - ease((y - outer - 6) / 12)) * ease((x - 20) / 12)
        if south_blend:
            rim = float(np.interp(x, x_values, rim_heights))
            original = rim - 0.018 * (y - outer - 1.6)
            base += south_blend * (original - base)
        if 64 < x < 76 and y > -77:
            original = stock(x, max(y, -66.2))
            if original is not None:
                side = ease((y + 77) / 10) * ease(min(x - 64, 76 - x) / 2.4)
                base += side * (original - base)
        # Exact datum at the splice. Use a nearby supported point for
        # the few vertices on the outer edge of the old carriageway.
        if x < WEST_LIMIT + 10 or x > EAST_LIMIT - 13:
            lo = np.interp(x, x_values, south_values) + 0.06
            hi = (west if x < 0 else east) - 0.06
            prior = stock(x, y)
            if prior is None:
                prior = stock(x, np.clip(y, lo, hi))
            if prior is not None:
                tie = max(
                    ease((WEST_LIMIT + 10 - x) / 10), ease((x - EAST_LIMIT + 13) / 13)
                )
                base = (1 - tie) * base + tie * prior
        approach = 1 - ease((SOUTH - y) / 4.2)
        if approach:
            seam = axis(np.clip(x, -10.767, 7.017), SOUTH + 0.0008)
            base = (1 - approach) * base + approach * seam
        return base

    return height, west, east, south


def grade_ground(base, colors, grade, soil, road):
    """Trim the displaced ground under the eastern carriageway and grade its verge."""
    mask = ccw(EAST_GRADE)
    for name in ('terrain', 'green'):
        edit(base[name], JUNCTION_BOX, [mask], None)

    sides = [
        (a, b - a, float(np.linalg.norm(b - a))) for a, b in pairwise([*mask, mask[0]])
    ]
    center = mask.mean(0)
    overlap = np.asarray([center + (p - center) * 1.003 for p in mask])

    def height(x, y):
        present = soil(x, y)
        if present is None:
            return grade(x, y) - 0.08
        distance = min(
            (d[0] * (y - a[1]) - d[1] * (x - a[0])) / length for a, d, length in sides
        )
        cap = grade(x, y) - 0.085
        # Use the actual road triangles for the subgrade. Include neighbours
        # so the triangulated ground stays below the deck at shared XY edges.
        local = [
            z
            for dx in (-1.2, 0.0, 1.2)
            for dy in (-1.2, 0.0, 1.2)
            if (z := z_at(road, x + dx, y + dy)) is not None
        ]
        if local:
            # At the side street the inherited approach and the city deck
            # meet. Keep the deeper road bed local to that kerb return.
            side = ease((x - 62) / 1.2) * ease((68 - x) / 1.2)
            side *= ease((y + 72.4) / 2) * ease((-64.3 - y) / 1.2)
            return min(present, min(local) - 0.10 - 0.28 * side)
        # A small buried lap accommodates quantization at the ground clip.
        return (
            present
            - ease(distance / 3.2) * max(0, present - cap)
            - 0.018 * (1 - ease(distance / 0.6))
        )

    surface(base['terrain'], grid(overlap, 1.42), height, colors['grass'])


def landings(x):
    return math.cos(0.5 * math.pi * min(1, abs(x + 46) / 14)) ** 2


def rebuild_junction(base, colors):
    """Replace the published mouth and adjacent city road within one bounded cut."""
    roads, fill, walk = (base[name] for name in ('roads', FILL, WALK))
    asphalt, curb = (colors[name] for name in ('asphalt', 'curb'))
    stock = tree(sample(roads, JUNCTION_BOX, {asphalt}))
    stock_edge = tree(sample(roads, JUNCTION_BOX, {asphalt, colors['white']}))
    land = tree(
        [
            t
            for name in ('green', 'terrain')
            for t in sample(base[name], JUNCTION_BOX, None)
        ]
    )
    axis_deck = tree(sample(base[ASPHALT], (-12, 9, SOUTH, -21), {asphalt}))

    def old(x, y):
        return z_at(stock, x, y)

    def soil(x, y):
        return z_at(land, x, y)

    corridor, street_west, street_east, south = road_grade(
        old, lambda x, y: z_at(stock_edge, x, y), lambda x, y: z_at(axis_deck, x, y)
    )

    def grade(x, y):
        z = corridor(x, y)
        land = soil(x, y)
        if land is None:
            return z
        blend = (1 - ease((x - 17) / 10)) * ease((SOUTH - y) / 4)
        return z + blend * max(0, land + 0.045 - z)

    west, west_kerb, west_back = north_return(0, street_west)
    east, east_kerb, east_back = north_return(1, street_east)

    # The southern crosswalk has a landing on the city's south pavement.
    # The rest of this edge follows the surviving street section.
    south = [(x, y - 2.6 * landings(x)) for x, y in south]
    outline = [*west, *south, *east[::-1]]
    deck = Mesh()
    surface(deck, grid(outline, 1.28), grade, asphalt)
    medians = [
        trace([*map(enu, ring), enu(ring[0])])[:-1]
        for ring in (WEST_MEDIAN, EAST_MEDIAN)
    ]
    islands = [ISLAND, *medians]
    bounds = rect(JUNCTION_BOX)
    core = rect((WEST_LIMIT, 53.0, -155, SOUTH))
    # Keep the neighbouring road north of the old fork. Widen only the city corridor.
    extension = ccw(((53, -155), (EAST_LIMIT, -155), (EAST_LIMIT, -80), (53, -62)))
    side_connection = rect((63.5, 74.8, -76.5, -67.6))
    edit(
        deck, JUNCTION_BOX, [tri for ring in islands for tri in parts(ring)], {asphalt}
    )
    edit(
        roads,
        JUNCTION_BOX,
        [core, extension, side_connection],
        {colors[n] for n in MATERIALS_TO_CUT if n in colors},
    )
    edit(fill, JUNCTION_BOX, [bounds], {asphalt, colors['roadWhite']})
    edit(
        walk,
        JUNCTION_BOX,
        [rect((WEST_LIMIT, EAST_LIMIT, -130, STONE_SEAM))],
        {colors[STONE], curb, colors.get('gatePaving', -1)},
    )
    fill.extend(deck)

    grade_ground(base, colors, grade, soil, tree(sample(deck, JUNCTION_BOX, {asphalt})))
    pavement = Mesh()

    def top(x, y):
        blend = max(0, 1 - (STONE_SEAM - y) / 2.6) if -26 < x < 23 else 0
        return (1 - blend) * (grade(x, y) + 0.12) + blend * (grade_at(x, y) + 0.10)

    def curb_at(x, y):
        # Taper the crossing landings into two wheelchair-width flush kerbs.
        ramp = min(
            math.hypot(x - a, y - b)
            for a, b in map(enu, ((273, 597), (614, 741), (191, 665)))
        )
        ramp = min(1, max(0.17, (ramp - 0.8) / 1.5))
        return grade(x, y) + (top(x, y) - grade(x, y)) * ramp

    def build_walk(inner, outer, cut):
        strip = [*inner, *outer[::-1]]
        panels = grid(strip, 0.95)
        # Stone follows the gate side of the surveyed paving seam. At the
        # street end the pedestrian corners turn into regular sidewalk.
        border = rect(cut)
        for panel in panels:
            sidewalk, stone = split(panel, border)
            surface(pavement, sidewalk, curb_at, colors['path'])
            if stone is not None:
                surface(pavement, [stone], curb_at, colors[STONE], stone=True)
        edging(pavement, inner, lambda x, y: grade(x, y) - 0.03, curb_at, curb)

        def ground_edge(x, y):
            z = soil(x, y)
            return min(curb_at(x, y) - 0.045, grade(x, y) if z is None else z)

        edging(pavement, outer, ground_edge, curb_at, curb)

    build_walk(west_kerb, west_back, (-28.4, -7, -64, STONE_SEAM))
    build_walk(east_kerb, east_back, (7, 24, -61, STONE_SEAM))
    # Keep a complete south landing at the second west crosswalk.
    south_kerb = [(x, y) for x, y in south if -64 <= x <= -33]
    build_walk(
        south_kerb,
        [(x, y - 0.2 - 2.6 * landings(x)) for x, y in south_kerb],
        (0, 1, 0, 1),
    )
    for ring in medians:

        def median_top(x, y):
            return grade(x, y) + 0.18

        surface(pavement, grid(ring, 1.08), median_top, colors['green'])
        edging(pavement, [*ring, ring[0]], grade, median_top, curb)

    # Keep the yellow nose and the paint which straddles the unchanged axis
    # seam only. All southern paint is regenerated on the new triangles.
    paint = base[PAINT]
    edit(
        paint,
        JUNCTION_BOX,
        [rect((WEST_LIMIT, EAST_LIMIT, -130, -23.04))],
        {colors['roadWhite']},
    )
    edit(
        paint,
        JUNCTION_BOX,
        [rect((WEST_LIMIT, EAST_LIMIT, -130, -24.04))],
        {colors['roadYellow']},
    )
    paint.extend(
        paint_on_deck(
            street_paint(colors),
            sample(deck, JUNCTION_BOX, {asphalt}),
            box=JUNCTION_BOX,
        )
    )
    base[PAVEMENT] = pavement
