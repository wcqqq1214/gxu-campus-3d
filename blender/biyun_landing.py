"""Seat the graded concrete end of way/948683808 against the Biyun approach."""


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

    triangles = list(_panels(sorted(ids)))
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
    return slots + list(range(start, len(mesh.f)))
