"""Join the hotel drop-off to the through lane between the two brick islands.

The end returns are visible in the March 2019 panoramas
09007200121903051018449869B (176°) and 09007200121903051018582069B
(233°). The plan and levels follow the edges of the existing road mesh.
"""

import numpy as np

from court_surfaces import lit_surface, stations

# End points of the retained brick mesh in the hotel apron frame.
WEST = [
    (-16.841, 9.838, 4.731),
    (-16.731, 10.077, 4.713),
    (-17.703, 11.239, 4.628),
    (-18.206, 11.304, 4.606),
]
EAST = [
    (23.382, 9.569, 5.609),
    (23.265, 9.894, 5.606),
    (24.791, 11.247, 5.586),
    (25.332, 11.289, 5.579),
]


def return_caps(trim):
    # A hand-width stone nose covers the gap at the two angled brick ends.
    for points in (WEST, EAST[::-1]):
        prev = None
        for i, (u, d, z) in enumerate(points):
            a = points[max(0, i - 1)]
            b = points[min(len(points) - 1, i + 1)]
            dx, dy = b[1] - a[1], a[0] - b[0]
            scale = 0.115 / float(np.hypot(dx, dy))
            p = (u, d, z + 0.009)
            q = (u + dx * scale, d + dy * scale, z + 0.009)
            r = (*q[:2], z - 0.118)
            if prev:
                x, y, w = prev
                trim.face([x, y, q, p], 'b6b1a6')
                trim.face([y, w, r, q], '918d84')
            prev = p, q, r


def wings(xs, us, ds, h, frame, road, ground, surface):
    # Follow the chamfers up to the retained pavers. Round off the joins
    # in the street, rather than exposing rectangular strips of old concrete.
    parts = []
    for sign, points in ((-1, WEST), (1, EAST)):
        end = us[0 if sign < 0 else -1]
        cols = [x for x in xs if -17.55 < x < 24 and (x - end) * sign > 0]
        outside = cols[0 if sign < 0 else -1]
        # Keep the asphalt on the street side of the angled stone nose.
        profile = [(ds[0], outside)] + [(v, u - sign * 0.035) for u, v, _ in points]
        profile += [
            (11.66, points[-1][0]),
            (12.7, end + sign * 3.8),
            (13.42, end + sign * 2.34),
            (ds[-1], end + sign * 0.63),
        ]
        depth, x = zip(*profile)
        rows = []
        for j, d in enumerate(ds):
            tip = np.interp(d, depth, x)
            uu = end + (np.asarray(cols) - end) * (tip - end) / (outside - end)
            if not j:
                rows.append([(u, d, surface(u, d)) for u in cols])
                continue
            heights = []
            for u in uu:
                xy = frame.xy(u, d)
                z = lit_surface(road, *xy, {'road', 'asphalt'})
                # The last strip lies under the curb cap, beyond the extant
                # road. Continue the adjacent grade under the stone.
                if not np.isfinite(z):
                    z = lit_surface(
                        road, *frame.xy(u - sign * 0.74, d), {'road', 'asphalt'}
                    )
                    if not np.isfinite(z):
                        raise ValueError(('Missing Huicui return', u, d))
                heights.append(max(z + 0.016, ground(*xy) + 0.041))
            rows.append([(float(u), d, z) for u, z in zip(uu, heights)])
        parts.append(rows)
    return [
        a + [(u, d, float(z)) for u, z in zip(us, row)] + b
        for a, d, row, b in zip(parts[0], ds, h, parts[1])
    ]


def pave(paved, rows):
    for prev, row in zip(rows, rows[1:]):
        for a, b, c, d in zip(prev, prev[1:], row, row[1:]):
            paved.face([a, b, d], None)
            paved.face([a, d, c], None)


def shoulders(paved, rows, xs, frame, road, surface):
    # The old concrete also runs behind the two noses. Follow each surveyed
    # road edge and stop at the masonry. The east kerb
    # changes direction where it meets the tree wells by the bicycle bays.
    edge = rows[0][0][1]
    for west, end, count in ((True, 0, 3), (False, -1, 2)):
        start = rows[0][end][0]
        columns = [x for x in xs if (x < start if west else x > start)]
        strip = [[rows[j][end]] for j in range(count)]
        a, b = rows[count - 1][end], rows[count][end]
        limit = (WEST if west else EAST)[0][1]
        t = (limit - a[1]) / (b[1] - a[1])
        strip.append([tuple(p + t * (q - p) for p, q in zip(a, b))])
        for u in columns:
            if west:
                lip = 9.7936 + 0.002266 * (u + 18.0216)
                stop = lip + 0.051
            else:
                lip = 9.5291 - 0.00859 * (u - 22.964)
                stop = lip + (0.051 if u < 29 else 0.02)
            strip[0].append((u, edge, surface(u, edge)))
            for j in range(1, count + 1):
                d = edge + (stop - edge) * j / count
                if not west and j == count and 28.89 < u < 29.11:
                    u, d = 28.896, 9.655
                    lip = 9.478
                xy = frame.xy(u, min(d, lip - 0.027))
                h = lit_surface(road, *xy, {'road'})
                if not np.isfinite(h):
                    raise ValueError(('Missing hotel shoulder', u, d))
                strip[j].append((u, d, h + 0.015))
        if west:
            for row in strip:
                row.append(row.pop(0))
        pave(paved, strip)


def feather_join(rows, frame, road):
    # Ease the lip into the existing road over the final half metre.
    # At the narrow, angled returns the triangles get progressively
    # smaller. Bring those vertices back to grade so the corners stay
    # seated after the two meshes have been compressed independently.
    stop = rows[-1][0][1]
    for row in rows:
        west, east = row[0][0], row[-1][0]
        for i, (u, d, z) in enumerate(row):
            if d < 11.52:
                continue
            edge = min(stop - d, u - west, east - u)
            w = min(1.0, max(0.0, 1.0 - edge / 0.54))
            w *= min(1.0, (d - 11.52) / 0.66)
            if not w:
                continue
            level = lit_surface(road, *frame.xy(u, d), {'road', 'asphalt'})
            if not np.isfinite(level):
                raise ValueError(('Missing street below hotel join', u, d))
            tip = min(1.0, max(0.0, (u - 17.6) / 1.05, (-12.4 - u) / 0.85))
            target = level - 0.00285 + 0.00385 * tip
            row[i] = (u, d, z + (target - z) * w * w * (3 - 2 * w))


def north_drive(paved, frame, road, ground, xs, edge, surface):
    # Start on the existing apron row, beyond the yellow hatch. The two end
    # columns lie in the open driveway mouths on either side of the old strip.
    us = [x for x in xs if -13.0 <= x <= 18.4]
    ds = stations(edge, 13.9, 0.30)
    low = np.empty((len(ds), len(us)))
    for j, d in enumerate(ds):
        for i, u in enumerate(us):
            if j == 0:
                low[j, i] = surface(u, d)
                continue
            x, n = frame.xy(u, d)
            level = lit_surface(road, x, n, {'road', 'asphalt'})
            if (j == len(ds) - 1 or i in (0, len(us) - 1)) and not np.isfinite(level):
                raise ValueError(('Missing Huicui road edge', x, n))
            low[j, i] = max(level + 0.013, ground(x, n) + 0.041)

    # The east end crosses a ridge in the terrain. Carry its rise into
    # the adjoining panels at a 12% grade before smoothing, keeping all
    # four edges fixed. Stop 1.34 m short of the street centre line.
    h = np.linspace(low[0], low[-1], len(ds))
    u_grid, d_grid = np.meshgrid(us, ds)
    envelope = low.copy()
    for j, i in zip(*np.nonzero(low > h)):
        reach = np.hypot(u_grid - us[i], d_grid - ds[j])
        envelope = np.maximum(envelope, low[j, i] - 0.12 * reach)
    h[:, [0, -1]] = low[:, [0, -1]]
    weight = ((ds[1] - ds[0]) / (us[1] - us[0])) ** 2
    for _ in range(96):
        mid = h[2:, 1:-1] + h[:-2, 1:-1] + weight * (h[1:-1, 2:] + h[1:-1, :-2])
        h[1:-1, 1:-1] = np.maximum(envelope[1:-1, 1:-1], mid / (2 + 2 * weight))

    rows = wings(xs, us, ds, h, frame, road, ground, surface)
    feather_join(rows, frame, road)
    pave(paved, rows)
    shoulders(paved, rows, xs, frame, road, surface)
