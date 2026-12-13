"""Sculpture-garden walks: the slabs tile a mitred corridor and never overlap."""

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'blender'))
from yucai_garden_paths import (  # noqa: E402
    JOINT,
    SLAB,
    corridor,
    slab_walk,
    way_axes,
)

WIDTH = 1.5


def offset_from(point, a, b):
    """Signed distance from the line a->b, positive on the left of travel."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    return ((point[0] - a[0]) * -dy + (point[1] - a[1]) * dx) / math.hypot(dx, dy)


def signed_area(corners):
    return (
        sum(
            corners[i][0] * corners[i - 1][1] - corners[i - 1][0] * corners[i][1]
            for i in range(len(corners))
        )
        / 2
    )


def side(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def crossing(p, q, a, b):
    d1, d2 = side(a, b, p), side(a, b, q)
    t = d1 / (d1 - d2)
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def shared_area(subject, clipper):
    """Area shared by two convex polygons, clipped with Sutherland-Hodgman."""
    out = subject
    for i in range(len(clipper)):
        a, b = clipper[i - 1], clipper[i]
        current, out = out, []
        for j in range(len(current)):
            p, q = current[j - 1], current[j]
            if side(a, b, q) >= 0:
                if side(a, b, p) < 0:
                    out.append(crossing(p, q, a, b))
                out.append(q)
            elif side(a, b, p) >= 0:
                out.append(crossing(p, q, a, b))
    return abs(signed_area(out)) if len(out) > 2 else 0.0


class GardenWalks(unittest.TestCase):
    def test_corridor_keeps_its_width_around_every_bend(self):
        axis = way_axes({'way/842774982'})['way/842774982']
        left, right = corridor(axis, WIDTH)
        for a, b, l0, l1, r0, r1 in zip(
            axis, axis[1:], left, left[1:], right, right[1:]
        ):
            for point in (l0, l1):
                self.assertAlmostEqual(offset_from(point, a, b), WIDTH / 2, places=6)
            for point in (r0, r1):
                self.assertAlmostEqual(offset_from(point, a, b), -WIDTH / 2, places=6)

    def test_slabs_leave_open_joints(self):
        axis = way_axes({'way/842774982'})['way/842774982']
        mesh = slab_walk(axis, WIDTH, lambda x, y: 0.0, 0)
        lengths = [math.dist(a, b) for a, b in zip(axis, axis[1:])]
        courses = sum(max(1, round(length / SLAB)) for length in lengths)
        self.assertEqual(len(mesh.f), courses * 2)
        corridor_area = sum(lengths) * WIDTH
        slabs = sum(abs(signed_area([mesh.v[i] for i in face])) for face in mesh.f)
        # Every slab is inset by half a joint on all four sides.
        self.assertLess(slabs, corridor_area)
        self.assertGreater(slabs, corridor_area * (1 - 4 * JOINT / WIDTH))

    def test_no_two_slabs_overlap(self):
        axis = way_axes({'way/842774982'})['way/842774982']
        mesh = slab_walk(axis, WIDTH, lambda x, y: 0.0, 0)
        quads = []
        for face in mesh.f:
            corners = [(mesh.v[i][0], mesh.v[i][1]) for i in face]
            quads.append(corners if signed_area(corners) > 0 else corners[::-1])
        boxes = [
            (
                min(p[0] for p in quad),
                min(p[1] for p in quad),
                max(p[0] for p in quad),
                max(p[1] for p in quad),
            )
            for quad in quads
        ]
        for i, (ax0, ay0, ax1, ay1) in enumerate(boxes):
            for j in range(i + 1, len(boxes)):
                bx0, by0, bx1, by1 = boxes[j]
                if ax1 <= bx0 or bx1 <= ax0 or ay1 <= by0 or by1 <= ay0:
                    continue
                self.assertLess(shared_area(quads[i], quads[j]), 1e-9, (i, j))
