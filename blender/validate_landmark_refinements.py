"""Compare refined landmarks with saved source and decoded near/base assets.

Requires the local source blend. Tolerances cover mesh welding and Draco
quantization, not real-world accuracy. Run separately from factory-only CI tests.
"""

import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from geometry import MATERIALS
from landmarks import landmark
from validate_helpers import load_gltf_objects, point_tree, root_name

TARGETS = ('huixue', 'laboratory', 'student-center', 'west-gate')


def distance(points, reference):
    assert points and reference, 'Missing landmark geometry'
    tree = point_tree(reference)
    return max(tree.find(point)[2] for point in points)


def compare(actual, expected, tolerance):
    error = max(distance(actual, expected), distance(expected, actual))
    assert error < tolerance, ('Landmark mesh mismatch', error, tolerance)
    return error


def main():
    records = {
        r['id']: r
        for r in json.loads((ROOT / 'public/data/landmarks.json').read_text())
    }
    buildings = {
        r['id']: r
        for r in json.loads((ROOT / 'public/data/buildings.json').read_text())
    }
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / 'blender/gxu-campus.blend'))
    MATERIALS[:] = list(bpy.data.materials)
    colors = {material.name: i for i, material in enumerate(MATERIALS)}
    expected = {}
    for key in TARGETS:
        record = records[key]
        for detail in (True, False):
            expected[key, detail] = landmark(
                record,
                buildings.get(record.get('osmId')),
                record['elevation'],
                colors,
                detail,
            ).v
    report = {'source': {}, 'base': {}, 'near': {}}
    for key in TARGETS:
        (obj,) = [o for o in bpy.context.scene.objects if o.get('landmark') == key]
        points = [obj.matrix_world @ v.co for v in obj.data.vertices]
        report['source'][key] = compare(points, expected[key, True], 0.001)
    assets = [('base.glb', False, 'base')]
    assets.extend((key + '.glb', True, 'near') for key in TARGETS)
    for filename, detail, level in assets:
        meshes = load_gltf_objects(
            ROOT / 'public/models' / filename, lambda o: o.type == 'MESH'
        )
        for key in TARGETS if level == 'base' else (filename[:-4],):
            points = [
                obj.matrix_world @ vertex.co
                for obj in meshes
                if root_name(obj) == 'landmark-' + key
                for vertex in obj.data.vertices
            ]
            report[level][key] = compare(
                points, expected[key, detail], 0.02 if detail else 0.05
            )
    output = ROOT / 'work/landmark-refinements.json'
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
