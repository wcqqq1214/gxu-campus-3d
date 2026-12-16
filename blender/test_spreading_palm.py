"""The wide palm must have a continuous trunk up to the bases of its fronds."""

import math
import unittest
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

from vegetation import spreading_palm

ROOT = Path(__file__).resolve().parents[1]


class PalmGeometry(unittest.TestCase):
    def check_trunk(self, vertices, polygons):
        tree = BVHTree.FromPolygons(vertices, polygons)
        # Previously the trunk ended at 5 m and the fronds began above 6 m.
        for step in range(1, 124):
            height = step * 0.05
            hit = tree.ray_cast((0, 0, height), (1, 0, 0), 0.28)[0]
            self.assertIsNotNone(hit, f'Missing shaft at {height:.2f} m')
        self.assertLess(max(math.hypot(x, y) for x, y, _ in vertices), 4.1)

    def test_templates(self):
        materials = {
            key: i
            for i, key in enumerate(['bark', 'palmStem', 'leaf', 'leaf2', 'leaf3'])
        }
        for detail in [False, True]:
            with self.subTest(detail=detail):
                mesh = spreading_palm(materials, detail)
                self.check_trunk(mesh.v, mesh.f)

    def test_decoded_templates(self):
        for name in ['trees.glb', 'trees-near.glb']:
            with self.subTest(asset=name):
                bpy.ops.wm.read_factory_settings(use_empty=True)
                bpy.ops.import_scene.gltf(filepath=str(ROOT / 'public/models' / name))
                palm = next(
                    o for o in bpy.context.scene.objects if o.get('template') == 2
                )
                self.check_trunk(
                    [palm.matrix_world @ v.co for v in palm.data.vertices],
                    [tuple(p.vertices) for p in palm.data.polygons],
                )
