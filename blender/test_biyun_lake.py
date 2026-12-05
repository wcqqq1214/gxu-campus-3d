"""Biyun Lake shore: outward stations, facing revetment, road corridor and water datum."""

import json
import math
import sys
import unittest
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from biyun_lake import (  # noqa: E402
    _pierces,
    balustrade,
    correct_water_level,
    lamp_sites,
    load_config,
    revetment,
    ring_posts,
    split_posts,
    stations,
    trimmed_ring,
)
from geometry import material  # noqa: E402

SQUARE = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
CENTRE = (5.0, 5.0)
FOOTWAYS = ('path', 'footway', 'steps', 'pedestrian')


def lake_surface():
    surfaces = json.loads((ROOT / 'public/data/surfaces.json').read_text())
    return next(s for s in surfaces if s['id'] == load_config()['waterId'])


def carriageway():
    """Plan triangles of the carriageways: the main road layers and road surfaces."""
    roads = json.loads((ROOT / 'public/data/campus-roads.json').read_text())
    vertices, triangles = [], []
    for layer in roads['layers']:
        if layer['material'] in ('asphalt', 'curb'):
            start = len(vertices)
            vertices += [Vector((x, y, 0.0)) for x, y in layer['vertices']]
            triangles += [
                (start + a, start + b, start + c)
                for a, b, c in zip(
                    layer['triangles'][0::3],
                    layer['triangles'][1::3],
                    layer['triangles'][2::3],
                )
            ]
    for index, surface in enumerate(
        json.loads((ROOT / 'public/data/surfaces.json').read_text())
    ):
        if surface['kind'] != 'roads' or surface['tags'].get('highway') in FOOTWAYS:
            continue
        surface = {**surface, **roads['surfaceOverrides'].get(str(index), {})}
        start = len(vertices)
        vertices += [Vector((x, y, 0.0)) for x, y in surface['vertices']]
        triangles += [
            (start + a, start + b, start + c)
            for a, b, c in zip(
                surface['triangles'][0::3],
                surface['triangles'][1::3],
                surface['triangles'][2::3],
            )
        ]
    return BVHTree.FromPolygons(vertices, triangles, all_triangles=True)


def normal_of(points):
    a, b, c = points[:3]
    u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    return (
        u[1] * v[2] - u[2] * v[1],
        u[2] * v[0] - u[0] * v[2],
        u[0] * v[1] - u[1] * v[0],
    )


class BiyunLake(unittest.TestCase):
    def test_stations_point_away_from_the_water(self):
        for (x, y), (nx, ny) in stations(SQUARE, 2.0):
            self.assertGreater((x - CENTRE[0]) * nx + (y - CENTRE[1]) * ny, 0)
            length = (nx * nx + ny * ny) ** 0.5
            self.assertGreaterEqual(length, 1.0)
            self.assertLessEqual(length, 2.0)

    def test_stations_close_the_ring_without_gaps(self):
        points = [p for p, _ in stations(SQUARE, 3.0)]
        self.assertEqual(len(points), 16)
        for a, b in zip(points, points[1:] + points[:1]):
            self.assertLessEqual(max(abs(a[0] - b[0]), abs(a[1] - b[1])), 3.0)

    def test_revetment_faces_out_of_the_stone(self):
        stone = material('test-biyun-stone', (0.7, 0.7, 0.7))
        rows = [
            (
                (x, y, 2.85),
                (x, y, 3.6),
                (x + nx * 0.45, y + ny * 0.45, 3.6),
                (x + nx * 0.45, y + ny * 0.45, 2.8),
                nx,
                ny,
            )
            for (x, y), (nx, ny) in stations(SQUARE, 5.0)
        ]
        mesh = revetment(rows, stone)
        self.assertEqual(len(mesh.f), len(rows) * 3)
        for face, material_id in zip(mesh.f, mesh.m):
            self.assertEqual(material_id, stone)
            points = [mesh.v[i] for i in face]
            normal = normal_of(points)
            if len({p[2] for p in points}) == 1:
                self.assertGreater(normal[2], 0)
                continue
            cx = sum(p[0] for p in points) / 4 - CENTRE[0]
            cy = sum(p[1] for p in points) / 4 - CENTRE[1]
            on_ring = max(abs(cx), abs(cy)) < 5.2
            radial = normal[0] * cx + normal[1] * cy
            self.assertGreater(-radial if on_ring else radial, 0)

    def test_water_level_correction_needs_the_lake(self):
        config = load_config()
        surfaces = [dict(lake_surface(), waterLevel=4.08)]
        correct_water_level(surfaces)
        self.assertEqual(surfaces[0]['waterLevel'], config['waterLevel'])
        with self.assertRaises(ValueError):
            correct_water_level([{'id': 'way/1', 'waterLevel': 1.0}])

    def test_replacement_swaps_the_stretch_between_its_end_vertices(self):
        ring = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
        replace = [[(10.0, 0.0), (8.0, 2.0), (8.0, 8.0), (10.0, 10.0)]]
        self.assertEqual(
            trimmed_ring(ring, replace),
            [
                (0.0, 0.0),
                (10.0, 0.0),
                (8.0, 2.0),
                (8.0, 8.0),
                (10.0, 10.0),
                (0.0, 10.0),
            ],
        )
        with self.assertRaises(ValueError):
            trimmed_ring(ring, [[(10.0, 0.0), (8.0, 2.0), (12.0, 12.0)]])

    def test_water_sheet_follows_the_trimmed_shore(self):
        config = load_config()
        published = lake_surface()
        surfaces = [dict(published)]
        correct_water_level(surfaces)
        water = surfaces[0]
        self.assertEqual(
            water['vertices'],
            trimmed_ring(published['vertices'], config['shoreline']['replace']),
        )
        # lakes_east.py builds the peninsula from vertices[13:34] and pins the
        # ring's hash, so the trim must leave that stretch and its indices alone.
        self.assertEqual(water['vertices'][13:34], published['vertices'][13:34])
        self.assertEqual(len(water['triangles']), 3 * (len(water['vertices']) - 2))
        area = 0.0
        for a, b, c in zip(
            water['triangles'][0::3], water['triangles'][1::3], water['triangles'][2::3]
        ):
            (x1, y1), (x2, y2), (x3, y3) = (water['vertices'][i] for i in (a, b, c))
            area += (x2 - x1) * (y3 - y1) - (y2 - y1) * (x3 - x1)
        # Counter-clockwise triangles whose total area is the ring's, which the
        # mapped shore runs clockwise.
        ring = water['vertices']
        outline = sum(
            p[0] * q[1] - q[0] * p[1] for p, q in zip(ring, ring[1:] + ring[:1])
        )
        self.assertLess(outline, 0)
        self.assertAlmostEqual(area, -outline, places=3)

    def test_trimmed_shore_keeps_clear_of_the_carriageway(self):
        config = load_config()
        clearance = config['shoreline']['roadClearance']
        tree = carriageway()
        # The replacement points are written to the centimetre.
        limit = clearance - 0.01
        for stretch in config['shoreline']['replace']:
            for a, b in zip(stretch, stretch[1:]):
                steps = max(1, math.ceil(math.dist(a, b) / 0.5))
                for k in range(steps + 1):
                    t = k / steps
                    point = Vector(
                        (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0.0)
                    )
                    hit = tree.find_nearest(point, 8.0)
                    self.assertTrue(
                        hit[0] is None or hit[3] >= limit,
                        f'shore {point[:2]} is {hit[3]} m from a carriageway',
                    )

    def test_parts_break_through_a_deck_only_between_their_heights(self):
        self.assertTrue(_pierces([4.56], 3.6, 4.61))
        self.assertFalse(_pierces([5.2], 3.6, 4.61))
        self.assertFalse(_pierces([3.5], 3.6, 4.61))
        self.assertFalse(_pierces([], 3.6, 4.61))
        # A kerb or a marking above the deck does not hide the deck under it.
        self.assertTrue(_pierces([5.2, 4.6], 3.6, 4.61))

    def test_platform_posts_are_separated_from_the_balustrade(self):
        config = load_config()
        platform = config['platform']
        posts = [
            (platform['xy'][0] + 5.0, platform['xy'][1], 3.6),
            (platform['xy'][0] + 40.0, platform['xy'][1], 3.6),
        ]
        near, edge = split_posts(posts, platform)
        self.assertEqual([p[0] for p in near], [posts[0][0]])
        self.assertEqual([p[0] for p in edge], [posts[1][0]])

    def test_balustrade_rails_stop_at_the_platform_gap(self):
        config = load_config()
        stone = material('test-biyun-rail', (0.7, 0.7, 0.7))
        posts = [(0.0, 0.0, 3.6), (2.2, 0.0, 3.6), (40.0, 0.0, 3.6)]
        mesh = balustrade(posts, config['balustrade'], stone)
        # A post and a cap bar per post, plus one top and one lower rail across
        # the single short span; six faces per bar.
        self.assertEqual(len(mesh.f), 3 * 2 * 6 + 2 * 6)
        heights = {round(max(mesh.v[i][2] for i in face), 3) for face in mesh.f}
        self.assertIn(round(3.6 + config['balustrade']['topRail'], 3), heights)
        self.assertIn(round(3.6 + config['balustrade']['lowRail'], 3), heights)

    def test_post_column_closes_and_lamps_clear_the_posts(self):
        config = load_config()
        surfaces = [lake_surface()]
        correct_water_level(surfaces)
        water = surfaces[0]
        spacing = config['balustrade']['spacing']
        cap = config['revetment']['capWidth']
        ring = ring_posts(water['vertices'], spacing)
        posts = [(x + nx * cap / 2, y + ny * cap / 2) for (x, y), (nx, ny) in ring]
        for a, b in zip(posts, posts[1:] + posts[:1]):
            # The column built from the shore stations left gaps of up to 3.02 m.
            self.assertLessEqual(math.dist(a, b), spacing * 1.25)
        stride = max(1, round(config['lamps']['spacing'] / spacing))
        for lamp in lamp_sites(ring, cap, config['lamps']['offset'], stride):
            for post in posts:
                self.assertGreater(math.dist(lamp, post), 0.3)
