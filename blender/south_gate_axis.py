"""Main south gate, gate-centred ENU metres.

The 2020 GXU gate film (23 s and 90 s) fixes the lane alignment and pale stone
walks. The registered Esri trace fixes the slight bearing west of north and
the junction positions. Elevations come from the existing road and paths.
"""

import math

import numpy as np
from mathutils.bvhtree import BVHTree

from geometry import Mesh, material
from south_gate_access import FILL, ORIGIN, WALK

ASPHALT = 'site-south-gate-axis-asphalt'
PAINT = 'site-south-gate-axis-markings'
WALKS = 'site-south-gate-axis-walkways'
SOURCES = ('roads', FILL, WALK, 'site-mainwalk--1--3')
LAYERS = (ASPHALT, PAINT, WALKS)
BEARING = -0.01761
HALF_ROAD = 7.65
SOUTH = -8.0
JUNCTION = 75.85
ROAD_BOX = (-12.0, 11.0, SOUTH, JUNCTION)
JUNCTION_CUT = 72.0
ROAD_MATERIALS = ('road', 'asphalt', 'roadWhite', 'roadYellow', 'curb')
GRAY = 'southGateWalkLightGray'
# The modelled plinths leave 6.58 m between their outer edges in each wing. The pavement is a
# little narrower at the gate and widens clear of the column bases.
WALK_STATIONS = {
    'west': (
        (-3, -15.583, 5.60),
        (3.5, -15.583, 5.60),
        (8, -16.60, 5.55),
        (16, -16.80, 5.65),
        (63, -17.34, 5.65),
        (69, -17.40, 5.65),
        (73, -18.72, 5.65),
        (76.5, -19.84, 5.3),
    ),
    'east': (
        (-3, 15.583, 5.60),
        (3.5, 15.583, 5.60),
        (8, 16.55, 5.55),
        (16, 16.28, 5.65),
        (63, 15.45, 5.65),
        (69, 15.42, 5.65),
        (73, 16.91, 5.65),
        (76.5, 19.12, 5.3),
    ),
}
# Existing isolated red finishes on the inner east and west shoulders.
RED_BOXES = ((6.5, 11.1, 13.10, 55.60), (-11.4, -7.8, 13.10, 20.10))
# The old outer asphalt edges are used to map lateral elevation samples from
# the existing road. They are also the tie points along the unchanged south cut.
PREVIOUS_EDGES = (
    (-8, -8.90, 5.639),
    (-3, -8.68, 5.65),
    (0, -8.54, 6.46),
    (3.334, -7.62, 7.75),
    (6.2, -7.67, 7.75),
    (8, -7.70, 7.62),
    (12, -7.78, 7.55),
    (64.5, -8.74, 6.70),
    (67, -8.85, 6.92),
    (70, -8.03, 5.86),
    (73.5, -6.76, 4.42),
    (75.85, -6.15, 4.07),
)


def road_edges(y):
    west, east = y * BEARING - HALF_ROAD, y * BEARING + HALF_ROAD
    if y >= 0:
        return west, east
    # Hermite easing against the unchanged split approach.
    t = (y - SOUTH) / -SOUTH
    blend = t * t * (3 - 2 * t)
    return (
        (1 - blend) * (-8.90 + 0.042 * (y - SOUTH)) + blend * west,
        (1 - blend) * 5.639 + blend * east,
    )


def rect(box):
    x0, x1, y0, y1 = box
    return np.array(((x0, y0), (x1, y0), (x1, y1), (x0, y1)))


def split(poly, ring):
    """Partition one convex face into its interior and preserved exterior."""
    inside = poly
    outside = []
    for a, b in zip(ring, np.roll(ring, -1, axis=0)):
        dx, dy = b - a
        distance = dx * (inside[:, 1] - a[1]) - dy * (inside[:, 0] - a[0])
        if np.all(distance >= 0):
            continue
        if np.all(distance <= 0):
            return [poly], None
        keep, rest = [], []
        for i, (p, q) in enumerate(zip(inside, np.roll(inside, -1, axis=0))):
            u, v = distance[i], distance[(i + 1) % len(inside)]
            if u >= 0:
                keep.append(p)
            if u <= 0:
                rest.append(p)
            if u * v < 0:
                cross = p + (q - p) * (u / (u - v))
                keep.append(cross)
                rest.append(cross)
        if len(rest) >= 3:
            outside.append(np.asarray(rest))
        if len(keep) < 3:
            return [poly], None
        inside = np.asarray(keep)
    return outside, inside


def fan(points):
    for i in range(1, len(points) - 1):
        tri = points[[0, i, i + 1]]
        a, b, c = tri[:, :3]
        if np.linalg.norm(np.cross(b - a, c - a)) > 1e-8:
            yield tri


def bounding_faces(mesh, box, permitted=None):
    x0, x1, y0, y1 = box
    x0, x1 = x0 + ORIGIN[0], x1 + ORIGIN[0]
    y0, y1 = y0 + ORIGIN[1], y1 + ORIGIN[1]
    for index, (face, mat) in enumerate(zip(mesh.f, mesh.m)):
        if permitted is not None and mat not in permitted:
            continue
        points = [mesh.v[i] for i in face]
        if (
            all(p[0] < x0 for p in points)
            or all(p[0] > x1 for p in points)
            or all(p[1] < y0 for p in points)
            or all(p[1] > y1 for p in points)
        ):
            continue
        xyz = np.asarray(points, dtype=float)
        xyz[:, :2] -= ORIGIN
        yield index, mat, xyz


def add(mesh, points, mat, uv=None):
    points = points.copy()
    points[:, :2] += ORIGIN
    mesh.face([tuple(p) for p in points], mat, uvs=uv)


def replace_faces(mesh, replacements):
    # Keep authored positions, material slots and per-corner UVs elsewhere.
    old_count = len(mesh.f)
    drop = set(replacements)
    for index, fragments in replacements.items():
        for poly in fragments:
            add(
                mesh,
                poly[:, :3],
                mesh.m[index],
                poly[:, 3:].tolist() if index in mesh.face_uvs else None,
            )
    retained = [i for i in range(len(mesh.f)) if i >= old_count or i not in drop]
    mesh.face_uvs = {
        j: mesh.face_uvs[i] for j, i in enumerate(retained) if i in mesh.face_uvs
    }
    mesh.f = [mesh.f[i] for i in retained]
    mesh.m = [mesh.m[i] for i in retained]


def edit(mesh, box, rings, material_ids, donor=None):
    replacements = {}
    for index, mat, xyz in bounding_faces(mesh, box, material_ids):
        uvs = mesh.face_uvs.get(index, [(0.0, 0.0)] * len(xyz))
        poly = np.column_stack((xyz, uvs))
        remainder = [poly]
        removed = []
        for ring in rings:
            low, high = ring.min(0), ring.max(0)
            if np.any(xyz[:, :2].min(0) > high) or np.any(xyz[:, :2].max(0) < low):
                continue
            new = []
            for p in remainder:
                outer, inner = split(p, ring)
                new.extend(outer)
                if inner is not None:
                    removed.append(inner)
            remainder = new
        if removed:
            replacements[index] = [tri for outer in remainder for tri in fan(outer)]
            if donor is not None:
                for p in removed:
                    for tri in fan(p):
                        add(donor[0], tri[:, :3], donor[1])
    replace_faces(mesh, replacements)


def tree(triangles):
    points = np.asarray(triangles, dtype=float).reshape(-1, 3)
    if len(points) == 0:
        raise ValueError('South Gate grade sampler has no input surfaces')
    return BVHTree.FromPolygons(
        points.tolist(),
        np.arange(len(points)).reshape(-1, 3).tolist(),
        all_triangles=True,
    )


def z_at(surface, x, y):
    p, _, _, _ = surface.ray_cast((x, y, 25), (0, 0, -1), 65)
    return None if p is None else p.z


def sample(mesh, box, mats):
    return [
        t[:, :3] for _, _, face in bounding_faces(mesh, box, mats) for t in fan(face)
    ]


def strips(rows):
    for a, b in zip(rows, rows[1:]):
        for j in range(len(a) - 1):
            yield np.array((a[j], a[j + 1], b[j + 1]))
            yield np.array((a[j], b[j + 1], b[j]))


def stations(start, end, step=0.5):
    return np.linspace(start, end, math.ceil((end - start) / step) + 1)


def road_mesh(grade, soil, C):
    old = np.asarray(PREVIOUS_EDGES)
    rows = []
    mesh = Mesh()
    for y in stations(SOUTH, JUNCTION):
        lo, hi = road_edges(y)
        a, b = [np.interp(y, old[:, 0], old[:, j]) for j in (1, 2)]
        row = []
        for fraction in np.linspace(0.0, 1.0, 41):
            x = lo + (hi - lo) * fraction
            old_x = a + (b - a) * fraction
            dz = (0.5 - fraction) * 0.20
            x_grade = x if y >= 74.95 else old_x
            z = z_at(grade, x_grade, y)
            if z is None:
                # Graded source edge can be narrower than the registered outline
                # at the former seam. Keep the actual inner shoulder elevation.
                toward = (a + b) / 2 - old_x
                for distance in (0.08, 0.18, 0.35, 0.75):
                    z = z_at(grade, old_x + math.copysign(distance, toward), y)
                    if z is not None:
                        break
            if z is None:
                heights = [
                    z_at(grade, old_x + dz, y + d) for d in (-0.6, 0.6, -1.2, 1.2)
                ]
                available = [z for z in heights if z is not None]
                if not available:
                    raise ValueError(
                        f'No south gate carriageway grade at N={y:.2f}, E={x:.2f}'
                    )
                z = sum(available) / len(available)
            ground = z_at(soil, x, y)
            if ground is not None and SOUTH + 0.01 < y < JUNCTION - 0.01:
                z = max(z, ground + 0.024)
            row.append((x, y, z))
        rows.append(row)
    faces = list(strips(rows))
    for tri in faces:
        add(mesh, tri, C['asphalt'])
    return mesh, tree(faces)


def markings(deck, C):
    mesh = Mesh()

    def stripe(y0, y1, center, width, mat):
        rows = []
        for y in stations(y0, y1, 0.32):
            mid = center(y)
            row = []
            for x in (mid - width / 2, mid + width / 2):
                height = z_at(deck, x, y)
                if height is None:
                    raise ValueError(
                        f'South gate paint outside road at {x:.2f}, {y:.2f}'
                    )
                row.append((x, y, height + 0.017))
            rows.append(row)
        for tri in strips(rows):
            add(mesh, tri, C[mat])

    for j, start in ((0, -3.6), (1, SOUTH)):
        stripe(
            start,
            65.9,
            lambda y: road_edges(y)[j] + (0.13 if j == 0 else -0.095),
            0.10,
            'roadWhite',
        )
    for offset in (-0.142, 0.142):
        stripe(-5.7, 65.9, lambda y: BEARING * y + offset, 0.095, 'roadYellow')
    for offset in (-HALF_ROAD / 2, HALF_ROAD / 2):
        for start in np.arange(2.5, 64, 5.8):
            stripe(
                start,
                min(start + 2.8, 65.8),
                lambda y: BEARING * y + offset,
                0.12,
                'roadWhite',
            )
    for offset in np.arange(-6.8, 7.0, 0.86):
        stripe(66.45, 69.0, lambda y: BEARING * y + offset, 0.40, 'roadWhite')
    return mesh


def curb(deck, C):
    mesh = Mesh()
    for side in (0, 1):
        rows = []
        for y in stations(0, JUNCTION - 0.12):
            edge = road_edges(y)[side]
            inner = edge + (0.18 if side == 0 else -0.18)
            x0, x1 = sorted((edge, inner))
            height = z_at(deck, inner, y)
            if height is None:
                raise ValueError('South gate curb outside road')
            crossing = max(0.0, 66.35 - y, y - 69.05)
            lift = 0.043 * min(1.0, y, JUNCTION - 0.12 - y, crossing)
            rows.append(((x0, y, height + lift), (x1, y, height + lift)))
        for tri in strips(rows):
            add(mesh, tri, C['curb'])
    return mesh


def interpolate_walk(rows):
    stations_out = []
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        y0, center0, width0 = a
        y1, center1, width1 = b
        for y in stations(y0, y1):
            if i and y == y0:
                continue
            t = (y - y0) / (y1 - y0)
            # Use straight ramps at the ends and gentle changes at the gate.
            s = t * t * (3 - 2 * t) if y1 <= 8 else t
            center = center0 + (center1 - center0) * s
            width = width0 + (width1 - width0) * s
            stations_out.append((y, center - width / 2, center + width / 2))
    return stations_out


def walk_profile(ground, walkway, sections, crossfall):
    """Grade continuous slabs from actual soil and walk levels."""
    floors = []
    for y, lo, hi in sections:
        center = (lo + hi) / 2
        soil = [
            z - crossfall * (x - center) + 0.045
            for x in np.linspace(lo, hi, 17)
            if (z := z_at(ground, x, y)) is not None
        ]
        existing = [
            z - crossfall * dx
            for dx in (-0.65, 0.0, 0.65)
            for dy in (-1.25, -0.65, 0.0, 0.65, 1.25)
            if (z := z_at(walkway, center + dx, y + dy)) is not None
        ]
        if not soil and not existing:
            raise ValueError('No grade for the widened South Gate walk')
        preferred = float(np.median(existing)) if existing else -math.inf
        floors.append(max(preferred, *soil) if soil else preferred)
    chainage = np.array([row[0] for row in sections])
    # Propagate short grade highs along the walk rather than copying the old
    # path's isolated steps into individual triangles of the new pavement.
    grade = np.max(np.array(floors) - 0.092 * abs(chainage[:, None] - chainage), axis=1)
    return dict(zip(chainage, grade))


def walk_contacts(walkway, sections, profile, crossfall, edge):
    """Bring the slab edge to intersecting walkways without picking up individual steps."""
    samples = []
    for y, lo, hi in sections:
        x = lo if edge < 0 else hi
        z = z_at(walkway, x + edge * 0.09, y)
        if z is not None:
            slab = profile[y] + crossfall * (x - (lo + hi) / 2)
            samples.append((y, z - slab))
    if not samples:
        return dict.fromkeys(profile, 0.0)
    north, delta = np.asarray(samples).T
    result = {}
    for y in profile:
        distance = abs(north - y)
        closest = min(distance)
        if closest >= 2.5:
            result[y] = 0.0
            continue
        match = distance < min(2.5, closest + 0.85)
        weights = 1 / (0.04 + distance[match] ** 2)
        taper = (1 + math.cos(math.pi * closest / 2.5)) * 0.5
        result[y] = float(np.average(delta[match], weights=weights) * taper)
    return result


def walks(ground, walkway, C):
    new = Mesh()
    rings = []
    for side, controls in WALK_STATIONS.items():
        rows = []
        outline = []
        sections = interpolate_walk(controls)
        crossfall = 0.018 if side == 'west' else -0.018
        profile = walk_profile(ground, walkway, sections, crossfall)
        west = walk_contacts(walkway, sections, profile, crossfall, -1)
        east = walk_contacts(walkway, sections, profile, crossfall, 1)
        for y, lo, hi in sections:
            outline.append(((lo, y), (hi, y)))
            row = []
            lift = 0.0
            for x in np.linspace(lo, hi, 15):
                fraction = (x - lo) / (hi - lo)
                contact = west[y] * (1 - fraction) + east[y] * fraction
                top = profile[y] + crossfall * (x - (lo + hi) / 2) + contact
                soil = z_at(ground, x, y)
                if soil is not None:
                    lift = max(lift, soil + 0.026 - top)
                row.append((x, y, top))
            rows.append([(x, y, z + lift) for x, y, z in row])
        rings.extend(
            np.asarray((a, b, d, c)) for (a, b), (c, d) in zip(outline, outline[1:])
        )
        for tri in strips(rows):
            add(new, tri, C[GRAY])
        for edge, direction in ((0, -1), (-1, 1)):
            inner_edge = (side == 'west' and edge == -1) or (
                side == 'east' and edge == 0
            )
            for a, b in zip(rows, rows[1:]):
                p, q = a[edge], b[edge]
                if inner_edge and p[1] < 69.05 and q[1] > 66.35:
                    continue
                ends = []
                for x, y, z in (p, q):
                    soil = z_at(ground, x, y)
                    contact = z_at(walkway, x + 0.08 * direction, y)
                    levels = [level for level in (soil, contact) if level is not None]
                    ends.append((x, y, min(z, max(levels) - 0.014) if levels else z))
                if max(p[2] - ends[0][2], q[2] - ends[1][2]) > 0.075:
                    add(new, np.asarray((p, ends[0], ends[1], q)), C['curb'])
    return new, rings


def crossing_landings(pavement, deck, ground, C):
    """Join the widened walks to both ends of the northern crossing."""
    rings = []
    y0, y1 = 66.35, 69.05
    primary = tree(
        [
            t
            for _, _, face in bounding_faces(pavement, (-24, 25, 65, 71), {C[GRAY]})
            for t in fan(face)
        ]
    )
    for side, name in enumerate(('west', 'east')):
        walk_rows = np.asarray(interpolate_walk(WALK_STATIONS[name]))
        rows = []
        outline = []
        for y in stations(y0, y1, 0.25):
            edge = road_edges(y)[side]
            inner = edge + (0.035 if side == 0 else -0.035)
            edge_z = z_at(deck, inner, y)
            outside = np.interp(y, walk_rows[:, 0], walk_rows[:, 2 if side == 0 else 1])
            # Approach the new walkway at its edge grade. Sampling just inside
            # avoids a BVH miss on a shared edge at machine precision.
            grade = z_at(primary, outside + (-0.001 if side == 0 else 0.001), y)
            if grade is None:
                raise ValueError('South Gate crossing landing misses the widened walk')
            lo, hi = sorted((outside, edge))
            outline.append(((lo, y), (hi, y)))
            row = []
            for x in np.linspace(lo, hi, 23):
                blend = abs((x - edge) / (outside - edge))
                target = edge_z + 0.009 + blend * (grade - edge_z - 0.009)
                soil = z_at(ground, x, y)
                if soil is not None and abs(x - edge) > 0.075:
                    target = max(target, soil + 0.021)
                row.append((x, y, target))
            # Across a sheared edge each pair needs the same triangulation.
            rows.append(row)
        for (a, b), (c, d) in zip(outline, outline[1:]):
            rings.append(np.asarray((a, b, d, c)))
        for tri in strips(rows):
            add(pavement, tri, C[GRAY])
    return rings


def apply(base, C):
    """Build the road, co-registered paint and both pedestrian corridors once."""
    if any(layer in base for layer in LAYERS):
        raise ValueError('South Gate axis has already been generated')
    if GRAY not in C:
        C[GRAY] = material(GRAY, (0.48, 0.485, 0.47), 0.96)

    roads = base['roads']
    inputs = base[FILL]
    approach = (-13.0, 12.0, SOUTH - 1.0, JUNCTION + 1.5)
    grades = sample(
        roads, approach, {C[k] for k in ('road', 'asphalt', 'roadWhite', 'roadYellow')}
    )
    grades += sample(inputs, approach, {C['asphalt']})
    road_grade = tree(grades)
    frame = (-24.0, 25.0, -6.0, 79.0)
    terrain = sample(base['terrain'], frame, None)
    soil = tree(terrain)
    landscape = sample(base['green'], frame, None)
    walk_soil = tree(terrain + landscape)
    walk_mats = {C[k] for k in ('path', 'gatePaving', 'yucaiSidewalkAggregate')}
    walk_grade = tree(
        [
            t
            for name in ('roads', WALK, 'site-mainwalk--1--3')
            for t in sample(base[name], frame, walk_mats)
        ]
    )
    roadway, deck = road_mesh(road_grade, soil, C)
    pavement, rings = walks(walk_soil, walk_grade, C)
    rings += crossing_landings(pavement, deck, soil, C)
    road_mats = {C[k] for k in ROAD_MATERIALS}
    x0, x1, y0, y1 = ROAD_BOX
    low_west, low_east = road_edges(JUNCTION_CUT)
    high_west, high_east = road_edges(y1)
    throat_cut = rect((x0, x1, y0, JUNCTION_CUT))
    # Preserve the original cross-street cheeks beyond the continuing road edges.
    north_cut = np.array(
        (
            (low_west, JUNCTION_CUT),
            (low_east, JUNCTION_CUT),
            (high_east, y1),
            (high_west, y1),
        )
    )
    edit(roads, ROAD_BOX, [throat_cut, north_cut], road_mats)
    edit(inputs, ROAD_BOX, [throat_cut, north_cut], {C['asphalt']})
    edit(roads, frame, rings, {C['path'], C['curb'], C['yucaiSidewalkAggregate']})
    edit(base[WALK], frame, rings, {C['gatePaving'], C['curb']})
    all_red = (-11.4, 11.1, 13.10, 55.60)
    edit(
        base['site-mainwalk--1--3'],
        all_red,
        [rect(b) for b in RED_BOXES],
        {C['yucaiSidewalkAggregate']},
        (pavement, C[GRAY]),
    )
    edit(
        base['site-mainwalk--1--3'],
        frame,
        rings,
        {C['curb'], C['yucaiSidewalkAggregate']},
    )
    roadway.extend(curb(deck, C))
    base.update({ASPHALT: roadway, PAINT: markings(deck, C), WALKS: pavement})
