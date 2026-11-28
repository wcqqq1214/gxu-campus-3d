import json
import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import bpy
from mathutils import Vector

from geometry import MATERIALS, material
from north_public_gate import TEXTURES, build

DATA = Path(__file__).resolve().parents[1] / 'public/data'


class NorthPublicGateTest(unittest.TestCase):
    def setUp(self):
        self.colors = {
            name: material(name, (0.5, 0.5, 0.5))
            for name in (
                'stone',
                'dark',
                'metal',
                'curb',
                'roadYellow',
                'paleRoof',
                'fenceIron',
                'white',
                'courtOrange',
            )
        }
        self.gate = next(
            g
            for g in json.loads((DATA / 'landmarks.json').read_text())
            if g['id'] == 'north-public-gate'
        )

    def test_opening_and_wings_follow_the_street_fence(self):
        gate = self.gate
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
                self.colors,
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
                elif name.endswith('石柱'):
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

    def test_booth_sits_on_the_central_island_in_both_lods(self):
        gate = self.gate
        roads = json.loads((DATA / 'geography.geojson').read_text())['features']
        road = next(r for r in roads if r['id'] == gate['positionRoad'])
        (lon0, lat0), (lon1, lat1) = road['geometry']['coordinates']
        dx = (lon1 - lon0) * math.cos(math.radians(lat0))
        dy = lat1 - lat0
        length = math.hypot(dx, dy)
        x, y = gate['center']
        for detail in (True, False):
            mesh = build(gate, None, gate['elevation'], self.colors, detail)
            ((start, end),) = [
                (s, e) for name, s, e in mesh.parts if name == '中央保安亭与分隔岛'
            ]
            points = mesh.v[start:end]
            offsets = [((px - x) * dy - (py - y) * dx) / length for px, py, _ in points]
            depths = [((px - x) * dx + (py - y) * dy) / length for px, py, _ in points]
            self.assertLess(max(map(abs, offsets)), 1.05)
            self.assertGreater(min(depths), 5.5)
            self.assertLess(max(depths), 11.9)
            self.assertAlmostEqual(
                max(p[2] for p in points), gate['elevation'] + gate['height'], places=2
            )
            xmin, ymin, xmax, ymax = gate['bounds']
            self.assertTrue(
                all(xmin <= px <= xmax and ymin <= py <= ymax for px, py, _ in points)
            )

    def test_equipment_feet_follow_the_island_surface(self):
        mesh = build(self.gate, None, 0, self.colors, True)
        (curb,) = [f for f, m in zip(mesh.f, mesh.m) if m == self.colors['curb']]
        a, b, c = (Vector(mesh.v[i]) for i in curb[:3])
        normal = (b - a).cross(c - a).normalized()
        # Find the four side-wall feet independently of the cabin transform.
        # The only tall, narrow metal upright on the island is the entrance signpost.
        for name in ('metal', 'courtOrange'):
            feet = set()
            for f, m in zip(mesh.f, mesh.m):
                if m != self.colors[name] or len(f) != 4:
                    continue
                points = [mesh.v[i] for i in f]
                low, high = min(p[2] for p in points), max(p[2] for p in points)
                if not (high - low > (1.7 if name == 'metal' else 1.0)):
                    continue
                feet.update(p for p in points if p[2] < (low + high) / 2)
            self.assertEqual(len(feet), 4, name)
            for foot in feet:
                self.assertAlmostEqual(
                    (Vector(foot) - a).dot(normal), 0, places=4, msg=name
                )

    def test_saved_gate_refreshes_both_packed_textures(self):
        gate = self.gate
        for label, detail in (('北门近景', True), ('北门远景', False)):
            build(gate, None, 0, self.colors, detail).object(
                label, bpy.context.scene.collection, {}
            )
        with TemporaryDirectory() as folder:
            folder = Path(folder)
            scene = str(folder / 'north-gate.blend')
            bpy.ops.wm.save_as_mainfile(filepath=scene)
            bpy.ops.wm.open_mainfile(filepath=scene)
            MATERIALS[:] = list(bpy.data.materials)
            colors = {mat.name: i for i, mat in enumerate(MATERIALS)}
            replacements = {
                'northGateSigns': ('north-gate-signs.png', 'arts-court-pavers.png'),
                'northGateSandstone': ('north-gate-sandstone.jpg', 'asphalt.jpg'),
            }
            for filename, alternate in replacements.values():
                (folder / filename).write_bytes((TEXTURES / alternate).read_bytes())
            with patch('north_public_gate.TEXTURES', folder):
                for _ in range(2):
                    build(gate, None, 0, colors, True)
                    for name, (filename, _) in replacements.items():
                        shader = MATERIALS[colors[name]].node_tree.nodes.get(
                            'Principled BSDF'
                        )
                        image = shader.inputs['Base Color'].links[0].from_node.image
                        self.assertEqual(
                            image.packed_file.data,
                            (folder / filename).read_bytes(),
                            name,
                        )
