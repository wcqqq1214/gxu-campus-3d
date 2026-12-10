"""Fair the dry strips between the Daoxiang pool, raised ponds and farm lane."""

import json
from collections import Counter
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

from geometry import Mesh
from lakes_east import _splice
from terrain_patch import smooth

# World XY. The unaltered rim of each window ties it to the adjacent field.
WINDOWS = (
    (-307, 642, -175, 767),
    (-359, 861, -267, 959),
    (-143, 673, -80, 754),
    (-216, 905, -191, 955),
)


def local_mesh(mesh, box):
    x0, y0, x1, y1 = box
    selected = {
        i
        for i, (x, y, z) in enumerate(mesh.v)
        if x0 - 3 < x < x1 + 3 and y0 - 3 < y < y1 + 3
    }
    source = [i for i, f in enumerate(mesh.f) if any(j in selected for j in f)]
    faces = [mesh.f[i] for i in source]
    ids = sorted({j for f in faces for j in f})
    vertices = np.array([mesh.v[j] for j in ids])
    lookup = {j: i for i, j in enumerate(ids)}
    return ids, vertices, [[lookup[j] for j in f] for f in faces], source


def flat_tree(vertices, faces):
    if not len(faces):
        return None
    xy = np.asarray(vertices)[:, :2]
    return BVHTree.FromPolygons(
        np.column_stack((xy, np.zeros(len(xy)))).tolist(), faces
    )


def water_tree():
    vertices, faces = [], []
    pairs = {}
    for row in json.loads(
        (Path(__file__).resolve().parents[1] / 'public/data/surfaces.json').read_text()
    ):
        if row['kind'] == 'water' and row['triangles']:
            faces.extend(
                (np.reshape(row['triangles'], (-1, 3)) + len(vertices)).tolist()
            )
            vertices.extend(row['vertices'])
            if row['id'] in ('relation/12867147', 'way/956330010', 'way/956330011'):
                pairs[row['id']] = (
                    flat_tree(
                        row['vertices'], np.reshape(row['triangles'], (-1, 3)).tolist()
                    ),
                    row['waterLevel'],
                )
    return flat_tree(vertices, faces), pairs


def fair_window(terrain, roads, water, box):
    water, pools = water
    ids, xyz, faces, source = local_mesh(terrain, box)
    if not len(ids):
        return {}, set(), Mesh()
    earth = BVHTree.FromPolygons(xyz.tolist(), faces)
    _, road_points, road_faces, _ = local_mesh(roads, box)
    paving = flat_tree(road_points, road_faces)
    x0, y0, x1, y1 = box

    def distance(tree, x, y):
        return tree.find_nearest((x, y, 0))[3] if tree else 1e6

    # A road can cross a terrain triangle without touching its centre or
    # corners. Preserve its entire support triangle, including the original UVs.
    protected = set()
    for i, face in enumerate(faces):
        points = xyz[face, :2]
        center = points.mean(axis=0)
        radius = np.linalg.norm(points - center, axis=1).max()
        if (
            distance(paving, *center) <= radius + 0.55
            or distance(water, *center) < 0.001
        ):
            protected.add(i)
    pinned = flat_tree(xyz, [faces[i] for i in sorted(protected)])

    def free(x, y):
        return min(distance(water, x, y), distance(pinned, x, y))

    original = np.zeros((y1 - y0 + 1, x1 - x0 + 1))
    fixed = np.zeros(original.shape, dtype=bool)
    for j, i in np.ndindex(original.shape):
        x, y = x0 + i, y0 + j
        hit = earth.ray_cast((x, y, 100), (0, 0, -1))[0]
        original[j, i] = hit.z if hit else 0
        fixed[j, i] = hit is None or free(x, y) < 0.1
    # Screened harmonic interpolation spreads the change across free earth.
    # Water, road formation and the edge of the grading window are fixed.
    field = original.copy()
    for _ in range(450):
        near = (
            field[:-2, 1:-1] + field[2:, 1:-1] + field[1:-1, :-2] + field[1:-1, 2:]
        ) * 0.25
        field[1:-1, 1:-1] = np.where(
            fixed[1:-1, 1:-1],
            original[1:-1, 1:-1],
            (near + 0.0015 * original[1:-1, 1:-1]) / 1.0015,
        )

    def placed(x, y, z):
        inset = min(x - x0, x1 - x, y - y0, y1 - y)
        if inset <= 0:
            return z
        clearance = free(x, y)
        if clearance < 0.02:
            return z
        weight = smooth(inset / 6) * smooth(clearance / 1.5)
        i, j = int(x - x0), int(y - y0)
        fx, fy = x - x0 - i, y - y0 - j
        value = (1 - fy) * ((1 - fx) * field[j, i] + fx * field[j, i + 1]) + fy * (
            (1 - fx) * field[j + 1, i] + fx * field[j + 1, i + 1]
        )
        result = z + weight * (value - z)
        if box in WINDOWS[:2]:
            lower, low = pools['relation/12867147']
            upper, high = pools[
                'way/956330010' if box == WINDOWS[0] else 'way/956330011'
            ]
            dl = distance(lower, x, y)
            du = distance(upper, x, y)
            width = dl + du
            if 0.0001 < width < 22:
                crossfall = low - 0.055 + (high - low) * dl / width
                mix = (
                    smooth((22 - width) / 10)
                    * smooth(inset / 6)
                    * smooth((distance(paving, x, y) - 0.55) / 2)
                )
                result += mix * smooth(clearance / 0.6) * (crossfall - result)
        return result

    heights, removed, patch = rebuild_strip(
        xyz, faces, earth, free, box, placed, protected, pinned
    )
    material = {terrain.m[source[i]] for i in removed}
    if len(material) != 1:
        raise ValueError(f'Expected one grass material in the north bank window {box}')
    patch.m = [material.pop()] * len(patch.f)
    return {ids[i]: z for i, z in heights.items()}, {source[i] for i in removed}, patch


def rebuild_strip(xyz, faces, earth, free, box, placed, protected, pinned):
    x0, y0, x1, y1 = box
    graded = xyz.copy()
    for i, (x, y, z) in enumerate(xyz):
        graded[i, 2] = placed(x, y, z)
    boundary = Counter()
    hard = set()
    selected = []
    removed = []
    corners = {}

    def xykey(i):
        return tuple(np.round(xyz[i, :2], 5))

    for face_index, f in enumerate(faces):
        pts = xyz[f, :2]
        x, y = pts.mean(0)
        inside = (
            pts[:, 0].min() > x0 + 1
            and pts[:, 0].max() < x1 - 1
            and pts[:, 1].min() > y0 + 1
            and pts[:, 1].max() < y1 - 1
        )
        if not inside:
            continue
        selected.append(f)
        if face_index not in protected:
            removed.append(face_index)
        # Collapsed faces have two opposite copies of the same edge. Counting
        # them hides a real perimeter edge from the constrained triangulation.
        cross = (pts[1:-1, 0] - pts[0, 0]) * (pts[2:, 1] - pts[0, 1]) - (
            pts[1:-1, 1] - pts[0, 1]
        ) * (pts[2:, 0] - pts[0, 0])
        if abs(cross.sum()) < 1e-8:
            continue
        keys = [xykey(i) for i in f]
        for i, k in zip(f, keys):
            corners[k] = graded[i]
        for a, b in zip(keys, keys[1:] + keys[:1]):
            if a != b:
                edge = tuple(sorted((a, b)))
                boundary[edge] += 1
                if face_index in protected:
                    hard.add(edge)
    footprint = BVHTree.FromPolygons(xyz.tolist(), selected)
    edges = set(hard)
    for e, n in boundary.items():
        if n != 1 or e in edges:
            continue
        a, b = np.array(e)
        v = b - a
        length = np.linalg.norm(v)
        if length < 1e-8:
            continue
        offset = np.array([-v[1], v[0]]) * (0.0015 / length)
        center = (a + b) * 0.5
        if not all(
            footprint.ray_cast((*q, 100), (0, 0, -1))[0] is not None
            for q in (center + offset, center - offset)
        ):
            edges.add(e)
    edges = sorted(edges)
    keys = sorted({k for e in edges for k in e})
    pts = [tuple(corners[k]) for k in keys]
    lut = {k: i for i, k in enumerate(keys)}
    seg = [(lut[a], lut[b]) for a, b in edges]
    for y in np.arange(y0 + 2, y1 - 1, 1.5):
        for x in np.arange(x0 + 2, x1 - 1, 1.5):
            if free(x, y) <= 0.55:
                continue
            h = footprint.ray_cast((x, y, 100), (0, 0, -1))[0]
            if h is not None:
                pts.append((x, y, placed(x, y, h.z)))
    xy = [Vector((x - x0, y - y0)) for x, y, z in pts]
    vv, _, ff, source, _, _ = delaunay_2d_cdt(xy, seg, [], 0, 1e-7, True)
    new = []
    for v, idx in zip(vv, source):
        if idx:
            new.append(pts[idx[0]])
        else:
            x, y = v.x + x0, v.y + y0
            h = earth.ray_cast((x, y, 100), (0, 0, -1))[0]
            if h is None:
                h = earth.find_nearest((x, y, float(graded[:, 2].mean())))[0]
            new.append((x, y, placed(x, y, h.z)))
    patch = Mesh()
    for f in ff:
        x, y, _ = np.mean([new[i] for i in f], 0)
        if pinned and pinned.ray_cast((x, y, 1), (0, 0, -1))[0] is not None:
            continue
        if footprint.ray_cast((x, y, 100), (0, 0, -1))[0] is not None:
            pp = [new[i] for i in f]
            patch.face(pp, 0, [(x / 4, y / 4) for x, y, z in pp])
    heights = {i: graded[i, 2] for i in np.flatnonzero(graded[:, 2] != xyz[:, 2])}
    return heights, removed, patch


def bank_patch(terrain, roads):
    """Return local height updates, superseded polygon IDs and replacement grass faces."""
    water = water_tree()
    updated = {}
    removed = set()
    replacement = Mesh()
    for box in WINDOWS:
        heights, selected, new = fair_window(terrain, roads, water, box)
        updated.update(heights)
        removed.update(selected)
        replacement.extend(new)
    return updated, removed, replacement


def fair_pond_banks(terrain, roads):
    """Apply once to the completed road formation, before tree grounding."""
    if getattr(terrain, 'daoxiang_banks_graded', False):
        return
    heights, removed, patch = bank_patch(terrain, roads)
    for i, z in heights.items():
        x, y, _ = terrain.v[i]
        terrain.v[i] = (x, y, z)
    if removed:
        _splice(terrain, removed, patch)
    terrain.daoxiang_banks_graded = True
