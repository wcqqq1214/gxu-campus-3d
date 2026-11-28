import unittest

from geometry import Mesh
from roof_finishes import repair_roof


def signed_area(points):
    return (
        sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1]))
        / 2
    )


class RoofFinishTests(unittest.TestCase):
    def test_partial_overlap_keeps_winding_uvs_and_editable_parts(self):
        # A reversed soffit and its tiled UVs remain visible around an inset deck.
        source = Mesh()
        soffit = Mesh()
        box = [(0, 0, 8.8), (0, 4, 8.8), (4, 4, 8.8), (4, 0, 8.8)]
        soffit.face(box, 0, [(x / 2, y / 4) for x, y, _ in box])
        source.add_part('Soffit', soffit)
        deck = Mesh()
        deck.face([(1, 1, 8.8), (3, 1, 8.8), (3, 3, 8.8), (1, 3, 8.8)], 1)
        source.add_part('Deck', deck)
        source.f.reverse()
        source.m.reverse()
        source.face_uvs[1] = source.face_uvs.pop(0)
        result = repair_roof(
            source, 'student-center', 0, 20, {'white': 0, 'cafeWarmDeck': 1}
        )
        areas = [0, 0]
        for i, (face, mat) in enumerate(zip(result.f, result.m)):
            points = [result.v[k] for k in face]
            areas[mat] += signed_area(points)
            _, start, end = result.parts[mat]
            self.assertTrue(all(start <= k < end for k in face))
            if mat == 0:
                for (u, v), (x, y, z) in zip(result.face_uvs[i], points):
                    self.assertAlmostEqual(u, x / 2)
                    self.assertAlmostEqual(v, y / 4)
                    self.assertAlmostEqual(z, 8.8)
        self.assertAlmostEqual(areas[0], -12)
        self.assertAlmostEqual(areas[1], 4)

    def test_parallel_but_separate_roofs_remain_intact(self):
        mesh = Mesh()
        for height, mat in [(8.8, 0), (8.86, 1)]:
            mesh.face([(0, 0, height), (2, 0, height), (0, 2, height)], mat)
        self.assertIs(
            mesh,
            repair_roof(mesh, 'student-center', 0, 20, {'white': 0, 'cafeWarmDeck': 1}),
        )
