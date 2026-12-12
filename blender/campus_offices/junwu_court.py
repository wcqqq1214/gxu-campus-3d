"""Junwu forecourt. Surveyed pavement edges in campus ENU metres."""

from math import hypot, sin

from geometry import Mesh
from humanities_facades import finish

GROUND = 3.674
RAMP_EAST = 3.954

# Inside edge of the existing red walk, south to north around its inset.
WALK = (
    (-467.84790, -624.98267, 3.51552),
    (-467.87155, -621.98792, 3.68676),
    (-467.54395, -621.97180, 3.72738),
    (-467.54395, -621.17993, 3.77436),
    (-466.91995, -620.50800, 3.82389),
    (-466.89618, -620.48389, 3.82684),
    (-466.00806, -619.29602, 3.94228),
    (-465.96014, -619.15186, 3.95697),
    (-465.99619, -618.99585, 3.96976),
    (-466.11615, -618.90002, 3.98823),
    (-467.56808, -618.22815, 4.07443),
    (-467.59189, -615.89996, 4.16845),
)


def surface_face(mesh, points, mat, surface):
    if surface is None:
        mesh.face(points, mat)
    else:
        finish_id, uv = surface
        mesh.face(points, finish_id, [uv((x, y)) for x, y, _ in points])


def flag_uv(start, end):
    # Four flags per repeat, with the long edge following the stair front.
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = hypot(dx, dy)
    tx, ty = dx / length, dy / length

    def uv(point):
        x, y = point[0] - start[0], point[1] - start[1]
        return ((x * tx + y * ty) / 2.8, (x * ty - y * tx) / 2.0)

    return uv


def paved(mesh, rim, triangles, bottom, mat, surface=None):
    """Close a counterclockwise top with a specified diagonal at every fold."""
    # A buried return under the walk catches small independent GLB rounding
    # errors. The visible rim ends at the measured seam.
    low = [(p[0] + (0.024 if p in WALK else 0), p[1], bottom) for p in rim]
    for face in triangles:
        surface_face(mesh, [rim[i] for i in face], mat, surface)
        mesh.face([low[i] for i in reversed(face)], mat)
    for i in range(len(rim)):
        mesh.face([low[i - 1], low[i], rim[i], rim[i - 1]], mat)


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def landing(mesh, a, b, c, d, surface, trim):
    # Flags continue flush into a single solid edge course.
    p, q = mix(a, d, 0.90), mix(b, c, 0.90)
    ring = [(*v, GROUND) for v in (a, p, d, c, q, b)]
    surface_face(mesh, [ring[i] for i in (0, 1, 4, 5)], trim, surface)
    mesh.face([ring[i] for i in (1, 2, 3, 4)], trim)
    center = (*mix(a, c, 0.5), 2.95)
    for start, end in zip(ring, ring[1:] + ring[:1]):
        lo, hi = (*start[:2], 2.95), (*end[:2], 2.95)
        mesh.face([lo, hi, end, start], trim)
        mesh.face([hi, lo, center], trim)


def planter(mesh, start, end, width, stone, soil, leaves, detail):
    # Local +v is to the left of the planting line. The coping follows its grade.
    dx, dy, dz = (q - p for p, q in zip(start, end))
    length = hypot(dx, dy)
    tx, ty = dx / length, dy / length

    def point(u, v, h):
        return (
            start[0] + u * tx - v * ty,
            start[1] + u * ty + v * tx,
            start[2] + u * dz / length + h,
        )

    def block(a, b, c, d, h, material):
        rim = [point(u, v, h) for u, v in ((a, c), (b, c), (b, d), (a, d))]
        paved(mesh, rim, [(0, 1, 2), (0, 2, 3)], 2.90, material)

    r = width / 2
    lip = 0.075
    block(0, length, -r, lip - r, 0, stone)
    block(0, length, r - lip, r, 0, stone)
    block(0, lip, lip - r, r - lip, 0, stone)
    block(length - lip, length, lip - r, r - lip, 0, stone)
    block(lip, length - lip, lip - r, r - lip, -0.045, soil)

    # One clipped hedge follows the coping. Shorter, narrower ends and a
    # lightly irregular crown keep the silhouette continuous in both LODs.
    profile = [
        (-0.62, -0.075),
        (0.62, -0.075),
        (0.91, 0.11),
        (1, 0.38),
        (0.74, 0.51),
        (0, 0.55),
        (-0.74, 0.51),
        (-1, 0.38),
        (-0.91, 0.11),
    ]
    count = 11 if detail else 6
    prev = None
    for i in range(count + 1):
        end_cap = i in (0, count)
        u = 0.06 + (length - 0.12) * i / count
        spread = 0.77 if end_cap else 1 + 0.035 * sin(4.3 * i)
        ring = []
        for j, (v, h) in enumerate(profile):
            lift = -0.065 if end_cap else 0.022 * sin(2.7 * i + 1.9 * j)
            ring.append(point(u, v * r * spread, h + lift if h > 0 else h))
        if prev is None:
            mesh.face(ring[::-1], leaves[1])
        else:
            for j in range(len(profile)):
                shade = 0 if j in (0, 1, 2) else 2 if j in (5, 6) else 1
                mesh.face([prev[j - 1], prev[j], ring[j], ring[j - 1]], leaves[shade])
        prev = ring
    mesh.face(ring, leaves[1])


def build_court(mesh, C, detail, F, G, H, P, west, outward):
    def material(name, rgb):
        return finish(C, 'Office JW ' + name, rgb, 0.89)

    stone = material('court stone', (0.505, 0.458, 0.394))
    trim = material('court border', (0.418, 0.372, 0.315))
    asphalt = material('asphalt', (0.044, 0.043, 0.046))
    soil = material('bed soil', (0.089, 0.064, 0.039))
    leaves = [
        material('hedge shade', (0.032, 0.059, 0.015)),
        material('hedge', (0.078, 0.135, 0.024)),
        material('hedge tips', (0.145, 0.213, 0.039)),
    ]
    court = Mesh()
    a, b = outward(H, 1.725), outward(west, 1.725)
    c, d = outward(west, 3.37), outward(H, 3.37)
    surface = (C['Office JW stone flags'], flag_uv(H, west))
    landing(court, a, b, c, d, surface, trim)
    # Wrap behind the hedge, up to the inside edge of the walk. Leave the
    # upper part of the ramp edge exposed as the low retaining cheek.
    g = (*G, RAMP_EAST)
    f = (*F, GROUND)
    rim = [
        g,
        *WALK[7:],
        (*d, GROUND),
        (*a, GROUND),
        (*H, GROUND),
        (*mix(G, H, 0.275), 4.058),
    ]
    paved(
        court,
        rim,
        [
            (7, 8, 9),
            (5, 6, 7),
            (2, 3, 0),
            (0, 1, 2),
            (5, 7, 9),
            (4, 0, 3),
            (4, 5, 9),
            (9, 0, 4),
        ],
        2.95,
        stone,
        surface,
    )

    # Side landing at the five short risers, and the black throat of the ramp.
    # The outer corner rises 51 mm to clear the bank south of F.
    side = [(*P, GROUND), (-470.21081, -625.10481, 3.725), (-468.55, -623.10, 3.690), f]
    paved(court, side, [(0, 1, 2), (0, 2, 3)], 2.95, stone, surface)
    mesh.add_part('正阶石材前场与侧阶落地', court)
    throat = Mesh()
    rim = [f, side[2], side[1], *WALK[:8], g]
    paved(
        throat,
        rim,
        [
            (0, 1, 4),
            (1, 2, 3),
            (1, 3, 4),
            (10, 11, 9),
            (8, 9, 11),
            (4, 5, 6),
            (8, 11, 7),
            (0, 4, 6),
            (7, 11, 6),
            (0, 6, 11),
        ],
        2.95,
        asphalt,
    )
    mesh.add_part('斜坡下口柏油接头', throat)

    beds = Mesh()
    planter(
        beds,
        (-468.7972, -617.3484, 4.115),
        (-471.8369, -615.9403, 3.84),
        0.70,
        trim,
        soil,
        leaves,
        detail,
    )
    planter(
        beds,
        (-481.3275, -609.3008, 3.67),
        (-483.6877, -611.9927, 3.67),
        0.68,
        trim,
        soil,
        leaves,
        detail,
    )
    mesh.add_part('正阶两侧石沿花池与矮篱', beds)
