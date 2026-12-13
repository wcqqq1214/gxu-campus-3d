"""Glazing panels must stay clear of the wall behind them in both LODs."""

import unittest

from facade_panels import (
    NEAR_BAR_BACK,
    NEAR_PANE_BACK,
    NEAR_PANE_FRONT,
    PANE_RELIEF,
    add_panels,
)
from geometry import Mesh

COLORS = {'glass': 0, 'dark': 1, 'white': 2, 'pink': 3}


def facade(panel, normal=(0, -1)):
    return {
        'start': [0, 0],
        'end': [8, 0],
        'normal': list(normal),
        'rule': {'panels': [panel]},
    }


WINDOW = {
    'id': 'window',
    'type': 'glazing',
    'from': 0.25,
    'to': 0.75,
    'bottom': 1.0,
    'top': 2.9,
    'columns': 3,
    'rows': 2,
    'rowFractions': [0.72],
    'frameWidth': 0.06,
    'depth': 0.1,
}

ROUND = {**WINDOW, 'id': 'rose', 'type': 'round-window-wall', 'columns': 1, 'rows': 1}


def build(panel, detail, normal=(0, -1)):
    mesh = Mesh()
    add_panels(mesh, facade(panel, normal), 5.0, COLORS, detail)
    return mesh


def faces(mesh):
    return [([mesh.v[i] for i in face], mat) for face, mat in zip(mesh.f, mesh.m)]


def depths(mesh, material):
    """Distances in front of the wall, which is the plane y = 0."""
    return sorted(
        {
            round(-y, 6)
            for points, mat in faces(mesh)
            if mat == material
            for _, y, _ in points
        }
    )


def outward(points, normal):
    """Signed area of the face along the facade normal, positive when it faces out."""
    a, b, c = points[0], points[1], points[2]
    cross = (
        (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]),
        (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]),
        (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]),
    )
    return cross[0] * normal[0] + cross[1] * normal[1]


class FarLodPanels(unittest.TestCase):
    def test_window_is_one_pane_clear_of_the_wall(self):
        mesh = build(WINDOW, detail=False)
        self.assertEqual(len(mesh.f), 1)
        points, material = faces(mesh)[0]
        self.assertEqual(material, COLORS['glass'])
        self.assertEqual(len(points), 4)
        # The wall is the plane y = 0; every corner stands PANE_RELIEF in front.
        for x, y, z in points:
            self.assertAlmostEqual(-y, PANE_RELIEF)
        self.assertEqual(
            sorted((round(x, 6), round(z, 6)) for x, _, z in points),
            [(2.0, 6.0), (2.0, 7.9), (6.0, 6.0), (6.0, 7.9)],
        )

    def test_window_pane_faces_outwards_on_either_side_of_the_wall(self):
        for normal in ((0, -1), (0, 1)):
            with self.subTest(normal=normal):
                points, _ = faces(build(WINDOW, detail=False, normal=normal))[0]
                self.assertGreater(outward(points, normal), 0)

    def test_lattice_is_one_dark_pane(self):
        mesh = build({**WINDOW, 'type': 'lattice'}, detail=False)
        self.assertEqual([mat for _, mat in faces(mesh)], [COLORS['dark']])

    def test_solid_panel_keeps_its_box(self):
        solid = {**WINDOW, 'type': 'solid', 'finish': 'pink', 'depth': 0.1}
        for detail in (False, True):
            with self.subTest(detail=detail):
                self.assertEqual(len(build(solid, detail).f), 6)


class NearLodPanels(unittest.TestCase):
    def test_window_keeps_its_bars_and_pane_box(self):
        mesh = build(WINDOW, detail=True)
        self.assertEqual(sum(mat == COLORS['glass'] for _, mat in faces(mesh)), 6)
        bars = [points for points, mat in faces(mesh) if mat == COLORS['white']]
        # Four frame bars, two mullions and a transom, six faces each.
        self.assertEqual(len(bars), 42)
        # The pane clears the wall like a far-LOD pane, and the bars stand in
        # front of the pane.
        self.assertEqual(
            depths(mesh, COLORS['glass']), [NEAR_PANE_BACK, NEAR_PANE_FRONT]
        )
        self.assertEqual(depths(mesh, COLORS['white']), [NEAR_BAR_BACK, 0.24])
        self.assertGreaterEqual(NEAR_PANE_BACK, PANE_RELIEF)


class RoundWindowWall(unittest.TestCase):
    def build(self):
        # A rectangle with one square hole. The hole is wound clockwise.
        rings = [
            [(0, 0), (4, 0), (4, 2), (0, 2)],
            [(1, 0.5), (1, 1.5), (2, 1.5), (2, 0.5)],
        ]
        triangles = [
            (0, 1, 7),
            (0, 7, 4),
            (1, 2, 6),
            (1, 6, 7),
            (2, 3, 5),
            (2, 5, 6),
            (3, 0, 4),
            (3, 4, 5),
        ]
        f = facade(ROUND)
        f['roundWindowWalls'] = {
            'rose': {
                'rings': rings,
                'triangles': [i for triangle in triangles for i in triangle],
            }
        }
        mesh = Mesh()
        add_panels(mesh, f, 5.0, COLORS, True)
        return mesh

    def test_glass_clears_the_wall_inside_the_tracery(self):
        mesh = self.build()
        glass = depths(mesh, COLORS['glass'])
        tracery = depths(mesh, COLORS['white'])
        self.assertGreaterEqual(min(glass), PANE_RELIEF - 0.02)
        self.assertLess(max(glass), max(tracery))
        self.assertGreater(min(glass), min(tracery))
