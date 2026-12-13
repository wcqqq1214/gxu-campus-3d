"""A calibrated threshold or stair toe joined to one mapped at-grade surface."""

import copy
import math

from shapely.geometry import Polygon

from site_validation import (
    check_building_and_entry_clearances,
    require_at_grade_surface,
    require_building,
    require_number_ranges,
    require_search_range,
    require_sources_and_evidence,
)
from surroundings_data import surface_shape, triangulate


def derive_front_connection(config, buildings, surface, source_ids):
    from site_data import local_shape, road_columns, world_shape

    terrace = config.get('type') == 'terraced-stair-connection'
    keys = {
        'id',
        'type',
        'buildingId',
        'footprintRevision',
        'surfaceId',
        'surfaceRevision',
        'roadSearchDistance',
        'meshStep',
        'groundClearance',
        'joinOverlap',
        'roadContactDepth',
        'roadContactSideMargin',
        'sourceRefs',
        'evidence',
    }
    if not terrace:
        keys.add('entranceId')
    optional = set() if terrace else {'pathWidth', 'roadSpan'}
    if (
        not keys <= set(config)
        or set(config) - keys - optional
        or config['type'] not in ('front-connection', 'terraced-stair-connection')
    ):
        raise ValueError('Invalid front connection fields')
    b = require_building(config, buildings, 'Stale front connection building')
    if terrace:
        p = b.get('form', {}).get('terracedStairs')
        if not p:
            raise ValueError(
                'Terraced stair connection requires resolved terraced stairs'
            )
        # A stair toe is an exterior circulation anchor, not a new entrance.
        entry = {'terracedStairs': copy.deepcopy(p)}
        frame = {
            'origin': p['center'],
            'angle': math.atan2(p['tangent'][1], p['tangent'][0]),
        }
    else:
        entry = next(
            (
                e
                for e in b.get('form', {}).get('entrances', [])
                if e['id'] == config['entranceId']
            ),
            None,
        )
        recessed = bool(
            entry
            and all(
                k in entry for k in ('porticoId', 'recess', 'steps', 'platformHeight')
            )
            and ('stepWidth' in entry or 'porticoWidth' in entry)
        )
        attached = entry.get('attachedPortico') if entry else None
        attached = bool(
            attached
            and all(
                k in attached
                for k in (
                    'width',
                    'depth',
                    'steps',
                    'tread',
                    'stepBaseHeight',
                    'platformHeight',
                    'footprint',
                )
            )
        )
        if not entry or not (
            recessed
            or attached
            or any(k in entry for k in ('stairFlight', 'flushEntrance'))
        ):
            raise ValueError(
                'Front connection requires explicit stairs or a flush entrance'
            )
        frame = {'origin': entry['center'], 'angle': -math.radians(entry['bearing'])}
    if 'flushEntrance' in entry:
        width = config.get('pathWidth')
        portal = entry['flushEntrance']
        clear = entry['width'] / portal['bays'] - portal['pierWidth']
        if (
            type(width) not in (int, float)
            or not math.isfinite(width)
            or not portal['doorWidth'] + 0.2 <= width <= clear - 0.1
        ):
            raise ValueError(
                'Flush entrance path width must contain its door and clear its piers'
            )
        p = {
            'width': width,
            'front': 0,
            'baseHeight': entry['flushEntrance']['floorHeight'],
        }
    elif not terrace:
        if 'pathWidth' in config:
            raise ValueError('Stair connection width must match its stairs')
        if 'porticoId' in entry:
            # Shared recessed steps have 0.3 m pitch and 0.32 m solids;
            # their outer face extends 0.01 m beyond the nominal last tread.
            # Match the building generator: absent a narrower explicit width,
            # recessed steps span the resolved portico's full outer edge.
            p = {
                'width': entry.get('stepWidth', entry.get('porticoWidth')),
                'front': entry['recess'] + entry['steps'] * 0.3 + 0.01,
                'baseHeight': entry.get('stepBaseHeight', 0),
            }
        elif attached:
            portico = entry['attachedPortico']
            # add_attached_portico uses tread + .01 m solids centered on
            # nominal treads: the actual outside face is another .005 m out.
            p = {
                'width': portico['width'],
                'front': portico['depth'] + portico['steps'] * portico['tread'] + 0.005,
                'baseHeight': portico['stepBaseHeight'],
            }
        else:
            p = entry['stairFlight']
    require_at_grade_surface(
        config,
        surface,
        ('footway', 'path', 'pedestrian', 'service'),
        'Stale front connection surface',
        'Front connection requires an at-grade pedestrian or service surface',
    )
    require_sources_and_evidence(
        config, source_ids, 'Unknown connection source', 'Missing connection evidence'
    )
    require_number_ranges(
        config,
        {
            'meshStep': (0.5, 2),
            'groundClearance': (0.04, 0.2),
            'joinOverlap': (0.05, 0.3),
            'roadContactDepth': (0.5, 2),
            'roadContactSideMargin': (0.1, 1),
        },
        'Invalid connection ',
    )
    search = require_search_range(config, 80, 'Invalid front road search')
    start = p['front']
    half = p['width'] / 2
    target = local_shape(surface_shape(surface), frame)
    span = config.get('roadSpan', [-half, half])
    # Keep the whole stair toe, while allowing a narrower mapped road edge.
    # This is an explicit estimated forecourt outline, never an inferred road widening.
    if (
        not isinstance(span, list)
        or len(span) != 2
        or any(type(v) not in (int, float) or not math.isfinite(v) for v in span)
        or not -half <= span[0] < 0 < span[1] <= half
        or span[1] - span[0] < min(2, p['width'])
    ):
        raise ValueError('Invalid front connection road span')
    if 'roadSpan' in config and 'flushEntrance' in entry:
        raise ValueError('Road span is only supported for stair connections')
    columns = road_columns(target, *span, start, search, config['meshStep'])
    shape = Polygon([(-half, start), (half, start), *reversed(columns)])
    area = world_shape(shape, frame)
    if (
        not shape.is_valid
        or not 5 < shape.area < 500
        or shape.intersection(target).area > 1e-5
    ):
        raise ValueError('Invalid front connection footprint')
    check_building_and_entry_clearances(
        area,
        buildings,
        building_message='Connection crosses a building',
        entry_message='Connection overlaps an entrance platform',
        terrace_message='Connection overlaps terraced stairs',
        gallery_message='Connection overlaps an attached gallery',
    )
    return (
        {
            **copy.deepcopy(config),
            **frame,
            'buildingCenter': b['center'],
            'entry': copy.deepcopy(entry),
            **(
                {'halfWidth': half}
                if terrace
                or 'flushEntrance' in entry
                or 'porticoId' in entry
                or 'attachedPortico' in entry
                else {}
            ),
            'startY': start,
            'stairBaseHeight': p['baseHeight'],
            'columns': columns,
            'localPolygon': list(shape.exterior.coords),
            'pavingPolygon': list(area.exterior.coords),
            'gradingBounds': list(area.bounds),
            'localMesh': triangulate(shape),
            'layer': 'roads',
            'material': 'path'
            if terrace
            or 'flushEntrance' in entry
            or 'porticoId' in entry
            or 'attachedPortico' in entry
            else 'asphalt',
        },
        area,
        area,
    )
