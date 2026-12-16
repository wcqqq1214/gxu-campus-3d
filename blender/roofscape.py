"""Low service fixtures on plain flat roofs, grouped by precinct.

The east residential overhead view shows dark repaired membranes, access
housings and small light-coloured rooftop elements. Their type and dimensions
here are schematic. Respect surveyed roofs, every opening and existing plant.
"""

import math
from collections import defaultdict
from random import Random

from geometry import Mesh

SLAB = '9b9b8e'
GALV = 'b5b9b3'
LOUVRE = '626e72'


def fixture(mesh, origin, angle, large, light):
    """Cast base, screened vent boxes, top fans and raised return duct."""
    x, y, z = origin
    c, s = math.cos(angle), math.sin(angle)

    def at(u, v, dz):
        return x + c * u - s * v, y + s * u + c * v, z + dz

    def box(u, v, dz, w, d, h, tint):
        mesh.box(*at(u, v, dz), w, d, h, tint, angle, bottom=False)

    width = 4.85 if large else 3.53
    box(0, 0, 0.066, width, 2.11, 0.20, SLAB)
    box(0, 0, 0.186, width + 0.05, 2.15, 0.064, 'bfbeb1')
    for i in range(2 if large else 1):
        u = -0.5 * width + 1.03 + i * 1.57
        box(u, 0, 0.29, 1.35, 1.32, 0.18, '555f61')
        box(u, 0, 0.795, 1.45, 1.41, 0.94, 'dfdccc' if light else GALV)
        for side in (-1, 1):
            box(u, side * 0.711, 0.805, 1.25, 0.046, 0.68, LOUVRE)
            for j in range(3):
                box(u, side * 0.746, 0.61 + j * 0.193, 1.31, 0.05, 0.047, 'abb3b1')
        box(u, 0, 1.283, 1.53, 1.48, 0.069, 'e6e6db')
        mesh.cylinder(*at(u, 0, 1.341), 0.564, 0.072, '798586', 10)
        mesh.cylinder(*at(u, 0, 1.386), 0.492, 0.06, '414e55', 10)
        mesh.cylinder(*at(u, 0, 1.43), 0.142, 0.08, '959f9c', 8)
        for j in (-1, 0, 1):
            box(u, j * 0.21, 1.439, 0.94 - abs(j) * 0.089, 0.037, 0.047, 'adb6b3')
    # Duct centreline and collars share the same orientation as the wing.
    end = width / 2
    box(end - 0.61, 0, 0.507, 0.63, 0.63, 0.62, '838e90')
    box(end - 0.98, 0, 0.842, 1.44, 0.68, 0.47, 'a5b2b5')
    for j in (0, 1):
        box(end - 0.45 - j * 0.576, 0, 0.842, 0.058, 0.74, 0.547, 'd1d0c3')


def install_roofs(scene, buildings):
    native = {
        obj.get('featureId'): obj
        for obj in scene.objects
        if obj.type == 'MESH' and obj.get('featureId')
    }
    groups = defaultdict(Mesh)
    seats = defaultdict(list)
    for b in buildings:
        form = b.get('form', {})
        key = b['id']
        if (
            not b['insideCampus']
            or key not in native
            or b.get('landmark')
            or b.get('customModel')
            or b.get('sourceRefs')
            or b.get('constructionStatus')
            or b['height'] < 9
            or form.get('parts')
            or form.get('roof', {}).get('type') != 'flat'
        ):
            continue
        obj = native[key]
        z = b['height'] + b['elevation']
        ring = b['polygons'][0][0]
        a, p = max(zip(ring, ring[1:]), key=lambda edge: math.dist(*edge))
        angle = math.atan2(p[1] - a[1], p[0] - a[0])
        c, s = math.cos(angle), math.sin(angle)
        x, y = b['center']
        us = [(e - x) * c + (n - y) * s for e, n in ring]
        vs = [(n - y) * c - (e - x) * s for e, n in ring]
        length, width = max(us) - min(us), max(vs) - min(vs)
        if min(length, width) < 8.4 or length < 19 or length * width < 232:
            continue
        # Space small vents beside the existing access pavilion. Reject
        # terrace edges, skylights, balconies and any occupied roof sample.
        rng = Random(key)
        large = b['category'] == 'academic' and width > 14
        goal = 2 if length > 52 and (width > 13 or rng.random() < 0.65) else 1
        accepted = []
        locations = [0.23, 0.74, 0.38, 0.62, 0.17, 0.85, 0.50]
        if rng.random() < 0.5:
            locations = locations[::-1]
        for part in locations:
            if len(accepted) >= goal:
                break
            u = min(us) + length * part
            if any(abs(u - q) < max(8.0, length * 0.37) for q in accepted):
                continue
            for k in [rng.choice([0.27, 0.65]), 0.55, 0.35, 0.73]:
                v = min(vs) + width * k
                cx = x + u * c - v * s
                cy = y + u * s + v * c

                def supported(du, dv):
                    hit, pt, normal, i = obj.ray_cast(
                        (cx + c * du - s * dv, cy + s * du + c * dv, z + 30), (0, 0, -1)
                    )
                    return (
                        hit
                        and abs(pt.z - z) < 0.014
                        and abs(normal.z) > 0.998
                        and obj.data.materials[obj.data.polygons[i].material_index].name
                        == 'paleRoof'
                    )

                extent = 3.15 if large else 2.45
                if not all(
                    supported(i * extent / 3, j * 0.88)
                    for i in range(-3, 4)
                    for j in range(-2, 3)
                ):
                    continue
                accepted.append(u)
                sector = f'{math.floor(cx / 410):+d}/{math.floor(cy / 410):+d}'
                fixture(groups[sector], (cx, cy, z), angle, large, rng.random() < 0.58)
                seats[sector].append(
                    [
                        key,
                        round(cx, 4),
                        round(cy, 4),
                        round(z, 4),
                        round(angle, 6),
                        int(large),
                    ]
                )
                break
    print(
        'Seated roof fixtures:',
        sum(map(len, seats.values())),
        'across',
        len({q[0] for rows in seats.values() for q in rows}),
        'buildings',
    )
    for sector in sorted(groups):
        yield sector, groups[sector], seats[sector]
