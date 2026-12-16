"""Keep the low south doors, stair access and tall rotunda in both exports."""

import json
import math
import sys
import unittest
from pathlib import Path

from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from college_facades import HALL, lecture_hall


class AgriculturalHallTests(unittest.TestCase):
    def test_approach_and_glass_drum(self):
        records = json.loads((ROOT / 'public/data/buildings.json').read_text())
        hall = next(b for b in records if b['id'] == HALL)
        x, y = hall['form']['entrances'][0]['center']
        colors = {
            name: i
            for i, name in enumerate(
                [
                    'stone',
                    'white',
                    'glass',
                    'metal',
                    'paleRoof',
                    'agriFoyerGlass',
                    'agriMullion',
                    'agriCharcoal',
                    'agriSoffit',
                ]
            )
        }
        # A nonzero model datum catches accidentally defining a part in world Z.
        z = -3.27
        for detailed in (False, True):
            with self.subTest(detail=detailed):
                mesh = lecture_hall(hall, z, colors, detailed)
                self.assertTrue(all(math.isfinite(c) for v in mesh.v for c in v))
                self.assertEqual(len(mesh.parts), 5)
                bvh = BVHTree.FromPolygons(mesh.v, mesh.f)

                def hit(u, v, h, direction, distance):
                    point, _, index, _ = bvh.ray_cast(
                        (x + u, y + v, z + h), direction, distance
                    )
                    self.assertIsNotNone(point, (u, v, h))
                    return point, mesh.m[index]

                for side in (-1, 1):
                    # Two recessed glazed doors, separated by the central pier.
                    p, mat = hit(side * 1.98, -9, 1.5, (0, 1, 0), 10)
                    self.assertEqual(mat, colors['glass'])
                    self.assertAlmostEqual(p.y - y, -0.105, 3)
                    # Independent stair probes on the lower flight, resting
                    # platform and return. Neither flight crosses the door.
                    for u, rise in ((3.95, 0.548), (9.2, 3.04), (15.3, 5.71)):
                        p, _ = hit(side * u, -2.75, rise + 0.85, (0, 0, -1), 1.2)
                        self.assertAlmostEqual(p.z - z, rise, delta=0.014)

                _, pier = hit(0, -9, 1.6, (0, 1, 0), 10)
                self.assertEqual(pier, colors['white'])
                # A tall glass drum, extending proud of the entrance, is
                # sheltered by a much wider disk with a shallow crowned top.
                for h in (9.3, 19.7, 28.1):
                    p, mat = hit(1.15, -28, h, (0, 1, 0), 29)
                    self.assertEqual(mat, colors['agriFoyerGlass'])
                    self.assertLess(p.y - y, -2.8)
                cap, mat = hit(0.794, 10.761, 40, (0, 0, -1), 9)
                self.assertEqual(mat, colors['paleRoof'])
                self.assertAlmostEqual(cap.z - z, 33.64, delta=0.002)
                rim, _ = hit(0.794, -18.0, 40, (0, 0, -1), 9)
                self.assertGreater(cap.z - rim.z, 1.20)
                self.assertLess(cap.z - rim.z, 1.70)
