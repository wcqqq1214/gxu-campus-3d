"""Liangfeng Road crossing between He Lake and Lian Lake, OSM way/686131226."""

from geometry import Mesh
from liangfeng_bed import BED, NAV, lakebed_faces, navigation_faces
from liangfeng_channel import (
    SOFFIT,
    WATER,
    abutment_faces,
    bank_sections,
    clipped,
    crop,
    shore_edges,
    water_faces,
)
from road_review_west import _sampler
from shore_geometry import bounds, overlaps
from site_geometry import split_convex

NODE = 'site-liangfeng-lake-bridge'
WEST, EAST = -181.0, -138.0
AREA = (WEST, -819.0, EAST, -804.75)


def axis(x):
    return -811.63412 + (x + 185.496497) * 0.00042688


def remove_old_crossing(roads):
    """Keep every unaffected face, UV and vertex index in its original order."""
    xmin, ymin, xmax, ymax = AREA
    outline = [(xmin, ymin), (xmax, ymin), (xmax, ymax), (xmin, ymax)]
    faces, materials, uvs = [], [], {}
    for i, (face, mat) in enumerate(zip(roads.f, roads.m)):
        pts = [roads.v[k] for k in face]
        if overlaps(bounds(pts), AREA):
            inside, outside = split_convex(pts, outline)
            if len(inside) >= 3:
                # The crossing uses only untextured asphalt, paint and curb.
                if i in roads.face_uvs:
                    raise ValueError(
                        'Unexpected authored UVs on the Liangfeng crossing'
                    )
                for piece in outside:
                    if len(set(map(tuple, piece))) < 3:
                        continue
                    start = len(roads.v)
                    roads.v.extend(piece)
                    faces.append(tuple(range(start, len(roads.v))))
                    materials.append(mat)
                continue
        if i in roads.face_uvs:
            uvs[len(faces)] = roads.face_uvs[i]
        faces.append(face)
        materials.append(mat)
    roads.f, roads.m, roads.face_uvs = faces, materials, uvs


def railing(mesh, colors, surface, y, west, east, bays):
    """Two open fan-shaped lights per stone panel with a separate top handrail."""
    stone, trim = colors['bridgeEdge'], colors['drainStone']
    spacing = (east - west) / bays

    def post(x):
        sections = []
        for h, width, bevel in [
            (0.0, 0.27, 0.028),
            (0.82, 0.27, 0.028),
            (0.89, 0.24, 0.024),
            (1.02, 0.24, 0.024),
            (1.045, 0.20, 0.02),
        ]:
            r = width / 2
            section = [
                (x + u, y + v, surface(x + u, y + v) + h)
                for u, v in [
                    (-r + bevel, -r),
                    (r - bevel, -r),
                    (r, -r + bevel),
                    (r, r - bevel),
                    (r - bevel, r),
                    (-r + bevel, r),
                    (-r, r - bevel),
                    (-r, -r + bevel),
                ]
            ]
            if sections:
                last = sections[-1]
                for j in range(8):
                    k = (j + 1) % 8
                    mesh.face([last[j], last[k], section[k], section[j]], stone)
            sections.append(section)
        mesh.face(sections[-1], stone)

    for i in range(bays + 1):
        post(west + i * spacing)
    for i in range(bays):
        a = west + i * spacing + 0.132
        b = west + (i + 1) * spacing - 0.132
        mid = (a + b) / 2
        # Each half has one cut-out. The ring and its reveals are real geometry.
        for half, (left, right) in enumerate(((a, mid), (mid, b))):
            width = right - left
            outer = [
                (left, 0.17),
                (left + width * 0.5, 0.17),
                (right, 0.17),
                (right, 0.69),
                (left + width * 0.5, 0.69),
                (left, 0.69),
            ]
            inner = [
                (left + width * 0.24, 0.305),
                (left + width * 0.50, 0.33),
                (left + width * 0.76, 0.305),
                (left + width * 0.86, 0.509),
                (left + width * 0.5, 0.545),
                (left + width * 0.14, 0.509),
            ]

            def row(coords, offset):
                return [(x, y + offset, surface(x, y + offset) + h) for x, h in coords]

            lo, li = row(outer, -0.078), row(inner, -0.078)
            hi, ii = row(outer, 0.078), row(inner, 0.078)
            for j in range(6):
                k = (j + 1) % 6
                mesh.face([lo[j], lo[k], li[k], li[j]], stone)
                mesh.face([hi[j], ii[j], ii[k], hi[k]], stone)
                mesh.face([li[j], li[k], ii[k], ii[j]], trim)
                if not ((half == 0 and j == 2) or (half == 1 and j == 5)):
                    mesh.face([lo[j], hi[j], hi[k], lo[k]], stone)
        for x in (a + (b - a) * 0.21, a + (b - a) * 0.79):
            mesh.box(x, y, surface(x, y) + 0.085, 0.22, 0.194, 0.17, trim)
        mesh.box(mid, y, surface(mid, y) + 0.73, 0.18, 0.112, 0.08, stone)
        # The square-capped posts and the upper through-slot are visible from the deck.
        verts = [
            (x, y + dy, surface(x, y + dy) + z)
            for z in (0.77, 0.864)
            for x, dy in [(a, -0.077), (b, -0.077), (b, 0.077), (a, 0.077)]
        ]
        for face in (
            (0, 3, 2, 1),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        ):
            mesh.face([verts[j] for j in face], trim)


def apply(base, colors):
    if NODE in base:
        return
    roads = base['roads']
    road = _sampler(roads, AREA)
    terrain = _sampler(base['terrain'], (WEST - 4.1, -820, EAST + 4.1, -804))

    # The frozen lakes are at different levels. Fit the two approach ends to
    # their existing crossfalls and carry the visible coping above both water planes.
    def surface(x, y):
        def tie(station):
            offset = max(-3.994, min(3.994, y - axis(x)))
            return road(station, axis(station) + offset)

        points = [
            (WEST, tie(WEST)),
            (-169.0, 3.56),
            (-166, 3.69),
            (-150, 3.76),
            (-145, 3.68),
            (-143.5, 3.55),
            (EAST, tie(EAST)),
        ]
        for (a, za), (b, zb) in zip(points, points[1:]):
            if x <= b:
                return za + (zb - za) * (x - a) / (b - a)
        return points[-1][1]

    out = Mesh()
    slopes = {WEST, EAST, -169.0, -166.0, -150.0, -145.0, -143.5}

    def strip(part, a, b, inner, outer, mat):
        xs = sorted({a, b, *[x for x in slopes if a < x < b]})
        for l, r in zip(xs, xs[1:]):
            pts = [
                (x, axis(x) + dy, surface(x, axis(x) + dy))
                for x, dy in [(l, inner), (r, inner), (r, outer), (l, outer)]
            ]
            part.face(pts, mat)

    deck = Mesh()
    for side in (-1, 1):
        lo, hi = sorted((side * 0.012, side * 3.08))
        strip(deck, WEST, EAST, lo, hi, colors['path'])
    strip(deck, WEST, EAST, -0.012, 0.012, colors['bridgeJoint'])
    out.add_part('水泥桥面和纵缝', deck)
    walk = Mesh()
    for side in (-1, 1):
        # Square-ended and staggered slab courses beside the unpainted concrete.
        for course in range(2):
            lo, hi = sorted(
                (side * (3.08 + course * 0.46), side * (3.54 + course * 0.46))
            )
            offset = 0.46 * course
            xs = sorted(
                {
                    WEST,
                    EAST,
                    *[
                        x
                        for i in range(50)
                        if WEST < (x := WEST + i * 0.92 + offset) < EAST
                    ],
                }
            )
            for i, (l, r) in enumerate(zip(xs, xs[1:])):
                strip(
                    walk,
                    l,
                    r,
                    lo,
                    hi,
                    colors['drainStone' if (i + course) % 4 else 'bridgeEdge'],
                )
    out.add_part('两侧石板步带与桥头', walk)

    bank_points = []
    for side, west, east, count in [(1, -170.0, -142.7, 13), (-1, -170.0, -140.5, 14)]:
        rail = Mesh()
        railing(rail, colors, surface, axis(-155) + side * 3.86, west, east, count)
        out.add_part('荷湖石栏' if side == 1 else '莲湖石栏', rail)
        bank = Mesh()
        # Frozen water-edge endpoints constrain where each long side meets open water.
        shore_w, shore_e, shore_y, level = (
            (-167.21, -143.66, -805.40, 3.34)
            if side == 1
            else (-167.34, -139.83, -818.54, 2.87)
        )
        xs = sorted(
            {
                WEST,
                EAST,
                shore_w,
                shore_e,
                *slopes,
                *[float(x) for x in range(int(WEST) + 1, int(EAST))],
            }
        )

        def cross(x):
            inner = axis(x) + side * 4
            top = surface(x, inner)
            taper = min(
                1,
                max(0, (x - WEST) / (shore_w - WEST)),
                max(0, (EAST - x) / (EAST - shore_e)),
            )
            water_y = inner + (shore_y - inner) * taper
            ground = terrain(x, water_y)
            if shore_w <= x <= shore_e:
                bottom = min(level - 0.25, ground - 0.08)
            else:
                bottom = ground - 0.12
            # Narrow projecting coping, weathered face, planted toe and retaining wall.
            return [
                (x, inner, top),
                (x, inner + side * 0.16 * taper, top - 0.015),
                (x, inner + side * 0.16 * taper, top - 0.225),
                (
                    x,
                    water_y,
                    max(top - 0.66, level + 0.035)
                    if shore_w <= x <= shore_e
                    else max(ground + 0.018, top - 0.66),
                ),
                (x, water_y, bottom),
            ]

        for l, r in zip(xs, xs[1:]):
            a, b = cross(l), cross(r)
            for j, key in enumerate(('bridgeEdge', 'bridgeConcrete', 'grass', 'stone')):
                face = [a[j], b[j], b[j + 1], a[j + 1]]
                if side < 0:
                    face.reverse()
                if len(set(face)) < 3:
                    continue
                pieces = clipped(face) if key in ('grass', 'stone') else None
                for polygon in [face] if pieces is None else pieces:
                    bank.face(polygon, colors[key])
                    if key == 'grass':
                        bank_points.extend(polygon)
        out.add_part('荷湖护岸与岸接坡' if side == 1 else '莲湖护岸与岸接坡', bank)
    edges = shore_edges(base['water'].v)
    ground = base['terrain']
    bed = Mesh()
    for poly in lakebed_faces(([ground.v[i] for i in f] for f in ground.f), edges):
        bed.face(poly, colors['grass'])
    crop(ground)
    crop(base['green'])
    modules = {WATER: Mesh(), SOFFIT: Mesh(), BED: bed, NAV: Mesh()}
    for poly in water_faces(edges, axis):
        modules[WATER].face(poly, colors['water'])
    for name, mat, poly in abutment_faces(
        bank_sections(bank_points, axis), surface, axis
    ):
        modules[name].face(poly, colors[mat])
    for poly in navigation_faces(sorted(slopes), axis, surface, terrain):
        modules[NAV].face(poly, colors['bridgeConcrete'])
    base.update(modules)
    remove_old_crossing(roads)
    base[NODE] = out
