"""Courtyard library elevations, using the mapped part-local metre frame."""

import math

from geometry import MATERIALS, Mesh, material
from library_side_gallery import side_gallery


def finishes(colors):
    # The side wings carry small pink-beige tiles. The entrance piers are
    # clad in larger, lighter panels. Neither uses a photograph as texture.
    for name, color, roughness, metallic in (
        ('libraryTile', (0.56, 0.407, 0.361), 0.82, 0.02),
        ('libraryNorthGlazing', (0.235, 0.525, 0.545), 0.28, 0.15),
        ('libraryNorthPane', (0.198, 0.442, 0.458), 0.31, 0.18),
        ('libraryCourtShutter', (0.22, 0.235, 0.158), 0.72, 0.18),
        ('libraryCourtPaving', (0.43, 0.39, 0.33), 0.90, 0.0),
        ('libraryPavingJoint', (0.30, 0.27, 0.23), 0.93, 0.0),
        ('libraryPavingKerb', (0.31, 0.31, 0.30), 0.88, 0.0),
        ('libraryPavingIron', (0.16, 0.16, 0.16), 0.70, 0.30),
        ('libraryDriveConcrete', (0.52, 0.42, 0.27), 0.92, 0.0),
        ('libraryPavingConcrete', (0.52, 0.42, 0.27), 0.92, 0.0),
        ('libraryForecourtPaving', (0.43, 0.39, 0.33), 0.90, 0.0),
        ('libraryCourtStone', (0.43, 0.33, 0.23), 0.91, 0.0),
        ('libraryRibbon', (0.105, 0.225, 0.236), 0.28, 0.30),
        ('libraryLobbyGlass', (0.019, 0.049, 0.051), 0.21, 0.25),
        ('libraryInlay', (0.40, 0.374, 0.418), 0.8, 0.04),
        ('librarySkylight', (0.48, 0.72, 0.73), 0.23, 0.10),
    ):
        if name not in colors:
            colors[name] = material(name, color, roughness, metallic)
            if name == 'librarySkylight':
                mat = MATERIALS[colors[name]]
                mat.diffuse_color = (*color, 0.43)
                mat.node_tree.nodes.get('Principled BSDF').inputs[
                    'Alpha'
                ].default_value = 0.43
    return colors


def tapered_piers(cx, face, z, C, north, detail):
    mesh = Mesh()
    stone, trim = C['libraryStone'], C['libraryTrim']
    inner, foot, head, depth, top = (
        (12.15, 22.65, 19.50, 4.6, 22.25) if north else (9.5, 19.75, 17.6, 3.52, 24.35)
    )
    outward = 1 if north else -1
    for side in (-1, 1):

        def corners(width, level):
            x0, x1 = sorted([cx + side * inner, cx + side * width])
            y0, y1 = sorted([face - outward * 0.20, face + outward * depth])
            return [
                (x0, y0, z + level),
                (x1, y0, z + level),
                (x1, y1, z + level),
                (x0, y1, z + level),
            ]

        low, high = corners(foot, 0), corners(head, top)
        mesh.face(low[::-1], stone)
        mesh.face(high, stone)
        for i in range(4):
            mesh.face([low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]], stone)
        x = cx + side * (inner + head) / 2
        width = head - inner
        front = face + outward * depth
        crown_height = 4.7 if north else 2.5
        mesh.box(
            x,
            face + outward * depth / 2,
            z + top + crown_height / 2,
            width,
            depth,
            crown_height,
            stone,
        )
        for col in range(3):
            xx = x + (col - 1) * width / 3.35
            for row in range(2):
                mesh.box(
                    xx,
                    front + outward * 0.025,
                    z + top + (row + 0.55) * crown_height / 2,
                    width * 0.21,
                    0.09,
                    crown_height * 0.32,
                    C['libraryRibbon'],
                )
        if not north:
            # Thin flared lid, with a real underside at the side and rear.
            lid = top + crown_height
            for level, extra, height in (
                (0.13, 0.9, 0.26),
                (0.44, 3.7, 0.36),
                (0.72, 6.1, 0.20),
            ):
                mesh.box(
                    x,
                    face + outward * depth / 2,
                    z + lid + level,
                    width + extra,
                    depth + extra,
                    height,
                    trim,
                )
        if detail:
            for j in range(3):
                mesh.box(
                    x + (j - 1) * 1.7,
                    front + outward * 0.05,
                    z + top - 0.7,
                    0.55,
                    0.13,
                    0.56,
                    trim,
                )
    return mesh


def north_crowns(cx, z, C, detail):
    mesh = Mesh()
    trim, stone, glass = C['libraryTrim'], C['libraryStone'], C['libraryNorthGlazing']
    roof = 27.2
    for side in (-1, 1):
        x = cx + side * 25.4
        yface = 35.89 if side < 0 else 36.82
        # Continuous bearing course cantilevers from the mapped structural roof.
        for y in (26.4, 36.5):
            mesh.box(x, y - 0.48, z + roof - 0.27, 25.0, 2.32, 0.54, stone)
            for dx in (-11.6, -5.8, 0, 5.8, 11.6):
                mesh.box(x + dx, y, z + roof + 0.88, 0.58, 0.66, 1.76, trim)
        # The 2025 overhead shows open cells behind the broad perimeter coping.
        for edge in (-1, 1):
            mesh.box(x, 33.4 + edge * 6.60, z + roof + 1.89, 27.2, 2.25, 0.34, stone)
            mesh.box(x, 33.4 + edge * 6.60, z + roof + 2.13, 28.0, 2.8, 0.20, trim)
            mesh.box(x + edge * 12.9, 33.4, z + roof + 2.02, 2.2, 12.2, 0.38, trim)
        for dx in (-8.3, -4.15, 0, 4.15, 8.3):
            mesh.box(x + dx, 33.4, z + roof + 1.98, 0.43, 12.5, 0.37, trim)
        mesh.box(x, 33.4, z + roof + 1.98, 25.0, 0.40, 0.37, trim)
        # Three narrow rows sit over the four broad reading-room ribbons.
        for i in range(3):
            mesh.box(
                x + side * 4.05,
                yface + 0.23,
                z + 23.6 + 1.14 * i,
                16.5,
                0.40,
                0.65,
                glass,
            )
            mesh.box(
                x + side * 4.05,
                yface + 0.39,
                z + 23.08 + 1.14 * i,
                16.65,
                0.67,
                0.30,
                stone,
            )
            for j in range(-4, 5):
                mesh.box(
                    x + side * 4.05 + j * 1.65,
                    yface + 0.46,
                    z + 23.6 + 1.14 * i,
                    0.075 if detail else 0.11,
                    0.09,
                    0.66,
                    C['libraryMullion'],
                )
    return mesh


def north_portico(cx, z, C, detail):
    """South wall of the recess, side vestibule windows and a glazed lightwell."""
    m = Mesh()
    stone, trim, glass = C['libraryStone'], C['libraryTrim'], C['libraryRibbon']
    front, back, half = 37.95, 27.06, 22.2
    # Solid front architrave and rear transverse beam frame a separate skylight.
    for y, width, depth in ((front - 0.15, 2 * half, 2.45), (back + 0.55, 25.4, 1.15)):
        m.box(cx, y, z + 10.04, width, depth, 0.85, stone)
    for side in (-1, 1):
        m.box(cx + side * 15.9, 32.6, z + 10.03, 12.4, 9.2, 0.82, stone)
        m.box(cx + side * 9.95, 32.6, z + 9.74, 0.45, 8.7, 0.64, trim)
        # Side rooms project ahead of the rear doors, with glass on two faces.
        x = cx + side * 8.8
        m.box(x, back + 1.5, z + 3.5, 6.15, 3.0, 7.0, stone)
        m.box(x, back + 3.04, z + 3.3, 4.95, 0.10, 3.40, glass)
        m.box(x - side * 3.10, back + 1.55, z + 3.3, 0.10, 2.84, 3.40, glass)
        m.box(x, back + 3.02, z + 7.94, 6.15, 0.12, 1.65, glass)
        for i in (-1, 0, 1):
            m.box(
                x + i * 1.20,
                back + 3.11,
                z + 3.3,
                0.075,
                0.09,
                3.40,
                C['libraryMullion'],
            )
    m.box(cx, back + 0.02, z + 7.9, 24.75, 0.21, 2.32, glass)
    for i in range(-7, 8):
        m.box(
            cx + i * 1.55, back + 0.16, z + 7.9, 0.07, 0.09, 2.32, C['libraryMullion']
        )
    m.box(cx, back + 0.16, z + 8.2, 24.75, 0.09, 0.07, C['libraryMullion'])
    for j in range(13):
        x = cx - 9.6 + j * 1.6
        m.box(x, 32.45, z + 10.17, 0.11, 8.45, 0.23, C['libraryMullion'])
    m.box(cx, 32.45, z + 10.28, 19.2, 8.43, 0.06, C['librarySkylight'])
    for y in (29.1, 32.4, 36.3):
        m.box(cx, y, z + 10.15, 19.7, 0.16, 0.30, trim)
    # Outer axes follow the 2020 full photograph (4+4). The central gap is double.
    for axis in (-4, -3, -2, -1, 1, 2, 3, 4):
        x = cx + axis * 4.48
        # Local plinths carry the circular bases across the inherited north steps.
        # Their feet extend into the treads; the signed plaza edge is at Y=39.15.
        m.cylinder(x, front - 0.3, z + 0.79, 0.79, 0.88, stone, 20 if detail else 12)
        m.cylinder(
            x, front - 0.3, z + 5.53, 0.57, 8.26, trim, 24 if detail else 12, topr=0.49
        )
        for h, radius in ((1.32, 0.73), (9.55, 0.68)):
            m.cylinder(x, front - 0.3, z + h, radius, 0.30, stone, 20 if detail else 12)
    # Continuous side landings carry the two outer columns beyond the stair width.
    for side in (-1, 1):
        m.box(cx + side * 16.90, 35.49, z + 0.60, 8.60, 6.12, 1.20, stone)
    return m


def wing_wall(a, b, length, angle, nx, ny, h, floors, z, C, detail, kind):
    """Reading-room ribbons, pierced middle bays, or the two-storey entrance base."""
    mesh = Mesh()
    # Order from the outside end of the wing towards the building center.
    if abs(a[0]) < abs(b[0]):
        a, b = b, a
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    tile, stone, glass, trim = (
        C[k] for k in ('libraryTile', 'libraryStone', 'libraryRibbon', 'libraryTrim')
    )
    bright = C['libraryNorthGlazing'] if kind.startswith('north') else glass

    def box(t, out, level, w, depth, height, mat):
        # The +X footprint sits 0.885 m farther forward than its opposite.
        # Return only its last window bay behind the battered pier. Keep
        # the existing grid axes and a solid exposed jamb at the step.
        if kind == 'north-front' and a[0] > 0:
            pier_foot_x = -0.55 + 22.65
            joint = (pier_foot_x - a[0]) / dx
            left, right = t - w / 2, t + w / 2
            if right > joint:
                if left < joint:
                    emit_box(
                        (left + joint) / 2, out, level, joint - left, depth, height, mat
                    )
                start = max(left, joint)
                emit_box(
                    (start + right) / 2,
                    out * 0.20,
                    level,
                    right - start,
                    depth * 0.20,
                    height,
                    mat,
                    flat=depth <= 0.24,
                )
                return
        emit_box(t, out, level, w, depth, height, mat)

    def emit_box(t, out, level, w, depth, height, mat, flat=None):
        if not detail and (depth <= 0.24 if flat is None else flat):
            # A pane/engraving on an opaque backing only needs its outward face.
            centre = (
                a[0] + dx * t + nx * (out + depth / 2),
                a[1] + dy * t + ny * (out + depth / 2),
            )
            verts = [
                (
                    centre[0] + dx * j * w / 2,
                    centre[1] + dy * j * w / 2,
                    z + level + k * height / 2,
                )
                for j, k in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ]
            mesh.face(verts if dy * nx - dx * ny > 0 else verts[::-1], mat)
            return
        mesh.box(
            a[0] + dx * t + nx * out,
            a[1] + dy * t + ny * out,
            z + level,
            w,
            depth,
            height,
            mat,
            angle,
        )

    def ribbon(left, right, floor, pitch, mat, out):
        width = right - left
        mid = (left + right) / 2
        height = (0.53 if kind == 'south-front' else 0.56) * pitch
        box(mid, out, floor + pitch * 0.64, width, 0.12, height, mat)
        if detail or north:
            count = max(1, round(width / (1.30 if detail else 1.65)))
            if north and mat == bright:
                # Distinct adjacent panes and their transoms remain visible on the
                # frontal wings in both the gallery and the completed-work view.
                for j in range(1, count, 4):
                    box(
                        left + (j + 0.5) * width / count,
                        out + 0.073,
                        floor + pitch * 0.64,
                        width / count - 0.11,
                        0.036,
                        height,
                        C['libraryNorthPane'],
                    )
            frame = 0.072 if detail else 0.115
            for j in range(1, count):
                box(
                    left + width * j / count,
                    out + 0.125,
                    floor + pitch * 0.64,
                    frame,
                    0.08,
                    height,
                    C['libraryMullion'],
                )
            box(
                mid,
                out + 0.129,
                floor + pitch * 0.79,
                width,
                0.065,
                frame,
                C['libraryMullion'],
            )

    def lattice(left, right, base, pitch, count, out):
        unit = (right - left) / count
        for j in range(count):
            t = left + (j + 0.5) * unit
            # A large central light is surrounded by shallow apertures. Solid
            # tile remains between the groups even in the distant model.
            clear = 0.40 * unit
            box(t, out, base + 0.62 * pitch, clear, 0.14, 0.29 * pitch, bright)
            for side in (-1, 1):
                for row in (0.47, 0.68, 0.88):
                    box(
                        t + side * unit * 0.33,
                        out,
                        base + row * pitch,
                        0.13 * unit,
                        0.14,
                        0.12 * pitch,
                        bright,
                    )
            if detail:
                for row in (0.38, 0.88):
                    box(t, out, base + row * pitch, clear, 0.14, 0.105 * pitch, bright)
                box(
                    t,
                    out + 0.10,
                    base + 0.62 * pitch,
                    0.065,
                    0.08,
                    0.29 * pitch,
                    C['libraryMullion'],
                )

    pitch = h / floors
    if kind == 'north-front':
        length -= 6.65
    north = kind.startswith('north')
    flank = kind.endswith('pierced')
    # At the south porticoes two storeys share a shadowed glazed rear wall.
    base_h = (1 if north else 2) * pitch
    if flank:
        court_gallery = north and ny < -0.99 and a[1] < 1
        landing = 0.0
        if court_gallery:
            platform, landing = side_gallery(a, b, length, angle, nx, ny, z, C, detail)
            mesh.extend(platform)
        if north or ny > 0:
            box(length / 2, 0.14, base_h / 2, length - 0.12, 0.20, base_h, stone)
            ribbon(0.06 * length, 0.94 * length, 0, base_h, glass, 0.31)
        for i in range(4):
            t = (i + 0.55) * length / 4.15
            if court_gallery:
                t = 0.9 + i * (length - 2.6) / 3
            mesh.cylinder(
                a[0] + dx * t + nx * 1.35,
                a[1] + dy * t + ny * 1.35,
                z + (base_h + landing) / 2,
                0.48,
                base_h - landing,
                stone,
                20 if detail else 10,
            )
        box(length / 2, 0.78, base_h + 0.03, length, 1.85, 0.46, tile)
    else:
        box(length / 2, 0.15, base_h / 2, length, 0.24, base_h, stone)
        for f in range(1 if north else 2):
            for j in range(max(2, round(length / 3.1))):
                count = max(2, round(length / 3.1))
                box(
                    (j + 0.5) * length / count,
                    0.34,
                    (f + 0.52) * pitch,
                    1.0,
                    0.12,
                    0.49 * pitch,
                    glass,
                )
    for f in range(1 if north else 2, floors):
        floor = f * pitch
        if kind in ('north-front', 'north-turn') and f == floors - 1:
            if kind == 'north-turn':
                for i in range(3):
                    box(length / 2, 0.30, 23.6 + 1.14 * i, length, 0.40, 0.65, bright)
                    box(length / 2, 0.42, 23.08 + 1.14 * i, length, 0.66, 0.30, stone)
            continue
        # The solid projecting slab returns on the exposed end of each ribbon.
        out = 1.55 if flank else 0.65
        box(length / 2, out / 2, floor + pitch * 0.50, length, out, pitch, tile)
        if flank:
            if f == (1 if north else 2):
                lattice(length * 0.04, length * 0.96, floor, pitch, 5, out + 0.075)
            else:
                split = length * (0.30 if f >= floors - 5 else 0.46)
                ribbon(0, split, floor, pitch, bright, out + 0.075)
                end = length if f >= floors - 5 else length * 0.83
                lattice(
                    split,
                    end,
                    floor,
                    pitch,
                    max(2, round((end - split) / 3.1)),
                    out + 0.075,
                )
                if end < length:
                    ribbon(end, length, floor, pitch, bright, out + 0.075)
        else:
            ribbon(
                0,
                length,
                floor,
                pitch,
                C['libraryLobbyGlass'] if not north and f < 5 else bright,
                out + 0.075,
            )
        box(
            length / 2,
            out + 0.07,
            floor + 0.24 * pitch,
            length,
            0.18,
            0.32,
            C['libraryInlay'],
        )
        if detail:
            # Engraved meander band, shared by the two wings in the award photograph.
            units = max(1, round(length / 2.45))
            for j in range(units):
                t = (j + 0.5) * length / units
                box(
                    t,
                    out + 0.172,
                    floor + 0.24 * pitch,
                    length / units * 0.78,
                    0.035,
                    0.065,
                    tile,
                )
    return mesh


def end_door(a, b, length, angle, nx, ny, z, C, detail):
    """The small canopy on the low wall, visible on both ends from the west aerial."""
    m = Mesh()
    x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2

    def block(out, level, w, dep, h, mat):
        m.box(x + nx * out, y + ny * out, z + level, w, dep, h, mat, angle)

    block(0.40, 1.67, 2.0, 0.30, 3.08, C['libraryLobbyGlass'])
    block(0.55, 3.27, 2.52, 0.48, 0.20, C['libraryStone'])
    block(1.05, 4.12, 7.4, 2.16, 0.22, C['libraryStone'])
    block(1.07, 4.27, 7.65, 2.26, 0.10, C['libraryTrim'])
    for sign in (-1, 1):
        dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
        m.box(
            x + sign * 2.75 * dx + nx * 0.45,
            y + sign * 2.75 * dy + ny * 0.45,
            z + 4.68,
            0.24,
            0.44,
            0.86,
            C['libraryTrim'],
            angle,
        )
    return m


def west_roof_lanterns(z, C, detail):
    m = Mesh()
    # Two axes on the outer row and one inset toward the main roof.
    for x, y in ((-54.7, 6.2), (-54.7, 14.6), (-47.1, 7.6)):
        m.cylinder(x, y, z + 27.57, 2.25, 0.72, C['libraryStone'], 20 if detail else 12)
        base = z + 27.93
        sectors = 20 if detail else 12
        for ring in range(4):

            def point(j, r):
                lat = r * math.pi / 8
                ang = 2 * math.pi * j / sectors
                return (
                    x + 2.25 * math.cos(lat) * math.cos(ang),
                    y + 2.25 * math.cos(lat) * math.sin(ang),
                    base + 1.48 * math.sin(lat),
                )

            for j in range(sectors):
                coords = [point(j, ring), point(j + 1, ring), point(j + 1, ring + 1)]
                if ring < 3:
                    coords.append(point(j, ring + 1))
                m.face(coords, C['libraryTrim'])
    return m


def south_shell(part, z, colors):
    """Open three double-height pockets in actual mesh walls, retaining the footprint."""
    m = Mesh()
    tile, stone, soffit, glass = (
        colors[k]
        for k in ('libraryTile', 'libraryStone', 'libraryTrim', 'libraryLobbyGlass')
    )
    h = part['height']
    for poly, indices in zip(part['polygons'], part['triangles']):
        flat = [p for ring in poly for p in ring[:-1]]
        for j in range(0, len(indices), 3):
            m.face([(*flat[k], z + h) for k in indices[j : j + 3]], colors['paleRoof'])
        for ring in poly:
            for a, b in zip(ring, ring[1:]):
                x0, y0 = a
                x1, y1 = b
                mid_y = (y0 + y1) / 2
                main = mid_y < -35 and abs(x1 - x0) > 60
                side = -28.1 < mid_y < -27.3 and abs(x1 - x0) > 17

                def plane(t, depth, level):
                    return (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + depth, z + level)

                def quad(start, end, low, high, depth, mat):
                    m.face(
                        [
                            plane(start, depth, low),
                            plane(end, depth, low),
                            plane(end, depth, high),
                            plane(start, depth, high),
                        ],
                        mat,
                    )

                if not (main or side):
                    quad(0, 1, 0, h, 0, tile)
                    continue
                lo, hi = (
                    sorted(((x - x0) / (x1 - x0) for x in (-7.7, 11.3)))
                    if main
                    else (0.07, 0.93)
                )
                sill, lintel, depth = (1.44, 10.4, 3.6) if main else (0.72, 8.73, 3.05)
                quad(0, lo, 0, h, 0, tile)
                quad(hi, 1, 0, h, 0, tile)
                quad(lo, hi, 0, sill, 0, stone)
                quad(lo, hi, lintel, h, 0, tile)
                quad(lo, hi, sill, lintel, depth, glass)
                for level, mat in ((sill, stone), (lintel, soffit)):
                    face = [
                        plane(lo, 0, level),
                        plane(hi, 0, level),
                        plane(hi, depth, level),
                        plane(lo, depth, level),
                    ]
                    m.face(face if (x1 > x0) == (level == sill) else face[::-1], mat)
                for t in (lo, hi):
                    jamb = [
                        plane(t, 0, sill),
                        plane(t, depth, sill),
                        plane(t, depth, lintel),
                        plane(t, 0, lintel),
                    ]
                    m.face(jamb if (x1 > x0) == (t == lo) else jamb[::-1], stone)
                width = abs(x1 - x0) * (hi - lo)
                for i in range(1, max(2, round(width / 1.65))):
                    t = lo + (hi - lo) * i / max(2, round(width / 1.65))
                    x, y, _ = plane(t, depth - 0.07, sill)
                    m.box(
                        x,
                        y,
                        z + (sill + lintel) / 2,
                        0.07,
                        0.08,
                        lintel - sill,
                        colors['libraryMullion'],
                    )
                for f in (0.15, 0.64, 0.85):
                    x, y, _ = plane((lo + hi) / 2, depth - 0.06, sill)
                    m.box(
                        x,
                        y,
                        z + sill + (lintel - sill) * f,
                        width,
                        0.08,
                        0.08,
                        colors['libraryMullion'],
                    )
    return m
