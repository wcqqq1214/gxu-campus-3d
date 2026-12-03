"""Geometry contracts for east-campus road and terrain contact."""

import unittest

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from forecourt_road_bed import finish_bed
from geometry import Mesh
from next_terrain_east import FORECOURT, WALK, bed_forecourt, fit


def tree(mesh):
    return BVHTree.FromPolygons(mesh.v, mesh.f)


def height(mesh, x, y):
    hit = tree(mesh).ray_cast(Vector((x, y, 100)), Vector((0, 0, -1)), 200)[0]
    if hit is None:
        raise AssertionError(f'Missing surface at {(x, y)}')
    return hit.z


class EastRoadTerrainTest(unittest.TestCase):
    def setUp(self):
        self.colors = dict.fromkeys(
            ('asphalt', 'path', 'roadYellow', 'curb', 'road', 'grass'), 0
        )
        self.colors['path'] = 1
        self.colors['grass'] = 2

    def fixture(self):
        road = Mesh()
        road.face([(x, y, 1.0) for x, y in FORECOURT], self.colors['path'])
        road.face(
            [(606.0, -470.0, 3.0), (608.0, -470.0, 3.0), (606.0, -468.0, 3.0)],
            self.colors['path'],
        )
        road.face(
            [
                (573.0, -477.6, 1.5),
                (604.0, -477.6, 1.5),
                (604.0, -475.4, 1.5),
                (573.0, -475.4, 1.5),
            ],
            self.colors['path'],
        )
        soil = Mesh()
        soil.face(
            [
                (570.0, -504.0, -1.0),
                (618.0, -504.0, -1.0),
                (618.0, -453.0, -1.0),
                (570.0, -453.0, -1.0),
            ],
            self.colors['grass'],
        )
        return road, soil

    def test_final_bedding_covers_the_whole_mapped_forecourt(self):
        road, soil = fit(*self.fixture(), self.colors, WALK)
        soil = bed_forecourt(road, soil, self.colors, force=True)
        probes = (
            (580.0, -490.0),
            (590.0, -484.0),
            (590.0, -470.0),
            (600.0, -460.0),
            (609.25, -472.0),
            (590.0, -476.5),
        )
        for x, y in probes:
            with self.subTest(x=x, y=y):
                clearance = height(road, x, y) - height(soil, x, y)
                self.assertAlmostEqual(clearance, 0.08, delta=0.025)
        # A higher overlapping step must not raise the bed through the lower
        # forecourt at the same XY; its own road surface remains untouched.
        self.assertAlmostEqual(height(soil, 606.0, -470.0), 0.92, delta=0.025)
        # The bounded soil operation must not move either mapped road in plan.
        source_road, _ = self.fixture()
        for before, after in zip(source_road.v, road.v):
            self.assertEqual(before[:2], after[:2])
        self.assertEqual(height(soil, 570.5, -503.5), -1.0)

    def test_overlapping_pavement_edges_have_independent_soil_heights(self):
        source_road, source_soil = self.fixture()
        source_road.face(
            [
                (609.3909042742487, -462.301831661045, 3.0),
                (611.5909033584885, -462.29982433841457, 3.0),
                (611.6114206130995, -484.78646433859154, 3.0),
                (609.4114215288597, -484.788471661222, 3.0),
            ],
            self.colors['path'],
        )
        road, early = fit(source_road, source_soil, self.colors, WALK)
        final = bed_forecourt(road, early, self.colors, force=True)
        probes = (
            (590.0, -475.3),
            (590.0, -477.7),
            (590.0, -475.5),
            (590.0, -477.5),
            (611.75, -471.5),
            (611.55, -471.5),
            (604.75, -457.0),
        )
        for label, soil in (('early', early), ('final', final)):
            for x, y in probes:
                with self.subTest(stage=label, x=x, y=y):
                    clearance = height(road, x, y) - height(soil, x, y)
                    self.assertAlmostEqual(clearance, 0.08, delta=0.025)

    def test_decoded_walk_edge_moves_across_native_grass(self):
        native, soil = self.fixture()
        authored = finish_bed(native, soil, self.colors)
        decoded, _ = self.fixture()
        decoded.v = [(x, y - 0.008 if z == 1.5 else y, z) for x, y, z in decoded.v]
        sample = (590.0, -475.404)
        self.assertLess(height(decoded, *sample) - height(authored, *sample), -0.40)
        fitted = finish_bed(decoded, authored, self.colors, decoded_roads=True)
        for probe in (sample, (590.0, -475.414)):
            self.assertAlmostEqual(
                height(decoded, *probe) - height(fitted, *probe), 0.08, places=4
            )
        self.assertEqual(height(authored, 570.5, -503.5), height(fitted, 570.5, -503.5))

    def test_outer_boundary_corner_uses_nearest_pavement(self):
        road = Mesh()
        road.face([(x, y, 2.0) for x, y in FORECOURT], self.colors['path'])
        soil = Mesh()
        soil.face(
            [
                (605.0, -457.5, 1.4),
                (605.0, -457.0, 1.4),
                (604.6170043945312, -456.93524169921875, 1.4),
            ],
            self.colors['grass'],
        )
        early = bed_forecourt(road, soil, self.colors)
        final = bed_forecourt(road, early, self.colors, force=True)
        for label, ground in (('early', early), ('final', final)):
            with self.subTest(stage=label):
                clearance = height(road, 604.75, -457.0) - height(
                    ground, 604.75, -457.0
                )
                self.assertAlmostEqual(clearance, 0.08, delta=0.025)

    def test_bedding_only_raises_low_grass_and_is_idempotent(self):
        road, _ = self.fixture()
        soil = Mesh()
        soil.face(
            [
                (570.0, -504.0, 10.0),
                (618.0, -504.0, 10.0),
                (618.0, -485.0, 10.0),
                (570.0, -485.0, 10.0),
            ],
            self.colors['grass'],
        )
        soil.face(
            [
                (570.0, -485.0, -1.0),
                (618.0, -485.0, -1.0),
                (618.0, -453.0, -1.0),
                (570.0, -453.0, -1.0),
            ],
            self.colors['grass'],
        )
        protected = (
            (590.0, -490.0, -2.0),
            (591.0, -490.0, -2.0),
            (590.0, -489.0, -2.0),
        )
        soil.face(protected, self.colors['asphalt'])
        road_before = road.v.copy()
        result = bed_forecourt(road, soil, self.colors)
        self.assertEqual(road.v, road_before)
        self.assertEqual(height(result, 590.0, -490.0), 10.0)
        self.assertAlmostEqual(height(result, 590.0, -470.0), 0.92, delta=1e-5)
        protected_faces = [
            [result.v[j] for j in face]
            for face, mat in zip(result.f, result.m)
            if mat == self.colors['asphalt']
        ]
        self.assertIn(list(protected), protected_faces)
        self.assertIs(bed_forecourt(road, result, self.colors), result)


if __name__ == '__main__':
    unittest.main(argv=[__file__])
