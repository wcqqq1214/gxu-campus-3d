"""The civil building's photographed additions stay inside their evidence.

The catalogue keeps the mapped outline; this checks the eave, the colonnade
and the design institute's corner entrance against the published form, and
that both detail levels carry the school name above the main entrance.
"""

import json
import math
import unittest
from collections import defaultdict
from pathlib import Path

from building_models import building_mesh
from civil_bld_refinements import (
    CIVIL,
    EAVE_EAST,
    EAVE_SOUTH,
    EAVE_TOP,
    IDS,
    civil_bld_facades,
)
from generic_buildings import ordinary_building

ROOT = Path(__file__).resolve().parents[1]
# Geometry only: every finish resolves to a slot, so the test never depends on
# the scene's material list.
COLORS = defaultdict(int)
for index, name in enumerate(
    [
        'white',
        'stone',
        'stoneWarm',
        'paleRoof',
        'dark',
        'wood',
        'red',
        'gateRed',
        'leaf2',
        'glass',
        'metal',
    ]
):
    COLORS[name] = index


def catalog_building():
    catalog = json.loads((ROOT / 'public/data/buildings.json').read_text())
    return next(b for b in catalog if b['id'] == CIVIL)


def parts(building):
    return {p['id']: p for p in building['form']['parts']}


class CivilBldRefinements(unittest.TestCase):
    def test_facade_override_is_idempotent(self):
        building = catalog_building()
        once = civil_bld_facades(building['form']['facades'])
        twice = civil_bld_facades(once)
        self.assertEqual(once, twice)
        middle = next(f for f in once if f['part'] == 'north-rear' and f['edge'] == 13)
        corridor = middle['rule']['openCorridor']
        self.assertEqual((corridor['firstLevel'], corridor['lastLevel']), (0, 2))
        self.assertEqual(len(corridor['openings']), 24)
        # The catalogue's other facades keep their rules.
        self.assertEqual(len(once), len(building['form']['facades']))
        for before, after in zip(building['form']['facades'], once):
            if before['part'] != 'north-rear':
                self.assertIs(before['rule'], after['rule'])

    def test_annex_eave_stays_within_its_projection(self):
        building = catalog_building()
        ring = parts(building)['southwest-annex']['polygons'][0][0]
        terrace = parts(building)['southwest-terrace']['polygons'][0][0]
        west, south, east = ring[2][0], min(ring[2][1], ring[3][1]), terrace[1][0]
        z = building['elevation']
        mesh = ordinary_building(building, z, COLORS, False)
        eave = [
            mesh.v[i]
            for label, start, end in mesh.parts
            if label == '土木附楼挑檐、墩柱与圆窗'
            for i in range(start, end)
        ]
        self.assertTrue(eave)
        top = z + EAVE_TOP
        high = [v for v in eave if abs(v[2] - top) < 1e-6]
        self.assertGreaterEqual(len(high), 8)
        for x, y, _ in high:
            self.assertGreaterEqual(x, west - 1e-6)
            self.assertLessEqual(x, east + EAVE_EAST + 1e-6)
            self.assertGreaterEqual(y, south - EAVE_SOUTH - 1e-6)

    def test_southeast_entrance_keeps_one_sign_in_both_lods(self):
        b = catalog_building()
        inks = []
        for detail in (False, True):
            colors = COLORS.copy()
            ink = colors['libraryInk'] = 953
            mesh = building_mesh(b, b['elevation'], colors, detail)
            sign = [
                tuple(mesh.v[i] for i in f)
                for f, key in zip(mesh.f, mesh.m, strict=True)
                if key == ink
            ]
            self.assertEqual(len(sign), 1144)
            self.assertTrue(
                all(
                    -482 < x < -475 and -846 < y < -841 and 8.29 < z < 9.13
                    for tri in sign
                    for x, y, z in tri
                )
            )
            inks.append(sign)
        self.assertEqual(*inks)

    def test_near_detail_adds_the_north_wing_nameplates(self):
        building = catalog_building()
        z = building['elevation']
        far = building_mesh(building, z, COLORS, False)
        near = building_mesh(building, z, COLORS, True)
        self.assertGreater(len(near.f), len(far.f))
        labels = {label for label, _, _ in near.parts}
        self.assertIn('设计院北翼柱廊、入口与铭牌', labels)
        corner = (-476.7, -787.4)
        for label, start, end in near.parts:
            if label != '设计院北翼柱廊、入口与铭牌':
                continue
            near_plates = [
                near.v[i]
                for i in range(start, end)
                if math.dist(near.v[i][:2], corner) < 2.2 and near.v[i][2] < z + 3.0
            ]
            self.assertGreater(len(near_plates), 200)
        for label, start, end in far.parts:
            if label != '设计院北翼柱廊、入口与铭牌':
                continue
            far_plates = [
                far.v[i]
                for i in range(start, end)
                if math.dist(far.v[i][:2], corner) < 2.2 and far.v[i][2] < z + 3.0
            ]
            self.assertLess(len(far_plates), 200)

    def test_outline_and_identity_are_untouched(self):
        building = catalog_building()
        outline = json.dumps(building['form']['parts'], sort_keys=True)
        facades = json.dumps(building['form']['facades'], sort_keys=True)
        name = building['name']
        building_mesh(building, building['elevation'], COLORS, True)
        self.assertEqual(json.dumps(building['form']['parts'], sort_keys=True), outline)
        # The photographed rules are applied on a copy: the catalogue stays
        # the product of data:prepare, so publishing it adds no generator state.
        self.assertEqual(
            json.dumps(building['form']['facades'], sort_keys=True), facades
        )
        self.assertEqual(building['name'], name)
        self.assertEqual(building['id'], CIVIL)
        self.assertIn(CIVIL, IDS)


if __name__ == '__main__':
    unittest.main()
