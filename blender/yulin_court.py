"""Street side of Yulin Hall, south of the former Teaching Two.

GXU's college gallery and the 2019 views 09007200121903051310140839B
and 09007200121903051310247519B show two graphite recesses, square tree
wells, a green grid surface, ochre markings and small globe standards.
Parking, planting and sculpture proportions are estimates.
"""

import math
from functools import lru_cache

from campus_parking import parked_car
from court_garden import hedge, seed
from court_surfaces import (
    Deck,
    Frame,
    lit_surface,
    panel,
    skirt,
    stations,
    tree_square,
)
from entrance_paving import Approach
from geometry import Mesh
from materials_gardens import globe_fixture
from second_lane import stone_ball

WORLD = Frame(0, 0, 0)
WEST, EAST = -100.565, -61.171
PLOTS = ((-123.79, 7, 2.752), (-96.612, 11, 2.837), (-53.61, 6, 2.535))
# The street edge turns gently. All offsets are measured in plan.
ASPHALT = ('777979', '767878', '787a7a', '787a79', '787b7a')
PAVING = ('c7c0b4', 'c6c0b5', 'c8c1b3', 'c5bfb4', 'c3bdb2')


def apron(scene, ground, trim, level):
    road = Approach(0, -805, 0, scene.objects['roads'], 9.65, 19)
    verge = scene.objects['paving-campus-verge-m1-m3']
    pad = Mesh()

    @lru_cache(None)
    def edge(u):
        d, z = road.kerb(u)
        return -805 - d, z

    def section(x):
        if x < -89.96:
            return -806.315, level + 0.026
        if x > -73.56:
            return -805.357, level + 0.074
        return -807.229, level + 0.080

    def point(x, n):
        start, h = edge(x)
        end, lip = section(x)
        t = max(0, min(1, (n - start) / (end - start)))
        # Hold the first apron station below the lower step. The green
        # verge under it rises fastest outside the eastern door.
        z = max(
            h + 0.019 + (lip - h - 0.019) * t,
            ground(x, n) + 0.028,
            lit_surface(verge, x, n) + 0.025,
        )
        return x, n, z

    # Preserve the small returns either side of the block with the round
    # window. Share the road and planting stations across all three panels.
    for a, b, back in (
        (-124.187, -89.96, -805.124),
        (-89.96, -73.56, -807.229),
        (-73.56, -38.034, -804.175),
    ):
        xs = stations(a, b, 0.758)
        # The graphite base is set back 1.2 m behind the pink facade.
        # Continue the paving under the overhang up to the window walls.
        north = [-808.11, -807.7, -807.229]
        if back > -807:
            north.extend(stations(-806.754, back, 0.521))
        ys = stations(0, 1, 0.057) + north[1:]

        def at(u, t):
            start = edge(u)[0]
            return point(u, start + t * (-808.11 - start) if t >= 0 else t)

        def finish(i, j, p, q):
            tones = PAVING if j >= len(ys) - len(north) else ASPHALT
            return tones[(41 * i + 13 * j + i * j) % len(tones)]

        panel(pad, trim, xs, ys, at, finish, depth=0.594)
    return pad, Deck(pad), edge


def grid_outline(a, b, edge):
    # Quarter-round curb corners on the road side of each island.
    for c, d in [(a + 0.835, math.pi), (b - 0.835, 1.5 * math.pi)]:
        for i in range(7):
            t = d + math.pi * i / 12
            u = c + 0.835 * math.cos(t)
            yield u, edge(u)[0] + 0.921 + 0.835 * math.sin(t)
    yield b, -811.582
    yield a, -811.582


def pavers(deck, edge, trim):
    surface = Mesh()
    centers = []
    for a, n, w in PLOTS:
        b = a + n * w
        perimeter = list(grid_outline(a, b, edge))
        part = deck.patch.cut(
            perimeter, lambda *_: 'yulinGrassGrid', 0.027, convex=True
        )
        # 8 x 8 moulded planting units over a 1.6 metre repeat.
        for k, f in enumerate(part.f):
            part.face_uvs[k] = [
                ((part.v[i][0] - a) / 1.6, (part.v[i][1] + 821) / 1.6) for i in f
            ]
        surface.extend(part)
        strip = []
        for u, v in zip(perimeter, perimeter[1:] + perimeter[:1]):
            steps = stations(0, 1, 0.4 / math.dist(u, v))
            for t in steps[:-1]:
                x, y = (s + t * (e - s) for s, e in zip(u, v))
                strip.append((x, y, deck.height(x, y) + 0.027))
        skirt(trim, strip, 0.043, '777363')
        centers.append([a + (k + 0.5) * w for k in range(n)])
    blocks = Deck(surface)
    yellow = 'd8ab55'
    for a, n, w in PLOTS:
        x1 = a + n * w

        def row(x, delta):
            return x, edge(x)[0] + delta

        for j in range(n + 1):
            x = a + j * w + (0.088 if j == 0 else -0.088 if j == n else 0)
            delta = 1.013 if j in (0, n) else 0.247
            blocks.stripe(trim, row(x, delta), row(x, 5.755), 0.135, yellow)
        for k in (0.245, 5.78):
            inset = 0.81 if k < 1 else 0.076
            blocks.stripe(trim, row(a + inset, k), row(x1 - inset, k), 0.139, yellow)
        for sign, x in ((1, a), (-1, x1)):
            cx = x + sign * 0.818
            yc = edge(cx)[0] + 1.017
            chain = [
                (
                    cx - sign * 0.735 * math.cos(i * math.pi / 14),
                    yc - 0.766 * math.sin(i * math.pi / 14),
                )
                for i in range(8)
            ]
            for p, q in zip(chain, chain[1:]):
                blocks.stripe(trim, p, q, 0.138, yellow)
    return surface, blocks, centers


def parking(deck, blocks, centers, trim, metal, lights):
    roots, seats, cars = [], [], Mesh()
    # Interleave spare bays and planted bays. Retain a view along each
    # of the two driveways and of the gilded letters in the central bay.
    for i, idx, ht, tag in (
        (0, 1, 10.72, 1),
        (0, 4, 9.19, 0),
        (0, 6, 9.96, 1),
        (1, 0, 9.2, 1),
        (1, 3, 10.3, 0),
        (1, 6, 9.86, 0),
        (1, 9, 10.16, 1),
        (2, 0, 9.46, 1),
        (2, 3, 9.52, 0),
        (2, 5, 9.04, 1),
    ):
        x = centers[i][idx]
        n = -818.96 + (3.95 if i == 2 and idx == 0 else 0.17 * math.sin(x))
        h = max(
            blocks.height(x + dx, n + dy)
            for dx in (-0.854, 0.854)
            for dy in (-0.854, 0.854)
        )
        seat = tree_square(trim, x, n, h + 0.066, 1.726, 0.42)
        roots.append(WORLD.tree(x, n, ht, tag, seat))
    for i, j, paint, angle, hatch in (
        (0, 0, 'ink', 0.015, False),
        (0, 3, 'pearl', 3.184, True),
        (1, 1, 'silver', 0.044, False),
        (1, 4, 'pearl', -0.02, False),
        (1, 8, 'ink', 3.15, True),
        (2, 1, 'silver', 0.038, True),
        (2, 4, 'blue', 3.153, False),
    ):
        x = centers[i][j]
        n = -818.748 + 0.132 * math.sin(j * 3.44 + x)
        parked_car(cars, seats, blocks.height, x, n, angle, paint, hatch=hatch)
    for x in (-115.606, -107.274, -93.74, -74.006, -54.93, -43.541):
        n = -815.354
        globe_fixture(
            metal, lights, x, n, (deck if x == -54.93 else blocks).height(x, n)
        )
    return roots, seats, cars


def bicycles(deck):
    rng = seed(EAST, WEST)
    rows = []
    for a, n, k in (
        (-122.83, -808.052, 17),
        (-95.814, -808.448, 6),
        (-72.36, -807.58, 7),
        (-56.65, -807.20, 19),
    ):
        for j in range(k):
            x = a + 0.899 * j + rng.uniform(-0.031, 0.031)
            y = n + rng.uniform(-0.112, 0.194)
            turn = math.pi * (1.5 if rng.random() < 0.71 else 0.5)
            rows.append(
                deck.parking(
                    WORLD,
                    x,
                    y,
                    turn + rng.uniform(-0.112, 0.151),
                    rng.choice([0, 1, 1, 2, 3, 3, 4]),
                )
            )
    return rows


def west_return(scene, ground, trim, leaves):
    """Continue the concrete court to the grille between the two beds."""
    from rongjiang_courts import apron_height

    link = Mesh()
    road = scene.objects['roads']
    door = -797.52

    def at(u, t):
        n = door - u
        a = -126.349
        z = apron_height(road, ground, a, n)
        b = -125.518
        return a + (b - a) * t, n, z + 0.016 + (2.866 - z - 0.016) * t

    panel(
        link,
        trim,
        stations(-1.459, 1.459, 0.496),
        stations(0, 1, 0.24),
        at,
        lambda i, j, *_: PAVING[(i + j * 3) % len(PAVING)],
    )
    for a, b in ((-806.074, -799.175), (-795.797, -788.61)):
        x = -125.683
        path = []
        for n in stations(a, b, 0.471):
            path.append((x, n, ground(x, n) + 0.155))
        for p, q in zip(path, path[1:]):
            u = (p[1] + q[1]) / 2
            z = (p[2] + q[2]) / 2
            trim.box(x, u, z - 0.128, 1.031, q[1] - p[1], 0.262, '716856')
            for dx in (-0.57, 0.57):
                trim.box(x + dx, u, z - 0.041, 0.129, q[1] - p[1], 0.278, 'bdb9aa')
                trim.box(
                    x + dx, u, z + 0.109, 0.164, q[1] - p[1] - 0.008, 0.036, 'd7d1c1'
                )
        for _, n, z in (path[0], path[-1]):
            trim.box(x, n, z - 0.013, 1.231, 0.13, 0.281, 'c6beaf')
        hedge(leaves, path, 0.928, 0.68, flowers=True)
    return link


def yulin(scene, b, ground):
    from yulin_atrium import atrium
    from yulin_front import portals, statue
    from yulin_grid import install

    install()

    trim, metal, plants, lights, monument = Mesh(), Mesh(), Mesh(), Mesh(), Mesh()
    pad, deck, edge = apron(scene, ground, trim, b['elevation'])
    surface, blocks, centers = pavers(deck, edge, trim)
    roots, seats, cars = parking(deck, blocks, centers, trim, metal, lights)
    trim.extend(west_return(scene, ground, trim, plants))
    portals(b, trim, metal, lights)
    statue(monument, blocks)
    for x in (-103.815, -97.293, -64.632, -57.73):
        for i in range(5):
            y = -811.753 - i * 1.587
            stone_ball(trim, x, y, deck.height(x, y))
    for i in range(4):
        x = -57.71 + 1.084 * i
        stone_ball(trim, x, -818.117, deck.height(x, -818.117))
    yield (
        'yulin-drive',
        '两院入口与门前通道',
        pad,
        'roads',
        {'GXU_Parking': {'cycles': bicycles(deck), 'island': []}},
    )
    yield 'yulin-pavers', '南侧植草砖停车带', surface, 'roads', {}
    yield (
        'yulin-trees',
        '树池、黄砖分隔带与西山墙花池',
        trim,
        'roads',
        {'GXU_CourtTrees': roots},
    )
    yield 'yulin-entry', '南门腰带、立梃、空调与庭灯架', metal, 'buildings', {}
    yield 'yulin-cars', '南侧树间停车位', cars, 'roads', {'GXU_CarSeats': seats}
    yield 'yulin-lights', '五球灯和檐下灯', lights, 'buildings', {}
    yield 'yulin-garden', '法学院角门绿篱', plants, 'vegetation', {}
    yield from atrium(b)
    yield 'yulin-statue', '文学院门前孔子像（轮廓示意）', monument, 'buildings', {}
