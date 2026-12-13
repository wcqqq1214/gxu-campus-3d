"""Local road and walking connections at the mapped main south gate.

Horizontal placement follows the 2024-11-30 image relative to the gate and
the existing path/junction trace. Elevations are model tie-ins, in metres.
"""

import math
from itertools import pairwise

from geometry import Mesh
from south_gate_site import SITE

ORIGIN = tuple(SITE['localOrigin'])
WALK = 'site-south-gate-walkways'
FILL = 'site-south-gate-carriageway'
# Old stripe envelope. Only legacy white paint with the old one-metre phase is
# removed, including triangles on the quantized GLB boundary.
OLD_CROSSING = SITE['features']['crossing']['localMeters']

# Sections run along pavement visible at the gate, mapped paths and the two
# lips of the diagonal crossing. Each station is (east, north, top, width).
WALKS = {
    '西门洞现状铺装接头': (
        (-17.0, 4.2, -2.791, 2.24),
        (-17.0, 0.0, -2.740, 2.24),
        (-17.0, -2.99, -2.637, 2.24),
        (-17.0, -4.8, -2.660, 2.24),
    ),
    '东门洞现状铺装接头': (
        (16.35, 2.5, -2.298, 2.10),
        (16.35, -0.8, -2.359, 2.10),
        (16.35, -2.99, -2.389, 2.10),
        (16.35, -5.0, -2.435, 2.10),
    ),
    '西铺装至斑马线': (
        (-19.7, -34.7, -2.842, 2.45),
        (-20.3, -36.6, -2.817, 2.45),
        (-21.55, -38.45, -2.856, 2.35),
        (-23.0, -40.00, -2.905, 2.30),
        (-23.1, -41.15, -2.927, 2.30),
    ),
    '东铺装至沿街步道': (
        (16.3, -34.4, -2.158, 2.35),
        (17.40, -36.35, -2.155, 2.35),
        (18.22, -37.22, -2.195, 2.20),
        (18.47, -38.55, -2.231, 2.19),
    ),
    '沿街步道至东过街口': (
        (19.15, -58.2, -2.453, 2.05),
        (16.45, -56.2, -2.470, 2.23),
        (13.8, -54.8, -2.545, 2.36),
        (11.55, -52.25, -2.592, 2.38),
        (9.25, -51.25, -2.638, 2.38),
    ),
}

# The east flare links to the wider road north of the gate; the west turn
# uses the edge evident at the worn start of the crossing and the existing
# asphalt boundary. Inner rows follow the measured model lane.
FLARES = {
    '门内东侧车道路肩': (
        ((5.42, -2.995, -2.624), (5.65, -2.995, -2.625)),
        ((5.42, 0, -2.627), (6.46, 0, -2.607)),
        ((5.42, 3.334, -2.620), (7.75, 3.334, -2.594)),
        ((5.42, 6.2, -2.598), (7.75, 6.2, -2.580)),
    ),
    '斑马线西端转角路面': (
        ((-15.0, -37.38, -2.891), (-17.20, -36.75, -2.913)),
        ((-18.03, -42.06, -2.903), (-22.85, -39.10, -2.931)),
        ((-24.90, -46.22, -2.930), (-25.00, -44.82, -2.949)),
    ),
}


def removes_old_stripe(local_points):
    """Identify only the fixed, superseded bars, independent of tessellation."""
    for x, y in local_points:
        if not -16.5 < x < 12.10 or not -61.2 < y < -43.0:
            return False
        phase = x - math.floor(x)
        if 0.53 < phase < 0.97:
            return False
        for a, b in zip(OLD_CROSSING, OLD_CROSSING[1:] + OLD_CROSSING[:1]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            if dx * (y - a[1]) - dy * (x - a[0]) > 0.10 * math.hypot(dx, dy):
                return False
    return True


def crossing_stripes():
    """Pixel bands from the local Esri trace, stopping at the last clear bar."""
    for index in range(35):
        px = 129.5 + index * 3.24
        x = (px - 210.51) * 0.27515
        y = (144.116 - (273.7 + 0.452 * (px - 129.5))) * 0.27515
        yield x, y, 0.43, 5.62


def crossing_paint_top(x, width):
    """South edge of the island's yellow hatch over a stripe's full width."""
    nearest = max(x + 1.5, -1.5 - x - width, 0)
    # The existing hatch radius is 5.6 m, plus the border and a seam allowance.
    outer = 5.72
    if nearest < outer:
        return -40.97 - math.sqrt(outer**2 - nearest**2)
    return math.inf


def surface_sampler(mesh, materials):
    from mathutils.bvhtree import BVHTree

    ox, oy = ORIGIN
    source = []
    coords = []
    for face, mat in zip(mesh.f, mesh.m):
        if mat not in materials:
            continue
        points = [mesh.v[i] for i in face]
        if not (
            min(p[0] for p in points) < ox + 16
            and max(p[0] for p in points) > ox - 28
            and min(p[1] for p in points) < oy - 29
            and max(p[1] for p in points) > oy - 62
        ):
            continue
        first = len(coords)
        coords.extend((x - ox, y - oy, z) for x, y, z in points)
        source.append(tuple(range(first, len(coords))))
    tree = BVHTree.FromPolygons(coords, source)

    def sample(x, y):
        hit = tree.ray_cast((x, y, 15), (0, 0, -1), 50)[0]
        return hit.z if hit is not None else None

    return sample


def world(point):
    x, y, z = point
    return ORIGIN[0] + x, ORIGIN[1] + y, z


def quad(mesh, points, material):
    a, b, c, d = points
    for tri in ((a, b, c), (a, c, d)):
        edge1 = tuple(tri[1][i] - tri[0][i] for i in range(2))
        edge2 = tuple(tri[2][i] - tri[0][i] for i in range(2))
        clockwise = edge1[0] * edge2[1] < edge1[1] * edge2[0]
        mesh.face([world(p) for p in (tri[::-1] if clockwise else tri)], material)


def mouth_mesh(asphalt):
    out = Mesh()
    for name, rows in FLARES.items():
        part = Mesh()
        for a, b in pairwise(rows):
            quad(part, [*a, *reversed(b)], asphalt)
        out.add_part(name, part)
    return out


def walk_mesh(paving, curb):
    out = Mesh()
    for name, rows in WALKS.items():
        top, skirt = Mesh(), Mesh()
        sections = []
        for i, (x, y, z, width) in enumerate(rows):
            a = rows[max(0, i - 1)]
            b = rows[min(i + 1, len(rows) - 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            half = width / (2 * math.hypot(dx, dy))
            sections.append(
                (
                    (x + dy * half, y - dx * half, z - width * 0.008),
                    (x - dy * half, y + dx * half, z + width * 0.008),
                )
            )
        for a, b in pairwise(sections):
            quad(top, [*a, *reversed(b)], paving)
        outline = [row[0] for row in sections] + [row[1] for row in reversed(sections)]
        for a, b in zip(outline, outline[1:] + outline[:1]):
            skirt.face(
                [
                    world(v)
                    for v in (
                        a,
                        b,
                        (b[0], b[1], b[2] - 0.57),
                        (a[0], a[1], a[2] - 0.57),
                    )
                ],
                curb,
            )
        top.extend(skirt)
        out.add_part(name, top)
    return out


def crossing_mesh(sample, white):
    """Drape each narrow stripe on asphalt; fill at the stitched west return."""
    mesh = Mesh()

    def point(x, y):
        z = sample(x, y)
        return x, y, z + 0.018

    for x, y, width, length in crossing_stripes():
        top = min(y, crossing_paint_top(x, width))
        end = y - length
        if top <= end:
            continue
        count = math.ceil((top - end) / 0.30)
        for i in range(count):
            a = top + (end - top) * i / count
            b = top + (end - top) * (i + 1) / count
            # Leave the original raised footway and the adjacent paint gap clear.
            if any(
                sample(xx, yy) is None
                for xx in (x, x + width, x + width + 0.23)
                for yy in (a, b)
            ):
                continue
            quad(
                mesh,
                [
                    point(x, a),
                    point(x + width, a),
                    point(x + width, b),
                    point(x, b),
                ],
                white,
            )
    return mesh


def access_meshes(roads, colors):
    walk = walk_mesh(colors['gatePaving'], colors['curb'])
    flare = mouth_mesh(colors['asphalt'])
    strips = surface_sampler(roads, {colors['asphalt']})
    returns = surface_sampler(flare, {colors['asphalt']})
    street_walk = surface_sampler(roads, {colors['path']})
    new_walk = surface_sampler(walk, {colors['gatePaving']})

    def height(x, y):
        values = [z for z in (strips(x, y), returns(x, y)) if z is not None]
        if not values:
            return None
        z = max(values)
        if any(p is not None and p >= z for p in (street_walk(x, y), new_walk(x, y))):
            return None
        return z

    stripe = crossing_mesh(height, colors['roadWhite'])
    flare.add_part('斑马线实景重定位', stripe)
    return {WALK: walk, FILL: flare}


def apply(base, colors):
    roads = base['roads']
    ox, oy = ORIGIN
    keep = []
    for i, (face, mat) in enumerate(zip(roads.f, roads.m)):
        if mat == colors['roadWhite'] and removes_old_stripe(
            [(roads.v[j][0] - ox, roads.v[j][1] - oy) for j in face]
        ):
            continue
        keep.append(i)
    roads.f = [roads.f[i] for i in keep]
    roads.m = [roads.m[i] for i in keep]
    roads.face_uvs = {
        j: roads.face_uvs[i] for j, i in enumerate(keep) if i in roads.face_uvs
    }
    base.update(access_meshes(roads, colors))
