"""Check the paired lower flights and the existing tree after terrain updates."""

import unittest

from gym_approach import (
    GAPS,
    PIT_BACK,
    PIT_FRONT,
    RISE,
    SOIL,
    TREAD,
    WEST_TREE,
    lower,
    point,
    toe,
    west_root_height,
)
from tree_layout import ground_tree_rows
from tree_terrain_changes import apply_tree_heights


class GymApproachTests(unittest.TestCase):
    def test_all_four_flights_share_the_bottom_and_top_landings(self):
        self.assertEqual(len(GAPS), 4)
        for a, b in GAPS:
            for u in (a, (a + b) / 2, b):
                self.assertEqual(point(u, 1, 'foot'), point(u, 0, 'base'))
                n, low = point(u, 1, 'base')
                self.assertAlmostEqual(n, toe(u))
                end, high = point(u, 0, 'head')
                self.assertAlmostEqual(end - n, 3 * TREAD)
                self.assertAlmostEqual(high - low, 3 * RISE)
                self.assertAlmostEqual(point(u, 0, 'base')[0] - n, PIT_FRONT)
                self.assertAlmostEqual(point(u, 1, 'head')[0] - n, PIT_BACK)
                self.assertEqual(point(u, 1, 'head'), point(u, 0, 'court'))
                self.assertAlmostEqual(point(u, 1, 'court')[1], 3.163)

    def test_grounding_and_later_grading_preserve_the_raised_well(self):
        mesh = [(-106, -439, 2), (-91, -439, 2), (-91, -425, 2), (-106, -425, 2)]
        rows = ground_tree_rows(
            [[*WEST_TREE, 9.7, 0], [-102, -435, 9, 0]], mesh, [(0, 1, 2), (0, 2, 3)]
        )
        seat = west_root_height()
        self.assertEqual(rows[0][4], seat)
        self.assertAlmostEqual(rows[1][4], 2)
        self.assertTrue(0.002 < seat - (lower(-13.94) + SOIL) < 0.004)
        self.assertEqual(apply_tree_heights(rows, [2, 2], [2.22, 2.27]), [1])
        self.assertEqual(rows[0][4], seat)
        self.assertEqual(rows[1][4], 2.27)
