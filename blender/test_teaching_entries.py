"""Regression for the west-campus surveyed frame and the two exterior approaches."""

import json
import math
import sys
import unittest
from pathlib import Path

from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from building_models import building_mesh
from landmarks import landmark
from teaching_footprints import SECOND, THIRD, roof_layout


def data(name):
    return json.loads((ROOT / 'public/data' / (name + '.json')).read_bytes())


def height(tree, x, y, origin, direction):
    point = tree.ray_cast((x, y, origin), (0, 0, direction))[0]
    if point is None:
        raise AssertionError(f'Missing geometry at {(x, y, origin)}')
    return point.z


class TeachingEntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.buildings = {b['id']: b for b in data('buildings')}
        cls.ten = next(l for l in data('landmarks') if l['id'] == 'teaching-ten')
        cls.datum = next(
            f['datum']
            for f in data('foundations')['foundations']
            if f['buildingId'] == THIRD
        )

    def test_all_ring_starts_and_both_windings(self):
        for feature in (SECOND, THIRD):
            building = self.buildings[feature]
            frame = roof_layout(building)
            points = building['polygons'][0][0][:-1]
            for walk in (points, points[::-1]):
                for start in range(len(points)):
                    ring = walk[start:] + walk[:start]
                    self.assertEqual(
                        roof_layout({**building, 'polygons': [[ring + ring[:1]]]}),
                        frame,
                    )

    def test_east_door_threshold_and_south_approach(self):
        b = self.buildings[self.ten['osmId']]
        names = 'stone white glass dark slate paleRoof metal tenWall tenTrim tenGlass'.split()
        colors = dict(zip(names, range(len(names))))
        # Fixed campus EN. Ground references are rays against the published terrain.
        for detail in (False, True):
            model = landmark(self.ten, b, 4.12, colors, detail)
            tree = BVHTree.FromPolygons(model.v, model.f)
            bottom = height(tree, 188.304, -147.091, 0, 1)
            self.assertLessEqual(bottom, 3.5423 + 0.005)
            self.assertAlmostEqual(
                height(tree, 188.304, -147.091, 5, -1), 4.32, delta=0.005
            )
            # Cast upwards from the open air between the landing and the canopy.
            self.assertAlmostEqual(
                height(tree, 188.304, -147.091, 5, 1), 7.0, delta=0.005
            )
            x, y = b['architecture']['origin']

            angle = b['architecture']['angle']
            ys = [32.73, 33.05, 33.37, 33.69, 34.01]
            for i, north in enumerate(ys):
                east = 33
                px = x + east * math.cos(angle) - north * math.sin(angle)
                py = y + east * math.sin(angle) + north * math.cos(angle)
                self.assertAlmostEqual(
                    height(tree, px, py, 5, -1), 3.68 + i * 0.16, delta=0.005
                )

    def test_west_flight_meets_ground_half_landing_and_door(self):
        building = self.buildings[THIRD]
        for detail in (False, True):
            model = building_mesh(building, self.datum, {}, detail)
            tree = BVHTree.FromPolygons(model.v, model.f)
            # The first point is bare soil, the second is on the paved edge of the toe.
            for x, y, ground in [
                (-128.567, -693.379, 4.255),
                (-129.02, -693.377, 4.363),
            ]:
                self.assertLessEqual(height(tree, x, y, 0, 1), ground + 0.005)
                tread = height(tree, x, y, 4.9, -1)
                self.assertGreater(tread, ground)
                self.assertLessEqual(tread - ground, 0.19)
            self.assertAlmostEqual(
                height(tree, -128.57, -698.29, 7, -1), self.datum + 1.65, delta=0.01
            )
            self.assertLessEqual(height(tree, -128.57, -698.29, 0, 1), 4.254)
            self.assertAlmostEqual(
                height(tree, -127.53, -705.48, 9, -1), self.datum + 3.30, delta=0.01
            )


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TeachingEntryTests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
