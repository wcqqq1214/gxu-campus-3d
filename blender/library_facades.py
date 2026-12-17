"""Library facade bays and crowns in the footprint's east/north local frame."""

import json
from functools import cache
from pathlib import Path

from geometry import Mesh


@cache
def exterior_evidence():
    file = Path(__file__).resolve().parents[1] / 'data/library-exterior-evidence.json'
    return json.loads(file.read_text(encoding='utf-8'))


def south_screen(cx, face, z, C, detail):
    """Tall glazed center, single pale frame and pierced transverse fascia."""
    mesh = Mesh()
    glass, trim, metal = (C[k] for k in ('glass', 'libraryTrim', 'libraryMullion'))
    width = 27.4
    screen_bottom, screen_top = 10.4, 46.95
    screen_mid = (screen_bottom + screen_top) / 2
    screen_h = screen_top - screen_bottom
    mesh.box(cx, face - 0.18, z + screen_mid, width, 0.23, screen_h, glass)
    for j in range(1, 18 if detail else 9):
        count = 18 if detail else 9
        mesh.box(
            cx - width / 2 + j * width / count,
            face - 0.35,
            z + screen_mid,
            0.065,
            0.11,
            screen_h,
            metal,
        )
    for j in range(1, 23 if detail else 12):
        count = 23 if detail else 12
        mesh.box(
            cx,
            face - 0.35,
            z + screen_bottom + j * screen_h / count,
            width,
            0.11,
            0.075,
            metal,
        )
    for sx in (-1, 1):
        mesh.box(cx + sx * 7.64, face - 0.5, z + 28.4, 0.58, 0.19, 36.5, trim)
    mesh.box(cx, face - 0.5, z + 46.4, 15.85, 0.19, 0.55, trim)
    for level in (23.2, 24.2, 25.2):
        mesh.box(cx, face - 1.25, z + level, 21, 0.42, 0.23, trim)
    for j in range(24 if detail else 14):
        count = 24 if detail else 14
        mesh.box(
            cx - 10.35 + j * 20.7 / (count - 1),
            face - 1.25,
            z + 24.2,
            0.23,
            0.42,
            1.9,
            trim,
        )
    return mesh


def roof_grid(cx, cy, width, depth, base, z, C, detail, notch=False):
    """Open two-way grid. The south court cuts a shallow notch in its north edge."""
    m = Mesh()
    mat = C['libraryTrim']
    height = 3.5
    cols, rows = (10, 4) if notch else (12, 4)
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
    # The western aerial clearly shows a light panel field inset from the outer beams.
    # Individual roof material and transparency remain estimates.
    for j in range(rows):
        for i in range(cols):
            if notch and j == rows - 1 and 2 <= i < cols - 2:
                continue
            x = cx - width / 2 + (i + 0.5) * vx
            y = cy - depth / 2 + (j + 0.5) * vy
            m.box(x, y, beam - 0.055, vx - 0.29, vy - 0.29, 0.095, C['librarySkylight'])
    m.box(cx, cy - depth / 2, beam + 0.30, width + 1.0, 0.89, 0.13, mat)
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


def end_window_bays(a, b, length, angle, nx, ny, height, floors, z, C, detail):
    """Two upper oriels flank a recessed spine. +out follows each end-wall normal."""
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

    def facing(t, out, h, width, tall, mat, tilt=0):
        vertices = []
        for offset, rise in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            u = t + offset * width / 2
            d = out + (tilt if rise < 0 else 0)
            vertices.append(
                (
                    a[0] + dx * u + nx * d,
                    a[1] + dy * u + ny * d,
                    z + h + rise * tall / 2,
                )
            )
        mesh.face(vertices if dy * nx > dx * ny else vertices[::-1], mat)

    def east_punched(f, sill):
        # E-road: two narrow three-light sashes on either side of a
        # recessed, double-width landing light. Some bottom lights tilt out.
        center = length / 2
        mid = sill + floor_height * 0.55
        tall = floor_height * 0.53
        tile = C['libraryTile']
        half_recess = 1.16
        projection = 0.43
        for sign in (-1, 1):
            span = center - half_recess
            t = center + sign * (half_recess + span / 2)
            # Leave a clear slot at the as-surveyed south door station.
            if f == 0:
                continue
            brick(
                t,
                (projection - 0.025) / 2,
                sill + floor_height / 2,
                span,
                projection + 0.025,
                floor_height,
                tile,
            )
            facing(t, projection + 0.027, sill + 0.21, span, 0.22, C['libraryInlay'])
        for j, fraction in enumerate((-0.293, -0.165, 0, 0.165, 0.293)):
            if not f and not fraction:
                continue
            t = center + fraction * length
            w = 0.98 if fraction else 2.12
            out = projection if fraction and f else 0.015
            facing(t, out + 0.021, mid, w + 0.13, tall + 0.14, frame)
            facing(t, out + 0.052, mid, w, tall, C['libraryNorthPane'] if f else glass)
            for sign in (-1, 1):
                facing(t, out + 0.087, mid + sign * tall / 6, w, 0.067, frame)
            if fraction == 0:
                facing(t, out + 0.105, mid, 0.074, tall, frame)
            if f and (f, j) in ((1, 0), (2, 2), (2, 3), (3, 3), (4, 1)):
                facing(
                    t,
                    out + 0.101,
                    mid - tall / 3,
                    w - 0.025,
                    tall / 3 - 0.045,
                    C['libraryNorthGlazing'],
                    0.275,
                )
                brick(t, out + 0.379, mid - tall / 2 + 0.03, w, 0.065, 0.063, frame)
            if detail:
                brick(
                    t, out + 0.075, mid - tall / 2 - 0.057, w + 0.19, 0.19, 0.074, frame
                )
        if not f:
            facing(
                center,
                0.044,
                sill + floor_height - 0.12,
                length,
                0.19,
                C['libraryInlay'],
            )

    def east_oriel(t, mid, tall, base, breast):
        # Return the high-level transoms and fret course along the east-facing
        # glass only. The adjoining pierced walls already have their own inlays.
        for ratio in (0.12, 0.29):
            facing(
                t, glazing + 0.082, mid + tall * ratio, bay_width - 0.39, 0.061, frame
            )
        if not detail:
            for fraction in (-0.3, -0.1, 0.1, 0.3):
                facing(
                    t + fraction * bay_width, glazing + 0.041, mid, 0.069, tall, frame
                )
        h = base + breast * 0.39
        facing(t, outer_face + 0.021, h, bay_width, 0.47, C['libraryInlay'])
        if detail:
            step = bay_width / 4
            for i in range(4):
                u = t + (i - 1.5) * step
                for sign in (-1, 1):
                    facing(
                        u,
                        outer_face + 0.047,
                        h + sign * 0.154,
                        step - 0.14,
                        0.046,
                        C['libraryTrim'],
                    )
                    facing(
                        u + sign * (step / 2 - 0.093),
                        outer_face + 0.047,
                        h,
                        0.046,
                        0.262,
                        C['libraryTrim'],
                    )
                facing(u, outer_face + 0.047, h, step - 0.46, 0.048, C['libraryTrim'])

    bay_centers = (half_bay, length - half_bay)
    spine_centers = (bay_width + 1.12, length - bay_width - 1.12)
    for f in range(floors):
        sill = f * floor_height
        upper = f >= floors - upper_courses
        if nx > 0.99 and not upper:
            east_punched(f, sill)
            continue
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
                if nx > 0.99:
                    east_oriel(t, mid, window_height, sill, breast)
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


def forecourt_section(x, edge_y, edge_z, z):
    # Past the stair's east cheek, the courtyard continues down to the
    # opening in SE. The installed walking surface rises eastward to meet it.
    east = max(0, x - 23.8)
    toe = -45.3 + 0.14 * east
    opening = min(1.0, max(0.0, (x - 23.8) / 4.2))
    yard = max(z - east * 0.055, edge_z + 0.025)
    # The planter is level: the lawn south of the forecourt now reaches the
    # foot of this wall, so a strip that sloped down to the old ground level
    # would be buried.
    lip = yard - 0.065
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
    rail = C['libraryRail']
    last = None
    for n in range(20):
        x = -20.1 + n * 2.32
        a, b = next((a, b) for a, b in zip(profile, profile[1:]) if a[0] <= x <= b[0])
        t = (x - a[0]) / (b[0] - a[0])
        y, h = (a[i] + t * (b[i] - a[i]) for i in (1, 2))
        _, y, h = forecourt_section(x, y, h, z)[4]
        mesh.box(x, y, h + 0.524, 0.084, 0.084, 1.072, rail)
        if detail:
            mesh.box(x, y, h + 1.066, 0.112, 0.112, 0.04, rail)
            mesh.box(x, y, h + 0.044, 0.142, 0.142, 0.106, rail)
        if last:
            for rise in [0.146, 0.424, 0.722, 1.01] if detail else [0.146, 1.01]:
                mesh.line(
                    (last[0], last[1], last[2] + rise),
                    (x, y, h + rise),
                    0.017,
                    rail,
                    4,
                )
            if detail:
                for j in range(1, 12):
                    tx, ty, tz = (p + (q - p) * j / 12 for p, q in zip(last, (x, y, h)))
                    mesh.box(tx, ty, tz + 0.577, 0.014, 0.014, 0.875, rail)
        last = x, y, h
    return mesh
