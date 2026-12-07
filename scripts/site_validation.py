"""Shared validation and clearance helpers for site/connection derivation."""

import hashlib
import json
import math

from shapely.geometry import Polygon

from building_overrides import footprint_revision


def json_revision(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
    ).hexdigest()


def require_building(config, buildings, message):
    b = next((b for b in buildings if b['id'] == config['buildingId']), None)
    if not b or footprint_revision(b) != config['footprintRevision']:
        raise ValueError(message)
    return b


def require_sources_and_evidence(config, source_ids, source_message, evidence_message):
    if not config['sourceRefs'] or not set(config['sourceRefs']) <= source_ids:
        raise ValueError(source_message)
    if (
        not isinstance(config['evidence'], dict)
        or not config['evidence']
        or not all(
            isinstance(v, str) and v.strip() for v in config['evidence'].values()
        )
    ):
        raise ValueError(evidence_message)


def require_number_ranges(config, ranges, prefix):
    for key, (lo, hi) in ranges.items():
        value = config[key]
        if (
            type(value) not in (int, float)
            or not math.isfinite(value)
            or not lo <= value <= hi
        ):
            raise ValueError(prefix + key)


def require_search_range(config, max_hi, message):
    search = config['roadSearchDistance']
    if (
        not isinstance(search, list)
        or len(search) != 2
        or any(type(v) not in (int, float) or not math.isfinite(v) for v in search)
        or not 0 < search[0] < search[1] <= max_hi
    ):
        raise ValueError(message)
    return search


def require_at_grade_surface(config, surface, highways, stale_message, kind_message):
    if (
        surface is None
        or surface['id'] != config['surfaceId']
        or json_revision(surface) != config['surfaceRevision']
    ):
        raise ValueError(stale_message)
    tags = surface['tags']
    if (
        surface['kind'] != 'roads'
        or tags.get('highway') not in highways
        or tags.get('bridge')
        or tags.get('tunnel')
        or str(tags.get('layer', '0')) != '0'
    ):
        raise ValueError(kind_message)


def check_building_and_entry_clearances(
    shape,
    buildings,
    *,
    building_message,
    entry_message,
    paving_area=None,
    paving_building_message=None,
    skip_building_id=None,
    skip_entry_id=None,
    terrace_message=None,
    gallery_message=None,
):
    for other in buildings:
        for poly in other['polygons']:
            target = Polygon(poly[0], poly[1:])
            if (
                paving_area is not None
                and paving_area.intersection(target).area > 1e-5
            ):
                raise ValueError(paving_building_message)
            if (
                skip_building_id is None or other['id'] != skip_building_id
            ) and shape.intersection(target).area > 1e-5:
                raise ValueError(building_message)
        if terrace_message is not None:
            stairs = other.get('form', {}).get('terracedStairs')
            if (
                stairs
                and shape.intersection(Polygon(stairs['footprint'])).area > 1e-5
            ):
                raise ValueError(terrace_message)
        if gallery_message is not None:
            for facade in other.get('form', {}).get('facades', []):
                if (
                    'attachedGallery' in facade
                    and shape.intersection(
                        Polygon(facade['attachedGallery']['footprint'])
                    ).area
                    > 1e-5
                ):
                    raise ValueError(gallery_message)
        for e in other.get('form', {}).get('entrances', []):
            if (
                skip_entry_id is not None
                and other['id'] == skip_entry_id[0]
                and e['id'] == skip_entry_id[1]
            ):
                continue
            for kind in ('attachedPortico', 'stairFlight'):
                if (
                    kind in e
                    and shape.intersection(Polygon(e[kind]['footprint'])).area > 1e-5
                ):
                    raise ValueError(entry_message)
