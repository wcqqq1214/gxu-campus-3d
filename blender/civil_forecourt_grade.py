"""Photo-guided civil entrance grading, before roads and entry aprons sample soil.

The DEM is too coarse to describe this forecourt. Split the existing footprint
at a shared XY grid and apply the same bounded grade to soil and road finishes.
Do not add a second road overlay. Explicit context pads correct neighboring
coarse-DEM floor datums along with the ground; entrance/stair shapes are retained.
East of the trunk carriageway the same coarse DEM raised a level terrace about
2.4 m: `eastGrade` ties that side to the surveyed kerb line of the trunk road
and blends it back into the DEM outside the photographed block.
"""

import json
import math

from geometry import Mesh
from shore_geometry import bounds, conform_edges, overlaps, triangles_into
from site_geometry import mesh_triangles, split_convex


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def load_grade(root):
    p = json.loads((root / 'data/civil-forecourt-grade.json').read_text())
    a, b, c, d = p['extent']
    x, y, z, w = p['core']
    values = (
        *p['extent'],
        *p['core'],
        *p['origin'],
        *p['gradient'],
        p['groundHeight'],
        p['roadClearance'],
        p['meshStep'],
    )
    if not all(math.isfinite(v) for v in values) or not (
        a < x < z < c and b < y < w < d
    ):
        raise ValueError('Invalid civil forecourt grading domain')
    if not 0 < p['meshStep'] <= 10 or not 0 < p['roadClearance'] <= 0.2:
        raise ValueError('Invalid civil forecourt grading resolution/clearance')
    if 'detailBounds' in p:
        a0, b0, c0, d0 = p['detailBounds']
        if (
            not all(math.isfinite(v) for v in (*p['detailBounds'], p['detailStep']))
            or not (a <= a0 < c0 <= c and b <= b0 < d0 <= d)
            or not 0 < p['detailStep'] <= min(4, p['meshStep'])
        ):
            raise ValueError('Invalid detailed entrance grid')
    for region in p.get('preserve', []):
        x0, y0, x1, y1 = region['bounds']
        if (
            not all(math.isfinite(v) for v in (*region['bounds'], region['feather']))
            or x0 >= x1
            or y0 >= y1
            or region['feather'] <= 0
        ):
            raise ValueError('Invalid preserved ground boundary')
    area = p.get('gradeBounds', p['extent'])
    g = p.get('eastGrade')
    if (
        not all(math.isfinite(v) for v in area)
        or not (area[0] <= a and c <= area[2] and area[1] <= b and d <= area[3])
    ):
        raise ValueError('Invalid grading area')
    if g:
        a0, b0, c0, d0 = g['bounds']
        fx, fy0, fy1 = g['flat']
        knots = g['profile']
        if (
            not all(math.isfinite(v) for v in (*g['bounds'], *g['flat'], g['soil']))
            or not (a < a0 < fx < c0 <= area[2] and b <= b0 < fy0 < fy1 < d0 <= d)
            or len(knots) < 2
            or any(not math.isfinite(v) for knot in knots for v in knot)
            or any(q[0] <= r[0] for r, q in zip(knots, knots[1:]))
            or knots[0][0] > fy0
            or knots[-1][0] < fy1
        ):
            raise ValueError('Invalid east terrace grade')
    for pad in p.get('contextPads', []):
        x0, y0, x1, y1 = pad['bounds']
        if (
            not all(
                math.isfinite(v) for v in (*pad['bounds'], pad['datum'], pad['feather'])
            )
            or x0 >= x1
            or y0 >= y1
            or pad['feather'] <= 0
        ):
            raise ValueError('Invalid context floor pad')
        if not (
            (x <= x0 < x1 <= z and y <= y0 < y1 <= w)
            or (
                g
                and a0 <= x0 < x1 <= c0
                and b0 <= y0 < y1 <= d0
                and x1 + pad['feather'] <= area[2]
            )
        ):
            raise ValueError('Context floor pad must lie inside the core or terrace')
    for pad in p.get('edgePads', []):
        x0, y0, x1, y1 = pad['bounds']
        if (
            not all(
                math.isfinite(v) for v in (*pad['bounds'], pad['datum'], pad['feather'])
            )
            or x0 >= x1
            or y0 >= y1
            or pad['feather'] <= 0
        ):
            raise ValueError('Invalid existing edge floor pad')
    if tie := p.get('northTie'):
        if (
            not all(math.isfinite(tie[k]) for k in ('start', 'end', 'height'))
            or not b < tie['start'] < w < tie['end'] <= d
        ):
            raise ValueError('Invalid north road tie')
    return p


def weight(x, y, p):
    a, b, c, d = p['extent']
    lo, front, hi, back = p['core']

    value = (
        smooth((x - a) / (lo - a))
        * smooth((c - x) / (c - hi))
        * smooth((y - b) / (front - b))
        * smooth((d - y) / (d - back))
    )
    for region in p.get('preserve', []):
        x0, y0, x1, y1 = region['bounds']
        distance = math.hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1))
        value *= smooth(distance / region['feather'])
    return value


def _plane(x, y, p):
    return p['groundHeight'] + sum(
        (q - o) * g for q, o, g in zip((x, y), p['origin'], p['gradient'])
    )


def _tied(z, y, p):
    if tie := p.get('northTie'):
        t = max(0.0, min(1.0, (y - tie['start']) / (tie['end'] - tie['start'])))
        t = t * t * (3 - 2 * t)
        z = z * (1 - t) + tie['height'] * t
    return z


def _padded(z, x, y, pads):
    for pad in pads:
        a, b, c, d = pad['bounds']
        t = min(
            1.0, math.hypot(max(a - x, 0, x - c), max(b - y, 0, y - d)) / pad['feather']
        )
        t = t * t * (3 - 2 * t)
        z = z * t + (pad['datum'] - 0.02) * (1 - t)
    return z


def preserve_context_pads(mesh, p):
    """Reapply building floor pads after a later local terrain regrading pass."""
    pads = p.get('contextPads', [])
    mesh.v = [(x, y, _padded(z, x, y, pads)) for x, y, z in mesh.v]
    return mesh


def height(x, y, p):
    return _padded(_tied(_plane(x, y, p), y, p), x, y, p.get('edgePads', []))


def trunk_height(y, g):
    """Trunk carriageway height along the kerb line, from its survey knots."""
    knots = g['profile']
    for (a, u), (b, v) in zip(knots, knots[1:]):
        if a <= y <= b:
            return u + (v - u) * (y - a) / (b - a)
    return knots[0][1] if y < knots[0][0] else knots[-1][1]


def east_weight(x, y, p):
    """Blend weight of the terrace east of the trunk carriageway."""
    g = p['eastGrade']
    a, b, c, d = g['bounds']
    if x <= a:
        return 0.0
    fx, fy0, fy1 = g['flat']
    return (
        (1.0 if x <= fx else 1 - smooth((x - fx) / (c - fx)))
        * smooth((y - b) / (fy0 - b))
        * smooth((d - y) / (d - fy1))
    )


def ground(x, y, p):
    """Graded soil: the fitted plane, the east terrace and the floor pads.

    Street views show the carriageway, sidewalk, lawn and the Shaw / red-house
    floors on one level east of the trunk; the coarse DEM raised that side by
    about 2.4 m. The terrace follows the kerb line of the surveyed trunk road.
    """
    z = height(x, y, p)
    if g := p.get('eastGrade'):
        e = east_weight(x, y, p)
        if e:
            z = z * (1 - e) + (trunk_height(y, g) + g['soil']) * e
    return _padded(z, x, y, p.get('contextPads', []))


def building_datum(building, default, p):
    return next(
        (
            pad['datum']
            for pad in p.get('contextPads', [])
            if pad['buildingId'] == building['id']
        ),
        default,
    )


def grade_mesh(mesh, p, clearance=0, original_ground=None, *, target_height=None):
    area = p.get('gradeBounds', p['extent'])
    step = p['meshStep']
    result = Mesh()
    local = Mesh()
    result.ground_uv_bounds = list(mesh.ground_uv_bounds)
    result.xy_uv_materials = set(mesh.xy_uv_materials)
    selected = {
        i
        for i, f in enumerate(mesh.f)
        if overlaps(bounds([mesh.v[k] for k in f]), area)
    }
    for i, f in enumerate(mesh.f):
        if i not in selected:
            result.face([mesh.v[k] for k in f], mesh.m[i], mesh.face_uvs.get(i))
    # Include both fade endpoints and core boundaries; coarse source triangles
    # cannot bridge over the plateau or omit a transition altogether.
    xs = sorted(
        {area[0], area[2], p['core'][0], p['core'][2]}
        | {
            i * step
            for i in range(math.ceil(area[0] / step), math.ceil(area[2] / step))
        }
    )
    ys = sorted(
        {area[1], area[3], p['core'][1], p['core'][3]}
        | {
            i * step
            for i in range(math.ceil(area[1] / step), math.ceil(area[3] / step))
        }
    )
    if 'detailBounds' in p:
        a, b, c, d = p['detailBounds']
        fine = p['detailStep']
        xs = sorted(
            set(xs)
            | {a, c}
            | {i * fine for i in range(math.ceil(a / fine), math.ceil(c / fine))}
        )
        ys = sorted(
            set(ys)
            | {b, d}
            | {i * fine for i in range(math.ceil(b / fine), math.ceil(d / fine))}
        )
    xs = sorted(
        set(xs)
        | {
            v
            for r in p.get('preserve', [])
            for v in (r['bounds'][0], r['bounds'][2])
            if area[0] < v < area[2]
        }
    )
    ys = sorted(
        set(ys)
        | {
            v
            for r in p.get('preserve', [])
            for v in (r['bounds'][1], r['bounds'][3])
            if area[1] < v < area[3]
        }
    )
    ring = [
        (area[0], area[1]),
        (area[2], area[1]),
        (area[2], area[3]),
        (area[0], area[3]),
    ]

    def transform(q):
        x, y, z = q
        t = weight(x, y, p)
        if original_ground is not None and t > 0:
            ground = original_ground(x, y)
            if ground is not None:
                # Coarse road/soil triangulations can leave an artificial air
                # gap in the fade. Ease out that excess as well as the DEM
                # height; t=0 retains the protected/outside road exactly.
                z -= max(0.0, z - ground - clearance) * t
        target = target_height(x, y) if target_height is not None else height(x, y, p)
        z = z * (1 - t) + (target + clearance) * t
        if g := p.get('eastGrade'):
            e = east_weight(x, y, p)
            if e:
                z = z * (1 - e) + (trunk_height(y, g) + g['soil'] + clearance) * e
            # Floor pads hold their datum wherever the terrace fades.
            z = _padded(z, x, y, p.get('contextPads', []))
        return x, y, z

    for ids, fi in mesh_triangles(mesh):
        if fi not in selected:
            continue
        original = [mesh.v[k] for k in ids]
        kept, outside = split_convex(original, ring)
        for part in outside:
            triangles_into(result, part, mesh.m[fi])
        if not kept:
            continue
        x0, y0, x1, y1 = bounds(kept)
        for a, b in zip(xs, xs[1:]):
            if b < x0 or a > x1:
                continue
            for c, d in zip(ys, ys[1:]):
                if d < y0 or c > y1:
                    continue
                piece, _ = split_convex(kept, [(a, c), (b, c), (b, d), (a, d)])
                pieces = [piece] if piece else []
                # Floor contacts split only the cells they touch. Extending
                # every pad edge across the whole district creates thousands
                # of irrelevant slivers and needlessly exhausts the base budget.
                for pad in p.get('edgePads', []) + p.get('contextPads', []):
                    left, bottom, right, top = pad['bounds']
                    parts = []
                    for part in pieces:
                        if not overlaps(bounds(part), pad['bounds']):
                            parts.append(part)
                            continue
                        inside, outside = split_convex(
                            part,
                            [
                                (left, bottom),
                                (right, bottom),
                                (right, top),
                                (left, top),
                            ],
                        )
                        parts.extend(outside)
                        if inside:
                            parts.append(inside)
                    pieces = parts
                for part in pieces:
                    triangles_into(local, part, mesh.m[fi])
    # Pad cuts and pre-existing T junctions must agree BEFORE applying the
    # nonlinear grade. Conforming after grading would interpolate the already
    # bent long edge and retain a height mismatch at its new shared vertex.
    local = conform_edges(local, area)
    for face, material in zip(local.f, local.m):
        result.face([transform(local.v[k]) for k in face], material)
    return result


def grade_forecourt(terrain, roads, p):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    soil = BVHTree.FromPolygons(
        terrain.v, [ids for ids, _ in mesh_triangles(terrain)], all_triangles=True
    )

    def original_ground(x, y):
        hit = soil.ray_cast(Vector((x, y, 100)), Vector((0, 0, -1)))[0]
        return hit.z if hit is not None else None

    return grade_mesh(terrain, p), grade_mesh(
        roads, p, p['roadClearance'], original_ground
    )
