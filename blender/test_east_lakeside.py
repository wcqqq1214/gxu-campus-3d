"""The Biyun branch must clear each wing and keep both junctions."""

import json
import unittest
from pathlib import Path

import numpy as np

from east_lakeside import WALK, apply, edges, reposition, walk_vertices
from geometry import Mesh

ROOT = Path(__file__).resolve().parents[1]


class EastLakesideTest(unittest.TestCase):
    def test_road_and_doorway_clearance(self):
        buildings = json.loads((ROOT / 'public/data/buildings.json').read_text())
        dorm = next(b for b in buildings if b['id'] == 'way/759191492')
        ring = dorm['polygons'][0][0]
        a, b = sorted(ring, key=lambda p: p[0] + 0.03136 * p[1])[:2]
        south, north = sorted((a, b), key=lambda p: p[1])
        self.assertGreater(north[1] - south[1], 110)
        n = np.linspace(south[1], north[1], 301)
        x = np.interp(n, [south[1], north[1]], [south[0], north[0]])
        west, east = edges(n)
        self.assertTrue(np.all(east - west >= 6.59))
        self.assertGreater(np.min(x - east), 0.82)
        # The projecting lobby lintel also stays above the grey strip.
        lobby = (n > -94) & (n < -87)
        self.assertGreater(np.min(x[lobby] - 1.48 - east[lobby]), 0.10)

    def test_curb_tie_ins_and_planar_orientation(self):
        n = np.array([-158, -154, -152, -148, -144, -72, -32, -24, -16, -8, -3])
        before = np.array(
            [(x - 0.029995 * y, y, 5) for y in n for x in (582.4165, 590.4201)]
        )
        after, _ = reposition(before)
        sections = after.reshape(-1, 2, 3)
        np.testing.assert_array_equal(after[:4], before[:4])
        np.testing.assert_array_equal(after[-4:], before[-4:])
        np.testing.assert_allclose(sections[:, :, 0], np.column_stack(edges(n)))
        self.assertTrue(np.all(np.diff(sections[:, :, 1], axis=0) > 0))
        self.assertTrue(np.all(sections[:, 1, 0] > sections[:, 0, 0]))

    def test_local_finish_and_existing_brick_skirts(self):
        road = Mesh()
        for x, y in ((587, -3), (590, -109), (581, -158)):
            road.face([(x, y, 0), (x + 0.18, y, 0), (x, y + 1, 0)], 4)
        walk = Mesh()
        walk.v = [
            (584.0227, -54.3152, 5.8),
            (584.0227, -54.3152, 5.3),
            (591.4492, -33.3401, 5.4),
            (591.4492, -33.3401, 4.9),
            (667.0537, 1.7305, 1.3),
        ]
        transformed, _ = walk_vertices(walk.v)
        apply({'roads': road, WALK: walk}, {'roadYellow': 4, 'asphalt': 1})
        self.assertEqual(road.m, [4, 1, 4])
        self.assertEqual(len(road.f), 3)
        np.testing.assert_array_equal(walk.v, transformed)
        for i in (0, 2):
            self.assertAlmostEqual(walk.v[i][2] - walk.v[i + 1][2], 0.5)
        self.assertEqual(walk.v[-1], (667.0537, 1.7305, 1.3))
