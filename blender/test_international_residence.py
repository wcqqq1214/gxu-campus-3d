"""Run in Blender: the west facade's raised finish must follow the college block."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))

from international_residence import BY1, SX0, international_residence


def _boxes(mesh, part_name):
    name, start, end = next(p for p in mesh.parts if p[0] == part_name)
    assert name == part_name
    assert (end - start) % 24 == 0
    for i in range(start, end, 24):
        vertices = mesh.v[i : i + 24]
        yield tuple(
            (min(v[axis] for v in vertices), max(v[axis] for v in vertices))
            for axis in range(3)
        )


class ResidenceWestFacadeSupport(unittest.TestCase):
    def test_raised_glazing_and_fins_stop_at_college_north_wall(self):
        building = next(
            b
            for b in json.loads((ROOT / 'public/data/buildings.json').read_text())
            if b.get('landmark') == 'international-residence'
        )
        building = {
            'architecture': {
                **building['architecture'],
                'origin': (0, 0),
                'angle': 0,
            }
        }
        materials = {
            key: i
            for i, key in enumerate(
                [
                    'residencePodium',
                    'white',
                    'residenceGlass',
                    'libraryMullion',
                    'paleRoof',
                    'metal',
                    'stone',
                    'bark',
                    'leaf2',
                ]
            )
        }
        for detail in (False, True):
            with self.subTest(detail=detail):
                mesh = international_residence(None, building, 0, materials, detail)
                upper_glass = [
                    box
                    for box in _boxes(mesh, '04_玻璃与转角窗带')
                    if SX0 - 0.5 < (box[0][0] + box[0][1]) / 2 < SX0 + 0.2
                    and box[1][1] - box[1][0] > 1.0
                    and box[2][0] > 13.2
                ]
                self.assertTrue(upper_glass)
                self.assertLess(max(box[1][1] for box in upper_glass), BY1)
                self.assertLess(min(box[1][0] for box in upper_glass), -24.0)

                west_fins = [
                    box
                    for box in _boxes(mesh, '05_裙楼竖向遮阳板')
                    if box[0][1] < SX0 and box[2][1] - box[2][0] > 5.0
                ]
                raised = [box for box in west_fins if box[2][1] - box[2][0] > 13.0]
                self.assertTrue(raised)
                self.assertLess(max(box[1][1] for box in raised), BY1)
                unsupported = [box for box in west_fins if box[1][0] > BY1]
                self.assertTrue(unsupported)
                self.assertLessEqual(
                    max(box[2][1] - box[2][0] for box in unsupported), 9.200001
                )


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(ResidenceWestFacadeSupport)
    )
    if not result.wasSuccessful():
        raise SystemExit(1)
