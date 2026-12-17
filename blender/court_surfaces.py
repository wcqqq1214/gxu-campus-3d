"""Site-local metric paving. Slopes, paint, wheel and tree seats share one frame."""

import math

from mathutils.bvhtree import BVHTree

from court_garden import point
from entrance_paving import Approach
from geometry import Mesh
from south_gate_site import clip_edge
from terrain_overlay import GroundPatches, winding


class Frame:
    def __init__(self, x, n, angle):
        self.x = x
        self.n = n
        self.angle = angle

    def xy(self, u, v):
        return point(self.x, self.n, self.angle, u, v)

    def local(self, x, n, h):
        co, si = math.cos(self.angle), math.sin(self.angle)
        dx, dn = x - self.x, n - self.n
        return dx * co + dn * si, dn * co - dx * si, h

    def place(self, mesh):
        mesh.v = [(*self.xy(u, v), h) for u, v, h in mesh.v]
        return mesh

    def tree(self, u, v, height, kind, z):
        return [round(c, 5) for c in (*self.xy(u, v), height, kind, z)]


def stations(start, end, step):
    n = max(1, math.ceil((end - start) / step))
    return [start + (end - start) * i / n for i in range(n + 1)]


def grid(surface, xs, ys, height, finish):
    """Explicit triangle splits keep markings and wheel contacts on the same planes."""
    prev = None
    for y in ys:
        row = [(x, y, height(x, y)) for x in xs]
        if prev:
            for a, b, c, d in zip(prev, prev[1:], row, row[1:]):
                color = finish((a[0] + b[0]) / 2, (a[1] + c[1]) / 2)
                surface.face([a, b, d], color)
                surface.face([a, d, c], color)
        prev = row


def panel(pad, trim, us, vs, point, color, *, depth=0.89):
    """Stations along irregular opposite edges, including a closed fascia."""
    rows = [[point(u, v) for u in us] for v in vs]
    for j, (prev, row) in enumerate(zip(rows, rows[1:])):
        for i, (a, b, c, d) in enumerate(zip(prev, prev[1:], row, row[1:])):
            tint = color(i, j, a, c)
            pad.face([a, b, d], tint)
            pad.face([a, d, c], tint)
    outline = (
        rows[0]
        + [row[-1] for row in rows[1:]]
        + rows[-1][-2::-1]
        + [row[0] for row in rows[-2::-1]]
    )
    skirt(trim, outline, depth, '968a79')


def landing_walk(
    scene,
    ground,
    frame,
    street,
    *,
    start,
    near,
    far,
    width,
    top,
    skew=0,
    end_width=None,
    shoulders=(),
    tint=('c9c2b2', 'cdc7b9', 'c5beaf'),
):
    """Stone bands in a door frame, ending at the first actual kerb triangle.
    The local door faces -Y. Outward distance increases towards the road.
    """
    approach = Approach(frame.x, frame.n, frame.angle, scene.objects[street], near, far)
    finish = end_width or width
    raised = [scene.objects[name] for name in shoulders]
    n = max(6, round(max(width, finish) / 0.613))
    m = max(5, round((approach.kerb(skew)[0] - start) / 0.581))

    def at(s, t):
        u = s * (width * (1 - t) + finish * t) + skew * t
        end, edge = approach.kerb(u)
        x, y = approach.xy(u, start + (end - start) * t)
        z = max(top + (edge + 0.016 - top) * t, ground(x, y) + 0.017 + 0.019 * t)
        for obj in raised:
            ok, p, _, _ = obj.ray_cast((x, y, 22), (0, 0, -1))
            if ok:
                z = max(z, p.z + 0.025)
        return x, y, z

    mesh = Mesh()
    prev = None
    for i in range(n + 1):
        row = [at(i / n - 0.5, j / m) for j in range(m + 1)]
        if prev:
            for j, (a, b, c, d) in enumerate(zip(prev, prev[1:], row, row[1:])):
                edge = i in (1, n) or j == m - 1
                finish_color = (
                    '938c7c' if edge else tint[(i * 109 + j * 37 + i * j) % len(tint)]
                )
                mesh.face([a, b, d], finish_color)
                mesh.face([a, d, c], finish_color)
                if i in (1, n):
                    p, q = (a, b) if i == 1 else (d, c)
                    mesh.face(
                        [p, (*p[:2], p[2] - 0.714), (*q[:2], q[2] - 0.714), q], '837f75'
                    )
        prev = row
    return mesh


class Deck:
    def __init__(self, mesh):
        self.bvh = BVHTree.FromPolygons(mesh.v, mesh.f, all_triangles=True)
        self.patch = GroundPatches.on_triangles(mesh)

    @classmethod
    def on_walk(cls, walk):
        """Keep the top triangles of landing_walk and exclude its side quads."""
        surface = Mesh()
        for face in walk.f:
            if len(face) == 3:
                surface.face([walk.v[i] for i in face], 'ffffff')
        return cls(surface)

    def height(self, u, v):
        hit = self.bvh.ray_cast((u, v, 100), (0, 0, -1))[0]
        if hit is None:
            raise ValueError(('Off deck', u, v))
        return hit.z

    def stripe(self, mesh, a, b, width, color, lift=0.012):
        """Real width in plan, including on ramps. Endpoints are butt joints."""
        x, y = a
        u, v = b
        length = math.hypot(u - x, v - y)
        dx, dy = (v - y) * width / (2 * length), (x - u) * width / (2 * length)
        outline = [
            (x + dx, y + dy),
            (u + dx, v + dy),
            (u - dx, v - dy),
            (x - dx, y - dy),
        ]
        mesh.extend(self.patch.cut(outline, lambda *_: color, lift))

    def parking(self, frame, u, v, angle, kind):
        # Wheel axes lie at +/-510 mm. Solve along the inclined wheelbase,
        # not a terrain-gradient approximation to the slab.
        half = 0.51
        for _ in range(3):
            a, b = (self.height(*point(u, v, angle, d, 0)) for d in (-half, half))
            grade = (b - a) / (2 * half)
            half = 0.51 / math.hypot(1, grade)
        row = (*frame.xy(u, v), (a + b) * 0.5 + 0.002, frame.angle + angle, grade, kind)
        return [round(q, 5) for q in row]


def open_tree_wells(surface, wells):
    """Cut planted openings in coloured paving, keeping each triangle's grade.

    Existing trunks start on the terrain. A raised parking slab must end
    at the inside of its tree grate. Interpolate new corners in the same
    plane as their parent triangle, leaving wheel and stair seats intact.
    """
    assert not surface.face_uvs and not surface.parts
    out = Mesh()
    for ids, tint in zip(surface.f, surface.m, strict=True):
        points = [surface.v[i] for i in ids]
        xs, ys, _ = zip(*points)
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        for x, n, r in wells:
            if x0 >= x + r or x1 <= x - r or y0 >= n + r or y1 <= n - r:
                continue
            # These openings are disjoint, and the mesh step is shorter
            # than the distance between consecutive wells.
            box = [(x - r, n - r), (x + r, n - r), (x + r, n + r), (x - r, n + r)]
            for a, b in zip(box, box[1:] + box[:1]):
                outside = clip_edge(points, a, b, False)
                for j in range(1, len(outside) - 1):
                    face = [outside[0], outside[j], outside[j + 1]]
                    if abs(winding(face)) > 1e-8:
                        out.face(face, tint)
                points = clip_edge(points, a, b, True)
                if len(points) < 3:
                    break
            break
        else:
            out.face(points, tint)
    return out


def tree_square(mesh, u, v, top, width=1.3, deep=0.36, *, opening=0):
    """A soil well with bevelled coping. Existing trees retain the soil at their base."""
    for w, z, h, tint in (
        (width - 0.042, top - deep / 2 - 0.055, deep - 0.075, '796e5e'),
        (width - 0.165, top - 0.092, 0.054, '5d503e'),
    ):
        if not opening:
            mesh.box(u, v, z, w, w, h, tint)
        else:
            ring = w / 2 - opening
            assert ring > 0
            for sign in (-1, 1):
                shift = sign * (opening + ring / 2)
                mesh.box(u + shift, v, z, ring, w, h, tint)
                mesh.box(u, v + shift, z, 2 * opening, ring, h, tint)
    for k in range(4):
        angle = k * math.pi / 2
        x, y = point(u, v, angle, 0.06, (width - 0.12) * 0.5)
        mesh.box(x, y, top - 0.056, width - 0.122, 0.12, 0.112, 'bcb8ab', angle)
        mesh.box(x, y, top + 0.006, width - 0.133, 0.106, 0.014, 'cecab8', angle)
    return top - 0.065


def rail(mesh, start, end, *, step=1.42, height=0.96):
    """Brushed steel tubular guard with a double top cap and post base plates."""

    def at(t, h):
        x, y, z = (a + t * (b - a) for a, b in zip(start, end, strict=True))
        return x, y, z + h

    for h in (0.16, 0.39, 0.62, height - 0.124, height):
        mesh.line(
            at(0, h),
            at(1, h),
            0.027 if h == height else 0.012,
            'a6a8a3' if h == height else '777f7c',
            7,
        )
    n = max(1, math.ceil(math.dist(start, end) / step))
    for i in range(n + 1):
        t = i / n
        mesh.line(at(t, -0.022), at(t, height), 0.024, '929990', 7)
        mesh.cylinder(*at(t, 0.015), 0.073, 0.043, '666a65', 8)


def existing_deck(obj, finishes, *, frame=None):
    """Use each original diagonal, including non-planar aprons."""
    mesh = Mesh()
    vertices = obj.data.vertices
    available = {
        i for i, m in enumerate(obj.data.materials) if m and m.name in finishes
    }
    for tri in obj.data.loop_triangles:
        if tri.material_index not in available:
            continue
        a, b, c = (vertices[i].co[:] for i in tri.vertices)
        if (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]) > 1e-7:
            mesh.face([a, b, c], 'ffffff')
    if frame is not None:
        mesh.v = [frame.local(*p) for p in mesh.v]
    return Deck(mesh)


def lit_surface(obj, x, y, materials=None):
    """Sample a local ground object with an optional surface-name constraint."""
    ok, p, _, i = obj.ray_cast((x, y, 40), (0, 0, -1))
    if ok and (
        not materials
        or obj.data.materials[obj.data.polygons[i].material_index].name in materials
    ):
        return p.z
    return -math.inf


def skirt(mesh, outline, depth=0.46, tint='938b7a'):
    """Vertical fascia along a counterclockwise sequence of paved edges."""
    for a, b in zip(outline, outline[1:]):
        mesh.face([a, (*a[:2], a[2] - depth), (*b[:2], b[2] - depth), b], tint)


def flush_grille(mesh, x, y, height, radius=0.746, *, open_root=False):
    """A narrow slotted iron grate on the actual slope around the root ball."""
    n = 14
    step = radius * 2 / n

    def plate(x0, x1, y0, y1, z, c):
        pts = [
            (u, v, height(u, v) + z)
            for u, v in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
        ]
        mesh.face(pts[:3], c)
        mesh.face([pts[0], pts[2], pts[3]], c)

    for i in range(n):
        u = x - radius + i * step
        for j in range(n):
            if open_root and 4 <= i < 10 and 4 <= j < 10:
                continue
            v = y - radius + j * step
            plate(
                u, u + step, v, v + step, 0.024, '564b3e' if (i + j) % 4 else '615141'
            )
    for i in range(n):
        u = x - radius + i * step
        split = (3 * step if open_root else 0.271) if 4 <= i < 10 else 0.007
        for a, b in ((y - radius, y - split), (y + split, y + radius)):
            coords = stations(a, b, 0.211)
            for low, high in zip(coords, coords[1:]):
                plate(
                    u + 0.017,
                    u + step - 0.017,
                    low,
                    high,
                    0.039,
                    '394441' if i % 2 else '46524a',
                )
    for s in (-1, 1):
        for i in range(n):
            a = -radius + i * step
            t = radius * s
            plate(x + a, x + a + step, y + t - 0.043, y + t + 0.043, 0.048, '727775')
            plate(x + t - 0.043, x + t + 0.043, y + a, y + a + step, 0.047, '787972')
    return height(x, y) + 0.024
