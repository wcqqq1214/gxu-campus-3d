"""Keep the Animal Science laboratory edit local in both levels of detail."""

import unittest

import numpy as np

from animal_wing import BASE, ORIGIN, C, S, transform


class AnimalWingTests(unittest.TestCase):
    def test_lab_courses_leave_the_gallery_and_office_alone(self):
        def point(x, y, z):
            return (ORIGIN[0] + x * C - y * S, ORIGIN[1] + x * S + y * C, BASE + z)

        source = np.array(
            [
                point(15, 8, 16.5),
                point(0, 25.52, 2.7555),
                point(47.9, 21, 16.5),
                point(13, 24.65, 2.7555),
                point(20, 31, 16.5),
                point(20, 8, 0),
            ]
        )
        for dtype in (np.float32, np.float64):
            before = source.astype(dtype)
            after, moved = transform(before)
            np.testing.assert_array_equal(
                moved, [True, True, False, False, False, False]
            )
            np.testing.assert_array_equal(after[:, :2], before[:, :2])
            np.testing.assert_array_equal(after[~moved], before[~moved])
            self.assertAlmostEqual(after[0, 2] - BASE, 10.35, places=5)
            again, changed = transform(after)
            self.assertFalse(changed.any())
            np.testing.assert_array_equal(again, after)
