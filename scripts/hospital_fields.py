"""Attach the survey to its mapped footprint before spatial dependencies are prepared."""

from building_overrides import footprint_revision, read_json

FEATURE = 'way/759170267'


def apply_hospital_fields(root, building, source_ids):
    record = read_json(root / 'data/campus-hospital.json')
    if building['id'] != FEATURE or record['id'] != FEATURE:
        raise ValueError('Unexpected hospital feature')
    if footprint_revision(building) != record['footprintRevision']:
        raise ValueError('Hospital footprint changed. Recheck survey alignment.')
    metadata = record['metadata']
    missing = set(metadata['sourceRefs']) - source_ids
    if missing:
        raise ValueError(f'Unknown hospital sources: {sorted(missing)}')
    fields = record['fields']
    building.update({k: fields[k] for k in ('height', 'elevation', 'modelBounds')})
    building['form'].update(fields['form'])
    building.update(metadata)
