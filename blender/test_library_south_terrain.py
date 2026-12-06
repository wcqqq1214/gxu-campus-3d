"""The library-side terrace and bank must hold the pavement, wall and paths."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry import Mesh  # noqa: E402
from library_south_road import (  # noqa: E402
    LIFT,
    frame,
    local_tree,
    stations,
    surface_height,
)
from library_south_terrain import SKIRT, TERRACE, apply  # noqa: E402

COLORS = {
    'asphalt': 0,
    'pavingRed': 1,
    'path': 2,
    'curb': 3,
    'roadYellow': 4,
    'grass': 5,
    'bridgeConcrete': 6,
}
ROAD = 2.7
WALK = 2.85
CARRIAGEWAY = 5.0
OUTER = 8.5


def strip(mesh, x0, x1, low, high, z, finish):
    rows = []
    for x in stations(x0, x1):
        (cx, cy), (tx, ty) = frame(x)
        rows.append([(cx - ty * d, cy + tx * d, z) for d in (low, high)])
    for a, b in zip(rows, rows[1:]):
        mesh.face([a[0], b[0], b[1], a[1]], finish)


def at(x, d):
    (cx, cy), (tx, ty) = frame(x)
    return cx - ty * d, cy + tx * d


class LibrarySouthTerrainTests(unittest.TestCase):
    def setUp(self):
        approach, road, terrain = Mesh(), Mesh(), Mesh()
        for side in (-1, 1):
            low, high = sorted((side * CARRIAGEWAY, side * OUTER))
            strip(approach, 150.0, 293.0, low, high, WALK, COLORS['pavingRed'])
        strip(road, 150.0, 293.0, -CARRIAGEWAY, CARRIAGEWAY, ROAD, COLORS['asphalt'])
        # A sunken footpath inside the future terrace.
        strip(approach, 180.0, 230.0, OUTER + 3.0, OUTER + 4.5, 1.0, COLORS['path'])
        # This consumer path crosses the near edge of the terrace. Give it an
        # explicit projection so clipping must interpolate UVs as well as Z.
        crossing_start = len(road.f)
        strip(road, 195.0, 196.0, OUTER + 0.5, OUTER + 3.5, 1.0, COLORS['path'])
        for i in range(crossing_start, len(road.f)):
            road.face_uvs[i] = [
                (road.v[j][0] / 4, road.v[j][1] / 4) for j in road.f[i]
            ]
        nonpath = []
        for mesh in (approach, road):
            nonpath.append(
                [
                    (
                        tuple(mesh.v[j] for j in face),
                        mesh.m[i],
                        mesh.face_uvs.get(i),
                    )
                    for i, face in enumerate(mesh.f)
                    if mesh.m[i] != COLORS['path']
                ]
            )
        for x in range(140, 300, 20):
            for y in range(-640, -500, 20):
                terrain.face(
                    [
                        (x, y, 0.5),
                        (x + 20, y, 0.5),
                        (x + 20, y + 20, 0.5),
                        (x, y + 20, 0.5),
                    ],
                    COLORS['grass'],
                )
        base = {
            'infra-approach-bocui-bridge': approach,
            'roads': road,
            'terrain': terrain,
        }
        apply(base, COLORS)
        self.approach, self.road = approach, road
        self.nonpath = nonpath
        self.terrain = [local_tree(base['terrain'])]
        self.crossing_path = [local_tree(road, {COLORS['path']})]
        self.path = [
            approach.v[i]
            for face, finish in zip(approach.f, approach.m)
            if finish == COLORS['path']
            for i in face
        ]
        start = approach.parts[-1][1]
        self.wall = [
            [approach.v[i] for i in face]
            for face, finish in zip(approach.f, approach.m)
            if finish == COLORS['bridgeConcrete'] and min(face) >= start
        ]
        self.ribbon = [
            [approach.v[i] for i in face]
            for face, finish in zip(approach.f, approach.m)
            if finish == COLORS['grass'] and min(face) >= start
        ]

    def test_terrain_stays_below_the_pavement(self):
        for x in (160.0, 200.0, 240.0, 280.0):
            for side in (-1, 1):
                for step in range(0, 36):
                    z = surface_height(self.terrain, *at(x, side * step * 0.25))
                    self.assertLessEqual(z, WALK - 0.2 + 1e-6)

    def test_terrace_is_level_between_the_wall_and_the_forecourt(self):
        for x, level in (
            (180.0, TERRACE),
            (200.0, TERRACE),
            (230.0, TERRACE),
            (250.0, 2.90),
        ):
            for d in (OUTER + 3.5, OUTER + 6.0):
                z = surface_height(self.terrain, *at(x, d))
                self.assertAlmostEqual(z, level - 0.06, delta=1e-6)

    def test_bank_rises_south_of_the_road(self):
        for x, height in ((170.0, 3.72), (200.0, 3.20), (240.0, 2.74)):
            z = surface_height(self.terrain, *at(x, -(OUTER + 6.0)))
            # Cells that straddle a bend interpolate across the crease.
            self.assertAlmostEqual(z, height, delta=0.03)
        for x in (160.0, 200.0, 240.0, 280.0):
            # The bank leaves the kerb 0.3 m below it and never steps.
            low = surface_height(self.terrain, *at(x, -(OUTER + 0.05)))
            high = surface_height(self.terrain, *at(x, -(OUTER + 1.05)))
            self.assertLessEqual(low, WALK - 0.2)
            self.assertLess(high - low, 0.35)

    def test_wall_stands_at_the_sidewalk_edge(self):
        self.assertGreater(len(self.wall), 0)
        self.assertTrue(any(abs(f[2][2] - TERRACE) < 1e-5 for f in self.wall))
        for a, b, c, d in self.wall:
            self.assertAlmostEqual(a[2], WALK - 0.02, delta=1e-5)
            # The wall tapers in from the bridge and steps down to the east.
            self.assertGreaterEqual(c[2], WALK + 0.05)
            self.assertLessEqual(c[2], TERRACE + 1e-5)
            self.assertEqual(a[:2], d[:2])
            self.assertEqual(b[:2], c[:2])
            # The face looks at the road: its normal points at the centreline.
            (cx, cy), _ = frame(a[0])
            normal = (b[1] - a[1], a[0] - b[0])
            self.assertGreater(normal[0] * (cx - a[0]) + normal[1] * (cy - a[1]), 0.0)

    def test_ribbon_rests_on_the_lawn_behind_the_wall(self):
        self.assertGreater(len(self.ribbon), 0)
        for a, b, c, d in self.ribbon:
            # a, b lie on the wall top; d, c are the ribbon's far edge.
            for top, far in ((a, d), (b, c)):
                near = [top[i] + (far[i] - top[i]) * 0.1 / SKIRT for i in range(2)]
                # The lawn never rises above the coping behind the wall...
                self.assertLessEqual(surface_height(self.terrain, *near), top[2])
                # ...and the ribbon never hangs over it.
                self.assertGreaterEqual(
                    surface_height(self.terrain, far[0], far[1]), far[2] - 0.03
                )

    def test_sunken_path_is_lifted_onto_the_terrace(self):
        self.assertGreater(len(self.path), 0)
        for point in self.path:
            self.assertAlmostEqual(point[2], TERRACE - 0.06 + LIFT, delta=1e-6)

    def test_path_crossing_the_terrace_edge_is_not_buried(self):
        x, y = at(195.5, OUTER + 2.5)
        path = surface_height(self.crossing_path, x, y)
        soil = surface_height(self.terrain, x, y)
        self.assertIsNotNone(path)
        self.assertIsNotNone(soil)
        self.assertAlmostEqual(path, TERRACE - 0.06 + LIFT, delta=1e-6)
        self.assertGreaterEqual(path, soil + LIFT - 1e-6)

        # Cutting the raised side must not lift the near-side remnant.
        x, y = at(195.5, OUTER + 0.75)
        self.assertAlmostEqual(
            surface_height(self.crossing_path, x, y), 1.0, delta=1e-6
        )

    def test_path_refit_preserves_uvs_and_non_path_faces(self):
        for i, face in enumerate(self.road.f):
            if self.road.m[i] != COLORS['path']:
                continue
            for j, uv in zip(face, self.road.face_uvs[i]):
                point = self.road.v[j]
                self.assertEqual(uv, (point[0] / 4, point[1] / 4))

        for mesh, expected in zip((self.approach, self.road), self.nonpath):
            actual = [
                (
                    tuple(mesh.v[j] for j in face),
                    mesh.m[i],
                    mesh.face_uvs.get(i),
                )
                for i, face in enumerate(mesh.f)
                if mesh.m[i] != COLORS['path']
            ]
            self.assertEqual(actual[: len(expected)], expected)


if __name__ == '__main__':
    unittest.main()
