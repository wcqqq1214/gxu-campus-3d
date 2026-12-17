"""Regress the west elevation against the placed college, in metres."""

import json
import math
import unittest
from pathlib import Path

from agriculture_wing import agriculture_wing


class AgricultureWingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(__file__).resolve().parents[1] / 'public/data/buildings.json'
        b = next(
            x for x in json.loads(source.read_text()) if x['id'] == 'way/759185166'
        )
        cls.base = b['elevation']
        ring = b['polygons'][0][0]
        cls.start, cls.end = ring[15], ring[14]
        cls.split = math.dist(
            cls.start,
            next(
                f['start']
                for f in b['form']['facades']
                if f['edge'] == 14 and f['part'] == 'west-four-storeys'
            ),
        )
        meshes = agriculture_wing(None, b, lambda x, y: cls.base - 0.8)
        cls.tile = next(
            mesh for key, _, mesh, *_ in meshes if key == 'agriculture-tile'
        )

    def test_tiled_returns_stop_at_the_correct_parapet(self):
        length = math.dist(self.start, self.end)
        dx, dy = ((b - a) / length for a, b in zip(self.start, self.end))
        high, low = [], []
        for x, y, z in self.tile.v:
            station = (x - self.start[0]) * dx + (y - self.start[1]) * dy
            self.assertGreaterEqual(station, -1e-6)
            self.assertLessEqual(station, length + 1e-6)
            (high if station <= self.split + 1e-6 else low).append(z - self.base)
        self.assertAlmostEqual(max(high), 13.2)
        self.assertAlmostEqual(max(low), 9.9)

    def test_recesses_retain_the_same_tile_pitch_as_the_wall(self):
        for i, face in enumerate(self.tile.f):
            uv = self.tile.face_uvs[i]
            for j, index in enumerate(face):
                span = math.dist(self.tile.v[face[j - 1]], self.tile.v[index])
                self.assertGreater(span, 0.001)
                self.assertAlmostEqual(span, 0.72 * math.dist(uv[j - 1], uv[j]))
