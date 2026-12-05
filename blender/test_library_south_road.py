"""Library south road markings must stay on the wearing course and the sidewalk."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry import Mesh  # noqa: E402
from library_south_road import (  # noqa: E402
    LIFT,
    edge,
    frame,
    local_tree,
    stations,
    surface_markings,
)

COLORS = {
    'asphalt': 0,
    'pavingRed': 1,
    'roadWhite': 2,
    'kerbTactile': 3,
    'tactile': 4,
}
CARRIAGEWAY = 5.0
GUTTER = 0.13
WALK = 0.15
# A surveyed station whose seam is left open, as the released mesh can be.
CRACK = 215.793


def strip(x0, x1, low, high, z, finish):
    """Flat ribbon between two signed offsets along the surveyed centreline."""
    mesh = Mesh()
    rows = []
    for x in stations(x0, x1):
        (cx, cy), (tx, ty) = frame(x)
        rows.append([(cx - ty * d, cy + tx * d, z) for d in (low, high)])
    for a, b in zip(rows, rows[1:]):
        mesh.face([a[0], b[0], b[1], a[1]], finish)
    return mesh


class LibrarySouthRoadTests(unittest.TestCase):
    def setUp(self):
        self.approach, self.road = Mesh(), Mesh()
        asphalt = COLORS['asphalt']
        for a, b in ((150.0, CRACK - 1e-4), (CRACK + 1e-4, 293.0)):
            self.road.extend(strip(a, b, -CARRIAGEWAY, CARRIAGEWAY, 0.0, asphalt))
        # The lower course runs under the carriageway edge.
        self.road.extend(strip(214.0, 231.0, -5.4, 5.4, -GUTTER, asphalt))
        for side in (-1, 1):
            low, high = sorted((side * CARRIAGEWAY, side * (CARRIAGEWAY + 0.4)))
            self.approach.extend(strip(214.0, 231.0, low, high, -GUTTER, asphalt))
            low, high = sorted((side * CARRIAGEWAY, side * 8.5))
            self.approach.extend(
                strip(150.0, 214.0, low, high, WALK, COLORS['pavingRed'])
            )
        surface_markings(self.approach, self.road, COLORS)
        start = self.approach.parts[-1][1]
        self.bands = [
            ([self.approach.v[i] for i in face], finish)
            for face, finish in zip(self.approach.f, self.approach.m)
            if min(face) >= start
        ]
        self.crossing = [
            [self.road.v[i] for i in face]
            for face, finish in zip(self.road.f, self.road.m)
            if finish == COLORS['roadWhite']
        ]

    def test_kerb_bands_stop_at_the_lower_gutter(self):
        asphalt = [
            local_tree(m, {COLORS['asphalt']}) for m in (self.approach, self.road)
        ]
        for x in (200.0, CRACK, 220.0, 230.0):
            for side in (-1, 1):
                self.assertAlmostEqual(edge(asphalt, x, side), CARRIAGEWAY, delta=0.06)
        faces = [
            points for points, finish in self.bands if finish == COLORS['kerbTactile']
        ]
        self.assertGreater(len(faces), 0)
        for points in faces:
            for point in points:
                # A band that followed the gutter would sink below the lift.
                self.assertAlmostEqual(point[2], LIFT, delta=1e-4)

    def test_tactile_strip_and_crossing_sit_on_their_surfaces(self):
        faces = [points for points, finish in self.bands if finish == COLORS['tactile']]
        self.assertGreater(len(faces), 0)
        for points in faces:
            for point in points:
                self.assertAlmostEqual(point[2], WALK + LIFT, delta=1e-4)
        self.assertGreater(len(self.crossing), 0)
        for points in self.crossing:
            for point in points:
                self.assertAlmostEqual(point[2], LIFT, delta=1e-4)
