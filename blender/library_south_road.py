"""Bounded vertical alignment for the library-side east exit of Bocui underpass."""

import json
import math
from bisect import bisect_right
from functools import lru_cache
from pathlib import Path

APPROACH = 'infra-approach-bocui-bridge'
ROOT = Path(__file__).resolve().parents[1]


@lru_cache(None)
def profile():
    sections = json.loads((ROOT / 'data/library-south-road-profile.json').read_text())[
        'sections'
    ]
    return sections, [row[0] for row in sections]


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def correction(x, y):
    if not (152 < x < 297 and -585 < y < -507):
        return 0.0
    sections, xs = profile()
    index = bisect_right(xs, x)
    # Section end lines follow the road normal. Endpoint projection needs
    # the signed (unclamped) along-coordinate to close the repair exactly.
    best = None
    for i in range(max(0, index - 12), min(len(xs) - 1, index + 11)):
        a, b = sections[i : i + 2]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length2 = dx * dx + dy * dy
        t = ((x - a[0]) * dx + (y - a[1]) * dy) / length2
        s = max(0.0, min(1.0, t))
        distance = math.hypot(x - a[0] - s * dx, y - a[1] - s * dy)
        if best is None or distance < best[0]:
            best = distance, i, s
    if best is None:
        return 0.0
    distance, i, s = best
    if distance >= 13.0:
        return 0.0
    a, b = sections[i : i + 2]
    delta = (1 - s) * (a[3] - a[2]) + s * (b[3] - b[2])
    return delta * smooth((13.0 - distance) / 4.3)


def grade_vertices(vertices, shared_road=False):
    for x, y, z in vertices:
        # At the shared eastern join the campus road contributes only the
        # original through carriageway. The independent library paths are kept.
        dz = 0.0 if shared_road and x < 254 else correction(x, y)
        yield x, y, z + dz


def local_tree(mesh, finishes=None):
    from mathutils.bvhtree import BVHTree

    faces = []
    for f, mat in zip(mesh.f, mesh.m):
        if finishes is not None and mat not in finishes:
            continue
        points = [mesh.v[i] for i in f]
        if (
            max(p[0] for p in points) < 149
            or min(p[0] for p in points) > 303
            or max(p[1] for p in points) < -590
            or min(p[1] for p in points) > -499
        ):
            continue
        faces.append(f)
    return BVHTree.FromPolygons(mesh.v, faces) if faces else None


def surface_height(trees, x, y):
    hits = [
        p.z
        for tree in trees
        if tree is not None
        and (p := tree.ray_cast((x, y, 12), (0, 0, -1), 30)[0]) is not None
    ]
    return max(hits) if hits else None


def roadbed(approach, road, terrain, colors):
    """Build the fill from the corrected pavement underside to the existing bank."""
    from geometry import Mesh

    pavement = {
        colors[k] for k in ('asphalt', 'pavingRed', 'path', 'curb', 'roadYellow')
    }
    tops = [local_tree(m, pavement) for m in (approach, road)]
    soil = [local_tree(terrain), local_tree(approach, {colors['grass']})]
    sections, xs = profile()
    bed = Mesh()
    last = {}
    for k in range(155, 292, 2):
        i = max(0, bisect_right(xs, k) - 1)
        a, b = sections[i : i + 2]
        tx, ty = b[0] - a[0], b[1] - a[1]
        length = math.hypot(tx, ty)
        y = a[1] + (k - a[0]) * ty / tx
        for side in (-1, 1):

            def xy(d):
                return k - side * d * ty / length, y + side * d * tx / length

            # Trace out from the wearing course and stop at the first open
            # edge. A crossing footpath beyond the verge is a separate surface.
            outer = 3.25
            for j in range(14, 36):
                if surface_height(tops, *xy(j / 4)) is None:
                    break
                outer = j / 4
            edge = surface_height(tops, *xy(outer))
            if edge is None:
                raise ValueError(f'Cannot find paved edge at E{k} side {side}')
            toe = max(9.15, outer + 2.4)
            while toe < 13.5 and surface_height(soil, *xy(toe)) is None:
                toe += 0.25
            ground = surface_height(soil, *xy(toe))
            if ground is None:
                raise ValueError(f'Cannot close embankment at E{k} side {side}')
            # Stay below the original upper face at the inner and outer
            # contacts. The short outer slope meets the actual terrain mesh.
            row = []
            for dist in (0.0, 3.0, max(3.1, outer - 0.6), outer):
                z = surface_height(tops, *xy(dist))
                row.append((*xy(dist), (edge if z is None else z) - 0.07))
            row.append((*xy(toe), min(edge - 0.07, ground - 0.04)))
            if side in last:
                for j in range(len(row) - 1):
                    face = [last[side][j], row[j], row[j + 1], last[side][j + 1]]
                    bed.face(face[::side], colors['grass'])
            last[side] = row
    return bed


def apply(base, colors):
    approach = base[APPROACH]
    roads = base['roads']
    approach.v = list(grade_vertices(approach.v))
    roads.v = list(grade_vertices(roads.v, shared_road=True))
    bed = roadbed(approach, roads, base['terrain'], colors)
    approach.add_part('图书馆南路 · 引道路肩填方', bed)
