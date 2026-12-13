import copy
import unittest

from shapely.geometry import Polygon

from building_overrides import footprint_revision
from data_test_helpers import (
    find_site_override,
    load_effective_surfaces,
    read_public,
)
from data_test_helpers import (
    json_revision as revision,
)
from front_connection_data import derive_front_connection


class FrontConnectionTests(unittest.TestCase):
    def fixture(self):
        c = find_site_override(site_type='front-connection')
        target = next(s for s in load_effective_surfaces() if s['id'] == c['surfaceId'])
        return c, read_public('buildings'), target, set(c['sourceRefs'])

    def test_actual_stairs_and_road_share_full_width_boundary(self):
        c, b, s, refs = self.fixture()
        old = copy.deepcopy((b, s))
        record, area, _ = derive_front_connection(c, b, s, refs)
        self.assertEqual((b, s), old)
        self.assertTrue(60 < area.area < 110)
        for boundary in [
            Polygon(s['vertices']).boundary,
            Polygon(record['entry']['stairFlight']['footprint']).boundary,
        ]:
            self.assertGreater(
                area.boundary.intersection(boundary.buffer(1e-6)).length, 8.39
            )

    def test_stale_bridge_and_blocked_routes_are_rejected(self):
        c, b, s, refs = self.fixture()
        for k, v in [
            ('surfaceRevision', 'bad'),
            ('footprintRevision', 'bad'),
            ('entranceId', 'missing'),
            ('meshStep', True),
            ('sourceRefs', ['missing']),
            ('roadSearchDistance', [1, 3]),
        ]:
            with self.subTest(k=k), self.assertRaises(ValueError):
                derive_front_connection({**c, k: v}, b, s, refs)
        bad = copy.deepcopy(s)
        bad['tags']['bridge'] = 'yes'
        with self.assertRaisesRegex(ValueError, 'at-grade'):
            derive_front_connection(
                {**c, 'surfaceRevision': revision(bad)}, b, bad, refs
            )
        _, area, _ = derive_front_connection(c, b, s, refs)
        point = area.representative_point()
        obstacle = {
            'id': 'block',
            'polygons': [[list(point.buffer(0.5).exterior.coords)]],
        }
        with self.assertRaisesRegex(ValueError, 'crosses a building'):
            derive_front_connection(c, b + [obstacle], s, refs)

    def test_rotation_preserves_forward_route(self):
        c, b, s, refs = self.fixture()
        b = [next(x for x in b if x['id'] == c['buildingId'])]
        area = derive_front_connection(c, b, s, refs)[1]
        rot = lambda p: [-p[1], p[0]]
        x = b[0]
        x['polygons'] = [
            [[rot(p) for p in ring] for ring in poly] for poly in x['polygons']
        ]
        x['center'] = rot(x['center'])
        for e in x['form']['entrances']:
            e['center'] = rot(e['center'])
            e['bearing'] = (e['bearing'] - 90) % 360
            for kind in ['stairFlight', 'attachedPortico']:
                if kind in e:
                    e[kind]['footprint'] = [rot(p) for p in e[kind]['footprint']]
        s['vertices'] = [rot(p) for p in s['vertices']]
        c['surfaceRevision'] = revision(s)
        c['footprintRevision'] = footprint_revision(x)
        self.assertAlmostEqual(
            derive_front_connection(c, b, s, refs)[1].area, area.area, places=6
        )

    def test_taper_keeps_full_stair_toe_and_uses_only_selected_road_span(self):
        c, b, s, refs = self.fixture()
        full, area, _ = derive_front_connection(c, b, s, refs)
        narrowed, path, _ = derive_front_connection(
            {**c, 'roadSpan': [-3, 2]}, b, s, refs
        )
        self.assertLess(path.area, area.area)
        self.assertEqual(narrowed['localPolygon'][:2], full['localPolygon'][:2])
        self.assertEqual(narrowed['columns'][0][0], -3)
        self.assertEqual(narrowed['columns'][-1][0], 2)
        self.assertAlmostEqual(
            path.intersection(Polygon(s['vertices'])).area, 0, places=7
        )
        stairs = Polygon(narrowed['entry']['stairFlight']['footprint'])
        self.assertGreater(
            path.boundary.intersection(stairs.boundary.buffer(1e-6)).length, 8.39
        )

    def test_invalid_road_spans_fail_instead_of_widening_or_offsetting_route(self):
        c, b, s, refs = self.fixture()
        for span in [
            None,
            [],
            [-3],
            [-3, 2, 4],
            [-100, 2],
            [-2, 100],
            [1, 3],
            [-3, -1],
            [-0.5, 0.5],
            [-3, True],
            [-3, float('nan')],
            [-float('inf'), 2],
        ]:
            with (
                self.subTest(span=span),
                self.assertRaisesRegex(ValueError, 'road span'),
            ):
                derive_front_connection({**c, 'roadSpan': span}, b, s, refs)
