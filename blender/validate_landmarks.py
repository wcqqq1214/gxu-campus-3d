"""Geometric regression checks against the saved source, not just catalogue flags."""

import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from south_gate_access import WALK
from south_gate_axis import ASPHALT, WALKS
from south_gate_fork import (
    DECK,
    ISLAND_GROUP,
    PAINT,
    PHOTO_APRON,
)
from south_gate_junction import PAVEMENT, crossing_band_samples
from south_gate_paving import STONE, stone_uv
from south_gate_site import REPAIR_BOUNDS, SITE, ground

args = sys.argv[sys.argv.index('--') + 1 :] if '--' in sys.argv else []
source = Path(args[0]) if args else ROOT / 'blender/gxu-campus.blend'
bpy.ops.wm.open_mainfile(filepath=str(source))
catalog = json.loads((ROOT / 'public/data/landmarks.json').read_text())
objects = {o.get('landmark'): o for o in bpy.context.scene.objects if o.get('landmark')}
hui = objects['huixue']
l = next(l for l in catalog if l['id'] == 'huixue')
doors = [
    v.co
    for p in hui.data.polygons
    if hui.data.materials[p.material_index].name == 'wood'
    for v in [hui.data.vertices[i] for i in p.vertices]
]
assert doors, 'Missing Huixue entrance doors'
assert min(v.x for v in doors) > l['bounds'][2] - 10, 'Entrance is not on the east face'
assert abs(sum(v.y for v in doors) / len(doors) - l['center'][1]) < 1, (
    'Entrance moved away from east centreline'
)
gate = objects['south-gate']
g = next(l for l in catalog if l['id'] == 'south-gate')
x, y = g['center']
z = g['elevation']
bvh = BVHTree.FromPolygons(
    [v.co for v in gate.data.vertices], [p.vertices for p in gate.data.polygons]
)
scale = (g['bounds'][2] - g['bounds'][0]) / 66.65
architecture = {
    g.index
    for g in gate.vertex_groups
    if g.name.startswith(('门柱', '中央门', '西侧门', '东侧门'))
}
xs = [
    v.co.x for v in gate.data.vertices if any(g.group in architecture for g in v.groups)
]
assert abs(min(xs) - g['bounds'][0]) < 0.2 and abs(max(xs) - g['bounds'][2]) < 0.2, (
    'Gate no longer fits mapped width'
)


def hit(dx, height):
    return bvh.ray_cast(
        Vector((x + dx * scale, y - 6, z + height * scale)), Vector((0, 1, 0)), 12
    )[0]


for dx in [-23.5, 0, 23.5]:
    assert hit(dx, 5) is None, f'Portal {dx} is obstructed'
for dx in [-31, -16, 16, 31]:
    assert hit(dx, 5) is not None, f'Missing pier {dx}'
assert hit(0, 13) is not None, 'Missing main lintel'
assert hit(-23.5, 9) is not None and hit(23.5, 9) is not None, 'Missing side lintels'
assert len(gate.vertex_groups) >= 11, 'Editable architectural parts are missing'
red = [
    p
    for p in gate.data.polygons
    if gate.data.materials[p.material_index].name == 'gateRed'
]
assert len(red) > 100, 'Inscription is not geometric lettering'
# Equal front/rear pairs are user-confirmed, not inferred from perspective.
depth_scale = (g['bounds'][3] - g['bounds'][1]) / 5.3


def gate_point(dx, dy, height):
    return Vector(
        (
            (g['bounds'][0] + g['bounds'][2]) / 2 + dx * scale,
            (g['bounds'][1] + g['bounds'][3]) / 2 + dy * depth_scale,
            z + 0.45 + height * scale,
        )
    )


lantern_openings = 0
height_differences = []
pair_dimensions = []
for i, px in enumerate([-31, -16, 16, 31]):
    high = abs(px) == 16
    ph = 16.0 if high else 11.4
    tops = []
    dimensions = []
    for sy in [-1, 1]:
        size = 1.18 if high else 0.94
        height = ph + 0.20 + 1.40 * size
        for axis in ['x', 'y']:
            a = gate_point(
                px - size if axis == 'x' else px,
                sy * 1.20 - size * scale / depth_scale if axis == 'y' else sy * 1.20,
                height,
            )
            b = gate_point(
                px + size if axis == 'x' else px,
                sy * 1.20 + size * scale / depth_scale if axis == 'y' else sy * 1.20,
                height,
            )
            assert bvh.ray_cast(a, (b - a).normalized(), (b - a).length)[0] is None, (
                'Blocked lantern arch',
                px,
                sy,
                axis,
            )
            shoulder = (
                Vector((0, 0.25 * size * scale, 0))
                if axis == 'x'
                else Vector((0.25 * size * scale, 0, 0))
            )
            assert (
                bvh.ray_cast(a + shoulder, (b - a).normalized(), (b - a).length)[0]
                is not None
            ), ('Missing curved arch shoulder', px, sy, axis)
            lantern_openings += 2
        top = bvh.ray_cast(
            gate_point(px, sy * 1.20, ph + 4), Vector((0, 0, -1)), 4 * scale
        )[0]
        assert top is not None, ('Missing lantern roof', px, sy)
        tops.append(top.z)
        group = gate.vertex_groups[
            f'小亭-{i + 1:02}-' + ('前' if sy < 0 else '后')
        ].index
        vs = [
            v.co for v in gate.data.vertices if any(g.group == group for g in v.groups)
        ]
        assert vs, ('Missing pavilion geometry', px, sy)
        dimensions.append(
            [max(v[k] for v in vs) - min(v[k] for v in vs) for k in range(3)]
        )
    assert abs(tops[0] - tops[1]) < 0.001, ('Unequal paired roof elevations', px, tops)
    assert all(abs(a - b) < 0.001 for a, b in zip(*dimensions)), (
        'Unequal paired pavilion dimensions',
        px,
        dimensions,
    )
    pair_dimensions.append([[round(v, 4) for v in d] for d in dimensions])
    height_differences.append(round(tops[0] - tops[1], 3))
# The display is placed on paving in world metres, independently of gate scale.
site_group = next(
    group.index for group in gate.vertex_groups if group.name.startswith('门前盆栽')
)
site_vertices = [
    v.co
    for v in gate.data.vertices
    if any(item.group == site_group for item in v.groups)
]
assert site_vertices
assert (
    y - 39 < min(v.y for v in site_vertices) < max(v.y for v in site_vertices) < y - 27
)
assert (
    x - 4.4
    < min(v.x for v in site_vertices)
    < max(v.x for v in site_vertices)
    < x + 4.1
)


def surface_index(names, *, only=None):
    surfaces = []
    for name in names:
        obj = gate if name == gate.name else bpy.data.objects[name]
        coords = [obj.matrix_world @ v.co for v in obj.data.vertices]
        boxed = [x - 67 < v.x < x + 56 and y - 127 < v.y < y + 8 for v in coords]
        faces = [
            p
            for p in obj.data.polygons
            if (only is None or obj.data.materials[p.material_index].name in only)
            and (obj.name == 'roads' or any(boxed[i] for i in p.vertices))
        ]
        surfaces.append(
            (obj, BVHTree.FromPolygons(coords, [p.vertices for p in faces]), faces)
        )
    return surfaces


def highest(surfaces, px, py, top=15):
    hits = []
    for obj, tree, faces in surfaces:
        p, _, i, _ = tree.ray_cast((px, py, top), (0, 0, -1), top + 20)
        if p is not None:
            hits.append(
                (p.z, obj.data.materials[faces[i].material_index].name, obj.name)
            )
    return max(hits, default=None)


fork_deck = surface_index((DECK,), only={'asphalt'})
driving = surface_index(('roads', ASPHALT), only={'asphalt'}) + fork_deck
lanes = [(-6, -16), (3, -16), (-9.7, -34), (8.1, -34), (-4, 0), (4, 0)]
for dx, dy in lanes:
    p = highest(driving, x + dx, y + dy)
    assert p and p[1] == 'asphalt', ('Lane interrupted', dx, dy)
    obstacle = bvh.ray_cast((x + dx, y + dy, p[0] + 2), (0, 0, -1), 1.8)[0]
    assert obstacle is None, ('Pot or railing obstructs lane', dx, dy)
apron_hits = []
for dx, dy in PHOTO_APRON:
    p, _, index, _ = bvh.ray_cast((x + dx, y + dy, 10), (0, 0, -1), 20)
    assert p is not None and gate.data.materials[
        gate.data.polygons[index].material_index
    ].name.startswith('gatePaving'), ('Photo apron blocked', dx, dy)
    assert gate.data.materials[gate.data.polygons[index].material_index].name == STONE
    apron_hits.append([dx, dy, round(p.z, 4), STONE])

# The photographed walk and island share the normal build's UV and packed image.
max_uv_error = 0.0
for obj in (gate, bpy.data.objects[WALK], bpy.data.objects[WALKS]):
    stone_faces = [
        p
        for p in obj.data.polygons
        if obj.data.materials[p.material_index].name == STONE
    ]
    assert stone_faces, ('Stone finish missing', obj.name)
    stone = obj.data.materials[stone_faces[0].material_index]
    textures = [
        n.image for n in stone.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image
    ]
    assert len(textures) == 1 and textures[0].packed_file, (
        'Stone texture missing',
        obj.name,
    )
    for p in stone_faces:
        for loop, i in zip(p.loop_indices, p.vertices):
            co = obj.matrix_world @ obj.data.vertices[i].co
            expected = stone_uv(co.x, co.y)
            uv = obj.data.uv_layers.active.data[loop].uv
            max_uv_error = max(
                max_uv_error, *(abs(a - b) for a, b in zip(uv, expected))
            )
assert max_uv_error < 0.00018, ('Stone UV scale or phase changed', max_uv_error)

# The new editable island group includes the kerb, excluding the side aprons.
island_group = gate.vertex_groups[ISLAND_GROUP].index
island_indices = {
    v.index
    for v in gate.data.vertices
    if any(item.group == island_group for item in v.groups)
}
island_faces = [
    tuple(p.vertices)
    for p in gate.data.polygons
    if all(i in island_indices for i in p.vertices)
]
island_bvh = BVHTree.FromPolygons([v.co for v in gate.data.vertices], island_faces)
for dx, dy, expected in [
    (0.5, -42.5, True),
    (-3.5, -39.5, True),
    (4.7, -39.5, False),
    (0.5, -44, False),
    (0, -15, False),
]:
    p = island_bvh.ray_cast((x + dx, y + dy, 10), (0, 0, -1), 20)[0]
    assert (p is not None) == expected, ('Wrong rounded island footprint', dx, dy)
# Read the saved mesh: all three lamps sit below the ceiling and above traffic.
lamp_bottoms = []
for dx in [-9.2, 0, 9.2]:
    origin = gate_point(dx, 0, 5)
    p = bvh.ray_cast(origin, Vector((0, 0, 1)), 10 * scale)[0]
    assert p is not None and z + 0.45 + 9.7 * scale < p.z < z + 0.45 + 10.6 * scale, (
        'Missing or low drum lamp',
        dx,
        p,
    )
    lamp_bottoms.append(round(p.z, 4))
pot_bottoms = {}
for p in gate.data.polygons:
    if gate.data.materials[p.material_index].name != 'gatePot':
        continue
    vs = [gate.data.vertices[i].co for i in p.vertices]
    if max(v.z for v in vs) - min(v.z for v in vs) > 1e-6:
        continue
    c = sum(vs, Vector()) / len(vs)
    key = (round(c.x, 2), round(c.y, 2))
    if key not in pot_bottoms or c.z < pot_bottoms[key].z:
        pot_bottoms[key] = c
pot_gaps = []
assert pot_bottoms, 'Missing level pot bases'
for c in pot_bottoms.values():
    p = island_bvh.ray_cast(c + Vector((0, 0, 1)), Vector((0, 0, -1)), 2)[0]
    assert p is not None, ('Pot outside the paved island', tuple(c))
    gap = c.z - p.z
    pot_gaps.append(gap)
    assert -0.035 < gap < 0.035, ('Pot floats or sinks into paving', tuple(c), gap)
# The broad intersection must still carry through traffic.
for dx, dy in [(-1, -65), (-12, -70), (-25, -65), (18, -67), (29, -70)]:
    assert highest(driving, x + dx, y + dy), ('False island in junction', dx, dy)

max_seam = 0.0
for north in (REPAIR_BOUNDS[3], -23.0):
    for xx in (-6, -3, 0, 3):
        heights = [highest(driving, x + xx, y + north + dy) for dy in [-0.005, 0.005]]
        assert all(heights), ('Road seam has a hole', xx, north)
        max_seam = max(max_seam, abs(heights[0][0] - heights[1][0]))
assert max_seam < 0.035, ('Road seam step', max_seam)

finished = surface_index(
    ('roads', WALK, ASPHALT, DECK, PAINT, PAVEMENT, gate.name, 'terrain', 'green')
)
crossing = crossing_band_samples(
    lambda dx, dy: highest(fork_deck, x + dx, y + dy) is not None
)
crossing_hits = []
for index, (samples, _) in enumerate(crossing, 1):
    for dx, dy in samples:
        px, py = x + dx, y + dy
        p = highest(finished, px, py)
        assert p and p[1:] == ('roadWhite', PAINT), (
            'Missing or covered crossing stripe',
            index,
            dx,
            dy,
            p,
        )
        bed = highest(finished, px, py, p[0] - 0.005)
        assert bed and bed[1] == 'asphalt' and p[0] - bed[0] < 0.05, (
            'Crossing stripe lacks asphalt support',
            index,
            dx,
            dy,
            bed,
        )
        if 2 < index < len(crossing) - 1:
            gap = highest(finished, px + 0.40, py - 0.16)
            assert gap and gap[1] == 'asphalt', (
                'Crossing gap not asphalt',
                index,
                dx,
                dy,
                gap,
            )
        assert bvh.ray_cast((px, py, p[0] + 2), (0, 0, -1), 1.9)[0] is None, (
            'Crossing obstructed',
            index,
            dx,
            dy,
        )
    if samples:
        crossing_hits.append(samples[len(samples) // 2])
left = [py for px, py in crossing_hits if px < -14]
right = [py for px, py in crossing_hits if px > 6]
assert left and right and sum(left) / len(left) - sum(right) / len(right) > 8, (
    'Crossing lost its diagonal alignment'
)
# Previously installed barriers stood at y - 5.6 across these two approaches.
for side in [-1, 1]:
    for dx in [10.3 + i * 0.5 for i in range(18)]:
        px = x + side * dx
        py = y - 5.6
        assert (
            bvh.ray_cast(Vector((px, py, ground(px, py) + 2)), Vector((0, 0, -1)), 1.7)[
                0
            ]
            is None
        ), ('Side-gate barrier remains', side, dx)
report = {
    'huixueFront': 'east',
    'huixueDoorVertices': len(doors),
    'gateOpenPassages': 3,
    'gatePiers': 4,
    'gateEditableGroups': len(gate.vertex_groups),
    'gateVertices': len(gate.data.vertices),
    'gateFaces': len(gate.data.polygons),
    'gateInscriptionFaces': len(red),
    'gateLanternOpenings': lantern_openings,
    'frontRearLanternHeightDifferencesMeters': height_differences,
    'checks': 'passed',
}
report['pottedDisplayOnPavedIsland'] = True
report['pairedLanternDimensionsMeters'] = pair_dimensions
report['drumLampBottomElevationsMeters'] = lamp_bottoms
report['roundedIslandNose'] = True
report['crosswalkStripes'] = len(crossing_hits)
report['crosswalkPaintSamples'] = sum(len(samples) for samples, _ in crossing)
report['crosswalkFullyClippedBands'] = [
    index for index, (samples, _) in enumerate(crossing, 1) if not samples
]
report['crosswalkPartiallyClippedBands'] = [
    index for index, (samples, clipped) in enumerate(crossing, 1) if samples and clipped
]
report['siteImageryCapturedAt'] = SITE['capturedAt']
report['continuousStreetJunction'] = True
report['sideGateApproachesWithoutBarriers'] = True
report['potsOnPaving'] = len(pot_bottoms)
report['maximumPotGapMeters'] = round(max(abs(g) for g in pot_gaps), 4)
report['maximumRoadSeamMeters'] = round(max_seam, 4)
report['clearApproachLanes'] = 6
report['openPhotoApron'] = True
report['photoApronStoneHits'] = apron_hits
report['maximumStoneUVError'] = max_uv_error
target = (
    Path(args[1]) if len(args) > 1 else ROOT / 'work/model-checks/geometry-check.json'
)
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(report, ensure_ascii=False, indent=2))
print(json.dumps(report), flush=True)
