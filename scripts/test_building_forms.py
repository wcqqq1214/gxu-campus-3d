"""Architectural invariants: floor counts, roof coverage and rotation symmetry."""

import copy
import hashlib
import json
import math
import unittest
from pathlib import Path

from shapely.geometry import Polygon
from shapely.ops import unary_union

from building_forms import fallback_entrances, resolve_form, roof_geometry

ROOT = Path(__file__).resolve().parents[1]


class BuildingFormTests(unittest.TestCase):
    def test_west_track_halls_publish_the_surveyed_approaches(self):
        buildings = {
            b['id']: b
            for b in json.loads((ROOT / 'public/data/buildings.json').read_text())
        }
        for feature, center, width, bearing in (
            ('way/948683814', (-188.54915, -440.72916), 2.60, 180.202),
            ('way/957503104', (-241.83688, -363.99414), 2.20, 270.196),
        ):
            with self.subTest(feature=feature):
                b = buildings[feature]
                (entry,) = resolve_form(b)['entrances']
                (public,) = b['form']['entrances']
                self.assertEqual(
                    {k: v for k, v in entry.items() if k != 'basis'}, public
                )
                self.assertLess(math.dist(public['center'], center), 0.005)
                self.assertAlmostEqual(public['bearing'], bearing, places=2)
                self.assertEqual(public['width'], width)
                self.assertEqual(public['status'], 'estimated')

    def test_refinement_preserves_every_existing_footprint(self):
        baseline = json.loads(
            (ROOT / 'scripts/fixtures/building-footprint-baseline.json').read_text()
        )
        originals = baseline['positionedSourceRings']
        baseline = baseline['footprints']
        overrides = json.loads((ROOT / 'data/building-overrides.json').read_text())[
            'buildings'
        ]
        poses = {
            k: r['footprintPlacement']
            for k, r in overrides.items()
            if 'footprintPlacement' in r
        }
        self.assertEqual(set(poses), set(originals))
        buildings = json.loads((ROOT / 'public/data/buildings.json').read_text())
        north = json.loads((ROOT / 'data/north-campus-layout.json').read_text())
        dorms = json.loads((ROOT / 'data/student-residences.json').read_text())
        traced_ids = {
            b['id']
            for b in buildings
            if b.get('geometrySource') == 'manual-imagery-trace'
        }
        self.assertEqual(
            traced_ids, {b['id'] for b in north['buildings']} | {dorms['east12']['id']}
        )
        surveyed = {
            row['id']: row
            for name in (
                'east-campus-housing',
                'east-old-high-housing',
                'east-graduate-residence',
            )
            for row in json.loads((ROOT / 'data' / f'{name}.json').read_text())
        }
        source_types = {
            row.get('geometrySource', 'university-site-plan')
            for row in surveyed.values()
        }
        published = [b for b in buildings if b.get('geometrySource') in source_types]
        self.assertCountEqual([b['id'] for b in published], surveyed.keys())
        for b in published:
            row = surveyed[b['id']]
            self.assertEqual(
                b['geometrySource'], row.get('geometrySource', 'university-site-plan')
            )
            self.assertEqual(b['polygons'], row['polygons'], b['id'])
        supplemental_ids = traced_ids | surveyed.keys()
        buildings = [b for b in buildings if b['id'] not in supplemental_ids]
        retired = json.loads((ROOT / 'data/retired-campus-buildings.json').read_text())
        self.assertEqual(baseline.keys() - retired.keys(), {b['id'] for b in buildings})
        for b in buildings:
            rings = originals.get(b['id'], b['polygons'])
            if b['id'] in poses:
                pose = poses[b['id']]
                origin = Polygon(rings[0][0], rings[0][1:]).centroid
                angle = math.radians(pose['angleDegrees'])
                cos, sin = math.cos(angle), math.sin(angle)
                self.assertEqual(len(rings), len(b['polygons']))
                for src_poly, dst_poly in zip(rings, b['polygons'], strict=True):
                    for src, dst in zip(src_poly, dst_poly, strict=True):
                        for (x, y), (px, py) in zip(src, dst, strict=True):
                            dx, dy = (x - origin.x) * pose['eastScale'], y - origin.y
                            self.assertAlmostEqual(
                                px, origin.x + pose['eastMeters'] + cos * dx - sin * dy
                            )
                            self.assertAlmostEqual(
                                py, origin.y + pose['northMeters'] + sin * dx + cos * dy
                            )
            digest = hashlib.sha256(
                json.dumps(rings, separators=(',', ':')).encode()
            ).hexdigest()
            self.assertEqual(digest, baseline[b['id']], b['id'])

    def building(self, polygons=None):
        return {
            'id': 'way/test',
            'name': '测试教学楼',
            'category': 'academic',
            'height': 30,
            'levels': 7,
            'tags': {'building:levels': '7'},
            'polygons': polygons or [[[[0, 0], [30, 0], [30, 10], [0, 10], [0, 0]]]],
        }

    def test_levels_do_not_get_rederived_from_height(self):
        b = self.building()
        self.assertEqual(resolve_form(b)['levels'], 7)
        self.assertNotEqual(resolve_form(b)['levels'], round(b['height'] / 3.3))
        for value in (0, -2, float('nan'), float('inf'), True, None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                resolve_form({**b, 'levels': value})

    def test_dining_use_does_not_select_residential_facade(self):
        b = self.building()
        b.update(name='南苑第二餐厅', category='living')
        self.assertEqual(resolve_form(b)['archetype'], 'canteen')
        b.update(name='学生宿舍', tags={'building': 'dormitory'})
        self.assertEqual(resolve_form(b)['archetype'], 'dormitory')
        self.assertEqual(resolve_form(b)['roof']['type'], 'flat')

    def check_coverage(self, polygons, roof):
        target = unary_union([Polygon(p[0], p[1:]) for p in polygons])
        projected = []
        for i in range(0, len(roof['triangles']), 3):
            points = [roof['vertices'][k] for k in roof['triangles'][i : i + 3]]
            self.assertTrue(all(math.isfinite(v) for p in points for v in p))
            poly = Polygon([p[:2] for p in points])
            if poly.area > 1e-8:
                projected.append(poly)
        actual = unary_union(projected)
        self.assertLess(actual.symmetric_difference(target).area, 1e-5)
        self.assertLess(abs(sum(p.area for p in projected) - target.area), 1e-5)
        self.assertGreater(max(p[2] for p in roof['vertices']), 0)

    def test_hipped_roof_keeps_concavities_and_inner_court_open(self):
        examples = [
            self.building()['polygons'],
            [[[[0, 0], [30, 0], [30, 10], [10, 10], [10, 30], [0, 30], [0, 0]]]],
            [
                [
                    [[0, 0], [30, 0], [30, 30], [0, 30], [0, 0]],
                    [[8, 8], [8, 22], [22, 22], [22, 8], [8, 8]],
                ]
            ],
        ]
        for polys in examples:
            with self.subTest(polygons=polys):
                self.check_coverage(polys, roof_geometry(polys, 'hipped', 2.3))
        fifth = next(
            b
            for b in json.loads((ROOT / 'public/data/buildings.json').read_text())
            if b['id'] == 'way/759129515'
        )
        self.check_coverage(
            fifth['polygons'], roof_geometry(fifth['polygons'], 'hipped', 2.3)
        )

    def test_rotating_rectangle_rotates_roof_and_entrance(self):
        b = self.building()
        original = copy.deepcopy(b)
        angle = math.radians(31)

        def rotate(p):
            return [
                p[0] * math.cos(angle) - p[1] * math.sin(angle),
                p[0] * math.sin(angle) + p[1] * math.cos(angle),
            ]

        b['polygons'] = [
            [[[*rotate(p)] for p in ring] for ring in poly] for poly in b['polygons']
        ]
        a = roof_geometry(original['polygons'], 'hipped', 2.3)
        c = roof_geometry(b['polygons'], 'hipped', 2.3)
        self.check_coverage(b['polygons'], c)
        expected = sorted(
            (round(rotate(p)[0], 5), round(rotate(p)[1], 5), round(p[2], 5))
            for p in a['vertices']
        )
        actual = sorted(tuple(round(v, 5) for v in p) for p in c['vertices'])
        self.assertEqual(expected, actual)
        e = fallback_entrances(original['polygons'])[0]
        f = fallback_entrances(b['polygons'])[0]
        # Either equal-length opposite longest side is a valid *estimated*
        # fallback. In both cases its outward normal must point outside.
        poly = Polygon(b['polygons'][0][0])
        bearing = math.radians(f['bearing'])
        from shapely.geometry import Point

        p = Point(
            f['center'][0] + math.sin(bearing), f['center'][1] + math.cos(bearing)
        )
        self.assertFalse(poly.covers(p))
        self.assertEqual(e['status'], f['status'])


if __name__ == '__main__':
    unittest.main()
