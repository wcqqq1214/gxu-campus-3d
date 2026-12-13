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
    _clip_segment,
    _under_deck,
    balustrade,
    correct_bridge_water_levels,
    correct_water_level,
    lamp_sites,
    load_config,
    restore_shore_band,
    revetment,
    ring_posts,
    split_at_shore,
    split_posts,
    stations,
    trimmed_ring,
    verge,
)
from geometry import Mesh, material  # noqa: E402
from site_geometry import inside  # noqa: E402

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

    def test_parts_stop_under_a_deck(self):
        self.assertTrue(_under_deck([4.56], 3.6))
        self.assertTrue(_under_deck([5.2], 3.6))
        self.assertFalse(_under_deck([3.5], 3.6))
        self.assertFalse(_under_deck([], 3.6))
        # A kerb or a marking above the deck does not hide the deck under it.
        self.assertTrue(_under_deck([5.2, 4.6], 3.6))

    def test_platform_posts_are_separated_from_the_balustrade(self):
        config = load_config()
        posts = [(470.0, -155.0, 3.6), (440.0, -155.0, 3.6)]
        near, edge = split_posts(posts, config['platform'])
        self.assertEqual([p[0] for p in near], [posts[0][0]])
        self.assertEqual([p[0] for p in edge], [posts[1][0]])

    def test_shore_band_returns_to_the_lake_datum(self):
        ring = [(400.0, -100.0), (460.0, -100.0), (460.0, -140.0), (400.0, -140.0)]
        band = {'level': 3.08, 'reach': 22.0, 'window': [380.0, -160.0, 480.0, -80.0]}
        building = [(388.0, -122.0), (392.0, -122.0), (392.0, -118.0), (388.0, -118.0)]
        terrain = Mesh()
        terrain.v = [
            (380.0, -120.0, 1.09),  # land a neighbouring lake dug out
            (390.0, -120.0, 1.09),  # the same, under a building's own footing
            (430.0, -110.0, 3.55),  # lake bed a building raised above the level
            (430.0, -110.0, 2.9),  # lake bed below the level
            (380.0, -120.0, 3.6),  # land already above the level
            (300.0, -120.0, 1.09),  # outside the window
        ]
        restore_shore_band(terrain, ring, band, [building])
        self.assertEqual([v[2] for v in terrain.v], [3.08, 1.09, 3.08, 2.9, 3.6, 1.09])

    def test_clip_keeps_a_ring_edge_that_only_crosses_an_edge_line(self):
        face = [(275.657, -0.006), (275.657, -19.618), (295.355, -0.006)]
        clipped = _clip_segment((216.826, 25.103), (288.893, -8.405), face)
        self.assertIsNotNone(clipped)
        start, end = clipped
        middle = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
        self.assertTrue(inside(middle, face))

    def test_shore_split_puts_the_lake_side_on_the_band(self):
        grass = material('test-biyun-split', (0.3, 0.5, 0.3))
        ring = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
        terrain = Mesh()
        for i in range(3):
            for j in range(3):
                x, y = -6.0 + i * 8.0, -6.0 + j * 8.0
                terrain.face(
                    [
                        (x, y, 3.6),
                        (x + 8.0, y, 3.6),
                        (x + 8.0, y + 8.0, 3.6),
                        (x, y + 8.0, 3.6),
                    ],
                    grass,
                )
        split_at_shore(terrain, ring, 3.08)
        self.assertGreater(len(terrain.f), 9)
        area = 0.0
        for face in terrain.f:
            points = [terrain.v[k] for k in face]
            centre = (
                sum(p[0] for p in points) / len(points),
                sum(p[1] for p in points) / len(points),
            )
            heights = {round(p[2], 3) for p in points}
            self.assertEqual(heights, {3.08} if inside(centre, ring) else {3.6})
            for a, b in zip(points, points[1:] + points[:1]):
                area += a[0] * b[1] - b[0] * a[1]
        self.assertAlmostEqual(abs(area) / 2, 9 * 64.0, places=6)

    def test_verge_stops_at_a_road_and_banks_down_to_the_ground(self):
        grass = material('test-biyun-grass', (0.3, 0.5, 0.3))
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
        mesh = verge(
            rows,
            {'width': 3.0, 'fall': 2.0},
            lambda x, y: 3.08,
            lambda x, y, crest: x > 12.5,
            grass,
        )
        self.assertAlmostEqual(min(v[0] for v in mesh.v), -5.45)
        # The run ends on the road edge, not a step short of it.
        self.assertAlmostEqual(max(v[0] for v in mesh.v), 12.5, delta=0.02)
        self.assertEqual({round(v[2], 3) for v in mesh.v}, {3.08, 3.6})

    def test_crossings_follow_the_corrected_water_level(self):
        config = load_config()
        infrastructure = {
            'lakeBridges': [
                {'osmId': 'way/822812181', 'waterLevel': 4.08},
                {'osmId': 'way/760193721', 'waterLevel': 1.54},
            ]
        }
        correct_bridge_water_levels(infrastructure)
        levels = [b['waterLevel'] for b in infrastructure['lakeBridges']]
        self.assertEqual(levels, [config['waterLevel'], 1.54])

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
