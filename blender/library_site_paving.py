"""Photographed paving beside the library, fitted to the released terrain."""

import json
import math
from functools import cache
from pathlib import Path

from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from geometry import Mesh

# Surface decals keep the lift used for road paint elsewhere in the model.
LIFT = 0.013
# Photographed granite module of the courts; the bond phase is an estimate.
SLAB = (0.6, 0.3)
JOINT = 0.02
FINISHES = {
    'kerb': 'libraryPavingKerb',
    'iron': 'libraryPavingIron',
    'concrete': 'libraryPavingConcrete',
}


@cache
def _data():
    path = Path(__file__).resolve().parents[1] / 'data/library-site-paving.json'
    return json.loads(path.read_text(encoding='utf-8'))


def _signed_area(poly):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])) / 2


def _clip(poly, convex):
    """Sutherland-Hodgman clip of a counter-clockwise polygon by a convex one."""
    out = poly
    for i in range(len(convex)):
        ax, ay = convex[i]
        ex, ey = (
            convex[(i + 1) % len(convex)][0] - ax,
            convex[(i + 1) % len(convex)][1] - ay,
        )
        if not out:
            break
        src, out = out, []
        for j in range(len(src)):
            p, q = src[j], src[(j + 1) % len(src)]
            sp = ex * (p[1] - ay) - ey * (p[0] - ax)
            sq = ex * (q[1] - ay) - ey * (q[0] - ax)
            if sp >= 0:
                out.append(p)
            if (sp >= 0) != (sq >= 0):
                t = sp / (sp - sq)
                out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def _outside(poly, clip):
    """Convex pieces of a counter-clockwise polygon outside a convex clip."""
    if _signed_area(clip) < 0:
        clip = clip[::-1]
    pieces, rest = [], poly
    for i in range(len(clip)):
        ax, ay = clip[i]
        ex, ey = clip[(i + 1) % len(clip)][0] - ax, clip[(i + 1) % len(clip)][1] - ay
        inner, outer = [], []
        for j in range(len(rest)):
            p, q = rest[j], rest[(j + 1) % len(rest)]
            sp = ex * (p[1] - ay) - ey * (p[0] - ax)
            sq = ex * (q[1] - ay) - ey * (q[0] - ax)
            if sp >= 0:
                inner.append(p)
            else:
                outer.append(p)
            if (sp >= 0) != (sq >= 0):
                t = sp / (sp - sq)
                point = (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
                inner.append(point)
                outer.append(point)
        if len(outer) >= 3:
            pieces.append(outer)
        rest = inner
        if len(rest) < 3:
            break
    return pieces


def _height(p, tri):
    (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = tri
    d = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
    if abs(d) < 1e-12:
        return z1
    u = ((y2 - y3) * (p[0] - x3) + (x3 - x2) * (p[1] - y3)) / d
    v = ((y3 - y1) * (p[0] - x3) + (x1 - x3) * (p[1] - y3)) / d
    return u * z1 + v * z2 + (1 - u - v) * z3


class _Surface:
    """Fitted paving of one area; decals are laid over the same triangles.

    ``exclude`` lists convex pieces that another finish covers; the surface
    then keeps only the paving outside them.
    """

    def __init__(self, area, vertices, exclude=()):
        self.triangles = []
        for face in area['triangles']:
            tri = [vertices[i] for i in face]
            flat = [(p[0], p[1]) for p in tri]
            if _signed_area(flat) < 0:
                tri, flat = tri[::-1], flat[::-1]
            flats = [flat]
            for clip in exclude:
                flats = [piece for f in flats for piece in _outside(f, clip)]
            for piece in flats:
                if abs(_signed_area(piece)) < 1e-6:
                    continue
                xs = [p[0] for p in piece]
                ys = [p[1] for p in piece]
                self.triangles.append(
                    (tri, piece, (min(xs), min(ys), max(xs), max(ys)))
                )

    def lay(self, mesh, poly, material):
        if _signed_area(poly) < 0:
            poly = poly[::-1]
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        box = (min(xs), min(ys), max(xs), max(ys))
        for tri, flat, bounds in self.triangles:
            if (
                bounds[2] < box[0]
                or bounds[0] > box[2]
                or bounds[3] < box[1]
                or bounds[1] > box[3]
            ):
                continue
            piece = _clip(poly, flat)
            if len(piece) < 3 or abs(_signed_area(piece)) < 1e-6:
                continue
            pts = [(p[0], p[1], _height(p, tri) + LIFT) for p in piece]
            for k in range(1, len(pts) - 1):
                mesh.face([pts[0], pts[k], pts[k + 1]], material)


def _band(a, b, width):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    return [
        (a[0] - nx, a[1] - ny),
        (b[0] - nx, b[1] - ny),
        (b[0] + nx, b[1] + ny),
        (a[0] + nx, a[1] + ny),
    ]


def _feature_polygons(feature):
    kind = feature['type']
    if kind == 'band':
        return [_band(feature['from'], feature['to'], feature['width'])]
    if kind == 'polyline':
        points = feature['points']
        return [_band(a, b, feature['width']) for a, b in zip(points, points[1:])]
    if kind == 'disc':
        center, radius = feature['at'], feature['radius']
        return [
            [
                (
                    center[0] + radius * math.cos(2 * math.pi * i / 20),
                    center[1] + radius * math.sin(2 * math.pi * i / 20),
                )
                for i in range(20)
            ]
        ]
    if kind == 'polygon':
        points = [Vector(p) for p in feature['points']]
        return [[tuple(points[i]) for i in tri] for tri in tessellate_polygon([points])]
    if kind == 'patch':
        center, (w, d), angle = feature['at'], feature['size'], feature.get('angle', 0)
        c, s = math.cos(angle), math.sin(angle)
        return [
            [
                (center[0] + u * c - v * s, center[1] + u * s + v * c)
                for u, v in (
                    (-w / 2, -d / 2),
                    (w / 2, -d / 2),
                    (w / 2, d / 2),
                    (-w / 2, d / 2),
                )
            ]
        ]
    raise ValueError(kind)


def _joints(area, slab, stagger=True):
    """Slab joints of the photographed module."""
    xs = [v[0] for v in area['vertices']]
    ys = [v[1] for v in area['vertices']]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    length, width = slab
    for row in range(math.floor(y0 / width), math.ceil(y1 / width) + 1):
        y = row * width
        yield _band((x0, y), (x1, y), JOINT)
        offset = length / 2 if stagger and row % 2 else 0.0
        first = math.floor((x0 - offset) / length)
        last = math.ceil((x1 - offset) / length)
        for col in range(first, last + 1):
            x = col * length + offset
            yield _band((x, y), (x, y + width), JOINT)


def site_paving(z, colors, detail=True):
    mesh = Mesh()
    data = _data()
    surfaces = {}
    specs = {}
    fitted = {}
    for area in data['areas']:
        spec = specs[area['id']] = {
            'finish': 'libraryCourtPaving',
            'slab': SLAB,
            'stagger': True,
            **data.get('surface', {}).get(area['id'], {}),
        }
        material = colors[spec['finish']]
        vertices = fitted[area['id']] = [(x, y, z + h) for x, y, h in area['vertices']]
        for face in area['triangles']:
            mesh.face([vertices[i] for i in face], material)
        for i, j, low_i, low_j in area['edgeSkirts']:
            a, b = vertices[i], vertices[j]
            mesh.face(
                [b, a, (a[0], a[1], z + low_i), (b[0], b[1], z + low_j)], material
            )
        surfaces[area['id']] = _Surface(area, vertices)
    decals = Mesh()
    concrete = {}
    for feature in data.get('features', []):
        surface = surfaces[feature['area']]
        finish = colors[FINISHES[feature['finish']]]
        for poly in _feature_polygons(feature):
            surface.lay(decals, poly, finish)
            if feature['finish'] == 'concrete':
                concrete.setdefault(feature['area'], []).append(poly)
    if detail:
        joint = colors['libraryPavingJoint']
        for area in data['areas']:
            spec = specs[area['id']]
            if not spec['slab']:
                continue
            # The concrete mouths carry no joints.
            surface = _Surface(area, fitted[area['id']], concrete.get(area['id'], ()))
            for poly in _joints(area, spec['slab'], spec['stagger']):
                surface.lay(decals, poly, joint)
    mesh.add_part('铺装面层分格与设施', decals)
    return mesh
