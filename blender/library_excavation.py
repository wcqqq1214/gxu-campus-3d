"""Local terrain cut under the open-air reading court at the north-east return.

The two rings are concealed inside the lining. The narrow bevel keeps a single
continuous, upward facing ground surface and a usable height for ray queries.
All coordinates are in the library's surveyed axes. Heights are estimates.
"""

import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

from court_surfaces import Frame
from refine_roads_west import _split

WEST, SOUTH, EAST, NORTH = 36.58, 21.39, 55.81, 39.15
BEVEL = 0.17
SUBGRADE = 0.19


def clipped(poly, inset):
    for axis, bound, high in (
        (0, WEST + inset, 1),
        (1, SOUTH + inset, 1),
        (0, EAST - inset, 0),
        (1, NORTH - inset, 0),
    ):
        poly = _split(poly, axis, bound)[high]
    return poly


def signed_area(poly):
    x, y = poly[0][:2]
    return (
        sum(
            (a[0] - x) * (b[1] - y) - (b[0] - x) * (a[1] - y)
            for a, b in zip(poly[1:], poly[2:])
        )
        * 0.5
    )


def excavate(triangle):
    # Clip the break lines FIRST. Otherwise the planes at the corners would
    # add extra points to unrelated edges in the original terrain mesh.
    outside = clipped(triangle, 0)
    if len(outside) < 3 or signed_area(outside) < 1e-8:
        return []
    points = list(triangle)
    edges = []
    for ring in (outside, clipped(triangle, BEVEL)):
        if len(ring) < 3:
            continue
        start = len(points)
        points.extend(ring)
        edges.extend((start + j - 1, start + j) for j in range(1, len(ring)))
        edges.append((len(points) - 1, start))

    vertices, _, faces, origins, *_ = delaunay_2d_cdt(
        [Vector((p[0] - WEST, p[1] - SOUTH)) for p in points],
        edges,
        [(0, 1, 2)],
        1,
        0.00001,
    )
    # Keep original precision and interpolated UVs. No new crossing should
    # be introduced by the constrained triangulation of the nested rings.
    if len(vertices) != len(origins) or not all(origins):
        raise ValueError('Unexpected extra reading-court vertex')
    lowered = []
    for group in origins:
        x, y, h, *values = points[min(group)]
        if min(x - WEST, EAST - x, y - SOUTH, NORTH - y) > BEVEL - 1e-6:
            h = SUBGRADE
        lowered.append((x, y, h, *values))
    pieces = [[lowered[j] for j in f] for f in faces]
    pieces = [p for p in pieces if abs(signed_area(p)) > 1e-9]
    areas = [signed_area(p) for p in pieces]
    if min(areas) <= 0 or abs(sum(areas) - signed_area(triangle)) > 1e-5:
        raise ValueError(
            (
                'Reading court lost ground coverage',
                areas,
                signed_area(triangle),
                triangle,
            )
        )
    return pieces


def array(items, key, dim=1, dtype=np.int32):
    data = np.empty(len(items) * dim, dtype)
    items.foreach_get(key, data)
    return data if dim == 1 else data.reshape(-1, dim)


def library_frame(arch):
    frame = Frame(*arch['origin'], arch['angle'])
    corners = np.array([frame.xy(x, y) for x in (WEST, EAST) for y in (SOUTH, NORTH)])
    return frame, corners.min(axis=0), corners.max(axis=0)


def sink_ground(obj, arch):
    """Apply to both the editable terrain and the GLB export object."""
    data = obj.data
    if obj.get('GXU_ReadingCourt'):
        return
    if (
        len(data.uv_layers) != 1
        or data.shape_keys
        or data.has_custom_normals
        or obj.modifiers
        or obj.vertex_groups
        or data.color_attributes
        or data.users != 1
    ):
        raise ValueError('Reading court expects plain, unshared terrain')
    frame, lo_xy, hi_xy = library_frame(arch)
    verts = array(data.vertices, 'co', 3, np.float32)
    indices = array(data.loops, 'vertex_index')
    offsets = array(data.polygons, 'loop_start')
    lengths = array(data.polygons, 'loop_total')
    uv = array(data.uv_layers.active.data, 'uv', 2, np.float32)
    active = np.ones(len(offsets), dtype=bool)
    for k in range(2):
        axis = verts[indices, k]
        active &= np.minimum.reduceat(axis, offsets) < hi_xy[k]
        active &= np.maximum.reduceat(axis, offsets) > lo_xy[k]

    # Keep every pre-existing polygon number. Replace a cut triangle by its
    # first child and append the remaining children in stable source order.
    replace = {}
    appended = []
    data.calc_loop_triangles()
    faces = array(data.loop_triangles, 'polygon_index')
    for face in np.flatnonzero(active):
        children = []
        changed = False
        lo, hi = np.searchsorted(faces, [face, face + 1])
        for t in range(lo, hi):
            poly = [
                (*frame.local(*map(float, verts[indices[i]])), *uv[i].tolist())
                for i in data.loop_triangles[t].loops
            ]
            cut = excavate(poly)
            changed |= bool(cut)
            children.extend(cut or [poly])
        if changed:
            replace[face] = children[0]
            appended.extend(children[1:])

    if not replace or not appended:
        raise ValueError('Missing ground at library north-east corner')
    # Affected quads keep the original Blender diagonal before being cut.
    keep = np.ones(len(indices), dtype=bool)
    for face in replace:
        start = offsets[face]
        keep[start + 3 : start + lengths[face]] = False
    offsets = np.cumsum(keep, dtype=np.int32)[offsets] - 1
    indices, uv = indices[keep], uv[keep]
    coords, maps = [], []
    for face, poly in list(replace.items()) + list(enumerate(appended, len(offsets))):
        start = offsets[face] if face < len(offsets) else None
        for j, (x, y, z, u, v) in enumerate(poly):
            if start is not None:
                indices[start + j] = len(verts) + len(coords)
                uv[start + j] = (u, v)
            else:
                maps.append((u, v))
            coords.append((*frame.xy(x, y), z))

    # The site is small, while the campus has millions of corners. Bulk
    # arrays avoid converting the full campus into a Python mesh or BMesh.
    first = len(verts) + 3 * len(replace)
    indices = np.concatenate(
        [indices, np.arange(first, len(verts) + len(coords), dtype=np.int32)]
    )
    verts = np.vstack([verts, np.asarray(coords, dtype=np.float32)])
    used = np.zeros(len(verts), dtype=bool)
    used[indices] = True
    remap = np.cumsum(used, dtype=np.int32) - 1
    added_offsets = np.arange(len(uv), len(indices), 3, dtype=np.int32)
    materials = array(data.polygons, 'material_index')
    finishes = np.unique(materials[list(replace)])
    if len(finishes) != 1 or array(data.polygons, 'use_smooth', dtype=bool).any():
        raise ValueError('Mixed finishes below library')
    new = bpy.data.meshes.new('Library cut')
    new.vertices.add(int(used.sum()))
    new.vertices.foreach_set('co', verts[used].ravel())
    new.loops.add(len(indices))
    new.loops.foreach_set('vertex_index', remap[indices])
    new.polygons.add(len(offsets) + len(appended))
    new.polygons.foreach_set('loop_start', np.concatenate([offsets, added_offsets]))
    for m in data.materials:
        new.materials.append(m)
    new.polygons.foreach_set(
        'material_index',
        np.concatenate([materials, np.full(len(appended), finishes[0], np.int32)]),
    )
    new.polygons.foreach_set('use_smooth', np.zeros(len(new.polygons), dtype=bool))
    new.update(calc_edges=True)
    layer = new.uv_layers.new(name=data.uv_layers.active.name, do_init=False)
    layer.data.foreach_set(
        'uv', np.vstack([uv, np.asarray(maps, dtype=np.float32)]).ravel()
    )
    old = data.name
    obj.data = new
    bpy.data.meshes.remove(data)
    new.name = old
    obj['GXU_ReadingCourt'] = True
    print(
        'Reading court terrain',
        len(replace),
        'triangles split, added',
        len(appended),
        flush=True,
    )
