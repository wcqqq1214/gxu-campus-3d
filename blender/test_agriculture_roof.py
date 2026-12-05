"""The waterproof layer of the agriculture west roof must not stack on its slab."""

import unittest

from campus_offices.agriculture import covered_slabs
from geometry import Mesh

SLAB = [(0, 0, 13.2), (4, 0, 13.2), (4, 3, 13.2), (0, 3, 13.2)]


def layered(dz, outline=SLAB):
    """A slab with a layer of the given outline laid dz above it."""
    mesh = Mesh()
    mesh.face(SLAB, 0)
    mesh.face([(x, y, z + dz) for x, y, z in outline], 1)
    return mesh


class CoveredSlabsTests(unittest.TestCase):
    def test_slab_under_a_layer_of_the_same_outline_is_dropped(self):
        mesh = layered(0.035)
        self.assertEqual(covered_slabs(mesh, 1, 0), {mesh.f[0]})

    def test_partly_covered_slab_keeps_both_finishes(self):
        inset = [(1, 1, 13.2), (3, 1, 13.2), (3, 2, 13.2), (1, 2, 13.2)]
        self.assertEqual(covered_slabs(layered(0.035, inset), 1, 0), set())

    def test_layer_beyond_reach_keeps_both_finishes(self):
        self.assertEqual(covered_slabs(layered(0.2), 1, 0), set())

    def test_layer_below_the_slab_keeps_both_finishes(self):
        self.assertEqual(covered_slabs(layered(-0.035), 1, 0), set())
