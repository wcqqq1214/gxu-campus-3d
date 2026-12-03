import json
import math
import unittest
from pathlib import Path

from east_campus_north_gate import (
    APRON_DEPTH,
    APRON_FAR_RISE,
    APRON_GATE_RISE,
    HEIGHT,
    LEAF_WIDTH,
    PIER_SPACING,
    build,
)
from geometry import material

DATA = Path(__file__).resolve().parents[1] / 'public/data'


class EastCampusNorthGateTest(unittest.TestCase):
    def setUp(self):
        self.colors = {
            name: material(name, (0.5, 0.5, 0.5)) for name in ('stone', 'dark', 'metal')
        }
        self.gate = next(
            item
            for item in json.loads((DATA / 'landmarks.json').read_text())
            if item['id'] == 'east-campus-north-gate'
        )

    def local_points(self, points):
        x, y = self.gate['center']
        angle = math.radians(self.gate['frontBearing'])
        c, s = math.cos(angle), math.sin(angle)
        return [
            (
                (px - x) * c - (py - y) * s,
                (px - x) * s + (py - y) * c,
                pz,
            )
            for px, py, pz in points
        ]

    def test_photo_estimated_piers_and_closed_leaves_in_both_lods(self):
        previous_vertices = None
        for detail in (True, False):
            mesh = build(self.gate, None, 0, self.colors, detail)
            parts = {name: mesh.v[start:end] for name, start, end in mesh.parts}
            self.assertEqual(
                set(parts),
                {'东侧门柱', '西侧门柱', '东侧门扇', '西侧门扇', '门前接路铺装'},
            )
            pier_centres = []
            for side in ('东', '西'):
                points = parts[side + '侧门柱']
                top = max(p[2] for p in points)
                cap = {p[:2] for p in points if abs(p[2] - top) < 0.00001}
                self.assertEqual(len(cap), 4)
                centre = tuple(sum(p[i] for p in cap) / 4 for i in (0, 1))
                pier_centres.append(centre)
            self.assertAlmostEqual(math.dist(*pier_centres), PIER_SPACING, places=3)
            midpoint = tuple((a + b) / 2 for a, b in zip(*pier_centres))
            self.assertLess(math.dist(midpoint, self.gate['center']), 0.00001)

            leaves = self.local_points(parts['东侧门扇'] + parts['西侧门扇'])
            self.assertAlmostEqual(min(p[0] for p in leaves), -2.34, places=3)
            self.assertAlmostEqual(max(p[0] for p in leaves), 2.34, places=3)
            self.assertAlmostEqual(
                max(p[2] for p in leaves) - min(p[2] for p in leaves), 2.35, places=3
            )
            for side, expected in (('东', 1.18), ('西', -1.18)):
                points = self.local_points(parts[side + '侧门扇'])
                self.assertAlmostEqual(
                    (min(p[0] for p in points) + max(p[0] for p in points)) / 2,
                    expected,
                    places=3,
                )
                self.assertAlmostEqual(
                    max(p[0] for p in points) - min(p[0] for p in points),
                    LEAF_WIDTH,
                    places=3,
                )
            apron = self.local_points(parts['门前接路铺装'])
            self.assertAlmostEqual(min(p[1] for p in apron), -0.55, places=3)
            self.assertAlmostEqual(max(p[1] for p in apron), APRON_DEPTH, places=3)
            self.assertAlmostEqual(max(p[0] for p in apron) * 2, 8.0, places=3)
            # Relative to the fitted gate DEM (-2.67847 m), from decoded grass
            # at the Nov 30 probe and the highest rear-edge intrusion.
            for v, u, grass in ((0, 2, 0.07332), (-0.55, 2.99, 0.10091)):
                west, east = sorted(
                    {p for p in apron if abs(p[1] - v) < 0.00001 and p[2] > -0.1}
                )
                grade = (east[2] - west[2]) / (east[0] - west[0])
                finish = west[2] + (u - west[0]) * grade
                self.assertGreater(finish - grass, 0.005)
                self.assertLess(finish - grass, 0.06)
                if v == 0:
                    for point in leaves:
                        self.assertGreater(
                            point[2], west[2] + (point[0] - west[0]) * grade
                        )
            far_surface = {
                p for p in apron if abs(p[1] - APRON_DEPTH) < 0.00001 and p[2] > 0
            }
            self.assertEqual(len(far_surface), 2)
            self.assertAlmostEqual(
                sum(p[2] for p in far_surface) / 2, APRON_FAR_RISE, places=3
            )
            if previous_vertices is not None:
                self.assertLess(len(mesh.v), previous_vertices)
            previous_vertices = len(mesh.v)

    def test_architecture_fits_pick_bounds_and_has_no_invented_gatehouse(self):
        mesh = build(self.gate, None, self.gate['elevation'], self.colors, True)
        xmin, ymin, xmax, ymax = self.gate['bounds']
        architecture = [
            point
            for name, start, end in mesh.parts
            if name != '门前接路铺装'
            for point in mesh.v[start:end]
        ]
        self.assertTrue(
            all(xmin <= p[0] <= xmax and ymin <= p[1] <= ymax for p in architecture)
        )
        nominal_tops = []
        for name, start, end in mesh.parts:
            self.assertNotIn('亭', name)
            if name.endswith('门柱'):
                points = self.local_points(mesh.v[start:end])
                nominal_tops.append(max(p[2] for p in points) - self.gate['elevation'])
        self.assertAlmostEqual(
            sum(nominal_tops) / 2 - APRON_GATE_RISE, HEIGHT, places=3
        )


if __name__ == '__main__':
    unittest.main(argv=[__file__])
