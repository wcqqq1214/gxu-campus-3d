"""Run in Blender: mapped tower void and café stair and terrace must survive both LODs."""

import json
import math
import sys
import unittest
from itertools import combinations
from pathlib import Path

from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from landmarks import landmark
from student_center import (
    NAME_FRAME,
    name_glyphs,
    name_stations,
    roof_caps,
    upper_outline,
)


def _cap_overlap(a, b):
    """Plan overlap of two (label, x0, y0, x1, y1) cap rectangles."""
    return (
        min(a[3], b[3]) - max(a[1], b[1]) > 1e-6
        and min(a[4], b[4]) - max(a[2], b[2]) > 1e-6
    )


def _load():
    l = next(
        x
        for x in json.loads((ROOT / 'public/data/landmarks.json').read_text())
        if x['id'] == 'student-center'
    )
    b = next(
        x
        for x in json.loads((ROOT / 'public/data/buildings.json').read_text())
        if x['id'] == l['osmId']
    )
    c = {
        k: i
        for i, k in enumerate(
            [
                'stone',
                'white',
                'glass',
                'dark',
                'slate',
                'wood',
                'metal',
                'path',
                'paleRoof',
                'libraryInk',
                'red',
                'studentRailGlass',
                'grass',
            ]
        )
    }
    return l, b, c


class StudentCenterGeometry(unittest.TestCase):
    def test_terrace_tower_void_and_main_roof(self):
        l, b, c = _load()
        for detail in (False, True):
            with self.subTest(detail=detail):
                mesh = landmark(l, b, 0, c, detail)
                tree = BVHTree.FromPolygons(mesh.v, mesh.f)
                hit = tree.ray_cast((232, 46, 50), (0, 0, -1))[0]
                self.assertIsNotNone(hit)
                self.assertAlmostEqual(hit.z, 8.8, places=3)
                hit = tree.ray_cast((232, 46, 7.6), (0, 0, -1))[0]
                self.assertAlmostEqual(hit.z, 4.4, places=3)
                from tower_cafe_wing import DOOR_ANGLE, STAIR_SWEEP, polar

                bearing = DOOR_ANGLE + math.tau / 26
                ray = (math.cos(bearing), math.sin(bearing), 0)
                self.assertIsNone(tree.ray_cast(polar(3.7, bearing, 5.9), ray, 1.5)[0])
                # Every tread midpoint rises exactly once up to the landing.
                for i in range(26):
                    angle = DOOR_ANGLE - STAIR_SWEEP * (1 - (i + 0.5) / 26)
                    hit = tree.ray_cast(polar(3, angle, 5), (0, 0, -1))[0]
                    self.assertAlmostEqual(hit.z, 4.4 * (i + 1) / 26, places=3)
                self.assertIsNone(
                    tree.ray_cast((239.9, 50.1, 50), (0, 0, -1))[0],
                    'Do not cap the mapped water-tower void',
                )
                hit = tree.ray_cast((265, 30, 50), (0, 0, -1))[0]
                self.assertIsNotNone(hit)
                self.assertAlmostEqual(hit.z, 22, places=3)
                hit = tree.ray_cast((265, 24.3, 5.6), (0, 0, 1))[0]
                self.assertIsNotNone(
                    hit, 'Projecting balcony requires a visible soffit'
                )
                self.assertAlmostEqual(hit.z, 7.75, places=3)
                # Only the closed ground-floor glazing has stone footings
                # extending into the sloping lakeside terrain.
                expected = []
                footings = []
                footing_ids = set()
                for face, mat in zip(mesh.f, mesh.m):
                    if mat == c['glass']:
                        sill = frozenset(mesh.v[i] for i in face if mesh.v[i][2] == 0)
                        if sill:
                            self.assertEqual(len(sill), 2)
                            expected.append(sill | {(x, y, -0.46) for x, y, _ in sill})
                    if mat == c['stone'] and any(mesh.v[i][2] < 0 for i in face):
                        footings.append(frozenset(mesh.v[i] for i in face))
                        footing_ids.update(face)
                self.assertTrue(expected)
                self.assertCountEqual(footings, expected)
                self.assertTrue(
                    all(v[2] >= 0 or i in footing_ids for i, v in enumerate(mesh.v))
                )
                # The removed guessed rectangular porch used to protrude south
                # at the midpoint of the whole footprint, away from the main wall.
                self.assertIsNone(tree.ray_cast((274.6, 1.6, 10), (0, 0, -1))[0])

    def test_roof_name_posts_stand_on_the_slab_and_caps_do_not_overlap(self):
        l, b, c = _load()
        top = l['height']
        for detail in (False, True):
            with self.subTest(detail=detail):
                mesh = landmark(l, b, 0, c, detail)
                tree = BVHTree.FromPolygons(mesh.v, mesh.f)
                glyphs = name_glyphs(c, detail)
                stations = name_stations(upper_outline(b), [o for _, o in glyphs])
                seen = []
                for _x, _y, angle, west, east in stations:
                    tx, ty = math.cos(angle), math.sin(angle)
                    for px, py in (west, east):
                        # The post itself, then the slab just inside its foot.
                        post = tree.ray_cast((px, py, 50), (0, 0, -1))[0]
                        foot = tree.ray_cast(
                            (px - 0.15 * ty, py + 0.15 * tx, top + 0.2), (0, 0, -1)
                        )[0]
                        seen.append(
                            (
                                None if post is None else round(post.z, 3),
                                None if foot is None else round(foot.z, 3),
                            )
                        )
                self.assertEqual(
                    seen,
                    [(round(top + NAME_FRAME, 3), round(top, 3))] * len(seen),
                    'every roof-name post must stand on the roof slab after rotation',
                )
                caps = roof_caps()
                self.assertEqual(
                    [pair for pair in combinations(caps, 2) if _cap_overlap(*pair)],
                    [],
                    'roof component caps must not overlap in plan',
                )


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(StudentCenterGeometry)
    )
    if not result.wasSuccessful():
        raise SystemExit(1)
