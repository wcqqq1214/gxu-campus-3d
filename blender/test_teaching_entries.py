"""Regression for the west-campus surveyed frame and the two exterior approaches."""

import json
import math
import sys
import unittest
from pathlib import Path

from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).absolute().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from building_models import building_mesh
from landmarks import landmark
from north_campus_architecture import Frame
from north_stair_court import SOUTH, south_portal
from sixteen_passage import SIXTEEN
from sixteen_passage import entrance as sixteen_entrance
from teaching_classrooms import ELEVENTH, FIRST
from teaching_footprints import SECOND, THIRD, roof_layout
from teaching_passages import passage_light


def data(name):
    return json.loads((ROOT / 'public/data' / (name + '.json')).read_bytes())


def height(tree, x, y, origin, direction):
    point = tree.ray_cast((x, y, origin), (0, 0, direction))[0]
    if point is None:
        raise AssertionError(f'Missing geometry at {(x, y, origin)}')
    return point.z


class TeachingEntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.buildings = {b['id']: b for b in data('buildings')}
        cls.ten = next(l for l in data('landmarks') if l['id'] == 'teaching-ten')
        cls.datum = next(
            f['datum']
            for f in data('foundations')['foundations']
            if f['buildingId'] == THIRD
        )

    def test_daylight_falls_inside_each_passage_only(self):
        gates = [self.buildings[k] for k in (SIXTEEN, SOUTH)]
        for b in gates:
            frame = Frame(b)
            probes = [
                frame.point(x, v, h)
                for x, v, h in (
                    (0, frame.v0 - 0.55, 0.154),
                    (0, frame.v0, 0.094),
                    (0, frame.v0 + 2, 0.119),
                    (0, 0, 0.09),
                    (2.42, 0, 0.09),
                    (0, frame.v1, 0.09),
                    (0, 0, 4.125),
                    (5, 0, 0.11),
                )
            ]
            outside, front, inside, centre, side, back, room, beyond = passage_light(
                gates, probes
            )
            self.assertEqual((outside, room, beyond), (1, 1, 1))
            self.assertAlmostEqual(front, back)
            self.assertTrue(0.16 < side < centre < inside < front < outside)

    def test_north_stair_supports_match_treads_and_landings(self):
        b = self.buildings[SOUTH]
        frame = Frame(b)
        trim, metal, lights = south_portal(b)
        truss = BVHTree.FromPolygons(trim.v, trim.f)
        rise = frame.form['bodyHeight'] / b['levels'] / 2
        u = frame.form['openStair']['centerFraction'] * frame.w
        run = frame.form['openStair']['width'] - 0.4
        self.assertEqual(b['levels'], 6)
        self.assertEqual(len(lights.f), 8 * 6)
        for i in range(10):
            sign = (-1) ** i
            y = frame.v0 + 0.9 + i % 2 * 1.7
            for j in range(12):
                t = (j + 0.5) / 12
                x, n, expected = frame.point(
                    u + (t - 0.5) * sign * run, y, rise * (i + t)
                )
                # The structural slab is just below the midline of each
                # independent step. The far stair follows the same incline.
                self.assertAlmostEqual(
                    height(truss, x, n, expected + 0.17, -1),
                    expected - 0.018,
                    delta=0.005,
                    msg=(i, j),
                )
            for v in (0.73, 1.71, 2.91):
                x, n, z = frame.point(u + sign * 2.49, frame.v0 + v, (i + 1) * rise)
                self.assertAlmostEqual(
                    height(truss, x, n, z + 0.165, -1), z + 0.0055, delta=0.004
                )
        self.assertGreater(len(metal.v), 0)

    def test_sixteen_nameboard_and_upper_grilles_face_the_court(self):
        b = self.buildings[SIXTEEN]
        frame = Frame(b)
        trim, metal, lights = sixteen_entrance(b)

        def facing(m, x, z):
            tree = BVHTree.FromPolygons(m.v, m.f)
            p = frame.point(x, frame.v0 - 3, z)
            point, _, face, distance = tree.ray_cast(p, (-frame.uy, frame.ux, 0), 4)
            self.assertIsNotNone(point, (x, z))
            return m.m[face], 3 - distance

        self.assertEqual(len(lights.f), 8 * 6)
        for x in (-0.455, 0.236, 0.472):
            self.assertGreater(facing(metal, x, 4.08)[1], 0.88)
        self.assertAlmostEqual(facing(trim, 0, 4.408)[1], 0.825, delta=0.003)
        self.assertAlmostEqual(facing(trim, 1.57, 5.963)[1], 0.351, delta=0.003)
        self.assertGreater(facing(metal, 1.515, 5.963)[1], 0.75)
        for z in (4.11, 4.513):
            self.assertGreater(facing(metal, 1.714, z)[1], 1.27)

    def test_eleven_high_thresholds_and_two_recessed_entries(self):
        b = self.buildings[ELEVENTH]
        self.assertEqual(b['levels'], 4)
        self.assertEqual({e['edge'] for e in b['form']['entrances']}, {6, 7})
        for detail in (False, True):
            model = building_mesh(
                b, b['elevation'], {'paleRoof': -2, 'stone': -1}, detail
            )
            tree = BVHTree.FromPolygons(model.v, model.f)
            for entrance in b['form']['entrances']:
                x, n = entrance['center']
                angle = math.radians(entrance['bearing'])
                c, s = math.cos(angle), math.sin(angle)
                for offset in (-0.52, 0, 0.52):
                    a = x + c * offset
                    d = n - s * offset
                    for t in (0.034, 0.62, 1.565):
                        self.assertAlmostEqual(
                            height(tree, a - s * t, d - c * t, 7.2, -1),
                            5.75,
                            delta=0.004,
                        )
                    hit = tree.ray_cast(
                        (a + s * 0.32, d + c * 0.32, 6.95), (-s, -c, 0)
                    )[0]
                    self.assertIsNotNone(hit)
                    self.assertAlmostEqual(
                        (a - hit.x) * s + (d - hit.y) * c, 1.634, delta=0.004
                    )
            self.assertAlmostEqual(
                height(tree, *b['center'], 35, -1), 20.82, delta=0.01
            )

    def test_west_passage_reaches_the_first_building_in_both_lods(self):
        b = self.buildings[FIRST]
        z = b['elevation']
        for detail in (False, True):
            model = building_mesh(b, z, {'paleRoof': -2, 'stone': -1}, detail)
            tree = BVHTree.FromPolygons(model.v, model.f)
            for floor, sill in enumerate((0.14, 0.20, 0.20, 0.09, 0.09)):
                base = z + floor * b['height'] / b['levels']
                for x in (-281.93, -279.15):
                    self.assertAlmostEqual(
                        height(tree, x, -938.20, base + 1, -1), base + sill, delta=0.004
                    )
                for n in (-938.72, -938.2, -937.66):
                    pos = tree.ray_cast((-285, n, base + 1.44), (1, 0, 0))[0]
                    self.assertAlmostEqual(pos.x, -278.19, delta=0.014)
                for n in (-939.03, -937.36):
                    pos = tree.ray_cast((-285, n, base + 1.44), (1, 0, 0))[0]
                    self.assertAlmostEqual(pos.x, -281.95, delta=0.016)

    def test_all_ring_starts_and_both_windings(self):
        for feature in (SECOND, THIRD):
            building = self.buildings[feature]
            frame = roof_layout(building)
            points = building['polygons'][0][0][:-1]
            for walk in (points, points[::-1]):
                for start in range(len(points)):
                    ring = walk[start:] + walk[:start]
                    self.assertEqual(
                        roof_layout({**building, 'polygons': [[ring + ring[:1]]]}),
                        frame,
                    )

    def test_east_door_threshold_and_south_approach(self):
        b = self.buildings[self.ten['osmId']]
        names = 'stone white glass dark slate paleRoof metal tenWall tenTrim tenGlass'.split()
        colors = dict(zip(names, range(len(names))))
        # Fixed campus EN. Ground references are rays against the published terrain.
        for detail in (False, True):
            model = landmark(self.ten, b, 4.12, colors, detail)
            tree = BVHTree.FromPolygons(model.v, model.f)
            bottom = height(tree, 188.304, -147.091, 0, 1)
            self.assertLessEqual(bottom, 3.5423 + 0.005)
            self.assertAlmostEqual(
                height(tree, 188.304, -147.091, 5, -1), 4.32, delta=0.005
            )
            # Cast upwards from the open air between the landing and the canopy.
            self.assertAlmostEqual(
                height(tree, 188.304, -147.091, 5, 1), 7.0, delta=0.005
            )
            x, y = b['architecture']['origin']

            angle = b['architecture']['angle']
            ys = [32.73, 33.05, 33.37, 33.69, 34.01]
            for i, north in enumerate(ys):
                east = 33
                px = x + east * math.cos(angle) - north * math.sin(angle)
                py = y + east * math.sin(angle) + north * math.cos(angle)
                self.assertAlmostEqual(
                    height(tree, px, py, 5, -1), 3.68 + i * 0.16, delta=0.005
                )

    def test_junwu_side_door_and_return_are_inside_their_bays(self):
        from junwu_academy import CORNER, DOOR, FACE, PIERS, WALL, build

        building = self.buildings['way/759079682']
        self.assertEqual(building['levels'], 3)
        self.assertAlmostEqual(building['height'], 10.65)
        colors = {
            key: key
            for key in (
                'white',
                'glass',
                'wood',
                'red',
                'pink',
                'metal',
                'gateStone',
                'gateTrim',
                'libraryStone',
                'tenWall',
            )
        }
        for detail in (True, False):
            m = build(building, building['elevation'], colors, detail)
            rail = [
                m.v[j]
                for face, color in zip(m.f, m.m)
                if color == 'white'
                for j in face
            ]
            self.assertTrue(rail)
            self.assertLess(max(v[0] for v in rail), PIERS[-1])
            self.assertLess(max(v[1] for v in rail), FACE + 0.14)
            self.assertAlmostEqual(min(v[1] for v in rail), WALL, delta=0.03)
            # An eastbound sightline reversed from the corner must reach
            # both recessed door leaves, with load-bearing masonry each side.
            tree = BVHTree.FromPolygons(m.v, m.f)
            for d in (-1.03, -0.4, 0.4, 1.03):
                p, _, face, _ = tree.ray_cast(
                    (CORNER + 0.9, DOOR + d, 4.73), (-1, 0, 0)
                )
                self.assertIsNotNone(p)
                door = abs(d) < 0.5
                self.assertEqual(m.m[face], 'wood' if door else 'pink')
                self.assertAlmostEqual(
                    p.x, CORNER - (0.474 if door else 0), delta=0.012
                )

    def test_third_east_stair_has_six_turns_below_the_canopy(self):
        building = self.buildings[THIRD]
        self.assertEqual(building['levels'], 7)
        self.assertAlmostEqual(building['height'], 25.2)
        for detail in (False, True):
            model = building_mesh(building, self.datum, {}, detail)
            tree = BVHTree.FromPolygons(model.v, model.f)
            # Between the parapet and the support under the east turn.
            x, y = -32.58, -693.08
            levels = [self.datum + 0.18 + (k + 0.5) * 3.6 for k in range(6)]
            for level in levels:
                self.assertAlmostEqual(
                    height(tree, x, y, level + 0.4, -1), level, delta=0.01
                )
            self.assertAlmostEqual(
                height(tree, x, y, 50, -1), self.datum + 25.2, delta=0.01
            )
            # No flight between the top classroom and the roof.
            self.assertAlmostEqual(
                height(tree, x, y, self.datum + 25.0, -1), levels[-1], delta=0.01
            )

    def test_west_flight_meets_ground_half_landing_and_door(self):
        building = self.buildings[THIRD]
        for detail in (False, True):
            model = building_mesh(building, self.datum, {}, detail)
            tree = BVHTree.FromPolygons(model.v, model.f)
            # The first point is bare soil, the second is on the paved edge of the toe.
            for x, y, ground in [
                (-128.567, -693.379, 4.255),
                (-129.02, -693.377, 4.363),
            ]:
                self.assertLessEqual(height(tree, x, y, 0, 1), ground + 0.005)
                tread = height(tree, x, y, 4.9, -1)
                self.assertGreater(tread, ground)
                self.assertLessEqual(tread - ground, 0.19)
            self.assertAlmostEqual(
                height(tree, -128.57, -698.29, 7, -1), self.datum + 1.8, delta=0.01
            )
            self.assertLessEqual(height(tree, -128.57, -698.29, 0, 1), 4.254)
            self.assertAlmostEqual(
                height(tree, -127.53, -705.48, 9, -1), self.datum + 3.60, delta=0.01
            )


if __name__ == '__main__':
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TeachingEntryTests)
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        raise SystemExit(1)
