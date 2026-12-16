"""The viewer includes buildings and planting only on the campus side of the outline."""

import json
import struct
import unittest
from pathlib import Path

import numpy as np
import shapely as sh

ROOT = Path(__file__).resolve().parents[1] / 'public'


def read(name):
    return json.loads((ROOT / 'data' / f'{name}.json').read_text())


class CampusExtentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.boundary = sh.union_all(
            [sh.Polygon(ring) for ring in read('campus-boundary')['rings']]
        )
        sh.prepare(cls.boundary)

    def assert_inside(self, rows):
        if not rows:
            return
        pts = np.array([p[:2] for p in rows])
        outside = ~sh.intersects_xy(self.boundary, *pts.T)
        self.assertFalse(outside.any(), pts[outside][:5])

    def test_street_and_tree_positions(self):
        self.assert_inside(read('vegetation'))
        plan = read('streetscape')
        self.assertNotIn('verges', plan)
        for key in ['trees', 'wells', 'island', 'pits', 'frontage', 'beds', 'shrubs']:
            with self.subTest(key=key):
                self.assert_inside(plan[key])

    def test_no_external_building_geometry(self):
        models = read('models')
        inside = {b['id']: b['center'] for b in read('buildings') if b['insideCampus']}
        self.assert_inside(list(inside.values()))
        for chunk in models['zones']:
            self.assertFalse(set(chunk['featureIds']) - inside.keys(), chunk['id'])
        with (ROOT / models['fitments']['url']).open('rb') as stream:
            stream.seek(12)
            size, kind = struct.unpack('<I4s', stream.read(8))
            self.assertEqual(kind, b'JSON')
            doc = json.loads(stream.read(size))
        for node in doc['nodes']:
            key = node.get('extras', {}).get('GXU_Fitment', '')
            self.assertFalse(key.startswith('context/'), key)
        self.assertNotIn('campusBackdrop', [m['name'] for m in doc['materials']])
        self.assertFalse((ROOT / 'data/perimeter-massing.json').exists())
