"""Run in Blender: the east frontage piers must be bedded in the sloping alley ground."""

import json
import sys
import unittest
from pathlib import Path

from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
sys.path.insert(0, str(ROOT / 'scripts'))
from landmarks import landmark
from terrain_elevation import make_elevation

NORTH = -750.40
# Colonnade piers and the corner pier, measured in front of the east wall line
# where no window frame or mullion reaches, and the two glazed-core piers,
# measured inside the recess.
OFFSETS = (
    (0.27, -42.6, -16.8, 0.05),
    (-1.0, -11.9, -11.9, 1.0),
    (-1.0, -16.4, -16.4, 1.0),
)


class ComputerCollegeGeometry(unittest.TestCase):
    def test_east_piers_reach_the_alley_ground_in_both_lods(self):
        l = next(
            x
            for x in json.loads((ROOT / 'public/data/landmarks.json').read_text())
            if x['id'] == 'computer'
        )
        b = next(
            x
            for x in json.loads((ROOT / 'public/data/buildings.json').read_text())
            if x['id'] == l['osmId']
        )
        soil = make_elevation(
            json.loads((ROOT / 'public/data/terrain.json').read_text())
        )
        c = {
            k: i
            for i, k in enumerate(
                [
                    'drainStone',
                    'gateJoint',
                    'gateStone',
                    'gateTrim',
                    'glass',
                    'huicuiFrame',
                    'libraryMullion',
                    'libraryStone',
                    'metal',
                    'paleRoof',
                    'pink',
                    'red',
                    'residenceGlass',
                    'residencePodium',
                    'tenWall',
                    'timeLetter',
                    'wallStone',
                ]
            )
        }
        ring = b['polygons'][0][0]
        ne, se = next(
            (a, d)
            for a, d in zip(ring, ring[1:])
            if min(a[0], d[0]) > -195 and abs(a[1] - d[1]) > 30
        )

        def east(y):
            return ne[0] + (se[0] - ne[0]) * (y - ne[1]) / (se[1] - ne[1])

        z = b['elevation']
        for detail in (False, True):
            with self.subTest(detail=detail):
                mesh = landmark(l, b, z, c, detail)
                tree = BVHTree.FromPolygons(mesh.v, mesh.f)
                hits = []
                for offset, y0, y1, step in OFFSETS:
                    n = round((y1 - y0) / step)
                    for i in range(n + 1):
                        y = NORTH + y0 + i * step
                        x = east(y) + offset
                        hit = tree.ray_cast((x, y, z + 5.0), (0, 0, -1))[0]
                        if hit is not None:
                            hits.append((hit.z, soil(x, y)))
                # Eight colonnade piers and the corner pier, sampled every 5 cm.
                self.assertGreaterEqual(len(hits), 115)
                for hit_z, ground in hits:
                    self.assertLessEqual(hit_z, ground)


if __name__ == '__main__':
    unittest.main(argv=[sys.argv[0]])
