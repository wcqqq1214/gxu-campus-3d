"""Seat way/948683808 against the Biyun approach and close its exposed edges."""

from array import array


def _panels(north):
    # Coordinates follow the original road and bridge sections in the model.
    # Overlap the approach by 12 mm. Raise the west and east ends 6 and 8 mm
    # above its -1.7017% edge to clear the separately encoded fascia.
    south = []
    for x in (352.1362, 354.6378, 357.1394):
        dx = x - 351.64618
        south.append(
            (x, -11.632982 + dx / 12 - 0.012, 4.446073 - 0.016617 * dx + 0.0058)
        )

    rows = [south]
    # Fractions of run and fall. Ease at the crown and at the old north edge.
    for t, fall, stride in (
        (0.12, 0.047, 4),
        (0.28, 0.22, 4),
        (0.72, 0.78, 4),
        (0.88, 0.96, 2),
    ):
        row = []
        for i in range(0, 9, stride):
            x, y, z = (a + (b - a) * i / 8 for a, b in zip(south[0], south[-1]))
            e, n, u = north[i]
            row.append((x + (e - x) * t, y + (n - y) * t, z + (u - z) * fall))
        rows.append(row)
    rows.append(north)

    for lo, hi in zip(rows, rows[1:]):
        step = (len(hi) - 1) // (len(lo) - 1)
        for i, (a, b) in enumerate(zip(lo, lo[1:])):
            j = i * step
            if step == 2:
                yield a, hi[j + 1], hi[j]
                yield a, b, hi[j + 1]
                yield b, hi[j + 2], hi[j + 1]
            else:
                yield a, b, hi[j]
                yield b, hi[j + 1], hi[j]

    # West, south and east returns. The original north edge stays shared.
    rim = [r[0] for r in reversed(rows)] + south[1:-1] + [r[-1] for r in rows]
    for a, b in zip(rim, rim[1:]):
        low_a, low_b = (*a[:2], 3.10), (*b[:2], 3.10)
        yield b, a, low_a
        yield b, low_a, low_b


def join_landing(mesh, road):
    """Run once on base['roads'] after grade_pavements. Return changed face slots."""
    local = {
        i
        for i, (e, n, _) in enumerate(mesh.v)
        if 352.10 < e < 357.26 and -11.38 < n < 2.20
    }
    slots = [
        i
        for i, (f, m) in enumerate(zip(mesh.f, mesh.m))
        if m == road and f[0] in local and local.issuperset(f)
    ]
    old = {v for i in slots for v in mesh.f[i]}
    ids = {tuple(mesh.v[v]): v for v in old if mesh.v[v][1] > 1.8}
    if len(slots) != 19 or len(ids) != 9:
        raise ValueError(
            'Expected the original 19 Biyun end faces and 9 north vertices'
        )

    # Reuse only vertices private to the cut. Grading can split shared corners.
    free = old.difference(ids.values())
    cut = set(slots)
    for i, face in enumerate(mesh.f):
        if i not in cut:
            free.difference_update(face)

    return _write_panels(mesh, road, ids, _panels(sorted(ids)), slots, free)


def _write_panels(mesh, road, ids, panels, slots=(), free=()):
    """Share panel corners and reuse only the landing's vacated slots."""
    triangles = list(panels)
    missing = {p for tri in triangles for p in tri} - ids.keys()

    def vertex(p):
        # Mesh.face can split all corners. Reuse any surplus on repeated
        # corners before compact_source welds them.
        if p not in ids or len(free) > len(missing):
            missing.discard(p)
            if free:
                ids[p] = free.pop()
                mesh.v[ids[p]] = p
            else:
                ids[p] = len(mesh.v)
                mesh.v.append(p)
        return ids[p]

    faces = [tuple(map(vertex, tri)) for tri in triangles]
    for i, face in zip(slots, faces):
        mesh.f[i] = face
        mesh.face_uvs.pop(i, None)
    start = len(mesh.f)
    extra = faces[len(slots) :]
    mesh.f.extend(extra)
    mesh.m.extend([road] * len(extra))
    return [*slots, *range(start, len(mesh.f))]


def _north_panels(points):
    panels, cuts = [], []
    # Three vertices on the south edge of cross street way/760095244.
    cross = [
        min(
            (p for p in points if abs(p[0] - x) < 0.05 and 91 < p[1] < 93),
            key=lambda p: p[1],
        )
        for x in (352.63, 355.21, 365.52)
    ]
    for side, a, b in ((-1, cross[0], cross[1]), (1, cross[1], cross[2])):
        # Follow the existing 5 m road. The first pair is the landing's end post.
        edge = 354.737 + side * 2.5
        line = sorted(
            (p for p in points if abs(p[0] - edge - 0.007416 * (p[1] - 1.977)) < 0.012),
            key=lambda p: (p[1], p[2]),
        )
        # Share the cut with the paving so Draco rounds both edges together.
        u, v = line[-2:]
        slope = (b[1] - a[1]) / (b[0] - a[0])
        t = (a[1] - u[1] + slope * (u[0] - a[0])) / (
            v[1] - u[1] - slope * (v[0] - u[0])
        )
        line[-1] = tuple(x + t * (y - x) for x, y in zip(u, v))
        cuts.append((u, v, line[-1], t))
        low, top, *rest = line
        for end in rest:
            foot = (*end[:2], min(3.10, end[2] - 0.65))
            for face in ((top, end, low), (end, foot, low)):
                panels.append(face if side < 0 else face[::-1])
            top, low = end, foot
    return panels, cuts


def _split_tip(mesh, faces, ids, u, v, tip, t):
    # Find the actual face corners, even when adjacent faces have separate IDs.
    (i,) = (i for i, points in faces.items() if u in points and v in points)
    a, b = faces[i].index(u), faces[i].index(v)

    def split(values, middle):
        left, right = list(values), list(values)
        left[b] = right[a] = middle
        return left, right

    ids[u] = mesh.f[i][a]
    ids[tip] = len(mesh.v)
    mesh.v.append(tip)
    if i in mesh.face_uvs:
        uv = mesh.face_uvs[i]
        mid = tuple(x + t * (y - x) for x, y in zip(uv[a], uv[b]))
        mesh.face_uvs[i], mesh.face_uvs[len(mesh.f)] = split(uv, mid)
    left, right = split(mesh.f[i], ids[tip])
    mesh.f[i] = tuple(left)
    mesh.f.append(tuple(right))
    mesh.m.append(mesh.m[i])


def close_north_edges(mesh, road):
    """Run after join_landing, before compact_source welds split corners."""
    local = {
        i for i, (x, y, _) in enumerate(mesh.v) if 352 < x < 366 and 1.8 < y < 94.2
    }
    # Match Blender's float32 positions without welding or moving the existing top.
    ids, faces = {}, {}
    points = {j: tuple(array('f', mesh.v[j])) for j in local}
    for i, mat in enumerate(mesh.m):
        if mat != road or local.isdisjoint(mesh.f[i]):
            continue
        face = mesh.f[i]
        ids.update((points[j], j) for j in face if j in local)
        if len(face) == 3:
            faces[i] = tuple(map(points.get, face))

    panels, cuts = _north_panels(ids)
    for cut in cuts:
        _split_tip(mesh, faces, ids, *cut)
    return _write_panels(mesh, road, ids, panels)
