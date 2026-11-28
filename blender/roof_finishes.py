"""Partition the exposed finishes where roof slabs meet wall heads and trim.

Each band is measured above the building datum. Finishes are listed from the
exposed finish down to the backing. Both LODs use the same construction detail.
"""

from bisect import bisect_left
from math import hypot

import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from geometry import Mesh
from site_geometry import split_convex


def band(height, *finishes):
    return (height - 0.08, height + 0.08, finishes)


def finish_bands(feature, height):
    if feature in WEST:
        return [
            band(
                height,
                'dormCollector',
                'dormConcrete',
                'paleRoof',
                'white',
                'dormRecess',
            ),
            band(height + 0.6, 'paleRoof', 'metal'),
        ]
    return BANDS.get(feature, ())


WEST = {
    f'way/{n}'
    for n in (
        759158606,
        759158607,
        759158608,
        759158609,
        759158610,
        759147072,
        759147073,
        759147074,
        759147075,
        759147076,
        759147080,
        759147082,
    )
}
BANDS = {
    'huicui': [band(31.1, 'huicuiTrim', 'huiJoint', 'huiLimestone')],
    'student-center': [band(8.8, 'cafeWarmDeck', 'white')],
    'relation/11564704': [
        band(20.15, 'paleRoof', 'Office animalMiddle'),
        band(21.08, 'paleRoof', 'Office animalWest'),
    ],
    'relation/11564999': [band(9.9, 'white', 'stone'), (2.4, 3.3, ('path', 'green'))],
    'relation/12874251': [
        band(10.7, 'metal', 'white'),
        band(19.26, 'white', 'shadeGlass'),
    ],
    'relation/12875606': [
        band(26.4, 'paleRoof', 'stone'),
        band(10.17, 'white', 'glass'),
        band(12.7, 'white', 'glass'),
    ],
    'way/671978896': [
        band(10.7, 'officeCornice', 'white'),
        band(12.8, 'officeCornice', 'white'),
        band(11.5, 'white', 'shadeGlass'),
    ],
    'way/760187419': [
        band(13.715, 'beiTread', 'beiCap', 'beiConcrete'),
        band(11.1, 'beiTread', 'beiConcrete'),
        (19.18, 19.52, ('white', 'dark', 'residenceGlass')),
    ],
    'way/948683821': [band(26, 'paleRoof', 'white'), band(27.9, 'paleRoof', 'white')],
    'way/957404989': [band(36.9, 'libraryTrim', 'white')],
}


def plane(points):
    a, b, c = points
    u, v = b[0] - a[0], b[1] - a[1]
    s, t = c[0] - a[0], c[1] - a[1]
    det = u * t - v * s
    if abs(det) < 1e-9:
        return None
    dz, ez = b[2] - a[2], c[2] - a[2]
    sx, sy = (dz * t - ez * v) / det, (u * ez - s * dz) / det
    if hypot(sx, sy) > 1.25:
        return None
    return sx, sy, det


def twice_area(polygon):
    if len(polygon) < 3:
        return 0
    a = polygon[0]
    return sum(
        (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        for b, c in zip(polygon[1:], polygon[2:])
    )


def subtract_finish(pieces, outline, slope):
    """Clip only the overlapping region where the two planes nearly coincide."""
    result = []
    px, py, pz = outline[0]
    sx, sy = slope
    for piece in pieces:
        covered, outside = split_convex(piece, outline)
        if abs(twice_area(covered)) <= 1e-9 or any(
            abs(z - (pz + sx * (x - px) + sy * (y - py))) > 0.022 for x, y, z in covered
        ):
            result.append(piece)
        else:
            result.extend(poly for poly in outside if abs(twice_area(poly)) > 1e-9)
    return result


def partition(triangles):
    """Return the surviving triangles as barycentric weights on the source."""
    if len({rank for rank, _ in triangles}) < 2:
        return {}
    ranks = np.array([rank for rank, _ in triangles])
    points = np.array([tri for _, tri in triangles])
    lower, upper = points.min(axis=1), points.max(axis=1)
    planes = np.array([plane(tri) for _, tri in triangles])
    changes = {}
    for i, (rank, tri) in enumerate(triangles):
        sx, sy, det = planes[i]
        possible = (
            (ranks < rank)
            & (upper[:, 0] > lower[i, 0])
            & (lower[:, 0] < upper[i, 0])
            & (upper[:, 1] > lower[i, 1])
            & (lower[:, 1] < upper[i, 1])
            & (upper[:, 2] >= lower[i, 2] - 0.022)
            & (lower[:, 2] <= upper[i, 2] + 0.022)
            & (np.hypot(planes[:, 0] - sx, planes[:, 1] - sy) <= 0.025)
        )
        pieces = [tri]
        for j in np.flatnonzero(possible):
            outline = triangles[j][1]
            if planes[j, 2] < 0:
                outline = outline[::-1]
            pieces = subtract_finish(pieces, outline, planes[j, :2])
            if not pieces:
                break
        if len(pieces) == 1 and pieces[0] is tri:
            continue
        a, b, c = tri
        surviving = []
        for polygon in pieces:
            weights = []
            for x, y, _ in polygon:
                u = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / det
                v = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / det
                weights.append((1 - u - v, u, v))
            for k in range(1, len(weights) - 1):
                if abs(twice_area([polygon[0], polygon[k], polygon[k + 1]])) > 1e-9:
                    surviving.append([weights[0], weights[k], weights[k + 1]])
        changes[i] = surviving
    return changes


def corners(points):
    if len(points) == 3:
        return [(0, 1, 2)]
    return tessellate_polygon([[Vector(p) for p in points]])


def interpolate(points, weights):
    return [
        tuple(sum(w * value for w, value in zip(corner, axis)) for axis in zip(*points))
        for corner in weights
    ]


def repair_roof(mesh, feature, datum, height, colors):
    bands = finish_bands(feature, height)
    if not bands:
        return mesh
    # Keep authored quads, vertex groups and UV seams unless a face is cut.
    split = {}
    for low, high, names in bands:
        ranks = {colors[n]: i for i, n in enumerate(names) if n in colors}
        triangles = []
        sources = []
        for i, (face, material) in enumerate(zip(mesh.f, mesh.m)):
            if material not in ranks:
                continue
            points = [mesh.v[k] for k in face]
            if (
                max(p[2] for p in points) < datum + low
                or min(p[2] for p in points) > datum + high
            ):
                continue
            for ids in corners(points):
                tri = [points[k] for k in ids]
                if plane(tri) is not None:
                    triangles.append((ranks[material], tri))
                    sources.append((i, tuple(ids)))
        for index, pieces in partition(triangles).items():
            face, ids = sources[index]
            split.setdefault(face, {})[ids] = pieces
    if not split:
        return mesh
    return rebuild(mesh, split)


def rebuild(mesh, split):
    result = Mesh()
    result.ground_uv_bounds = mesh.ground_uv_bounds.copy()
    result.xy_uv_materials = mesh.xy_uv_materials.copy()
    # A source face can appear out of vertex order. Keep the original vertex
    # ranges of editable parts, including nested groups and shared vertices.
    positions = list(mesh.v)
    owner = list(range(len(positions)))
    for i, (face, material) in enumerate(zip(mesh.f, mesh.m)):
        uv = mesh.face_uvs.get(i)
        if i not in split:
            if uv is not None:
                result.face_uvs[len(result.f)] = uv
            result.f.append(face)
            result.m.append(material)
            continue
        points = [mesh.v[k] for k in face]
        for ids in corners(points):
            ids = tuple(ids)
            source = [face[k] for k in ids]
            tex = [uv[k] for k in ids] if uv is not None else None
            if ids not in split[i]:
                if tex is not None:
                    result.face_uvs[len(result.f)] = tex
                result.f.append(tuple(source))
                result.m.append(material)
                continue
            for weights in split[i][ids]:
                start = len(positions)
                positions.extend(interpolate([mesh.v[k] for k in source], weights))
                owner.extend([min(source)] * 3)
                if tex is not None:
                    result.face_uvs[len(result.f)] = interpolate(tex, weights)
                result.f.append((start, start + 1, start + 2))
                result.m.append(material)
    used = sorted({k for face in result.f for k in face}, key=lambda k: (owner[k], k))
    remap = {old: new for new, old in enumerate(used)}
    result.v = [positions[k] for k in used]
    result.f = [tuple(remap[k] for k in face) for face in result.f]
    anchors = [owner[k] for k in used]
    result.parts = [
        (name, bisect_left(anchors, start), bisect_left(anchors, end))
        for name, start, end in mesh.parts
    ]
    return result
