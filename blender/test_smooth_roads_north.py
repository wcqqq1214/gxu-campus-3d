"""Regression for the bounded northern perimeter-road bend smoothing."""

import gzip
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))

from geometry import Mesh
from site_geometry import mesh_triangles
from smooth_roads_north import (
    _section_point,
    _sections,
    apply,
    smooth_axis,
    source_quads,
)


def source_height(x, y):
    return 3 + 0.01 * x - 0.02 * y


class SmoothRoadsNorthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = json.loads((ROOT / 'blender/smooth_roads_north.json').read_text())

    def source_mesh(self):
        mesh = Mesh()
        for quad in source_quads(self.config):
            mesh.face([(x, y, source_height(x, y)) for x, y in quad], 7)
        original = _sections(self.config['axis'], self.config['halfWidth'])
        axis = self.config['axis']
        for direction, outer_center, cap, approach in [
            ((axis[0], axis[1]), axis[0], original[0], True),
            ((axis[-2], axis[-1]), axis[-1], original[-1], False),
        ]:
            a, b = direction
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = math.hypot(dx, dy)
            normal = (-dy / length * 2.5, dx / length * 2.5)
            outer = [
                (outer_center[0] + normal[0], outer_center[1] + normal[1]),
                (outer_center[0] - normal[0], outer_center[1] - normal[1]),
            ]
            quad = (
                [outer[0], cap[0], cap[-1], outer[1]]
                if approach
                else [cap[0], outer[0], outer[1], cap[-1]]
            )
            mesh.face([(x, y, source_height(x, y)) for x, y in quad[::-1]], 7)
        mesh.face([(-50, -50, 9), (-49, -50, 9), (-50, -49, 9)], 8)
        return mesh

    def test_axis_matches_the_versioned_osm_snapshot(self):
        region = json.loads((ROOT / 'data/region.json').read_text())
        lon0, lat0 = region['center']
        mx = 111320 * math.cos(math.radians(lat0))
        snapshot = json.load(gzip.open(ROOT / self.config['snapshot'], 'rt'))
        way = next(
            e
            for e in snapshot['elements']
            if e['type'] == 'way' and 'way/' + str(e['id']) == self.config['sourceId']
        )
        self.assertEqual(way['version'], self.config['osmVersion'])
        points = [
            ((p['lon'] - lon0) * mx, (p['lat'] - lat0) * 111320)
            for p in way['geometry']
        ]
        nearest = [
            min(points, key=lambda p: math.dist(p, q)) for q in self.config['axis']
        ]
        for expected, actual in zip(nearest, self.config['axis']):
            self.assertLess(math.dist(expected, actual), 0.001)

    def test_curve_is_continuous_and_preserves_both_approach_tangents(self):
        samples = smooth_axis(self.config)
        axis = self.config['axis']
        self.assertLess(math.dist(samples[0][0], axis[1]), 1e-9)
        self.assertLess(math.dist(samples[-1][0], axis[-2]), 1e-9)
        for tangent, a, b in [
            (samples[0][1], axis[0], axis[1]),
            (samples[-1][1], axis[-2], axis[-1]),
        ]:
            expected = (b[0] - a[0], b[1] - a[1])
            cross = tangent[0] * expected[1] - tangent[1] * expected[0]
            self.assertAlmostEqual(cross, 0, places=7)
            self.assertGreater(tangent[0] * expected[0] + tangent[1] * expected[1], 0)
        angles = []
        for (_, a), (_, b) in zip(samples, samples[1:]):
            dot = a[0] * b[0] + a[1] * b[1]
            denom = math.hypot(*a) * math.hypot(*b)
            angles.append(math.degrees(math.acos(max(-1, min(1, dot / denom)))))
        self.assertLess(max(angles), 6.0)
        spacings = [math.dist(a[0], b[0]) for a, b in zip(samples, samples[1:])]
        self.assertLess(max(spacings), self.config['maximumSampleSpacing'] + 0.01)
        original_segments = list(
            zip(self.config['axis'][1:5], self.config['axis'][2:6])
        )
        deviations = []
        for point, _ in samples:
            best = math.inf
            for a, b in original_segments:
                dx, dy = b[0] - a[0], b[1] - a[1]
                t = max(
                    0,
                    min(
                        1,
                        ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy)
                        / (dx * dx + dy * dy),
                    ),
                )
                best = min(best, math.dist(point, (a[0] + t * dx, a[1] + t * dy)))
            deviations.append(best)
        self.assertLess(max(deviations), self.config['maximumAxisDeviation'])

    def test_every_lane_cell_faces_up_on_either_export_diagonal(self):
        base = {'roads': self.source_mesh()}
        apply(base, {'road': 7})
        road = base['roads']
        for face in road.f[road.north_perimeter_bend_face_start :]:
            quad = [road.v[i] for i in face]
            for i in range(4):
                a, b, c = quad[i - 2], quad[i - 1], quad[i]
                signed = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
                self.assertGreater(signed, 0, (a, b, c))

    def test_bend_and_retained_caps_survive_the_released_road_position_grid(self):
        # Decoded 18-bit Draco grid from the Nov 30 aggregate roads node.
        step = 2682.81103515625 / (2**18 - 1)

        def on_grid(p):
            return tuple(
                origin + round((v - origin) / step) * step
                for v, origin in zip(
                    p, (-1050.0, 1287.4273681640625, -9.199295043945312)
                )
            )

        mesh = self.source_mesh()
        mesh.v = [on_grid(p) for p in mesh.v]
        base = {'roads': mesh}
        apply(base, {'road': 7})
        result = base['roads']
        for ids, face in mesh_triangles(result):
            if result.m[face] == 7:
                a, b, c = [on_grid(result.v[i]) for i in ids]
                self.assertGreater(
                    (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]),
                    0,
                    (a, b, c),
                )

    def test_mesh_replacement_retains_caps_area_heights_and_unrelated_faces(self):
        mesh = self.source_mesh()
        base = {'roads': mesh}
        apply(base, {'road': 7})
        result = base['roads']
        self.assertIsNot(result, mesh)
        self.assertTrue(result.north_perimeter_bend_smoothed)
        self.assertIn(
            ((-50, -50, 9), (-49, -50, 9), (-50, -49, 9)),
            [
                tuple(result.v[i] for i in face)
                for face, mat in zip(result.f, result.m)
                if mat == 8
            ],
        )
        original = source_quads(self.config)
        for point in [
            original[0][0],
            original[0][-1],
            original[-1][0],
            original[-1][-1],
        ]:
            matches = [p for p in result.v if math.dist(p[:2], point) < 1e-7]
            self.assertTrue(matches)
            for x, y, z in matches:
                self.assertAlmostEqual(z, source_height(x, y), places=5)
        for x, y, z in result.v:
            if 114 < x < 178 and 1161 < y < 1184 and z < 8:
                self.assertAlmostEqual(z, source_height(x, y), places=5)
        # The replacement is applied only once when later build stages rerun it.
        self.assertIsNone(apply(base, {'road': 7}))
        self.assertIs(base['roads'], result)

    def test_generated_cap_preserves_a_nonlinear_retained_height_profile(self):
        mesh = self.source_mesh()
        del mesh.f[4]
        del mesh.m[4]
        axis = self.config['axis']
        left, right = _sections(axis, 2.5)[0]
        dx, dy = axis[1][0] - axis[0][0], axis[1][1] - axis[0][1]
        length = math.hypot(dx, dy)
        normal = (-dy / length * 2.5, dx / length * 2.5)
        outer_left = (axis[0][0] + normal[0], axis[0][1] + normal[1])
        outer_right = (axis[0][0] - normal[0], axis[0][1] - normal[1])
        parameters = [0.0, 0.25, 0.5, 0.75, 1.0]
        cap = []
        outer = []
        expected = []
        for t in parameters:
            x, y = (
                left[0] + t * (right[0] - left[0]),
                left[1] + t * (right[1] - left[1]),
            )
            z = source_height(x, y) + (0.08 if t in (0.25, 0.75) else 0)
            cap.append((x, y, z))
            expected.append((t, z))
            factor = 2 * t if t <= 0.5 else 2 * t - 1
            a, b = (outer_left, axis[0]) if t <= 0.5 else (axis[0], outer_right)
            ox, oy = a[0] + factor * (b[0] - a[0]), a[1] + factor * (b[1] - a[1])
            outer.append((ox, oy, source_height(ox, oy)))
        for i in range(len(parameters) - 1):
            mesh.face([outer[i], cap[i], cap[i + 1], outer[i + 1]][::-1], 7)
        base = {'roads': mesh}
        apply(base, {'road': 7})
        result = base['roads']
        triangles = [
            tuple(result.v[i] for i in ids)
            for ids, face in mesh_triangles(result)
            if face >= result.north_perimeter_bend_face_start
        ]
        for i in range(41):
            t = i / 40
            x, y = (
                left[0] + t * (right[0] - left[0]),
                left[1] + t * (right[1] - left[1]),
            )
            for (ta, za), (tb, zb) in zip(expected, expected[1:]):
                if ta <= t <= tb:
                    target = za + (t - ta) * (zb - za) / (tb - ta)
                    break
            heights = []
            for a, b, c in triangles:
                determinant = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (
                    c[0] - a[0]
                )
                if abs(determinant) < 1e-10:
                    continue
                u = (
                    (x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])
                ) / determinant
                v = (
                    (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])
                ) / determinant
                w = 1 - u - v
                if min(u, v, w) >= -1e-7:
                    heights.append(w * a[2] + u * b[2] + v * c[2])
            self.assertTrue(heights)
            for height in heights:
                self.assertAlmostEqual(height, target, places=5)

    def test_merged_cap_parameters_clamp_only_roundoff_at_the_endpoints(self):
        points = [(0, 0, 2), (1, 0, 4)]
        parameters = [0.0, 1.0]
        self.assertEqual(_section_point(points, parameters, -1e-15), points[0])
        self.assertEqual(_section_point(points, parameters, 1 + 1e-15), points[-1])
        with self.assertRaisesRegex(ValueError, 'left its domain'):
            _section_point(points, parameters, -1e-6)
        with self.assertRaisesRegex(ValueError, 'left its domain'):
            _section_point(points, parameters, 1 + 1e-6)

    def test_missing_source_area_is_rejected(self):
        mesh = self.source_mesh()
        del mesh.f[1]
        del mesh.m[1]
        with self.assertRaisesRegex(ValueError, 'source area changed'):
            apply({'roads': mesh}, {'road': 7})


if __name__ == '__main__':
    unittest.main(argv=[__file__])
