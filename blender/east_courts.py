"""Walks and parked two-wheelers at Dongyuan and the international residence.

West doors, north panorama, roadside drain and parking marks: local evidence
diningDongDoors, diningDongNorth, diningDongApproach, diningDongCourt.
Interpolate between the existing model kerbs and the as-modelled risers.
"""

import math
import random
from functools import lru_cache

from mathutils.bvhtree import BVHTree

from entrance_paving import Approach

COURT = ('b7afa1', 'bcb5a9', 'b9b2a5', 'b6afa3')
KERB = ('959188', 'a4a095', 'a09c94', '96958d')


def facade(building, edge, road, lo, hi):
    a, b = building['polygons'][0][0][edge : edge + 2]
    dx, dy = a[0] - b[0], a[1] - b[1]
    return Approach(
        (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.atan2(dy, dx), road, lo, hi
    )


def apron(road, residence):
    arch = residence['architecture']
    landing = Approach(*arch['origin'], arch['angle'], road, 29.85, 31.55)

    def point(u, t):
        d, z = landing.kerb(u)
        return *landing.xy(u, 29.815 + (d - 29.815) * t), 0.971 + t * (
            z + 0.009 - 0.971
        )

    for i in range(23):
        a, b = (7 + 18.96 * (k / 23 - 0.5) for k in (i, i + 1))
        for j in range(3):
            landing.tile(
                a,
                b,
                j / 3,
                (j + 1) / 3,
                point,
                (KERB if j == 2 else COURT)[i % 4],
                [0] if not i else [2] if i == 22 else [],
            )
    return landing.m


def parking_surface(court):
    # Fix the diagonal once. Otherwise an exporter can choose the other
    # diagonal on warped quads, lifting part of the pavement through a wheel.
    mesh = court.m
    faces, colors = [], []
    for f, color in zip(mesh.f, mesh.m, strict=True):
        for i in range(1, len(f) - 1):
            faces.append((f[0], f[i], f[i + 1]))
            colors.append(color)
    mesh.f, mesh.m = faces, colors
    surface = BVHTree.FromPolygons(mesh.v, mesh.f, all_triangles=True)

    def point(u, d):
        x, y = court.xy(u, d)
        p, _, _, _ = surface.ray_cast((x, y, 10), (0, 0, -1))
        if p is None:
            raise ValueError(('Off parking surface', x, y))
        return x, y, p.z

    return point


def park(court, spots, seed):
    # Heading in east/north. Match both tyre seats against the sloping slab.
    rng = random.Random(seed)
    point = parking_surface(court)
    out = []
    for i, (u, d) in enumerate(spots):
        t = rng.uniform(-0.145, 0.145) + (math.pi if rng.random() < 0.33 else 0)
        u += rng.uniform(-0.08, 0.08)
        d += rng.uniform(-0.045, 0.045)
        a, b = math.sin(t) * 0.51, math.cos(t) * 0.51
        high, low = point(u + a, d + b), point(u - a, d - b)
        z = (high[2] + low[2]) * 0.5 + 0.002
        grade = (high[2] - low[2]) / 1.02
        heading = math.atan2(court.s, court.c) - math.pi * 0.5 + t
        kind = (3, 1, 4, 3, 0, 4, 3, 3, 2, 4, 1)[(i + seed) % 11]
        out.append([round(q, 5) for q in (*court.xy(u, d), z, heading, grade, kind)])
    return {'cycles': out, 'island': []}


def stripe(court, point, a, b, d, e):
    def paint(u, t):
        x, y, z = point(u, t)
        return x, y, z + 0.009

    court.tile(a, b, d, e, paint, 'e1ddce')


def dong_north(road, building, ground):
    # The lane at the NW corner is 35 cm above the adjacent grass.
    court = facade(building, 3, road, 0, 0)
    edge = facade(building, 2, road, 1.4, 5.4)
    length = math.dist(*building['polygons'][0][0][2:4])
    width = math.dist(*building['polygons'][0][0][3:5])
    start = -width * 0.5 + 0.15
    end = width * 0.5 + 2.15

    @lru_cache(maxsize=1024)
    def point(u, d):
        limit, z = edge.kerb(-length * 0.5 - d)
        t = max(0, (u - 12.0) / (end - 12.0))
        x, y = court.xy(u + t * (limit - 2.15), d)
        h = (ground(x, y) + 0.051) * (1 - t) + (z + 0.009) * t
        return x, y, h

    us = [start + (end - start) * i / 21 for i in range(22)]
    ds = [0.13, 1.16, 1.88, 2.12, 3.17, 4.19, 5.48, 6.76, 8.01, 8.19]
    for i, (a, b) in enumerate(zip(us, us[1:])):
        for j, (d, e) in enumerate(zip(ds, ds[1:])):
            sides = ([0] if not i else []) + ([3] if not j else [1] if j == 8 else [])
            court.tile(
                a,
                b,
                d,
                e,
                point,
                (KERB if j in (2, 8) else COURT)[(i + j * 3) % 4],
                sides,
            )
    # Leave the two entrances and the turning area nearest the lane free.
    surface = parking_surface(court)
    spots = []
    for a, b in [(-13.14, -9.15), (-3.66, 1.83), (8.32, 12.21)]:
        count = round((b - a) / 0.97)
        stripe(court, surface, a, b, 4.08, 4.155)
        for j in range(count + 1):
            x = a + j * (b - a) / count
            stripe(court, surface, x - 0.03, x + 0.03, 2.16, 4.08)
            if j < count:
                spots.append((x + 0.5 * (b - a) / count, 3.08))
    return court.m, park(court, spots, 97)


def dong_west(road, building):
    from dongyuan import STEP_DEPTH

    court = facade(building, 2, road, 1.91, 2.5)

    @lru_cache(maxsize=4096)
    def point(u, d):
        x, y = court.xy(u, d)
        ok, z, _, face = road.ray_cast((x, y, 8), (0, 0, -1))
        if (
            not ok
            or road.data.materials[road.data.polygons[face].material_index].name
            != 'road'
        ):
            raise ValueError(('Dongyuan lane edge', u, d, x, y))
        return x, y, z.z + 0.016

    # Cap the 5 cm opening at the landing. Resolve the change of level
    # between the ascending service lane and the horizontal stone nosings.
    def drain(u, d):
        x, y = court.xy(u, d)
        h = point(u, 2.23)[2]
        return x, y, h + 0.004

    for i in range(51):
        a, b = (29.18 * (k / 51 - 0.5) for k in (i, i + 1))
        start = STEP_DEPTH - 0.003
        court.tile(a, b - 0.021, start, 2.49, drain, KERB[i % 4], [3, 1])
        court.tile(b - 0.021, b, start, 2.49, drain, '4b4b46', [3, 1])
    # The 5 m-wide lane retains a through strip, three clear door axes
    # and the side lane opposite. Extend the west paving only at the bays.
    spots = []
    for a, b in [(-13.86, -9.60), (-4.39, -2.30), (2.34, 4.36), (10.06, 14.23)]:
        count = round((b - a) / 1.02)
        for i in range(2 * count):
            l, r = (a + j * (b - a) / (2 * count) for j in (i, i + 1))
            for j in range(4):
                d = 2.49 + j * 0.5
                court.tile(l, r, d, d + 0.5, point, COURT[(j + i) % 4])
            if i % 2 == 0:
                spots.append((r, 3.45))
                stripe(court, point, l, l + 0.062, 2.59, 4.36)
            if i == 2 * count - 1:
                stripe(court, point, r - 0.062, r, 2.59, 4.36)
            stripe(court, point, l, r, 4.36, 4.43)
    return court.m, park(court, spots, 23)


def east_courts(scene, buildings, ground):
    byid = {b['id']: b for b in buildings}
    road = scene.objects['roads']
    yield (
        'residence',
        '留学生公寓 · 南阶石带',
        apron(road, byid['way/1076517227']),
        None,
    )
    hall = byid['way/759191485']
    yield 'dong-north', '东苑餐厅 · 北门前坪', *dong_north(road, hall, ground)
    yield 'dong-west', '东苑餐厅 · 西门排水板与泊位', *dong_west(road, hall)
