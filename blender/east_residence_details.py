"""Dongyuan student residences. Dimensioned additions to the existing four shells.

East 8–10 have two dark collector fields, a light service area to the west,
and a central roof core in the available aerial. East 11 has a plain roof.
The GXU 2026 maintenance tender (ghjjc.gxu.edu.cn/info/1058/3926.htm) confirms
the group and mentions reinstating existing solar panels. Panel counts, pipes
and the side elevations are illustrative. Preserve all openings and railings.
"""

import math

from geometry import Mesh
from student_residences.east_low import ROW
from student_residences.east_low.blocks import bay_layout, opening_dimensions
from student_residences.east_low.walls import Edge, clockwise

METAL = '8d979c'
CAP = 'dddbd1'
CONCRETE = 'b4afa4'
SLATE = '484f56'


class Run:
    def __init__(self, model, edge, source):
        self.m = model
        self.e = edge
        self.p = edge.p
        self.obj = source

    def box(self, u, v, z, w, d, h, tint):
        self.m.box(*self.p(u, v, z), w, d, h, tint, self.e.angle)

    def tube(self, a, b, r, tint=METAL):
        self.m.line(self.p(*a), self.p(*b), r, tint, 6)

    def tie(self, u, z):
        """Only attach to an actual opaque pier of the authored wall."""
        e = self.e
        hit, point, _, index = self.obj.ray_cast(
            e.p(u, 0.79, z), (-e.nx, -e.ny, 0), distance=0.86
        )
        surface = self.obj.data
        if (
            not hit
            or math.dist(point, e.p(u, 0, z)) > 0.026
            or surface.materials[surface.polygons[index].material_index].name
            not in {'EastDorm_brick', 'EastDorm_band', 'EastDorm_plinth'}
        ):
            raise ValueError(('Dorm bracket misses masonry', self.obj.name, u, z))


def downpipe(run, u, z, step, terrain):
    # Clear the floor band. A shoe at the foot turns towards the turf.
    x, y, _ = run.p(u, 0.12, 0)
    foot = terrain(x, y) + 0.115
    top = z + 6 * step - 0.33
    pts = [
        (u, 0.012, top + 0.19),
        (u, 0.135, top),
        (u, 0.135, foot + 0.19),
        (u, 0.314, foot),
    ]
    for a, b in zip(pts, pts[1:]):
        run.tube(a, b, 0.069, 'ccc5b7')
    for floor in range(6):
        h = z + floor * step + 2.23
        run.tie(u, h)
        run.box(u, 0.062, h, 0.15, 0.136, 0.087, SLATE)
        run.tube((u, 0.135, h - 0.053), (u, 0.135, h + 0.053), 0.081, '767770')
    run.tube((u, 0.135, top - 0.12), (u, 0.135, top - 0.18), 0.082, CAP)


def condenser(run, u, z, flip):
    """Louvred lid, stamped fan grille, cantilever supports and service bend."""
    side = -1 if flip else 1
    for bracket in [-0.34, 0.34]:
        x = u + bracket
        run.tie(x, z - 0.302)
        run.box(x, 0.25, z - 0.317, 0.055, 0.536, 0.049, SLATE)
        run.tube((x, 0.031, z - 0.552), (x, 0.407, z - 0.337), 0.022, METAL)
    run.box(u, 0.283, z, 0.918, 0.386, 0.589, 'dad8c9')
    run.box(u, 0.285, z + 0.286, 0.954, 0.409, 0.046, 'eceadd')
    run.box(u + 0.302 * side, 0.486, z, 0.226, 0.023, 0.404, 'b7b8ab')
    for j in range(5):
        run.box(
            u + 0.30 * side, 0.504, z - 0.138 + 0.068 * j, 0.176, 0.018, 0.022, '7f8683'
        )
    x = u - 0.116 * side

    def fan(radius, depth, color, sides=16):
        run.m.face(
            [
                run.p(
                    x + radius * math.cos(-i * math.tau / sides),
                    depth,
                    z + radius * math.sin(-i * math.tau / sides),
                )
                for i in range(sides)
            ],
            color,
        )

    fan(0.25, 0.484, METAL)
    fan(0.218, 0.493, '52585a')
    for i in range(4):
        a = i * math.pi / 4
        dx, dy = 0.218 * math.cos(a), 0.218 * math.sin(a)
        run.m.face(
            [
                run.p(x + dx * end - dy * offset, 0.507, z + dy * end + dx * offset)
                for end, offset in [(-1, -0.04), (-1, 0.04), (1, 0.04), (1, -0.04)]
            ],
            CONCRETE,
        )
    fan(0.074, 0.514, CAP, 10)
    run.tube(
        (u + 0.432 * side, 0.21, z - 0.1),
        (u + 0.556 * side, 0.12, z - 0.18),
        0.028,
        CAP,
    )
    run.tube(
        (u + 0.556 * side, 0.12, z - 0.18),
        (u + 0.556 * side, 0.004, z - 0.338),
        0.028,
        CAP,
    )


def openings(run, number, z, step, ground):
    e = run.e
    if e.ny > 0.7:
        mode = 'balconies'
    elif e.ny < -0.7:
        mode = 'gallery' if e.length > 14 else 'stair'
    else:
        return
    if mode == 'balconies':
        slots = bay_layout(e, mode, 2)
        for index, (a, b, _) in enumerate(slots):
            if not index:
                continue
            if index % 2 == 1:
                downpipe(run, a, z, step, ground)
            else:
                for level in range(1, 6):
                    if (index + level + number) % 6:
                        condenser(run, a, z + level * step + 1.14, level % 2)
    elif mode == 'stair':
        for u in (0.46, e.length - 0.46):
            downpipe(run, u, z, step, ground)
    # Match the wall generator's individual bay splits on all six floors.
    for floor in range(6):
        for i, (a, b, open_gallery) in enumerate(bay_layout(e, mode, floor)):
            if open_gallery or (floor and mode == 'balconies' and i % 2 == 0):
                continue
            ratio, lo, head = opening_dimensions(mode, False, False, False)
            width = ratio * (b - a)
            x = (a + b) / 2
            sill = z + floor * step + lo
            run.tie(x, sill - 0.052)
            run.box(x, 0.079, sill - 0.053, width + 0.196, 0.193, 0.102, CONCRETE)
            if not floor:
                top = z + step - head
                n = max(4, round(width / 0.175))
                for j in range(n + 1):
                    u = x + width * (j / n - 0.5)
                    run.box(u, 0.068, (sill + top) / 2, 0.022, 0.024, top - sill, SLATE)
                for h in (sill + 0.165, top - 0.206):
                    run.box(x, 0.068, h, width + 0.055, 0.044, 0.034, METAL)


def collectors(run, z, seats):
    # Highest edge to the north. The low cylinders spanning the panel bank
    # are headers. Modelled only where the oblique overhead shows dark fields.
    for x0, count in [(1.6, 7), (29.3, 11)]:
        for j in range(3):
            rear = -1.02 - j * 2.49
            width = count * 1.327
            front = rear - 1.91
            for k in range(count + 1):
                x = x0 + k * 1.327
                for a, v, height in [
                    (x, rear - 0.099, 0.913),
                    (x, front + 0.099, 0.36),
                ]:
                    run.box(a, v, z + 0.092, 0.205, 0.327, 0.214, CONCRETE)
                    run.box(a, v, z + height / 2, 0.065, 0.064, height, METAL)
                    seats.append([round(t, 4) for t in run.p(a, v, z)])
                run.tube((x, front, z + 0.296), (x, rear, z + 0.918), 0.033, METAL)
                if not k:
                    continue
                for inset, lift, tint in [
                    (0, 0, '939b9d'),
                    (0.047, 0.014, '384b58' if (k + j) % 3 else '40515a'),
                ]:
                    run.m.face(
                        [
                            run.p(x + du, v, z + 0.31 + lift + (v - front) * 0.325)
                            for du, v in [
                                (-1.325 + inset, front + inset),
                                (-inset, front + inset),
                                (-inset, rear - inset),
                                (-1.325 + inset, rear - inset),
                            ]
                        ],
                        tint,
                    )
            run.tube(
                (x0 - 0.06, rear, z + 0.95),
                (x0 + width + 0.065, rear, z + 0.95),
                0.063,
                'c5cbc8',
            )
    for x in (13.6, 16.3):
        run.box(x, -4.2, z + 0.092, 2.27, 4.1, 0.205, CONCRETE)
        seats.extend(
            [
                [round(t, 4) for t in run.p(x + i, -4.2 + j, z)]
                for i in (-1, 1)
                for j in (-1.9, 1.9)
            ]
        )
        for y in (-3.04, -5.36):
            run.box(x, y, z + 0.66, 1.49, 1.52, 1.005, 'bcbbb0')
            run.box(x, y, z + 1.177, 1.55, 1.58, 0.065, 'e3e0d6')
            for sign in (-1, 1):
                run.box(x, y + sign * 0.768, z + 0.693, 1.27, 0.028, 0.616, '697478')
            run.m.cylinder(*run.p(x, y, z + 1.221), 0.617, 0.062, '727d80', 14)
            for dx in (-0.4, -0.2, 0, 0.2, 0.4):
                run.box(
                    x + dx,
                    y,
                    z + 1.258,
                    0.046,
                    2 * math.sqrt(0.617**2 - dx**2),
                    0.031,
                    'a6b0b0',
                )
        for dx in (-0.184, 0.184):
            run.tube((x + dx, -5.5, z + 0.39), (x + dx, -6.96, z + 0.39), 0.057, CAP)
            run.tube(
                (x + dx, -6.96, z + 0.39), (x + dx, -6.96, z + 0.025), 0.057, SLATE
            )


def residences(scene, buildings, ground):
    byid = {o.get('featureId'): o for o in scene.objects if o.get('featureId') in ROW}
    for b in buildings:
        key = b['id']
        if key not in ROW:
            continue
        source = byid[key]
        number = int(key[-3:]) - 471
        ring = clockwise(b['polygons'][0][0])
        edges = [Edge(a, b) for a, b in zip(ring, ring[1:] + ring[:1])]
        roof = next(edge for edge in edges if edge.length > 41 and edge.ny > 0.7)
        z = b['elevation']
        model = Mesh()
        mid = (min(x for x, y in ring) + max(x for x, y in ring)) / 2
        for wall in edges:
            wall.end_at_start = abs(wall.a[0] - mid) > abs(
                wall.p(wall.length, 0, 0)[0] - mid
            )
            openings(Run(model, wall, source), number, z, b['height'] / 6, ground)
        profile = Run(model, roof, source)
        seats = []
        # Stair hood within the central projection.
        top = z + b['height']
        profile.box(23.2, -5.48, top + 0.97, 8.93, 6.45, 1.96, 'a8a194')
        profile.box(23.2, -5.48, top + 1.987, 9.27, 6.82, 0.205, '858782')
        for j in range(4):
            profile.box(23.2, -2.225, top + 0.91 + 0.19 * j, 5, 0.065, 0.092, SLATE)
        seats.extend(
            [
                [round(t, 4) for t in profile.p(23.2 + i, -5.48 + j, top)]
                for i in (-4.4, 0, 4.4)
                for j in (-3.21, 0, 3.21)
            ]
        )
        if number != 11:
            collectors(profile, top, seats)
        for point in seats:
            x, y, h = point
            hit, pt, _, i = source.ray_cast((x, y, h + 3), (0, 0, -1))
            if (
                not hit
                or abs(pt.z - h) > 0.013
                or source.data.materials[source.data.polygons[i].material_index].name
                != 'EastDorm_roof'
            ):
                raise ValueError(('Missing roof support', key, point))
        yield b, model, seats
