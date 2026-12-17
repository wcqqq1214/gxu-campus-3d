"""Cut small finishes directly from the editable terrain's actual triangles."""

import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from geometry import Mesh
from south_gate_site import clip_edge


def winding(points):
    x, y = points[0][:2]
    return sum(
        (p[0] - x) * (q[1] - y) - (p[1] - y) * (q[0] - x)
        for p, q in zip(points, points[1:])
    )


class GroundPatches:
    """One vectorised index for all the patches in a scene. Coordinates in metres."""

    def __init__(self, obj):
        source = obj.data
        p = np.empty(len(source.vertices) * 3, np.float32)
        source.vertices.foreach_get('co', p)
        self.points = p.reshape(-1, 3)
        faces = np.empty(len(source.loop_triangles) * 3, np.int32)
        source.loop_triangles.foreach_get('vertices', faces)
        self.ids = faces.reshape(-1, 3)
        self.x0, self.y0, self.x1, self.y1 = self.bounds()

    @classmethod
    def on_triangles(cls, mesh):
        """Reference an in-progress paved deck in its own local frame."""
        obj = cls.__new__(cls)
        obj.points = np.asarray(mesh.v, dtype=np.float64)
        obj.ids = np.asarray(mesh.f, dtype=np.int32)
        if obj.ids.ndim != 2 or obj.ids.shape[1] != 3:
            raise ValueError('Paving must specify a diagonal for each graded quad')
        obj.x0, obj.y0, obj.x1, obj.y1 = obj.bounds()
        return obj

    def bounds(self):
        x, y = (self.points[self.ids, axis] for axis in (0, 1))
        return x.min(1), y.min(1), x.max(1), y.max(1)

    def cut(self, outline, finish, lift=0.033, *, convex=False):
        """Triangulate a simple perimeter, then clip in XY preserving each grade."""
        out = Mesh()
        # A convex perimeter can clip each source triangle once. This
        # avoids fanning diagonals across an entire curved parking island.
        faces = (
            [range(len(outline))]
            if convex
            else tessellate_polygon([[Vector(p) for p in outline]])
        )
        points = np.array(outline)
        x0, y0 = points.min(0)
        x1, y1 = points.max(0)
        ids = np.flatnonzero(
            (self.x1 >= x0) & (self.y1 >= y0) & (self.x0 <= x1) & (self.y0 <= y1)
        )
        for f in faces:
            clip = [outline[i] for i in f]
            if winding(clip) < 0:
                clip.reverse()
            x0, y0 = np.min(clip, axis=0)
            x1, y1 = np.max(clip, axis=0)
            subset = ids[
                (self.x1[ids] >= x0)
                & (self.y1[ids] >= y0)
                & (self.x0[ids] <= x1)
                & (self.y0[ids] <= y1)
            ]
            for tri in self.points[self.ids[subset]].tolist():
                if winding(tri) < 1e-7:
                    continue
                face = tri
                for a, b in zip(clip, clip[1:] + clip[:1], strict=True):
                    face = clip_edge(face, a, b, True)
                    if len(face) < 3:
                        break
                if len(face) < 3 or winding(face) < 1e-5:
                    continue
                color = finish(sum(p[0] for p in tri) / 3, sum(p[1] for p in tri) / 3)
                # Emit real triangles, omitting thin slivers along the mask.
                for a, b in zip(face[1:], face[2:]):
                    part = [face[0], a, b]
                    if winding(part) > 1e-5:
                        out.face([(x, y, z + lift) for x, y, z in part], color)
        total = sum(winding([out.v[i] for i in f]) for f in out.f)
        if abs(abs(winding(outline)) - total) > 0.1:
            raise ValueError(
                ('Incomplete ground patch', outline[0], total, winding(outline))
            )
        return out
