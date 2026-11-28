import json
import math
import unittest
from pathlib import Path

from north_public_gate import build

DATA = Path(__file__).resolve().parents[1] / 'public/data'


class NorthPublicGateTest(unittest.TestCase):
    def test_opening_and_wings_follow_the_street_fence(self):
        places = json.loads((DATA / 'landmarks.json').read_text())
        gate = next(p for p in places if p['id'] == 'north-public-gate')
        x, y = gate['center']
        roads = json.loads((DATA / 'geography.geojson').read_text())['features']
        approach = next(r for r in roads if r['id'] == gate['positionRoad'])
        (lon0, lat0), (lon1, lat1) = approach['geometry']['coordinates']
        lon, lat = gate['lonLat']
        axis_lon = lon0 + (lon1 - lon0) * (lat - lat0) / (lat1 - lat0)
        self.assertAlmostEqual(lon, axis_lon, places=7)

        infra = json.loads((DATA / 'infrastructure.json').read_text())
        street = next(c for c in infra['chunks'] if c['id'] == 'infra-road-04')
        fence = [
            (px - uy * (s[3] + 0.7), py + ux * (s[3] + 0.7))
            for (px, py, _), (ux, uy), s, enabled in zip(
                street['path'], street['frames'], street['sections'], street['fence']
            )
            if enabled[1]
        ]
        west, east = [
            min(
                (p for p in fence if (p[0] - x) * side > 0),
                key=lambda p: math.dist(p, (x, y)),
            )
            for side in (-1, 1)
        ]
        length = math.dist(west, east)
        tx, ty = ((east[i] - west[i]) / length for i in (0, 1))
        for detail in (True, False):
            mesh = build(
                gate,
                None,
                gate['elevation'],
                {'stone': 0, 'stoneCool': 1, 'dark': 2},
                detail,
            )
            caps = []
            for name, start, end in mesh.parts:
                points = mesh.v[start:end]
                if name.endswith('短墙'):
                    join = west if name.startswith('西') else east
                    self.assertLess(
                        min(math.dist(p[:2], join) for p in points), 0.4, name
                    )
                else:
                    top = max(p[2] for p in points)
                    corners = {p[:2] for p in points if p[2] == top}
                    self.assertEqual(len(corners), 4, name)
                    cx, cy = (sum(p[i] for p in corners) / 4 for i in (0, 1))
                    self.assertLess(
                        abs((cx - west[0]) * ty - (cy - west[1]) * tx), 0.01
                    )
                    caps.append((cx, cy))
            self.assertAlmostEqual(math.dist(*caps), 11.7, places=2)
            midpoint = tuple((a + b) / 2 for a, b in zip(*caps))
            self.assertLess(math.dist(midpoint, (x, y)), 0.01)
