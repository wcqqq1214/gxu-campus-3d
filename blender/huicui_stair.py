"""Visible lower flight at the journalism teaching wing's southeast entrance."""

from geometry import Mesh


def east_stair_entry(entry, z, soffit, colors, detail):
    mesh = Mesh()
    east, south, north = entry['east'], entry['south'], entry['north']
    west = east - entry['depth']
    trim = colors['huicuiTrim']
    stone = colors['stone']
    rail = colors['huicuiFrame']
    mesh.face(
        [
            (west, south, z + soffit),
            (west, north, z + soffit),
            (east, north, z + soffit),
            (east, south, z + soffit),
        ],
        trim,
    )

    # A transverse low set of steps fronts the glazed bay. The main flight
    # beside it rises west into the shaded recess, visible from the street.
    glass_width = 5.5
    glass_y = south + glass_width / 2
    threshold = 0.48
    front = east + 0.76
    for n in range(3):
        h = (n + 1) * threshold / 3
        mesh.box(
            front - (n + 0.5) * 0.32,
            glass_y,
            z + (h - 0.38) / 2,
            0.32,
            glass_width,
            h + 0.38,
            stone,
        )
    door_x = east - 2.35
    landing_edge = front - 3 * 0.32
    mesh.box(
        (landing_edge + door_x) / 2,
        glass_y,
        z + (threshold - 0.38) / 2,
        landing_edge - door_x,
        glass_width,
        threshold + 0.38,
        stone,
    )
    # Full-height sidelights flank the high stone portal.
    glass = colors['huiDiningGlass']
    sash = colors['huiSash']
    mesh.box(door_x - 0.06, glass_y, z + 4.03, 0.12, glass_width, 8.05, glass)
    mesh.box(door_x + 0.02, glass_y, z + 2.96, 0.06, 2.39, 4.96, colors['huiPortal'])
    for offset in (-2.71, -1.38, 0, 1.38, 2.71) if detail else (0,):
        mesh.box(door_x + 0.071, glass_y + offset, z + 4.24, 0.10, 0.073, 7.53, sash)
    for h in (3.38, 5.65) if detail else (3.38,):
        mesh.box(door_x + 0.076, glass_y, z + h, 0.12, glass_width, 0.082, sash)
    # Pale projecting surround of the southeast door, visible in the 299° view.
    for side in (-1, 1):
        mesh.box(door_x + 0.30, glass_y + side * 1.38, z + 2.96, 0.68, 0.39, 4.96, trim)
    mesh.box(door_x + 0.30, glass_y, z + 5.62, 0.68, 3.16, 0.38, trim)
    mesh.box(
        (west + door_x) / 2,
        south + glass_width,
        z + 4.05,
        door_x - west,
        0.16,
        8.07,
        trim,
    )
    mesh.box(
        (west + door_x) / 2,
        south + 0.09,
        z + 4.05,
        door_x - west,
        0.16,
        8.07,
        colors['huiDiningGlass'],
    )
    if detail:
        for side in (-1, 1):
            y = glass_y + side * 0.49
            mesh.box(door_x + 0.09, y, z + 1.88, 0.06, 0.93, 2.70, colors['huiMirror'])
            mesh.box(door_x + 0.15, y, z + 1.48, 0.03, 0.92, 0.06, colors['huiEtch'])
            mesh.box(
                door_x + 0.21,
                glass_y + side * 0.10,
                z + 1.77,
                0.074,
                0.041,
                0.79,
                colors['huiAluminium'],
            )
            for i in range(1, 6):
                mesh.box(
                    door_x + 0.645,
                    glass_y + side * 1.38,
                    z + threshold + i * 0.82,
                    0.018,
                    0.39,
                    0.018,
                    colors['huiJoint'],
                )
        for i in range(3):
            mesh.box(
                front - i * 0.32,
                glass_y,
                z + (i + 1) * threshold / 3 - 0.025,
                0.046,
                glass_width,
                0.049,
                colors['huiRiser'],
            )
        for i in range(4):
            x = west + (door_x - west) * i / 3
            mesh.box(x, south - 0.04, z + 4.21, 0.077, 0.12, 7.57, sash)
        for h in (0.52, 2.79, 4.27, 6.34):
            mesh.box(
                (west + door_x) / 2,
                south - 0.06,
                z + h,
                door_x - west,
                0.13,
                0.07,
                sash,
            )
        for i in range(10):
            mesh.box(
                (west + door_x) / 2,
                south - 0.15,
                z + 2.86 + i * 0.145,
                door_x - west - 0.12,
                0.19,
                0.087,
                colors['huiRiser'],
            )
    for y in (south + 0.4, south + glass_width, north - 0.45):
        mesh.cylinder(
            east - 0.50,
            y,
            z + (soffit - 0.36) / 2,
            0.43,
            soffit + 0.36,
            trim,
            16 if detail else 10,
        )

    ymid = (south + glass_width + north) / 2
    width = 3.0
    first_x = east - 0.62
    steps, tread, rise = 14, 0.30, 0.16
    for n in range(steps):
        h = (n + 1) * rise
        mesh.box(
            first_x - (n + 0.5) * tread,
            ymid,
            z + (h - 0.38) / 2,
            tread,
            width,
            h + 0.38,
            stone,
        )
    last_x = first_x - steps * tread
    walk_height = steps * rise
    mesh.box(
        (west + last_x) / 2,
        ymid,
        z + walk_height - 0.10,
        last_x - west,
        width,
        0.20,
        trim,
    )
    for y in (ymid - width / 2 + 0.10, ymid + width / 2 - 0.10):
        for n in (0, 4, 8, 13):
            x = first_x - (n + 0.5) * tread
            foot = z + (n + 1) * rise
            mesh.line((x, y, foot), (x, y, foot + 0.89), 0.038, rail, 6)
        for offset in (0.89, 0.68, 0.47, 0.26) if detail else (0.89,):
            mesh.line(
                (first_x - tread / 2, y, z + rise + offset),
                (last_x + tread / 2, y, z + walk_height + offset),
                0.045,
                rail,
                8,
            )
            mesh.line(
                (last_x + tread / 2, y, z + walk_height + offset),
                (west + 0.03, y, z + walk_height + offset),
                0.045,
                rail,
                8,
            )
    # In the frontal photograph a white horizontal slab and an open railing
    # cross the bay above the stair mouth. The route behind it is occluded.
    balcony_front = east - 1.55
    balcony_back = balcony_front - 1.65
    slab_level = 4.32
    bay_width = north - south - glass_width
    mesh.box(
        (balcony_front + balcony_back) / 2,
        ymid,
        z + slab_level - 0.18,
        balcony_front - balcony_back,
        bay_width,
        0.36,
        trim,
    )
    for fraction in (0.04, 0.34, 0.66, 0.96):
        y = north - bay_width * fraction
        mesh.line(
            (balcony_front - 0.07, y, z + slab_level),
            (balcony_front - 0.07, y, z + slab_level + 0.88),
            0.035,
            rail,
            6,
        )
    for h in (0.25, 0.46, 0.67, 0.88) if detail else (0.88,):
        mesh.line(
            (balcony_front - 0.07, north - bay_width, z + slab_level + h),
            (balcony_front - 0.07, north, z + slab_level + h),
            0.045,
            rail,
            8,
        )
    # Street views show hard paving between the two thresholds and Yanshan
    # Road. Fit the outer lip to eight samples of the existing campus road;
    # the relative rise is model registration, not a surveyed outdoor grade.
    road_samples = (
        (-1.00, 9.7, 0.403),
        (0.94, 9.7, 0.481),
        (2.89, 9.8, 0.537),
        (4.83, 9.8, 0.58),
        (6.77, 9.8, 0.617),
        (8.72, 9.8, 0.656),
        (10.66, 9.8, 0.675),
        (12.60, 9.9, 0.678),
    )
    previous = None
    for offset, span, rise_at_road in road_samples:
        y = south + offset
        row = [
            (west, y, z + 0.035),
            (east + 1, y, z + 0.035),
            (east + span + 0.12, y, z + rise_at_road - 0.018),
        ]
        if previous is not None:
            for a, b, c, d in zip(previous, previous[1:], row, row[1:]):
                mesh.face([a, b, d, c], colors['path'])
        previous = row
        if offset in (road_samples[0][0], road_samples[-1][0]):
            for a, b in zip(row, row[1:]):
                side = [(a[0], y, z - 0.12), (b[0], y, z - 0.12), b, a]
                mesh.face(side if offset < 0 else side[::-1], trim)
    return mesh


def arcade_stair(m, c, detail, front, start, *, inset=2.62, width=2.36):
    """Two visible straight runs behind the columns with an intermediate landing."""
    trim, rail = c['huicuiTrim'], c['huiAluminium']
    y = front - inset
    foot = start
    level = 0.58
    for n, landing in [(18, 1.66), (10, 3.95)]:
        run = n * 0.318
        top = level + n * 0.165
        end = foot + run
        # Sloped soffit under a stepped silhouette; keep the space beneath open.
        for i in range(n):
            h = level + (i + 1) * 0.165
            m.box(foot + (i + 0.5) * 0.318, y, h - 0.13, 0.32, width, 0.26, trim)
        for side in (-1, 1):
            edge = y + side * width / 2
            q = [
                (foot, edge, level - 0.43),
                (end, edge, top - 0.43),
                (end, edge, top),
                (foot, edge, level),
            ]
            m.face(q if side < 0 else q[::-1], trim)
            m.face(
                [
                    (foot, edge, level - 0.43),
                    (end, edge, top - 0.43),
                    (end, y, top - 0.43),
                    (foot, y, level - 0.43),
                ][::side],
                trim,
            )
            for dist in [run * i / 4 for i in range(5)]:
                h = level + (top - level) * dist / run
                m.box(foot + dist, edge, h + 0.53, 0.047, 0.054, 1.12, rail)
            for dz in (0.24, 0.40, 0.56, 0.72, 0.88, 1.05) if detail else (0.52, 1.05):
                m.line((foot, edge, level + dz), (end, edge, top + dz), 0.026, rail, 5)
                m.box(end + landing / 2, edge, top + dz, landing, 0.052, 0.052, rail)
            for i in range(1, round(landing) + 1):
                m.box(
                    end + i * landing / round(landing),
                    edge,
                    top + 0.52,
                    0.054,
                    0.054,
                    1.07,
                    rail,
                )
        m.box(end + landing / 2, y, top - 0.23, landing, width, 0.46, trim)
        m.box(end + 0.11, y, top / 2, 0.22, width - 0.12, top, trim)
        foot, level = end + landing, top
