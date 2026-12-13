"""Ground-floor galleries need a clear floor and a sourced exterior apron."""

import copy
import math

from shapely.geometry import box

from site_validation import (
    check_building_and_entry_clearances,
    require_building,
    require_number_ranges,
    require_sources_and_evidence,
)


def derive_gallery_apron(config, buildings, source_ids):
    from site_data import world_shape

    keys = {
        'id',
        'type',
        'buildingId',
        'footprintRevision',
        'facade',
        'apronDepth',
        'gradingFeather',
        'groundClearance',
        'meshStep',
        'sourceRefs',
        'evidence',
    }
    if set(config) != keys or config['type'] != 'gallery-apron':
        raise ValueError('Invalid gallery apron fields')
    b = require_building(config, buildings, 'Stale gallery building')
    anchor = config['facade']
    if not isinstance(anchor, dict) or set(anchor) != {
        'polygon',
        'ring',
        'edge',
        'part',
    }:
        raise ValueError('Gallery apron needs a complete facade anchor')
    if (
        any(
            type(anchor[k]) is not int or anchor[k] < 0
            for k in ('polygon', 'ring', 'edge')
        )
        or not isinstance(anchor['part'], str)
        or not anchor['part']
    ):
        raise ValueError('Invalid gallery facade anchor')
    facades = [
        f
        for f in b.get('form', {}).get('facades', [])
        if all(f.get(k) == v for k, v in anchor.items())
    ]
    if len(facades) != 1:
        raise ValueError('Missing gallery facade')
    f = facades[0]
    corridor = f['rule'].get('openCorridor', {})
    if corridor.get('firstLevel') != 0 or 'piers' not in corridor:
        raise ValueError('Gallery apron requires an open ground floor with piers')
    require_sources_and_evidence(
        config,
        source_ids,
        'Unknown gallery apron source',
        'Missing gallery apron evidence',
    )
    require_number_ranges(
        config,
        {
            'apronDepth': (0.5, 2),
            'gradingFeather': (1, 4),
            'groundClearance': (0.04, 0.2),
            'meshStep': (0.25, 1),
        },
        'Invalid gallery apron ',
    )
    half = math.dist(f['start'], f['end']) / 2 - corridor['endInset']
    end = config['apronDepth']
    feather = config['gradingFeather']
    depth = corridor['depth']
    frame = {
        'origin': [(a + b) / 2 for a, b in zip(f['start'], f['end'])],
        'angle': -math.atan2(*f['normal']),
    }
    area = world_shape(box(-half, 0, half, end), frame)
    grading = world_shape(
        box(-half - feather, -depth, half + feather, end + feather), frame
    )
    check_building_and_entry_clearances(
        grading,
        buildings,
        building_message='Gallery grading crosses another building',
        entry_message='Gallery grading overlaps an entrance',
        paving_area=area,
        paving_building_message='Gallery apron crosses a building',
        skip_building_id=b['id'],
    )
    return (
        {
            **copy.deepcopy(config),
            **frame,
            'buildingCenter': b['center'],
            'resolvedFacade': copy.deepcopy(f),
            'halfWidth': half,
            'startY': 0,
            'endY': end,
            'gradingStartY': -depth,
            'stairBaseHeight': 0,
            'pavingPolygon': list(area.exterior.coords),
            'gradingBounds': list(grading.bounds),
            'gradingPolygon': list(grading.exterior.coords),
            'layer': 'roads',
            'material': 'path',
        },
        area,
        grading,
    )
