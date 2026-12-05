"""Library architectural study: mapped courtyard and axis, 2026 front reference.
North door dimensions follow the 2026 procurement; other dimensions are estimates.
"""

import math

from geometry import Mesh
from library_courtyard import court_boundary, library_court
from library_elevations import (
    end_door,
    finishes,
    north_crowns,
    north_portico,
    south_shell,
    tapered_piers,
    west_roof_lanterns,
    wing_wall,
)
from library_facades import (
    canopy_ends,
    end_window_bays,
    roof_grid,
    south_forecourt,
    south_screen,
)
from library_site_paving import site_paving
from south_gate import inscription


def edge_frame(a, b):
    dx = b[0] - a[0]
    dy = b[1] - a[1]
    length = math.hypot(dx, dy)
    return length, math.atan2(dy, dx), dx / length, dy / length


def outline_edges(part):
    for poly in part['polygons']:
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly[0], poly[0][1:]))
        sign = 1 if area > 0 else -1
        for ring in poly:
            for a, b in zip(ring, ring[1:]):
                ln, angle, dx, dy = edge_frame(a, b)
                if ln <= 0.6:
                    continue
                nx, ny = sign * dy, -sign * dx
                # The south front has an uninterrupted vertical glass bay.
                # Split its baseline so the side ribbons end at the glass jambs.
                if ny < -0.99 and max(a[1], b[1]) < -35 and ln > 60:
                    ts = sorted(
                        (0, 1, *((x - a[0]) / (b[0] - a[0]) for x in (-11.9, 15.5)))
                    )
                    for start, end in zip(ts, ts[1:]):
                        u = (a[0] + dx * ln * start, a[1] + dy * ln * start)
                        v = (a[0] + dx * ln * end, a[1] + dy * ln * end)
                        yield u, v, (end - start) * ln, angle, nx, ny
                else:
                    yield a, b, ln, angle, nx, ny


def library(l, b, z, C, detail):
    m = Mesh()
    C = finishes(C)
    envelope = b['architecture']
    stone = C['libraryStone']
    trim = C['libraryTrim']
    glass = C['libraryGlass']
    metal = C['libraryMullion']
    body = Mesh()
    windows = Mesh()
    bands = Mesh()
    frames = Mesh()
    pergolas = Mesh()
    entrance = Mesh()
    stairs = Mesh()
    ends = Mesh()
    court = envelope['courtyard']
    for part in envelope['parts']:
        h = part['height']
        if part['name'] == '南楼十一层主体':
            body.extend(south_shell(part, z, C))
        else:
            body.extrude(
                part['polygons'],
                part['triangles'],
                z,
                h,
                C['libraryTile'],
                C['paleRoof'],
            )
        floors = part['levels']
        for a, bb, ln, angle, nx, ny in outline_edges(part):
            dx = (bb[0] - a[0]) / ln
            dy = (bb[1] - a[1]) / ln

            def box_at(t, out, zz, w, depth, hh, mat, target=windows):
                target.box(
                    a[0] + dx * t + nx * out,
                    a[1] + dy * t + ny * out,
                    z + zz,
                    w,
                    depth,
                    hh,
                    mat,
                    angle,
                )

            if court_boundary(a, bb, court):
                continue
            # Geometric sill lines and a parapet follow every mapped recess / inner ring.
            box_at(ln / 2, 0.03, h + 0.42, ln, 0.34, 0.84, stone, bands)
            box_at(ln / 2, 0.04, h + 0.88, ln + 0.22, 0.55, 0.12, trim, bands)
            # This central north wall has a continuous glazed panel, not the
            # generic horizontal ribbons. Its panel is built below the loop.
            if part['name'] == '北楼中央阅览区' and ny > 0.9 and min(a[1], bb[1]) > 26:
                continue
            mx, my = (a[0] + bb[0]) / 2, (a[1] + bb[1]) / 2
            if ny < -0.99 and my < -35 and -11.9 < mx < 15.5:
                continue
            south_end = next(
                (
                    r
                    for r in court['wingReturns']
                    if abs(mx - r['outerCorner'][0]) < 0.02
                    and my < -10
                    and abs(nx) > 0.99
                ),
                None,
            )
            if abs(nx) > 0.99 and (mx < -49 or mx > 50) and (ln > 18 or south_end):
                ends.extend(
                    end_window_bays(a, bb, ln, angle, nx, ny, h, floors, z, C, detail)
                )
                door_a, door_b = a, bb
                if south_end:
                    # Keep the outer small entrance at its surveyed pre-correction station.
                    corner = south_end['outerCorner']
                    door_a, door_b = (corner, bb) if a[1] > bb[1] else (a, corner)
                ends.extend(
                    end_door(
                        door_a,
                        door_b,
                        math.dist(door_a, door_b),
                        angle,
                        nx,
                        ny,
                        z,
                        C,
                        detail,
                    )
                )
                continue
            kind = None
            if ny < -0.99 and my < -35 and ln > 15:
                kind = 'south-front'
            elif ny < -0.99 and -28.1 < my < -27.3 and abs(mx) > 38:
                kind = 'south-pierced'
            elif ny > 0.99 and my > 35 and ln > 18:
                kind = 'north-front'
            elif abs(nx) > 0.99 and 35 < abs(mx) < 40 and 26 < my < 30 and ln > 13:
                kind = 'north-turn'
            elif (
                abs(ny) > 0.99
                and abs(mx) > 39
                and (
                    20 < my < 23
                    or 0.3 < my < 0.55
                    or any(
                        abs(my - r['newEdge'][0][1]) < 0.03
                        for r in court['wingReturns']
                    )
                )
            ):
                kind = 'north-pierced' if floors == 6 else 'south-pierced'
            if kind:
                ends.extend(
                    wing_wall(a, bb, ln, angle, nx, ny, h, floors, z, C, detail, kind)
                )
                continue
            # Interior section cuts touch the adjoining solid. Keep their exposed
            # upper courses, omit the buried glass and trim on both sides.
            buried = 0
            if (
                abs(my + 0.1) < 0.015
                or abs(my + 6.85) < 0.015
                or abs(my + 12.1) < 0.015
                or abs(mx + 32) < 0.015
                or abs(mx - 35.5) < 0.015
                or abs(mx + 13.38) < 0.015
                and my < 26.8
                or abs(mx - 12.30) < 0.015
                and my < 26.8
            ):
                buried = 26.0
            for f in range(floors):
                if (f + 1) * h / floors <= buried:
                    continue
                zz = 0.6 + (f + 0.5) * (h - 0.9) / floors
                fh = (h - 0.9) / floors
                box_at(ln / 2, 0.10, zz, ln - 0.45, 0.12, fh * 0.62, glass)
                box_at(ln / 2, 0.20, zz + fh * 0.36, ln, 0.32, 0.20, trim, bands)
                count = max(1, round(ln / (1.35 if detail else 4.2)))
                for j in range(count + 1):
                    box_at(
                        0.25 + (ln - 0.5) * j / count,
                        0.20,
                        zz,
                        0.065 if detail else 0.10,
                        0.12,
                        fh * 0.65,
                        metal,
                    )
                if detail:
                    box_at(ln / 2, 0.22, zz + 0.12, ln - 0.5, 0.13, 0.055, metal)
                    # Top-floor grouped square openings interrupt the continuous glazing.
                    if f == floors - 1:
                        for j in range(max(1, int(ln / 4.2))):
                            box_at(
                                (j + 0.5) * ln / max(1, int(ln / 4.2)),
                                0.30,
                                zz,
                                0.5,
                                0.30,
                                fh * 0.73,
                                stone,
                            )
                    # Abstract meander frieze, real geometry above the alternating window bands.
                    if f % 2 == 0 and ln > 4:
                        for j in range(int(ln / 2.4)):
                            t = (j + 0.5) * ln / int(ln / 2.4)
                            zz2 = zz + fh * 0.5
                            for dz in [-0.22, 0.22]:
                                box_at(t, 0.24, zz2 + dz, 2.1, 0.07, 0.06, trim, bands)
                            for dt in [-1.02, 1.02]:
                                box_at(t + dt, 0.24, zz2, 0.06, 0.07, 0.44, trim, bands)
                            box_at(t, 0.24, zz2, 1.25, 0.07, 0.06, trim, bands)
    # The paired pale motifs face the sculpture on the NORTH side. Dimensions
    # follow the mapped 25.7 m recess, not the much wider south building front.
    front = -35.25
    north_face = 26.89
    panel_x = -0.55
    windows.box(
        panel_x, north_face + 0.13, z + 17.0, 24.8, 0.18, 13.0, C['libraryNorthGlazing']
    )
    for j in range(21):
        windows.box(
            panel_x - 12.4 + j * 1.24,
            north_face + 0.25,
            z + 17.0,
            0.065,
            0.14,
            13.0,
            metal,
        )
    for zz in range(11, 24):
        windows.box(panel_x, north_face + 0.25, z + zz, 24.8, 0.14, 0.055, metal)
    # Punched transom and the open gallery above the central reading-room screen.
    for j in range(7):
        xx = panel_x + (j - 3) * 3.35
        windows.box(xx, north_face + 0.18, z + 25.25, 2.74, 0.22, 1.48, glass)
        for slot in (-1, 1):
            frames.box(
                xx + slot * 0.96, north_face + 0.34, z + 25.25, 0.15, 0.14, 1.52, stone
            )
        frames.box(xx, north_face + 0.34, z + 25.49, 2.75, 0.14, 0.16, stone)
    for xx in [panel_x - 6.25, panel_x + 6.25]:
        for sx in [-1, 1]:
            frames.box(
                xx + sx * 4.9, north_face + 0.39, z + 17.5, 0.55, 0.35, 6.0, trim
            )
        for zz in [14.5, 17.5, 20.5]:
            frames.box(xx, north_face + 0.39, z + zz, 10.3, 0.35, 0.38, trim)

    # Roof image (2025-03-25): two longitudinal grids, shallow court notch
    # in the south grid, no tall freestanding pergolas on the outboard roofs.
    pergolas.extend(roof_grid(1.8, -24.9, 47, 18.0, 48.23, z, C, detail, notch=True))
    pergolas.extend(roof_grid(-0.55, 16.2, 47, 18.2, 27.4, z, C, detail))
    for side in (-1, 1):
        for edge_y in (7.1, 25.3):
            for distance in (15.67, 23.50):
                pergolas.box(
                    -0.55 + side * distance, edge_y, z + 27.3, 0.58, 0.65, 0.20, trim
                )
    for x in (-2.9, 6.5):
        pergolas.box(x, -20.4, z + 47.12, 0.58, 0.65, 2.22, trim)
    pergolas.extend(north_crowns(-0.55, z, C, detail))
    pergolas.extend(west_roof_lanterns(z, C, detail))
    entrance.extend(canopy_ends(1.8, front - 5.3, -1, z, C, False))
    # Eight columns in the 2019 south view; a wider bay marks the main doors.
    entrance.box(1.8, front - 2.9, z + 10.7, 43, 6.6, 0.85, stone)
    entrance.box(1.8, front - 3.2, z + 11.22, 45, 7.4, 0.25, trim)
    entrance.box(1.8, front - 4.7, z + 12.5, 20, 1.25, 2.55, stone)
    # A recessed name field and a freestanding coping are visible from the south road.
    # Keep the original lettering fixed on the recessed backing plane.
    for side in (-1, 1):
        entrance.box(1.8 + side * 8.25, front - 5.45, z + 12.50, 3.5, 0.25, 2.55, stone)
    entrance.box(1.8, front - 5.45, z + 13.54, 13.0, 0.25, 0.47, stone)
    for axis in (-8.8, -4.5, 4.5, 8.8):
        entrance.box(1.8 + axis, front - 4.77, z + 14.05, 0.42, 0.72, 0.55, stone)
    entrance.box(1.8, front - 4.77, z + 14.46, 21.5, 2.16, 0.27, stone)
    entrance.box(1.8, front - 4.77, z + 14.67, 22.0, 2.53, 0.15, trim)
    for offset in (-19.0, -14.20, -9.39, -4.59, 4.59, 9.39, 14.20, 19.0):
        xx = 1.8 + offset
        entrance.cylinder(
            xx, front - 4.7, z + 5.9, 0.57, 8.8, trim, 24 if detail else 12, topr=0.49
        )
        for hh, rr in [(1.5, 0.78), (10.2, 0.7)]:
            entrance.cylinder(
                xx, front - 4.7, z + hh, rr, 0.27, stone, 20 if detail else 10
            )
    # The door lies behind the column line and the inboard cheek of the deep hall.
    rear = front + 3.46
    for j in range(4):
        xx = 1.8 + (j - 1.5) * 1.22
        windows.box(xx, rear, z + 2.89, 1.17, 0.08, 2.90, C['libraryLobbyGlass'])
        if detail:
            frames.box(xx + 0.52, rear - 0.07, z + 2.89, 0.055, 0.09, 2.90, metal)
    frames.box(1.8, rear - 0.04, z + 4.39, 5.12, 0.22, 0.22, stone)
    for side in (-1, 1):
        frames.box(1.8 + side * 2.48, rear - 0.04, z + 2.90, 0.18, 0.22, 2.92, stone)
    for j in range(12):
        stairs.box(
            1.8,
            front - 7.2 + j * 0.22,
            z + 0.06 * (j + 1),
            44,
            5.7 - j * 0.44,
            0.12 * (j + 1),
            stone,
        )
    if detail:
        for xx in [-19, 1.8, 22.6]:
            a = (xx, front - 9.5, z + 1.05)
            bb = (xx, front - 4.5, z + 2.3)
            stairs.line(a, bb, 0.045, metal, 8)
            for t in [0, 0.25, 0.5, 0.75, 1]:
                yy = a[1] + (bb[1] - a[1]) * t
                hh = 1.05 + 1.25 * t
                stairs.line((xx, yy, z + hh - 0.85), (xx, yy, z + hh), 0.035, metal, 6)
    for name, part in [
        ('01_真实轮廓与内院', body),
        ('02_分格玻璃幕墙', windows),
        ('03_层间腰线与回纹', bands),
        ('04_幕墙框架', frames),
        ('05_镂空檐架', pergolas),
        ('06_南侧八柱入口', entrance),
        ('07_台阶与扶手', stairs),
    ]:
        m.add_part(name, part)
    m.add_part('13_南立面通高玻璃与横向花格', south_screen(1.8, front, z, C, detail))
    m.add_part('14_南门实墙双塔与挑檐', tapered_piers(1.8, front, z, C, False, detail))
    m.add_part('15_北翼石墩与外挑檐板', tapered_piers(-0.55, 32.42, z, C, True, detail))
    m.add_part('18_南门阶前硬铺与接地', south_forecourt(z, C, detail))

    m.add_part('16_双侧凸窗与各翼窗墙', ends)
    m.add_part(
        '08_立体馆名',
        inscription(
            '图 书 馆',
            1.8,
            front - 5.39,
            z + 12.55,
            10.3,
            1.30,
            C['libraryInk'],
            False,
            flat=not detail,
            curve_resolution=3 if detail else 1,
        ),
    )
    # North entrance occupies the mapped 25.7 m central recess, facing local +Y.
    # Official 2026-05-26 specification: opening 6.60 x 2.55 m, six 1 x 2.25 m panes.
    spec = envelope['northEntry']
    north = north_portico(spec['centerX'], z, C, detail)
    doors = Mesh()
    north_steps = Mesh()
    cx = spec['centerX']
    wall = 27.25
    landing = spec['landingHeight']
    # Stone ground-floor infill hides the generic ribbon windows behind the portal.
    north.box(cx, 27.08, z + 3.5, 25.5, 0.28, 7.0, stone)

    # North name panel and open coping, measured against the central column bay.
    north.box(cx, 38.23, z + 11.56, 16.9, 0.8, 3.08, stone)
    for sx in (-1, 1):
        north.box(cx + sx * 6.975, 38.66, z + 11.56, 2.95, 0.26, 3.08, stone)
    for zz in (10.27, 12.85):
        north.box(cx, 38.66, z + zz, 11.0, 0.26, 0.50, stone)
    for axis in (-8.1, -4.1, 4.1, 8.1):
        for offset in (-0.19, 0.19):
            north.box(cx + axis + offset, 38.25, z + 13.38, 0.27, 0.54, 0.56, trim)
    # The pale lip flares outward above a narrower soffit in both photographs.
    lower = [
        (cx + sx * 8.65, 38.25 + sy * 0.76, z + 13.66)
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    upper = [
        (cx + sx * 9.40, 38.25 + sy * 1.06, z + 14.21)
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))
    ]
    north.face(lower[::-1], trim)
    for i in range(4):
        j = (i + 1) % 4
        north.face([lower[i], lower[j], upper[j], upper[i]], trim)
    north.box(cx, 38.25, z + 14.28, 18.8, 2.12, 0.14, trim)
    # The 6.6 m opening is the inner dimension of the marble surround.
    for xx in [cx - 3.48, cx + 3.48]:
        doors.box(xx, wall + 0.14, z + landing + 1.275, 0.36, 0.40, 2.55, trim)
    doors.box(cx, wall + 0.14, z + landing + 2.73, 7.32, 0.40, 0.36, trim)
    doors.box(cx, wall + 0.37, z + landing + 2.40, 6.60, 0.20, 0.30, C['metal'])
    doors.box(cx, wall + 0.03, z + landing + 1.125, 6.6, 0.10, 2.25, metal)
    for j in range(6):
        xx = cx + (j - 2.5) * 1.10
        doors.box(xx, wall + 0.12, z + landing + 1.125, 1.0, 0.024, 2.25, glass)
        if detail:
            for dz in [0.08, 2.17]:
                doors.box(
                    xx, wall + 0.15, z + landing + dz, 1.0, 0.045, 0.07, C['metal']
                )
            # A narrow safety stripe and handles on the outside leaves.
            doors.box(xx, wall + 0.15, z + landing + 1.05, 1.0, 0.035, 0.065, trim)
            if j in (0, 5):
                doors.line(
                    (xx, wall + 0.23, z + landing + 0.85),
                    (xx, wall + 0.23, z + landing + 1.45),
                    0.025,
                    C['metal'],
                    8,
                )
    if detail:
        doors.box(cx, wall + 0.50, z + landing + 2.46, 0.22, 0.13, 0.095, C['dark'])
    north_steps.box(
        cx,
        spec['platformFrontY'] - spec['platformDepth'] / 2,
        z + landing / 2,
        spec['width'],
        spec['platformDepth'],
        landing,
        stone,
    )
    for j in range(spec['stepCount']):
        depth = (spec['stepCount'] - j) * spec['stepRun']
        height = (j + 1) * spec['stepRise']
        north_steps.box(
            cx,
            spec['platformFrontY'] + depth / 2,
            z + height / 2,
            spec['width'],
            depth,
            height,
            stone,
        )
    if detail:
        for xx in [cx - 12.3, cx + 12.3]:
            north_steps.line(
                (xx, 39.15, z + 0.95), (xx, 36.35, z + 2.0), 0.04, metal, 8
            )
            for t in [0, 0.5, 1]:
                yy = 39.15 - 2.8 * t
                hh = 0.95 + 1.05 * t
                north_steps.line(
                    (xx, yy, z + hh - 0.85), (xx, yy, z + hh), 0.035, metal, 6
                )
    m.add_part('09_北入口八柱与采光廊', north)
    m.add_part('10_北门感应玻璃门', doors)
    m.add_part('11_北入口平台台阶', north_steps)
    north_sign = Mesh()
    for i, glyph in enumerate('图书馆'):
        xx = cx + (1 - i) * 2.90
        letter = inscription(
            glyph,
            xx,
            38.65,
            z + 11.56,
            1.30,
            1.24,
            C['libraryInk'],
            False,
            flat=not detail,
            curve_resolution=3 if detail else 1,
        )
        letter.rotate_z(xx, 38.65, math.pi)
        north_sign.extend(letter)
    m.add_part('12_北向立体馆名', north_sign)
    m.add_part('19_馆周实景铺装', site_paving(z, C, detail))
    m.add_part(
        '20_中庭石板与开放阅览廊',
        library_court(
            court,
            z,
            C,
            detail,
            max(p['height'] for p in envelope['parts']),
            next(
                p['height'] for p in envelope['parts'] if p['name'] == '北楼中央阅览区'
            ),
        ),
    )
    # Local axes are derived from the OSM edge, never a north-aligned bounding box.
    m.rotate_z(0, 0, envelope['angle'])
    ox, oy = envelope['origin']
    m.v = [(x + ox, y + oy, zz) for x, y, zz in m.v]
    return m
