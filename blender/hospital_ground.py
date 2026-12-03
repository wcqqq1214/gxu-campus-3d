"""Sample the generated triangular ground under the hospital and its two approaches."""

from mathutils.bvhtree import BVHTree


def hospital_ground(terrain, bounds):
    x0, y0, x1, y1 = bounds
    vertices, faces = [], []
    for face in terrain.f:
        pts = [terrain.v[i] for i in face]
        if (
            max(p[0] for p in pts) < x0 - 2
            or min(p[0] for p in pts) > x1 + 2
            or max(p[1] for p in pts) < y0 - 2
            or min(p[1] for p in pts) > y1 + 2
        ):
            continue
        faces.append(list(range(len(vertices), len(vertices) + len(pts))))
        vertices.extend(pts)
    surface = BVHTree.FromPolygons(vertices, faces)

    def elevation(x, y):
        point = surface.ray_cast((x, y, 100), (0, 0, -1))[0]
        if point is None:
            raise ValueError(f'No terrain below hospital at {(x, y)}')
        return point.z

    return elevation
