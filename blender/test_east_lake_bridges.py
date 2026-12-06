import json
import math
import unittest
from pathlib import Path

from mathutils.bvhtree import BVHTree

from biyun_lake import correct_bridge_water_levels
from infrastructure import lake_bridge


class EastLakeBridgeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        bridges = json.loads((root / 'public/data/infrastructure.json').read_text())
        correct_bridge_water_levels(bridges)
        cls.by_id = {b['osmId'].split('/')[-1]: b for b in bridges['lakeBridges']}
        colors = dict.fromkeys(
            'asphalt road path stone materialsRetainingStone bridgeConcrete wallStone '
            'bridgeEdge gateStone lampMetal pavingRed curb roadWhite roadYellow grass'.split(),
            0,
        )
        cls.trees = {}
        for key, b in cls.by_id.items():
            if key == '760193721':
                continue
            for detail in (False, True):
                mesh = lake_bridge(b, colors, detail)
                cls.trees[key, detail] = BVHTree.FromPolygons(mesh.v, mesh.f)

    def height(self, key, detail, x, y):
        hit = self.trees[key, detail].ray_cast((x, y, 10), (0, 0, -1))[0]
        self.assertIsNotNone(hit, (key, x, y))
        return hit.z

    def test_outer_road_contacts(self):
        # Independent spot heights from the decoded 'roads' node, including
        # the two sides of the flared T-mouth at Dieshan Road.
        contacts = {
            '822812181': [
                (199.1, -53.07, 3.478),
                (374.9, -13.50, 3.89),
                (374.65, -10.3, 4.07),
                (343.59, 11.42, 3.943),
                (300.1, -1.61, 3.94),
            ],
            '845251806': [
                (333.98, -117.9, 3.14),
                (292.1, -82.53, 3.39),
                (353.9, -78.89, 3.47),
            ],
            '1492215405': [
                (171.32, -38.25, 3.45),
                (170.88, -35.6, 3.46),
                (171.80, -40.86, 3.41),
                (139.03, -18.59, 3.32),
            ],
            '835748952': [(57.5, 75.32, 3.28), (34.10, 95.94, 4.06)],
            '833506388': [
                (238.16, 184.9, 1.33),
                (209.54, 170.31, 2.11),
                (200.6, 143.32, 2.74),
            ],
            '834160220': [(246.68, 112.75, 1.54)],
        }
        for key, points in contacts.items():
            for detail in (False, True):
                for x, y, z in points:
                    with self.subTest(key=key, detail=detail, x=x, y=y):
                        self.assertAlmostEqual(
                            self.height(key, detail, x, y), z, delta=0.04
                        )

    def test_adjacent_lods_share_full_width(self):
        # Either bridge can stream first. Check carriageway and both sidewalks
        # across the joint with all four near/far combinations.
        for key, owner, offset, half in [
            ('845251806', '822812181', 1.6, 7.6),
            ('834160220', '833506388', 0, 4.2),
        ]:
            a, e = self.by_id[key]['path'][0], self.by_id[key]['path'][-1]
            length = math.dist(a[:2], e[:2])
            dx, dy = (e[0] - a[0]) / length, (e[1] - a[1]) / length
            if key == '845251806':
                a = (a[0] + 6 * dx, a[1] + 6 * dy)
            for j in range(-9, 10):
                v = offset + j * half / 10
                x, y = a[0] - dy * v, a[1] + dx * v
                for first in (False, True):
                    for second in (False, True):
                        self.assertAlmostEqual(
                            self.height(key, first, x + dx * 0.04, y + dy * 0.04),
                            self.height(owner, second, x - dx * 0.04, y - dy * 0.04),
                            delta=0.025,
                        )

    def test_causeway_longitudinal_profile(self):
        # Same vehicle and capture date. A single offset aligns the first fix
        # to the scene datum; the other relative elevations are independent.
        survey = [
            (6.2, 0),
            (16.2, -0.02),
            (26.0, -0.08),
            (36.5, -0.19),
            (46.1, -0.27),
            (54.1, -0.32),
            (62.1, -0.38),
            (71.7, -0.49),
            (79.8, -0.61),
            (87.1, -0.70),
        ]
        key = '822812181'
        a, e = self.by_id[key]['path'][0], self.by_id[key]['path'][-1]
        length = math.dist(a[:2], e[:2])
        dx, dy = (e[0] - a[0]) / length, (e[1] - a[1]) / length
        for detail in (False, True):
            base = self.height(key, detail, a[0] + dx * 6.2, a[1] + dy * 6.2)
            for dist, dz in survey:
                h = self.height(key, detail, a[0] + dx * dist, a[1] + dy * dist)
                self.assertAlmostEqual(h - base, dz, delta=0.05)

    def test_paired_culverts_are_open(self):
        key = '822812181'
        level = self.by_id[key]['waterLevel']
        a, e = self.by_id[key]['path'][0], self.by_id[key]['path'][-1]
        dx, dy = e[0] - a[0], e[1] - a[1]
        length = math.hypot(dx, dy)
        nx, ny = -dy / length, dx / length
        for detail in (False, True):
            for t in (0.376, 0.408):
                x, y = a[0] + dx * t, a[1] + dy * t
                # The bore sits on the corrected water level, so it is open
                # there and closed in the wall above it.
                for z, solid in ((level + 0.15, False), (level + 0.9, True)):
                    hit = self.trees[key, detail].ray_cast(
                        (x - 10 * nx, y - 10 * ny, z), (nx, ny, 0), 20
                    )[0]
                    self.assertEqual(hit is not None, solid)
