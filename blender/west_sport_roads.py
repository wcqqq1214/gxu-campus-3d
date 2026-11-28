"""Road profiles and their shoulders around the west sports grounds, in model metres."""

from bisect import bisect_right
from math import ceil, floor

from shore_geometry import bounds
from west22_ground import split


def _blend(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def _linear(stations, s):
    i = min(len(stations) - 2, max(0, bisect_right(stations, (s, float('inf'))) - 1))
    (a, u), (b, v) = stations[i : i + 2]
    return u + (v - u) * (s - a) / (b - a)


def _street_center(x):
    return _linear(
        ((-464, -236.11), (-447.74, -236.43), (-402.51, -234.91), (-141.2, -229.79)), x
    )


def _street_level(x):
    # Join the long, nearly uniform grades with rounded vertical curves.
    z = 3.48 + 0.031 * (x + 457)
    for at, change, length in [(-416, -0.058, 12), (-318, 0.045, 13), (-288, 0.04, 10)]:
        t = x - at
        if t > -length:
            z += change * (t if t >= length else (t + length) ** 2 / (4 * length))
    return z


class RoadRibbon:
    def __init__(self, along_x, center, profile, stations, half_width, shoulder, fades):
        self.along_x, self.center, self.profile = along_x, center, profile
        self.start, self.end = stations[0], stations[-1]
        self.half_width, self.shoulder, self.fades = half_width, shoulder, fades
        offsets = [-shoulder, -half_width, half_width, shoulder]
        grid = [[self.xy(s, offset) for offset in offsets] for s in stations]
        self.bounds = bounds([p for row in grid for p in row])
        self.contours = []
        self.seams = [(row[0], row[-1]) for row in grid]
        self.seams.extend((p, q) for a, b in zip(grid, grid[1:]) for p, q in zip(a, b))

    def xy(self, s, offset):
        cross = self.center(s) + offset
        return (s, cross) if self.along_x else (cross, s)

    def elevation(self, x, y, old, clearance):
        s, cross = (x, y) if self.along_x else (y, x)
        if not self.start < s < self.end:
            return old
        distance = abs(cross - self.center(s))
        if distance >= self.shoulder:
            return old
        along = min((s - self.start) / self.fades[0], (self.end - s) / self.fades[1])
        across = (self.shoulder - distance) / (self.shoulder - self.half_width)
        weight = _blend(along) * _blend(across)
        target = self.profile(s)
        if not self.along_x:
            distance_to_street = abs(y - _street_center(x))
            # All mouths share the main deck, including its lateral edges.
            t = _blend((distance_to_street - 4.1) / 2)
            target = _street_level(x) + t * (target - _street_level(x))
        return old + weight * (target - clearance - old)

    def height(self, x, y, old):
        return self.elevation(x, y, old, 0.085)


def west_road_grades(court_level):
    def branch(center, levels, width, shoulder, fades):
        return RoadRibbon(
            False,
            lambda y: _linear(center, y),
            lambda y: _linear(levels, y),
            [s for s, _ in levels],
            width,
            shoulder,
            fades,
        )

    # The service lane stays level alongside the volleyball apron. Extend its
    # southern descent over two road bays and meet the street at its new height.
    east = branch(
        ((-453, -377.29), (-234.47, -380.31)),
        [
            (-371, -0.21),
            (-344, 0.86),
            (-317, court_level),
            (-265, court_level),
            (-255, court_level + (_street_level(-380.3) - court_level) * 10 / 26),
            (-245, court_level + (_street_level(-380.3) - court_level) * 20 / 26),
            (-239, _street_level(-380.3)),
            (-238, _street_level(-380.3)),
            (-233, _street_level(-380.3)),
        ],
        2.55,
        5.5,
        (3, 0.6),
    )
    north = branch(
        ((-235, -402.51), (-210, -400.83), (-189, -398.15)),
        [
            (-237, _street_level(-402.5)),
            (-231, _street_level(-402.5)),
            (-221, 5.25),
            (-215, 6.0),
            (-212, 6.02),
            (-206, 6.05),
            (-198, 6.02),
            (-189, 5.90),
            (-185, 5.90),
        ],
        3.0,
        6.8,
        (1, 3),
    )
    east_entry = branch(
        ((-233, -295.07), (-206, -293.95)),
        [
            (-236, _street_level(-295)),
            (-229, _street_level(-295)),
            (-217, 3.0),
            (-206, 3.9),
            (-202, 4.1),
        ],
        2.55,
        5,
        (1, 12),
    )
    footpath = branch(
        ((-264, -301.92), (-246.57, -300.51), (-232.8, -295.0)),
        [
            (-264, -0.22),
            (-248, 1.48),
            (-239, _street_level(-297) - 0.18),
            (-237, _street_level(-296)),
            (-230, _street_level(-295)),
        ],
        1.5,
        4.5,
        (4, 1),
    )
    west_entry = branch(
        ((-236, -447.74), (-209.86, -439.33), (-188, -434.6)),
        [
            (-238, _street_level(-449)),
            (-231, _street_level(-449)),
            (-219, 5.22),
            (-215, 5.69),
            (-212, 5.72),
            (-208, 5.82),
            (-200, 6.20),
            (-188, 6.4),
        ],
        2.7,
        5.4,
        (1, 10),
    )
    cross_street = RoadRibbon(
        True,
        lambda x: -209.87,
        lambda x: 5.72 + 0.008 * (x + 439.33),
        [-446, -442, -439.33, -427, -414, -402, -398, -394],
        4.0,
        6.0,
        (5, 4),
    )
    street = RoadRibbon(
        True,
        _street_center,
        _street_level,
        [
            -459,
            -452,
            -447.74,
            -436,
            -428,
            -416,
            -404,
            -402.51,
            -390,
            -380,
            -357,
            -331,
            -318,
            -305,
            -298,
            -288,
            -278,
            -267,
            -258,
            -249,
        ],
        4.2,
        11,
        (10, 14),
    )
    return [street, east, north, east_entry, footpath, west_entry, cross_street]


def refine_junction_face(points):
    # These mapped service roads contain long, overlapping triangles across
    # the junction mouths. Give both surfaces matching plan-grid stations.
    x0, y0, x1, y1 = bounds(points)
    if x0 > -287 or x1 < -454 or y0 > -188 or y1 < -265:
        return [points]
    pieces = [points]
    for axis, low, high in ((0, x0, x1), (1, y0, y1)):
        for at in range(2 * (floor(low / 2) + 1), ceil(high), 2):
            pieces = [
                part
                for poly in pieces
                for part in split(poly, lambda v: v[axis] - at)
                if len(part) >= 3
            ]
    return pieces


def grade_sport_roads(roads, grades, service_materials):
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon

    from geometry import Mesh
    from lakes_east import _splice
    from refine_roads_west import _source_uv

    removed, patch = set(), Mesh()
    for i, (face, mat) in enumerate(zip(roads.f, roads.m)):
        if mat not in service_materials:
            continue
        points = [roads.v[k] for k in face]
        a, b, c, d = bounds(points)
        if a > -287 or c < -454 or b > -188 or d < -265:
            continue
        uv = _source_uv(roads, i, points, False)
        corners = [(*p, *v) for p, v in zip(points, uv)]
        triangles = tessellate_polygon([[Vector(p) for p in points]])
        removed.add(i)
        for tri in triangles:
            for poly in refine_junction_face([corners[k] for k in tri]):
                patch.face([v[:3] for v in poly], mat, [v[3:] for v in poly])
    _splice(roads, removed, patch)
    for i, (x, y, old) in enumerate(roads.v):
        z = old
        for grade in grades:
            a, b, c, d = grade.bounds
            if a <= x <= c and b <= y <= d:
                z = grade.elevation(x, y, z, 0)
        if z != old:
            roads.v[i] = (x, y, z)
