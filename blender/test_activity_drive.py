"""Check the centre's original survey stations in the full-build code path."""

import unittest

import numpy as np

from activity_drive import GRADES, RED, STONE, WALKS, apply, shift
from geometry import Mesh


class ActivityDriveTests(unittest.TestCase):
    def test_station_spacing_and_fixed_junctions(self):
        # Surveyed lake junction, service street and north bridge, in metres.
        stations = [
            (211.03022, 36.01202),
            (238.47205, 86.00583),
            (248.98714, 110.47397),
        ]
        east, north = np.array(stations).T
        ys = np.linspace(north[0], north[-1], 151)
        xs = np.interp(ys, north, east)
        offsets = np.array([-14, -4.05, 0, 4.05, 14])
        pts = np.array(
            [(x + d, y, 3 - 0.01 * d) for x, y in zip(xs, ys) for d in offsets]
        )
        after, _ = shift(pts, 'roads')
        rows = after.reshape(-1, len(offsets), 3)
        np.testing.assert_array_equal(after[:, 1:], pts[:, 1:])
        np.testing.assert_array_equal(rows[[0, -1]], pts.reshape(rows.shape)[[0, -1]])
        np.testing.assert_array_equal(
            rows[:, [0, -1]], pts.reshape(rows.shape)[:, [0, -1]]
        )
        np.testing.assert_allclose(rows[:, 3, 0] - rows[:, 1, 0], 8.10)
        # The only permitted departure from the chord is a small fillet
        # at the side road. The old 1.9 m kink would fail this check.
        chord = np.linspace(east[0], east[-1], len(ys))
        self.assertLess(np.abs(rows[:, 2, 0] - chord).max(), 0.13)
        self.assertTrue(np.all(np.diff(rows[:, :, 0], axis=1) > 0))

    def test_entrance_paving_stops_at_the_bridge(self):
        base = {key: Mesh() for key in (*GRADES, *WALKS)}
        for name, m in base.items():
            for x, n in [(274, 13.6), (233, 66), (248.2, 97.8), (317, -11.2)]:
                m.face([(x, n, 3), (x + 0.12, n, 3), (x, n + 0.12, 3)], 4)
        apply(base, {RED: 4, STONE: 7})
        for name in WALKS:
            self.assertEqual(base[name].m, [7, 7, 4, 4])
        for name in GRADES:
            self.assertEqual(base[name].m, [4, 4, 4, 4])
