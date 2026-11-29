"""Regressions for measured grass intrusion through the west service lane."""

import unittest

from geometry import Mesh
from next_terrain_west import BED, PATCHES, lower_patch
from refine_terrain_west import sample


class WestRoadElevationTests(unittest.TestCase):
    def test_osm_service_lane_has_a_clear_bed_at_both_mapped_reaches(self):
        reaches = {
            'way/1502721913-south': [
                (-611.5, -1040.5, 2.4805374, 2.9149323),
                (-610.5, -1039.5, 2.5786972, 3.0025711),
            ],
            'way/1502721913-north': [
                (-610.3082, -941.7197, 2.735, 3.0307),
                (-609.2205, -941.7191, 2.7543, 3.0374),
            ],
        }
        for name, probes in reaches.items():
            with self.subTest(reach=name):
                self.assertIn(name, PATCHES)
                box = PATCHES[name]
                x0, y0, x1, y1 = box
                for x, y, _, _ in probes:
                    self.assertGreaterEqual(x, x0)
                    self.assertGreaterEqual(y, y0)
                    self.assertLessEqual(x, x1)
                    self.assertLessEqual(y, y1)

                road_level = min(p[2] for p in probes)
                road = Mesh()
                road.face(
                    [
                        (-613.0, y0 + 0.5, road_level),
                        (-609.0, y0 + 0.5, road_level),
                        (-609.0, y1 - 0.5, road_level),
                        (-613.0, y1 - 0.5, road_level),
                    ],
                    13,
                )
                original_road = list(road.v)
                ground_level = max(p[3] for p in probes)
                soil = Mesh()
                soil.face(
                    [
                        (x0, y0, ground_level),
                        (x1, y0, ground_level),
                        (x1, y1, ground_level),
                        (x0, y1, ground_level),
                    ],
                    11,
                )

                graded = lower_patch(
                    soil, road, {'road': 13, 'asphalt': 45, 'grass': 11}, box
                )
                self.assertEqual(road.v, original_road)
                bed = sample(graded)
                for x, y, _, _ in probes:
                    hit = bed.ray_cast((x, y, 20), (0, 0, -1))[0]
                    self.assertIsNotNone(hit)
                    self.assertLessEqual(hit.z, road_level - BED + 2e-5)
                for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
                    corner = next(
                        v
                        for v in graded.v
                        if abs(v[0] - x) < 1e-6 and abs(v[1] - y) < 1e-6
                    )
                    self.assertAlmostEqual(corner[2], ground_level, places=5)


if __name__ == '__main__':
    if (
        not unittest.TextTestRunner(verbosity=2)
        .run(unittest.defaultTestLoader.loadTestsFromTestCase(WestRoadElevationTests))
        .wasSuccessful()
    ):
        raise SystemExit(1)
