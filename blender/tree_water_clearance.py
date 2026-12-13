"""Remove trees whose position lies inside a water surface.

The planar no-tree masks run before the Blender build, so they cannot see the
lake patches the build adds or reshapes. This is the last exclusion, applied
once the water mesh is final.
"""

from mathutils.bvhtree import BVHTree

from site_geometry import mesh_triangles


def filter_water_footprint(rows, water):
    """Inputs: grounded rows and the final water mesh. Returns (kept, removed).

    A tree is removed when a water face covers its position, whether the ground
    there is submerged or only level with the surface.
    """
    triangles = [indices for indices, _ in mesh_triangles(water)]
    if not triangles:
        return list(rows), []
    surface = BVHTree.FromPolygons(water.v, triangles, all_triangles=True)
    kept, removed = [], []
    for index, row in enumerate(rows):
        hit = surface.ray_cast((row[0], row[1], 200), (0, 0, -1), 400)[0]
        if hit is not None:
            removed.append(
                dict(index=index, tree=list(row), waterZ=round(float(hit.z), 6))
            )
        else:
            kept.append(row)
    return kept, removed
