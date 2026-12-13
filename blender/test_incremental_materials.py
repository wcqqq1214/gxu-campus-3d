"""Run in Blender: retained generated materials must regain a missing texture."""

import sys
import unittest
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from incremental_materials import base_texture, restore_materials

TEXTURE = ROOT / 'blender/textures/stone.jpg'


class IncrementalMaterialTests(unittest.TestCase):
    def test_retained_plain_material_regains_packed_texture_once(self):
        material = bpy.data.materials.new('retainedPlain')
        material.use_nodes = True
        records = [
            (
                material.name,
                (0.5, 0.5, 0.5, 1.0),
                0.8,
                0.0,
                str(TEXTURE),
            )
        ]

        restored = restore_materials(records)
        self.assertIs(restored[0], material)
        self.assertEqual(Path(base_texture(material)).name, 'stone.jpg')
        shader = material.node_tree.nodes['Principled BSDF']
        images = [link.from_node for link in shader.inputs['Base Color'].links]
        self.assertEqual(len(images), 1)
        self.assertIsNotNone(images[0].image.packed_file)

        restore_materials(records)
        images = [link.from_node for link in shader.inputs['Base Color'].links]
        self.assertEqual(len(images), 1)


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(IncrementalMaterialTests)
    )
    if not result.wasSuccessful():
        raise SystemExit(1)
