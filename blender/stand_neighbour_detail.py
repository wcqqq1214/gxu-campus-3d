"""West track neighbours. Dimensions in local east/north metres, Z above building datum."""

from math import atan2, cos, hypot, pi, sin

from geometry import Mesh
from stand_neighbour_footing import footing

CANOPY = 'way/957503104'
BASKETBALL = 'way/948683814'
IDS = {CANOPY, BASKETBALL}


def slab(mesh, x, y, w, d, height, mat):
    mesh.face(
        [
            (x - w / 2, y - d / 2, height),
            (x + w / 2, y - d / 2, height),
            (x + w / 2, y + d / 2, height),
            (x - w / 2, y + d / 2, height),
        ],
        mat,
    )


def roof_point(u, v, width, depth):
    # Three longitudinal fields and ten transverse panels visible in the orthophoto.
    spans = (0, 5 / 14, 9 / 14, 1)
    lo, hi = next((a, b) for a, b in zip(spans, spans[1:]) if u <= b + 1e-8)
    arch = sin(pi * (u - lo) / (hi - lo))
    phase = (14 * u) % 1
    scallop_x = 4 * phase * (1 - phase)
    scallop_y = sin(pi * 10 * v) ** 2
    x = (u - 0.5) * (width + 1.2) + (2 * u - 1) * 0.60 * scallop_y
    y = (v - 0.5) * (depth + 0.8) + (2 * v - 1) * 0.52 * scallop_x
    # The north-side photograph sees small transverse arches at the leading edge.
    # Longitudinal divisions read as seams overhead; avoid three full-span vaults.
    return x, y, 7.40 + 0.42 * arch + 1.08 * scallop_y + 0.96 * scallop_x


def tennis(width, depth, C, detail):
    m = Mesh()
    deck = Mesh()
    deck.box(0, 0, -0.14, width, depth, 0.72, C['courtGreen'])

    def crossfall(x):
        return 0.90 * (x / width + 0.5)

    deck.v = [(x, y, h + (crossfall(x) if h > 0 else 0)) for x, y, h in deck.v]
    m.add_part('网球棚 · 场台与边缘', deck)
    if detail:
        court = Mesh()
        for x in (-width / 3, 0, width / 3):
            for y in (-depth / 4, depth / 4):
                # Six regulation-sized playing rectangles are a layout estimate.
                for dx in (-5.485, -4.115, 4.115, 5.485):
                    slab(court, x + dx, y, 0.055, 23.77, 0.229, C['white'])
                for dy, w in [
                    (-11.885, 10.97),
                    (-6.40, 8.23),
                    (6.40, 8.23),
                    (11.885, 10.97),
                ]:
                    slab(court, x, y + dy, w, 0.055, 0.231, C['white'])
                slab(court, x, y, 0.055, 12.80, 0.230, C['white'])
                for dx in (-6.4, 6.4):
                    court.cylinder(x + dx, y, 0.75, 0.047, 1.06, C['metal'])
                for side in (-1, 1):
                    court.line(
                        (x, y, 1.13), (x + side * 6.4, y, 1.27), 0.028, C['white']
                    )
                    court.face(
                        [
                            (x, y - 0.016, 0.3),
                            (x + side * 6.4, y - 0.016, 0.3),
                            (x + side * 6.4, y - 0.016, 1.24),
                            (x, y - 0.016, 1.10),
                        ][::side],
                        C['dark'],
                    )
        court.v = [(x, y, z + crossfall(x)) for x, y, z in court.v]
        m.add_part('网球棚 · 估算场线与网柱', court)
    skin = Mesh()
    nx, ny = (56, 40) if detail else (28, 20)
    for i in range(nx):
        for j in range(ny):
            coords = [
                roof_point(a / nx, b / ny, width, depth)
                for a, b in [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            ]
            triangles = ((0, 1, 2), (0, 2, 3))
            # Only the two distant silhouette edges need four chords per arch.
            if not detail and j in (0, ny - 1):
                coords.append(
                    roof_point((i + 0.5) / nx, float(j == ny - 1), width, depth)
                )
                triangles = (
                    ((0, 4, 3), (4, 1, 2), (4, 2, 3))
                    if j == 0
                    else ((0, 1, 4), (1, 2, 4), (0, 4, 3))
                )
            for indices in triangles:
                skin.face([coords[k] for k in indices], C['white'])
            # Keep the near eave thickness. The far white membrane is double-sided.
            if not detail:
                continue
            underside = [(x, y, z - 0.085) for x, y, z in coords]
            for indices in ((2, 1, 0), (3, 2, 0)):
                skin.face([underside[k] for k in indices], C['white'])
            for edge, on_edge in enumerate((j == 0, i == nx - 1, j == ny - 1, i == 0)):
                if on_edge:
                    a, b = coords[edge], coords[(edge + 1) % 4]
                    skin.face(
                        [(*a[:2], a[2] - 0.085), (*b[:2], b[2] - 0.085), b, a],
                        C['white'],
                    )
    m.add_part('网球棚 · 三带分格白色膜面与波边', skin)
    framing = Mesh()
    for j in range(11):
        v = j / 10
        if not detail and j not in (0, 2, 5, 8, 10):
            continue
        for u in (0, 5 / 14, 9 / 14, 1):
            x, y, h = roof_point(u, v, width, depth)
            # Keep perimeter posts just inside the floor edge.
            x *= 0.975
            y *= 0.98
            base = 0.22 + crossfall(x)
            # Two jamb posts and a lintel carry the middle west truss across
            # the screen opening. The column line is visible; spacing is estimated.
            gate = u == 0 and j == 5
            for post_y in (y - 2.15, y + 2.15) if gate else (y,):
                framing.box(
                    x,
                    post_y,
                    (h - 0.36 + base) / 2,
                    0.19,
                    0.19,
                    h - 0.36 - base,
                    C['metal'],
                )
            if gate:
                framing.box(x, y, h - 0.43, 0.19, 4.49, 0.19, C['metal'])
            attachment = roof_point(u, v, width, depth)
            framing.line(
                (x, y, h - 0.48),
                (attachment[0], attachment[1], h - 0.07),
                0.083,
                C['metal'],
                5,
            )
        if not detail:
            continue
        for i in range(56):

            def chord(k, dz):
                x, y, z = roof_point(k / 56, v, width, depth)
                return x, y * 0.994, z + dz

            framing.line(chord(i, -0.18), chord(i + 1, -0.18), 0.077, C['metal'], 5)
            framing.line(chord(i, -0.65), chord(i + 1, -0.65), 0.059, C['metal'], 5)
            framing.line(
                chord(i, -0.65 if i % 2 == 0 else -0.18),
                chord(i + 1, -0.18 if i % 2 == 0 else -0.65),
                0.034,
                C['metal'],
                5,
            )
    if detail:
        # Longitudinal purlins give the open canopy depth from the courtside camera.
        for i in range(15):
            for j in range(20):
                a = roof_point(i / 14, j / 20, width, depth)
                b = roof_point(i / 14, (j + 1) / 20, width, depth)
                framing.line(
                    (*a[:2], a[2] - 0.18), (*b[:2], b[2] - 0.18), 0.052, C['metal'], 4
                )
    m.add_part('网球棚 · 开敞钢柱与弧形桁架', framing)
    if detail:
        screen = Mesh()
        # The north courtside photograph shows a dark screen with open space above.
        for y in (-depth / 2 + 0.45, depth / 2 - 0.45):
            screen.box(0, y, 1.43, width - 0.85, 0.055, 2.42, C['dark'])
        for side in (-1, 1):
            x = side * (width / 2 - 0.45)
            for sign in (-1, 1):
                gap = 2.05 if side == -1 else 0.06
                length = depth / 2 - 0.46 - gap
                screen.box(
                    x, sign * (gap + length / 2), 1.43, 0.055, length, 2.42, C['dark']
                )
        screen.v = [(x, y, z + crossfall(x)) for x, y, z in screen.v]
        m.add_part('网球棚 · 场边挡网与西侧留口', screen)
    return m


def basketball(width, depth, C, detail, door, opening):
    m = Mesh()
    walls = Mesh()
    # Split the shell at the observed paint line. Close both gables under the ridge.
    for y, side in ((-depth / 2, 1), (depth / 2, -1)):
        for bottom, top, material in ((-0.50, 3.10, 'red'), (3.10, 8.10, 'white')):
            runs = [(-width / 2, width / 2, bottom)]
            if side == 1 and bottom < 0:
                runs = [
                    (-width / 2, door - opening / 2, bottom),
                    (door + opening / 2, width / 2, bottom),
                    (door - opening / 2, door + opening / 2, 2.85),
                ]
            for lo, hi, base in runs:
                walls.face(
                    [(lo, y, base), (hi, y, base), (hi, y, top), (lo, y, top)][::side],
                    C[material],
                )
    for side in (-1, 1):
        x = side * width / 2
        for bottom, top, material in ((-0.50, 3.10, 'red'), (3.10, 8.10, 'white')):
            walls.face(
                [
                    (x, -depth / 2, bottom),
                    (x, depth / 2, bottom),
                    (x, depth / 2, top),
                    (x, -depth / 2, top),
                ][::side],
                C[material],
            )
        walls.face(
            [(x, -depth / 2, 8.10), (x, depth / 2, 8.10), (x, 0, 11.45)][::side],
            C['white'],
        )
    m.add_part('篮球馆 · 下红上浅墙与端山', walls)
    roof = Mesh()
    for side in (-1, 1):
        end = side * (depth / 2 + 0.52)
        outline = [
            (-width / 2 - 0.48, 0, 11.67),
            (width / 2 + 0.48, 0, 11.67),
            (width / 2 + 0.48, end, 8.18),
            (-width / 2 - 0.48, end, 8.18),
        ][::side]
        roof.face(outline, C['white'])
        roof.face([(x, y, h - 0.14) for x, y, h in reversed(outline)], C['white'])
        for a, b in zip(outline, outline[1:] + outline[:1]):
            if a[1] == b[1] == 0:
                continue
            roof.face([(*a[:2], a[2] - 0.14), (*b[:2], b[2] - 0.14), b, a], C['metal'])
    m.add_part('篮球馆 · 东西正脊双坡屋盖与薄檐', roof)
    south = Mesh()
    bay = width / 11
    y = -depth / 2
    for j in range(11):
        x = (j - 5) * bay
        # A shallow faceted bay projects below the high windows in the street sequence.
        front = y - 0.27
        corners = [
            (x - bay / 2, y - 0.01),
            (x - bay * 0.37, front),
            (x + bay * 0.37, front),
            (x + bay / 2, y - 0.01),
        ]
        for a, b in zip(corners, corners[1:]):
            south.face([(*a, 3.10), (*b, 3.10), (*b, 5.55), (*a, 5.55)], C['white'])
            south.face([(*a, 5.55), (*b, 5.55), (*b, 7.95), (*a, 7.95)], C['glass'])
        if j != 10:
            south.box(x, y - 0.05, 1.52, 1.22, 0.11, 1.22, C['dark'])
        south.box(x, front - 0.017, 4.52, bay * 0.58, 0.043, 0.63, C['dark'])
        if detail:
            if j != 10:
                south.box(x, y - 0.12, 0.85, 1.42, 0.25, 0.13, C['red'])
            for z in (5.64, 6.41, 7.19, 7.90):
                south.box(x, front - 0.015, z, bay * 0.74, 0.065, 0.057, C['metal'])
            for dx in (-0.37, -0.12, 0.12, 0.37):
                south.box(
                    x + dx * bay, front - 0.016, 6.75, 0.055, 0.058, 2.36, C['metal']
                )
            for z in (1.17, 1.46, 1.76) if j != 10 else ():
                south.box(x, y - 0.11, z, 1.20, 0.033, 0.032, C['metal'])
            for dx in (-0.21, 0.21) if j != 10 else ():
                south.box(x + dx, y - 0.11, 1.52, 0.032, 0.034, 1.20, C['metal'])
            for z in (4.33, 4.49, 4.65):
                south.box(x, front - 0.046, z, bay * 0.56, 0.032, 0.034, C['metal'])
    m.add_part('篮球馆 · 南街下窗、折面腰带与高窗', south)
    entry = Mesh()
    # Shallow recessed access at the photographed east end. Open shutter is an estimate.
    x = door
    for side in (-1, 1):
        entry.box(
            x + side * (opening / 2 + 0.03), y + 1.55, 1.53, 0.06, 3.10, 2.65, C['red']
        )
    entry.box(x, y + 1.55, 2.89, opening + 0.07, 3.1, 0.08, C['white'])
    # The thin threshold mat overlaps the continuous wooden floor underneath.
    slab(entry, x, y + 1.615, opening + 0.05, 2.97, 0.222, C['dark'])
    entry.box(x, y + 0.10, 2.60, opening - 0.02, 0.11, 0.48, C['metal'])
    if detail:
        for k in range(6):
            entry.box(
                x, y + 0.034, 2.40 + k * 0.077, opening - 0.02, 0.023, 0.021, C['dark']
            )
    m.add_part('篮球馆 · 东端推定通口、卷帘与凹廊', entry)
    # Keep the playing floor level above the high north terrain. An estimated
    # side aisle rises from the photographed recess, outside the playing area.
    floor = Mesh()
    west, east = -width / 2, width / 2
    back, split = depth / 2, door - opening / 2 - 0.12
    level, threshold = 1.04, 0.217
    foot, crest = y + 3.10, y + 16.5
    # Identical edge vertices keep the two strips watertight on the Draco grid.
    for front, end, z0, z1 in [
        (y, foot, threshold, threshold),
        (foot, crest, threshold, level),
        (crest, back, level, level),
    ]:
        floor.face(
            [
                (west, front, level),
                (split, front, level),
                (split, end, level),
                (west, end, level),
            ],
            C['wood'],
        )
        floor.face(
            [(split, front, z0), (east, front, z0), (east, end, z1), (split, end, z1)],
            C['wood'],
        )
        if z0 < level:
            edge = [(split, front, z0), (split, end, z1)]
            if z1 < level:
                edge.append((split, end, level))
            floor.face([*edge, (split, front, level)], C['wood'])
    m.add_part('篮球馆 · 水平木地板与东侧通道', floor)
    return m


def hall(building, z, C, detail):
    north = building['id'] == CANOPY
    ring = building['polygons'][0][0]
    a, b = (ring[3], ring[2]) if north else (ring[0], ring[3])
    angle = atan2(b[1] - a[1], b[0] - a[0])
    width = hypot(b[0] - a[0], b[1] - a[1])
    depth = hypot(
        ring[2 if north else 1][0] - ring[1 if north else 0][0],
        ring[2 if north else 1][1] - ring[1 if north else 0][1],
    )
    e = building['form']['entrances'][0]
    door = (
        (e['center'][0] - a[0]) * cos(angle)
        + (e['center'][1] - a[1]) * sin(angle)
        - width / 2
    )
    mesh = (
        tennis(width, depth, C, detail)
        if north
        else basketball(width, depth, C, detail, door, e['width'])
    )
    mesh.v = [
        (
            (a[0] + b[0]) / 2 + x * cos(angle) - (y + depth / 2) * sin(angle),
            (a[1] + b[1]) / 2 + x * sin(angle) + (y + depth / 2) * cos(angle),
            z + h,
        )
        for x, y, h in mesh.v
    ]
    angle = pi * e['bearing'] / 180
    nx, ny = sin(angle), cos(angle)
    x, y = e['center']
    landing = Mesh()
    # Identical two landing slabs from shared_form, on the already installed footing.
    for off, h, w, d, t in ((0.65, 0.12, 1.2, 1.6, 0.20), (0.9, 0.035, 1.6, 2, 0.08)):
        landing.box(
            x + off * nx, y + off * ny, z + h, e['width'] + w, d, t, C['stone'], -angle
        )
    mesh.add_part('西侧原平台' if north else '东端通口平台', landing)
    return mesh


def build(b, z, C, detail):
    mesh = hall(b, z, C, detail)
    mesh.add_part('邻楼基础与入口接地', site_footing(b, z, C))
    return mesh


def site_footing(b, z, C):
    mesh = footing(b, z, C)
    if b['id'] == BASKETBALL:
        # A fourth tread accounts for the lower street at the relocated approach.
        e = b['form']['entrances'][0]
        angle = pi * e['bearing'] / 180
        x, y = e['center']
        nx, ny = sin(angle), cos(angle)
        top = z + 0.075 - 4 * 0.14
        bottom = z - 1.15
        mesh.box(
            x + 2.95 * nx,
            y + 2.95 * ny,
            (top + bottom) / 2,
            2.75,
            0.30,
            top - bottom,
            C['stone'],
            -angle,
        )
    return mesh
