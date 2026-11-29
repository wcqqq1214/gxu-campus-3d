"""Refit two verified continuous approaches east of the campus centre."""

import math
from copy import copy

from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

from geometry import Mesh
from refine_roads_west import _bands, _source_uv, _split
from site_geometry import inside, mesh_triangles, ring_distance

# West wall lane; walkway across the dining forecourt. Both stop before the
# next unchanged junction or stair. Heights and tangent grades are model ties.
LANE = (452, -550, 470, -498)
WALK = (573, -484, 604, -469)

# way/1076517221 (area=yes, highway=pedestrian), from the existing OSM-derived
# surface geometry. The narrower way/1501460958 crosses this paved forecourt.
# Keep both road sheets unchanged and bed the visible upper sheet over the full
# mapped area; the older WALK profile only covered the central strip.
FORECOURT = (
    (614.8097858616937, -461.5549839997145),
    (614.8405617428814, -500.0828359998893),
    (574.2882084787182, -500.12736400001415),
    (574.2471739694961, -456.968599999904),
    (614.7995272351171, -456.9240719997791),
)
FORECOURT_CLEARANCE = 0.08
FORECOURT_FADE = 2.0
# way/1501460958: preserve the established upper walkway profile. Elsewhere,
# including the three overlapping OSM step ways, bed the lower plaza sheet.
FORECOURT_WALK = (
    (569.4061471644661, -477.6163915031591),
    (569.4040567118338, -475.4163924963393),
    (604.5501134494082, -475.38299649634456),
    (604.5522039020404, -477.58299550316434),
)
# way/1501460956 crosses the plaza between the north and south step ways.
FORECOURT_WALKS = (
    FORECOURT_WALK,
    (
        (609.3909042742487, -462.301831661045),
        (611.5909033584885, -462.29982433841457),
        (611.6114206130995, -484.78646433859154),
        (609.4114215288597, -484.788471661222),
    ),
)


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3.0 - 2.0 * t)


def profile(u, length, south, north, inlet, outlet):
    t = min(1.0, max(0.0, u / length))
    return (
        south
        + (north - south) * smooth(t)
        + length * t * (1.0 - t) * (inlet * (1.0 - t) - outlet * t)
    )


def displacement(box, x, y, sample, soil):
    if box == LANE:
        along = y + 550
        axis = 463.605 - (y + 527.353) * 0.03195
        offset = x - axis
        cx, cy = axis + max(-3.2, min(3.2, offset)), y
        target = profile(along, 52, 2.84, 7.68, 0.030, 0.062)
        weight = (
            smooth(along / 5)
            * smooth((52 - along) / 5)
            * smooth((x - 452) / 6)
            * smooth((470 - x) / 2.0)
        )
    else:
        along = x - 573
        axis = -476.516 + (x - 569.405) * 0.00095
        offset = y - axis
        cx, cy = x, axis + max(-0.9, min(0.9, offset))
        target = profile(along, 31, 4.43, 0.93, -0.16, 0.020)
        weight = (
            smooth(along / 2.5)
            * smooth((31 - along) / 2.5)
            * smooth((y + 484) / 5.5)
            * smooth((-469 - y) / 5.5)
        )
    if not weight:
        return 0.0
    # Sample the continuous road sheet. Some paint strips replace asphalt triangles.
    road_z = sample('pavement', cx, cy)
    existing = sample('grass', x, y) if soil else road_z
    # Slight crossfall is confined to the model fit. Preserve surface thickness
    # and marking separation by translating every road layer by the same field.
    bed_clearance = 0.22 if box == LANE else 0.14
    if soil and box == WALK:
        # The mapped path overlaps the wider square. Immediately beyond the
        # path edges, the square's own triangles can be lower. Bed the lower
        # pavement as well, including knots just inside a path edge.
        levels = [
            sample('pavement', x, sy, optional=True)
            for sy in (y, axis - 1.6, axis + 1.6)
        ]
        lowest = min([road_z] + [z for z in levels if z is not None])
        bed_clearance += road_z - lowest
    return weight * (
        target + 0.012 * offset - (bed_clearance if soil else 0.0) - existing
    )


def cut_cells(poly, box):
    x0, y0, x1, y1 = box
    for axis, cut, high in (
        (0, x0, True),
        (0, x1, False),
        (1, y0, True),
        (1, y1, False),
    ):
        low, upper = _split(poly, axis, cut)
        poly, outside = (upper, low) if high else (low, upper)
        if len(outside) >= 3:
            yield outside, None
        if len(poly) < 3:
            return
    for row in _bands(poly, 1, range(y0 + 1, y1)):
        for piece in _bands(row, 0, range(x0 + 1, x1)):
            yield piece, True


def local_faces(mesh, box, ground):
    x0, y0, x1, y1 = box
    patch, indices = Mesh(), set()
    for i, face in enumerate(mesh.f):
        pts = [mesh.v[j] for j in face]
        if (
            max(p[0] for p in pts) <= x0
            or min(p[0] for p in pts) >= x1
            or max(p[1] for p in pts) <= y0
            or min(p[1] for p in pts) >= y1
        ):
            continue
        patch.face(pts, mesh.m[i], _source_uv(mesh, i, pts, ground))
        indices.add(i)
    return patch, indices


def _forecourt_pavement(road, colors, extent):
    local, _ = local_faces(road, extent, False)
    triangles = mesh_triangles(local)
    materials = {colors[k] for k in ('asphalt', 'road', 'roadYellow', 'curb', 'path')}
    faces = [f for f, i in triangles if local.m[i] in materials]
    vertical = BVHTree.FromPolygons(local.v, faces, all_triangles=True)
    planar_vertices, planar_faces = [], []
    for face in faces:
        start = len(planar_vertices)
        planar_vertices.extend((local.v[j][0], local.v[j][1], 0.0) for j in face)
        planar_faces.append((start, start + 1, start + 2))
    planar = BVHTree.FromPolygons(planar_vertices, planar_faces, all_triangles=True)
    source = [[local.v[j] for j in face] for face in faces]
    return vertical, planar, source


def bed_forecourt(road, soil, colors, *, force=False):
    """Fill only low grass below the visible mapped forecourt pavement.

    Raising soil rather than the road preserves the established WALK profile,
    the three mapped step surfaces and every adjoining road contact. High ground
    is retained, so this pass cannot bury a lower neighbouring surface.
    """
    if not force and getattr(soil, 'graduate_forecourt_bedded', False):
        return soil
    x0 = min(p[0] for p in FORECOURT)
    y0 = min(p[1] for p in FORECOURT)
    x1 = max(p[0] for p in FORECOURT)
    y1 = max(p[1] for p in FORECOURT)
    extent = (
        x0 - FORECOURT_FADE,
        y0 - FORECOURT_FADE,
        x1 + FORECOURT_FADE,
        y1 + FORECOURT_FADE,
    )
    pavement, planar, pavement_triangles = _forecourt_pavement(road, colors, extent)
    selected = set()
    local = Mesh()
    for i, (face, mat) in enumerate(zip(soil.f, soil.m)):
        if mat != colors['grass']:
            continue
        pts = [soil.v[j] for j in face]
        if (
            max(p[0] for p in pts) <= extent[0]
            or min(p[0] for p in pts) >= extent[2]
            or max(p[1] for p in pts) <= extent[1]
            or min(p[1] for p in pts) >= extent[3]
        ):
            continue
        local.face(pts, mat, soil.face_uvs.get(i))
        selected.add(i)
    if not selected:
        raise ValueError('Missing graduate forecourt grass')

    def at(tree, x, y):
        return tree.ray_cast(Vector((x, y, 100)), Vector((0, 0, -1)), 200)[0]

    def highest(x, y):
        # A ray exactly on a pavement end edge can miss that sheet by a few ULPs.
        # Sample its immediate neighbourhood as well; this only chooses the upper
        # sheet inside an already constrained walkway piece, not across regions.
        # BVH coordinates are float32, so the offset must exceed one ULP at
        # campus coordinates (about 0.06 mm here); one millimetre is sufficient.
        hits = [
            at(pavement, x + dx, y + dy)
            for dx, dy in (
                (0.0, 0.0),
                (1e-3, 0.0),
                (-1e-3, 0.0),
                (0.0, 1e-3),
                (0.0, -1e-3),
            )
        ]
        return max(
            (hit for hit in hits if hit is not None),
            key=lambda hit: hit.z,
            default=None,
        )

    def lowest(x, y):
        # BVH returns the upper sheet. Step down through overlapping pavement so
        # a high step or crossing cannot fill the soil through the lower plaza.
        def sample(dx, dy):
            start = 100.0
            result = None
            for _ in range(64):
                hit = pavement.ray_cast(
                    Vector((x + dx, y + dy, start)), Vector((0, 0, -1)), 200
                )[0]
                if hit is None:
                    break
                result = hit
                start = hit.z - 1e-4
            return result

        result = sample(0.0, 0.0)
        if result is None:
            # The nearest-point query can put an outer-ring corner back on a
            # float32 pavement edge. Retry the same lower-sheet query nearby.
            hits = [
                sample(dx, dy)
                for dx, dy in (
                    (1e-3, 0.0),
                    (-1e-3, 0.0),
                    (0.0, 1e-3),
                    (0.0, -1e-3),
                )
            ]
            result = min(
                (hit for hit in hits if hit is not None),
                key=lambda hit: hit.z,
                default=None,
            )
        return result

    def target(x, y, old, *, contained=None, walkway=None):
        if contained is None:
            contained = inside((x, y), FORECOURT)
        distance = 0.0 if contained else ring_distance((x, y), FORECOURT)
        if not contained and distance >= FORECOURT_FADE:
            return old
        if walkway is None:
            walkway = any(inside((x, y), ring) for ring in FORECOURT_WALKS)
        top = highest(x, y) if walkway else lowest(x, y)
        if top is None:
            nearest_result = planar.find_nearest(Vector((x, y, 0.0)))
            nearest = nearest_result[0]
            if nearest is None:
                return old
            # A constrained piece can have a vertex just beyond the mapped ring.
            # Bed that boundary corner from the nearest pavement; retain genuinely
            # unsurfaced interior holes rather than extending pavement across them.
            if contained and nearest_result[3] > 0.05:
                return old
            nearest_walkway = any(
                inside((nearest.x, nearest.y), ring) for ring in FORECOURT_WALKS
            )
            top = (
                highest(nearest.x, nearest.y)
                if nearest_walkway
                else lowest(nearest.x, nearest.y)
            )
            if top is None:
                return old
        weight = (
            1.0 if contained else smooth((FORECOURT_FADE - distance) / FORECOURT_FADE)
        )
        contact = top.z - FORECOURT_CLEARANCE
        if force:
            # Late terrain stages can also raise the early bed through the road.
            # Restore full contact inside and ease the same correction to zero
            # outside, using each corner's actual position rather than its face's.
            return old + weight * (contact - old)
        return old + weight * max(0.0, contact - old)

    if force:
        # The early bed is already densely constrained. Re-running CDT on its
        # overlapping contact triangles loses owner metadata; adjust the final
        # faces in place instead, preserving topology, UVs and non-grass layers.
        # Classify walkway ownership by whole face: opposite sides of an upper
        # walkway need different soil heights at the same XY.
        result = copy(soil)
        result.v = list(soil.v)
        result.f, result.m, result.face_uvs = [], [], {}
        for i, (face, mat) in enumerate(zip(soil.f, soil.m)):
            if i not in selected:
                if i in soil.face_uvs:
                    result.face_uvs[len(result.f)] = soil.face_uvs[i]
                result.f.append(face)
                result.m.append(mat)
                continue
            pts = [soil.v[j] for j in face]
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            face_walkway = any(inside((cx, cy), ring) for ring in FORECOURT_WALKS)
            adjusted = [
                (x, y, target(x, y, z, walkway=face_walkway)) for x, y, z in pts
            ]
            result.face(adjusted, mat, soil.face_uvs.get(i))
        result.graduate_forecourt_bedded = True
        return result

    # A regular grid can bridge a lower road triangle even when every grid knot
    # is safe. Constrain the new soil triangles to both source triangulations so
    # road/soil clearance interpolates between shared edges instead of crossing
    # an unseen height discontinuity inside a cell.
    triangles = mesh_triangles(local)
    coords = []
    by_xy = {}

    def vertex(p):
        xy = tuple(p[:2])
        if xy not in by_xy:
            by_xy[xy] = len(coords)
            coords.append(xy)
        return by_xy[xy]

    def stations(low, high):
        return sorted(
            {low, high}
            | {i * 0.5 for i in range(math.ceil(low / 0.5), math.floor(high / 0.5) + 1)}
        )

    # Regular knots localize the two-metre fade; pavement constraints alone
    # would spread a raised knot across the original coarse terrain triangles.
    for x in stations(*extent[::2]):
        for y in stations(*extent[1::2]):
            vertex((x, y))

    faces = [[vertex(local.v[j]) for j in ids] for ids, _ in triangles]
    edges = []
    for triangle in pavement_triangles:
        ids = [vertex(p) for p in triangle]
        edges.extend(zip(ids, ids[1:] + ids[:1]))
    for ring in (FORECOURT, *FORECOURT_WALKS):
        ids = [vertex(p) for p in ring]
        edges.extend(zip(ids, ids[1:] + ids[:1]))
    positions, _, pieces, original_verts, _, parents = delaunay_2d_cdt(
        [Vector((x - x0, y - y0)) for x, y in coords],
        edges,
        faces,
        0,
        1e-7,
        True,
    )
    xy = [
        coords[src[0]] if src else (p.x + x0, p.y + y0)
        for p, src in zip(positions, original_verts)
    ]

    def source_height(owner, x, y):
        ids, _ = triangles[owner]
        a, b, c = [local.v[j] for j in ids]
        det = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(det) < 1e-12:
            return -math.inf
        u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / det
        v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / det
        return a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])

    graded = Mesh()
    for piece, source in zip(pieces, parents):
        # Mode 0 also triangulates the convex hull outside the source soil.
        # Discard unowned pieces and assign overlaps to the higher original
        # surface, retaining the same no-lowering rule at duplicated contacts.
        if not source:
            continue
        cx = sum(xy[j][0] for j in piece) / len(piece)
        cy = sum(xy[j][1] for j in piece) / len(piece)
        piece_contained = inside((cx, cy), FORECOURT)
        piece_walkway = any(inside((cx, cy), ring) for ring in FORECOURT_WALKS)
        owner = max(source, key=lambda i: source_height(i, cx, cy))
        ids, fi = triangles[owner]
        a, b, c = [local.v[j] for j in ids]
        uvs = local.face_uvs.get(fi) or [
            (local.v[j][0] / 4, local.v[j][1] / 4) for j in local.f[fi]
        ]
        au, bu, cu = [uvs[local.f[fi].index(j)] for j in ids]
        det = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(det) < 1e-12:
            continue
        pts, tex = [], []
        for j in piece:
            x, y = xy[j]
            u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / det
            v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / det
            old = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])
            pts.append(
                (
                    x,
                    y,
                    target(
                        x,
                        y,
                        old,
                        contained=piece_contained,
                        walkway=piece_walkway,
                    ),
                )
            )
            tex.append(
                tuple(au[k] + u * (bu[k] - au[k]) + v * (cu[k] - au[k]) for k in (0, 1))
            )
        graded.face(pts, local.m[fi], tex)
    result = copy(soil)
    result.v = list(soil.v)
    result.face_uvs = {
        j: soil.face_uvs[i]
        for j, i in enumerate(i for i in range(len(soil.f)) if i not in selected)
        if i in soil.face_uvs
    }
    result.f = [face for i, face in enumerate(soil.f) if i not in selected]
    result.m = [mat for i, mat in enumerate(soil.m) if i not in selected]
    result.extend(graded)
    result.graduate_forecourt_bedded = True
    return result


def fit(road, soil, colors, box):
    layers = [local_faces(road, box, False), local_faces(soil, box, True)]
    tris = [mesh_triangles(local) for local, _ in layers]
    materials = [
        {colors['asphalt'], colors['path'], colors['roadYellow'], colors['curb']},
        {colors['grass']},
    ]
    trees = {}
    for k, ((local, _), tri, mats) in enumerate(zip(layers, tris, materials)):
        faces = [f for f, i in tri if local.m[i] in mats]
        trees[('pavement', 'grass')[k]] = BVHTree.FromPolygons(
            local.v, faces, all_triangles=True
        )

    def sample(key, x, y, optional=False):
        hit = trees[key].ray_cast((x, y, 80), (0, 0, -1), 150)[0]
        if hit is None:
            if optional:
                return None
            raise ValueError(f'Missing {key} at ({x:.3f}, {y:.3f})')
        return hit.z

    results = []
    for k, (mesh, (local, ids), triangles) in enumerate(
        zip((road, soil), layers, tris)
    ):
        # The same sampled displacement acts on coincident pavement layers.
        # Bilinear interpolation also ties independent source triangles at cuts.
        x0, y0, x1, y1 = box
        field = {
            (x, y): displacement(box, x, y, sample, k == 1)
            for x in range(x0, x1 + 1)
            for y in range(y0, y1 + 1)
        }

        def dz(x, y):
            ix = min(x1 - 1, max(x0, math.floor(x)))
            iy = min(y1 - 1, max(y0, math.floor(y)))
            u, v = x - ix, y - iy
            return (1 - v) * ((1 - u) * field[ix, iy] + u * field[ix + 1, iy]) + v * (
                (1 - u) * field[ix, iy + 1] + u * field[ix + 1, iy + 1]
            )

        result = copy(mesh)
        result.v = list(mesh.v)
        result.f = []
        result.m = []
        result.face_uvs = {}
        for i, face in enumerate(mesh.f):
            if i not in ids:
                if i in mesh.face_uvs:
                    result.face_uvs[len(result.f)] = mesh.face_uvs[i]
                result.f.append(face)
                result.m.append(mesh.m[i])
        for face, fi in triangles:
            uv = local.face_uvs[fi]
            poly = [(*local.v[j], *uv[local.f[fi].index(j)]) for j in face]
            for piece, active in cut_cells(poly, box):
                vertices = [
                    (x, y, z + (dz(x, y) if active else 0.0)) for x, y, z, _, _ in piece
                ]
                for i in range(1, len(piece) - 1):
                    corners = (0, i, i + 1)
                    a, b, c = [vertices[j] for j in corners]
                    # Keep vertical road kerbs alongside horizontal surfaces.
                    ab = [p - q for p, q in zip(b, a)]
                    ac = [p - q for p, q in zip(c, a)]
                    if (
                        max(
                            abs(ab[j - 1] * ac[j - 2] - ab[j - 2] * ac[j - 1])
                            for j in range(3)
                        )
                        < 1e-10
                    ):
                        continue
                    result.face(
                        [vertices[j] for j in corners],
                        local.m[fi],
                        [piece[j][3:] for j in corners],
                    )
        results.append(result)
    if box == WALK:
        results[1] = bed_forecourt(results[0], results[1], colors)
    return results


def apply(base, colors):
    if getattr(base['terrain'], 'east_approach_grades', False):
        return
    road, soil = base['roads'], base['terrain']
    for box in (LANE, WALK):
        road, soil = fit(road, soil, colors, box)
    soil.east_approach_grades = True
    base.update(roads=road, terrain=soil)
