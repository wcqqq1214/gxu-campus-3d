"""Open ground floor under the tower café and its two approaches.

The 2021 visit (BV1VA41157pR) fixes the position of the arrival at the
spiral stair relative to the ring of windows. Tile courses, the back
wall, planting and the return from the north walk are reconstructions.
"""

import math

from court_garden import planter
from court_surfaces import lit_surface, skirt, stations
from entrance_paving import Approach
from entry_hardware import Span
from geometry import Mesh
from student_center import inset
from student_court import mix
from tower_cafe_wing import TOWER, WELL

PAVING = ('aaa69b', 'b1aca0', 'ada99f', 'aaa89e', 'b7b1a7', 'aaa699')


def rotunda(floor, rim, edge, z):
    """Concentric flag courses terminate at the mitres of the open wing."""
    for i, (p, q) in enumerate(zip(edge, edge[1:] + edge[:1])):
        samples = stations(0, 1, 1.055 / math.dist(p, q))
        for j, (u, v) in enumerate(zip(samples, samples[1:])):
            a, b = mix(p, q, u), mix(p, q, v)
            ra, rb = math.dist(a, TOWER), math.dist(b, TOWER)

            def at(point, r, d):
                return *mix(TOWER, point, d / r), z

            previous = None

            def row(r, s, tint):
                nonlocal previous
                pair = at(a, ra, r), at(b, rb, s)
                if previous:
                    c, d = previous
                    floor.face([c, pair[0], pair[1]], tint)
                    floor.face([c, pair[1], d], tint)
                previous = pair

            # The original brick shaft is 1.892 m in radius. Stop just
            # inside its facets. Preserve all 26 treads of the folded stair.
            for r, tint in [
                (1.838, None),
                (2.13, '534d46'),
                (2.185, 'b6ac90'),
                (3.071, '938c7d'),
                (3.827, 'a09a8e'),
                (4.204, 'bdb7a8'),
                (4.281, '796854'),
                (4.43, '96846c'),
                (4.512, 'd3c5aa'),
                (5.2, 'aba497'),
                (6.1, 'ada89d'),
            ]:
                row(r, r, tint)
            for k in range(1, 10):
                t = k / 9
                row(
                    6.1 + t * (ra - 6.86),
                    6.1 + t * (rb - 6.86),
                    PAVING[(i * 31 + j * 47 + k * 11) % len(PAVING)],
                )
            row(ra - 0.531, rb - 0.531, '948b7e')
            row(ra - 0.087, rb - 0.087, 'b9b3a6')
            row(ra, rb, 'c7c2b6')
        skirt(rim, [(*p, z), (*q, z)], 1.08, '9a978c')


def access(floor, rim, edge, scene, h):
    """A landing from the lake, and four risers at the higher north turn."""
    from student_lakeside import PLAN, local

    walk = scene.objects['site-mainwalk-0-0']

    # Shoulder between the two tree pockets. The outer cross-section
    # closes 14 mm above each independently triangulated red pavement.
    def join(a, b, t):
        return a + (b - a) * t

    def course(points, next_points, tint):
        for a, b, c, d in zip(points, next_points, next_points[1:], points[1:]):
            floor.face([a, b, c], tint)
            floor.face([a, c, d], tint)
        for a, b in [(points[0], next_points[0]), (next_points[-1], points[-1])]:
            if math.dist(a[:2], b[:2]) > 0.001:
                skirt(rim, [a, b], 1.03, '969083')
        return next_points

    back = []
    for i in (16, 17, 18):
        a, b = edge[i], edge[i + 1]
        for t in stations(0.54 if i == 16 else 0, 0.298 if i == 18 else 1, 0.182):
            p = mix(a, b, t)
            if not back or math.dist(back[-1][:2], p) > 0.001:
                back.append((*p, h))
    front = []
    for p in back:
        t = (local(p)[0] - local(back[0])[0]) / (local(back[-1])[0] - local(back[0])[0])
        x, y = PLAN.xy(join(-49.127, -46.882, t), 2.966)
        level = lit_surface(walk, x, y)
        if not math.isfinite(level):
            raise ValueError(('Moved tower landing', x, y))
        front.append((x, y, level + 0.014))
    rows = back
    for k in range(1, 12):
        rows = course(
            rows,
            [mix(a, b, k / 11) for a, b in zip(back, front)],
            PAVING[k % len(PAVING)],
        )

    north = Span(rim, edge[4], edge[5])
    approach = Approach(north.x, north.y, north.angle, walk, 1.27, 2.72)
    xs = stations(-1.414, 1.414, 0.472)
    start = [north.xyz(x, 0, h) for x in xs]
    # Splay the four noses to the oblique kerb. Both outside edges
    # stay clear of the grass slope right down to the red flags.
    toes = [approach.kerb(x) for x in xs]
    for k in range(4):

        def section(i, step):
            dist, top = toes[i]
            d = (dist - 0.233) * (k + 0.9) / 3.9
            return north.xyz(xs[i], d, h + (top + 0.015 - h) * step / 4)

        front = [section(i, k) for i in range(len(xs))]
        course(start, front, 'c4bdb3')
        start = course(front, [section(i, k + 1) for i in range(len(xs))], '817d72')
    front = [north.xyz(x, dist, top + 0.015) for x, (dist, top) in zip(xs, toes)]
    course(start, front, 'bdb6a8')


def backdrop(m, windows, lights, edge, wall, h):
    """Enclose the western end of the main hall behind the open gallery."""
    a, b = edge[-1], edge[0]
    # Face west. Tie the end jambs directly to both curtain wall returns.
    for p, q in ((wall[24], a), (b, wall[1])):
        inside = Span(m, p, q)
        inside.box(0, 0, h + 1.757, inside.width + 0.058, 0.16, 3.581, 'bfb8a9')
    f = Span(m, b, a)
    g = Span(windows, b, a)
    count = 32
    pitch = f.width / count
    for i in range(count):
        u = pitch * (i + 0.5 - count / 2)
        open_bay = 14 <= i < 18
        if i in (0, 1, 7, 8, 22, 23, 30, 31):
            f.box(u, 0, h + 1.766, pitch + 0.01, 0.225, 3.591, 'd2cfc4')
            f.box(u, 0.118, h + 0.192, pitch, 0.069, 0.38, '858584')
            continue
        sill = 0.036 if open_bay else 0.516
        f.box(u, 0, h + sill / 2, pitch, 0.173, sill, '827e76')
        f.box(u, 0, h + 3.39, pitch, 0.178, 0.38, 'a7a397')
        for d in (0, 1):
            f.box(u + pitch * (d - 0.5), 0, h + 1.617, 0.096, 0.136, 3.246, '3d4140')
        f.box(u, 0, h + 2.493, pitch, 0.124, 0.109, '343936')
        for c, d in ((sill, 2.49), (2.49, 3.23)):
            windows.face(
                [
                    g.xyz(u + x, 0, h + y)
                    for x, y in (
                        (-pitch / 2, c),
                        (pitch / 2, c),
                        (pitch / 2, d),
                        (-pitch / 2, d),
                    )
                ],
                '47595d',
            )
        if open_bay:
            f.pull(u + (0.45 if i % 2 == 0 else -0.45), 0.044, h + 1.226, length=0.85)
            f.box(u, 0.012, h + 0.16, pitch - 0.055, 0.044, 0.206, '70716b')
        if i in (4, 11, 15, 17, 20, 26):
            x, y, z = f.xyz(u, 1.09, h + 3.519)
            m.cylinder(x, y, z, 0.214, 0.084, 'aaa498', 16)
            lights.cylinder(x, y, z - 0.048, 0.182, 0.029, 'ffeac2', 16)


def tower_walk(scene, outer, wall, lamps, plants, z):
    floor, details, windows = Mesh(), Mesh(), Mesh()
    radius = inset(outer, 0.399)
    edge = radius[1:25]
    if (
        math.dist(edge[3], (238.1, 65.1)) > 0.2
        or math.dist(edge[-1], (255.9, 30.52)) > 1
    ):
        raise ValueError('Re-register café arcade against the mapped west lobe')
    h = z + 0.023
    rotunda(floor, details, edge, h)
    # Use the full ring for the two approach stations.
    access(floor, details, radius, scene, h)
    backdrop(details, windows, lamps, edge, wall, h)
    for i in range(10):
        t = (i + 0.25) * math.tau / 10
        r = WELL + 0.74
        x, y = TOWER[0] + r * math.cos(t), TOWER[1] + r * math.sin(t)
        details.cylinder(x, y, z + 3.563, 0.207, 0.073, 'a9a391', 16)
        lamps.cylinder(x, y, z + 3.512, 0.185, 0.035, 'ffedc8', 16)
    for x, y, size in (
        (234.8, 46.68, 1.26),
        (235.9, 46.23, 0.82),
        (241.4, 56.32, 1.32),
        (242.67, 55.79, 0.72),
        (254.07, 48.9, 1.25),
        (253.88, 56.49, 1.12),
        (247.92, 68.61, 0.96),
        (231.12, 52.63, 1.07),
    ):
        planter(details, plants, x, y, h, size, lime=size < 1)
    return floor, details, windows
