"""Fit measured at-grade road sections and clear the turf beneath the pavement (campus metres)."""

import json
import math
from bisect import bisect_right
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from mathutils.bvhtree import BVHTree

from geometry import Mesh
from refine_roads_west import _source_uv
from shore_geometry import bounds, overlaps
from site_geometry import mesh_triangles
from terrain_patch import (
    append_patch_triangles,
    clone_unselected_faces,
    cut_grid_cells,
    smooth,
)
from v5_roads_north import _triangles


class RoadSection:
    def __init__(self, data):
        self.material = data['material']
        self.half = data['half']
        self.edge = data['edge']
        self.fall = data['fall']
        self.profile = data['profile']
        self.stations = [s for s, _ in self.profile]
        self.length = 0.0
        self.segments = []
        line = data['line']
        for (x, y), (end_x, end_y) in zip(line, line[1:]):
            dx, dy = end_x - x, end_y - y
            length = math.hypot(dx, dy)
            self.segments.append((x, y, dx / length, dy / length, length, self.length))
            self.length += length
        xs, ys = zip(*line)
        self.box = (
            min(xs) - self.edge,
            min(ys) - self.edge,
            max(xs) + self.edge,
            max(ys) + self.edge,
        )

    def height(self, x, y, z, ground):
        # Both ends fade into the original triangles, including a branch near
        # the west dormitory. Project onto the actual way around each bend.
        nearest = self.edge**2
        for ax, ay, ux, uy, length, start in self.segments:
            dx, dy = x - ax, y - ay
            along = min(length, max(0.0, ux * dx + uy * dy))
            distance2 = (dx - along * ux) ** 2 + (dy - along * uy) ** 2
            if distance2 < nearest:
                nearest = distance2
                station, side = start + along, ux * dy - uy * dx
        if nearest >= self.edge**2:
            return z
        weight = smooth(min(station, self.length - station) / 8.0) * smooth(
            (self.edge - math.sqrt(nearest)) / (self.edge - self.half)
        )
        if not weight:
            return z
        i = min(len(self.profile) - 2, bisect_right(self.stations, station) - 1)
        (a, za), (b, zb) = self.profile[i : i + 2]
        target = za + (zb - za) * (station - a) / (b - a) + self.fall * side
        if ground:
            # Retain existing support inside this interval. Only seat the high
            # side or fill the unsupported low side beneath the graded strip.
            target = min(target - 0.12, max(z, target - 0.40))
        return z + weight * (target - z)


# Survey windows for turf that breaches an otherwise retained road. The source
# layer and finish identify the physical deck. The two Nongyuan windows also
# cover the same asphalt in its independently streamed high-detail mesh.
CLEARANCE = (
    ('terrain', 'infra-road-01', 'asphalt', (248, -925, 290, -868)),
    ('terrain', 'infra-road-01', 'asphalt', (229, -870, 267, -806)),
    ('terrain', 'roads', 'road', (96, 193, 115, 214)),  # East 37, southeast bend
    ('terrain', 'roads', 'road', (81, 218, 99, 239)),  # East 37, northwest bend
    ('terrain', 'roads', 'road', (386, 144, 407, 165)),  # East 18 service junction
    ('terrain', 'roads', 'road', (-6, -4, 14, 14)),  # East 4
    ('terrain', 'roads', 'road', (-27, 53, -11, 69)),  # East 4, north bend
    ('green', 'roads', 'path', (204, -349, 230, -301)),  # Time Gate lawn and fork
)


class TurfContact:
    def __init__(self, local, box, upper_surface=False, edge_probes=()):
        self.box = box
        faces = [tri for tri, _ in mesh_triangles(local)]
        self.plan = BVHTree.FromPolygons(
            [(x, y, 0) for x, y, _ in local.v], faces, all_triangles=True
        )
        self.upper = (
            BVHTree.FromPolygons(local.v, faces, all_triangles=True)
            if upper_surface
            else None
        )
        # At a folded platform lip the upper return can change by metres
        # between adjacent soil corners. Extend only the surveyed exposed
        # tread into the adjacent soil cell, with a short feather at its edge.
        self.edges = []
        if edge_probes:
            deck = self.upper or BVHTree.FromPolygons(
                local.v, faces, all_triangles=True
            )
            for x, y in edge_probes:
                hit = deck.ray_cast((x, y, 80), (0, 0, -1))[0]
                if hit is not None:
                    self.edges.append((x, y, hit.z))
        self.relief = lru_cache(maxsize=4096)(self._relief)
        self.planes = []
        self.minimum = min(p[2] for p in local.v) - 0.15
        for tri in faces:
            a, b, c = (local.v[k] for k in tri)
            u, v = b[0] - a[0], b[1] - a[1]
            w, t = c[0] - a[0], c[1] - a[1]
            det = u * t - v * w
            plane = None
            if abs(det) > 1e-9:
                dzb, dzc = b[2] - a[2], c[2] - a[2]
                plane = (a, (t * dzb - v * dzc) / det, (u * dzc - w * dzb) / det)
            self.planes.append(plane)

    def can_cut(self, x, y, radius, high):
        # Conservative broad phase. Every projected point of this fragment
        # lies in the circle; its soil cannot exceed the highest corner.
        if high <= self.minimum:
            return False
        return self.plan.find_nearest((x, y, 0), radius + 1.501)[0] is not None

    def _relief(self, x, y, z):
        # Nearby at-grade road ribbons can overlap at different elevations.
        # Continue the lower tread briefly into the shoulder so interpolation
        # of a soil triangle cannot bridge over the low ribbon at its edge.
        if self.upper is not None:
            # The civil platform has stacked road sheets. Fit its exposed upper
            # tread, including the shoulder at the closest point of that tread.
            p, _, i, d = self.plan.find_nearest((x, y, 0), 1.5)
            if p is None:
                return 0.0
            hit = self.upper.ray_cast((p.x, p.y, 80), (0, 0, -1))[0]
            top = hit.z if hit is not None else -math.inf
            plane = self.planes[i]
            if plane is not None:
                a, gx, gy = plane
                top = max(top, a[2] + gx * (p.x - a[0]) + gy * (p.y - a[1]))
            if not math.isfinite(top):
                return 0.0
            # Support the lower exposed lip for one soil cell at an abrupt
            # platform edge. Every probe selects the upper sheet at its own XY.
            for dx, dy in (
                (0.45, 0),
                (-0.45, 0),
                (0, 0.45),
                (0, -0.45),
                (0.32, 0.32),
                (0.32, -0.32),
                (-0.32, 0.32),
                (-0.32, -0.32),
            ):
                lip = self.upper.ray_cast((p.x + dx, p.y + dy, 80), (0, 0, -1))[0]
                if lip is not None:
                    top = min(top, lip.z)
            return max(0, z - top + 0.15 - 0.16 * d) * smooth((1.5 - d) / 0.8)
        relief = 0.0
        for p, _, i, d in self.plan.find_nearest_range((x, y, 0), 1.5):
            if self.planes[i] is None:
                continue
            a, gx, gy = self.planes[i]
            top = a[2] + gx * (p.x - a[0]) + gy * (p.y - a[1])
            ceiling = top - 0.15 + 0.16 * d
            relief = max(relief, (z - ceiling) * smooth((1.5 - d) / 0.8))
        return relief

    def height(self, x, y, z, ground):
        x0, y0, x1, y1 = self.box
        end_weight = smooth(min(x - x0, x1 - x, y - y0, y1 - y) / 3)
        if not end_weight:
            return z
        cut = self.relief(x, y, z)
        for px, py, elevation in self.edges:
            distance = math.hypot(x - px, y - py)
            if distance < 1.25:
                cut = max(cut, (z - elevation + 0.15) * smooth((1.25 - distance) / 0.6))
        return z - end_weight * cut


def _extra_specs():
    return json.loads(
        Path(__file__).with_name('terrain_road_clearance.json').read_text()
    )


def extra_clearance():
    return [
        (r['ground'], r['mesh'], r['material'], tuple(r['box'])) for r in _extra_specs()
    ]


def _collect(mesh, material_windows):
    tiles = defaultdict(list)
    for material, box, local in material_windows:
        for key in _tiles(box):
            tiles[material, key].append((box, local))
    materials = {mat for mat, _, _ in material_windows}
    for face, mat in zip(mesh.f, mesh.m):
        if mat not in materials:
            continue
        pts = [mesh.v[k] for k in face]
        bb = bounds(pts)
        for box, local in dict.fromkeys(
            pair for key in _tiles(bb) for pair in tiles.get((mat, key), ())
        ):
            if overlaps(box, bb):
                local.face(pts, mat)


def _still_buried(road, turf, probes):
    if not turf.f:
        return False
    decks = BVHTree.FromPolygons(
        road.v, [f for f, _ in mesh_triangles(road)], all_triangles=True
    )
    soil = BVHTree.FromPolygons(
        turf.v, [f for f, _ in mesh_triangles(turf)], all_triangles=True
    )
    for x, y in probes:
        top = decks.ray_cast((x, y, 80), (0, 0, -1))[0]
        ground = soil.ray_cast((x, y, 80), (0, 0, -1))[0]
        if top is not None and ground is not None and top.z - ground.z < 0.02:
            return True
    return False


def _contacts(base, colors):
    # Use actual incoming surfaces after every regional grade. A recorded
    # defect which already has adequate clearance leaves its source faces intact.
    survey = [(*row, (), False, False) for row in CLEARANCE]
    survey.extend(
        (
            r['ground'],
            r['mesh'],
            r['material'],
            tuple(r['box']),
            r['probes'],
            r.get('upper', False),
            r.get('edge', False),
        )
        for r in _extra_specs()
    )
    windows = defaultdict(list)
    local = []
    for ground, layer, mat, box, probes, upper, edge in survey:
        if layer not in base or ground not in base:
            continue
        road, turf = Mesh(), Mesh()
        windows[layer].append((colors[mat], box, road))
        if probes:
            windows[ground].append(
                (colors['green' if ground == 'green' else 'grass'], box, turf)
            )
        local.append((ground, road, turf, box, probes, upper, edge))
    for name, masks in windows.items():
        _collect(base[name], masks)
    groups = defaultdict(list)
    for ground, road, turf, box, probes, upper, edge in local:
        if road.f and (not probes or _still_buried(road, turf, probes)):
            groups[ground].append(TurfContact(road, box, upper, probes if edge else ()))
    return groups


def _tiles(box):
    x0, y0, x1, y1 = box
    for i in range(math.floor(x0 / 32), math.floor(x1 / 32) + 1):
        for j in range(math.floor(y0 / 32), math.floor(y1 / 32) + 1):
            yield i, j


def _contact_pieces(triangle, box, sections, step, position):
    # The coarse grid is aligned with the fine grid. Preserve the incoming
    # plane wherever even the lowest nearby tread cannot touch the fragment.
    for piece, inside in cut_grid_cells(triangle, box, step=step * 6):
        if not inside:
            yield piece, [p[:3] for p in piece]
            continue
        x0, y0, x1, y1 = bounds(piece)
        x, y = (x0 + x1) / 2, (y0 + y1) / 2
        radius = math.hypot(x1 - x, y1 - y)
        high = max(p[2] for p in piece)
        if any(s.can_cut(x, y, radius, high) for s in sections):
            # Use the original survey grid, restricted to this coarse cell.
            refined = [
                (cell, [position(p) if inside else p[:3] for p in cell])
                for cell, inside in cut_grid_cells(piece, (x0, y0, x1, y1), step=step)
            ]
            if len(refined) > 1:
                corners = [position(p) for p in piece]
                if _same_plane(corners, refined):
                    yield piece, corners
                    continue
            yield from refined
        else:
            yield piece, [p[:3] for p in piece]


def _same_plane(vertices, fragments):
    # Collapse tessellated cells when their graded surface fits the original
    # plane to 0.5 mm. UVs retain the original affine map.
    a = vertices[0]
    b = max(vertices[1:], key=lambda p: (p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2)
    c = max(
        vertices[1:],
        key=lambda p: abs(
            (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        ),
    )
    u, v = b[0] - a[0], b[1] - a[1]
    w, t = c[0] - a[0], c[1] - a[1]
    det = u * t - v * w
    if abs(det) < 1e-9:
        return False
    dzb, dzc = b[2] - a[2], c[2] - a[2]
    gx, gy = (t * dzb - v * dzc) / det, (u * dzc - w * dzb) / det
    return all(
        abs(z - a[2] - gx * (x - a[0]) - gy * (y - a[1])) <= 0.0005
        for _, refined in fragments
        for x, y, z in refined
    )


def _fit(mesh, materials, ground):
    if getattr(mesh, 'terrain_road_profiles_applied', False):
        return mesh
    tiles = defaultdict(list)
    for mat, sections in materials.items():
        for section in sections:
            for tile in _tiles(section.box):
                tiles[mat, tile].append(section)

    # Keep shared vertices and face-corner UVs on untouched faces. Work on
    # Blender's original tessellation so the unwritten part keeps its plane.
    removed = set()
    patch = Mesh()
    for i, (face, mat) in enumerate(zip(mesh.f, mesh.m)):
        if mat not in materials:
            continue
        points = [mesh.v[k] for k in face]
        xx, yy, _ = zip(*points)
        box = min(xx), min(yy), max(xx), max(yy)
        possible = dict.fromkeys(
            s for tile in _tiles(box) for s in tiles.get((mat, tile), ())
        )
        active = [s for s in possible if overlaps(box, s.box)]
        if not active:
            continue
        envelope = (
            min(s.box[0] for s in active),
            min(s.box[1] for s in active),
            max(s.box[2] for s in active),
            max(s.box[3] for s in active),
        )
        contacts = [s for s in active if isinstance(s, TurfContact)]
        step = 0.75 if contacts else 1.25
        if any(s.upper is not None or s.edges for s in contacts):
            step = 0.25
        uvs = _source_uv(mesh, i, points, ground)
        corners = [(*p, *uv) for p, uv in zip(points, uvs)]
        changed = False
        fragments = []
        only_contacts = all(isinstance(s, TurfContact) for s in active)

        def position(point):
            x, y, z = point[:3]
            for section in active:
                z = section.height(x, y, z, ground)
            return (x, y, z)

        for indices in _triangles(points):
            triangle = [corners[k] for k in indices]
            if only_contacts:
                pieces = list(
                    _contact_pieces(triangle, envelope, active, step, position)
                )
            else:
                pieces = [
                    (piece, [position(p) if inside else p[:3] for p in piece])
                    for piece, inside in cut_grid_cells(triangle, envelope, step=step)
                ]
            changed |= any(
                abs(v[2] - p[2]) > 1e-8
                for piece, vertices in pieces
                for p, v in zip(piece, vertices)
            )
            if len(pieces) > 1:
                graded = [position(p) for p in triangle]
                if _same_plane(graded, pieces):
                    pieces = [(triangle, graded)]
            fragments.extend(pieces)
        if changed:
            removed.add(i)
            for piece, vertices in fragments:
                append_patch_triangles(patch, piece, vertices, mat)

    result = clone_unselected_faces(mesh, removed)
    result.extend(patch)
    result.terrain_road_profiles_applied = True
    return result


def apply(base, colors):
    """Apply after the regional beds and final road finishes, before tree contact sync."""
    if getattr(base['terrain'], 'terrain_road_profiles_applied', False):
        return
    specs = json.loads(Path(__file__).with_suffix('.json').read_text())
    sections = [RoadSection(row) for row in specs]
    by_material = defaultdict(list)
    for section in sections:
        by_material[colors[section.material]].append(section)
    roads = _fit(base['roads'], by_material, False)
    contacts = _contacts({**base, 'roads': roads}, colors)
    contacts['terrain'] = sections + contacts['terrain']
    fitted = {'roads': roads}
    for name, areas in contacts.items():
        if areas:
            material = 'green' if name == 'green' else 'grass'
            fitted[name] = _fit(
                base[name], {colors[material]: areas}, name == 'terrain'
            )
    base.update(fitted)
