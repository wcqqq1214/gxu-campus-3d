"""Retain coincident triangle corners in the last over-budget chunk retry."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

import college_chunk_budget as budget
from campus_draco import decode, encode
from preserve_glb_geometry import pack_glb


class ChunkRetryTests(unittest.TestCase):
    def test_coincident_indices_keep_winding_multiplicity_and_hard_normals(self):
        attrs = {
            'POSITION': np.array(
                [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 0], [0, 0, 0]],
                dtype=np.float32,
            ),
            'NORMAL': np.array([[0, 0, 1]] * 4 + [[0, 1, 0]], dtype=np.float32),
        }
        faces = np.array([[0, 1, 2], [4, 2, 1], [0, 3, 1], [0, 3, 1]], dtype=np.uint32)
        for far, pos, norm in [(True, 15, 6), (False, 16, 10)]:
            with self.subTest(far=far):
                original, ids, _, count = encode(
                    attrs, faces, pos=pos, norm=norm, uv=12
                )
                self.assertEqual(count, faces.size)
                source, triangles = decode(original, ids)
                self.assertIsNone(
                    budget.encode_faces(source, triangles, flat=False, far=far)
                )
                result = budget.encode_faces(
                    source, triangles, flat=False, far=far, preserve_collapsed=True
                )
                self.assertIsNotNone(result)
                blob, ids, _, count, _ = result
                decoded, actual = decode(blob, ids)
                self.assertEqual(count, triangles.size)
                self.assertIsNotNone(
                    budget.certify(source, triangles, decoded, actual, exact=True)
                )

    def test_near_retry_retains_signs_and_sampled_materials(self):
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
                budget.optimize_node(
                    doc, bytearray(512), {'mesh': 0}, False, preserve_collapsed=True
                ),
                [],
            )
        self.assertEqual(doc['meshes'][0]['primitives'], parts)

    def test_far_chunk_below_limit_preserves_original_bytes(self):
        doc = {
            'asset': {'version': '2.0'},
            'buffers': [{'byteLength': 4}],
            'bufferViews': [{'buffer': 0, 'byteLength': 4}],
            'nodes': [{'name': 'chunk-n2-n3', 'mesh': 0}],
            'meshes': [
                {'primitives': [{'extensions': {budget.DRACO: {'bufferView': 0}}}]}
            ],
        }
        raw = pack_glb(doc, bytes(4))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'base.glb'
            path.write_bytes(raw)
            with mock.patch.object(budget, 'optimize_node', side_effect=AssertionError):
                self.assertEqual(budget.optimize_export(path), {})
            self.assertEqual(path.read_bytes(), raw)
