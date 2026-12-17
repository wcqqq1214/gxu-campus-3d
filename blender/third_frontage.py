"""Visible edges of Teaching Three's two open stairs and north windows."""

import math

from court_surfaces import Frame
from entry_hardware import Span
from geometry import Mesh
from teaching_footprints import (
    THIRD_WEST_LEVELS,
    east_flights,
    roof_layout,
    tread_count,
    west_flights,
)
from teaching_lane import pipe


def nosings(m, a, b, width):
    # The two worn strips follow the tread, not the incline of the stringer.
    dx, dy, dz = (v - u for u, v in zip(a, b, strict=True))
    angle = math.atan2(dy, dx)
    n = tread_count(dz)
    for i in range(n):
        z = a[2] + (i + 1) * dz / n
        t = (i + 0.11) / n
        m.box(
            a[0] + dx * t,
            a[1] + dy * t,
            z + 0.005,
            0.047,
            width - 0.215,
            0.014,
            '827f71',
            angle,
        )
        t = (i + 0.255) / n
        m.box(
            a[0] + dx * t,
            a[1] + dy * t,
            z + 0.004,
            0.023,
            width - 0.215,
            0.012,
            'a6a494',
            angle,
        )


def stairs(m, lights, ring, z, story, levels):
    center, inner, outer, width = east_flights(ring)
    east, north = ring[4]
    south = ring[5][1]
    for f in range(levels):
        floor = z + story * f
        h = floor + story - (0.24 if f == levels - 1 else 0)
        for y in (north - 2.71, south + 2.71):
            m.box(east + 1.07, y, h - 0.043, 0.409, 0.786, 0.093, '85857a')
            lights.box(east + 1.07, y, h - 0.094, 0.338, 0.682, 0.028, 'f9efd9')
        if f == levels - 1:
            break
        # There are six mid-landings. The thin roof over the top one is
        # already part of the building mesh and has no stair or balustrade.
        half = floor + 0.18 + story * 0.5
        if f < 2:
            a, b = center - width / 2, center + width / 2
            nosings(m, (inner, a, floor + 0.18), (outer, a, half), width)
            nosings(m, (outer, b, half), (inner, b, floor + 0.18 + story), width)
        for side in (-1, 1):
            y = center + width * side
            m.box(outer + 0.788, y, half + 0.687, 1.602, 0.179, 0.032, 'c4bba7')
            m.box(
                outer + 0.787,
                y + side * 0.127,
                half - 0.138,
                1.575,
                0.033,
                0.051,
                '9d988b',
            )
            m.box(
                inner - 1.19,
                center + side * ((north - south) / 2 - 0.08),
                floor + story + 0.948,
                2.026,
                0.186,
                0.035,
                'c3bcaa',
            )
        m.box(
            outer + 1.505,
            center,
            half + 0.695,
            0.192,
            width * 2 + 0.31,
            0.038,
            'bfb9a8',
        )
        m.box(
            outer + 1.581,
            center,
            half - 0.138,
            0.038,
            width * 2 + 0.225,
            0.052,
            '948f82',
        )
        m.box(outer + 0.81, center, half - 0.229, 0.336, 0.69, 0.069, '919282')
        lights.box(outer + 0.81, center, half - 0.269, 0.276, 0.588, 0.019, 'f8edd7')
    # The street photograph shows a blue-grey tiled plinth across the
    # otherwise open north bay, continuing to the outside of the stair.
    m.box(east + 1.008, north - 0.082, z + 0.524, 2.015, 0.162, 0.733, 'a4a699')
    m.box(east + 1.008, north - 0.084, z + 0.918, 2.087, 0.197, 0.054, 'cfccbc')
    m.box(inner - 0.182, north - 1.449, z + 0.52, 0.174, 2.425, 0.741, 'aaa99e')
    m.box(inner - 0.182, north - 1.449, z + 0.918, 0.21, 2.421, 0.055, 'd3cdbc')
    for k in range(1, 4):
        m.box(
            east + 1.011,
            north + 0.006,
            z + 0.183 + k * 0.176,
            1.931,
            0.015,
            0.014,
            '82837a',
        )
    # Sill and paired pulls at the lobby behind the switchback.
    for f in range(levels):
        lo = z + f * story + 0.18
        m.box(east - 0.072, center, lo + 0.009, 0.465, 1.862, 0.024, '968e7c')
        for side in (-1, 1):
            m.box(
                east - 0.226,
                center + side * 0.885,
                lo + 1.135,
                0.159,
                0.069,
                2.266,
                '928872',
            )
            m.box(
                east - 0.147,
                center + side * 0.129,
                lo + 1.075,
                0.055,
                0.033,
                0.472,
                'd3cfc0',
            )
    west, south_end = ring[10]
    lower, upper = west_flights(ring, z, story)
    for a, b in (lower, upper):
        nosings(m, a, b, 1.95)
    # Two wall brackets and a small hood over the west door. Keep the
    # outer cheek and all flights open below, as in the gable view.
    y = south_end + 0.77
    m.box(west - 0.384, y, z + story + 2.621, 0.787, 1.722, 0.089, 'beb8ac')
    m.box(west - 0.757, y, z + story + 2.577, 0.046, 1.727, 0.082, '888781')
    for side in (-1, 1):
        v = y + side * 0.689
        m.line(
            (west, v, z + story + 2.27),
            (west - 0.671, v, z + story + 2.591),
            0.027,
            '767975',
            5,
        )
    m.box(west - 0.168, y, z + story + 2.543, 0.235, 0.574, 0.096, '888b83')
    lights.box(west - 0.177, y, z + story + 2.49, 0.161, 0.497, 0.023, 'feedd2')
    m.box(west - 0.098, y, z + story + 0.01, 0.461, 1.13, 0.024, '949287')
    for y, head in [(south_end + 6.14, 5.435), (ring[11][1] - 1.14, 3.125)]:
        m.box(west - 0.14, y, z + head, 0.31, 0.109, 0.069, '747b75')
        m.box(west - 0.37, y, z + head - 0.033, 0.315, 0.433, 0.086, '878a82')
        lights.box(west - 0.396, y, z + head - 0.084, 0.236, 0.343, 0.025, 'f2eed4')


def northern_bays(m, glass, ring, split, z, story, levels):
    # Thin pale sun ledges run past the repeated banks of windows. Caps
    # stop short at the step down to the west wing and the outside corners.
    for start, end, edge, n in (
        (ring[11][0], split, 11, THIRD_WEST_LEVELS),
        (split, ring[0][0], 11, levels),
        (ring[1][0], ring[2][0], 1, levels),
        (ring[3][0], ring[4][0], 3, levels),
    ):
        y = ring[edge][1]
        mid = (start + end) / 2
        w = end - start
        count = round(w / 3.45)
        pitch = w / count
        wall = Span(m, (end, y), (start, y))
        if w > 5:
            pipe(m, start + 0.129, y + 0.307, z - 0.15, z + n * story + 0.11)
        for k in range(n):
            lo = z + k * story
            hi = lo + story
            m.box(mid, y + 0.324, hi - 0.316, w - 0.111, 0.394, 0.107, 'd6cbb7')
            m.box(mid, y + 0.497, hi - 0.371, w - 0.126, 0.048, 0.053, 'a49986')
            m.box(mid, y + 0.503, hi - 0.267, w - 0.108, 0.058, 0.033, 'e0d8c7')
            # Leave the staggered air conditioning ledge free at each end.
            for j in range(count):
                x = w / 2 - (j + 0.5) * pitch
                if k < 3 and (j + k) % 3 == 1:
                    wall.box(
                        x,
                        0.118,
                        lo + 0.749,
                        pitch * 0.84 + 0.129,
                        0.061,
                        0.053,
                        'b0a999',
                    )
                if (j * 11 + k * 7 + edge) % 9 == 1 or (j + k * 2 + edge) % 17 == 3:
                    width = pitch * 0.84 / 4
                    unguarded = edge == 3 and j >= count - 2
                    wall.hinged(
                        glass,
                        x - width * 0.5,
                        -0.121,
                        lo + 2.81,
                        width - 0.072,
                        0.348,
                        0.199 if unguarded else 0.067,
                    )
        # Give the lower sash rails depth at head height.
        for j in range(count):
            x = w / 2 - (j + 0.5) * pitch
            for k in range(2):
                wall.box(
                    x,
                    -0.008,
                    z + k * story + 1.597,
                    pitch * 0.842,
                    0.042,
                    0.033,
                    '868e89',
                )
                for u in (-0.416, 0.416):
                    wall.box(
                        x + pitch * u,
                        -0.031,
                        z + k * story + 1.829,
                        0.035,
                        0.087,
                        2.026,
                        'b4b6ac',
                    )


def gallery(m, lights, ring, z, story, levels):
    east, y = ring[5]
    west = ring[6][0]
    width = east - west
    count = round(width / 3.45)
    pitch = width / count
    for k in range(levels):
        lo = z + k * story
        if k:
            for start, end, d in (
                (west, east - pitch * 3, 0.02),
                (east - pitch * 3, east, 0.92),
            ):
                mid = (start + end) / 2
                m.box(mid, y - d, lo + 0.944, end - start, 0.187, 0.034, 'c2bcaa')
                m.box(
                    mid, y - d - 0.079, lo - 0.064, end - start, 0.041, 0.047, '9e9a8e'
                )
        if k > 2:
            continue
        for j in range(0, count, 2):
            x = east - (j + 0.5) * pitch
            ceiling = lo + story - 0.105
            lights.box(x, y + 0.83, ceiling - 0.071, 0.336, 0.193, 0.024, 'f6efdc')
        for j in range(count):
            if j % 4 in (0, 3):
                x = east - (j + 0.5) * pitch
                for s in (-1, 1):
                    m.box(
                        x + s * 0.589,
                        y + 1.835,
                        lo + 1.296,
                        0.081,
                        0.116,
                        2.416,
                        '8f7c67',
                    )
                m.box(x, y + 1.826, lo + 2.545, 1.254, 0.112, 0.085, '937e6c')


def frontage(b, z):
    ring, theta, split = roof_layout(b)
    frame = Frame(*b['center'], theta)
    levels = int(b['levels'])
    story = b['height'] / levels
    trim, glass, lights = Mesh(), Mesh(), Mesh()
    northern_bays(trim, glass, ring, split, z, story, levels)
    stairs(trim, lights, ring, z, story, levels)
    gallery(trim, lights, ring, z, story, levels)
    for key, label, mesh in (
        ('three-trim', '东梯与西山墙 · 踏步压条、窗檐及门套', trim),
        ('three/glass', '北窗 · 上悬通风扇', glass),
        ('three-lights', '外梯与走道 · 平台灯', lights),
    ):
        yield key, label, frame.place(mesh), 'buildings', {}
