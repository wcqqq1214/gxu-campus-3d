"""Finish the Biyun east link against the graded road and retained brick runs.

2016 street views 09007200011605171653013368P (south, west of 2A)
and 09007200011605171652509898P (south, west of 1B) show a narrow grey
threshold at the wall and shaded red paving on the lake side. The 2019
stations 09007200121903051025100999B and 09007200121903051025283909B
show the turn and the continuous brick verge along the track. Widths,
flag sizes and spot levels between mapped edges are model estimates.
"""

import math

import numpy as np

from court_surfaces import Deck, lit_surface, open_tree_wells, skirt, stations
from east_lakeside import WALK, edges, wall
from geometry import Mesh


def _seam(obj, e, n, cross_axis, shift):
    """Read the actual cut of a graded run, including its interior creases."""
    axis = 1 - cross_axis
    coords = {}
    mesh = obj.data
    deck = {
        i
        for f in mesh.polygons
        if mesh.materials[f.material_index].name == 'yucaiSidewalkAggregate'
        for i in f.vertices
    }
    for i in deck:
        x, y, z = mesh.vertices[i].co
        if abs((x - e, y - n)[axis]) < 0.25 and abs((x - e, y - n)[cross_axis]) < 1.7:
            coords[x, y] = max(coords.get((x, y), -math.inf), z)
    points = sorted(
        [(*p, z) for p, z in coords.items()],
        key=lambda p: p[cross_axis],
        reverse=bool(cross_axis),
    )
    if len(points) < 2 or not 2.94 < math.dist(points[0][:2], points[-1][:2]) < 3.10:
        raise ValueError(('Missing Biyun walk seam', e, n))
    points = np.asarray(points)
    u = points[:, cross_axis] - points[0, cross_axis]
    u /= u[-1]
    points[:, axis] += shift
    points[:, 2] += 0.014
    return [
        tuple(np.interp(t, u, a) for a in points.T) for t in (0, 0.25, 0.5, 0.75, 1)
    ]


def _ribbon(bricks, trim, sections, *, horizontal=False, grey=False, right_edge=True):
    """Rows run from the left to the right side, viewed along the walk."""
    # Fair the soil crests into the approach, without lowering a sampled
    # level through the grass or moving either adjoining cut.
    if not grey:
        for row in sections[1:-1]:
            for j, (x, y, z) in enumerate(row):
                h = max(a[2] - 0.105 * math.dist(a[:2], (x, y)) for a in row)
                row[j] = (x, y, max(z, h))
        for rows in (sections, sections[::-1]):
            for previous, row in zip(rows, rows[1:-1]):
                for j, (x, y, z) in enumerate(row):
                    a = previous[j]
                    h = a[2] - 0.105 * math.dist(a[:2], (x, y))
                    row[j] = (x, y, max(h, z))
    for i, (a, b) in enumerate(zip(sections, sections[1:])):
        for j in range(len(a) - 1):
            p, q, r, s = a[j], a[j + 1], b[j + 1], b[j]
            for tri in ((p, q, r), (r, s, p)):
                if grey:
                    tone = ('aaa79e', 'b4afa5', 'aca89f', 'b1ada3')[(i + j * 3) % 4]
                    trim.face(tri, '89857c' if j == 0 else tone)
                else:
                    uv = [
                        (x / 0.8, -y / 0.8) if horizontal else (y / 0.8, x / 0.8)
                        for x, y, _ in tri
                    ]
                    bricks.face(tri, None, uv)
        # By the south junction the Biyun verge falls away up to 1.30 m
        # below the road shelf. Seat the outside face below that bank.
        depth = 1.58 if min(a[0][1], b[0][1]) < -131 and not grey else 1.28
        skirt(trim, (b[0], a[0]), depth, '98958c')
        if right_edge:
            skirt(trim, (a[-1], b[-1]), depth, '99988e')


def _avenue(scene, bricks, trim):
    """Close the gaps between the four surviving Biyun Road sidewalk runs."""
    north = scene.objects['site-mainwalk-1-0']
    south = scene.objects[WALK]
    samples = [
        scene.objects[k]
        for k in (
            'terrain',
            'green',
            'paving-campus-verge-1-0',
            'paving-campus-verge-1-m1',
        )
    ]
    for start, end in (
        ((667.18, 0.24), (670.15, 0.48)),
        ((690.96, 2.20), (699.88, 2.93)),
        ((708.80, 3.66), (726.64, 5.13)),
    ):
        left = _seam(south if start[0] < 668 else north, *start, 1, -0.018)
        right = _seam(north, *end, 1, 0.018)
        rows = [left]
        length = end[0] - start[0]
        for u in stations(0, length, 0.49)[1:-1]:
            row = []
            t = u / length
            for a, b in zip(left, right, strict=True):
                x, y, z = (p + t * (q - p) for p, q in zip(a, b, strict=True))
                h = max(lit_surface(o, x, y) for o in samples)
                row.append((x, y, max(z, h + 0.056)))
            rows.append(row)
        _ribbon(bricks, trim, [*rows, right], horizontal=True)


def _turn(walk, bricks, trim):
    """Mitre the two perpendicular cuts at the north-east corner."""
    foot = _seam(walk, 592.04, -6.21, 0, -0.018)
    side = _seam(walk, 595.79, -5.29, 1, 0.018)
    # Join at a diagonal. The inside corner is a short return from the
    # end of the narrower, nearly horizontal cut.
    rim = [
        (590.61, -4.096, 3.970),
        (591.41, -4.044, 3.941),
        (592.21, -3.992, 3.907),
        (593.01, -3.940, 3.872),
        (593.54, -3.905, 3.829),
    ]
    corner = [
        tuple(p + t * (q - p) for p, q in zip(rim[-1], foot[-1], strict=True))
        for t in (0, 0.25, 0.5, 0.75, 1)
    ]
    _ribbon(bricks, trim, [foot, rim], right_edge=False)
    _ribbon(bricks, trim, [corner, side], horizontal=True)


def walks(scene):
    road = scene.objects['roads']
    walk = scene.objects[WALK]
    turf = scene.objects['green']
    bricks, trim = Mesh(), Mesh()

    def kerb(n, side):
        x = edges(n)[side]
        z = lit_surface(
            road, x + (0.13 if side == 0 else -0.13), n, {'asphalt', 'curb'}
        )
        if not math.isfinite(z):
            raise ValueError(('Lost east link kerb', x, n))
        return x, z

    def west(n):
        x, z = kerb(n, 0)
        row = []
        for t in (0, 0.25, 0.5, 0.75, 1):
            u = x + 0.055 - 3 * (1 - t)
            h = max(z + 0.102 - 0.053 * (1 - t), lit_surface(turf, u, n) + 0.067)
            row.append((u, n, h))
        return row

    # The original red run between the first two seams is still in the
    # mainwalk mesh. Keep both returns at the actual compressed edge.
    a = _seam(walk, 579.42, -54.36, 0, 0.018)
    b = _seam(walk, 579.45, -27.70, 0, -0.018)
    south = [west(n) for n in stations(-152, -54.36, 0.77)[:-1]]
    north = [west(n) for n in stations(-27.70, -16, 0.72)[1:]]
    north += [west(n) for n in stations(-16, -5.01, 0.72)[1:]]
    # The lake-side run passes two established trunks. Leave actual soil
    # openings in the brickwork and line them down to the bank.
    run = Mesh()
    _ribbon(run, trim, [*south, a])
    finish = Deck(run)
    wells = [(580.4, -95.3, 0.61), (579.4, -69.0, 0.61)]
    run.face_uvs.clear()
    cut = open_tree_wells(run, wells)
    for ids in cut.f:
        tri = [cut.v[i] for i in ids]
        bricks.face(tri, None, [(y / 0.8, x / 0.8) for x, y, _ in tri])
    for x, y, r in wells:
        # Follow the actual crossfall, including the slope into the grass.
        for dx, dy in ((1, 0), (0, -1), (-1, 0), (0, 1)):
            outer = []
            for t in stations(-r, r, 0.14):
                u, v = x + r * dx + t * dy, y + r * dy - t * dx
                outer.append((u, v, finish.height(u, v) + 0.006))
            skirt(trim, outer, 1.47, '847e73')
    _ribbon(bricks, trim, [b, *north])
    skirt(trim, south[0], 1.58, '96948c')
    skirt(trim, north[-1][::-1], 0.55, '96948c')

    # Grey, shallow flagstones on the building side. Their rear edge
    # tucks under the wall and flares at the open corner of East 1B.
    rows = []
    for n in stations(-146.57, -32.0, 0.91)[:-1]:
        x, z = kerb(n, 1)
        end = wall(n) + 0.035 + max(0, n + 34.55) * 0.525
        rows.append(
            [
                (x - 0.051 + (end - x + 0.051) * t, n, z + 0.081 + 0.029 * t)
                for t in (0, 0.095, 0.398, 0.7, 1)
            ]
        )
    end = _seam(walk, 588.22, -32, 0, 0.018)
    for row in rows[-4:]:
        weight = (row[0][1] + 36) / 4
        for i, (x, y, z) in enumerate(row):
            row[i] = (x, y, z + weight * (end[i][2] - z))
    rows.append(end)
    _ribbon(bricks, trim, rows, grey=True)
    skirt(trim, rows[0], 0.64, '949289')
    _turn(walk, bricks, trim)
    _avenue(scene, bricks, trim)
    yield 'east-lake-red', '碧云路与东区宿舍 · 湖侧砖铺步道', bricks
    yield 'east-lake-stone', '东1B至东3栋 · 墙脚灰铺与路缘', trim
