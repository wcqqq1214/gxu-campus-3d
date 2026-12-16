"""Three stepped research wings and the walk to the round lecture hall.

The 2025 campus aerial, approved levels and 2026 inspection locate the
wings, courts, floor bands and rotunda. The contractor's perspective shows
the dark screened roof boxes, light ledges and planted setbacks. This is a
design interpretation. Individual bays, shrubs and paving are provisional.
"""

import math
from random import Random

from geometry import Mesh
from lecture_court import HALL, lecture

CENTER = 'relation/20369638'


def screens(part, z, frame, glass):
    """Face the three existing upper enclosures. Keep the actual roof extents."""
    ring = part['polygons'][0][0]
    walls = list(zip(ring, ring[1:]))
    top = z + part['height']
    bottom = top - 7.2
    for a, b in walls:
        length = math.dist(a, b)
        angle = math.atan2(b[1] - a[1], b[0] - a[0])
        c, s = math.cos(angle), math.sin(angle)
        bays = round(length / 2.24)
        pitch = length / bays

        # The outer rings wind clockwise, positive offset points to the sky
        # side of the wall. The 1.8 m parapet is a solid opaque band.
        def box(m, u, d, h, w, t, height, col):
            m.box(
                a[0] + c * u - s * d, a[1] + s * u + c * d, h, w, t, height, col, angle
            )

        for j in range(bays):
            u = (j + 0.5) * pitch
            box(
                glass,
                u,
                0.054,
                bottom + 3.84,
                pitch - 0.046,
                0.109,
                5.68,
                ('405969', '465e70', '3e5665', '405969', '3f5768')[j % 5],
            )
            box(frame, u, 0.048, top + 0.61, pitch - 0.033, 0.11, 2.11, '506578')
        for j in range(bays + 1):
            box(frame, j * pitch, 0.095, bottom + 4.74, 0.095, 0.205, 7.98, '829299')
        for h, tint in [
            (bottom + 0.95, '637882'),
            (bottom + 4.69, '667d88'),
            (top - 0.51, 'b9c5c3'),
            (top + 1.68, 'acbdc2'),
        ]:
            box(frame, length / 2, 0.153, h, length, 0.259, 0.14, tint)
        for i in range(7):
            box(
                frame,
                length / 2,
                0.159,
                top - 0.23 + i * 0.273,
                length - 0.036,
                0.172,
                0.068,
                '889eac',
            )

    # Express the long seams on the blue-grey caps without spanning a
    # courtyard void. Reuse the rectangle already used by the eighth floor.
    xs, ys = zip(*ring, strict=True)
    x, y = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    w, d = max(xs) - min(xs), max(ys) - min(ys)
    if len(ring) != 5 or any(
        abs(a[0] - b[0]) > 0.01 and abs(a[1] - b[1]) > 0.01 for a, b in walls
    ):
        raise ValueError('New non-rectangular roof core needs a fitted cap')
    # Cover only the light well-free roof plate, below the existing 1.8 m rim.
    nx, ny = round(w / 2.4), round(d / 3.1)
    for i in range(nx):
        for j in range(ny):
            frame.box(
                x + w * ((i + 0.5) / nx - 0.5),
                y + d * ((j + 0.5) / ny - 0.5),
                top + 0.029,
                w / nx - 0.027,
                d / ny - 0.032,
                0.073,
                ('566f86', '597189', '536e82', '557087')[(i + 2 * j) % 4],
            )


def terrace_windows(obj, part, datum, trim, glass):
    """Fill only walls above actual 6th-floor roof triangles, not link ends."""
    ring = part['polygons'][0][0]
    for a, b in zip(ring, ring[1:]):
        length = math.dist(a, b)
        if length < 1:
            continue
        ux, uy = [(q - p) / length for p, q in zip(a, b, strict=True)]
        nx, ny = -uy, ux
        x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        hit, p, _, k = obj.ray_cast(
            (x + nx * 1.5, y + ny * 1.5, datum + 34.6), (0, 0, -1), distance=6
        )
        if (
            not hit
            or abs(p.z - datum - 29.7) > 0.03
            or obj.data.materials[obj.data.polygons[k].material_index].name
            != 'paleRoof'
        ):
            continue
        # Existing returns and parapets must remain untouched if edited.
        ok, pt, _, i = obj.ray_cast(
            (x + nx * 0.72, y + ny * 0.72, datum + 32.4), (-nx, -ny, 0), distance=0.79
        )
        if (
            not ok
            or math.dist((x, y), pt[:2]) > 0.01
            or obj.data.materials[obj.data.polygons[i].material_index].name
            != 'agriSpandrel'
        ):
            raise ValueError(('Check terrace return', part['id'], x, y))
        angle = math.atan2(uy, ux)
        n = max(1, round(length / 2.4))
        for j in range(n):
            u = length * ((j + 0.5) / n - 0.5)
            glass.box(
                x + nx * 0.063 + ux * u,
                y + ny * 0.063 + uy * u,
                datum + 32.53,
                length / n - 0.048,
                0.139,
                3.82,
                '546e83',
                angle,
            )
            trim.box(
                x + nx * 0.136 + ux * (u - length / (2 * n)),
                y + ny * 0.136 + uy * (u - length / (2 * n)),
                datum + 32.53,
                0.058,
                0.102,
                3.82,
                '89959b',
                angle,
            )
        for z, depth, height, tint in [
            (30.47, 0.54, 0.195, '445062'),
            (33.65, 0.18, 0.062, '657887'),
            (34.59, 0.46, 0.19, '495360'),
            (35.84, 0.25, 0.099, '8c9493'),
        ]:
            trim.box(
                x + nx * depth * 0.5,
                y + ny * depth * 0.5,
                datum + z,
                length - 0.012,
                depth,
                height,
                tint,
                angle,
            )


def facade(face, z, trim):
    if face['part'].endswith('-link') or face['ring'] != 0:
        return
    a, b = face['start'], face['end']
    nx, ny = face['normal']
    angle = math.atan2(b[1] - a[1], b[0] - a[0])
    x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    size = math.dist(a, b)
    if size < 0.85:
        return
    # Narrow projecting ledge and the darker reveal go on opposite sides
    # of the existing glass band. Leave all the original transoms visible.
    for step in face['floorHeights']:
        below = z + step * 0.166
        above = z + step * 0.874
        trim.box(
            x + 0.242 * nx,
            y + 0.242 * ny,
            below - 0.078,
            size - 0.022,
            0.529,
            0.156,
            '45505b',
            angle,
        )
        trim.box(
            x + 0.139 * nx,
            y + 0.139 * ny,
            above + 0.068,
            size - 0.023,
            0.299,
            0.13,
            '55626c',
            angle,
        )
        trim.box(
            x + 0.164 * nx,
            y + 0.164 * ny,
            above - 0.614,
            size - 0.072,
            0.059,
            0.054,
            '667c84',
            angle,
        )
        z += step
    trim.box(
        x + 0.115 * nx,
        y + 0.115 * ny,
        z + 0.725,
        size - 0.043,
        0.314,
        0.145,
        '93a4a7',
        angle,
    )


def roof_greenery(obj, b):
    """Use the actual upward polygons for planted roof surfaces and voids."""
    garden = Mesh()
    datum = b['elevation']
    source = obj.data
    areas = [0.0, 0.0]
    for face in source.polygons:
        if (
            face.normal.z < 0.999
            or source.materials[face.material_index].name != 'paleRoof'
        ):
            continue
        offset = face.center.z - datum
        index = (
            0 if abs(offset - 29.7) < 0.02 else 1 if abs(offset - 35.1) < 0.02 else None
        )
        if index is None:
            continue
        areas[index] += face.area
        garden.face(
            [
                (p.x, p.y, p.z + 0.072)
                for p in [source.vertices[i].co for i in face.vertices]
            ],
            ('718454', '8c9c61')[index],
        )
    if min(areas) < 600:
        raise ValueError(('Missing agricultural terrace', areas))

    rng = Random(20369638)
    count = 0
    for face in b['form']['facades']:
        if not face['part'].endswith('-terrace'):
            continue
        a, c = face['start'], face['end']
        nx, ny = face['normal']
        n = max(1, round(math.dist(a, c) / 1.14))
        for i in range(n):
            t = (i + 0.5) / n
            inset = rng.uniform(1.12, 1.34)
            x = a[0] + (c[0] - a[0]) * t - inset * nx
            y = a[1] + (c[1] - a[1]) * t - inset * ny

            def seated(u, v):
                ok, p, _, k = obj.ray_cast((u, v, 56), (0, 0, -1))
                return (
                    ok
                    and abs(p.z - datum - 29.7) < 0.012
                    and source.materials[source.polygons[k].material_index].name
                    == 'paleRoof'
                )

            if not all(
                seated(x + dx, y + dy)
                for dx, dy in [(0, 0), (-0.63, 0), (0.63, 0), (0, -0.63), (0, 0.63)]
            ):
                continue
            count += 1
            z = datum + 29.7
            height = rng.uniform(0.76, 1.29)
            if rng.random() < 0.12:
                height *= 1.34
            for j in range(4):
                radius = rng.uniform(0.44, 0.68) if not j else rng.uniform(0.31, 0.46)
                h = height * (1 if not j else rng.uniform(0.51, 0.9))
                garden.ellipsoid(
                    x + 0.39 * math.sin(j * 2.1) if j else x,
                    y + 0.39 * math.cos(j * 2.1) if j else y,
                    z + h * 0.53,
                    radius,
                    radius * 0.92,
                    h * 0.56,
                    rng.choice(('53733d', '628343', '527344', '76934d', '577a45')),
                    6,
                    3,
                )
    if count < 60:
        raise ValueError(('Missing planted return', count))
    print(
        'Planted research roofs:',
        [round(a) for a in areas],
        'm²,',
        count,
        'planting stations',
    )
    return garden


def research(scene, buildings, ground):
    b = next(b for b in buildings if b['id'] == CENTER)
    study = next(o for o in scene.objects if o.get('featureId') == CENTER)
    hall = next(b for b in buildings if b['id'] == HALL)
    trim, glass = Mesh(), Mesh()
    for part in b['form']['parts']:
        if part['id'].endswith('-top'):
            screens(part, b['elevation'], trim, glass)
        elif part['id'].endswith('-upper'):
            terrace_windows(study, part, b['elevation'], trim, glass)
    for face in b['form']['facades']:
        facade(face, b['elevation'], trim)
    yield 'research/frame', '曲面窗楣与屋顶格栅', trim, 'buildings'
    yield 'research/glass', '三翼顶层玻璃', glass, 'buildings'
    yield 'research/terraces', '退台花园', roof_greenery(study, b), 'vegetation'
    yield from lecture(scene, hall, ground)
