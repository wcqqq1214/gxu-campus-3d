"""The service lane west of the civil annex is level with the south road."""

import sys
import unittest
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from civil_west_lane import (  # noqa: E402
    DATUM,
    EAST,
    KERB,
    KERB_TOP,
    PAD,
    ROAD,
    WALL_W,
    WEST,
    build_civil_west_lane,
    lane_level,
    north_edge,
    south_edge,
    south_weight,
    west,
)
from geometry import Mesh  # noqa: E402
from next_roads_west import apply as apply_west_reaches  # noqa: E402
from v5_roads_west import _offset as v5_offset  # noqa: E402

COLORS = {
    'asphalt': 0,
    'road': 1,
    'curb': 2,
    'yucaiSidewalkAggregate': 3,
    'roadYellow': 4,
    'roadWhite': 5,
}


def level(mesh, x, y):
    tree = BVHTree.FromPolygons(mesh.v, mesh.f)
    hit = tree.ray_cast(Vector((x, y, 50)), Vector((0, 0, -1)), 100)[0]
    return None if hit is None else hit.z


class CivilWestLaneTests(unittest.TestCase):
    def assertLevel(self, actual, expected, delta=1e-4):
        # Ray casts against the mesh are float32.
        self.assertAlmostEqual(actual, expected, delta=delta)

    def setUp(self):
        # The published scene here: a soil bank over the apartment's east wall,
        # a tilted five-metre lane and a hole in the south road.
        base = {'terrain': Mesh(), 'roads': Mesh()}
        for x in range(-640, -480, 2):
            for y in range(-900, -780, 2):
                base['terrain'].face(
                    [(x, y, 3.0), (x + 2, y, 3.0), (x + 2, y + 2, 3.0), (x, y + 2, 3.0)], 0
                )
            base['roads'].face(
                [
                    (x, south_edge(x), 2.0),
                    (x + 2, south_edge(x + 2), 2.0),
                    (x + 2, north_edge(x + 2), 2.0),
                    (x, north_edge(x), 2.0),
                ],
                COLORS['asphalt'],
            )
            base['roads'].face(
                [(x, -874.2, 2.0), (x + 2, -874.2, 2.0), (x + 2, -874.0, 2.0), (x, -874.0, 2.0)],
                COLORS['roadYellow'],
            )
            base['roads'].face(
                [
                    (x, north_edge(x) - 0.28, 2.1),
                    (x + 2, north_edge(x + 2) - 0.28, 2.1),
                    (x + 2, north_edge(x + 2), 2.1),
                    (x, north_edge(x), 2.1),
                ],
                COLORS['curb'],
            )
        base['roads'].face(
            [(-556, -869.9, 2.0), (-548, -869.9, 2.0), (-548, -795, 2.0), (-556, -795, 2.0)],
            COLORS['road'],
        )
        build_civil_west_lane(base, COLORS)
        # The west road passes add their own profile to the south road later.
        apply_west_reaches(base, COLORS)
        for mesh in (base['terrain'], base['roads']):
            mesh.v = [(x, y, z + v5_offset(x, y)) for x, y, z in mesh.v]
        self.terrain = base['terrain']
        self.roads = base['roads']

    def test_lane_and_strips(self):
        self.assertLevel(level(self.roads, (WEST + EAST) / 2, -860), ROAD)
        self.assertLevel(level(self.terrain, (WEST + EAST) / 2, -860), ROAD - 0.09)
        for x in (WEST - KERB / 2, EAST + KERB / 2):
            self.assertLevel(level(self.roads, x, -860), ROAD + 0.12)
        # The planting strip against the apartment and the lawn against the annex.
        self.assertLevel(level(self.terrain, WEST - KERB - 0.05, -860), ROAD + 0.10, delta=0.01)
        # The strip falls to the building pad at the wall line.
        self.assertLevel(level(self.terrain, WALL_W + 0.05, -860), PAD, delta=0.01)
        self.assertLevel(level(self.terrain, EAST + 0.5, -860), ROAD + 0.10, delta=0.04)
        # Four metres of carriageway south of the flare, the published
        # alignment and profile north of it.
        self.assertIsNone(level(self.roads, WEST - 0.3, -850))
        self.assertIsNone(level(self.roads, EAST + 0.3, -850))
        self.assertLevel(level(self.roads, (WEST + EAST) / 2, -820), lane_level(-820), delta=0.02)

    def road_level(self, x):
        # West of the fade the road keeps its published height plus the west passes.
        return (1 - south_weight(x)) * (2.0 + west(x, -873)) + south_weight(x) * ROAD

    def test_south_road_and_walk(self):
        for x in (-598, -575, -552, -518):
            self.assertLevel(level(self.roads, x, -873), ROAD)
        self.assertLevel(level(self.roads, -630, -873), 2.0)
        for x in (-606, -604, -602, -600):
            self.assertLevel(level(self.roads, x, -873), self.road_level(x))
        # Kerbs and the centre line ride on the carriageway.
        self.assertLevel(level(self.roads, -575, -874.1), ROAD)
        self.assertLevel(level(self.roads, -575, north_edge(-575) - 0.14), ROAD + KERB_TOP)
        # The brick sidewalk stays level across the west passes' lateral falloff.
        for x in (-598, -590, -575):
            for dy in (0.5, 1.5, 2.5):
                self.assertLevel(level(self.roads, x, north_edge(x) + dy), ROAD + 0.12)
        # In the fade the sidewalk and the lawn behind it follow the carriageway.
        for x in (-604, -602):
            self.assertLevel(
                level(self.roads, x, north_edge(x) + 1.5),
                self.road_level(x) + 0.12,
                delta=0.02,
            )
        for x in (-604, -602, -600):
            self.assertLevel(
                level(self.terrain, x, north_edge(x) + 3.6),
                self.road_level(x) - 0.02,
                delta=0.02,
            )
        # The materials college frontage south of the kerb keeps its soil.
        self.assertLevel(level(self.terrain, -575, south_edge(-575) - 0.5), 3.0)
        self.assertLevel(level(self.terrain, -630, -873), 3.0)

    def test_apartment_pad(self):
        self.assertLevel(DATUM, ROAD)
        self.assertLevel(level(self.terrain, -575, -845), PAD)
        self.assertLevel(level(self.terrain, -552, -833), lane_level(-833) - 0.09)

    def test_annex_forecourt(self):
        # The forecourt lies on the lane's plane; the annex pad stays as built.
        self.assertLevel(level(self.terrain, -540, -866), PAD)
        self.assertLevel(level(self.terrain, -540, -850), 3.0)
        self.assertLevel(level(self.terrain, -519, -866), PAD)
        self.assertLevel(level(self.terrain, -511, -866), 3.0)


if __name__ == '__main__':
    unittest.main()
