"""Retain submerged DEM triangles and lower the two old shoreline ridges."""

import json
from pathlib import Path

from liangfeng_channel import CUT

CROSSING_WALKS = json.loads(Path(__file__).with_name('crossing_walks.json').read_text())

BED = 'terrain-liangfeng-bed'
NAV = 'navigation-liangfeng-deck'
# These local ground objects accompany the site-/shore- meshes whenever
# draped roads or terrain are rebuilt. Match their exact names only.
AUXILIARY_LAYERS = {
    BED: 'terrain',
    NAV: 'navigation',
    'navigation-biyun-deck': 'navigation',
    **dict.fromkeys(CROSSING_WALKS, 'navigation'),
}


def hide_native_navigation(obj):
    if obj.get('layer') == 'navigation' or obj.name == NAV:
        obj.hide_render = True
        obj.hide_set(True)


def half(poly, distance):
    result = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = distance(a), distance(b)
        if da >= 0:
            result.append(a)
        if da * db < 0:
            t = da / (da - db)
            result.append(tuple(p + t * (q - p) for p, q in zip(a, b)))
    return result


def slab(poly, axis, low, high):
    return half(half(poly, lambda p: p[axis] - low), lambda p: high - p[axis])


def lakebed_faces(triangles, edges):
    x0, y0, x1, y1 = CUT
    south, north = (pair[0][2] for pair in edges)
    # Overlap the independently quantized global terrain by 3 cm. Sink only
    # the outside edge of the collar, so it disappears under the retained DEM.
    lip = 0.03
    for tri in triangles:
        if (
            max(p[0] for p in tri) < x0
            or min(p[0] for p in tri) > x1
            or max(p[1] for p in tri) < y0
            or min(p[1] for p in tri) > y1
        ):
            continue
        interior = slab(slab(tri, 0, x0, x1), 1, y0, y1)
        if len(interior) < 3:
            continue

        def boundary(p):
            return (
                min(abs(p[0] - x0), abs(p[0] - x1), abs(p[1] - y0), abs(p[1] - y1))
                < 1e-7
            )

        def bed(p):
            x, y, z = p
            if boundary(p):
                return p
            t = max(0, min(1, (y + 815) / 7))
            return (x, y, min(z, south + (north - south) * t - 0.24))

        # The existing bank vertices may be many metres apart along the
        # ridge. Break the two end triangles just behind each wing wall.
        for low, high in ((x0, x0 + 0.08), (x0 + 0.08, x1 - 0.08), (x1 - 0.08, x1)):
            poly = slab(interior, 0, low, high)
            if len(poly) < 3:
                continue
            pts = [bed(p) for p in poly]
            yield pts
        # A narrow buried collar covers separate position quantization.
        for a, b in zip(interior, interior[1:] + interior[:1]):
            for axis, edge, sign in ((0, x0, -1), (0, x1, 1), (1, y0, -1), (1, y1, 1)):
                if abs(a[axis] - edge) > 1e-7 or abs(b[axis] - edge) > 1e-7:
                    continue

                def outer(p):
                    q = list(p)
                    q[axis] += sign * lip
                    q[2] -= lip
                    return tuple(q)

                yield [b, a, outer(a), outer(b)]


def navigation_faces(stations, axis, deck, ground):
    """Drive across the actual deck grade, easing back into terrain on every edge."""
    first, last = stations[0], stations[-1]
    rows = []
    for x in [first - 4, *stations, last + 4]:
        row = []
        for offset in (-6, -4, 0, 4, 6):
            y = axis(x) + offset
            if abs(offset) == 6 or x < first or x > last:
                # The sheet terminates below terrain. The BVH's higher hit
                # takes over continuously even across different Draco grids.
                z = ground(x, y) - 0.10
                if CUT[0] < x < CUT[2] and abs(offset) == 6:
                    z = min(z, 2.4)
            else:
                z = deck(x, y)
            row.append((x, y, z))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(len(a) - 1):
            yield [a[i], b[i], b[i + 1], a[i + 1]]
