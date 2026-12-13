"""Join both ends of way/685682496 at Junwu to the fixed west walk grid."""

_B = (-467.544, -621.9705, 3.72758)
_C = (-466.212, -621.9585, 3.74968)
_D = (-464.8716, -621.9465, 3.8181)
_E = (-456.7958, -624.9015, 3.6064)
_F = (-454.7959, -624.8895, 3.8231)


def _top(mesh, x, y, target=None):
    # Match the 0.1 mm survey column. Road grading can duplicate its top
    # between the deck triangles and the skirt, whose foot stays put.
    column = [
        i
        for i, (e, n, _) in enumerate(mesh.v)
        if abs(e - x) < 0.00005 and abs(n - y) < 0.00005
    ]
    top = max(column, key=lambda i: mesh.v[i][2])
    if target:
        height = mesh.v[top][2]
        for i in column:
            if height - mesh.v[i][2] < 0.001:
                mesh.v[i] = (mesh.v[i][0], *target)
    return top


def _edge(mesh, a, b):
    """Return the face and remaining corners after the directed edge a -> b."""
    for i, face in enumerate(mesh.f):
        if a in face:
            j = face.index(a)
            edge = face[j:] + face[:j]
            if edge[1] == b:
                return i, *edge[2:]


def _replace(mesh, i, faces, uv):
    first = len(mesh.f)
    mesh.f[i] = faces[0]
    mesh.f.extend(faces[1:])
    mesh.m.extend([mesh.m[i]] * (len(faces) - 1))
    if uv:
        for index, face in zip([i, *range(first, len(mesh.f))], faces):
            mesh.face_uvs[index] = [uv[v] for v in face]


def _join(mesh, navigation):
    if navigation:
        a = _top(mesh, -467.596, -621.992, (-621.9745, 3.721))
        d = _top(mesh, -464.876, -621.964, _D[1:])
        east = (-456.799, -624.883), (-454.803, -624.868)
    else:
        a = _top(mesh, -467.8715, -621.9883)
        d = _top(mesh, _D[0], -621.9623, _D[1:])
        east = (_E[0], -624.8872), (_F[0], -624.8698)
    _top(mesh, *east[0], _E[1:])
    _top(mesh, *east[1], _F[1:])

    # Insert the two bends inside the original vertex group. Leave the ramp
    # corner A in place and overlap the grid by 1.5 mm along B-C-D.
    b = len(mesh.v)
    if mesh.parts:
        b = next(end for _, start, end in mesh.parts if start <= d < end)

        def shift(i):
            return i + 2 if i >= b else i

        mesh.parts = [(name, shift(s), shift(e)) for name, s, e in mesh.parts]
        mesh.f = [tuple(map(shift, face)) for face in mesh.f]
    c = b + 1
    mesh.v[b:b] = [_B, _C]
    deck, tip = _edge(mesh, d, a)
    if navigation:
        # Flip the short link's diagonal to follow the visible deck to the next row.
        side, far = _edge(mesh, d, tip)
        border = [(tip, far, b)]
    else:
        side, low_d, low_a = _edge(mesh, a, d)
        far = tip
        border = [(a, b, low_d), (b, c, low_d), (c, d, low_d), (a, low_d, low_a)]

    def corners(i):
        return dict(zip(mesh.f[i], mesh.face_uvs.get(i, ())))

    deck_uv, side_uv = corners(deck), corners(side)
    if navigation:
        deck_uv.update(side_uv)
        side_uv = deck_uv
    for uv in [deck_uv] if navigation else [deck_uv, side_uv]:
        if uv:
            for j in (b, c):
                t = (mesh.v[j][0] - mesh.v[a][0]) / (mesh.v[d][0] - mesh.v[a][0])
                uv[j] = tuple(x + t * (y - x) for x, y in zip(uv[a], uv[d]))
    _replace(mesh, deck, [(d, c, far), (c, b, far), (b, a, tip)], deck_uv)
    _replace(mesh, side, border, side_uv)


def join_walks(base):
    _join(base['site-mainwalk--1--2'], False)
    _join(base['navigation-west-walk-grid-1-1'], True)


def fit_export(mesh):
    """Bias only the temporary mainwalk tops for 15-bit Draco export."""
    # Cross one northing step at C and E-F. Deck and curb have different
    # height origins, so shift B, D and E to keep the white end walls below red.
    offsets = {
        _B[:2]: (0, -0.004),
        _C[:2]: (0.005, 0),
        _D[:2]: (0, -0.004),
        _E[:2]: (-0.007, 0.002),
        _F[:2]: (-0.007, 0),
    }
    for vertex in mesh.vertices:
        p = vertex.co
        if delta := offsets.get((round(p.x, 4), round(p.y, 4))):
            p.y += delta[0]
            p.z += delta[1]
    mesh.update()
