"""Verify the west-gate wing, pedestrian opening and name wall in both LODs."""

import json
import sys
import unittest
from pathlib import Path

from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from campus_gates import campus_gate
from geometry import MATERIALS
from west_gate_apron import NORTH, SOUTH, STREET, hardscape, section


class WestGateGeometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.landmark = next(
            item
            for item in json.loads((ROOT / 'public/data/landmarks.json').read_text())
            if item['id'] == 'west-gate'
        )
        mesh = hardscape()
        cls.deck = BVHTree.FromPolygons(mesh.v, mesh.f)

    def surface(self, x, y):
        hit = self.deck.ray_cast((x, y, 4), (0, 0, -1))[0]
        self.assertIsNotNone(hit, (x, y))
        return hit.z

    def test_canopies_rest_on_both_aprons(self):
        for detail in (False, True):
            with self.subTest(detail=detail):
                gate = campus_gate(
                    self.landmark, self.landmark['elevation'], {}, detail
                )
                feet = set()
                for face, mat in zip(gate.f, gate.m, strict=True):
                    if MATERIALS[mat].name.split('.')[0] != 'aluminium':
                        continue
                    for i in face:
                        x, y, z = gate.v[i]
                        if x < -818.7 and (y > -226 or y < -239) and z < 1.6:
                            self.assertAlmostEqual(z, self.surface(x, y), delta=0.005)
                            feet.add((round(x, 1), round(y, 1)))
                self.assertGreaterEqual(len(feet), 20)
                self.assertGreater(max(y for _, y in feet), -220)
                self.assertLess(min(y for _, y in feet), -244)

    def test_street_and_driveway_continuity(self):
        # Sample just inside the top faces, clear of the vertical stone trim.
        for side, inset in ((NORTH, 0.02), (SOUTH, -0.02)):
            for i in range(1, 501):
                x = side[0][0] + (side[-1][0] - side[0][0]) * i / 501
                y, height = section(side, x)
                self.assertAlmostEqual(self.surface(x, y + inset), height, delta=0.04)
        for bottom, top in ((-245.3, -238.05), (-229.08, -219.5)):
            for i in range(201):
                y = bottom + (top - bottom) * i / 200
                x, height = section(STREET, y)
                self.assertAlmostEqual(self.surface(x + 0.02, y), height, delta=0.02)
        self.assertAlmostEqual(self.surface(-808.48, -227.41), 0.381, delta=0.015)
        self.assertAlmostEqual(self.surface(-808.48, -229.49), 0.453, delta=0.015)
        self.assertIsNone(self.deck.ray_cast((-829.5, -218, 4), (0, 0, -1))[0])

    def test_street_sections_and_catalogue_bounds(self):
        landmark = self.landmark
        ground = landmark['elevation']
        for detail in (False, True):
            with self.subTest(detail=detail):
                gate = campus_gate(landmark, ground, {}, detail)
                tree = BVHTree.FromPolygons(gate.v, gate.f)
                # World-space sections from the accepted Luban Road street views.
                for label, x, y, lo, hi in [
                    ('white gate wing', -814.4, -225.73, 5.0, 5.8),
                    ('sloping name wall', -819.7, -243.73, 6.0, 6.9),
                ]:
                    hit = tree.ray_cast((x, y, ground + 10), (0, 0, -1))[0]
                    self.assertIsNotNone(hit, label)
                    self.assertTrue(lo < hit.z - ground < hi, label)
                # The gatehouse has a walk-through opening beside its glazed wall.
                for y, blocked in [(-225.73, False), (-227.73, True)]:
                    hit = tree.ray_cast((-816.4, y, ground + 1.8), (1, 0, 0), 4)[0]
                    self.assertEqual(hit is not None, blocked, y)

                cx, cy = landmark['center']
                x0, y0, x1, y1 = landmark['siteBoundsOffset']
                self.assertTrue(
                    all(
                        x0 - 0.001 <= x - cx <= x1 + 0.001
                        and y0 - 0.001 <= y - cy <= y1 + 0.001
                        for x, y, z in gate.v
                    ),
                    'scene framing omits west-gate geometry',
                )
                self.assertLessEqual(
                    max(z for x, y, z in gate.v), ground + landmark['height']
                )


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0]])
