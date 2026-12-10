"""Seat the southwest teaching blocks and their finished drives on the final ground."""

import json
from functools import lru_cache
from itertools import groupby
from math import ceil, floor
from pathlib import Path

from mathutils.bvhtree import BVHTree

from geometry import Mesh
from lakes_east import _plane
from refine_roads_west import _bands, _source_uv
from shore_geometry import bounds, overlaps
from site_geometry import inside, mesh_triangles, ring_distance
from terrain_patch import append_patch_triangles, clone_unselected_faces, smooth

DATA = Path(__file__).resolve().parents[1] / 'public' / 'data'
# Horizontal finished surfaces in these windows constrain the soil. Civil's
# east entrance beyond the south kerb has its own split levels and stone walls.
DRIVES = (
    (-632, -805, -603, -785),  # platform east turn
    (-633, -942, -602, -851),  # physics east street and south return
    (-616, -879.0, -501, -868),  # materials north drive
    (-514, -936, -503, -925),  # materials south drive
)
PADS = {
    'way/759129515',  # teaching five
    'way/880036326',  # teaching four, attached to two higher north wings
    'way/759079685',  # engineering training
    'way/759079682',  # green energy centre
    'way/759080586',  # inorganic materials
    'way/759079684',  # lightning lab
}
PLINTHS = {'way/759079682', 'way/759080586', 'way/759079684'}
FEATHER = 8.0
STEP = 1.5
# The two sheets on the platform's east service bend step 0.61 m across
# the same XY. The unbroken ends at N-801 and N-795 establish this plane.
TURN = (-644, -803, -630, -793)
MATERIALS_CORNER = (-613, -891, -598, -877)


def turn_weight(x, y):
    return smooth(margin(x, y, TURN) / 2.8)


def turn_level(x, y):
    return 4.18 - 0.066 * (x + 639) - 0.30 * (y + 798)


def margin(x, y, box):
    return min(x - box[0], y - box[1], box[2] - x, box[3] - y)


def expand(box, radius):
    x, y, u, v = box
    return x - radius, y - radius, u + radius, v + radius


def distance(x, y, ring):
    return 0.0 if inside((x, y), ring) else ring_distance((x, y), ring)


def paving_surface(base, colors, regions):
    """Nearest walkable edge in plan; carry its level briefly onto the shoulder."""
    tops = Mesh()
    finishes = {
        colors[k]
        for k in (
            'road',
            'asphalt',
            'path',
            'pavingRed',
            'drainStone',
            'slate',
            'lightningGrassBlock',
        )
    }
    for name in (
        'roads',
        'site-lightning-north',
        'site-mathematics-north-connection',
    ):
        mesh = base[name]
        for face, mat in zip(mesh.f, mesh.m):
            if mat not in finishes:
                continue
            points = [mesh.v[i] for i in face]
            box = bounds(points)
            if any(overlaps(box, area) for area in regions):
                tops.face(points, mat)

    triangles = []
    planes = []
    for ids, _ in mesh_triangles(tops):
        a, b, c = [tops.v[i] for i in ids]
        u, v = b[0] - a[0], b[1] - a[1]
        s, t = c[0] - a[0], c[1] - a[1]
        det = u * t - s * v
        if det < 1e-7:
            continue
        dx = ((b[2] - a[2]) * t - (c[2] - a[2]) * v) / det
        dy = (u * (c[2] - a[2]) - s * (b[2] - a[2])) / det
        if dx * dx + dy * dy < 1:
            triangles.append(ids)
            planes.append((a, dx, dy))
    real = BVHTree.FromPolygons(tops.v, triangles, all_triangles=True)
    plan = BVHTree.FromPolygons(
        [(x, y, 0) for x, y, z in tops.v], triangles, all_triangles=True
    )

    def rim(x, y):
        pt, _, i, d = plan.find_nearest((x, y, 0), 2.5)
        if pt is None:
            return None
        # Where the branch joins the platform road, two asphalt sheets
        # overlap. Sample the visible tread, also at their shared shoulder.
        hit = real.ray_cast((pt.x, pt.y, 80), (0, 0, -1))[0]
        a, dx, dy = planes[i]
        z = hit.z if hit else a[2] + dx * (pt.x - a[0]) + dy * (pt.y - a[1])
        return z, smooth((2.5 - d) / 1.6)

    return rim, real


def apply(base, colors):
    buildings = {b['id']: b for b in json.loads((DATA / 'buildings.json').read_text())}
    plaza = next(
        s['vertices']
        for s in json.loads((DATA / 'surfaces.json').read_text())
        if s['id'] == 'way/685682491'
    )
    plaza_box = expand(bounds(plaza), 3)
    pads = [
        (
            key,
            buildings[key]['polygons'][0][0],
            buildings[key]['elevation'],
            expand(buildings[key]['bounds'], FEATHER),
        )
        for key in sorted(PADS)
    ]
    # The northwest corner stands 0.61 m into the lawn below the north drive.
    # Restrict the cut to that wing; the high east terrace meets stone walls.
    materials = buildings['relation/11564999']
    pads.append(
        (
            materials['id'],
            materials['polygons'][0][0],
            materials['elevation'],
            MATERIALS_CORNER,
        )
    )
    neighbors = [
        buildings[k]['polygons'][0][0]
        for k in ('way/759129514', 'way/880036327', 'way/957404987')
    ]
    regions = [TURN, *DRIVES, plaza_box, *(p[3] for p in pads)]
    # Only the road material occupies this bend. Refit its cut edges together
    # with the soil; retain a small positive separation between overlapping
    # treads and their underside. The west fork has an intact upper tread.
    road_mesh = base['roads']
    for i, (x, y, z) in enumerate(road_mesh.v):
        if TURN[0] < x < TURN[2] and TURN[1] < y < TURN[3]:
            weight = 0.98 * turn_weight(x, y)
            road_mesh.v[i] = (x, y, z + weight * (turn_level(x, y) - z))
    rim, surface = paving_surface(base, colors, regions)

    @lru_cache(maxsize=60000)
    def targets(x, y):
        pad = None
        for key, ring, datum, box in pads:
            if margin(x, y, box) <= 0:
                continue
            wall_distance = distance(x, y, ring)
            weight = smooth((FEATHER - wall_distance) / (FEATHER - 1.4))
            if key == 'relation/11564999':
                weight *= smooth(margin(x, y, box) / 2)
            if key in ('way/880036326', 'way/759079685'):
                # The neighboring building has a different finished floor on
                # the party wall. Transition inside our wing up to that wall.
                weight *= smooth(min(distance(x, y, r) for r in neighbors) / 4)
            if weight:
                # Keep the existing exposed plinth of the three service buildings.
                lower = datum - (0.30 if key in PLINTHS else 0.04)
                pad = lower, datum - 0.04, weight, wall_distance
                break
        drive = max(margin(x, y, box) for box in DRIVES)
        plaza_weight = (
            smooth((3 - distance(x, y, plaza)) / 2)
            if margin(x, y, plaza_box) > 0
            else 0
        )
        road = None
        if pad or drive > 0 or plaza_weight:
            sample = rim(x, y)
            if sample:
                top, w = sample
                strength = max(plaza_weight, smooth(drive / 2))
                if pad:
                    strength *= smooth((pad[3] - 0.35) / 1.4)
                if plaza_weight:
                    # The existing plaza carries real steps. Use the lower lip
                    # where the soil grid spans two treads.
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        hit = surface.ray_cast((x + dx, y + dy, 80), (0, 0, -1))[0]
                        if hit:
                            top = min(top, hit.z)
                road = top, w, strength, plaza_weight
        return pad, road

    def grade(x, y, z):
        original = z
        if weight := turn_weight(x, y):
            z += 0.98 * weight * (turn_level(x, y) - 0.08 - z)
        pad, road = targets(x, y)
        if pad:
            low, high, weight, _ = pad
            z += weight * (min(high, max(low, z)) - z)
        if road:
            top, w, strength, plaza_weight = road
            # Preserve good clearances, including the surveyed civil kerbs.
            # The plaza's paving is above this mapped road, including its inlays.
            target = min(max(z, top - 0.14), top - 0.085)
            if plaza_weight:
                target = top - 0.075
            # At the platform's eastern intersection and the northwest turn,
            # adjacent treads differ in grade inside one soil cell.
            if -631 < x < -617 and -800 < y < -789:
                target = min(z, top - 0.20)
            if -615 < x < -608 and -879 < y < -869:
                target = min(max(z, top - 0.30), top - 0.20)
            if pad and not strength:
                # A neighboring drive only limits the exterior shoulder. Keep
                # the floor at the wall where its mapped extension runs inside.
                low = min(original, top - 0.35)
                high = max(original, top - 0.085)
                target = min(high, max(low, z))
                strength = smooth(pad[3] / 1.2)
            z += w * strength * (target - z)
        return z

    base['terrain'] = refit_soil(base['terrain'], colors['grass'], regions, grade)


def refit_soil(mesh, grass, regions, grade):
    originals = []
    local = Mesh()
    for i, (face, mat) in enumerate(zip(mesh.f, mesh.m)):
        if mat == grass:
            pts = [mesh.v[k] for k in face]
            box = bounds(pts)
            if any(overlaps(box, r) for r in regions):
                local.face(pts, mat, _source_uv(mesh, i, pts, True))
                originals.append(i)

    changed = set()
    patch = Mesh()
    for fi, triangles in groupby(mesh_triangles(local), key=lambda row: row[1]):
        uvs = dict(zip(local.f[fi], local.face_uvs[fi]))
        replacement = Mesh()
        moved = False
        for indices, _ in triangles:
            poly = [(*local.v[i], *uvs[i]) for i in indices]
            plane = [(x, y, grade(x, y, z)) for x, y, z, *_ in poly]
            x0, y0, x1, y1 = bounds(poly)
            # The materials wall and the south kerb are only 1.5 m apart.
            step = 0.5 if overlaps((x0, y0, x1, y1), MATERIALS_CORNER) else STEP
            xs = [i * step for i in range(floor(x0 / step) + 1, ceil(x1 / step))]
            ys = [i * step for i in range(floor(y0 / step) + 1, ceil(y1 / step))]
            a, b, c = plane
            det = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            planar = True
            pieces = []
            for row in _bands(poly, 1, ys):
                for cell in _bands(row, 0, xs):
                    pts = [(x, y, grade(x, y, z)) for x, y, z, *_ in cell]
                    moved |= any(abs(p[2] - q[2]) > 1e-7 for p, q in zip(pts, cell))
                    if planar and abs(det) > 1e-9:
                        planar = all(abs(p[2] - _plane(p, plane)) < 0.002 for p in pts)
                    pieces.append((cell, pts))
            if planar:
                replacement.face(plane, local.m[fi], [q[3:] for q in poly])
            else:
                for cell, pts in pieces:
                    append_patch_triangles(replacement, cell, pts, local.m[fi])
        if moved:
            changed.add(originals[fi])
            patch.extend(replacement)
    out = clone_unselected_faces(mesh, changed)
    out.extend(patch)
    return out
