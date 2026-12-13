"""Lower false terrain needles at the maths centre's south entrance.

The independent outer apron (site-math-center-south-apron) was already exposed.
The occlusion affects the building chunk's stone entry steps and threshold.
The apron and the 0.02 m building datum remain fixed controls. Only terrain
above the bedding level is cut; roads, architecture, water, UVs and materials
are not changed. Official entrance reference:
https://gxcmr.gxu.edu.cn/info/1003/2227.htm
"""

from site_geometry import mesh_triangles
from terrain_patch import (
    append_patch_triangles,
    clone_unselected_faces,
    cut_grid_cells,
    smooth,
)
from terrain_patch import (
    local_faces as patch_local_faces,
)

# Central entrance projection of way/759129515, with short side/slope feathers.
BOUNDS = (-229.0, -856.0, -215.0, -849.0)
BED = -0.02  # 40 mm below the unchanged 0.02 m building datum.
STEP = 0.5


def weight(x, y):
    x0, y0, x1, y1 = BOUNDS
    return (
        smooth((x - x0) / 2.0)
        * smooth((x1 - x) / 2.0)
        * smooth((y - y0) / 3.5)
        * smooth((y1 - y) / 0.75)
    )


def cut_cells(poly):
    return cut_grid_cells(poly, BOUNDS, step=STEP)


def local_faces(mesh):
    return patch_local_faces(
        mesh, BOUNDS, ground=True, missing_error='Missing maths centre south terrain'
    )


def apply(base, colors):
    terrain = base['terrain']
    if getattr(terrain, 'south_maths_apron_seam', False):
        return
    local, selected = local_faces(terrain)
    triangles = mesh_triangles(local)
    result = clone_unselected_faces(terrain, selected)
    for triangle, source_index in triangles:
        uv = local.face_uvs[source_index]
        poly = [(*local.v[j], *uv[local.f[source_index].index(j)]) for j in triangle]
        for piece, active in cut_cells(poly):
            vertices = []
            for x, y, z, *_ in piece:
                # A cut-only field cannot fill a real low terrace or raise a road bed.
                dz = -weight(x, y) * max(0.0, z - BED) if active else 0.0
                vertices.append((x, y, z + dz))
            append_patch_triangles(result, piece, vertices, local.m[source_index])
    result.south_maths_apron_seam = True
    base['terrain'] = result
