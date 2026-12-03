"""Open reading galleries and stone court registered to the official library scan."""

import math
from bisect import bisect_right
from pathlib import Path

import bpy

from geometry import MATERIALS, Mesh, material


def court_boundary(a, b, court):
    """Section cuts can split a measured facade between several existing wings."""
    for p, q in zip(court['shellRing'], court['shellRing'][1:]):
        axis = 0 if p[0] == q[0] else 1
        other = 1 - axis
        low, high = sorted((p[other], q[other]))
        if all(
            abs(v[axis] - p[axis]) < 1e-5 and low - 1e-5 <= v[other] <= high + 1e-5
            for v in (a, b)
        ):
            return True
    return False


def finishes(colors):
    for name, color in [
        ('courtStoneSlab', (0.57, 0.54, 0.48)),
        ('courtGuardGlass', (0.55, 0.69, 0.66)),
    ]:
        if name in colors:
            continue
        colors[name] = material(
            name, color, 0.78 if name != 'courtGuardGlass' else 0.24
        )
        if name == 'courtStoneSlab':
            mat = MATERIALS[colors[name]]
            image = bpy.data.images.load(
                str(Path(__file__).with_name('textures') / 'library-court-stone.png'),
                check_existing=True,
            )
            image.pack()
            node = mat.node_tree.nodes.new('ShaderNodeTexImage')
            node.image = image
            mat.node_tree.links.new(
                node.outputs['Color'],
                mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'],
            )
        if name == 'courtGuardGlass':
            mat = MATERIALS[colors[name]]
            mat.diffuse_color = (*color, 0.24)
            mat.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.24


def interpolated(axis, values, at):
    if at <= axis[0]:
        return values[0]
    if at >= axis[-1]:
        return values[-1]
    i = bisect_right(axis, at) - 1
    fraction = (at - axis[i]) / (axis[i + 1] - axis[i])
    return values[i] + fraction * (values[i + 1] - values[i])


def stone_height(court, x, y):
    rows = court['floorSections']
    heights = [interpolated(court['floorX'], row['heights'], x) for row in rows]
    return interpolated([row['y'] for row in rows], heights, y)


def stone_floor(mesh, ring, z, court, colors):
    (left, south), (right, _), (_, step), (shoulder, _), (_, north) = ring[:5]
    for x0, x1, y0 in ((left, right, south), (right, shoulder, step)):
        xs = [x0, *(x for x in court['floorX'] if x0 < x < x1), x1]
        ys = sorted(
            {
                y0,
                north,
                *(
                    y
                    for y in [step, *(r['y'] for r in court['floorSections'])]
                    if y0 < y < north
                ),
            }
        )
        for a, b in zip(xs, xs[1:]):
            for c, d in zip(ys, ys[1:]):
                points = [(a, c), (b, c), (b, d), (a, d)]
                mesh.face(
                    [(x, y, z + stone_height(court, x, y)) for x, y in points],
                    colors['courtStoneSlab'],
                    uvs=[(x / 2.72, y / 2.20) for x, y in points],
                )


def library_court(court, z, colors, detail, cap, north_roof):
    mesh = Mesh()
    finishes(colors)
    ring = court['shellRing']
    (left, south), (right, _), (_, shoulder_y), (shoulder, _), (_, north) = ring[:5]
    north_face = court['northGlassY']
    mid = (left + right) / 2
    width = right - left
    floors = court['galleries']
    stone_floor(mesh, ring, z, court, colors)

    def block(x, y, h, w, d, dz, mat):
        mesh.box(x, y, z + h, w, d, dz, colors[mat])

    def along_x(x0, x1, y, low, high, mat, facing=1):
        verts = [
            (x0, y, z + low),
            (x0, y, z + high),
            (x1, y, z + high),
            (x1, y, z + low),
        ]
        mesh.face(verts if facing > 0 else verts[::-1], colors[mat])

    def slab(x, y, length, depth, floor, across, thickness):
        # Finite slab thickness, clear air above the handrail and below the next floor.
        w, d = (length, depth) if across else (depth, length)
        block(x, y, floor - thickness / 2, w, d, thickness, 'libraryTrim')

    def guard(x0, y0, x1, y1, floor):
        length = math.hypot(x1 - x0, y1 - y0)
        dx, dy = (x1 - x0) / length, (y1 - y0) / length
        sections = max(1, round(length / (1.85 if detail else 3.6)))
        pane_count = sections if detail else 1
        for i in range(pane_count):
            p, q = (
                length * i / pane_count + 0.014,
                length * (i + 1) / pane_count - 0.014,
            )
            mesh.face(
                [
                    (x0 + dx * p, y0 + dy * p, z + floor + 0.08),
                    (x0 + dx * q, y0 + dy * q, z + floor + 0.08),
                    (x0 + dx * q, y0 + dy * q, z + floor + 1.04),
                    (x0 + dx * p, y0 + dy * p, z + floor + 1.04),
                ],
                colors['courtGuardGlass'],
            )
        for i in range(sections + 1):
            x, y = x0 + dx * length * i / sections, y0 + dy * length * i / sections
            if detail:
                block(x, y, floor + 0.56, 0.062, 0.062, 1.12, 'libraryMullion')
            else:
                across = 0.047
                mesh.face(
                    [
                        (x - dx * across, y - dy * across, z + floor),
                        (x + dx * across, y + dy * across, z + floor),
                        (x + dx * across, y + dy * across, z + floor + 1.1),
                        (x - dx * across, y - dy * across, z + floor + 1.1),
                    ],
                    colors['libraryMullion'],
                )
        if detail:
            mesh.box(
                (x0 + x1) / 2,
                (y0 + y1) / 2,
                z + floor + 1.09,
                length,
                0.075,
                0.075,
                colors['metal'],
                math.atan2(dy, dx),
            )
        else:
            mesh.face(
                [
                    (x0 - dy * 0.05, y0 + dx * 0.05, z + floor + 1.12),
                    (x1 - dy * 0.05, y1 + dx * 0.05, z + floor + 1.12),
                    (x1 + dy * 0.05, y1 - dx * 0.05, z + floor + 1.12),
                    (x0 + dy * 0.05, y0 - dx * 0.05, z + floor + 1.12),
                ][::-1],
                colors['metal'],
            )

    def glass_wall(x0, x1, y, low, high, facing, mat):
        along_x(x0, x1, y, low, high, mat, facing)
        count = max(1, round((x1 - x0) / (1.58 if detail else 3.05)))
        for j in range(count + 1):
            x = x0 + (x1 - x0) * j / count
            along_x(
                x - 0.038,
                x + 0.038,
                y + 0.065 * facing,
                low,
                high,
                'libraryMullion',
                facing,
            )
        transom = low + (high - low) * 0.71
        along_x(
            x0,
            x1,
            y + 0.075 * facing,
            transom - 0.04,
            transom + 0.04,
            'libraryMullion',
            facing,
        )

    def doors(y, floor, top, facing):
        clear, lintel = 4.2, court['doorLintel']
        glass_wall(left, mid - clear / 2, y, floor, top, facing, 'libraryNorthGlazing')
        glass_wall(mid + clear / 2, right, y, floor, top, facing, 'libraryNorthGlazing')
        glass_wall(
            mid - clear / 2, mid + clear / 2, y, lintel, top, facing, 'libraryRibbon'
        )
        portal = y + 0.06 * facing
        for sign in (-1, 1):
            block(
                mid + sign * (clear + 0.25) / 2,
                portal,
                (floor + lintel) / 2,
                0.25,
                0.24,
                lintel - floor,
                'libraryStone',
            )
        block(mid, portal, lintel + 0.14, clear + 0.50, 0.24, 0.28, 'libraryStone')
        # Recessed shadow behind four glazed swing leaves; no filled tile panel at the threshold.
        rear = y - 1.30 * facing
        along_x(
            mid - clear / 2,
            mid + clear / 2,
            rear,
            floor,
            lintel,
            'libraryRibbon',
            facing,
        )
        for side in (-1, 1):
            block(
                mid + side * (clear + 0.10) / 2,
                (rear + y) / 2,
                (floor + lintel) / 2,
                0.11,
                abs(rear - y),
                lintel - floor,
                'libraryStone',
            )
        block(
            mid,
            (rear + y) / 2,
            lintel + 0.05,
            clear,
            abs(rear - y),
            0.10,
            'libraryTrim',
        )
        for j in range(4):
            x = mid - clear / 2 + (j + 0.5) * clear / 4
            along_x(
                x - clear / 8 + 0.025,
                x + clear / 8 - 0.025,
                portal,
                floor + 0.02,
                lintel - 0.04,
                'courtGuardGlass',
                facing,
            )
            if detail:
                block(
                    x + 0.30,
                    portal + 0.09 * facing,
                    floor + 1.17,
                    0.045,
                    0.06,
                    0.54,
                    'metal',
                )

    south_floor = stone_height(court, mid, court['southDoorY'])
    north_floor = stone_height(court, mid, court['northDoorY'])
    doors(court['southDoorY'], south_floor, floors[0]['soffit'], 1)
    doors(court['northDoorY'], north_floor, floors[0]['soffit'], -1)
    # The full-height entrance piers flank the frame in the floor-one panorama.
    entry_h = floors[0]['soffit'] - south_floor
    for side in (-1, 1):
        mesh.cylinder(
            mid + side * 3.14,
            court['southDoorY'] + 0.28,
            z + south_floor + entry_h / 2,
            0.36,
            entry_h,
            colors['libraryStone'],
            16 if detail else 10,
        )
    for row in floors[:5]:
        for x, sign in ((left, 1), (shoulder, -1)):
            cy = north - 2.45
            low = row['floor'] + 0.86
            mesh.face(
                [
                    (x + sign * 0.04, cy - 0.33, z + low),
                    (x + sign * 0.04, cy + 0.33, z + low),
                    (x + sign * 0.04, cy + 0.33, z + low + 1.85),
                    (x + sign * 0.04, cy - 0.33, z + low + 1.85),
                ][::sign],
                colors['libraryRibbon'],
            )
    # The north reading block has a vertical glazed face opposite the open south gallery.
    glass_w = 22.4
    for a, b in ((left, mid - glass_w / 2), (mid + glass_w / 2, shoulder)):
        along_x(a, b, north_face, north_floor, north_roof, 'libraryTile', -1)
        for row in floors[:5]:
            cx = (a + b) / 2
            along_x(
                cx - 0.52,
                cx + 0.52,
                north_face - 0.035,
                row['floor'] + 0.85,
                row['floor'] + 2.35,
                'libraryRibbon',
                -1,
            )
    for i, row in enumerate(floors[:5]):
        level = row['floor']
        top = floors[i + 1]['floor'] if i < 4 else north_roof
        glass_wall(
            mid - glass_w / 2,
            mid + glass_w / 2,
            north_face - 0.04,
            level - 0.32,
            top - 0.33,
            -1,
            'libraryNorthGlazing',
        )
        block(mid, north_face - 0.08, level - 0.39, glass_w, 0.18, 0.20, 'libraryTrim')

    slab(
        (left + shoulder) / 2,
        (north + north_face) / 2,
        shoulder - left,
        north - north_face,
        north_roof,
        True,
        0.40,
    )
    block(
        mid,
        north_face - 0.83,
        floors[0]['soffit'] - 0.15,
        glass_w,
        1.7,
        0.09,
        'librarySkylight',
    )
    for j in range(9):
        block(
            mid + (j - 4) * glass_w / 9,
            north_face - 0.79,
            floors[0]['soffit'] - 0.22,
            0.07,
            1.65,
            0.11,
            'libraryTrim',
        )
    stair_turn_y = floors[0]['edgeY'] + 3.7
    landing_y = stair_turn_y - 0.70
    landing_depth = 1.42
    for i, row in enumerate(floors):
        level, edge, rear = row['floor'], row['edgeY'], row['glassY']
        top = floors[i + 1]['soffit'] if i + 1 < len(floors) else court['topSoffit']
        slab(
            mid,
            (edge + south) / 2,
            width,
            edge - south,
            level,
            True,
            level - row['soffit'],
        )
        glass_wall(left, right, rear + 0.025, level + 0.20, top, 1, 'libraryRibbon')
        block(mid, rear + 0.01, level + 0.11, width, 0.12, 0.22, 'libraryStone')
        guard(left, edge - 0.045, right, edge - 0.045, level)
        # Dark slatted soffits show between the pale beam and the recessed glass.
        if detail:
            for j in range(40):
                block(
                    left + (j + 0.5) * width / 40,
                    (rear + edge) / 2,
                    row['soffit'] - 0.05,
                    0.085,
                    edge - rear - 0.08,
                    0.11,
                    'libraryStone',
                )
        if level < 27:
            for side, wall in [(1, left), (-1, right)]:
                y_end = north if side == 1 else shoulder_y
                x = wall + side * 0.91
                intervals = [(edge, y_end)]
                if i == 0:
                    # Clear the whole half-landing, including the end rail post.
                    deck_end = landing_y - landing_depth / 2 - 0.10
                    intervals = [(edge, deck_end), (edge + 9.0, y_end)]
                for a, b in intervals:
                    if b - a < 0.2:
                        continue
                    slab(
                        x,
                        (a + b) / 2,
                        b - a,
                        court['sideDeckDepth'],
                        level,
                        False,
                        level - row['soffit'],
                    )
                    guard(x + side * 0.84, a, x + side * 0.84, b, level)

    slab(
        mid,
        (south + floors[-1]['edgeY']) / 2,
        width,
        floors[-1]['edgeY'] - south,
        cap,
        True,
        cap - court['topSoffit'],
    )
    # East shoulder of the measured fifth-floor lightwell.
    for row in floors:
        low = row['floor']
        high = min(low + 3.18, cap)
        glass_wall(
            right, shoulder, shoulder_y + 0.06, low + 0.62, high, 1, 'libraryRibbon'
        )
    edge = floors[0]['edgeY']
    for sign, wall in [(1, left), (-1, right)]:
        x = wall + sign * 1.85
        low = stone_height(court, x, edge + 3.7 + 4.36)
        high = floors[0]['floor']
        half = (high - low) / 2
        run, width_stair, steps = 4.36, 1.50, 15
        turn, start = stair_turn_y, stair_turn_y + run
        for lane in range(2):
            cx = x + sign * (0.5 - lane) * 1.63
            for j in range(steps):
                t = (j + 0.5) / steps
                cy = start - run * t if lane == 0 else turn + run * t
                tread = low + half * (lane + (j + 1) / steps)
                block(
                    cx,
                    cy,
                    tread - 0.17,
                    width_stair,
                    run / steps + 0.001,
                    0.34,
                    'libraryStone',
                )
            for offset in (-0.68, 0.68):
                a = (
                    cx + offset,
                    start if lane == 0 else turn,
                    z + low + lane * half + 1.0,
                )
                b = (
                    cx + offset,
                    turn if lane == 0 else start,
                    z + low + (lane + 1) * half + 1.0,
                )
                mesh.line(a, b, 0.044, colors['metal'], 6)
                for t in (0, 0.5, 1):
                    px, py, pz = (a[k] + (b[k] - a[k]) * t for k in range(3))
                    block(px, py, pz - z - 0.5, 0.05, 0.05, 1.0, 'metal')
        block(
            x, landing_y, low + half - 0.16, 3.15, landing_depth, 0.32, 'libraryStone'
        )
        upper_end = edge + 9.0
        block(
            x - sign * 0.815,
            (start + upper_end) / 2,
            high - 0.16,
            width_stair,
            upper_end - start,
            0.32,
            'libraryStone',
        )
        cy = (turn + start) / 2
        support = floors[4]['soffit']
        mesh.cylinder(
            wall + sign * 0.32,
            cy,
            z + (low + support) / 2,
            0.29,
            support - low,
            colors['libraryStone'],
            12,
        )
    return mesh
