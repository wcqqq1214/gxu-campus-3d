"""Vertical alignment of existing motor roads in campus metres, before final turf contacts."""

import heapq
import json
import math
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from statistics import median

from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

from terrain_patch import smooth

ROOT = Path(__file__).resolve().parents[1]
DRIVE = {
    'residential',
    'living_street',
    'tertiary',
    'secondary',
    'primary',
    'service',
    'unclassified',
    'trunk',
    'tertiary_link',
    'secondary_link',
    'trunk_link',
    'primary_link',
}
PAVEMENT = ('road', 'asphalt', 'roadYellow', 'roadWhite', 'materialsGrassPaver')


def read(name):
    return json.loads((ROOT / name).read_text())


def public(name):
    return read('public/data/' + name + '.json')


def stations(line, spacing):
    """Include mapped vertices so different ways sharing a node share its datum."""
    for a, b in zip(line, line[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        count = math.ceil(math.hypot(dx, dy) / spacing)
        for j in range(count):
            yield (a[0] + dx * j / count, a[1] + dy * j / count)
    yield tuple(line[-1][:2])


def kd(points):
    tree = KDTree(len(points))
    for i, (x, y) in enumerate(points):
        tree.insert((x, y, 0), i)
    tree.balance()
    return tree


def layout(buildings, road_landings):
    geography = read('public/data/geography.geojson')
    lon, lat = geography['metadata']['region']['center']
    east = 111320 * math.cos(math.radians(lat))
    survey = {s['id']: s['displayXY'] for s in read('data/east-road-survey.json')}
    infrastructure = public('infrastructure')
    corridor_ids = {s['osmId'] for s in infrastructure['corridor']['sourceWays']}
    rows = defaultdict(list)
    for ring in public('campus-boundary')['rings']:
        for a, b in zip(ring, ring[1:] + ring[:1]):
            for j in range(
                math.floor(min(a[1], b[1]) / 20), math.floor(max(a[1], b[1]) / 20) + 1
            ):
                rows[j].append((a, b))

    def on_campus(x, y):
        return (
            sum(
                (a[1] > y) != (b[1] > y)
                and x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
                for a, b in rows[math.floor(y / 20)]
            )
            % 2
        )

    gates = [
        l for l in public('landmarks') if 'gate' in l['id'] and l['id'] != 'time-gate'
    ]

    def at_gate(x, y):
        return any(
            abs(x - u) < 48 and math.hypot(x - u, y - v) < 48
            for u, v in (g['center'] for g in gates)
        )

    axes, anchors, footways = [], [], []
    for feature in geography['features']:
        p, geo = feature['properties'], feature['geometry']
        if p.get('kind') != 'roads' or geo['type'] not in (
            'LineString',
            'MultiLineString',
        ):
            continue
        way, tags = feature['id'], p['tags']
        hw = tags.get('highway')
        if way in corridor_ids or hw not in DRIVE | {'steps'}:
            continue
        for coords in (
            [geo['coordinates']] if geo['type'] == 'LineString' else geo['coordinates']
        ):
            line = survey.get(way) or [
                ((x - lon) * east, (y - lat) * 111320) for x, y in coords
            ]
            if hw == 'steps':
                footways.append((line, 1.02))
                continue
            if any(
                tags.get(k) not in (None, 'no', '0')
                for k in ('bridge', 'layer', 'tunnel')
            ):
                if way != 'way/760193721':
                    anchors.append((line, 3))
                continue
            if tags.get('motor_vehicle') == 'no' or tags.get('vehicle') == 'no':
                continue
            width = {
                'residential': 8,
                'tertiary': 12,
                'secondary': 14,
                'primary': 18,
            }.get(hw, 5)
            run = []
            clipped = False
            for x, y in stations(line, 3):
                if on_campus(x, y) or at_gate(x, y):
                    if not run and clipped:
                        anchors.append(([(x, y)], 2))
                    run.append((x, y))
                elif run:
                    if len(run) >= 2:
                        axes.append((way, hw, width / 2, run))
                        anchors.append(([run[-1]], 2))
                    run = []
                else:
                    clipped = True
            if len(run) >= 2:
                axes.append((way, hw, width / 2, run))
    # A stair toe, surveyed entrance, or a separate deck occupies the same XY
    # as the ordinary grade. Pin that contact and ease back onto the network.
    for bridge in infrastructure['bridges']:
        anchors.extend(
            [
                (bridge['underpass'], bridge['underpassWidth'] / 2 + 1),
                (bridge['upper'], bridge['deckWidth'] / 2 + 1),
            ]
        )
    for bridge in infrastructure['lakeBridges']:
        if bridge['osmId'] == 'way/760193721':
            continue
        anchors.append((bridge['path'], bridge['width'] / 2 + 3))
    north = public('north-campus')['underpass']
    anchors.append((north['axis'], north['cutHalfWidth'] + 1))
    for join in public('campus-roads')['bridgeJoins']:
        anchors.append((join['axis'], 6))
        anchors.append((join['mask'], 0.7))
    anchors.append((read('data/library-south-road-profile.json')['sections'], 8))
    for item in public('landmarks'):
        if 'gate' in item['id']:
            x0, y0, x1, y1 = item['bounds']
            anchors.append(([(x0, y0), (x1, y1)], 4))
    for site in public('sites')['sites']:
        poly = site['pavingPolygon']
        anchors.append((poly + poly[:1], 1.0))
    # These independent decks extend past their OSM endpoints. Use the
    # authored outer cross-sections and the north overpass repair limits.
    from east_lake_bridges import CROSSINGS
    from east_lake_junctions import ISLAND_ARMS, NORTH_ARMS, SOUTH_ARMS
    from liangfeng_lake_bridge import EAST, WEST, axis

    anchors.append(([(WEST, axis(WEST)), (EAST, axis(EAST))], 7.2))
    for arms in (NORTH_ARMS, SOUTH_ARMS, ISLAND_ARMS):
        for start, end, _ in arms:
            anchors.append(([start, end.xy], end.half + 0.5))
    for profile in CROSSINGS.values():
        for row in profile.landings:
            if row:
                anchors.append(([row.point(-row.half), row.point(row.half)], 2))
    for row in north['upperRoadRepairs']:
        anchors.append(([row['a'], row['b']], row['width'] / 2 + 1))
    anchors.append(([(188.56, 37.505), (189.591, 39.277)], 2.0))
    gate = next(g for g in gates if g['id'] == 'east-campus-north-gate')
    angle = math.radians(gate['frontBearing'])
    x, y = gate['center']
    anchors.append(
        ([(x, y), (x + 10.8 * math.sin(angle), y + 10.8 * math.cos(angle))], 4.1)
    )
    footings = []
    for record in buildings:
        for polygon in record.get('polygons', ()):
            ring = polygon[0]
            footings.append((ring + ring[:1], 0.8))
    # Civil platform and forecourt are late export splits of base['roads'].
    # Their distinct junctions therefore participate in the very same solve.
    from road_landing_geometry import world

    for entry in road_landings:
        half = entry['halfWidth'] + entry['sideFeather']
        anchors.append(([world(entry, -half, 1), world(entry, half, 1)], 3.5))
    return axes, anchors, footings, footways


class Pins:
    def __init__(self, lines):
        self.cells = defaultdict(list)
        for line, radius in lines:
            for a, b in zip(line, line[1:] or line):
                x, y = a[:2]
                dx, dy = b[0] - x, b[1] - y
                d2 = dx * dx + dy * dy
                margin = radius + 8
                for i in range(
                    math.floor((min(x, b[0]) - margin) / 16),
                    math.floor((max(x, b[0]) + margin) / 16) + 1,
                ):
                    for j in range(
                        math.floor((min(y, b[1]) - margin) / 16),
                        math.floor((max(y, b[1]) + margin) / 16) + 1,
                    ):
                        self.cells[i, j].append((x, y, dx, dy, d2, radius))

    def release(self, x, y):
        gap = 8
        for a, b, dx, dy, d2, r in self.cells.get(
            (math.floor(x / 16), math.floor(y / 16)), ()
        ):
            u, v = x - a, y - b
            t = max(0, min(1, (u * dx + v * dy) / d2)) if d2 else 0
            gap = min(gap, math.hypot(u - t * dx, v - t * dy) - r)
            if gap <= 0:
                return 0
        return smooth(gap / 8)


def envelope(values, edges, slope):
    """Upper bound reachable from every station along the actual road graph."""
    out = values.copy()
    heap = [(h, i) for i, h in enumerate(out)]
    heapq.heapify(heap)
    while heap:
        h, i = heapq.heappop(heap)
        if h != out[i]:
            continue
        for j, length in edges[i].items():
            limit = h + slope * length
            if limit < out[j]:
                out[j] = limit
                heapq.heappush(heap, (limit, j))
    return out


def align(values, edges, tolerances=None):
    # Average the two Lipschitz envelopes. A spike or isolated pit must not
    # dictate the level of an entire street. Diffuse short changes in grade.
    a = envelope(values, edges, 0.064)
    b = envelope([-v for v in values], edges, 0.064)
    heights = [(lo - hi) / 2 for lo, hi in zip(a, b)]
    # An entrance or a road immediately beside a plinth is an actual control
    # point. Propagate its permissible elevation along the road, not across
    # the lane. This prevents a steep bank beside a level building frontage.
    if tolerances is not None:
        high = envelope([v + t for v, t in zip(values, tolerances)], edges, 0.072)
        low = envelope([-v + t for v, t in zip(values, tolerances)], edges, 0.072)
        heights = [
            min(h, max(-l, z)) if h >= -l else (h - l) / 2
            for h, l, z in zip(high, low, heights)
        ]
    for _ in range(9):
        result = heights.copy()
        for i, adjacent in enumerate(edges):
            if len(adjacent) < 2:
                continue
            weights = [(1 / max(0.15, d), heights[j]) for j, d in adjacent.items()]
            result[i] = 0.5 * heights[i] + 0.5 * sum(w * h for w, h in weights) / sum(
                w for w, h in weights
            )
        heights = result
    low = envelope(heights, edges, 0.072)
    high = envelope([-z for z in heights], edges, 0.072)
    return [(a - b) * 0.5 for a, b in zip(low, high)]


@lru_cache(maxsize=1)
def north_entrance():
    # Use the prepared, clipped entrance polygon; the other north 'path'
    # polygons are explicitly labelled walks and are not vehicle axes.
    record = next(
        g for g in public('north-campus')['grounds'] if g['id'] == 'east-entrance'
    )
    verts = record['vertices']
    flat = record['triangles']
    triangles = [flat[i : i + 3] for i in range(0, len(flat), 3)]
    plan = BVHTree.FromPolygons(
        [(x, y, 0) for x, y in verts], triangles, all_triangles=True
    )

    def contains(x, y):
        return (
            183 < x < 227
            and 1144 < y < 1248
            and plan.find_nearest((x, y, 0), 0.03)[0] is not None
        )

    line = []
    for y in range(1149, 1244, 2):
        xs = []
        for face in triangles:
            ring = [verts[i] for i in face]
            for a, b in zip(ring, ring[1:] + ring[:1]):
                if min(a[1], b[1]) <= y < max(a[1], b[1]):
                    xs.append(a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]))
        if xs:
            line.append(((min(xs) + max(xs)) * 0.5, y))
    return contains, line


def driving_mesh(base, colors):
    from geometry import Mesh

    north = base.get('north-campus-roads')
    if north is None:
        return base['roads']
    surface = Mesh()
    surface.v = list(base['roads'].v)
    surface.f = list(base['roads'].f)
    surface.m = list(base['roads'].m)
    contains, _ = north_entrance()
    for face, mat in zip(north.f, north.m):
        if mat != colors['path']:
            continue
        pts = [north.v[i] for i in face]
        if contains(
            sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        ):
            surface.face(pts, colors['road'])
    return surface


@lru_cache(maxsize=1)
def lake_ends():
    record = next(
        b
        for b in public('infrastructure')['lakeBridges']
        if b['osmId'] == 'way/760193721'
    )
    line = record['path']
    ends = []
    for tip, inner in [(line[0], line[1]), (line[-1], line[-2])]:
        dx, dy = tip[0] - inner[0], tip[1] - inner[1]
        length = math.hypot(dx, dy)
        ends.append((tip, dx / length, dy / length, record['width'] / 2))
    return ends


def lake_tie(x, y):
    for (a, b, z), ux, uy, half in lake_ends():
        dx, dy = x - a, y - b
        if abs(dx) > 12 or abs(dy) > 12:
            continue
        along = dx * ux + dy * uy
        side = abs(dy * ux - dx * uy)
        # Hold the exact deck plane through the joint. Beyond it, the graph
        # includes this datum and supplies a graded approach on existing asphalt.
        weight = smooth((9 - abs(along)) / 7) * smooth((half + 3 - side) / 3)
        if weight:
            return z, weight
    return 0, 0


def lake_joint_geometry(mesh, colors, road):
    # The untouched concrete deck ends before the asphalt starts. Close only
    # the measured sub-metre interval, across the width of the receiving road.
    for (x, y, z), ux, uy, half in lake_ends():
        rows = []
        for off in [-half + i * 0.25 for i in range(round(half * 8) + 1)]:
            a, b = x - uy * off, y + ux * off
            end = next(
                (
                    j * 0.04
                    for j in range(1, 40)
                    if road(a + j * 0.04 * ux, b + j * 0.04 * uy) is not None
                ),
                None,
            )
            if end is None:
                rows.append(None)
                continue
            # Recess only the two overlap tips to avoid coplanar flicker.
            rows.append(
                [
                    (a + t * ux, b + t * uy, z + h)
                    for t, h in [
                        (-0.035, -0.004),
                        (0, 0),
                        (end, 0),
                        (end + 0.04, -0.005),
                    ]
                ]
            )
        for a, b in zip(rows, rows[1:]):
            if a and b:
                for j in range(3):
                    mesh.face([a[j], a[j + 1], b[j + 1], b[j]], colors['asphalt'])


def road_surface(mesh, colors):
    materials = {colors[k] for k in PAVEMENT if k in colors}
    faces = [f for f, m in zip(mesh.f, mesh.m) if m in materials]
    tree = BVHTree.FromPolygons(mesh.v, faces)

    def height(x, y):
        hit = tree.ray_cast((x, y, 100), (0, 0, -1), 200)[0]
        return hit.z if hit is not None else None

    return height


class JoinOffsets:
    def __init__(self, existing):
        self.cells = defaultdict(list)
        for row in json.loads(Path(__file__).with_suffix('.json').read_text()):
            ux, uy = row['normal']
            samples = []
            for x, y, z in row['samples']:
                current = existing(x + 0.04 * ux, y + 0.04 * uy)
                if current is not None:
                    samples.append((x, y, z - current))
            for a, b in zip(samples, samples[1:]):
                x, y, z = a
                dx, dy = b[0] - x, b[1] - y
                length2 = dx * dx + dy * dy
                for ix in range(
                    math.floor((min(x, b[0]) - 10) / 8),
                    math.floor((max(x, b[0]) + 10) / 8) + 1,
                ):
                    for iy in range(
                        math.floor((min(y, b[1]) - 10) / 8),
                        math.floor((max(y, b[1]) + 10) / 8) + 1,
                    ):
                        self.cells[ix, iy].append((a, dx, dy, length2, b[2] - z))

    def offset(self, x, y):
        best = 100
        delta = 0
        for (a, b, z), dx, dy, d2, dz in self.cells.get(
            (math.floor(x / 8), math.floor(y / 8)), ()
        ):
            u, v = x - a, y - b
            t = max(0, min(1, (dx * u + dy * v) / d2))
            gap = (u - t * dx) ** 2 + (v - t * dy) ** 2
            if gap < best:
                best = gap
                delta = z + t * dz
        return delta * smooth((10 - math.sqrt(best)) / 9)


class Network:
    def __init__(self, mesh, colors, buildings, road_landings):
        self.existing = road_surface(mesh, colors)
        self.joins = JoinOffsets(self.existing)
        axes, anchors, footings, stairs = layout(buildings, road_landings)
        self.stairs = Pins(stairs)
        _, entry = north_entrance()
        axes = axes + [('north/east-entrance', 'entrance', 18, entry)]
        self.footings = Pins(footings)
        infrastructure = public('infrastructure')
        anchors = anchors + [
            (c['path'], max(max(abs(v) for v in s[:2]) for s in c['sections']) + 0.5)
            for c in infrastructure['chunks']
            if c['kind'] == 'corridor'
        ]
        self.pins = Pins(anchors)
        self.runs = []
        points, values, edges, lookup = [], [], [], {}
        for way, hw, half, line in axes:
            chain = []
            for i, (x, y) in enumerate(line):
                a, b = line[max(0, i - 1)], line[min(i + 1, len(line) - 1)]
                dx, dy = b[0] - a[0], b[1] - a[1]
                length = math.hypot(dx, dy)
                if length < 0.001:
                    continue
                nx, ny = -dy / length, dx / length
                # Paint occupies holes in the asphalt polygon. Query the
                # actual section, even where the exact centre falls on a seam.
                samples = [
                    self.existing(x + t * nx, y + t * ny)
                    for t in (-half * 0.47, 0, half * 0.47)
                ]
                valid = [z for z in samples if z is not None]
                if not valid:
                    if len(chain) > 1:
                        self.runs.append((way, hw, half, chain))
                    chain = []
                    continue
                key = (round(x, 3), round(y, 3))
                node = lookup.get(key)
                if node is None:
                    node = lookup[key] = len(points)
                    points.append((x, y))
                    edges.append({})
                    values.append(median(valid))
                if chain:
                    last = chain[-1]
                    distance = math.dist(points[last], points[node])
                    if distance < 0.005:
                        continue
                    edges[last][node] = edges[node][last] = distance
                chain.append(node)
            if len(chain) > 1:
                self.runs.append((way, hw, half, chain))
        self.points = points
        self.junctions = {i for i, adj in enumerate(edges) if len(adj) > 2}
        # T branches in repaired OSM footprints sometimes meet the middle
        # of another way's segment without an identical source node.
        # Tie intersecting, same-level road widths in the solve as well as XY.
        memberships = defaultdict(set)
        widths = defaultdict(float)
        for way, _, half, chain in self.runs:
            for i in chain:
                memberships[i].add(way)
                widths[i] = max(widths[i], half)
        point_tree = kd(points)
        for i, p in enumerate(points):
            if not widths[i]:
                continue
            for _, j, d in point_tree.find_range((*p, 0), min(7, widths[i] + 3)):
                if (
                    j <= i
                    or not widths[j]
                    or not memberships[i].isdisjoint(memberships[j])
                ):
                    continue
                if d < min(7, widths[i] + widths[j]):
                    edges[i][j] = edges[j][i] = max(0.01, d)
        self.edges = edges
        for i, p in enumerate(points):
            z, w = lake_tie(*p)
            values[i] += w * (z - values[i])
        tolerances = [
            min(self.pins.release(*p), self.footings.release(*p)) for p in points
        ]
        levels = align(
            values,
            edges,
            [
                0.025 + 3 * t**4 * (1 - lake_tie(*p)[1])
                for p, t in zip(points, tolerances)
            ],
        )
        # Propagate the fixed lake deck datum into all adjoining arms.
        fixed = [float('inf')] * len(points)
        for tip, _, _, half in lake_ends():
            for _, i, d in point_tree.find_range((*tip[:2], 0), half + 1):
                fixed[i] = tip[2]
        hi = envelope(fixed, edges, 0.063)
        lo = envelope([-v if math.isfinite(v) else v for v in fixed], edges, 0.063)
        levels = [min(a, max(-b, h)) for a, b, h in zip(hi, lo, levels)]
        self.segments = []
        self.cells = defaultdict(list)
        # A MultiLineString can contain several service-road arms under one OSM
        # id. Each continuous arm needs its own transverse plane at the fork.
        # Treat a sharp bend as two intersecting planes for the same reason.
        for run, (_, _, half, chain) in enumerate(self.runs):
            arm = 0
            previous = None
            for i, j in zip(chain, chain[1:]):
                x, y = points[i]
                u, v = points[j]
                dx, dy = u - x, v - y
                length = math.hypot(dx, dy)
                heading = dx / length, dy / length
                if previous and sum(a * b for a, b in zip(previous, heading)) < 0.8192:
                    arm += 1
                previous = heading
                index = len(self.segments)
                self.segments.append(
                    (
                        (run, arm),
                        x,
                        y,
                        dx / length,
                        dy / length,
                        length,
                        half,
                        levels[i],
                        (levels[j] - levels[i]) / length,
                    )
                )
                r = half + 5
                for a in range(
                    math.floor((min(x, u) - r) / 8), math.floor((max(x, u) + r) / 8) + 1
                ):
                    for b in range(
                        math.floor((min(y, v) - r) / 8),
                        math.floor((max(y, v) + r) / 8) + 1,
                    ):
                        self.cells[a, b].append(index)
        for cell in self.joins.cells:
            self.cells.setdefault(cell, [])
        self.field = lru_cache(maxsize=65536)(self._field)

    def displacement(self, x, y, z):
        h, w = self.field(x, y)
        return (h - z) * w + self.joins.offset(x, y)

    def _field(self, x, y):
        ids = self.cells.get((math.floor(x / 8), math.floor(y / 8)))
        if not ids:
            return 0, 0
        nearest = {}
        for i in ids:
            way, a, b, ux, uy, length, half, z, g = self.segments[i]
            dx, dy = x - a, y - b
            s = min(length, max(0, dx * ux + dy * uy))
            dist = math.hypot(dx - s * ux, dy - s * uy)
            if dist < half + 5 and (way not in nearest or dist < nearest[way][0]):
                side = abs(dx * uy - dy * ux)
                nearest[way] = (dist, half, z + s * g - 0.014 * side)
        if not nearest:
            return 0, 0
        # Blended planes resolve T/Y junctions and crossing ribbons to a
        # single elevation, independent of the original face's material/owner.
        # Separate carriageways on different terraces can be only a verge
        # apart. Do not average a retaining wall's upper street into its toe.
        closest = min(nearest.values(), key=lambda item: item[0] / item[1])
        total = height = strength = 0
        for dist, half, z in nearest.values():
            edge = dist - half
            weight = smooth((5 - edge) / 5) / (1 + (dist / (half + 1)) ** 4)
            weight *= smooth((1.1 - abs(z - closest[2])) / 0.6)
            height += z * weight
            total += weight
            strength = max(strength, smooth((4 - edge) / 3))
        h = height / total
        z, w = lake_tie(x, y)
        return h + (z - h) * w, strength * self.pins.release(x, y)


@lru_cache(maxsize=1)
def corridor_profile():
    chunks = [c for c in public('infrastructure')['chunks'] if c['kind'] == 'corridor']
    points, raw, held = [], [], set()
    for c in chunks:
        start = len(points) - bool(points)
        for j, p in enumerate(c['path']):
            if j and c['fence'][j] != c['fence'][j - 1]:
                held.add(start + j)
            if j in c.get('fillBays', ()) or j - 1 in c.get('fillBays', ()):
                held.add(start + j)
            if not j and points:
                assert math.dist(points[-1], p[:2]) < 0.001
                continue
            points.append(tuple(p[:2]))
            raw.append(p[2])
    edges = [{} for _ in raw]
    for i in range(1, len(raw)):
        edges[i - 1][i] = edges[i][i - 1] = math.dist(points[i], points[i - 1])
    inf = public('infrastructure')
    locks = [(b['upper'], b['deckWidth'] / 2 + 1) for b in inf['bridges']]
    locks.extend(([points[i]], 5) for i in held | {0, len(raw) - 1})
    locks.extend(([l['center']], 12) for l in public('landmarks') if 'gate' in l['id'])
    # The western residence's retaining wall sits on the existing surveyed sidewalk.
    locks.extend(([p], 8) for p in points if -554 < p[1] < -450 and 60 < p[0] < 180)
    pins = Pins(locks)
    bank = [pins.release(*p) for p in points]
    fixed = [i for i, release in enumerate(bank) if release == 0]
    chain = [0]
    for i in range(1, len(points)):
        chain.append(chain[-1] + edges[i][i - 1])
    # Each interval has exact abutment/entrance endpoints. If their given
    # elevation difference requires a steeper span, retain that mean grade.
    smooth_levels = align(raw, edges)
    graded = raw.copy()
    for first, last in zip(fixed, fixed[1:]):
        if last == first + 1:
            continue
        slope = max(0.064, abs(raw[last] - raw[first]) / (chain[last] - chain[first]))
        values = []
        for i in range(first, last + 1):
            a = slope * (chain[i] - chain[first])
            b = slope * (chain[last] - chain[i])
            lower = max(raw[first] - a, raw[last] - b)
            upper = min(raw[first] + a, raw[last] + b)
            values.append(max(lower, min(upper, smooth_levels[i])))
        seg = [
            {j - first: d for j, d in edges[i].items() if first <= j <= last}
            for i in range(first, last + 1)
        ]
        lower = envelope(values, seg, slope)
        upper = envelope([-z for z in values], seg, slope)
        graded[first : last + 1] = [(a - b) / 2 for a, b in zip(lower, upper)]
    delta = [a - b for a, b in zip(graded, raw)]
    tree = kd(points)

    @lru_cache(maxsize=32768)
    def correction(x, y):
        _, i, _ = tree.find((x, y, 0))
        best = None
        for j in range(max(0, i - 1), min(len(raw) - 1, i + 1)):
            a, b = points[j : j + 2]
            dx, dy = b[0] - a[0], b[1] - a[1]
            length = edges[j][j + 1]
            t = max(0, min(1, ((x - a[0]) * dx + (y - a[1]) * dy) / length**2))
            dist = math.hypot(x - a[0] - t * dx, y - a[1] - t * dy)
            if best is None or dist < best[0]:
                # Camber also carries curb, paint, lamp bases and the shoulder.
                side = ((y - a[1]) * dx - (x - a[0]) * dy) / length
                dz = (
                    delta[j] * (1 - t)
                    + delta[j + 1] * t
                    - 0.014
                    * max(-7, min(7, side))
                    * ((1 - t) * bank[j] + t * bank[j + 1])
                )
                best = dist, dz
        return best

    return correction


def grade_corridor(mesh):
    """Shared component displacement on both road_chunk LODs, including their paint."""
    if getattr(mesh, 'vehicle_corridor_graded', False):
        return mesh
    correction = corridor_profile()
    mesh.vehicle_corridor_graded = True
    mesh.v = [(x, y, z + correction(x, y)[1]) for x, y, z in mesh.v]
    return mesh


class Roadbed:
    """Transfer the grade to each side of the pavement without moving deep fill."""

    def __init__(self, network, mesh, colors):
        self.network = network
        # The flattened BVH gives a true nearest road edge even outside the
        # pavement. Interpolate its original Z (a sloping shoulder is not a step).
        materials = {colors[k] for k in PAVEMENT if k in colors}
        from site_geometry import mesh_triangles

        self.faces = []
        for tri, i in mesh_triangles(mesh):
            if mesh.m[i] not in materials:
                continue
            a, b, c = (mesh.v[j] for j in tri)
            det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(det) > 1e-8:
                self.faces.append(tri)
        self.vertices = mesh.v
        self.plan = BVHTree.FromPolygons(
            [(x, y, 0) for x, y, z in mesh.v], self.faces, all_triangles=True
        )
        self.at = lru_cache(maxsize=65536)(self._at)

    def _at(self, x, y):
        hit, _, i, d = self.plan.find_nearest((x, y, 0), 4.5)
        if hit is None:
            return None
        # Ray casting also selects the visible sheet where ribbons overlap.
        h = self.network.existing(hit.x, hit.y)
        if h is None:
            a, b, c = (self.vertices[k] for k in self.faces[i])
            dx, dy = hit.x - a[0], hit.y - a[1]
            bx, by, bz = (b[k] - a[k] for k in range(3))
            cx, cy, cz = (c[k] - a[k] for k in range(3))
            det = bx * cy - by * cx
            if abs(det) < 1e-9:
                return None
            h = a[2] + ((dx * cy - dy * cx) * bz + (dy * bx - dx * by) * cz) / det
        dz = self.network.displacement(hit.x, hit.y, h)
        return h, dz * smooth((4.5 - d) / 4), d


@lru_cache(maxsize=1)
def corridor_tiles():
    # Only the corridor has an independently streamed road object.
    cells = set()
    for c in public('infrastructure')['chunks']:
        if c['kind'] == 'corridor':
            for p in c['path']:
                for ix in range(
                    math.floor((p[0] - 14) / 8), math.floor((p[0] + 14) / 8) + 1
                ):
                    for iy in range(
                        math.floor((p[1] - 14) / 8), math.floor((p[1] + 14) / 8) + 1
                    ):
                        cells.add((ix, iy))

    return cells


def _apply_mesh(mesh, colors, network, bed, mode):
    """Conform long edges to the grade while retaining source UVs and face ownership."""
    from refine_roads_west import _source_uv
    from v5_roads_north import _triangles

    deck = {colors[k] for k in PAVEMENT if k in colors}
    ground = {colors[k] for k in ('grass', 'green') if k in colors}
    corr = corridor_profile()
    corridor_cells = corridor_tiles()

    @lru_cache(maxsize=131072)
    def height(x, y, z, kind):
        key = math.floor(x / 8), math.floor(y / 8)
        if kind == 'ground' and key in corridor_cells:
            distance, rise = corr(x, y)
            if distance < 8 and abs(rise) > 1e-6:
                z += rise * smooth((8 - distance) / 3)
        if key not in network.cells:
            return z
        if kind == 'deck':
            dz = network.displacement(x, y, z)
            # Keep a recessed overlapping sheet below the visible tread.
            top = network.existing(x, y)
            if top is not None and top - z > 0.008:
                dz -= min(0.012, top - z) * network.field(x, y)[1]
            return z + dz
        ref = bed.at(x, y)
        if not ref:
            return z
        top, dz, distance = ref
        if kind == 'fascia':
            return z + dz
        dz *= min(1, network.stairs.release(x, y) * 12)
        if kind == 'ground':
            if distance > 0.04:
                dz *= min(1, network.footings.release(x, y) * 12)
            # Preserve already-seated ground. Only fill a new void, or cut a
            # crest introduced by lowering this road. The far verge is pinned.
            if dz < 0:
                return z + max(dz, min(0, top + dz - 0.12 - z))
            return z + min(dz, max(0, top + dz - 0.28 - z))
        return z + dz * smooth((1.2 - abs(z - top)) / 0.7)

    # Build new corners only for edges whose midpoint departs from the fitted
    # chord. The same undirected edge decision applies to both adjacent faces.
    # Halve long straight edges too, so a narrow road crossing a DEM triangle
    # cannot disappear between the centroid and the three original corners.
    def refine(tri, kind, force, depth=0):
        a, b, c = tri
        mids = []
        for u, v in ((a, b), (b, c), (c, a)):
            length = math.hypot(u[0] - v[0], u[1] - v[1])
            if length <= 1.5:
                mids.append(None)
                continue
            mid = tuple((s + t) * 0.5 for s, t in zip(u, v))
            h = height(*mid[:3], kind)
            linear = (height(*u[:3], kind) + height(*v[:3], kind)) * 0.5
            split = length > force or abs(h - linear) > 0.020
            mids.append(mid if split and depth < 8 else None)
        if not any(mids):
            return [tri]
        # A 1-, 2-, or 3-edge split uses exactly the requested edge midpoints.
        if all(mids):
            u, v, w = mids
            parts = ((a, u, w), (u, b, v), (w, v, c), (u, v, w))
        elif sum(m is not None for m in mids) == 1:
            j = next(j for j, m in enumerate(mids) if m)
            p, q, r = tri[j:] + tri[:j]
            m = mids[j]
            parts = ((p, m, r), (m, q, r))
        else:
            j = next(j for j, m in enumerate(mids) if m is None)
            p, q, r = tri[j:] + tri[:j]
            v = mids[(j + 1) % 3]
            w = mids[(j + 2) % 3]
            parts = ((r, w, v), (p, q, v), (p, v, w))
        return [q for part in parts for q in refine(part, kind, force, depth + 1)]

    moved = split = 0
    original = mesh.v
    # All source vertices and group index ranges survive; replace just the
    # triangles that need intermediate course or shoulder/ground samples.
    coords = original.copy()
    output_faces, output_mats, output_uv = [], [], {}
    for i, (f, mat) in enumerate(zip(mesh.f, mesh.m)):
        pts = [original[k] for k in f]
        kind = (
            'ground'
            if mat in ground
            else 'deck'
            if mat in deck and mode == 'road'
            else 'shoulder'
        )
        if kind == 'deck':
            a, b = pts[:2]
            if all(
                abs((b[0] - a[0]) * (p[1] - a[1]) - (p[0] - a[0]) * (b[1] - a[1]))
                < 1e-8
                for p in pts[2:]
            ):
                kind = 'fascia'
        if (
            mode == 'north'
            and mat == colors['path']
            and any(north_entrance()[0](p[0], p[1]) for p in pts)
        ):
            kind = 'deck'
        if (mode == 'north' and mat != colors['path']) or (
            mode == 'ground' and kind != 'ground'
        ):
            active = False
        else:
            cells = [(math.floor(p[0] / 8), math.floor(p[1] / 8)) for p in pts]
            active = any(
                k in network.cells or (kind == 'ground' and k in corridor_cells)
                for k in cells
            )
            if not active and len(set(cells)) > 1:
                # Large source triangles may span a whole lane.
                xx, yy = zip(*cells)
                active = any(
                    (a, b) in network.cells
                    or (kind == 'ground' and (a, b) in corridor_cells)
                    for a in range(min(xx), max(xx) + 1)
                    for b in range(min(yy), max(yy) + 1)
                )
        pieces = []
        if active:
            levels = [height(*p, kind) for p in pts]
            length = max(
                math.hypot(p[0] - q[0], p[1] - q[1])
                for p, q in zip(pts, pts[1:] + pts[:1])
            )
            if length > 3:
                probes = [
                    tuple((a[k] + b[k]) * 0.5 for k in range(3))
                    for a, b in zip(pts, pts[1:] + pts[:1])
                ]
                probes.append(
                    tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))
                )
                probe_delta = max(abs(height(*p, kind) - p[2]) for p in probes)
            else:
                probe_delta = 0
            delta = max(abs(h - p[2]) for h, p in zip(levels, pts))
            if max(delta, probe_delta) > 0.003 and length > 3:
                uv = _source_uv(mesh, i, pts, mode == 'ground')
                corners = [(*p, *u) for p, u in zip(pts, uv)]
                for ids in _triangles(pts):
                    tri = tuple(corners[k] for k in ids)
                    pieces.extend(refine(tri, kind, 14 if kind == 'deck' else 10))
                if len(pieces) == len(f) - 2:
                    pieces = []
            for k, (x, y, z), h in zip(f, pts, levels):
                if abs(h - z) > 1e-8:
                    coords[k] = (x, y, h)
                    moved += 1
        if pieces:
            split += 1
            for tri in pieces:
                first = len(coords)
                coords.extend((p[0], p[1], height(*p[:3], kind)) for p in tri)
                output_uv[len(output_faces)] = [p[3:] for p in tri]
                output_faces.append((first, first + 1, first + 2))
                output_mats.append(mat)
        else:
            if i in mesh.face_uvs:
                output_uv[len(output_faces)] = mesh.face_uvs[i]
            output_faces.append(f)
            output_mats.append(mat)
    if moved or split:
        mesh.v, mesh.f, mesh.m, mesh.face_uvs = (
            coords,
            output_faces,
            output_mats,
            output_uv,
        )
    return moved, split


def apply(base, colors, buildings, road_landings):
    """After the regional grades, before turf clearance, seam repair and tree sync."""
    from vehicle_underpass import extend_underpass_approaches

    mesh = base['roads']
    if getattr(mesh, 'vehicle_road_graded', False):
        return extend_underpass_approaches(base, colors)
    source = driving_mesh(base, colors)
    network = Network(source, colors, buildings, road_landings)
    bed = Roadbed(network, source, colors)
    changes = {}
    for key, component in base.items():
        if key in ('roads', 'green', 'terrain', 'north-campus-roads') or key.startswith(
            ('site-road-', 'site-mainwalk-')
        ):
            mode = (
                'north'
                if key == 'north-campus-roads'
                else 'road'
                if key == 'roads'
                else 'ground'
                if key in ('terrain', 'green')
                else 'shoulder'
            )
            count = _apply_mesh(component, colors, network, bed, mode)
            if any(count):
                changes[key] = count
    lake_joint_geometry(mesh, colors, network.existing)
    bed.at.cache_clear()
    del bed.at
    network.field.cache_clear()
    del network.field

    extend_underpass_approaches(base, colors)
    mesh.vehicle_road_graded = True
    print('Vehicle road grading (moved corners, subdivided faces)', changes, flush=True)
    return changes
