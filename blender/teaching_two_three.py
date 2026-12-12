"""West campus Teaching 2/3. Building coordinates are derived from each mapped ring."""

import math
from pathlib import Path

from mathutils import Vector

from geometry import Mesh, tile_material
from humanities_facades import finish
from south_gate import inscription
from teaching_footprints import SECOND, THIRD, THIRD_WEST_LEVELS, roof_layout
from teaching_footprints import architectural_frame as architectural_frame

IDS = {THIRD}  # Teaching 2 follows the landmark dispatcher.


def roof_surface(mesh, ring, height, split, datum, roof, tile):
    xs = sorted({p[0] for p in ring} | {split})
    ys = sorted({p[1] for p in ring})
    for x0, x1 in zip(xs, xs[1:]):
        x = (x0 + x1) / 2
        hits = sorted(
            a[1]
            for a, b in zip(ring, ring[1:] + ring[:1])
            if min(a[0], b[0]) < x < max(a[0], b[0])
        )
        for south, north in zip(hits[::2], hits[1::2]):
            h = datum + height(x)
            mesh.face(
                [(x0, south, h), (x1, south, h), (x1, north, h), (x0, north, h)], roof
            )
    if height(split - 0.1) == height(split + 0.1):
        return
    for south, north in zip(ys, ys[1:]):
        y = (south + north) / 2
        crossings = sorted(
            a[0]
            for a, b in zip(ring, ring[1:] + ring[:1])
            if min(a[1], b[1]) < y < max(a[1], b[1])
        )
        if any(a < split <= b for a, b in zip(crossings[::2], crossings[1::2])) and any(
            a <= split < b for a, b in zip(crossings[::2], crossings[1::2])
        ):
            lo, hi = datum + height(split - 0.1), datum + height(split + 0.1)
            mesh.face(
                [
                    (split, north, lo),
                    (split, south, lo),
                    (split, south, hi),
                    (split, north, hi),
                ],
                tile,
            )


def ramp(mesh, a, b, width, thick, mat):
    """Sloping rectangular solid with a level cross section, along either horizontal axis."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    span = math.hypot(dx, dy)
    px, py = -dy / span * width / 2, dx / span * width / 2
    rim = [
        (a[0] - px, a[1] - py, a[2]),
        (b[0] - px, b[1] - py, b[2]),
        (b[0] + px, b[1] + py, b[2]),
        (a[0] + px, a[1] + py, a[2]),
    ]
    base = [(x, y, z - thick) for x, y, z in rim]
    mesh.face(rim, mat)
    mesh.face(base[::-1], mat)
    for i in range(4):
        j = (i + 1) % 4
        mesh.face([base[i], base[j], rim[j], rim[i]], mat)


def staircase(mesh, a, b, width, tile, metal, detail, rail_side, *, ground_entry=False):
    dx, dy, dz = (v - u for u, v in zip(a, b))
    span = math.hypot(dx, dy)
    nx, ny = -dy / span, dx / span
    ramp(mesh, a, b, width, 0.18, tile)
    if detail or ground_entry:
        steps = max(2, round(abs(dz) / 0.17))
        for i in range(steps if detail else 1):
            t = (i + 0.5) / steps
            mesh.box(
                a[0] + dx * t,
                a[1] + dy * t,
                a[2] + (i + 1) * dz / steps - abs(dz) / steps / 2,
                span / steps,
                width,
                abs(dz) / steps,
                tile,
                math.atan2(dy, dx),
            )
    sign = rail_side * (width / 2 - 0.07)
    p = (a[0] + nx * sign, a[1] + ny * sign, a[2] + 0.69)
    q = (b[0] + nx * sign, b[1] + ny * sign, b[2] + 0.69)
    ramp(mesh, p, q, 0.13, 0.73, tile)
    if detail:
        mesh.line((p[0], p[1], p[2] + 0.18), (q[0], q[1], q[2] + 0.18), 0.033, metal)
        for t in (0.02, 0.50, 0.98):
            mesh.box(
                p[0] + dx * t,
                p[1] + dy * t,
                p[2] + dz * t + 0.09,
                0.05,
                0.05,
                0.18,
                metal,
            )


def rail(mesh, a, b, metal):
    mesh.line(a, b, 0.03, metal)
    for t in (0.04, 0.5, 0.96):
        x, y, h = (u + t * (v - u) for u, v in zip(a, b))
        mesh.box(x, y, h - 0.095, 0.04, 0.04, 0.20, metal)


def outside_stairs(mesh, ring, z, story, levels, tile, metal, detail):
    # The east stair has two parallel flights, intermediate projecting landings
    # and an open frame. The west gable has a single-storey straight approach.
    east, north = ring[4]
    south = ring[5][1]
    center = (north + south) / 2
    inner, outer = east + 2.2, east + 6.55
    width = 2.12
    # Full-width cross gallery behind the projecting switchback.
    extent = (north - south) / 2
    top = z + levels * story
    for side in (-1, 1):
        for y in (width + 0.18, extent - 0.24):
            mesh.box(
                inner - 0.18,
                center + side * y,
                (top + z) / 2,
                0.50,
                0.48,
                top - z,
                tile,
            )
    mesh.box(outer - 0.21, center, (top + z) / 2, 0.40, 0.34, top - z, tile)
    for level in range(levels):
        floor = z + level * story
        mesh.box(east + 1.1, center, floor + 0.09, 2.2, north - south, 0.18, tile)
        if level:
            for side in (-1, 1):
                y = center + side * (extent - 0.08)
                mesh.box(east + 1.1, y, floor + 0.55, 2.2, 0.16, 0.78, tile)
                length = extent - width
                mesh.box(
                    inner - 0.08,
                    center + side * (extent + width) / 2,
                    floor + 0.55,
                    0.16,
                    length,
                    0.78,
                    tile,
                )
                if detail:
                    rail(
                        mesh,
                        (east, y, floor + 1.07),
                        (inner - 0.08, y, floor + 1.07),
                        metal,
                    )
                    rail(
                        mesh,
                        (inner - 0.08, y, floor + 1.07),
                        (inner - 0.08, center + side * width, floor + 1.07),
                        metal,
                    )
        if level == levels - 1:
            # No outbound flight on the top floor.
            mesh.box(
                inner - 0.08, center - width / 2, floor + 0.55, 0.16, width, 0.78, tile
            )
            if detail:
                rail(
                    mesh,
                    (inner - 0.08, center - width, floor + 1.07),
                    (inner - 0.08, center, floor + 1.07),
                    metal,
                )
            break
        # Both flights meet the same intermediate landing at their east ends.
        half = floor + 0.18 + story / 2
        staircase(
            mesh,
            (inner, center - width / 2, floor + 0.18),
            (outer, center - width / 2, half),
            width,
            tile,
            metal,
            detail,
            -1,
        )
        staircase(
            mesh,
            (outer, center + width / 2, half),
            (inner, center + width / 2, floor + story + 0.18),
            width,
            tile,
            metal,
            detail,
            -1,
        )
        mesh.box(outer + 0.79, center, half - 0.10, 1.58, width * 2 + 0.25, 0.20, tile)
        mesh.box(outer + 1.51, center, half + 0.34, 0.14, width * 2 + 0.25, 0.68, tile)
        for side in (-1, 1):
            mesh.box(
                outer + 0.78, center + side * width, half + 0.34, 1.56, 0.14, 0.68, tile
            )
            if detail:
                y = center + side * (width - 0.07)
                rail(
                    mesh, (outer, y, half + 0.87), (outer + 1.51, y, half + 0.87), metal
                )
        if detail:
            rail(
                mesh,
                (outer + 1.51, center - width + 0.07, half + 0.87),
                (outer + 1.51, center + width - 0.07, half + 0.87),
                metal,
            )
    mesh.box(east + 1.18, center, top - 0.12, 2.36, north - south, 0.24, tile)
    mesh.box(
        (inner + outer) / 2 + 0.87,
        center,
        top - 0.09,
        outer - inner + 1.42,
        2 * width + 0.25,
        0.18,
        tile,
    )
    west, south_end = ring[10]
    north_end = ring[11][1]
    x = west - 1.08
    start = north_end - 0.48
    mid = (north_end + south_end) / 2 + 1
    half = z + story / 2
    # Shipped terrain is 0.39 m below the foundation at the toe centre.
    # The path crosses only the outer part of the tread. Keep the half landing level.
    toe = z - 0.39
    staircase(
        mesh,
        (x, start, toe),
        (x, mid + 0.7, half),
        1.95,
        tile,
        metal,
        detail,
        -1,
        ground_entry=True,
    )
    pier_base = z - 0.46
    mesh.box(x, mid, (pier_base + half) / 2, 0.34, 0.42, half - pier_base, tile)
    mesh.box(x, mid, half - 0.1, 1.95, 1.4, 0.20, tile)
    mesh.box(west - 1.99, mid, half + 0.33, 0.13, 1.4, 0.69, tile)
    staircase(
        mesh,
        (x, mid - 0.7, half),
        (x, south_end + 1.50, z + story),
        1.95,
        tile,
        metal,
        detail,
        -1,
    )
    # The approach is set off the gable. Return the door landing to the wall.
    outer_edge = x - 1.95 / 2
    mesh.box(
        (outer_edge + west) / 2,
        south_end + 0.375,
        z + story - 0.10,
        west - outer_edge,
        2.25,
        0.20,
        tile,
    )
    mesh.box(west - 1.99, south_end + 0.375, z + story + 0.33, 0.13, 2.25, 0.69, tile)
    mesh.box(west - 0.98, south_end - 0.68, z + story + 0.33, 1.94, 0.14, 0.69, tile)
    if detail:
        rail(
            mesh,
            (west - 1.99, mid + 0.7, half + 0.87),
            (west - 1.99, mid - 0.7, half + 0.87),
            metal,
        )
        h = z + story + 0.87
        rail(
            mesh,
            (west - 1.99, south_end + 1.5, h),
            (west - 1.99, south_end - 0.68, h),
            metal,
        )
        rail(
            mesh, (west - 1.99, south_end - 0.68, h), (west, south_end - 0.68, h), metal
        )


def build(b, z, colors, detail):
    second = b['id'] == SECOND
    if second:
        # The existing landmark stores its sampled slab datum at Blender's vertex precision.
        z = Vector((0, 0, z)).z
    ring, angle, split = roof_layout(b)
    tile = finish(colors, 'teaching23Ivory', (0.70, 0.63, 0.53), 0.84)
    rose = finish(colors, 'teaching2Rose', (0.58, 0.34, 0.33), 0.83)
    stone = finish(colors, 'teaching23GreyBase', (0.34, 0.36, 0.35), 0.92)
    glass = finish(colors, 'teaching23SashGlass', (0.15, 0.20, 0.22), 0.40)
    metal = finish(colors, 'teaching23Aluminium', (0.50, 0.53, 0.52), 0.55)
    door_mat = finish(colors, 'teaching23Door', (0.095, 0.065, 0.052), 0.67)
    roofmat = finish(colors, 'teaching23Roof', (0.24, 0.25, 0.23), 0.94)
    body, roof, windows, walks, stairs, nameplate = [Mesh() for _ in range(6)]
    if detail:
        textured = []
        for name, base in [
            ('ivory', (0.70, 0.63, 0.53)),
            ('rose', (0.58, 0.34, 0.33)),
            ('plinth', (0.34, 0.36, 0.35)),
        ]:
            key = 'teaching23Ceramic-' + name
            tile_material(
                colors,
                key,
                Path(__file__).with_name('textures') / f'teaching23-{name}.png',
                base,
                0.82,
            )
            textured.append(colors[key])
        tile, rose, stone = textured
    levels = int(b['levels'])
    story = b['height'] / levels

    def stories(x):
        return levels if second or x >= split else THIRD_WEST_LEVELS

    roof_surface(roof, ring, lambda x: stories(x) * story, split, z, roofmat, tile)
    for edge, (a, b_end) in enumerate(zip(ring, ring[1:] + ring[:1])):
        dx, dy = b_end[0] - a[0], b_end[1] - a[1]
        length = math.hypot(dx, dy)
        tx, ty = dx / length, dy / length
        nx, ny = -ty, tx
        heading = math.atan2(ty, tx)

        def point(t, out, h):
            return (a[0] + t * tx + out * nx, a[1] + t * ty + out * ny, z + h)

        def box(m, t, out, h, w, d, sz, mat):
            m.box(*point(t, out, h), w, d, sz, mat, heading)

        def panel(m, start, end, out, bottom, top, mat):
            m.face(
                [
                    point(end, out, bottom),
                    point(start, out, bottom),
                    point(start, out, top),
                    point(end, out, top),
                ],
                mat,
            )

        def opening(t, offset, sill, head, width, door, grille):
            left, right = t - width / 2, t + width / 2
            # Build the four reveals around an actual opening in the wall.
            back = offset - (0.29 if door else 0.17)
            rim = [(left, sill), (right, sill), (right, head), (left, head)]
            for (u, v), (p, q) in zip(rim, rim[1:] + rim[:1]):
                body.face(
                    [
                        point(u, offset, v),
                        point(u, back, v),
                        point(p, back, q),
                        point(p, offset, q),
                    ],
                    tile,
                )
            panel(windows, left, right, back, sill, head, glass)
            transom = head - 0.42
            box(windows, t, back + 0.036, transom, width, 0.085, 0.065, metal)
            if door:
                double = width > 1.5
                for x in (
                    [left + 0.045, t, right - 0.045]
                    if double
                    else [left + 0.045, right - 0.045]
                ):
                    box(
                        windows,
                        x,
                        back + 0.04,
                        (head + sill) / 2,
                        0.08,
                        0.09,
                        head - sill,
                        metal,
                    )
                panel(
                    windows,
                    left,
                    right,
                    back + 0.017,
                    sill,
                    sill + (0.37 if double else 1.61),
                    door_mat,
                )
                for x in [t - 0.12, t + 0.12] if double else [right - 0.18]:
                    box(windows, x, back + 0.074, sill + 1.07, 0.036, 0.15, 0.31, metal)
            else:
                box(
                    windows,
                    t,
                    offset - 0.03,
                    sill - 0.035,
                    width + 0.09,
                    0.30,
                    0.07,
                    tile,
                )
                for k in (1, 2, 3):
                    x = left + k * width / 4
                    panel(
                        windows, x - 0.029, x + 0.029, back + 0.034, sill, head, metal
                    )
                if grille:
                    panel(
                        windows,
                        left,
                        right,
                        offset - 0.02,
                        sill + 0.76,
                        sill + 0.796,
                        metal,
                    )
                    for j in range(1, 16, 2):
                        x = left + width * j / 16
                        panel(
                            windows,
                            x - 0.012,
                            x + 0.012,
                            offset - 0.036,
                            sill,
                            head,
                            metal,
                        )

        def balcony(start, end, lo, pitch, bays):
            mid, span = (start + end) / 2, end - start
            # The terminal bays step forward, with solid returns on both sides.
            projection = (second and edge == 7) or (not second and edge == 5)
            lip = start + (pitch if second else 3 * pitch) if projection else start
            facing = rose if second else tile
            box(walks, mid, -0.89, lo, span, 1.96, 0.21, tile)
            if projection:
                x = (start + lip) / 2
                box(walks, x, 0.54, lo, lip - start, 0.90, 0.21, tile)
                box(walks, x, 0.92, lo + 0.51, lip - start, 0.14, 0.84, facing)
                for t in (start + 0.07, lip - 0.07):
                    box(walks, t, 0.43, lo + 0.51, 0.14, 0.86, 0.84, facing)
            box(walks, (lip + end) / 2, 0.02, lo + 0.51, end - lip, 0.14, 0.84, facing)
            if detail:
                for left, right, out in [(lip, end, 0.02), (start, lip, 0.92)]:
                    if right > left:
                        box(
                            walks,
                            (left + right) / 2,
                            out,
                            lo + 1.06,
                            right - left,
                            0.045,
                            0.05,
                            metal,
                        )
                        posts = math.ceil((right - left) / 2.2)
                        for j in range(posts + 1):
                            box(
                                walks,
                                left + (right - left) * j / posts,
                                out,
                                lo + 0.99,
                                0.04,
                                0.04,
                                0.14,
                                metal,
                            )
                for k in range(1, bays, 2):
                    box(
                        walks,
                        start + k * pitch,
                        -0.88,
                        lo - 0.20,
                        0.23,
                        1.87,
                        0.21,
                        tile,
                    )

        borders = [0, length]
        if (
            not second
            and abs(tx) > 0.9
            and min(a[0], b_end[0]) < split < max(a[0], b_end[0])
        ):
            borders.append((split - a[0]) / tx)
        if second and edge == 7:
            borders.append(15.8)
        if second and edge == 14:
            borders.append(length * 0.39)
        borders.sort()
        for start, end in zip(borders, borders[1:]):
            mid = (start + end) / 2
            span = end - start
            # At a height transition the end wall takes the height of its inside cell.
            n = stories(point(mid, -0.03, 0)[0])
            height = n * story
            slot = second and edge == 14 and start == 0
            core = second and edge == 9
            east = not second and edge == 4
            west = not second and edge == 10
            gallery = (
                (edge == 11 or (edge == 7 and start >= 15.8))
                if second
                else edge in (5, 7)
            )
            blank = edge in ((2, 4, 6, 8, 10, 12, 14) if second else (0, 2, 6, 8, 10))
            service = (
                detail and not gallery and edge in ((7, 13) if second else (3, 11))
            )
            wallmat = rose if second and not (gallery or blank or core) else tile
            footing = -1.10 if second else -0.50
            panel(body, start, end, 0, footing, 0, stone)
            box(roof, mid, -0.08, height + 0.11, span, 0.16, 0.22, tile)
            if detail:
                box(roof, mid, -0.08, height + 0.24, span, 0.24, 0.045, tile)
            if slot:
                # The narrow opening in the NW return looks into the stair well.
                depth = 5.5
                panel(body, start, end, -depth, 0, height, tile)
                for t, reverse in ((start, False), (end, True)):
                    side = [
                        point(t, -depth, 0),
                        point(t, 0, 0),
                        point(t, 0, height),
                        point(t, -depth, height),
                    ]
                    body.face(side[::-1] if reverse else side, tile)
                for f in range(n):
                    lo = f * story
                    box(stairs, mid, -0.64, lo + 0.025, span, 1.36, 0.19, tile)
                    if f:
                        box(stairs, mid, -0.04, lo + 0.48, span, 0.14, 0.76, tile)
                    if f + 1 < n:
                        half = lo + 0.12 + story / 2
                        box(stairs, mid, -4.95, half - 0.09, span, 1.10, 0.18, tile)
                        for sign in (-1, 1):
                            t = mid + sign * span / 4
                            lower = point(
                                t, -1.32, lo + 0.12 + (story if sign > 0 else 0)
                            )
                            upper = point(t, -4.40, half)
                            flight = (lower, upper) if sign < 0 else (upper, lower)
                            staircase(stairs, *flight, span / 2, tile, metal, detail, 1)
                box(stairs, mid, -depth / 2, height - 0.11, span, depth, 0.19, tile)
                panel(body, start, end, 0, height - 0.02, height, tile)
                continue

            bays = 5 if east else round(span / (2.45 if core else 3.45))
            pitch = span / bays
            # Keep the ground approaches and the upper door sills at their landing heights.
            for f in range(n):
                lo = f * story
                hi = lo + story
                porch = core and not f
                recessed = porch or gallery
                offset = -1.85 if recessed else 0
                base = 0 if f or recessed else (2.85 if second else 0.88)

                def wall(left, right, low, high):
                    if low < base:
                        panel(body, left, right, offset, low, min(high, base), stone)
                    if high > base:
                        panel(body, left, right, offset, max(low, base), high, wallmat)

                if not f and (recessed or (not second and edge == 9)):
                    if recessed:
                        box(walks, mid, -0.90, 0.07, span, 1.94, 0.14, stone)
                    for step in range(3):
                        top = (0.11 if recessed else 0.14) - step * 0.15
                        box(
                            walks,
                            mid,
                            (0.22 if recessed else 0.15) + step * 0.32,
                            (top + footing) / 2,
                            span * 0.91 if porch else span,
                            0.32,
                            top - footing,
                            stone,
                        )
                if recessed:
                    for t, reverse in ((start, False), (end, True)):
                        # Leave the SE corner open to the cross gallery and east stair.
                        if not second and edge == 5 and not reverse:
                            continue
                        if (
                            porch
                            or (second and edge == 11 and reverse)
                            or (not second and edge == 7)
                        ):
                            jamb = t + (-0.14 if reverse else 0.14)
                            panel(body, min(t, jamb), max(t, jamb), 0, lo, hi, tile)
                            t = jamb
                        side = [
                            point(t, offset, lo),
                            point(t, 0, lo),
                            point(t, 0, hi),
                            point(t, offset, hi),
                        ]
                        body.face(side[::-1] if reverse else side, tile)
                    if porch or f == n - 1:
                        box(walks, mid, -0.86, hi - 0.13, span, 2.02, 0.24, tile)
                        panel(body, start, end, 0, hi - 0.02, hi, tile)
                        if gallery and edge in (5, 7):
                            overhang = pitch if second else 3 * pitch
                            box(
                                walks,
                                start + overhang / 2,
                                0.57,
                                hi - 0.13,
                                overhang,
                                0.84,
                                0.24,
                                tile,
                            )
                    if detail:
                        ceiling = hi - (0.25 if porch or f == n - 1 else 0.105)
                        for k in range(0, bays, 2):
                            box(
                                walks,
                                start + (k + 0.5) * pitch,
                                -0.83,
                                ceiling - 0.03,
                                0.38,
                                0.23,
                                0.07,
                                metal,
                            )
                    if porch:
                        for k in range(4):
                            box(
                                body,
                                start + 0.48 + k * (span - 0.96) / 3,
                                -0.29,
                                lo + story / 2,
                                0.59,
                                0.62,
                                story,
                                tile,
                            )
                    if f:
                        balcony(start, end, lo, pitch, bays)
                if blank and not (west and f == 1):
                    wall(start, end, lo, hi)
                    if detail and f:
                        box(
                            body,
                            mid,
                            0.011,
                            lo,
                            span,
                            0.025,
                            0.043,
                            rose if not second else stone,
                        )
                    continue

                cursor = start
                count = 1 if west else bays - 1 if east else bays
                for bay in range(count):
                    t = start + (bay + 0.5) * pitch
                    door = (porch and bay in (1, 4)) or (east and bay == 2) or west
                    if gallery:
                        door = bay % 4 in (0, 3)
                    if not second and edge == 9 and not f:
                        door = bay in (2, 3, bays - 1)
                    if west:
                        t = 0.77
                    if door:
                        width = 1.86 if porch or east else 1.12
                        landing = 0.14 if not f else 0.105
                        if east or west:
                            landing = 0.18 if east else 0
                        sill, head = lo + landing, lo + 2.52
                    else:
                        width = pitch * (0.75 if gallery else 0.84)
                        sill, head = lo + (0.43 if core else 0.81), lo + 2.84
                    left, right = t - width / 2, t + width / 2
                    if detail:
                        wall(cursor, left, lo, hi)
                        if sill > lo:
                            wall(left, right, lo, sill)
                        wall(left, right, head, hi)
                        cursor = right
                        grille = not (
                            east or (not second and edge == 3 and bay >= bays - 2)
                        )
                        opening(t, offset, sill, head, width, door, grille)
                    else:
                        panel(windows, left, right, offset + 0.025, sill, head, glass)
                    if core and f:
                        box(
                            body,
                            start + bay * pitch + 0.11,
                            0.14,
                            lo + story / 2,
                            0.22,
                            0.37,
                            story,
                            tile,
                        )
                    if detail and gallery and bay % 2:
                        box(
                            body,
                            start + bay * pitch,
                            offset + 0.10,
                            lo + story / 2,
                            0.25,
                            0.32,
                            story,
                            tile,
                        )
                if east:
                    wall(cursor, end - 1.85, lo, hi)
                    box(walks, end - 0.925, 0, lo + 0.05, 1.85, 0.12, 0.20, tile)
                else:
                    wall(cursor, end, lo, hi)
                if core and f:
                    box(body, end - 0.11, 0.14, lo + story / 2, 0.22, 0.37, story, tile)
                if not (gallery or west or east):
                    box(body, mid, 0.09, hi - 0.19, span, 0.28, 0.38, tile)
                    if detail and f and second and not core:
                        box(body, mid, 0.045, lo + 0.35, span, 0.15, 0.72, tile)
                if service and f:
                    x = start + 0.68 if edge == 7 else end - 0.68
                    box(body, x, 0.25, lo + 0.65, 0.91, 0.46, 0.69, metal)
                    box(body, x, 0.26, lo + 0.27, 1.03, 0.55, 0.08, stone)
                    panel(
                        windows, x - 0.36, x + 0.21, 0.49, lo + 0.38, lo + 0.92, stone
                    )
                    for k in range(5):
                        box(
                            windows,
                            x - 0.075,
                            0.50,
                            lo + 0.44 + k * 0.10,
                            0.57,
                            0.04,
                            0.028,
                            metal,
                        )
            if detail and blank:
                box(body, mid, 0.027, 2.85 if second else 0.88, span, 0.07, 0.08, stone)
            if service:
                pipe = end - 0.13 if edge == 7 else start + 0.12
                body.cylinder(*point(pipe, 0.30, height / 2), 0.067, height, metal, 8)
                for f in range(n):
                    box(body, pipe, 0.16, f * story + 1.25, 0.09, 0.34, 0.07, metal)
            if second and edge == 12 and detail:
                gold = finish(colors, 'teaching2Gold', (0.65, 0.47, 0.19), 0.53)
                box(body, mid, 0.05, 3.49, 0.66, 0.12, 0.45, door_mat)
                for t in (0.48, span - 0.48):
                    box(body, t, 0.12, 3.13, 0.32, 0.25, 0.25, stone)
                    box(windows, t, 0.26, 3.13, 0.27, 0.045, 0.19, metal)
                for i, g in enumerate('南宁楼'):
                    glyph = inscription(g, 0, 0, 0, 1.05, 1.05, gold, False, flat=True)
                    glyph.v = [
                        point(mid - u, 0.05 - v, height * 0.57 - i * 2.08 + h)
                        for u, v, h in glyph.v
                    ]
                    nameplate.extend(glyph)
    if not second:
        outside_stairs(stairs, ring, z, story, levels, tile, metal, detail)
    model = Mesh()
    for label, m in [
        ('主体与基座', body),
        ('屋面与压顶', roof),
        ('窗列与窗框', windows),
        ('外廊与平台', walks),
        ('北侧楼梯' if second else '东西端室外楼梯', stairs),
        ('西端南宁楼铭牌', nameplate),
    ]:
        if m.f:
            model.add_part(label, m)
    if detail:
        scales = {tile: 0.62, rose: 0.62, stone: 1.28}
        for i, (face, mat) in enumerate(zip(model.f, model.m)):
            if mat not in scales:
                continue
            points = [Vector(model.v[j]) for j in face]
            normal = (points[1] - points[0]).cross(points[2] - points[0])
            drop = max(range(3), key=lambda k: abs(normal[k]))
            u, v = [k for k in range(3) if k != drop]
            model.face_uvs[i] = [
                (p[u] / scales[mat], p[v] / scales[mat]) for p in points
            ]
    c, s = math.cos(angle), math.sin(angle)
    cx, cy = b['center']
    model.v = [(cx + x * c - y * s, cy + x * s + y * c, h) for x, y, h in model.v]
    return model


def teaching_two(landmark, building, z, colors, detail):
    return build(building, z, colors, detail)
