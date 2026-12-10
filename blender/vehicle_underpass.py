"""Lengthen the two exposed north-campus ramps along their existing carriageways."""

import json
import math
from functools import lru_cache
from pathlib import Path

from geometry import Mesh
from infrastructure import frames
from refine_roads_west import _bands, _source_uv
from terrain_patch import smooth
from v5_roads_north import _triangles


class Approach:
    def __init__(self, path, covered_end, floor, config):
        tip, inner = path[:2]
        self.origin = tip[:2]
        self.grade_span = abs(covered_end - tip[4])
        self.floor = floor
        self.drop = config['drop']
        self.mouth = tip[2] - self.drop
        length = math.dist(tip[:2], inner[:2])
        self.outward = tuple((tip[k] - inner[k]) / length for k in (0, 1))
        self.arms = []
        xs, ys = [tip[0]], [tip[1]]
        for arm in config['arms']:
            x, y = arm['end']
            length = math.dist((x, y), self.origin)
            ux, uy = (x - tip[0]) / length, (y - tip[1]) / length
            reach = arm.get('reach', length)
            self.arms.append((ux, uy, reach))
            xs.append(tip[0] + reach * ux)
            ys.append(tip[1] + reach * uy)
        self.bounds = (min(xs) - 12, min(ys) - 12, max(xs) + 12, max(ys) + 12)

    @staticmethod
    def eased_distance(distance):
        # Integral of a linear 0-to-1 grade over a 4 m vertical curve.
        return distance**2 / 8 if distance < 4 else distance - 2

    def floor_height(self, distance):
        return self.floor + (self.mouth - self.floor) * self.eased_distance(
            distance
        ) / self.eased_distance(self.grade_span)

    def offset(self, x, y):
        x -= self.origin[0]
        y -= self.origin[1]
        along = x * self.outward[0] + y * self.outward[1]
        if along < -8:
            return 0
        # Across the old mouth, keep the entire original 5 m section on a
        # single datum, even where the two southern service roads fan out.
        best = 0
        for ux, uy, reach in self.arms:
            # Both arms of the Y have the same chainage at a given radius.
            # The cross-street projection would import the deeper leg's cut.
            station = math.hypot(x, y) if len(self.arms) > 1 else x * ux + y * uy
            lateral = abs(y * ux - x * uy)
            blend = smooth(max(0, min(1, along / 6)))
            station = max(0, along * (1 - blend) + station * blend)
            side = abs(y * self.outward[0] - x * self.outward[1])
            lateral = side * (1 - blend) + lateral * blend
            if station >= reach or lateral >= 10:
                continue
            cut = (
                self.drop
                * self.eased_distance(reach - station)
                / self.eased_distance(reach)
            )
            best = max(best, cut * smooth((10 - lateral) / 5))
        return -best * smooth((along + 8) / 8)


def _refit_open_ramps(mesh, colors, passage, sides):
    path = passage['path']
    lo, hi = passage['coveredRange']
    targets = {}
    for row, (ux, uy) in zip(path, frames(path)):
        x, y, z, _, s = row
        if lo <= s <= hi:
            continue
        side, dist = (sides[0], lo - s) if s < lo else (sides[1], s - hi)
        new = side.floor_height(dist)
        for v in (-passage['clearWidth'] / 2, passage['clearWidth'] / 2):
            px, py = x - uy * v, y + ux * v
            for mat, offset in (('road', 0), ('paleRoof', -0.1)):
                targets[
                    colors[mat], round(px, 3), round(py, 3), round(z + offset, 3)
                ] = new + offset
    # The top of the open retaining walls meets the excavated shoulder.
    # Floor/toe and coping use different offsets until they meet at the mouth.
    moved = set()
    for face, mat in zip(mesh.f, mesh.m):
        if mat not in (colors['road'], colors['paleRoof'], colors['white']):
            continue
        for i in face:
            if i in moved:
                continue
            x, y, z = mesh.v[i]
            key = mat, round(x, 3), round(y, 3), round(z, 3)
            new = targets.get(key)
            if new is None:
                new = z + sum(side.offset(x, y) for side in sides)
            if abs(new - z) > 1e-7:
                mesh.v[i] = (x, y, new)
                moved.add(i)
    return len(moved)


def _cut_approach(mesh, sides, ground):
    @lru_cache(maxsize=8192)
    def offset(x, y):
        return sum(side.offset(x, y) for side in sides)

    def fit(x, y, z, _mat):
        return z + offset(x, y)

    return _cut_windows(mesh, [side.bounds for side in sides], ground, fit)


def _cut_windows(mesh, windows, ground, fit):
    cut = Mesh()
    replaced = set()
    ymin = min(b[1] for b in windows)
    ymax = max(b[3] for b in windows)
    for i, (face, mat) in enumerate(zip(mesh.f, mesh.m)):
        pts = [mesh.v[k] for k in face]
        ys = [p[1] for p in pts]
        if max(ys) < ymin or min(ys) > ymax:
            continue
        xx = [p[0] for p in pts]
        for xl, yb, xr, yt in windows:
            if max(xx) < xl or min(xx) > xr or max(ys) < yb or min(ys) > yt:
                continue
            # Use a common world-aligned grid on road, verge and soil. Only
            # faces intersecting the lateral feather acquire new triangles.
            uv = _source_uv(mesh, i, pts, ground)
            corners = [(*p, *t) for p, t in zip(pts, uv)]
            pieces = []
            active = False
            for ids in _triangles(pts):
                tri = [corners[k] for k in ids]
                xcuts = range(
                    math.ceil(max(xl, min(xx))), math.floor(min(xr, max(xx))) + 1
                )
                ycuts = range(
                    math.ceil(max(yb, min(ys))), math.floor(min(yt, max(ys))) + 1
                )
                for strip in _bands(tri, 0, xcuts):
                    for ring in _bands(strip, 1, ycuts):
                        lifted = [
                            (x, y, fit(x, y, z, mat), u, v) for x, y, z, u, v in ring
                        ]
                        active |= any(
                            abs(q[2] - p[2]) > 1e-7 for p, q in zip(ring, lifted)
                        )
                        for j in range(1, len(ring) - 1):
                            a, b, c = lifted[0], lifted[j], lifted[j + 1]
                            # Keep vertical fascia; discard repeated/collinear split corners.
                            ab = [b[k] - a[k] for k in range(3)]
                            ac = [c[k] - a[k] for k in range(3)]
                            if (
                                sum(
                                    (ab[k] * ac[(k + 1) % 3] - ab[(k + 1) % 3] * ac[k])
                                    ** 2
                                    for k in range(3)
                                )
                                > 1e-16
                            ):
                                pieces.append((a, b, c))
            if active:
                for t in pieces:
                    cut.face([p[:3] for p in t], mat, [p[3:] for p in t])
                replaced.add(i)
            break
    if replaced:
        # Keep indices and editable UVs of everything outside the two small
        # windows. No mesh-wide vertex compaction is necessary for this delta.
        keep = [i for i in range(len(mesh.f)) if i not in replaced]
        mesh.face_uvs = {
            j: mesh.face_uvs[i] for j, i in enumerate(keep) if i in mesh.face_uvs
        }
        mesh.f = [mesh.f[i] for i in keep]
        mesh.m = [mesh.m[i] for i in keep]
        mesh.extend(cut)
    return len(replaced)


class NorthJunction:
    """Common pavement through the service-road crossing at OSM node 10196494868."""

    def __init__(self, config):
        self.origin = config['center']
        dx, dy = (a - b for a, b in zip(config['eastPoint'], self.origin))
        length = math.hypot(dx, dy)
        self.east = dx / length, dy / length
        self.z = config['elevation']
        self.ties = config['ties']
        corners = [
            self.position(-self.ties['west']['distance'], 0),
            self.position(self.ties['east']['distance'], 0),
            self.position(0, -self.ties['south']['distance']),
            self.position(0, self.ties['north']['distance']),
        ]
        xs, ys = zip(*corners)
        self.bounds = min(xs) - 10, min(ys) - 10, max(xs) + 10, max(ys) + 10

    def position(self, u, v):
        ex, ey = self.east
        x, y = self.origin
        return x + u * ex - v * ey, y + u * ey + v * ex

    def profile_rise(self, s, arm, start_slope):
        # The central tangent extends across both lanes and the corner returns.
        distance = arm['distance']
        rise = arm['elevation'] - self.z
        end_slope = arm['outwardSlope']
        flat = 5.5
        if s <= flat:
            return s * start_slope
        length = distance - flat
        t = min(1, (s - flat) / length)
        return (
            flat * start_slope
            + (rise - flat * start_slope) * smooth(t)
            + length * t * (1 - t) * ((1 - t) * start_slope - t * end_slope)
        )

    def section(self, x, y):
        ex, ey = self.east
        dx, dy = x - self.origin[0], y - self.origin[1]
        u, v = dx * ex + dy * ey, dy * ex - dx * ey
        ew = self.ties['east' if u >= 0 else 'west']
        ns = self.ties['north' if v >= 0 else 'south']
        # Full width at intersections; feather the earthworks outside the road.
        w = max(
            smooth((ew['distance'] - abs(u)) / 5) * smooth((9 - abs(v)) / 4),
            smooth((ns['distance'] - abs(v)) / 4) * smooth((8 - abs(u)) / 4),
        )
        z = (
            self.z
            + self.profile_rise(abs(u), ew, 0)
            + self.profile_rise(abs(v), ns, 0.01 if v >= 0 else -0.01)
        )
        return u, v, z, w

    def paving(self, mesh, material):
        # Existing 5 m carriageways leave two retaining-wall slots at the mouth.
        # The four 3 m radius curb returns also carry the rigid turning tracks.
        half, radius = 2.5, 3.0
        side = half + radius
        rim = []
        for quadrant in range(4):
            for j in range(13):
                angle = math.pi * j / 24
                u, v = side - radius * math.sin(angle), side - radius * math.cos(angle)
                for _ in range(quadrant):
                    u, v = -v, u
                rim.append((u, v))

        def vertex(u, v):
            x, y = self.position(u, v)
            return (x, y, self.z + 0.01 * v + 0.006)

        center = vertex(0, 0)
        for i, a in enumerate(rim):
            mesh.face([center, vertex(*a), vertex(*rim[(i + 1) % len(rim)])], material)


def grade_north_junction(base, colors):
    """Regrade the four arms on the existing extended-ramp native meshes once."""
    config = json.loads(Path(__file__).with_suffix('.json').read_text())['junction']
    j = NorthJunction(config)
    section = lru_cache(maxsize=32768)(j.section)
    results = {}
    for name in ('roads', 'north-campus-roads', 'terrain'):
        mesh = base[name]
        if getattr(mesh, 'graded_service_junction', False):
            continue

        def fit(x, y, z, mat):
            u, v, grade, w = section(x, y)
            if not w:
                return z
            if mat == colors['grass']:
                target = min(z, grade - 0.20)
            elif mat == colors['path']:
                target = grade + (0.035 if max(abs(u), abs(v)) > 5.5 else -0.065)
            elif name == 'north-campus-roads' and mat in (
                colors['white'],
                colors['paleRoof'],
            ):
                # Preserve the wall below the opening. Taper its coping into the
                # lowered sill so it cannot protrude through the turning surface.
                wall = smooth((v + 9) / 4)
                target = z + wall * (min(z, grade - 0.065) - z)
            elif mat in (colors['road'], colors['asphalt']):
                target = grade
            else:
                return z
            return z + w * (target - z)

        results[name] = _cut_windows(mesh, [j.bounds], name == 'terrain', fit)
        if name == 'roads':
            j.paving(mesh, colors['road'])
        mesh.graded_service_junction = True
    return results


def extend_underpass_approaches(base, colors):
    """Apply to native regional-road output or the frozen post-vehicle checkpoint."""
    north = base.get('north-campus-roads')
    if north is None:
        return {}
    root = Path(__file__).resolve().parents[1]
    passage = json.loads((root / 'public/data/north-campus.json').read_text())[
        'underpass'
    ]
    config = json.loads(Path(__file__).with_suffix('.json').read_text())
    lo, hi = passage['coveredRange']
    path = passage['path']
    floor = passage['floorElevation']
    sides = (
        Approach(path, lo, floor, config['south']),
        Approach(path[::-1], hi, floor, config['north']),
    )
    affected = {}
    for key in ('north-campus-roads', 'roads', 'terrain'):
        mesh = base[key]
        if getattr(mesh, 'extended_vehicle_ramps', False):
            continue
        if key == 'north-campus-roads':
            affected[key] = _refit_open_ramps(mesh, colors, passage, sides)
        else:
            affected[key] = _cut_approach(mesh, sides, key == 'terrain')
        mesh.extended_vehicle_ramps = True
    for name, count in grade_north_junction(base, colors).items():
        affected[name] = affected.get(name, 0) + count
    return affected
