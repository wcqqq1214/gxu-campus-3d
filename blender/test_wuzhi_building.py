"""物理资治楼 rebuilt façades: piers stay clear of windows, and the wing sign reads from outside."""

import json
import unittest
from collections import Counter
from pathlib import Path

from facade_bands import frame
from generic_buildings import ordinary_building
from geometry import material
from wuzhi_building import (
    CANOPY,
    EDGES,
    edge_panels,
    layout,
    sign_triangles,
    window_rect,
)

CATALOG = json.loads(
    (Path(__file__).resolve().parent.parent / 'public/data/buildings.json').read_text(
        'utf-8'
    )
)
BUILDING = next(b for b in CATALOG if b['id'] == 'relation/11564998')
COLORS = {
    name: material(name, (0.5, 0.5, 0.5))
    for name in (
        'stone',
        'pink',
        'white',
        'glass',
        'dark',
        'shadeGlass',
        'paleRoof',
        'red',
        'blueRoof',
        'metal',
    )
}


def duplicate_face_count(mesh):
    """Extra faces with exactly the same corners and material, ignoring winding."""
    faces = Counter(
        (tuple(sorted(mesh.v[i] for i in face)), mat)
        for face, mat in zip(mesh.f, mesh.m)
    )
    return sum(count - 1 for count in faces.values() if count > 1)


def rebuilt_facades():
    for facade in BUILDING['form']['facades']:
        if facade.get('ring', 0) == 0 and facade.get('edge') in EDGES:
            entry = next(
                (
                    e
                    for e in BUILDING['form']['entrances']
                    if e.get('edge') == facade['edge'] and 'attachedPortico' in e
                ),
                None,
            )
            yield facade, entry


class WuzhiFacadeTest(unittest.TestCase):
    def test_complete_building_has_no_duplicate_panel_faces(self):
        # Generic and specialized panels produced 270 near and 2 far duplicates.
        for detail in (True, False):
            with self.subTest(detail=detail):
                mesh = ordinary_building(
                    BUILDING, BUILDING['elevation'], COLORS, detail
                )
                self.assertEqual(duplicate_face_count(mesh), 0)

    def test_piers_do_not_cover_windows(self):
        overlaps = []
        for facade, entry in rebuilt_facades():
            piers, windows = layout(
                {**facade, 'rule': {'panels': edge_panels(facade)}}, entry
            )
            for window in windows:
                s0, s1, z0, z1 = window_rect(*window[:3])
                overlaps += [
                    (facade['edge'], pier, window)
                    for pier in piers
                    if s0 < pier[1] and s1 > pier[0] and z0 < pier[3] and z1 > pier[2]
                ]
        self.assertEqual(overlaps, [])

    def test_sign_reads_left_to_right_from_outside(self):
        facade = next(f for f, _ in rebuilt_facades() if f['edge'] == 8)
        length, u, n, theta, point = frame(facade)
        inward = 0
        centres = {}
        for char, flat in sign_triangles(
            facade, edge_panels(facade)[0], CANOPY[facade['edge']]
        ):
            a, b, c = [(*point(s / length, 0.35), up) for s, up in flat]
            normal = (
                (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]),
                (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]),
            )
            inward += normal[0] * n[0] + normal[1] * n[1] <= 0
            centres.setdefault(char, []).append(
                ((a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3)
            )
        # The observer stands outside, so their right is the façade normal turned clockwise.
        right = (-n[1], n[0])
        order = sorted(
            centres,
            key=lambda char: (
                sum(x * right[0] + y * right[1] for x, y in centres[char])
                / len(centres[char])
            ),
        )
        self.assertEqual((''.join(order), inward), ('物理学院', 0))
