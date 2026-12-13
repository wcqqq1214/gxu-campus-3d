"""Export bounded terrain separately, welding its seam to decoded global vertices."""

import json
import tempfile
from collections import Counter
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

from export_attributes import omit_unused_uvs, omit_zero_area_terrain_faces
from preserve_glb_geometry import replace_compressed_node_parts
from shore_geometry import bounds as xy_bounds
from shore_geometry import overlaps
from terrain_export_faces import omit_collapsed_terrain_triangles
from terrain_planar import planar_terrain_candidate
from terrain_seams import conform_measured_edges, terrain_face_repairs


def subset(source, ids, name, repairs=None):
    m = source.data
    vertices = []
    faces = []
    uvs = []
    source_indices = []
    if repairs is None:
        repairs = {}
    for i in ids:
        p = m.polygons[i]
        pieces = repairs.get(i)
        if pieces is None:
            pieces = [
                (
                    [tuple(m.vertices[k].co) for k in p.vertices],
                    [tuple(m.uv_layers.active.data[k].uv) for k in p.loop_indices],
                )
            ]
        for coordinates, values in pieces:
            start = len(vertices)
            vertices.extend(coordinates)
            faces.append(tuple(range(start, len(vertices))))
            uvs.append(values)
            source_indices.append(i)
    if name == 'terrain-main':
        conform_measured_edges(vertices, faces, uvs, source_indices, export=True)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    for material in m.materials:
        mesh.materials.append(material)
    uv = mesh.uv_layers.new(name=m.uv_layers.active.name)
    for face, i, values in zip(mesh.polygons, source_indices, uvs):
        face.material_index = m.polygons[i].material_index
        face.use_smooth = m.polygons[i].use_smooth
        for k, v in zip(face.loop_indices, values):
            uv.data[k].uv = v
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj['layer'] = 'terrain'
    return obj


def export(obj, path, bits, seam=()):
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    with (
        omit_zero_area_terrain_faces(obj, position_quantization_bits=bits),
        planar_terrain_candidate(obj, seam=seam),
        omit_unused_uvs(deduplicate_vertices=True),
        omit_collapsed_terrain_triangles(),
    ):
        bpy.ops.export_scene.gltf(
            filepath=str(path),
            export_format='GLB',
            use_selection=True,
            export_extras=True,
            export_draco_mesh_compression_enable=True,
            export_draco_mesh_compression_level=6,
            export_draco_position_quantization=bits,
            export_draco_texcoord_quantization=18,
            export_draco_normal_quantization=6,
            export_materials='EXPORT',
            export_cameras=False,
            export_lights=False,
        )


def split_collinear_seam_quads(obj, seam):
    # Snapping can put three consecutive corners of a quad on the same line.
    # Preserve the middle seam station in two real triangles. Blender's default
    # diagonal can instead put that station exclusively in a zero-area triangle.
    splits = []
    mesh = obj.data
    for face in mesh.polygons:
        if len(face.vertices) != 4:
            continue
        points = [tuple(mesh.vertices[i].co) for i in face.vertices]
        for i, point in enumerate(points):
            if point not in seam:
                continue
            a = np.subtract(points[i - 1], point)
            b = np.subtract(points[(i + 1) % 4], point)
            c = np.subtract(points[(i + 2) % 4], point)
            if a @ b < 0 and not np.cross(a, b).any() and np.cross(a, c).any():
                splits.append(
                    (face.index, face.vertices[i], face.vertices[(i + 2) % 4])
                )
                break
    if splits:
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            bm.faces.ensure_lookup_table()
            bm.verts.ensure_lookup_table()
            cuts = [(bm.faces[f], bm.verts[a], bm.verts[b]) for f, a, b in splits]
            for face, a, b in cuts:
                bmesh.utils.face_split(face, a, b)
            bm.to_mesh(mesh)
        finally:
            bm.free()


def decoded_positions(path):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    added = set(bpy.data.objects) - old
    values = {
        tuple(o.matrix_world @ v.co)
        for o in added
        if o.type == 'MESH'
        for v in o.data.vertices
    }
    for o in added:
        bpy.data.objects.remove(o, do_unlink=True)
    tree = KDTree(len(values))
    for i, v in enumerate(values):
        tree.insert(Vector(v), i)
    tree.balance()
    return tree


def decoded_boundary_points(path, stations, tolerance):
    """Project missing stations onto one-sided edges of the actual Draco triangles."""
    from campus_draco import decode
    from college_chunk_budget import DRACO, view_bytes
    from preserve_glb_geometry import mesh_nodes_by_name, unpack

    document, binary = unpack(path.read_bytes())
    (node,) = mesh_nodes_by_name(document).values()
    (primitive,) = document['meshes'][node['mesh']]['primitives']
    positions = primitive['extensions'][DRACO]['attributes']['POSITION']
    attributes, faces = decode(
        view_bytes(document, binary, primitive), {'POSITION': positions}
    )
    xyz = attributes['POSITION'][:, [0, 2, 1]].copy()
    xyz[:, 1] *= -1
    triangles = xyz[faces]
    lo, hi = triangles.min(axis=1), triangles.max(axis=1)
    matches = {}
    for station in stations:
        point = np.asarray(station)
        nearby = np.all((lo <= point + tolerance) & (hi >= point - tolerance), axis=1)
        counts = Counter()
        for triangle in triangles[nearby]:
            corners = [tuple(p.tolist()) for p in triangle]
            counts.update(
                tuple(sorted((corners[i - 1], v))) for i, v in enumerate(corners)
            )
        edges = [
            edge for edge, count in counts.items() if count == 1 and edge[0] != edge[1]
        ]
        if not edges:
            raise ValueError(f'Missing decoded terrain boundary at {station}')
        segments = np.asarray(edges)
        start = segments[:, 0]
        direction = segments[:, 1] - start
        along = np.sum((point - start) * direction, axis=1) / np.sum(
            direction**2, axis=1
        )
        projected = start + np.clip(along, 0, 1)[:, None] * direction
        distances = np.linalg.norm(projected - point, axis=1)
        nearest = distances.argmin()
        if distances[nearest] > tolerance:
            raise ValueError(
                f'Decoded terrain boundary differs by {distances[nearest]:.7f} m at {station}'
            )
        matches[station] = tuple(Vector(projected[nearest])), float(distances[nearest])
    return matches


def replace_with_local_precision(
    target,
    source,
    regions,
    *,
    report_directory=None,
    fit_forecourt=False,
    source_conformed=False,
):
    m = source.data
    if (
        source.get('layer') != 'terrain'
        or source.matrix_world != Matrix.Identity(4)
        or source.modifiers
        or m.shape_keys
        or m.has_custom_normals
        or any(p.use_smooth for p in m.polygons)
        or len(m.uv_layers) != 1
        or m.color_attributes
        or len(set(p.material_index for p in m.polygons)) != 1
    ):
        raise ValueError(
            'Local precision requires plain flat terrain with one UV layer and material'
        )
    supported = {
        'position',
        '.edge_verts',
        '.corner_vert',
        '.corner_edge',
        'material_index',
        'sharp_face',
        'sharp_edge',
        m.uv_layers.active.name,
    }
    if any(
        a.name not in supported and not a.name.startswith('.') for a in m.attributes
    ):
        raise ValueError('Unsupported terrain attribute')
    from forecourt_terrain_export import (
        compact_forecourt,
        forecourt_extent,
        refit_decoded_forecourt,
    )

    east = []
    east_box = forecourt_extent()
    local = []
    outer = []
    for p in m.polygons:
        vs = [m.vertices[k].co for k in p.vertices]
        box = xy_bounds(vs)
        if fit_forecourt and overlaps(box, east_box):
            east.append(p.index)
        else:
            (
                local if any(overlaps(box, region) for region in regions) else outer
            ).append(p.index)
    if not local or not outer:
        raise ValueError('Precision regions must select a bounded subset of terrain')
    repairs = {} if source_conformed else terrain_face_repairs(m)
    main = subset(source, outer, 'terrain-main', repairs)
    patch = subset(source, local, 'terrain-local', repairs)
    patches = [(patch, 26)]
    if east:
        patches.append((subset(source, east, 'terrain-forecourt', repairs), 22))
    try:
        coordinates = lambda o: {tuple(v.co) for v in o.data.vertices}
        main_coords = coordinates(main)
        bounds = lambda o: (
            [min(v.co[k] for v in o.data.vertices) for k in range(3)]
            + [max(v.co[k] for v in o.data.vertices) for k in range(3)]
        )
        if bounds(main) != bounds(source):
            raise ValueError('Global position bounds changed')
        with tempfile.TemporaryDirectory(prefix='gxu-terrain-local-') as directory:
            directory = Path(directory)
            a = directory / 'main.glb'
            seams = [main_coords & coordinates(part) for part, _ in patches]
            export(main, a, 18, set().union(*seams))
            tree = decoded_positions(a)
            streams = [a.read_bytes()]
            seam_vertices, seam_error = 0, 0.0
            main_edge_errors, patch_edge_errors = [], []
            for (part, bits), seam in zip(patches, seams):
                if not seam:
                    raise ValueError('Missing local terrain seam')
                snapped = {}
                missing = []
                for p in seam:
                    q, _, distance = tree.find(Vector(p))
                    if distance < 0.025:
                        snapped[p] = tuple(q)
                    else:
                        missing.append(p)
                if missing:
                    # Quantization can collapse a thin outer fan, leaving its
                    # shared station inside an edge of the decoded main slice.
                    matches = decoded_boundary_points(a, missing, 0.005)
                    for p, (q, distance) in matches.items():
                        snapped[p] = q
                        main_edge_errors.append(distance)
                for v in part.data.vertices:
                    if tuple(v.co) in snapped:
                        v.co = snapped[tuple(v.co)]
                if part != patch:
                    refit_decoded_forecourt(part, target)
                split_collinear_seam_quads(part, set(snapped.values()))
                b = directory / f'{part.name}.glb'
                export(part, b, bits, snapped.values())
                if part != patch:
                    compact_forecourt(b)
                decoded = decoded_positions(b)
                residuals = {p: decoded.find(Vector(p))[2] for p in snapped.values()}
                missing = [p for p, distance in residuals.items() if distance > 0.001]
                if missing:
                    matches = decoded_boundary_points(b, missing, 0.001)
                    for p, (_, distance) in matches.items():
                        residuals[p] = distance
                        patch_edge_errors.append(distance)
                seam_error = max(seam_error, max(residuals.values()))
                seam_vertices += len(seam)
                streams.append(b.read_bytes())
            replace_compressed_node_parts(target, 'terrain', streams)
        record = dict(
            passed=True,
            conformedSourcePolygons=len(repairs),
            mainPolygons=len(outer),
            localPolygons=len(local),
            seamVertices=seam_vertices,
            forecourtPolygons=len(east),
            maximumDecodedSeamError=seam_error,
            mainEdgeStations=len(main_edge_errors),
            maximumMainEdgeProjection=max(main_edge_errors, default=0.0),
            patchEdgeStations=len(patch_edge_errors),
            maximumPatchEdgeResidual=max(patch_edge_errors, default=0.0),
            mainPositionBits=18,
            localPositionBits=26,
            regions=regions,
        )
        if report_directory is not None:
            report_directory.mkdir(parents=True, exist_ok=True)
            (report_directory / 'local-precision.json').write_text(
                json.dumps(record, indent=2) + '\n'
            )
        return record
    finally:
        for obj in [main, *(p for p, _ in patches)]:
            mesh = obj.data
            bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.meshes.remove(mesh)
