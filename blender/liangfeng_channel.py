"""Local opening below the Liangfeng crossing. All coordinates are campus ENU metres."""

from math import dist

LEFT, RIGHT = -165.75, -145.25
# Include the narrow modeled shoreline lip just lakeward of both water edges.
CUT = (LEFT, -819.45, RIGHT, -804.45)
WATER = 'shore-liangfeng-channel'
SOFFIT = 'site-liangfeng-abutments'


def clipped(corners):
    """Return outside polygons, interpolating every component, or None for no edit."""
    xmin, ymin, xmax, ymax = CUT
    if (
        max(p[0] for p in corners) <= xmin
        or min(p[0] for p in corners) >= xmax
        or max(p[1] for p in corners) <= ymin
        or min(p[1] for p in corners) >= ymax
    ):
        return None
    inside = list(corners)
    outside = []
    for axis, edge, sign in [(0, xmin, 1), (0, xmax, -1), (1, ymin, 1), (1, ymax, -1)]:
        positive, negative = [], []
        for p, q in zip(inside, inside[1:] + inside[:1]):
            a, b = sign * (p[axis] - edge), sign * (q[axis] - edge)
            (positive if a >= 0 else negative).append(p)
            if a * b < 0:
                t = a / (a - b)
                v = tuple(s + t * (e - s) for s, e in zip(p, q))
                positive.append(v)
                negative.append(v)
            elif a == 0:
                negative.append(p)
        inside = positive
        if len(inside) < 3:
            return None
        if valid(negative):
            outside.append(negative)
    return outside if valid(inside) else None


def valid(poly):
    if len(poly) < 3:
        return False
    a = poly[0][:3]
    for p, q in zip(poly[1:], poly[2:]):
        b = [p[i] - a[i] for i in range(3)]
        c = [q[i] - a[i] for i in range(3)]
        if (
            sum((b[i - 1] * c[i - 2] - b[i - 2] * c[i - 1]) ** 2 for i in range(3))
            > 1e-18
        ):
            return True
    return False


def crop(mesh):
    """Retain original face indices into the vertex array for every unaffected face."""
    faces, materials, uvs = [], [], {}
    for i, (face, mat) in enumerate(zip(mesh.f, mesh.m)):
        points = [mesh.v[j] for j in face]
        uv = mesh.face_uvs.get(i)
        if uv is not None:
            points = [(*p, *tex) for p, tex in zip(points, uv)]
        parts = clipped(points)
        if parts is None:
            if uv is not None:
                uvs[len(faces)] = uv
            faces.append(face)
            materials.append(mat)
            continue
        for poly in parts:
            start = len(mesh.v)
            mesh.v.extend(p[:3] for p in poly)
            if uv is not None:
                uvs[len(faces)] = [p[3:] for p in poly]
            faces.append(tuple(range(start, len(mesh.v))))
            materials.append(mat)
    mesh.f, mesh.m, mesh.face_uvs = faces, materials, uvs


def shore_edges(water_vertices):
    near = [p for p in water_vertices if -171 < p[0] < -137 and -821 < p[1] < -803]

    def nearest(x, y):
        p = min(near, key=lambda v: dist(v[:2], (x, y)))
        if dist(p[:2], (x, y)) > 0.25:
            raise ValueError('Liangfeng shoreline endpoints changed')
        return p

    return [
        (nearest(-167.34, -818.54), nearest(-139.83, -818.54)),
        (nearest(-167.21, -805.40), nearest(-143.66, -805.40)),
    ]


def water_faces(edges, axis):
    """Flat lake entrances meet a short transition concealed beneath the bridge deck."""

    def shoreline(pair, x):
        p, q = pair
        t = (x - p[0]) / (q[0] - p[0])
        return tuple(a + t * (b - a) for a, b in zip(p, q))

    def section(x):
        south, north = [shoreline(pair, x) for pair in edges]
        y = axis(x)
        # A submerged overlap covers half a campus-wide 15-bit quantum
        # even in a direct selection export of the editable objects.
        return [
            (x, south[1] - 0.10, south[2] - 0.003),
            south,
            (x, y - 3.4, south[2]),
            (x, y + 3.4, north[2]),
            north,
            (x, north[1] + 0.10, north[2] - 0.003),
        ]

    left, right = section(LEFT), section(RIGHT)
    for j in range(len(left) - 1):
        yield [left[j], right[j], right[j + 1], left[j + 1]]


def abutment_faces(bank_edges, deck, axis):
    def underside(x, side):
        y = axis(x) + side * 4.16
        return (x, y, deck(x, axis(x) + side * 4) - 0.225)

    xs = [LEFT, -150.0, RIGHT]
    for a, b in zip(xs, xs[1:]):
        yield (
            SOFFIT,
            'bridgeConcrete',
            [underside(a, -1), underside(a, 1), underside(b, 1), underside(b, -1)],
        )
    for side, x in [(1, LEFT), (-1, RIGHT)]:
        # Use the *actual clipped grass edges*, including the intermediate
        # vertices introduced by triangulation. Each return has a solid cap
        # reaching from behind the bank to the face inside the opening.
        south, north = bank_edges[x]
        top = [*south, *north]
        bottom = min(p[2] for p in top) - 2.2
        for p, q in zip(top, top[1:]):
            front = [(x + side * 0.08, v[1], v[2] + 0.004) for v in (p, q)]
            back = [(x - side * 0.045, v[1], v[2] - 0.012) for v in (p, q)]
            crest = [(x - side * 0.012, v[1], v[2] + 0.004) for v in (p, q)]
            buried = [back[0], crest[0], crest[1], back[1]]
            cap = [crest[0], front[0], front[1], crest[1]]
            face = [
                front[0],
                (front[0][0], p[1], bottom),
                (front[1][0], q[1], bottom),
                front[1],
            ]
            yield SOFFIT, 'stone', buried if side == 1 else buried[::-1]
            yield SOFFIT, 'stone', cap if side == 1 else cap[::-1]
            yield SOFFIT, 'stone', face if side == 1 else face[::-1]
        for endpoint, direction in [(top[0], -1), (top[-1], 1)]:
            _, y, z = endpoint
            a, b = sorted((x - side * 0.045, x + side * 0.08))
            end = [(a, y, bottom), (b, y, bottom), (b, y, z), (a, y, z)]
            yield SOFFIT, 'stone', end if direction < 0 else end[::-1]


def bank_sections(points, axis):
    sections = {}
    for x in (LEFT, RIGHT):
        # The clipped bank includes its top and toe. Only grass faces go
        # into this function, so every selected point is on the upper edge.
        line = sorted(
            {(x, p[1], p[2]) for p in points if abs(p[0] - x) < 0.002},
            key=lambda p: p[1],
        )
        sides = [[p for p in line if (p[1] - axis(x)) * side > 0] for side in (-1, 1)]
        if any(len(s) < 2 for s in sides):
            raise ValueError(f'Missing clipped bridge bank at {x}')
        sections[x] = sides
    return sections
