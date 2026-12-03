"""West campus Teaching 2/3. Building coordinates are derived from each mapped ring."""

import math
from pathlib import Path

from mathutils import Vector

from geometry import Mesh, tile_material
from humanities_facades import finish
from south_gate import inscription

SECOND = 'way/759129522'
THIRD = 'way/759132933'
IDS = {THIRD}  # Teaching 2 follows the landmark dispatcher.


def architectural_frame(building):
    ring = building['polygons'][0][0][:-1]
    a, b = max(zip(ring, ring[1:] + ring[:1]), key=lambda e: math.dist(*e))
    angle = math.atan2(b[1] - a[1], b[0] - a[0]) % math.pi
    if angle > math.pi / 2:
        angle -= math.pi
    c, s = math.cos(angle), math.sin(angle)
    cx, cy = building['center']
    raw = [((x - cx) * c + (y - cy) * s, -(x - cx) * s + (y - cy) * c) for x, y in ring]

    def aligned(value, axis):
        cluster = [p[axis] for p in raw if abs(p[axis] - value) < 0.10]
        return sum(cluster) / len(cluster)

    return [(aligned(x, 0), aligned(y, 1)) for x, y in raw], angle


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


def staircase(mesh, a, b, width, tile, metal, detail, rail_side):
    dx, dy, dz = (v - u for u, v in zip(a, b))
    span = math.hypot(dx, dy)
    nx, ny = -dy / span, dx / span
    ramp(mesh, a, b, width, 0.18, tile)
    if detail:
        steps = max(2, round(abs(dz) / 0.17))
        for i in range(steps):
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


def outside_stairs(mesh, ring, z, story, levels, tile, metal, detail):
    # The east stair has two parallel flights, intermediate projecting landings
    # and an open frame. The west gable has a single-storey straight approach.
    east, north = ring[4]
    south = ring[5][1]
    center = (north + south) / 2
    inner, outer = east + 2.2, east + 6.55
    width = 2.12
    for side in (-1, 1):
        mesh.box(
            inner,
            center + side * (width + 0.18),
            z + levels * story / 2,
            0.52,
            0.55,
            levels * story,
            tile,
        )
    for level in range(levels):
        floor = z + level * story
        mesh.box(east + 1.1, center, floor + 0.09, 2.2, 2 * width + 0.55, 0.18, tile)
        if level:
            for side in (-1, 1):
                mesh.box(
                    east + 1.1,
                    center + side * (width + 0.19),
                    floor + 0.48,
                    2.2,
                    0.14,
                    0.82,
                    tile,
                )
        if level == levels - 1:
            break
        # Both flights meet the same intermediate landing at their east ends.
        half = floor + story / 2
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
    mesh.box(
        east + 1.28, center, z + levels * story, 2.56, 2 * width + 0.55, 0.22, tile
    )
    west, south_end = ring[10]
    north_end = ring[11][1]
    x = west - 1.08
    start = north_end - 0.48
    mid = (north_end + south_end) / 2 + 1
    half = z + story / 2
    staircase(
        mesh, (x, start, z + 0.04), (x, mid + 0.7, half), 1.95, tile, metal, detail, -1
    )
    mesh.box(x, mid, z + story / 4, 0.34, 0.42, story / 2, tile)
    mesh.box(x, mid, half - 0.1, 1.95, 1.4, 0.20, tile)
    mesh.box(west - 1.99, mid, half + 0.33, 0.13, 1.4, 0.66, tile)
    staircase(
        mesh,
        (x, mid - 0.7, half),
        (x, south_end + 0.75, z + story),
        1.95,
        tile,
        metal,
        detail,
        -1,
    )
    mesh.box(x, south_end, z + story - 0.10, 1.95, 1.50, 0.20, tile)
    mesh.box(west - 1.99, south_end, z + story + 0.33, 0.13, 1.50, 0.66, tile)


def build(b, z, colors, detail):
    second = b['id'] == SECOND
    if second:
        # The existing landmark stores its sampled slab datum at Blender's vertex precision.
        z = Vector((0, 0, z)).z
    if b['id'] not in (SECOND, THIRD):
        raise ValueError(b['id'])
    ring, angle = architectural_frame(b)
    if len(ring) != (16 if second else 12):
        raise ValueError('Surveyed footprint topology has changed')
    tile = finish(colors, 'teaching23Ivory', (0.70, 0.63, 0.53), 0.84)
    rose = finish(colors, 'teaching2Rose', (0.58, 0.34, 0.33), 0.83)
    stone = finish(colors, 'teaching23GreyBase', (0.34, 0.36, 0.35), 0.92)
    glass = finish(colors, 'teaching23SashGlass', (0.15, 0.20, 0.22), 0.40)
    metal = finish(colors, 'teaching23Aluminium', (0.50, 0.53, 0.52), 0.55)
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
    if not second:
        for i in (4, 5):
            ring[i] = (ring[i][0] - 8.15, ring[i][1])
    split = min(p[0] for p in ring) if second else ring[8][0]

    def stories(x):
        return levels if second or x >= split else 6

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
            gallery = (
                (edge == 11 or (edge == 7 and start >= 15.8)) if second else edge == 5
            )
            if second and edge == 14 and start == 0:
                gallery = True
            core = second and edge == 9
            blank = edge in ((2, 4, 6, 8, 10, 12, 14) if second else (0, 2, 6, 8, 10))
            inset = -1.73 if gallery else 0
            wallmat = rose if second and not (gallery or blank or core) else tile
            # Minimum frozen terrain along Teaching 2's perimeter is 0.86 m below
            # its datum. The gallery's ground slab and the recessed entrance share this footing.
            footing = -1.10 if second else -0.50
            panel(body, start, end, 0, footing, 0, stone)
            for f in range(n):
                lo = f * story
                baseoffset = -1.55 if core and f == 0 else inset
                if f == 0 and not gallery:
                    base_height = story * 0.80 if second else 0.94
                    panel(body, start, end, baseoffset, lo, base_height, stone)
                    panel(body, start, end, baseoffset, base_height, story, wallmat)
                else:
                    panel(body, start, end, baseoffset, lo, lo + story, wallmat)
                if gallery or (core and f == 0):
                    # Returns close the recess on both sides; slab edges cast real shadows.
                    for t, reverse in ((start, False), (end, True)):
                        pp = [
                            point(t, baseoffset, lo),
                            point(t, 0, lo),
                            point(t, 0, lo + story),
                            point(t, baseoffset, lo + story),
                        ]
                        body.face(pp[::-1] if reverse else pp, tile)
                if gallery and f:
                    box(walks, mid, inset / 2, lo, span, -inset + 0.14, 0.19, tile)
                    box(
                        walks,
                        mid,
                        0.01,
                        lo + 0.48,
                        span,
                        0.15,
                        0.83,
                        rose if second and edge != 14 else tile,
                    )
                if not blank:
                    bays = max(1, round(span / (2.65 if core else 3.45)))
                    for bay in range(bays):
                        t = start + (bay + 0.5) * span / bays
                        width = span / bays * (0.66 if gallery else 0.79)
                        door = (gallery and f == 0 and bay % 4 == 1) or (
                            core and f == 0
                        )
                        if not second and edge == 4 and abs(t - length / 2) < 2.1:
                            door = True
                        sill = lo + (0.08 if door else 0.84)
                        head = lo + (2.58 if door else 2.62)
                        panel(
                            windows,
                            t - width / 2,
                            t + width / 2,
                            baseoffset + 0.035,
                            sill,
                            head,
                            glass,
                        )
                        if detail:
                            panel(
                                windows,
                                t - width / 2,
                                t + width / 2,
                                baseoffset + 0.052,
                                head - 0.44,
                                head - 0.39,
                                metal,
                            )
                            for k in (-0.25, 0, 0.25):
                                panel(
                                    windows,
                                    t + k * width - 0.027,
                                    t + k * width + 0.027,
                                    baseoffset + 0.051,
                                    sill,
                                    head,
                                    metal,
                                )
                        if gallery and bay % 2 == 0:
                            box(
                                body,
                                t + span / bays * 0.42,
                                inset + 0.08,
                                lo + story / 2,
                                0.23,
                                0.27,
                                story,
                                tile,
                            )
                        if (
                            detail
                            and second
                            and not gallery
                            and not door
                            and edge in (7, 9, 13)
                        ):
                            for k in (-0.375, -0.125, 0.125, 0.375):
                                panel(
                                    windows,
                                    t + k * width - 0.012,
                                    t + k * width + 0.012,
                                    baseoffset + 0.068,
                                    sill,
                                    head,
                                    metal,
                                )
                        if core:
                            box(
                                body,
                                t + span / bays * 0.45,
                                0.18,
                                lo + story / 2,
                                0.28,
                                0.48,
                                story,
                                tile,
                            )
                    if not gallery:
                        if detail or core:
                            box(
                                body,
                                mid,
                                0.07,
                                lo + story - 0.32,
                                span,
                                0.24,
                                0.64,
                                tile,
                            )
                        else:
                            panel(
                                body,
                                start,
                                end,
                                0.012,
                                lo + story - 0.64,
                                lo + story,
                                tile,
                            )
            # Roof parapet and inward-facing coping trace the mapped returns.
            box(roof, mid, -0.08, height + 0.11, span, 0.16, 0.22, tile)
            if gallery:
                box(walks, mid, inset / 2, 0.07, span, -inset + 0.1, 0.14, stone)
            if core:
                box(walks, mid, -0.76, 0.055, span, 1.62, 0.11, stone)
                # Broad shallow steps below the projecting southern entrance, visible from the southwest.
                for step in range(3):
                    top = 0.09 - step * 0.15
                    box(
                        walks,
                        mid,
                        0.18 + 0.32 * step,
                        (top + footing) / 2,
                        span * 0.80,
                        0.32,
                        top - footing,
                        stone,
                    )
            if not second and edge == 10:
                panel(windows, 0.10, 1.50, 0.04, story, story + 2.20, glass)
            if second and edge == 12 and detail:
                gold = finish(colors, 'teaching2Gold', (0.65, 0.47, 0.19), 0.53)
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
        ('东西端室外楼梯', stairs),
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
