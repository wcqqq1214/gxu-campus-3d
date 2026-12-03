"""Library facade bays and crowns in the footprint's east/north local frame."""

import json
from functools import cache
from pathlib import Path

from geometry import Mesh


@cache
def exterior_evidence():
    file = Path(__file__).resolve().parents[1] / 'data/library-exterior-evidence.json'
    return json.loads(file.read_text(encoding='utf-8'))


def entrance_towers(cx, face, outward, z, C, north, detail):
    """The solid stair-like masses end in a short window band and a flared cap."""
    mesh = Mesh()
    stone, trim, glass = (C[k] for k in ('libraryStone', 'libraryTrim', 'libraryGlass'))
    # Widths relative to the entrance bays in the 2019 panoramas / 2020 photo.
    offset, width, top = (16.8, 7.7, 22.8) if north else (14.0, 8.2, 23.0)
    depth = 4.0 if north else 4.7
    for sign in (-1, 1):
        x = cx + sign * offset
        y = face + outward * (depth / 2 - 0.55)
        skin = y + outward * depth / 2
        mesh.box(x, y, z + (top - 2.1) / 2, width, depth, top - 2.1, stone)
        for j in (-1, 1):
            mesh.box(
                x + j * width * 0.30,
                skin + outward * 0.06,
                z + 3.45,
                0.68,
                0.10,
                2.0,
                glass,
            )
        mesh.box(x, y, z + top - 1.05, width - 0.28, depth - 0.25, 2.1, stone)
        for j in range(3):
            wx = x + (j - 1) * width * 0.27
            mesh.box(
                wx,
                skin - outward * 0.08,
                z + top - 1.1,
                width * 0.21,
                0.12,
                1.42,
                glass,
            )
            if detail:
                mesh.box(wx, skin, z + top - 1.05, width * 0.21, 0.10, 0.14, trim)
                mesh.box(wx, skin, z + top - 1.1, 0.11, 0.10, 1.42, trim)

        # Tapered soffit visible from below, with a thin flat fascia on top.
        def corners(w, dep, h):
            return [
                (x + sx * w / 2, y + sy * dep / 2, z + h)
                for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
            ]

        low = corners(width + 0.4, depth + 0.5, top)
        high = corners(width + 2.9, depth + 2.8, top + 0.62)
        mesh.face(low[::-1], trim)
        for k in range(4):
            j = (k + 1) % 4
            mesh.face([low[k], low[j], high[j], high[k]], trim)
        mesh.box(x, y, z + top + 0.71, width + 2.9, depth + 2.8, 0.18, trim)
    return mesh


def south_screen(cx, face, z, C, detail):
    """Tall glazed center, single pale frame and pierced transverse fascia."""
    mesh = Mesh()
    glass, trim, metal = (C[k] for k in ('glass', 'libraryTrim', 'libraryMullion'))
    width = 22.4
    mesh.box(cx, face - 0.18, z + 18.4, width, 0.23, 34.6, glass)
    for j in range(1, 18 if detail else 9):
        count = 18 if detail else 9
        mesh.box(
            cx - width / 2 + j * width / count,
            face - 0.35,
            z + 18.4,
            0.065,
            0.11,
            34.6,
            metal,
        )
    for j in range(1, 23 if detail else 12):
        count = 23 if detail else 12
        mesh.box(cx, face - 0.35, z + 1.1 + j * 34.6 / count, width, 0.11, 0.075, metal)
    for sx in (-1, 1):
        mesh.box(cx + sx * 6.0, face - 0.5, z + 22.6, 0.58, 0.19, 25.5, trim)
    mesh.box(cx, face - 0.5, z + 35.2, 12.55, 0.19, 0.55, trim)
    for level in (19.0, 19.85, 20.7):
        mesh.box(cx, face - 1.25, z + level, 21, 0.42, 0.23, trim)
    for j in range(24 if detail else 14):
        count = 24 if detail else 14
        mesh.box(
            cx - 10.35 + j * 20.7 / (count - 1),
            face - 1.25,
            z + 19.85,
            0.23,
            0.42,
            1.9,
            trim,
        )
    return mesh


def end_wall(a, b, length, angle, nx, ny, height, floors, z, C, detail):
    """The lower end walls have punched lights. Upper corner windows wrap the ends."""
    mesh = Mesh()
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length

    def pane(t, out, level, width, depth, h, mat):
        mesh.box(
            a[0] + dx * t + nx * out,
            a[1] + dy * t + ny * out,
            z + level,
            width,
            depth,
            h,
            C[mat],
            angle,
        )

    floor = height / floors
    for f in range(floors):
        zz = (f + 0.53) * floor
        for i in range(7):
            t = (i + 0.5) * length / 7
            # The center spine and lower half are predominantly solid stone.
            if f < floors // 2 or i in (2, 3, 4):
                pane(t, 0.08, zz, length / 7 * 0.46, 0.13, floor * 0.55, 'libraryGlass')
            elif i in (0, 5):
                t += length / 14
                pane(
                    t,
                    0.10,
                    zz,
                    2 * length / 7 - 0.32,
                    0.16,
                    floor * 0.69,
                    'libraryGlass',
                )
                pane(
                    t,
                    0.20,
                    zz - floor * 0.40,
                    2 * length / 7,
                    0.46,
                    0.22,
                    'libraryStone',
                )
                if detail:
                    for j in (-1, 0, 1):
                        pane(
                            t + j * length / 14,
                            0.23,
                            zz,
                            0.08,
                            0.10,
                            floor * 0.69,
                            'libraryMullion',
                        )
        if detail:
            for i in (2, 4):
                pane(
                    (i + 0.5) * length / 7,
                    0.16,
                    zz + 0.12,
                    length / 7 * 0.46,
                    0.12,
                    0.07,
                    'libraryMullion',
                )
    return mesh


def roof_grid(cx, cy, width, depth, base, z, C, detail, notch=False):
    """Open two-way grid. The south court cuts a shallow notch in its north edge."""
    m = Mesh()
    mat = C['libraryTrim']
    height = 3.5
    cols, rows = 12, 4
    vx = width / cols
    vy = depth / rows
    bottom = z + base
    beam = bottom + height
    for i in range(cols + 1):
        x = cx - width / 2 + i * vx
        cut = vy if notch and 2 < i < cols - 2 else 0
        m.box(
            x,
            cy - cut / 2,
            beam,
            0.28 if i not in (0, cols) else 0.68,
            depth - cut,
            0.45,
            mat,
        )
    for j in range(rows + 1):
        y = cy - depth / 2 + j * vy
        if notch and j == rows:
            for sign in (-1, 1):
                m.box(
                    cx + sign * (width / 2 - vx),
                    y,
                    beam,
                    2 * vx + 0.40,
                    0.63,
                    0.47,
                    mat,
                )
        else:
            m.box(
                cx,
                y,
                beam + 0.03,
                width + 0.25,
                0.62 if j in (0, rows) else 0.28,
                0.42,
                mat,
            )
    for i in range(0, cols + 1, 2):
        for j in (0, rows):
            inset = 1 if notch and j == rows and 2 < i < cols - 2 else 0
            y = cy - depth / 2 + (j - inset) * vy
            m.box(
                cx - width / 2 + i * vx, y, bottom + height / 2, 0.58, 0.65, height, mat
            )
    if detail:
        m.box(cx, cy - depth / 2, beam + 0.30, width + 1.0, 0.89, 0.13, mat)
    return m


def upper_wing_caps(cx, z, C, detail):
    """North gallery panorama: projecting eaves join a short band of strip lights."""
    m = Mesh()
    trim = C['libraryTrim']
    glass = C['libraryGlass']
    for sign in (-1, 1):
        x = cx + sign * 25.4
        for edge in (26.4, 36.5):
            m.box(x, edge, z + 25.15, 26.5, 1.25, 0.55, trim)
            m.box(x, edge, z + 25.50, 27.6, 1.63, 0.16, trim)
            for offset in (-11.6, -5.8, 0, 5.8, 11.6):
                m.box(x + offset, edge, z + 24.28, 0.46, 0.56, 1.56, trim)
        for dx in (-12.8, 12.8):
            m.box(x + dx, 31.45, z + 25.15, 1.12, 10.1, 0.55, trim)
        outer = x + sign * 4.2
        y = 36.1 if sign < 0 else 36.99
        # Thin horizontal stone courses visible at the top of either forward wing.
        for h in (20.90, 21.66, 22.42):
            m.box(outer, y + 0.12, z + h, 15.75, 0.22, 0.42, glass)
            m.box(outer, y + 0.20, z + h - 0.29, 15.85, 0.35, 0.19, trim)
    return m


def masonry_windows(a, b, length, angle, nx, ny, h, floors, z, C, detail):
    """Bands of punched lights between glazed bays on the outer frontal wings."""
    m = Mesh()
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length

    def box(t, out, zz, width, depth, height, mat):
        m.box(
            a[0] + t * dx + nx * out,
            a[1] + t * dy + ny * out,
            z + zz,
            width,
            depth,
            height,
            mat,
            angle,
        )

    face = C['libraryStone']
    glass = C['glass'] if ny < 0 else C['libraryGlass']
    bay = length / 4
    fh = h / floors
    for f in range(floors):
        zz = (f + 0.55) * fh
        for j in range(4):
            t = (j + 0.5) * bay
            width = bay * 0.93
            box(t, 0.10, zz, width, 0.14, fh * 0.61, glass)
            if j in (1, 2):
                for frac in (-0.36, 0.36):
                    box(t + frac * width, 0.215, zz, 0.20, 0.14, fh * 0.63, face)
                box(t, 0.215, zz + 0.18 * fh, width, 0.14, 0.17, face)
                if detail:
                    box(t, 0.215, zz - 0.17 * fh, width, 0.14, 0.15, face)
                    for frac in (-0.17, 0.17):
                        box(
                            t + frac * width,
                            0.215,
                            zz + 0.23 * fh,
                            0.14,
                            0.14,
                            0.14 * fh,
                            face,
                        )
            elif detail:
                for off in (-0.23, 0, 0.23):
                    box(
                        t + off * width,
                        0.20,
                        zz,
                        0.055,
                        0.11,
                        fh * 0.61,
                        C['libraryMullion'],
                    )
        box(length / 2, 0.16, zz - 0.36 * fh, length, 0.32, 0.18, C['libraryTrim'])
    return m


def canopy_ends(cx, face, outward, z, C, north):
    mesh = Mesh()
    offset, level = (14.3, 9.55) if north else (19.2, 10.45)
    for side in (-1, 1):
        for course in range(3):
            mesh.box(
                cx + side * offset,
                face + outward * course * 0.14,
                z + level + 0.23 * course,
                4.25 + course * 0.29,
                2.15 + course * 0.28,
                0.24,
                C['libraryStone'],
            )
    return mesh


def west_window_bays(a, b, length, angle, nx, ny, height, floors, z, C, detail):
    """Two upper oriels flank a recessed spine. +out points west from the OSM wall."""
    mesh = Mesh()
    dx, dy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    floor_height = height / floors
    # W-north-end, W-south-end (2019-03-05) and the 2023 bridge oblique.
    profile = exterior_evidence()['westEnds']
    upper_courses = profile['northUpperCourses' if floors == 6 else 'southUpperCourses']
    bay_width = length * 0.325
    half_bay = bay_width / 2
    outer_face = profile['estimatedSpandrelProjectionM']
    glazing = profile['estimatedGlassProjectionM']
    spine_face = profile['estimatedSpineProjectionM']
    glass = C['glass']
    stone = C['libraryStone']
    frame = C['libraryMullion']

    def brick(t, out, h, w, depth, tall, material):
        mesh.box(
            a[0] + dx * t + nx * out,
            a[1] + dy * t + ny * out,
            z + h,
            w,
            depth,
            tall,
            material,
            angle,
        )

    def projected(t, h, w, out, tall, material):
        brick(t, out / 2, h, w, out, tall, material)

    bay_centers = (half_bay, length - half_bay)
    spine_centers = (bay_width + 1.12, length - bay_width - 1.12)
    for f in range(floors):
        sill = f * floor_height
        upper = f >= floors - upper_courses
        for j, t in enumerate(bay_centers):
            if upper:
                # The next storey's spandrel shades the glazing. Glazed side
                # returns meet solid inner cheeks on the side facing the spine.
                breast = floor_height * profile['estimatedSpandrelFloorRatio']
                inward = 1 if j == 0 else -1
                # Each projecting end turns the corner onto the adjoining facade.
                # Spandrel and glass returns have separate planes on both faces.
                joint = t - inward * half_bay
                side_projection, side_glazing, return_run = 0.93, 0.53, 4.0
                projected(
                    t - inward * side_projection / 2,
                    sill + breast / 2,
                    bay_width + side_projection,
                    outer_face,
                    breast,
                    stone,
                )
                brick(
                    joint - inward * side_projection / 2,
                    -return_run / 2,
                    sill + breast / 2,
                    side_projection,
                    return_run,
                    breast,
                    stone,
                )
                window_height = floor_height - breast
                mid = sill + breast + window_height / 2
                projected(
                    t - inward * side_glazing / 2,
                    mid,
                    bay_width + side_glazing - 0.12,
                    glazing,
                    window_height,
                    glass,
                )
                brick(
                    joint - inward * side_glazing / 2,
                    -return_run / 2,
                    mid,
                    side_glazing,
                    return_run,
                    window_height,
                    glass,
                )
                projected(
                    t + inward * (half_bay - 0.12),
                    mid,
                    0.24,
                    glazing + 0.07,
                    window_height,
                    stone,
                )
                if detail:
                    for fraction in (-0.30, -0.10, 0.10, 0.30):
                        brick(
                            t + fraction * bay_width,
                            glazing + 0.03,
                            mid,
                            0.055,
                            0.065,
                            window_height,
                            frame,
                        )
                    # A mullion on the outer cheek turns the corner in the oblique view.
                    brick(
                        joint - inward * (side_glazing - 0.045),
                        glazing * 0.53,
                        mid,
                        0.06,
                        0.07,
                        window_height,
                        frame,
                    )
                    brick(
                        t,
                        outer_face + 0.025,
                        sill + breast * 0.76,
                        bay_width - 0.12,
                        0.06,
                        0.055,
                        C['libraryTrim'],
                    )
            else:
                # On the lower masonry, the two small punched windows occupy
                # a minority of each bay. No glass ribbon crosses the stone pier.
                for side in (-1, 1):
                    brick(
                        t + side * 0.29 * bay_width,
                        0.072,
                        sill + 0.54 * floor_height,
                        0.84,
                        0.12,
                        floor_height * 0.52,
                        glass,
                    )
        # Paired narrow risers expose their side walls at every floor. Recess the
        # middle light and the two lights in the risers by different depths.
        for t in spine_centers:
            w = 1.93
            light = 0.86
            infill = (w - light) / 2
            for side in (-1, 1):
                projected(
                    t + side * (w / 2 - infill / 2),
                    sill + floor_height / 2,
                    infill,
                    spine_face,
                    floor_height,
                    stone,
                )
            clear = floor_height * 0.55
            for end in (-1, 1):
                course = (floor_height - clear) / 2
                projected(
                    t,
                    sill + floor_height / 2 + end * (clear + course) / 2,
                    light,
                    spine_face,
                    course,
                    stone,
                )
            projected(
                t, sill + floor_height / 2, light, spine_face - 0.23, clear, glass
            )
        center = length / 2
        brick(
            center,
            0.08,
            sill + floor_height * 0.5,
            1.42,
            0.12,
            floor_height * 0.56,
            glass,
        )
        if detail:
            brick(
                center,
                0.16,
                sill + floor_height * 0.5,
                0.08,
                0.08,
                floor_height * 0.56,
                frame,
            )
        if not upper:
            brick(center, 0.035, sill + 0.19, length, 0.08, 0.10, C['metal'])
    for side, t in zip((-1, 1), bay_centers):
        t += side * 0.46
        projected(t, height + 0.39, bay_width + 1.04, outer_face + 0.13, 0.78, stone)
        brick(
            t,
            (outer_face + 0.2) / 2,
            height + 0.83,
            bay_width + 1.19,
            outer_face + 0.20,
            0.13,
            C['libraryTrim'],
        )
    return mesh


def west_side_wall(a, b, length, angle, nx, ny, height, floors, z, C, detail):
    """Long return seen from the southwest; two pierced stone bays between dark windows."""
    mesh = Mesh()
    start, end = sorted((a, b), key=lambda v: v[0])
    dx, dy = (end[0] - start[0]) / length, (end[1] - start[1]) / length

    def face(t, out, level, width, depth, h, mat):
        mesh.box(
            start[0] + dx * t + nx * out,
            start[1] + dy * t + ny * out,
            z + level,
            width,
            depth,
            h,
            mat,
            angle,
        )

    glass = C['glass']
    frame = C['libraryMullion']
    profile = exterior_evidence()['westEnds']
    upper_courses = profile['northUpperCourses' if floors == 6 else 'southUpperCourses']
    fh = height / floors
    for f in range(floors):
        sill = f * fh
        zwin = sill + fh * 0.70
        # At upper levels the first four metres are supplied by the west oriel.
        first = 4 if f >= floors - upper_courses else 0
        for left, right in ((first, length * 0.40), (length * 0.80, length)):
            if right <= left:
                continue
            width = right - left
            face((left + right) / 2, 0.105, zwin, width, 0.14, fh * 0.59, glass)
            if detail:
                for j in range(1, max(2, round(width / 1.4))):
                    t = left + j * width / max(2, round(width / 1.4))
                    face(t, 0.205, zwin, 0.065, 0.10, fh * 0.59, frame)
        # The photograph shows pale masonry between these punched panes. Build
        # separate glazing islands; omitting thin dividers in the far LOD keeps
        # the same negative space between islands.
        for j in range(3):
            center = length * (0.40 + (j + 0.5) * 0.40 / 3)
            unit = length * 0.40 / 3
            face(center, 0.10, zwin, unit * 0.45, 0.13, fh * 0.39, glass)
            for side in (-1, 1):
                face(
                    center + side * unit * 0.355,
                    0.10,
                    zwin,
                    unit * 0.13,
                    0.13,
                    fh * 0.46,
                    glass,
                )
            if detail:
                for k in (-1, 1):
                    face(
                        center,
                        0.10,
                        zwin + k * fh * 0.245,
                        unit * 0.45,
                        0.13,
                        fh * 0.06,
                        glass,
                    )
        face(length / 2, 0.12, sill + 0.21 * fh, length, 0.28, 0.11, C['libraryTrim'])
    return mesh


def forecourt_section(x, edge_y, edge_z, z):
    # Past the stair's east cheek, the courtyard continues down to the
    # opening in SE. The installed walking surface rises eastward to meet it.
    east = max(0, x - 23.8)
    toe = -45.3 + 0.14 * east
    opening = min(1.0, max(0.0, (x - 23.8) / 4.2))
    yard = max(z - east * 0.055, edge_z + 0.025)
    lip = min(yard - 0.065, edge_z + 0.54)
    depths = (0, 0.13, 0.63, 0.75, 0.945, 0.945, 1)
    solid = (yard, yard, yard - 0.045, yard - 0.065, lip, edge_z + 0.035, edge_z)
    return [
        (x, toe + s * (edge_y - toe), h + opening * (yard + s * (edge_z - yard) - h))
        for s, h in zip(depths, solid)
    ]


def south_forecourt(z, C, detail):
    """Level stone court, planted retaining edge and the single east walk-in."""
    profile = exterior_evidence()['southForecourt']['pathEdgeXYZ']
    mesh = Mesh()
    paving, concrete, planting = (C[k] for k in ('libraryStone', 'curb', 'leaf'))

    def ground(p):
        # The cheek and wall returns extend into the actual terrain.
        return (p[0], p[1], 0.50)

    previous = None
    for x, edge_y, edge_z in profile:
        row = forecourt_section(x, edge_y, edge_z, z)
        if previous is None:
            for p, q in zip(row, row[1:]):
                mesh.face([ground(p), ground(q), q, p], concrete)
        else:
            for i in range(len(row) - 1):
                finish = paving
                if x <= 28.0:
                    if i in (2, 3):
                        finish = planting
                    elif i >= 4:
                        finish = concrete
                a, b = previous[i : i + 2]
                c, e = row[i : i + 2]
                if a != b:
                    mesh.face([a, b, e], finish)
                if c != e:
                    mesh.face([a, e, c], finish)
            a, c = previous[0], row[0]
            mesh.face([a, c, ground(c), ground(a)], concrete)
            b, e = previous[-1], row[-1]
            mesh.face([e, b, ground(b), ground(e)], concrete)
        previous = row
    for p, q in zip(previous, previous[1:]):
        if p != q:
            mesh.face([p, q, ground(q), ground(p)], concrete)

    # Widely spaced green uprights and open rails can be seen over the wall
    # in S; the height, intervals and east end of the fence are estimates.
    last = None
    for n in range(20):
        x = -20.1 + n * 2.32
        a, b = next((a, b) for a, b in zip(profile, profile[1:]) if a[0] <= x <= b[0])
        t = (x - a[0]) / (b[0] - a[0])
        y, h = (a[i] + t * (b[i] - a[i]) for i in (1, 2))
        _, y, h = forecourt_section(x, y, h, z)[4]
        mesh.box(x, y, h + 0.42, 0.075, 0.075, 0.84, planting)
        if last:
            for rise in [0.22, 0.52, 0.79] if detail else [0.79]:
                mesh.line(
                    (last[0], last[1], last[2] + rise),
                    (x, y, h + rise),
                    0.021,
                    planting,
                    4,
                )
        last = x, y, h
    return mesh
