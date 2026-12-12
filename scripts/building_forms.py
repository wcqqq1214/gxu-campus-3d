"""Resolve ordinary building form once, independently of rendering detail.

All coordinates are campus east/north meters. Height is the wall/body height;
roof rise is additional and explicitly estimated unless separately supplied.
No footprint, height or entrance here constitutes a new real-world survey.
"""

import math

import mapbox_earcut as earcut
import numpy as np
from shapely.geometry import MultiPoint, Point, Polygon
from shapely.ops import triangulate


def positive(value, label):
    if isinstance(value, bool):
        raise ValueError(f'{label} must be positive and finite')
    try:
        value = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f'{label} must be positive and finite') from error
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f'{label} must be positive and finite')
    return value


def infer_archetype(b):
    tags = b['tags']
    name = b['name']
    kind = tags.get('building')
    if any(word in name for word in ('餐厅', '食堂')):
        return 'canteen'
    if kind == 'dormitory' or '宿舍' in name:
        return 'dormitory'
    if kind in ('apartments', 'residential') or '公寓' in name:
        return 'residential-block'
    if '教学' in name:
        return 'teaching-block'
    return 'generic'


def fallback_entrances(polygons):
    entrances = []
    for index, poly in enumerate(polygons):
        ring = poly[0]
        a, b = max(zip(ring, ring[1:]), key=lambda edge: math.dist(*edge))
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        sign = (
            1
            if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:])) > 0
            else -1
        )
        nx, ny = dy / length * sign, -dx / length * sign
        entrances.append(
            {
                'id': f'fallback-{index}',
                'polygon': index,
                'center': [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2],
                'bearing': math.degrees(math.atan2(nx, ny)) % 360,
                'width': min(2.2, length * 0.65),
                'primary': index == 0,
                'basis': '最长外边中点的示意入口，位置与朝向待逐栋核对',
                'status': 'estimated',
            }
        )
    return entrances


# On these joined wings the longest wall meets another building. Place the
# estimated door at the midpoint of a clear exterior edge instead.
EXPOSED_ENTRIES = {
    'way/880089950': 2,
    'way/880089951': 0,
    'way/880089954': 0,
    'way/880669502': 1,
    'way/1544361463': 0,
    'way/1544361464': 2,
}


def building_entrances(b):
    if b['id'] in EXPOSED_ENTRIES:
        edge = EXPOSED_ENTRIES[b['id']]
        a, end = b['polygons'][0][0][edge : edge + 2]
        entry = fallback_entrances(b['polygons'])[0]
        entry.update(
            center=[(a[k] + end[k]) / 2 for k in (0, 1)],
            bearing=math.degrees(math.atan2(a[1] - end[1], end[0] - a[0])) % 360,
            basis='避开共墙，入口估设在外露墙段中点。',
        )
        if b['id'] == 'way/1544361464':
            entry['landingHeight'] = 0.5
        return [entry]
    if b['id'] == 'way/759147049':
        # The midpoint falls on the shared wall with the adjoining north wing.
        entries = fallback_entrances(b['polygons'])
        door = entries[0]
        angle = math.radians(door['bearing'])
        x, y = door['center']
        door['center'] = [x + 2.6 * math.cos(angle), y - 2.6 * math.sin(angle)]
        door['basis'] = '南苑餐厅北门沿墙向东移 2.6 米以避开共墙，门位为估算。'
        return entries
    if b['id'] not in ('way/948683814', 'way/957503104'):
        return fallback_entrances(b['polygons'])
    ring = b['polygons'][0][0]
    if b['id'] == 'way/948683814':
        # Four views of the lowered shutter on the south street, 2019-03-05.
        # Its relationship to the neighbouring building and its use are uncertain.
        a, end = ring[3], ring[0]
        t = 2.55 / math.dist(a, end)
        name, width = 'southeast-recess', 2.60
        basis = '2019 年南街连续街景可见东端卷帘。中心、净宽及开帘状态按街景估算。'
    else:
        a, end = ring[3], ring[4]
        t = 0.5
        name, width = 'west-landing', 2.20
        basis = '西侧原平台接棚下球场，按平台估算通行中心与宽度。'
    # Both exterior rings are clockwise: the left normal points outside.
    dx, dy = end[0] - a[0], end[1] - a[1]
    return [
        {
            'id': name,
            'polygon': 0,
            'center': [a[i] + t * (end[i] - a[i]) for i in (0, 1)],
            'bearing': math.degrees(math.atan2(-dy, dx)) % 360,
            'width': width,
            'primary': False,
            'status': 'estimated',
            'basis': basis,
        }
    ]


def roof_geometry(polygons, kind, rise):
    """Rotation-independent, footprint-clipped hip/gable roof surfaces.

    Rectangles use a few planar roof faces. Irregular hip roofs use a bounded
    distance-to-eave surface on a 4 m sample lattice, clipped to the footprint;
    pitch and plateau are schematic, while mapped concavities/courts stay open.
    """
    vertices, triangles = [], []

    def face(points):
        start = len(vertices)
        vertices.extend(points)
        triangles.extend([start, start + 1, start + 2])
        if len(points) == 4:
            triangles.extend([start, start + 2, start + 3])

    for rings in polygons:
        poly = Polygon(rings[0], rings[1:])
        rect = poly.minimum_rotated_rectangle
        is_rectangle = (
            len(rings) == 1
            and len(rings[0]) == 5
            and poly.symmetric_difference(rect).area / poly.area < 0.005
        )
        if is_rectangle:
            points = rings[0][:-1]
            if (
                sum(
                    a[0] * b[1] - b[0] * a[1]
                    for a, b in zip(points, points[1:] + points[:1])
                )
                < 0
            ):
                points = points[::-1]
            # The mapped longest side, rather than the world X axis, sets ridge direction.
            i = max(range(4), key=lambda k: math.dist(points[k], points[(k + 1) % 4]))
            a, b, c, d = [points[(i + k) % 4] for k in range(4)]
            left = [(a[k] + d[k]) / 2 for k in range(2)]
            right = [(b[k] + c[k]) / 2 for k in range(2)]
            inset = (
                min(0.24, math.dist(a, d) / (2 * math.dist(left, right)))
                if kind == 'hipped'
                else 0
            )
            p = [left[k] * (1 - inset) + right[k] * inset for k in range(2)] + [rise]
            q = [right[k] * (1 - inset) + left[k] * inset for k in range(2)] + [rise]
            a, b, c, d = [list(p) + [0] for p in (a, b, c, d)]
            for f in ((a, b, q, p), (b, c, q), (c, d, p, q), (d, a, p)):
                face(list(f))
            continue
        if kind != 'hipped':
            raise ValueError(
                'A non-rectangular gabled roof needs explicit building parts'
            )
        # Uniform samples are transformed into the building's local frame so
        # rotating the building does not change its roof sampling pattern.
        corners = list(rect.exterior.coords)
        a, b = max(zip(corners, corners[1:]), key=lambda e: math.dist(*e))
        angle = math.atan2(b[1] - a[1], b[0] - a[0])
        ca, sa = math.cos(angle), math.sin(angle)
        ox, oy = poly.centroid.coords[0]

        def world(x, y):
            return (ox + x * ca - y * sa, oy + x * sa + y * ca)

        local = [
            ((x - ox) * ca + (y - oy) * sa, -(x - ox) * sa + (y - oy) * ca)
            for x, y in corners[:-1]
        ]
        samples = [tuple(p) for ring in rings for p in ring[:-1]]
        for x in np.arange(min(p[0] for p in local), max(p[0] for p in local), 4):
            for y in np.arange(min(p[1] for p in local), max(p[1] for p in local), 4):
                point = world(x, y)
                if poly.contains(Point(point)):
                    samples.append(point)
        for tri in triangulate(MultiPoint(samples)):
            clipped = tri.intersection(poly)
            pieces = (
                [clipped]
                if clipped.geom_type == 'Polygon'
                else [
                    p for p in getattr(clipped, 'geoms', []) if p.geom_type == 'Polygon'
                ]
            )
            for piece in pieces:
                if piece.area < 1e-8:
                    continue
                loops = [list(piece.exterior.coords)[:-1]] + [
                    list(r.coords)[:-1] for r in piece.interiors
                ]
                xy = [p for loop in loops for p in loop]
                indices = earcut.triangulate_float64(
                    np.asarray(xy), np.cumsum([len(r) for r in loops], dtype=np.uint32)
                )
                for i in range(0, len(indices), 3):
                    pts = [xy[int(k)] for k in indices[i : i + 3]]
                    face(
                        [
                            [x, y, min(rise, poly.boundary.distance(Point(x, y)) * 0.6)]
                            for x, y in pts
                        ]
                    )
    return {'vertices': vertices, 'triangles': triangles}


def resolve_form(b):
    height = positive(b['height'], f'{b["id"]} height')
    levels = positive(b.get('levels', max(1, round(height / 3.3))), f'{b["id"]} levels')
    shape = b['tags'].get('roof:shape', 'flat')
    supported = shape in ('flat', 'hipped', 'gabled')
    roof = {
        'type': shape if supported else 'flat',
        'rise': 0,
        'basis': 'OSM roof:shape；坡度及屋脊高度为示意估算'
        if shape != 'flat' and supported
        else '默认平顶，未获得逐栋屋顶形制资料',
        'status': 'osm-shape-estimated-dimensions'
        if supported and shape != 'flat'
        else 'estimated',
    }
    if not supported:
        roof['unresolvedShape'] = shape
    if roof['type'] != 'flat':
        roof['rise'] = 2.3
        roof['geometry'] = roof_geometry(b['polygons'], roof['type'], roof['rise'])
    return {
        'version': 1,
        'archetype': infer_archetype(b),
        'levels': levels,
        'height': height,
        'parts': [],
        'roof': roof,
        'entrances': building_entrances(b),
    }
