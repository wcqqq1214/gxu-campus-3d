"""Geometry of the actual split outside the main South Gate, in local ENU metres."""

import math
from collections import defaultdict
from itertools import pairwise

import numpy as np
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from geometry import Mesh
from site_geometry import inside
from south_gate_access import FILL, ORIGIN, WALK
from south_gate_axis import (
    ASPHALT,
    SOUTH,
    WALKS,
    add,
    bounding_faces,
    edit,
    fan,
    rect,
    road_edges,
    sample,
    split,
    strips,
    tree,
    z_at,
)
from south_gate_paving import ensure_stone, finish, stone_uv
from south_gate_site import ground

DECK = FILL
PAINT = 'site-south-gate-fork-markings'
PAVEMENT = 'site-south-gate-junction-pavement'
LAYERS = (PAINT, PAVEMENT)
FORK_BOX = (-34.0, 28.0, -76.0, SOUTH)
FORECOURT_BOX = (-25.0, 25.0, -61.0, 0.0)
ISLAND_SHIFT = (1.42, 2.25)
STREET_TIE = ((-30.0, -55.0), (26.0, -75.5))

# North-up Esri mosaic, registered to the school gate, with the two lane edges
# picked independently. The last two points on each side fall on the street tie-in.
WEST = (
    (-23.0, -10.77),
    (-27.0, -11.51),
    (-32.0, -12.81),
    (-35.6, -14.00),
    (-38.7, -15.97),
    (-41.0, -19.08),
    (-43.2, -24.43),
    (-45.5, -30.0),
)
EAST = (
    (-23.0, 7.02),
    (-26.2, 8.29),
    (-30.6, 9.98),
    (-35.7, 11.27),
    (-40.9, 12.00),
    (-46.0, 12.34),
    (-50.4, 13.77),
    (-54.2, 16.45),
    (-57.5, 20.43),
    (-61.1, 26.0),
)
ISLAND = (
    (0.26, -24.10),
    (1.59, -24.74),
    (2.63, -26.44),
    (3.42, -29.08),
    (4.11, -32.29),
    (4.45, -35.60),
    (4.40, -38.60),
    (3.88, -40.82),
    (2.65, -42.35),
    (0.48, -43.00),
    (-1.78, -42.74),
    (-3.37, -41.70),
    (-4.08, -39.98),
    (-4.30, -37.69),
    (-4.08, -34.92),
    (-3.55, -31.55),
    (-2.72, -28.39),
    (-1.57, -25.80),
    (-0.63, -24.62),
)
POT_MATERIALS = {
    'gatePot',
    'gateLime',
    'gateBurgundy',
    'gateBloom',
    'bark',
    'leaf',
    'roadWhite',
}
DRIVING_MATERIALS = ('road', 'asphalt', 'roadWhite', 'roadYellow')
APRON_OUTSIDE = (
    (
        (-23.0, -21.18),
        (-29.0, -22.0),
        (-35.2, -22.15),
        (-38.7, -23.15),
        (-41.4, -25.28),
        (-43.2, -26.45),
    ),
    (
        (-23.0, 17.43),
        (-29.0, 17.47),
        (-35.8, 17.47),
        (-39.3, 18.48),
        (-42.5, 18.68),
        (-46.0, 17.20),
        (-50.4, 16.89),
        (-54.2, 18.51),
        (-57.5, 21.86),
    ),
)
PHOTO_APRON = ((-2.35, -40.95), (0.30, -41.35), (2.60, -41.00))
ISLAND_GROUP = '门前铺装分流岛 · 低路缘与留白拍照区'


def curve(stations, step=0.48):
    """Sample a shape-preserving Hermite curve through surveyed cross-sections."""
    rows = np.array(stations[::-1])
    y, x = rows.T
    slopes = np.diff(x) / np.diff(y)
    tangent = [slopes[0]]
    for a, b in pairwise(slopes):
        tangent.append(2 * a * b / (a + b) if a * b > 0 else 0.0)
    tangent.append(slopes[-1])
    samples = [(x[0], y[0])]
    for i, (a, b) in enumerate(pairwise(y)):
        for t in np.linspace(0, 1, math.ceil((b - a) / step) + 1)[1:]:
            w = t * t * (3 - 2 * t)
            ex = (
                (1 - w) * x[i]
                + w * x[i + 1]
                + (b - a) * t * (1 - t) * ((1 - t) * tangent[i] - t * tangent[i + 1])
            )
            samples.append((float(ex), float(a + t * (b - a))))
    return samples[::-1]


def ccw(ring):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in pairwise([*ring, ring[0]]))
    return np.asarray(ring if area > 0 else ring[::-1], dtype=float)


def parts(ring):
    outline = [Vector((*p, 0)) for p in ring]
    return [
        ccw([tuple(outline[p] if isinstance(p, int) else p)[:2] for p in tri])
        for tri in tessellate_polygon([outline])
    ]


def grid(ring, step):
    for tri in parts(ring):
        for i in range(
            math.floor(min(tri[:, 0]) / step), math.ceil(max(tri[:, 0]) / step)
        ):
            for j in range(
                math.floor(min(tri[:, 1]) / step), math.ceil(max(tri[:, 1]) / step)
            ):
                bounds = rect((i * step, (i + 1) * step, j * step, (j + 1) * step))
                _, inside = split(tri, bounds)
                if inside is not None:
                    yield inside


def grade_at(x, y):
    return ground(x + ORIGIN[0], y + ORIGIN[1])


def surface(mesh, polys, height, mat, stone=False):
    for poly in polys:
        for tri in fan(np.array([(x, y, height(x, y)) for x, y in poly])):
            uv = (
                [stone_uv(x + ORIGIN[0], y + ORIGIN[1]) for x, y, z in tri]
                if stone
                else None
            )
            add(mesh, tri, mat, uv)


def edging(mesh, edge, bottom, top, mat):
    for a, b in pairwise(edge):
        add(
            mesh,
            np.array(
                [(*a, bottom(*a)), (*b, bottom(*b)), (*b, top(*b)), (*a, top(*a))]
            ),
            mat,
        )


def apron_geometry(edges):
    rows = []
    for edge, outside in zip(edges, APRON_OUTSIDE):
        outer = curve(outside)
        ys = np.array(edge[::-1])[:, 1]
        xs = np.array(edge[::-1])[:, 0]
        inner = [(float(np.interp(y, ys, xs)), y) for x, y in outer]
        rows.append((inner, outer))
    return rows


def translate_display(mesh, colors):
    ids = {colors[n] for n in POT_MATERIALS if n in colors}
    vertices = {
        i
        for face, mat in zip(mesh.f, mesh.m)
        if mat in ids
        for i in face
        if mesh.v[i][1] < ORIGIN[1] - 25
    }
    dx, dy = ISLAND_SHIFT
    # Move the display rigidly, so pot bottoms and rail profiles remain level.
    dz = grade_at(-1.4 + dx, -35 + dy) - grade_at(-1.4, -35)
    for i in vertices:
        x, y, z = mesh.v[i]
        mesh.v[i] = (x + dx, y + dy, z + dz)


def refine_forecourt(mesh, colors):
    """Update the gate-owned stone in both LODs before the landmark is exported."""
    stone = ensure_stone(colors)
    curb = colors['curb']
    # The old island, its continuous kerb and both old apron tails are replaced.
    clip = rect((-24.0, 20.0, -47.5, SOUTH))
    edit(mesh, FORECOURT_BOX, [clip], {colors['gatePaving'], curb})
    translate_display(mesh, colors)
    finish(mesh, colors, ('gatePaving',))

    rim = list(ccw(ISLAND))
    # The independent island has a slim cap and a low stone fascia.
    inset = []
    for i, cur in enumerate(rim):
        prev, after = rim[i - 1], rim[(i + 1) % len(rim)]
        left, right = cur - prev, after - cur
        left /= np.linalg.norm(left)
        right /= np.linalg.norm(right)
        normal = np.array((-left[1] - right[1], left[0] + right[0]))
        inset.append(cur + 0.145 * normal / np.dot(normal, (-left[1], left[0])))

    def island_top(x, y):
        return grade_at(x, y) + 0.14

    start = len(mesh.v)
    surface(mesh, grid(inset, 0.65), island_top, stone, stone=True)
    for a, b, c, d in zip(rim, rim[1:] + rim[:1], inset[1:] + inset[:1], inset):
        surface(mesh, [ccw((a, b, c, d))], island_top, curb)
    edging(mesh, [*rim, rim[0]], lambda x, y: grade_at(x, y) - 0.07, island_top, curb)
    mesh.parts.append((ISLAND_GROUP, start, len(mesh.v)))

    for inner, outer in apron_geometry((curve(WEST), curve(EAST))):

        def apron_top(x, y):
            return grade_at(x, y) + 0.10

        surface(mesh, grid([*inner, *outer[::-1]], 0.65), apron_top, stone, stone=True)
        edging(mesh, inner, lambda x, y: grade_at(x, y) - 0.055, apron_top, curb)

    from south_gate_junction import trim_aprons

    trim_aprons(mesh, colors)


def road_outline(edges):
    west, east = edges
    return [*west, *STREET_TIE, *east[::-1]]


def crossing_bands():
    # Bar orientation follows traffic through the gate. The bar ends follow
    # the oblique crossing itself, whose east end lies closer to the arterial.
    for index in range(41):
        x = -24.12 + 0.89 * index
        yield x, -45.05 - 0.417 * x, 0.43, 5.56


def crossing_slices(north, length):
    return pairwise(np.linspace(north, north - length, 24))


def crossing_kerb_probes(x, width, high, low):
    return (
        (edge + inset, north)
        for edge in (x, x + width)
        for north in (low, high)
        for inset in (-0.20, 0.20)
    )


def crossing_band_samples(on_deck):
    """Require paint where the surveyed kerbs and exported asphalt both allow it."""
    outline = road_outline((curve(WEST), curve(EAST)))
    bands = []
    for index, (x, north, width, length) in enumerate(crossing_bands()):
        samples = []
        clipped = 0
        for high, low in crossing_slices(north, length):
            probes = tuple(crossing_kerb_probes(x, width, high, low))
            within_kerbs = all(inside(point, outline) for point in probes)
            supported = all(on_deck(*point) for point in probes)
            assert within_kerbs == supported, (
                'Crossing deck disagrees with kerb at stripe',
                index + 1,
                x,
                (high + low) / 2,
            )
            if within_kerbs:
                samples.append((x + width / 2, (high + low) / 2))
            else:
                clipped += 1
        bands.append((samples, clipped))
    present = [i for i, (samples, _) in enumerate(bands) if samples]
    assert present and present == list(range(present[0], present[-1] + 1)), (
        'Kerb clipping interrupted the crossing interior',
        present,
    )
    return bands


def paint_on_deck(draft, triangles, *, box=(-34, 28, -76, -19)):
    """Cut paint against the deck triangles so it follows their grade at every corner."""
    bins = defaultdict(list)

    def cells(poly):
        low = np.floor(poly.min(0)).astype(int)
        high = np.floor(poly.max(0)).astype(int)
        return (
            (x, y)
            for x in range(low[0], high[0] + 1)
            for y in range(low[1], high[1] + 1)
        )

    decks = []
    for tri in triangles:
        plan = tri[:, :2]
        a, b, c = tri
        normal = np.cross(b - a, c - a)
        if abs(normal[2]) < 1e-9:
            continue
        gradient = -normal[:2] / normal[2]
        index = len(decks)
        decks.append((ccw(plan.tolist()), a, gradient))
        for cell in cells(plan):
            bins[cell].append(index)

    result = Mesh()
    for _, mat, xyz in bounding_faces(draft, box):
        poly = xyz[:, :2]
        for i in sorted({i for cell in cells(poly) for i in bins[cell]}):
            plan, a, gradient = decks[i]
            _, inside = split(poly, plan)
            if inside is not None:
                z = a[2] + (inside - a[:2]) @ gradient + 0.017
                for face in fan(np.column_stack((inside, z))):
                    add(result, face, mat)
    return result


def markings(deck, axis, edges, colors):
    mesh = Mesh()

    def at(x, y):
        z = z_at(deck, x, min(y, SOUTH - 0.0002)) if y <= SOUTH else z_at(axis, x, y)
        if z is None:
            raise ValueError(f'Unbacked south gate marking at {x:.3f}, {y:.3f}')
        return z + 0.017

    for side, edge in enumerate(edges):
        rows = []
        lead = (road_edges(SOUTH + 0.10)[side], SOUTH + 0.10)
        for x, y in (lead, *edge):
            if y < (-36.2 if side == 0 else -46.45):
                break
            a = x + (0.080 if side == 0 else -0.145)
            rows.append(((a, y, at(a, y)), (a + 0.10, y, at(a + 0.10, y))))
        for tri in strips(rows[::-1]):
            add(mesh, tri, colors['roadWhite'])

    # Clip the bars to the new asphalt at the two turn-ins. Inset the start
    # and finish of the entire bar bank from the kerb to keep the joints legible.
    for x, y, width, length in crossing_bands():
        for high, low in crossing_slices(y, length):
            poly = [(x, low), (x + width, low), (x + width, high), (x, high)]
            if all(
                z_at(deck, a, b) is not None
                for a, b in crossing_kerb_probes(x, width, high, low)
            ):
                surface(mesh, [poly], at, colors['roadWhite'])

    # The official gate film shows a short yellow hatched approach in front of
    # the island. Keep it on the north side, with an asphalt gap before the nose.
    hatch = ccw(((-1.13, -23.82), (1.55, -23.82), (0.22, -19.65)))
    for a, b in pairwise([*hatch, hatch[0]]):
        d = (b - a) / np.linalg.norm(b - a)
        n = 0.045 * np.array((-d[1], d[0]))
        surface(mesh, [ccw([a - n, b - n, b + n, a + n])], at, colors['roadYellow'])
    for i in range(6):
        y = -23.65 + 0.62 * i
        bar = ccw(((-2, y - 0.73), (2, y + 0.73), (2, y + 0.82), (-2, y - 0.64)))
        _, inside = split(bar, hatch)
        if inside is not None:
            surface(mesh, [inside], at, colors['roadYellow'])
    return mesh


def apply(base, colors):
    """Rebuild the road fork after the established gate axis, then finish that axis's walks."""
    if any(name in base for name in LAYERS):
        raise ValueError('South Gate fork is already present')
    edges = curve(WEST), curve(EAST)
    outline = road_outline(edges)
    asphalt = colors['asphalt']
    roads = base['roads']
    fill = base[FILL]
    outlines = parts(outline)
    shoulder_masks = [
        tri
        for inner, outer in apron_geometry(edges)
        for tri in parts([*inner, *outer[::-1]])
    ]
    axis_tri = sample(base[ASPHALT], (-12, 9, SOUTH - 0.1, -19.0), {asphalt})
    axis = tree(axis_tri)
    previous = tree(
        sample(roads, FORK_BOX, {asphalt}) + sample(fill, FORK_BOX, {asphalt})
    )
    soil = tree(
        sample(base['terrain'], FORK_BOX, None) + sample(base['green'], FORK_BOX, None)
    )
    left, right = road_edges(SOUTH)

    def road_height(x, y):
        old = z_at(previous, x, y)
        land = z_at(soil, x, y)
        base_z = grade_at(x, y) if old is None else old
        if land is not None:
            base_z = max(base_z, land + 0.027)
        link = min(1.0, (SOUTH - y) / 4.0)
        if link < 1:
            seam = z_at(axis, min(right - 0.006, max(left + 0.006, x)), SOUTH + 0.0001)
            base_z = (1 - link) * seam + link * base_z
        return base_z

    new = Mesh()
    surface(new, grid(outline, 1.08), road_height, asphalt)
    deck_tri = sample(new, FORK_BOX, {asphalt})
    deck = tree(deck_tri)
    paint = paint_on_deck(markings(deck, axis, edges, colors), axis_tri + deck_tri)

    # Drop old surfaces beneath the replacement and the apron returns.
    driving = {colors[name] for name in DRIVING_MATERIALS if name in colors}
    edit(roads, FORK_BOX, outlines + shoulder_masks, driving)
    edit(fill, FORK_BOX, outlines + shoulder_masks, {asphalt})
    edit(fill, FORK_BOX, [rect(FORK_BOX)], {colors['roadWhite']})
    fill.extend(new)
    edit(
        roads,
        FORK_BOX,
        outlines,
        {colors[n] for n in ('path', 'curb', 'white') if n in colors},
    )
    edit(base[WALK], FORK_BOX, outlines, {colors['gatePaving'], colors['curb']})
    finish(base[WALK], colors, ('gatePaving',))
    finish(base[WALKS], colors, ('southGateWalkLightGray',))
    base[PAINT] = paint

    from south_gate_junction import rebuild_junction

    rebuild_junction(base, colors)
