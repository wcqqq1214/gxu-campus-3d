import json
import unittest
from pathlib import Path

from geometry import Mesh
from refine_terrain_west import sample
from west_sport_courts import (
    RIM,
    VolleyballTerrace,
    court_model,
    grade_ground,
    load_banks,
    west_approaches,
)


class WestCourtsTest(unittest.TestCase):
    def setUp(self):
        data = Path(__file__).resolve().parents[1] / 'public/data'
        basketball = next(
            b
            for b in json.loads((data / 'basketball.json').read_text())['banks']
            if b['id'] == 'basketball-bank-897194442'
        )
        self.terrace = VolleyballTerrace(basketball)
        self.banks = load_banks(
            json.loads((data / 'surfaces.json').read_text()), basketball
        )
        self.track = next(
            f
            for f in json.loads((data / 'sports.json').read_text())
            if f['id'] == 'west-track'
        )

    def test_playing_surfaces_clear_graded_soil_and_tie_into_surroundings(self):
        banks = self.banks
        ground = Mesh()

        # Large, sloping facets cross both rows and their outer transition belts.
        def original(x, y):
            return 2 + (x + 300) * 0.04 + (y + 300) * 0.08

        ground.face(
            [
                (x, y, original(x, y))
                for x, y in [(-480, -360), (-100, -360), (-100, -230), (-480, -230)]
            ],
            0,
        )
        grade_ground(ground, banks)
        bed = sample(ground)
        names = [
            'courtApron',
            'sport',
            'courtGreen',
            'courtKey',
            'sportWhite',
            'courtFrame',
            'courtMetal',
        ]
        colors = {k: i for i, k in enumerate(names)}
        mesh = court_model(banks, colors)
        playable = [
            f
            for f, m in zip(mesh.f, mesh.m)
            if m in (colors['courtGreen'], colors['courtKey'])
        ]
        self.assertEqual(len(playable), 10)

        def height(x, y):
            point = bed.ray_cast((x, y, 50), (0, 0, -1))[0]
            self.assertIsNotNone(point)
            return point.z

        for face in playable:
            corners = [mesh.v[i] for i in face]
            level = corners[0][2]
            for x, y, z in corners:
                self.assertAlmostEqual(z, level)
                self.assertGreater(z - height(x, y), 0.04)
                self.assertLess(z - height(x, y), 0.07)

        for bank in banks:
            for inset in (0, RIM / 2, RIM):
                ring = bank.ring(inset)
                for a, b in zip(ring, ring[1:] + ring[:1]):
                    for t in (0, 0.25, 0.5, 0.75):
                        x, y = (a[i] + t * (b[i] - a[i]) for i in (0, 1))
                        self.assertAlmostEqual(
                            height(x, y), bank.height(x, y, original(x, y)), places=4
                        )

    def test_approach_heights_between_paved_edges(self):
        banks, track = self.banks, self.track
        grades = west_approaches(banks, track, self.terrace)
        ground = Mesh()
        for x in range(-470, -139, 22):
            for y in range(-465, -220, 22):
                ground.face(
                    [
                        (x + u, y + v, (x + u + 300) / 55)
                        for u, v in [(0, 0), (22, 0), (22, 22), (0, 22)]
                    ],
                    0,
                )
        grade_ground(ground, grades)
        bed = sample(ground)

        def z(x, y):
            return bed.ray_cast((x, y, 30), (0, 0, -1))[0].z

        for x in (-238, -215, -182):
            for y in (-292, -287, -281):
                self.assertAlmostEqual(z(x, y), banks[0].level, places=4)
        for x in (-437.9, -430, -407, -387, -384.5):
            for y in (-300.9, -297, -293, -288, -272, -264.9):
                self.assertAlmostEqual(z(x, y), self.terrace.level, places=4)

        mesh = self.terrace.surround(banks[-1], 0)
        self.assertEqual(set(mesh.m), {0})
        for _, _, elevation in mesh.v:
            self.assertAlmostEqual(elevation, self.terrace.finish)
        for x, y, dx, dy in [(-439, -283, -1, 0), (-410, -263.8, 0, 1)]:
            profile = [z(x + dx * t, y + dy * t) for t in range(15)]
            self.assertLess(max(abs(b - a) for a, b in zip(profile, profile[1:])), 0.55)
        apron = court_model(
            [banks[-1]],
            {
                k: i
                for i, k in enumerate(
                    ['sport', 'courtKey', 'sportWhite', 'courtFrame', 'courtMetal']
                )
            },
        )
        self.assertAlmostEqual(apron.v[0][2], self.terrace.finish)
        for x in (-380, -373, -366, -359):
            self.assertAlmostEqual(z(x, -350), track['elevation'] + 0.37, places=4)
        for x, y in [(-458, -298), (-259, -284), (-380, -435)]:
            self.assertAlmostEqual(z(x, y), (x + 300) / 55, places=4)

    def test_volleyball_path_matches_apron_and_ties_back_into_existing_route(self):
        from west_sport_courts import grade_volleyball_path

        roads = Mesh()
        stations = [
            (-343.8, -0.22),
            (-317.5, -0.22),
            (-291.2, -0.13),
            (-264.9, 0.95),
            (-255, 2.5),
        ]
        for (a, za), (b, zb) in zip(stations, stations[1:]):
            roads.face([(-382, a, za), (-377, a, za), (-377, b, zb), (-382, b, zb)], 0)
        bed = grade_volleyball_path(roads, 0, self.terrace.finish)
        pavement = sample(roads)
        for y in (-343.75, -334, -317.4, -301, -282, -265, -259, -255.1):
            z = pavement.ray_cast((-379, y, 10), (0, 0, -1))[0].z
            self.assertAlmostEqual(bed.height(-379, y, -1), z - bed.clearance, places=4)
            if -318 < y < -264:
                self.assertAlmostEqual(z, self.terrace.finish, places=4)
        self.assertEqual(roads.v[0][2], stations[0][1])
        self.assertEqual(roads.v[-1][2], stations[-1][1])

    def test_north_street_and_volleyball_access_share_a_continuous_grade(self):
        from west_sport_roads import grade_sport_roads, west_road_grades

        grades = west_road_grades(self.terrace.finish)
        road = Mesh()
        for x in range(-444, -265, 3):
            road.face(
                [(x, -236, 7), (x + 3, -236, 0), (x + 3, -233, 0), (x, -233, 7)], 0
            )
        road.face(
            [(-382, -265, 2.1), (-378, -265, 2.1), (-378, -234, 7), (-382, -234, 7)], 1
        )
        grade_sport_roads(road, grades, {1})
        pavement = sample(road)

        def height(x, y):
            return pavement.ray_cast((x, y, 20), (0, 0, -1))[0].z

        street = [height(x, -234.5) for x in range(-442, -269)]
        self.assertLess(max(abs(b - a) for a, b in zip(street, street[1:])), 0.08)
        self.assertLess(max(street), 4.9)
        access = [height(-380, y) for y in range(-265, -233)]
        self.assertAlmostEqual(access[0], self.terrace.finish, places=3)
        self.assertLess(max(abs(b - a) for a, b in zip(access, access[1:])), 0.09)
        self.assertLess(abs(access[-1] - height(-380, -233.5)), 0.015)

    def test_road_grading_respects_the_footprint_of_thin_soil_triangles(self):
        from west_sport_courts import grade_triangle
        from west_sport_roads import west_road_grades

        a, b, c = corners = [
            (-408.83917, -304.00024, 1.89),
            (-408.85181, -304.00024, 1.89),
            (-384.52863, -327.0824, 1.89),
        ]

        def twice_area(p, q, r):
            return abs((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]))

        pieces = list(
            grade_triangle(corners, [(0, 0), (1, 0), (0, 1)], west_road_grades(2.107))
        )
        self.assertAlmostEqual(
            sum(twice_area(*pts) for pts, _ in pieces), twice_area(a, b, c), places=4
        )
        for pts, _ in pieces:
            for p in pts:
                self.assertAlmostEqual(
                    twice_area(p, b, c) + twice_area(a, p, c) + twice_area(a, b, p),
                    twice_area(a, b, c),
                    places=4,
                )

    def test_graded_boundary_uses_the_same_midpoint_on_both_sides(self):
        from west_sport_courts import _graded_faces

        xy = [(0, 0), (8, 0), (4, 0.000001), (4, 2)]
        triangles = [(0, 1, 2), (1, 0, 3)]
        faces = list(_graded_faces(xy, triangles, [[0], [0]]))
        self.assertEqual(
            {frozenset(f) for f in faces}, {frozenset((0, 2, 3)), frozenset((1, 2, 3))}
        )

    def test_tennis_perimeter_and_service_drive_share_a_finished_level(self):
        from west_sport_courts import FINISH, grade_tennis_drive, tennis_walkways

        data = Path(__file__).resolve().parents[1] / 'public/data/surfaces.json'
        drive = next(
            s['vertices']
            for s in json.loads(data.read_text())
            if s['id'] == 'way/1076517245'
        )
        paving = tennis_walkways(self.banks, drive, 0)
        pavement = sample(paving)
        finish = self.banks[0].level + FINISH
        # The eight mapped court margins and the gap in the L-shaped compound.
        for bank in self.banks[:2]:
            ring = bank.ring(1.5)
            for a, b in zip(ring, ring[1:] + ring[:1]):
                for t in (0.05, 0.5, 0.95):
                    x, y = (u + t * (v - u) for u, v in zip(a, b))
                    self.assertAlmostEqual(
                        pavement.ray_cast((x, y, 30), (0, 0, -1))[0].z, finish, places=4
                    )
        for x, y in [
            (-245, -273),
            (-242, -273),
            (-240, -286),
            (-210, -286),
            (-178.2, -286),
        ]:
            self.assertAlmostEqual(
                pavement.ray_cast((x, y, 30), (0, 0, -1))[0].z, finish, places=4
            )
        self.assertIsNone(pavement.ray_cast((-163, -306, 30), (0, 0, -1))[0])

        roads = Mesh()
        roads.face(
            [
                (-250.25, -277.4, 0.51),
                (-245.26, -277.36, 1.15),
                (-245.44, -256.6, 3.07),
            ],
            0,
        )
        roads.face(
            [(-246, -235.8, 4.93), (-250.6, -235.9, 4.61), (-250.4, -256.67, 2.16)], 0
        )
        bed = grade_tennis_drive(roads, 0, finish)
        for x, y, z in roads.v:
            self.assertAlmostEqual(bed.height(x, y, -0.5), z - FINISH, places=4)
        self.assertEqual(
            [round(v[2], 3) for v in roads.v],
            [round(finish, 3)] * 3 + [4.93, 4.61, round(finish, 3)],
        )
