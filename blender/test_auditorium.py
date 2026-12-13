"""East and west window symmetry and the far-level budget of the auditorium."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from geometry import material
from landmarks import landmark


class AuditoriumTests(unittest.TestCase):
    def setUp(self):
        self.record = next(
            v
            for v in json.loads((ROOT / 'public/data/landmarks.json').read_text())
            if v['id'] == 'auditorium'
        )
        self.colors = {
            'white': material('white', (1, 1, 1)),
            'glass': material('glass', (0, 0, 0)),
        }
        self.levels = {
            detail: landmark(
                self.record, None, self.record['elevation'], self.colors, detail
            )
            for detail in (True, False)
        }

    def test_window_counts_match_on_both_sides(self):
        xmin, _, xmax, _ = self.record['bounds']
        axis = (xmin + xmax) / 2 + 0.3
        for detail, mesh in self.levels.items():
            with self.subTest(detail=detail):
                sides = [0, 0]
                for face, mat in zip(mesh.f, mesh.m):
                    if mat != self.colors['glass']:
                        continue
                    x = sum(mesh.v[i][0] for i in face) / len(face) - axis
                    if abs(x) > 10:
                        sides[x > 0] += 1
                self.assertEqual(sides[0], sides[1])
                self.assertGreater(sides[0], 0)

    def test_far_level_adds_no_triangles_or_materials(self):
        def triangles(mesh):
            return sum(len(face) - 2 for face in mesh.f)

        near, far = self.levels[True], self.levels[False]
        self.assertLessEqual(triangles(far), triangles(near))
        self.assertLessEqual(set(far.m), set(near.m))
