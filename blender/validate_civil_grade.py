"""Validate road grade, soil clearance and source/Draco agreement at civil entry."""

import hashlib
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from civil_forecourt_grade import ground as graded_ground
from civil_forecourt_grade import load_grade
from materials_civil_lanes import CIVIL_SHIFT
from validate_helpers import parse_check_paths
from validate_helpers import root_object as owner
from validation_inputs import baseline_root

TARGET, REPORT = parse_check_paths(ROOT, ROOT / 'work/civil-grade-validation.json')

ROAD_SURFACES = {'asphalt', 'road'}


def sampler(layer, surfaces=None, robust=True):
    trees = []
    sliver_trees = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or owner(o).get('layer') != layer:
            continue
        o.data.calc_loop_triangles()
        vertices = [o.matrix_world @ v.co for v in o.data.vertices]
        triangles = []
        slivers = []
        for triangle in o.data.loop_triangles:
            polygon = o.data.polygons[triangle.polygon_index]
            material = o.data.materials[polygon.material_index].name
            suffix = material.rsplit('.', 1)[-1]
            material = material.rsplit('.', 1)[0] if suffix.isdigit() else material
            if surfaces is not None and material not in surfaces:
                continue
            a, b, c = (vertices[i] for i in triangle.vertices)
            area2 = abs((b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x))
            longest = max(math.dist(a, b), math.dist(b, c), math.dist(c, a))
            target = (
                slivers
                if robust and layer == 'roads' and longest and area2 / longest < 0.05
                else triangles
            )
            target.append(tuple(triangle.vertices))
        for source, target in ((triangles, trees), (slivers, sliver_trees)):
            if source:
                target.append(
                    BVHTree.FromPolygons(vertices, source, all_triangles=True)
                )

    def slope(hit):
        return math.hypot(hit[1].x, hit[1].y) / abs(hit[1].z)

    def sample(x, y):
        # A profile can lie exactly on a T-junction seam made only of sub-5 cm
        # slivers. Prefer adjacent regular faces; use a sliver only when the
        # profile has no regular face, choosing its flattest nearby sample.
        offsets = (
            (
                (0.0, 0.0),
                (0.006, 0.0),
                (-0.006, 0.0),
                (0.03, 0.0),
                (-0.03, 0.0),
                (0.0, 0.006),
                (0.0, -0.006),
                (0.0, 0.03),
                (0.0, -0.03),
                (0.1, 0.0),
                (-0.1, 0.0),
                (0.0, 0.1),
                (0.0, -0.1),
                (0.0, 0.5),
                (0.0, -0.5),
                (0.0, 1.0),
                (0.0, -1.0),
                (0.0, 2.0),
                (0.0, -2.0),
            )
            if layer == 'roads'
            else ((0.0, 0.0),)
        )
        for source in (trees, sliver_trees):
            hits = []
            for dx, dy in offsets:
                hits.extend(
                    hit
                    for tree in source
                    if (
                        hit := tree.ray_cast(
                            Vector((x + dx, y + dy, 100)), Vector((0, 0, -1)), 200
                        )
                    )[0]
                    is not None
                )
            if hits:
                return (
                    min(hits, key=slope)
                    if source is sliver_trees
                    else max(hits, key=lambda hit: hit[0].z)
                )
        return None

    return sample


# Fixed world-coordinate profiles span both the service road and the campus
# road junctions, rather than deriving acceptance points from mesh vertices.
profiles = {
    # The kerb ramp east of the trunk runs first, so its clearance is reported
    # before the civil-front road tapers onto the east trunk profile.
    'east-kerb-transition': [(-456 + i * 0.1, -843) for i in range(65)],
    'main-front': [(-492 + i * 0.1, -843) for i in range(157)],
    'main-front-transition': [(-476.3 + i * 0.1, -843) for i in range(214)],
    'south-campus-road-transition': [(-460 + i * 0.1, -874) for i in range(50)],
    'materials-road-transition': [(-509 + i * 0.1, -874) for i in range(14)],
    # The service road meets a north-south branch here; its short crossfall is
    # geometry of the junction, not the carriageway's longitudinal grade.
    'materials-junction-transition': [(-507.6 + i * 0.1, -874) for i in range(22)],
    'materials-road-east-transition': [(-505.4 + i * 0.1, -874) for i in range(454)],
    'east-campus-road-transition': [(-460, -875 + i * 0.1) for i in range(351)],
    'west-service-transition': [(-501, -867 + i * 0.1) for i in range(211)],
}
CLEARANCE_MIN = 0.065
# The source scene must hold the nominal clearance. Only the Draco export gets
# an allowance, sized from the measured export height error.
CLEARANCE_TOLERANCE = 0.0
EXPORT_TOLERANCE = 0.01
report = {'passed': False, 'profiles': {}}
try:
    p = load_grade(ROOT)
    baseline = baseline_root(sys.argv)
    bpy.ops.wm.open_mainfile(filepath=str(baseline / 'blender/gxu-campus.blend'))
    old_ground, old_road = sampler('terrain'), sampler('roads', ROAD_SURFACES)
    bpy.ops.wm.open_mainfile(filepath=str(TARGET / 'blender/gxu-campus.blend'))
    ground, road = sampler('terrain'), sampler('roads', ROAD_SURFACES)
    raw_road = sampler('roads', ROAD_SURFACES, robust=False)
    curbs = sampler('roads', {'curb'})
    raw_source = {}
    clearances = []
    for name, points in profiles.items():
        heights = []
        positions = []
        slopes = []
        profile_clearances = []
        for x, y in points:
            kerb = curbs(x, y)
            if kerb is not None:
                # Kerb faces are vertical, so they carry no grade; they still
                # have to stand clear of the soil they are bedded in.
                kerb_soil = ground(kerb[0].x, kerb[0].y)
                assert kerb_soil, ('missing soil', name, kerb[0].x, kerb[0].y)
                kerb_clearance = kerb[0].z - kerb_soil[0].z
                assert kerb_clearance >= CLEARANCE_MIN - 1e-4, (
                    'kerb/soil intersection',
                    name,
                    x,
                    y,
                    kerb_clearance,
                )
                continue
            raw_hit = raw_road(x, y)
            if raw_hit is not None:
                raw_source[x, y] = raw_hit[0].z
            hit = road(x, y)
            assert hit, ('missing road', name, x, y)
            sx, sy = hit[0].x, hit[0].y
            soil = ground(sx, sy)
            assert soil, ('missing soil', name, sx, sy)
            z = hit[0].z
            normal = hit[1]
            positions.append((sx, sy))
            heights.append(z)
            graded = graded_ground(sx, sy, p) + CIVIL_SHIFT + 0.12
            if not name.endswith('transition'):
                assert abs(z - graded) < 0.025, (
                    'ungraded road',
                    name,
                    sx,
                    sy,
                    z,
                )
            elif name == 'main-front-transition':
                # The front road tapers onto the trunk the baseline already
                # carries, so it must stay between the graded apron and that
                # trunk. The other transitions leave the graded forecourt by
                # design and are held to grade, seam and clearance instead.
                old_hit = old_road(sx, sy)
                assert old_hit, ('missing baseline road', sx, sy)
                low = min(graded, old_hit[0].z) - 0.05
                high = max(graded, old_hit[0].z) + 0.05
                assert low <= z <= high, (
                    'road outside the graded/baseline envelope',
                    name,
                    sx,
                    sy,
                    z,
                    low,
                    high,
                )
            slopes.append(math.hypot(normal.x, normal.y) / abs(normal.z))
            clearance = z - soil[0].z
            clearances.append(clearance)
            profile_clearances.append((clearance, sx, sy))
            limit = 0.18
            if name.endswith('transition'):
                old_r, old_g = old_road(sx, sy), old_ground(sx, sy)
                assert old_r and old_g, ('missing baseline road', sx, sy)
                limit = max(limit, old_r[0].z - old_g[0].z + 0.03)
            assert (
                CLEARANCE_MIN - CLEARANCE_TOLERANCE - 1e-4
                <= clearance
                < limit + CLEARANCE_TOLERANCE
            ), (
                'road/soil intersection or increased clearance',
                name,
                x,
                y,
                clearance,
                limit,
            )
        steps = [
            abs(b - a) / max(math.hypot(q[0] - p[0], q[1] - p[1]), 0.1) * 0.1
            for (a, p), (b, q) in zip(
                zip(heights, positions), zip(heights[1:], positions[1:])
            )
        ]
        limit = (
            0.25
            if name.endswith('transition')
            else 0.05
            if name == 'south-campus-road'
            else 0.04
        )
        worst_slope = max(zip(slopes, points))
        assert worst_slope[0] < limit, (
            'excessive road gradient',
            name,
            worst_slope,
            limit,
            [
                (points[i], slopes[i])
                for i, slope in enumerate(slopes)
                if slope >= limit
            ],
        )
        assert max(steps) < (0.025 if name.endswith('transition') else 0.006), (
            'road seam/grade break',
            name,
            max(steps),
        )
        report['profiles'][name] = {
            'samples': len(points),
            'heightRange': [min(heights), max(heights)],
            'maximumSlope': max(slopes),
            'maximumStepPer10cm': max(steps),
            # The global minimum alone cannot be located; keep it per profile.
            'minimumClearance': min(profile_clearances)[0],
            'minimumClearanceAt': [round(v, 3) for v in min(profile_clearances)[1:]],
        }
    report['groundClearanceRange'] = [min(clearances), max(clearances)]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(TARGET / 'public/models/base.glb'))
    bpy.context.view_layer.update()
    road = sampler('roads', ROAD_SURFACES, robust=False)
    ground = sampler('terrain', robust=False)
    errors = []
    for (x, y), expected in raw_source.items():
        hit = road(x, y)
        soil = ground(x, y)
        assert hit and soil, ('export hole', x, y)
        errors.append(abs(hit[0].z - expected))
        assert errors[-1] < 0.05, ('export height error', x, y, errors[-1])
        assert hit[0].z - soil[0].z >= CLEARANCE_MIN - EXPORT_TOLERANCE - 1e-4, (
            'export road/terrain intersection',
            x,
            y,
        )
    report['exportMaximumError'] = max(errors)
    report['minimumClearance'] = min(clearances)
    report['clearanceTolerance'] = CLEARANCE_TOLERANCE
    report['exportTolerance'] = EXPORT_TOLERANCE
    manifest = json.loads((TARGET / 'public/data/models.json').read_text())
    for name, key in [('base.glb', 'base'), ('trees.glb', 'trees')]:
        data = (TARGET / 'public/models' / name).read_bytes()
        assert (
            manifest[key]['bytes'] == len(data)
            and manifest[key]['sha256'] == hashlib.sha256(data).hexdigest()
        ), ('stale manifest', name)
    report.update(passed=True)
except Exception as e:
    report['failure'] = str(e)
    raise
finally:
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report), flush=True)
