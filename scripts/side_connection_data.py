"""A photo-supported entrance landing connected sideways to a mapped footway."""

import copy
import math

from shapely.geometry import LineString, Polygon

from site_validation import (
    check_building_and_entry_clearances,
    require_at_grade_surface,
    require_building,
    require_number_ranges,
    require_search_range,
    require_sources_and_evidence,
)
from surroundings_data import surface_shape, triangulate


def derive_side_connection(config, buildings, surface, source_ids):
    from site_data import local_shape, world_shape

    required = {
        'id',
        'type',
        'buildingId',
        'footprintRevision',
        'entranceId',
        'surfaceId',
        'surfaceRevision',
        'leadDistance',
        'pathWidth',
        'roadSearchDistance',
        'meshStep',
        'groundClearance',
        'joinOverlap',
        'roadContactDepth',
        'roadContactSideMargin',
        'sourceRefs',
        'evidence',
    }
    if set(config) != required or config['type'] != 'side-connection':
        raise ValueError('Invalid side connection fields')
    b = require_building(config, buildings, 'Stale connection building')
    entry = next(
        (
            e
            for e in b.get('form', {}).get('entrances', [])
            if e['id'] == config['entranceId']
        ),
        None,
    )
    if not entry or 'attachedPortico' not in entry:
        raise ValueError('Connection needs an attached-portico entrance')
    require_at_grade_surface(
        config,
        surface,
        ('footway', 'path', 'pedestrian'),
        'Stale connection footway',
        'Connection target must be an at-grade footway',
    )
    require_sources_and_evidence(
        config, source_ids, 'Unknown connection source', 'Missing connection evidence'
    )
    require_number_ranges(
        config,
        {
            'leadDistance': (0.5, 8),
            'pathWidth': (1.5, 8),
            'meshStep': (0.5, 2),
            'groundClearance': (0.04, 0.2),
            'joinOverlap': (0.05, 0.3),
            'roadContactDepth': (0.5, 2),
            'roadContactSideMargin': (0.1, 1),
        },
        'Invalid connection ',
    )
    search = require_search_range(config, 80, 'Invalid side road search')
    p = entry['attachedPortico']
    frame = {'origin': entry['center'], 'angle': -math.radians(entry['bearing'])}
    start = p['depth'] + p['steps'] * p['tread']
    half = p['width'] / 2
    y0 = start + config['leadDistance'] - config['pathWidth'] / 2
    y1 = y0 + config['pathWidth']
    if y0 <= start:
        raise ValueError('Side connection must leave room in front of the stairs')
    target = local_shape(surface_shape(surface), frame)
    stations = {y0, y1}
    for poly in [target] if target.geom_type == 'Polygon' else target.geoms:
        for ring in [poly.exterior, *poly.interiors]:
            stations.update(y for x, y in ring.coords if y0 < y < y1)
    breaks = sorted(stations)
    ys = []
    for a, c in zip(breaks, breaks[1:]):
        n = max(1, math.ceil((c - a) / config['meshStep']))
        ys.extend(a + (c - a) * i / n for i in range(n))
    ys.append(y1)
    columns = []
    for y in ys:
        hit = target.intersection(LineString([(-half, y), (-search[1], y)]))
        if hit.is_empty or not search[0] <= -hit.bounds[2] <= search[1]:
            raise ValueError('Missing footway across connection width')
        columns.append([hit.bounds[2], y])
    outline = [
        (-half, start),
        (half, start),
        (half, y1),
        *reversed(columns),
        (-half, y0),
    ]
    shape = Polygon(outline)
    area = world_shape(shape, frame)
    if (
        not shape.is_valid
        or not 5 < shape.area < 500
        or shape.intersection(target).area > 1e-5
    ):
        raise ValueError('Invalid connection paving footprint')
    check_building_and_entry_clearances(
        area,
        buildings,
        building_message='Connection crosses a building',
        entry_message='Connection overlaps an entrance platform',
    )
    return (
        {
            **copy.deepcopy(config),
            **frame,
            'buildingCenter': b['center'],
            'entry': copy.deepcopy(entry),
            'startY': start,
            'stairBaseHeight': p['stepBaseHeight'],
            'columns': columns,
            'localPolygon': list(shape.exterior.coords),
            'pavingPolygon': list(area.exterior.coords),
            'gradingBounds': list(area.bounds),
            'localMesh': triangulate(shape),
            'layer': 'roads',
            'material': 'asphalt',
        },
        area,
        area,
    )
