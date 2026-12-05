"""Near-chunk re-encoding must leave signs and sampled materials untouched."""

import unittest
from unittest import mock

import college_chunk_budget as budget


class NearPassTests(unittest.TestCase):
    def test_near_pass_retains_signs_and_sampled_materials(self):
        materials = [
            {'name': 'shawLetterEdges'},
            {
                'name': 'tile',
                'pbrMetallicRoughness': {'baseColorTexture': {'index': 0}},
            },
            {'name': 'custom', 'extensions': {'VENDOR_finish': {}}},
        ]
        parts = [
            {
                'material': index,
                'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2},
                'extensions': {budget.DRACO: {'bufferView': 0}},
            }
            for index in range(len(materials))
        ]
        doc = {
            'materials': materials,
            'bufferViews': [{'byteLength': 512}],
            'meshes': [{'primitives': parts}],
        }
        with mock.patch.object(budget, 'decode', side_effect=AssertionError):
            self.assertEqual(
                budget.optimize_node(doc, bytearray(512), {'mesh': 0}, False), []
            )
        self.assertEqual(doc['meshes'][0]['primitives'], parts)
