"""Paths, eastern landing and low planting at the original Yucai School hall.

Fit the two side returns to the existing slopes and the footprint of the
eastern doorway. The paired borders and paving come from the university
aerial. Their precise alignment, drainage and stair dimensions are estimates.
"""

import math
from functools import lru_cache

from mathutils.bvhtree import BVHTree

from auditorium_portico import RISE, STEPS, TOE
from court_garden import cycad, hedge
from court_surfaces import panel, stations
from geometry import Mesh

TOP = TOE + STEPS * RISE
SLABS = ('b7b2a8', 'bbb6ad', 'c1bbb2', 'b6b0a6', 'b9b4aa', 'bab3a7')
WEST = (-399.16, -397.13)
EAST = (-363.98, -361.95)
TURN = -672.184
BACK = -607.969
BACK_EDGE = -606.19


def pave(pad, trim, xs, ys, z):
    def tint(i, j, *_):
        if i == 0 or i == len(xs) - 2:
            return '928d84'
        return SLABS[(i * 3 + 5 * j) % len(SLABS)]

    panel(pad, trim, xs, ys, lambda x, y: (x, y, z(x, y)), tint, depth=1.16)


def courses(a, b):
    return [a, *stations(a + 0.138, b - 0.138, 0.44), b]


def paths(pad, trim, ground, apron):
    tree = BVHTree.FromPolygons(apron.v, apron.f)

    @lru_cache(maxsize=None)
    def seat(x, y):
        point = tree.ray_cast((x, y, 6), (0, 0, -1))[0]
        if point is None:
            raise ValueError(('Moved auditorium corner', x, y))
        return point.z + 0.009

    @lru_cache(maxsize=None)
    def rear(x):
        # Keep the crossfall gentle on the higher north verge.
        bank = max(ground(x, y) for y in (BACK, (BACK + BACK_EDGE) / 2, BACK_EDGE))
        # Bridge a second shallow dip beside the northeast hedge, where
        # long triangles span the depression in the exported terrain.
        crown = min(1.154, 1.048 + 0.037 * (x + 368.2))
        return max(bank, crown) + 0.069

    def terrace(x):
        # Ease the turn across the high bank at the northwest corner.
        def drop(v):
            cross = abs(min(x, WEST[1]) - min(v, WEST[1]))
            return 0.024 * cross + 0.107 * (abs(x - v) - cross)

        return max(rear(v) - drop(v) for v in back_xs)

    back_xs = (
        courses(*WEST)[:-1] + stations(WEST[1], EAST[0], 0.607)[:-1] + courses(*EAST)
    )
    pave(
        pad,
        trim,
        back_xs,
        stations(BACK, BACK_EDGE, 0.45),
        lambda x, y: terrace(x) - 0.026 * (BACK_EDGE - y),
    )

    for east, (x0, x1) in enumerate((WEST, EAST)):
        join = -364.225 if east else -396.796
        xs = courses(x0, x1)
        ys = stations(TURN - 1.98, TURN, 0.406)
        across = [join] + xs if east else xs + [join]

        def corner(x, y):
            rise = seat(join, y)
            if east:
                rise += 0.048 * (x - join)
            return rise

        pave(pad, trim, across, ys, corner)
        start = TURN
        if not east:
            # Four risers down to the garden on the lower side.
            for k in range(4):
                z = corner(x0, TURN) - k * 0.161
                front = TURN + 0.329 * (k + 1)
                pave(pad, trim, xs, [start, front], lambda x, y: z)
                start = front

        def lane(x, y):
            low = corner(x, TURN) - (0 if east else 4 * 0.161)
            hi = terrace(x) - 0.026 * (BACK_EDGE - BACK)
            if y == start:
                return low
            if y == BACK:
                return hi
            soil = ground(x, y) + 0.058
            if not east:
                # Bridge the crest in the coarser web terrain at north
                # -638 m. Hold a shallow crossfall from the upper bank.
                bank = ground(x0, y) + 0.058
                grade = 0.772 + 0.015 * (y + 638)
                soil = max(soil, max(bank, grade) - 0.024 * (x - x0))
            return max(soil, low - 0.102 * (y - start), hi - 0.115 * (BACK - y))

        # The lower step meets the outer walk, facing the approach to the lake.
        ys = stations(start, BACK, 0.546)
        pave(pad, trim, xs, ys, lane)


def east_steps(b, pad, trim, metal, light, ground):
    left, south, right, north = b['bounds']
    entrance = south + 10.9 + 5.5 * (north - 16.6 - south - 10.9) / 8
    x = (left + right) / 2 + 0.3 + 12.5
    start = x - 0.012
    end = EAST[0] + 0.016
    front = x + 1.357
    count = 9
    pitch = (end - front - 0.154) / (count - 1)
    y0, y1 = entrance - 1.57, entrance + 1.57
    ys = courses(y0, y1)

    def low(y):
        return ground(end, y) + 0.073

    def at(k, y):
        return TOP + (low(y) - TOP) * k / count

    # Stair runs east. Taper the bottom edge to the walk's crossfall.
    for k in range(count + 1):
        to = front + k * pitch if k < count else end
        points = stations(start, to, 0.445) if not k else [start, to]
        panel(
            pad,
            trim,
            points,
            ys,
            lambda u, v: (u, v, at(k, v)),
            lambda i, j, *_: (
                'c9c5bb' if j in (0, len(ys) - 2) else ('b3b0a8' if k % 2 else 'bdb9b1')
            ),
            depth=2.16,
        )
        if k < count:
            for a, b1 in zip(ys, ys[1:]):
                trim.face(
                    [
                        (to + 0.003, v, at(k, v) - d)
                        for v, d in ((a, 0.041), (b1, 0.041), (b1, 0), (a, 0))
                    ],
                    'dcd8ca',
                )
        start = to
    for side in (-1, 1):
        y = entrance + side * 1.476
        for row in (0.5, 0.926):
            joint = (front - 0.06, y, TOP + row)
            tint = '695b4b' if row < 0.9 else 'b7b2a4'
            metal.line((x + 0.26, y, TOP + row), joint, 0.029, tint, 8)
            metal.line(
                joint, (front + 8 * pitch - 0.06, y, at(8, y) + row), 0.029, tint, 8
            )
        for k in (-1, 0, 2, 4, 6, 8):
            a = x + 0.266 if k < 0 else front + k * pitch - 0.06
            level = at(max(0, k), y)
            metal.cylinder(a, y, level + 0.462, 0.026, 0.933, '616665', 8)
            metal.cylinder(a, y, level + 0.036, 0.061, 0.078, '777973', 10)
        # Outer aluminium strips and pulls on the original door plane.
        for off in (0.064, 0.846):
            metal.box(
                x + 0.065,
                entrance + side * off,
                TOP + 1.2,
                0.042,
                0.059,
                2.393,
                '6b4032',
            )
        for a in (0.39, 1.97, 2.311):
            metal.box(
                x + 0.064,
                entrance + side * 0.454,
                TOP + a,
                0.045,
                0.793,
                0.073,
                '935f46',
            )
        u = entrance + side * 0.133
        metal.line(
            (x + 0.16, u, TOP + 0.81), (x + 0.16, u, TOP + 1.52), 0.024, 'c6ac73', 8
        )
        for h in (0.854, 1.457):
            metal.line(
                (x + 0.045, u, TOP + h), (x + 0.16, u, TOP + h), 0.022, 'ab8958', 8
            )
    metal.box(x + 0.862, entrance, TOP + 2.772, 0.427, 1.26, 0.082, '67635e')
    light.box(x + 0.862, entrance, TOP + 2.721, 0.344, 1.114, 0.023, 'ffdfab')


def west_border(plants, edge, ground):
    """Ease the height of the western apron into the sloping garden.

    The inner line steps down with the path at the west turn. The outer
    toe follows the ground under the existing trees. Corners are cut back
    so that the border never has to cross the footpath.
    """
    x, y = WEST[0], TURN - 1.98
    rise = (edge[1][2] - edge[0][2]) / (edge[0][1] - edge[1][1])
    lip = edge[0][2] + 0.009 + (edge[0][1] - TURN) * rise
    # Top edge, followed by the two coordinates of the foot of the bank.
    profile = []
    for k in (4, 3, 2, 1, 0):
        n = TURN + k * 0.329
        profile.append((x + 0.009, n, lip - 0.161 * k, x - 1.55, n))
    profile += [
        (x + 0.009, y + 0.71, lip + rise * 1.27, x - 1.55, y + 0.59),
        (x + 0.009, y + 0.015, lip + rise * 1.98, x - 1.39, y - 0.51),
        (x + 0.05, y + 0.009, lip + rise * 1.98, x - 0.66, y - 1.42),
        (x + 0.89, y + 0.009, lip + rise * 1.98, x + 0.27, y - 1.59),
        (edge[0][0] - 0.02, y + 0.009, lip + rise * 1.98, x + 1.024, y - 1.605),
    ]
    # The west edge starts to turn in towards the lake here. Use the
    # actual stones to carry the bed round the bend.
    fan = [p for p in edge if -687.8 < p[1] < y]
    for i, (a, n, h) in enumerate(fan):
        u, v, _ = fan[max(0, i - 1)]
        w, t, _ = fan[min(len(fan) - 1, i + 1)]
        scale = 1.5 / math.hypot(w - u, t - v)
        b, c = a + (t - v) * scale, n - (w - u) * scale
        if not i:
            b, c = x + 1.275, y - 2.112
        profile.append((a + 0.008, n + 0.006, h, b, c))

    prev = None
    row = []
    for i, (a, b, h, c, d) in enumerate(profile):

        def point(t):
            x, n = a + (c - a) * t, b + (d - b) * t
            base = ground(x, n)
            full = min(i / 2, 1, (len(profile) - 1 - i) / 3)
            z = base + max(0, h - 0.138 - base) * full * (1 - t * t) - 0.042 * t
            return x, n, z

        line = [point(t) for t in (0, 0.42, 0.75, 1)]
        if prev:
            for j, colour in enumerate(('695f43', '626435', '818943')):
                pts = [prev[j], line[j], line[j + 1], prev[j + 1]]
                plants.face(pts[::-1], colour)
        prev = line
        if i and i + 1 < len(profile):
            row.append(line[1])
    hedge(plants, row, 0.708, 0.59, flowers=True)


def borders(b, ground, plants):
    """Lower clipped borders at the stair, small groups of cycads on the lawn."""
    x0, _, x1, _ = b['bounds']
    cx = (x0 + x1) / 2 + 0.3

    def row(coords, w, h, **options):
        line = []
        for (a, b0), (c, d) in zip(coords, coords[1:]):
            for t in stations(0, 1, 0.629 / math.hypot(a - c, b0 - d))[:-1]:
                x, y = a + (c - a) * t, b0 + (d - b0) * t
                line.append((x, y, ground(x, y) + 0.016))
        x, y = coords[-1]
        line.append((x, y, ground(x, y) + 0.016))
        hedge(plants, line, w, h, **options)

    for side in (-1, 1):

        def front(path, w, h, **options):
            row([(cx + side * u, -v) for u, v in path], w, h, **options)

        if side > 0:
            front(
                [(16.72, 675.87), (15.23, 677.33), (12.57, 678.92), (10.04, 680.22)],
                0.762,
                0.59,
                flowers=True,
            )
            front(
                [(9.27, 680.93), (8.357, 682.31), (8.218, 686.23), (8.864, 687.82)],
                0.91,
                0.542,
                lime=True,
            )
        front(
            [(10.1, 687.22), (11.56, 686.66), (12.89, 685.48)],
            0.889,
            0.683,
            burgundy=True,
        )
        for u, v, r in (
            (11.32, 681.226, 1.537),
            (12.432, 680.97, 1.19),
            (9.89, 685.276, 1.34),
        ):
            x, n = cx + side * u, -v
            cycad(plants, x, n, ground(x, n) + 0.02, r)

    # Preserve openings onto the three paths, including a clear margin
    # around the steps at the side door and the large existing trees.
    for x, a, b0 in (
        (-396.341, -665, -657.3),
        (-396.4, -623.74, -609.46),
        (-364.786, -664.31, -656.9),
        (-364.81, -624.53, -609.6),
    ):
        row([(x, a), (x + 0.055, b0)], 0.746, 0.701)
    for x in (-394.04, -367):
        for a, b0 in ((-655.42, -646.91), (-645.74, -637.84), (-632.56, -626.57)):
            row([(x, a), (x, b0)], 0.95, 0.827, lime=x < -380)
    for a, b0 in ((-394.68, -387.29), (-386.07, -376.54), (-375.04, -366.24)):
        row([(a, -608.438), (b0, -608.43)], 0.51, 0.634)
    for x, n, r in (
        (-395.66, -637.41, 1.43),
        (-394.86, -635.62, 1.24),
        (-396.04, -635.84, 1.32),
        (-366.03, -655.11, 1.51),
        (-365.18, -653.93, 1.18),
        (-366.54, -628.98, 1.41),
    ):
        cycad(plants, x, n, ground(x, n) + 0.03, r)


def front_details(b, m, lights):
    """Plaque beside the east pier, recessed square lights and low uplights."""
    x0, y, x1, _ = b['bounds']
    cx = (x0 + x1) / 2 + 0.3
    for j in (-3, -1, 1, 3):
        x = cx + j * 1.598
        m.box(x, y + 1.28, TOP + 10.238, 0.91, 0.89, 0.056, '938e80')
        lights.box(x, y + 1.28, TOP + 10.202, 0.75, 0.737, 0.043, 'ffeac1')
    for side in (-1, 1):
        x = cx + side * 8.115
        m.box(x, y + 0.46, TOP + 0.049, 0.344, 0.224, 0.103, '494a44')
        m.box(x, y + 0.46, TOP + 0.177, 0.273, 0.162, 0.147, '615f52')
        lights.box(x, y + 0.46, TOP + 0.257, 0.234, 0.113, 0.019, 'fae0aa')
    x = cx + 8.136
    m.box(x, y + 1.905, TOP + 1.687, 0.653, 0.098, 0.458, '676665')
    m.box(x, y + 1.846, TOP + 1.687, 0.615, 0.033, 0.421, 'a09b8d')
    for side in (-1, 1):
        for d in (-0.158, 0.158):
            m.box(
                x + side * 0.264,
                y + 1.821,
                TOP + 1.687 + d,
                0.016,
                0.021,
                0.016,
                '675645',
            )
    # The text in the distant reference cannot be read. Keep the engraved
    # rows in relief without assigning a name or date to the plaque.
    for k, w in enumerate((0.327, 0.461, 0.459, 0.406)):
        m.box(
            x,
            y + 1.824,
            TOP + 1.783 - 0.059 * k,
            w,
            0.015,
            0.028 if not k else 0.012,
            '5d5b59',
        )


def auditorium_court(scene, b, ground):
    from entrance_paving import hall_court

    deck, trim, metal, light = Mesh(), Mesh(), Mesh(), Mesh()
    edge = []
    apron = hall_court(scene, ground, False, west_edge=edge)
    paths(deck, trim, ground, apron)
    east_steps(b, deck, trim, metal, light, ground)
    front_details(b, metal, light)
    plants = Mesh()
    west_border(plants, edge, ground)
    borders(b, ground, plants)
    yield 'aula-beds', '苏铁、花境和绿篱', plants, 'vegetation', {}
    yield 'aula-walk', '东门石阶、环廊与庭园步道', deck, 'roads', {}
    yield 'aula-retaining', '侧门与庭园步道收边', trim, 'roads', {}
    yield 'aula-entry', '门扇、扶手和门廊', metal, 'buildings', {}
    yield 'aula-lights', '廊内灯具', light, 'buildings', {}
