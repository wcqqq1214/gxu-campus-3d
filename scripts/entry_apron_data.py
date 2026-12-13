"""A sourced short entrance apron without inventing a mapped road connection."""

import copy
import math

from shapely.geometry import box

from site_validation import (
    check_building_and_entry_clearances,
    require_building,
    require_number_ranges,
    require_sources_and_evidence,
)


def derive_entry_apron(config, buildings, source_ids):
    from site_data import world_shape

    keys = {
        'id',
        'type',
        'buildingId',
        'footprintRevision',
        'entranceId',
        'apronDepth',
        'gradingFeather',
        'groundClearance',
        'meshStep',
        'sourceRefs',
        'evidence',
    }
    if set(config) != keys or config['type'] != 'entry-apron':
        raise ValueError('Invalid entry apron fields')
    b = require_building(config, buildings, 'Stale apron building')
    entry = next(
        (
            e
            for e in b.get('form', {}).get('entrances', [])
            if e['id'] == config['entranceId']
        ),
        None,
    )
    if not entry or 'stairFlight' not in entry:
        raise ValueError('Apron requires explicit stairs')
    require_sources_and_evidence(
        config, source_ids, 'Unknown apron source', 'Missing apron evidence'
    )
    require_number_ranges(
        config,
        {
            'apronDepth': (0.5, 3),
            'gradingFeather': (1, 4),
            'groundClearance': (0.04, 0.2),
            'meshStep': (0.25, 1),
        },
        'Invalid apron ',
    )
    p = entry['stairFlight']
    half = p['width'] / 2
    front = p['front']
    end = front + config['apronDepth']
    feather = config['gradingFeather']
    frame = {'origin': entry['center'], 'angle': -math.radians(entry['bearing'])}
    area = world_shape(box(-half, front, half, end), frame)
    grading = world_shape(box(-half - feather, 0, half + feather, end + feather), frame)
    check_building_and_entry_clearances(
        grading,
        buildings,
        building_message='Apron grading crosses a mapped building',
        entry_message='Apron grading overlaps another entrance',
        skip_entry_id=(b['id'], entry['id']),
    )
    return (
        {
            **copy.deepcopy(config),
            **frame,
            'buildingCenter': b['center'],
            'entry': copy.deepcopy(entry),
            'halfWidth': half,
            'startY': front,
            'endY': end,
            'stairBaseHeight': p['baseHeight'],
            'pavingPolygon': list(area.exterior.coords),
            'gradingBounds': list(grading.bounds),
            'gradingPolygon': list(grading.exterior.coords),
            'layer': 'roads',
            'material': 'path',
        },
        area,
        grading,
    )
