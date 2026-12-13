"""The faculty towers must tile every wall with a single finish in both LODs."""

import json
import math
import unittest
from pathlib import Path

from mathutils import Vector

from east_north_buildings import HEADHOUSE, HEADHOUSE_CLEARANCE, build, fit_headhouse

ROOT = Path(__file__).resolve().parents[1]
COLORS = {'red': 0, 'white': 1, 'slate': 2, 'stone': 3, 'glass': 4, 'paleRoof': 5}
WALL_FINISHES = {0, 1, 2, 3, 4}
# Sill plates and parapets stand proud of the wall; a finish closer than this
# z-fights with the wall once the far view can no longer resolve it.
RELIEF = 0.2


def quad_area(points):
    return sum(
        (points[i] - points[0]).cross(points[i + 1] - points[0]).length / 2
        for i in (1, 2)
    )


class FacultyTowerWalls(unittest.TestCase):
    def test_walls_carry_one_finish_per_point_at_both_lods(self):
        buildings = json.loads((ROOT / 'public/data/buildings.json').read_text())
        towers = [b for b in buildings if b['id'].startswith('east-north/faculty-')]
        self.assertEqual(len(towers), 7)
        for tower in towers:
            ring = tower['polygons'][0][0]
            walls = []
            for a, end in zip(ring, ring[1:]):
                along = Vector((end[0] - a[0], end[1] - a[1], 0))
                length = along.length
                walls.append(
                    (
                        Vector((a[0], a[1], 0)),
                        along / length,
                        Vector((along.y, -along.x, 0)) / length,
                        length,
                    )
                )
            for detail in (False, True):
                with self.subTest(tower=tower['id'], detail=detail):
                    mesh = build(tower, 0, COLORS, detail)
                    covered = [0.0] * len(walls)
                    for face, material in zip(mesh.f, mesh.m):
                        if material not in WALL_FINISHES:
                            continue
                        points = [Vector(mesh.v[i]) for i in face]
                        normal = (points[1] - points[0]).cross(points[2] - points[0])
                        self.assertGreater(normal.length, 1e-9)
                        normal.normalize()
                        for index, (origin, along, outward, length) in enumerate(walls):
                            if normal.dot(outward) < 1 - 1e-5:
                                continue
                            runs = [(p - origin).dot(along) for p in points]
                            if min(runs) < -1e-3 or max(runs) > length + 1e-3:
                                continue
                            offsets = [(p - origin).dot(outward) for p in points]
                            if max(abs(o) for o in offsets) < 1e-3:
                                covered[index] += quad_area(points)
                            elif min(offsets) > 1e-3:
                                # A parallel wall further out is not a finish of this one.
                                self.assertGreater(
                                    min(offsets),
                                    RELIEF,
                                    f'{tower["id"]}: finish drawn {min(offsets):.3f} m '
                                    'in front of its wall',
                                )
                    for (origin, along, outward, length), area in zip(walls, covered):
                        self.assertAlmostEqual(
                            area, length * tower['height'], delta=0.01
                        )

    def test_entrance_sill_band_is_stone_in_every_bay(self):
        """The sill course of the entrance storey lies below the core strip,
        so the bay strips find it among the courses before the wall courses."""
        buildings = json.loads((ROOT / 'public/data/buildings.json').read_text())
        towers = [b for b in buildings if b['id'].startswith('east-north/faculty-')]
        self.assertEqual(len(towers), 7)
        for tower in towers:
            with self.subTest(tower=tower['id']):
                mesh = build(tower, 0, COLORS, True)
                band = [
                    face
                    for face, material in zip(mesh.f, mesh.m)
                    if material == COLORS['stone']
                    and all(0.25 - 1e-6 <= mesh.v[i][2] <= 0.48 + 1e-6 for i in face)
                ]
                ring = tower['polygons'][0][0]
                bays = sum(
                    max(1, round(math.dist(a, end) / 3.3))
                    for a, end in zip(ring, ring[1:])
                    if math.dist(a, end) >= 5
                )
                self.assertGreater(bays, 0)
                self.assertEqual(len(band), bays)


def segment_distance(p, a, b):
    """Distance from the point p to the segment a-b, in plain floats: mathutils
    vectors are single precision, which is too coarse for metres at this offset."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = dx * dx + dy * dy
    if not length:
        return math.hypot(p[0] - a[0], p[1] - a[1])
    t = min(1.0, max(0.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / length))
    return math.hypot(a[0] + dx * t - p[0], a[1] + dy * t - p[1])


def inside(p, ring):
    crossings = 0
    for a, end in zip(ring, ring[1:]):
        if (a[1] > p[1]) != (end[1] > p[1]):
            x = a[0] + (p[1] - a[1]) * (end[0] - a[0]) / (end[1] - a[1])
            crossings += x > p[0]
    return crossings % 2 == 1


class RoofHeadhouse(unittest.TestCase):
    def assert_fits(self, ring, centre, ux, uy):
        """The fitted box lies inside the ring, clear of every wall."""
        self.assertTrue(inside(centre, ring))
        extents = fit_headhouse(ring, centre, ux, uy)
        length, depth = sum(extents['u']), sum(extents['v'])
        self.assertLessEqual(length, HEADHOUSE[0])
        self.assertLessEqual(depth, HEADHOUSE[1])
        self.assertGreater(length, 2.0)
        self.assertGreater(depth, 2.0)
        corners = [
            (
                centre[0] + su * ux - sv * uy,
                centre[1] + su * uy + sv * ux,
            )
            for su, sv in (
                (-extents['u'][0], -extents['v'][0]),
                (extents['u'][1], -extents['v'][0]),
                (extents['u'][1], extents['v'][1]),
                (-extents['u'][0], extents['v'][1]),
            )
        ]
        steps = 400
        perimeter = []
        for i in range(4):
            a, end = corners[i], corners[(i + 1) % 4]
            perimeter += [
                (
                    a[0] + (end[0] - a[0]) * k / steps,
                    a[1] + (end[1] - a[1]) * k / steps,
                )
                for k in range(steps + 1)
            ]
        for point in perimeter:
            self.assertTrue(
                inside(point, ring), f'headhouse leaves the footprint at {point}'
            )
            for a, end in zip(ring, ring[1:]):
                self.assertGreaterEqual(
                    segment_distance(point, a, end),
                    HEADHOUSE_CLEARANCE - 1e-6,
                    f'headhouse runs beside the wall {a}-{end}',
                )
        return length, depth

    def test_headhouse_fits_the_core_of_every_tower(self):
        buildings = json.loads((ROOT / 'public/data/buildings.json').read_text())
        towers = [b for b in buildings if b['id'].startswith('east-north/faculty-')]
        self.assertEqual(len(towers), 7)
        for tower in towers:
            ring = tower['polygons'][0][0]
            a, end = max(zip(ring, ring[1:]), key=lambda pair: math.dist(*pair))
            rot = math.atan2(end[1] - a[1], end[0] - a[0])
            with self.subTest(tower=tower['id']):
                length, depth = self.assert_fits(
                    ring, tower['center'], math.cos(rot), math.sin(rot)
                )
                # The core between the wings is narrower than the nominal length.
                self.assertLess(length, HEADHOUSE[0])

    def test_headhouse_keeps_its_size_on_a_roof_that_is_wide_enough(self):
        ring = [(0, 0), (20, 0), (20, 20), (0, 20), (0, 0)]
        self.assertEqual(self.assert_fits(ring, (10, 10), 1, 0), HEADHOUSE)

    def test_headhouse_fits_a_ring_that_repeats_a_vertex(self):
        # The repeated vertex leaves a wall of no length.
        ring = [(0, 0), (20, 0), (20, 0), (20, 20), (0, 20), (0, 0)]
        self.assertEqual(self.assert_fits(ring, (10, 10), 1, 0), HEADHOUSE)

    def test_headhouse_is_drawn_in_from_an_overhanging_core(self):
        # Wings 20 m wide on a core 7 m wide, with the headhouse turned along the wings.
        ring = [
            (0, 0),
            (20, 0),
            (20, 7),
            (13.5, 7),
            (13.5, 12),
            (20, 12),
            (20, 19),
            (0, 19),
            (0, 12),
            (6.5, 12),
            (6.5, 7),
            (0, 7),
            (0, 0),
        ]
        length, depth = self.assert_fits(ring, (10, 9.5), 1, 0)
        self.assertAlmostEqual(length, 7 - 2 * HEADHOUSE_CLEARANCE, delta=0.05)
        self.assertEqual(depth, HEADHOUSE[1])

    def test_headhouse_fits_a_core_with_a_notched_corner(self):
        ring = [
            (0, 0),
            (20, 0),
            (20, 7),
            (13.5, 7),
            (13.5, 10),
            (11.5, 10),
            (11.5, 12),
            (20, 12),
            (20, 19),
            (0, 19),
            (0, 12),
            (6.5, 12),
            (6.5, 7),
            (0, 7),
            (0, 0),
        ]
        self.assert_fits(ring, (10, 9.5), 1, 0)

    def test_headhouse_of_an_off_centre_core_keeps_clear_of_the_wing(self):
        # The centre sits nearer the west wall of the core than the east one.
        ring = [
            (0, 0),
            (20, 0),
            (20, 7),
            (14.5, 7),
            (14.5, 12),
            (20, 12),
            (20, 19),
            (0, 19),
            (0, 12),
            (6.5, 12),
            (6.5, 7),
            (0, 7),
            (0, 0),
        ]
        length, depth = self.assert_fits(ring, (10, 9.5), 1, 0)
        self.assertAlmostEqual(length, 8 - 2 * HEADHOUSE_CLEARANCE, delta=0.05)
        self.assertEqual(depth, HEADHOUSE[1])
