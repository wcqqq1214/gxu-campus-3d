"""Smooth the mapped northern perimeter service-road bend without changing its joins."""

import json
import math
from bisect import bisect_left
from copy import copy
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from geometry import Mesh
from shore_geometry import bounds, overlaps
from site_geometry import mesh_triangles, split_convex


def _area(points):
    return (
        abs(
            sum(
                a[0] * b[1] - a[1] * b[0]
                for a, b in zip(points, points[1:] + points[:1])
            )
        )
        / 2
    )


def _normal(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    return (-dy / length, dx / length), length


def _sections(axis, half_width):
    """The original mitred cross-sections at the five protected bend stations."""
    result = []
    for i in range(1, 6):
        incoming, _ = _normal(axis[i - 1], axis[i])
        outgoing, _ = _normal(axis[i], axis[i + 1])
        nx, ny = incoming[0] + outgoing[0], incoming[1] + outgoing[1]
        length = math.hypot(nx, ny)
        nx, ny = nx / length, ny / length
        scale = half_width / (nx * incoming[0] + ny * incoming[1])
        x, y = axis[i]
        result.append(
            ((x + nx * scale, y + ny * scale), (x - nx * scale, y - ny * scale))
        )
    return result


def _section_quads(sections):
    result = []
    for a, b in zip(sections, sections[1:]):
        quad = [a[0], b[0], b[1], a[1]]
        signed = sum(
            p[0] * q[1] - p[1] * q[0] for p, q in zip(quad, quad[1:] + quad[:1])
        )
        result.append(quad if signed > 0 else quad[::-1])
    return result


def source_quads(config):
    return _section_quads(_sections(config['axis'], config['halfWidth']))


def smooth_axis(config):
    """Interpolate every OSM segment with bounded, chord-scaled Hermite tangents."""
    axis = config['axis']
    points = axis[1:6]
    directions = []
    for a, b in [(axis[0], axis[1]), *zip(points, points[1:]), (axis[-2], axis[-1])]:
        normal, _ = _normal(a, b)
        directions.append((normal[1], -normal[0]))
    tangents = [directions[0]]
    for incoming, outgoing in zip(directions[1:-2], directions[2:-1]):
        x, y = incoming[0] + outgoing[0], incoming[1] + outgoing[1]
        length = math.hypot(x, y)
        tangents.append((x / length, y / length))
    tangents.append(directions[-1])
    result = []
    for i, (a, b) in enumerate(zip(points, points[1:])):
        chord = math.dist(a, b)
        # Short chords need a long enough tangent for the inner offset to
        # advance. Bound the long approach chord's departure from the OSM line.
        scale = min(chord * config['tangentScale'], config['maximumTangentLength'])
        ma = tuple(v * scale for v in tangents[i])
        mb = tuple(v * scale for v in tangents[i + 1])

        def evaluate(t):
            t2, t3 = t * t, t * t * t
            point = tuple(
                (2 * t3 - 3 * t2 + 1) * a[k]
                + (t3 - 2 * t2 + t) * ma[k]
                + (-2 * t3 + 3 * t2) * b[k]
                + (t3 - t2) * mb[k]
                for k in range(2)
            )
            tangent = tuple(
                (6 * t2 - 6 * t) * a[k]
                + (3 * t2 - 4 * t + 1) * ma[k]
                + (-6 * t2 + 6 * t) * b[k]
                + (3 * t2 - 2 * t) * mb[k]
                for k in range(2)
            )
            return point, tangent

        dense_count = max(8, math.ceil(chord / 0.05))
        dense = [evaluate(j / dense_count) for j in range(dense_count + 1)]
        distances = [0.0]
        for u, v in zip(dense, dense[1:]):
            distances.append(distances[-1] + math.dist(u[0], v[0]))
        count = max(1, math.ceil(distances[-1] / config['maximumSampleSpacing']))
        for j in range(count + 1):
            if i and j == 0:
                continue
            distance = distances[-1] * j / count
            k = min(dense_count - 1, max(0, bisect_left(distances, distance) - 1))
            span = distances[k + 1] - distances[k]
            t = (k + (distance - distances[k]) / span if span else k) / dense_count
            result.append(evaluate(t))
    return result


def _height_sampler(mesh, material, quads, stats=None, maximum_distance=2.0):
    points = [p for quad in quads for p in quad]
    x0, y0, x1, y1 = bounds(points)
    extent = (x0 - 3, y0 - 3, x1 + 3, y1 + 3)
    local = Mesh()
    for face, mat in zip(mesh.f, mesh.m):
        pts = [mesh.v[i] for i in face]
        if mat != material or not overlaps(bounds(pts), extent):
            continue
        local.face(pts, mat)
    triangles = [tuple(local.v[i] for i in ids) for ids, _ in mesh_triangles(local)]
    if not triangles:
        raise ValueError('North smooth-road source surface is missing')
    tree = BVHTree.FromPolygons(
        [p for tri in triangles for p in tri],
        [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(triangles))],
        all_triangles=True,
    )

    def height(x, y):
        hit, normal, index, _ = tree.ray_cast(
            Vector((x, y, 200)), Vector((0, 0, -1)), 400
        )
        if hit is None or abs(normal.z) <= 0.1:
            nearest = None
            for candidate, triangle in enumerate(triangles):
                a, b, c = triangle
                ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
                vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
                nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
                if abs(nz) <= 0.1 * math.sqrt(nx * nx + ny * ny + nz * nz):
                    continue
                for p, q in ((a, b), (b, c), (c, a)):
                    dx, dy = q[0] - p[0], q[1] - p[1]
                    length_squared = dx * dx + dy * dy
                    factor = (
                        max(
                            0.0,
                            min(
                                1.0,
                                ((x - p[0]) * dx + (y - p[1]) * dy) / length_squared,
                            ),
                        )
                        if length_squared
                        else 0.0
                    )
                    distance = math.hypot(
                        x - p[0] - factor * dx, y - p[1] - factor * dy
                    )
                    if nearest is None or distance < nearest[0]:
                        nearest = (distance, candidate)
            if nearest is None or nearest[0] > maximum_distance:
                raise ValueError(
                    f'North smooth-road height left the source carriageway at {(x, y)}'
                )
            distance, index = nearest
            if stats is not None:
                stats['nearestFallbacks'] += 1
                stats['maximumNearestDistanceMeters'] = max(
                    stats['maximumNearestDistanceMeters'], distance
                )
        elif stats is not None:
            stats['rayHits'] += 1
        a, b, c = triangles[index]
        determinant = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        dx = (
            (b[2] - a[2]) * (c[1] - a[1]) - (c[2] - a[2]) * (b[1] - a[1])
        ) / determinant
        dy = (
            (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])
        ) / determinant
        return a[2] + dx * (x - a[0]) + dy * (y - a[1])

    return height


def _cap_profile(mesh, material, left, right, fallback):
    """Interpolate only retained triangle edges actually collinear with a cap."""
    dx, dy = right[0] - left[0], right[1] - left[1]
    length_squared = dx * dx + dy * dy
    length = math.sqrt(length_squared)
    extent = (
        min(left[0], right[0]) - 0.001,
        min(left[1], right[1]) - 0.001,
        max(left[0], right[0]) + 0.001,
        max(left[1], right[1]) + 0.001,
    )
    local = Mesh()
    for face, mat in zip(mesh.f, mesh.m):
        if mat != material:
            continue
        points = [mesh.v[i] for i in face]
        if not overlaps(bounds(points), extent):
            continue
        local.face(points, mat)

    def parameter(point):
        return ((point[0] - left[0]) * dx + (point[1] - left[1]) * dy) / length_squared

    def distance(point):
        return abs(dx * (point[1] - left[1]) - dy * (point[0] - left[0])) / length

    edges = []
    parameters = [0.0, 0.5, 1.0]
    for ids, _ in mesh_triangles(local):
        points = [local.v[i] for i in ids]
        for a, b in zip(points, points[1:] + points[:1]):
            if distance(a) > 2e-5 or distance(b) > 2e-5:
                continue
            ta, tb = parameter(a), parameter(b)
            if max(ta, tb) < -1e-8 or min(ta, tb) > 1 + 1e-8 or abs(tb - ta) < 1e-12:
                continue
            lo, hi = max(0.0, min(ta, tb)), min(1.0, max(ta, tb))
            if hi - lo < 1e-9:
                continue
            za = a[2] + (lo - ta) * (b[2] - a[2]) / (tb - ta)
            zb = a[2] + (hi - ta) * (b[2] - a[2]) / (tb - ta)
            edges.append((lo, hi, za, zb))
            # Preserve the exact shared lane boundaries when a computed edge
            # ends a few ulps short. A near-1 and an exact 1 form a zero quad.
            parameters.extend(
                t for t in (lo, hi) if min(abs(t - k) for k in (0, 0.5, 1)) > 1e-8
            )
    parameters.sort()
    parameters = [
        value
        for i, value in enumerate(parameters)
        if not i or value - parameters[i - 1] > 1e-8
    ]
    profile = []
    for value in parameters:
        heights = []
        for lo, hi, za, zb in edges:
            if lo - 1e-8 <= value <= hi + 1e-8:
                factor = min(1.0, max(0.0, (value - lo) / (hi - lo)))
                heights.append(za + factor * (zb - za))
        x, y = left[0] + value * dx, left[1] + value * dy
        profile.append((value, max(heights) if heights else fallback(x, y)))
    return profile


def _section_point(points, parameters, value):
    # Merging nearly identical cap parameters can move a shared station by a
    # few ulps beyond one source section's endpoint. Clamp only that roundoff.
    if abs(value - parameters[0]) < 1e-9:
        value = parameters[0]
    elif abs(value - parameters[-1]) < 1e-9:
        value = parameters[-1]
    index = bisect_left(parameters, value)
    if index < len(parameters) and abs(parameters[index] - value) < 1e-12:
        return points[index]
    if index == 0 or index == len(parameters):
        raise ValueError('North smooth-road cross-section parameter left its domain')
    a, b = index - 1, index
    factor = (value - parameters[a]) / (parameters[b] - parameters[a])
    return tuple(
        points[a][k] + factor * (points[b][k] - points[a][k]) for k in range(3)
    )


def _snap_cap_vertex(point, caps, tolerance):
    # Decoded source vertices can sit on either side of the original cap by
    # half a position-grid cell. Share the cap before clipping either side.
    x, y, z = point
    for left, right in caps:
        dx, dy = right[0] - left[0], right[1] - left[1]
        length = math.hypot(dx, dy)
        u = ((x - left[0]) * dx + (y - left[1]) * dy) / length**2
        if not -tolerance <= u * length <= length + tolerance:
            continue
        if abs(dx * (y - left[1]) - dy * (x - left[0])) > tolerance * length:
            continue
        for knot in (0, 0.5, 1):
            if abs(u - knot) * length <= tolerance:
                u = knot
                break
        return (left[0] + u * dx, left[1] + u * dy, z)
    return point


def _cut_source(mesh, material, quads, caps, tolerance):
    points = [p for quad in quads for p in quad]
    x0, y0, x1, y1 = bounds(points)
    extent = (x0 - 0.001, y0 - 0.001, x1 + 0.001, y1 + 0.001)
    result = copy(mesh)
    result.v = list(mesh.v)
    result.f, result.m, result.face_uvs = [], [], {}
    removed = 0.0
    for i, (face, mat) in enumerate(zip(mesh.f, mesh.m)):
        pts = [mesh.v[j] for j in face]
        active = mat == material and overlaps(bounds(pts), extent)
        if not active:
            if i in mesh.face_uvs:
                result.face_uvs[len(result.f)] = mesh.face_uvs[i]
            result.f.append(face)
            result.m.append(mat)
            continue
        if i in mesh.face_uvs:
            raise ValueError('North smooth-road source UV projection has changed')
        fragments = [[_snap_cap_vertex(p, caps, tolerance) for p in pts]]
        for quad in quads:
            following = []
            for fragment in fragments:
                inside, outside = split_convex(fragment, quad)
                area = _area(inside) if len(inside) >= 3 else 0.0
                if area <= 1e-8:
                    following.append(fragment)
                    continue
                removed += area
                following.extend(p for p in outside if len(p) >= 3 and _area(p) > 1e-8)
            fragments = following
        for fragment in fragments:
            for j in range(1, len(fragment) - 1):
                triangle = [fragment[0], fragment[j], fragment[j + 1]]
                if _area(triangle) > 1e-8:
                    result.face(triangle, mat)
    return result, removed


def apply(base, colors):
    road = base['roads']
    if getattr(road, 'north_perimeter_bend_smoothed', False):
        return
    config = json.loads(Path(__file__).with_name('smooth_roads_north.json').read_text())
    quads = source_quads(config)
    sampling = {
        'rayHits': 0,
        'nearestFallbacks': 0,
        'maximumNearestDistanceMeters': 0.0,
        'maximumAllowedDistanceMeters': config['maximumSourceSampleDistance'],
    }
    height = _height_sampler(
        road,
        colors['road'],
        quads,
        sampling,
        config['maximumSourceSampleDistance'],
    )
    half = config['halfWidth']
    original = _sections(config['axis'], half)
    caps = (original[0], original[-1])
    # Cover sub-cell rounding of both longitudinal edges on the source GLB.
    # Widen along the cap lines so the two transverse joins stay fixed.
    tolerance = config['sourceSnapTolerance']
    cut_quads = _section_quads(_sections(config['axis'], half + tolerance))
    result, removed = _cut_source(road, colors['road'], cut_quads, caps, tolerance)
    expected = config['sourceAreaSquareMeters']
    deficit = expected - removed
    if deficit > config['sourceEdgeDeficitTolerance'] or deficit < -0.03:
        raise ValueError(
            f'North smooth-road source area changed: {removed:.6f} != {expected:.6f}'
        )
    profiles = [
        _cap_profile(result, colors['road'], left, right, height)
        for left, right in caps
    ]
    sampled_axis = smooth_axis(config)
    # A mitred cap is sheared along the approach tangent. Removing that
    # shear in one 15 cm step makes the first inside station cross the cap.
    cap_shears = []
    for (center, tangent), (left, _) in zip((sampled_axis[0], sampled_axis[-1]), caps):
        shear = sum((left[k] - center[k]) * tangent[k] for k in range(2))
        cap_shears.append((center, shear / math.hypot(*tangent)))

    stations = []
    last = len(sampled_axis) - 1
    for i, (point, tangent) in enumerate(sampled_axis):
        normal, _ = _normal((0, 0), tangent)
        shear = sum(
            delta * max(0.0, 1 - math.dist(point, cap) / half)
            for cap, delta in cap_shears
        )
        dx = half * normal[0] + shear * normal[1]
        dy = half * normal[1] - shear * normal[0]
        left = (point[0] + dx, point[1] + dy)
        right = (point[0] - dx, point[1] - dy)
        cap_values = None
        if i == 0:
            left, right = original[0]
            parameters = [value for value, z in profiles[0]]
            cap_values = [z for value, z in profiles[0]]
        elif i == last:
            left, right = original[-1]
            parameters = [value for value, z in profiles[1]]
            cap_values = [z for value, z in profiles[1]]
        elif i == 1:
            parameters = [value for value, z in profiles[0]]
        elif i == last - 1:
            parameters = [value for value, z in profiles[1]]
        else:
            parameters = [0.0, 0.5, 1.0]
        cross_section = []
        for j, parameter in enumerate(parameters):
            if parameter <= 0.5:
                factor = parameter * 2
                a, b = left, point
            else:
                factor = parameter * 2 - 1
                a, b = point, right
            p = (
                a[0] + factor * (b[0] - a[0]),
                a[1] + factor * (b[1] - a[1]),
            )
            z = cap_values[j] if cap_values is not None else height(*p)
            cross_section.append((*p, z))
        stations.append((cross_section, parameters))
    result.north_perimeter_bend_face_start = len(result.f)
    result.north_perimeter_bend_cap_profiles = profiles
    result.north_perimeter_bend_sampling = sampling
    for (a, pa), (b, pb) in zip(stations, stations[1:]):
        parameters = sorted(set(pa + pb))
        for u, v in zip(parameters, parameters[1:]):
            result.face(
                [
                    _section_point(a, pa, u),
                    _section_point(a, pa, v),
                    _section_point(b, pb, v),
                    _section_point(b, pb, u),
                ],
                colors['road'],
            )
    result.north_perimeter_bend_smoothed = True
    base['roads'] = result
