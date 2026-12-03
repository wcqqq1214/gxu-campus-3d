"""Bounded public-data refresh for the independent East Campus north gate.

A clean full preparation already consumes data/landmarks.json. This entry only
avoids rebuilding unrelated public layers while iterating on the new gate.
"""

import copy
import gzip
import json
from pathlib import Path

from shapely.geometry import Point, box, mapping

from prepare_geodata import inverse, project
from terrain_elevation import sample_elevation

ROOT = Path(__file__).resolve().parents[1]
GATE_ID = 'east-campus-north-gate'


def write(path, value, *, pretty=False, newline=None):
    if newline is None:
        newline = pretty or (path.exists() and path.read_bytes().endswith(b'\n'))
    path.write_text(
        json.dumps(
            value,
            ensure_ascii=False,
            indent=2 if pretty else None,
            separators=None if pretty else (',', ':'),
        )
        + ('\n' if newline else '')
    )


def prepare_east_campus_north_gate(root=ROOT):
    out = root / 'public/data'
    source = next(
        item
        for item in json.loads((root / 'data/landmarks.json').read_text())
        if item['id'] == GATE_ID
    )
    gate = copy.deepcopy(source)
    x, y = project(*gate['lonLat'])
    gate['center'] = [x, y]
    w, d = gate['gateWidth'], gate['gateDepth']
    if gate['frontBearing'] in (90, 270):
        w, d = d, w
    gate['bounds'] = [x - w / 2, y - d / 2, x + w / 2, y + d / 2]
    snapshot = json.loads(
        gzip.decompress((root / 'data/snapshots/osm-2026-09-09.json.gz').read_bytes())
    )
    road_type, road_id = gate['positionRoad'].split('/')
    road = next(
        e
        for e in snapshot['elements']
        if e['type'] == road_type and e['id'] == int(road_id)
    )
    gate['osmEditedAt'] = road.get('timestamp')
    gate['osmVersion'] = road.get('version')
    gate['sourceRefs'] = ['osm', gate['reference']] + gate['additionalReferences']
    terrain = json.loads((out / 'terrain.json').read_text())
    gate['elevation'] = round(sample_elevation(terrain, x, y), 2)
    gate['zone'] = 'east' if x >= 0 else 'west'

    landmarks = [
        item
        for item in json.loads((out / 'landmarks.json').read_text())
        if item['id'] != GATE_ID
    ]
    landmarks.append(gate)

    geography = json.loads((out / 'geography.geojson').read_text())
    geography['features'] = [
        feature for feature in geography['features'] if feature['id'] != GATE_ID
    ]
    geography['features'].append(
        {
            'type': 'Feature',
            'id': GATE_ID,
            'properties': {
                'kind': 'entrances',
                'name': gate['name'],
                'landmark': GATE_ID,
                'sourceUrl': gate['sourceUrl'],
                'osmEditedAt': gate['osmEditedAt'],
                'osmVersion': gate['osmVersion'],
                'positionBasis': gate['positionBasis'],
            },
            'geometry': mapping(Point(gate['lonLat'])),
        }
    )

    references = set(gate['sourceRefs'])
    catalogue = [
        item
        for name in ('building-sources.json', 'sources.json')
        for item in json.loads((root / 'data' / name).read_text())
    ]
    additions = [item for item in catalogue if item['id'] in references]
    by_id = {item['id']: item for item in additions}
    public_sources = json.loads((out / 'sources.json').read_text())
    existing = {item['id'] for item in public_sources['sources']}
    updated = [by_id.get(item['id'], item) for item in public_sources['sources']]
    missing = [item for item in additions if item['id'] not in existing]
    # Keep the established primary OSM entry first when repairing an interrupted
    # bounded refresh; all genuinely new photographic references are appended.
    osm = next((item for item in missing if item['id'] == 'osm'), None)
    if osm:
        updated.insert(0, osm)
    public_sources['sources'] = updated + [
        item for item in missing if item['id'] != 'osm'
    ]

    trees = json.loads((out / 'vegetation.json').read_text())
    if gate.get('treeClearance') == 'model':
        # Preserve the photographed surrounding canopy. The incremental model
        # builder removes only verified three-dimensional mesh collisions.
        kept = trees
    else:
        reservation = box(*gate['bounds']).buffer(2)
        kept = [
            row
            for row in trees
            if reservation.distance(Point(row[:2])) > 4 * row[2] / 9 + 1
        ]
    removed = [row for row in trees if row not in kept]

    overview = json.loads((out / 'overview.json').read_text())
    overview['landmarks'] = len(landmarks)
    overview['trees'] = len(kept)
    overview['layers']['entrances'] = sum(
        feature['properties'].get('kind') == 'entrances'
        for feature in geography['features']
    )

    write(out / 'landmarks.json', landmarks)
    write(out / 'geography.geojson', geography, newline=True)
    write(out / 'vegetation.json', kept, newline=True)
    write(out / 'sources.json', public_sources, newline=True)
    write(out / 'overview.json', overview, newline=True)
    from low_planting_data import prepare_low_planting

    prepare_low_planting(root)
    report = {
        'id': GATE_ID,
        'center': gate['center'],
        'bounds': gate['bounds'],
        'elevation': gate['elevation'],
        'removedTrees': removed,
        'sourceRefs': gate['sourceRefs'],
        'inverseCheck': inverse(*gate['center']),
    }
    report_path = root / 'work/model-checks/east-campus-north-gate-data.json'
    report_path.parent.mkdir(parents=True, exist_ok=True)
    write(report_path, report, pretty=True)
    return report


if __name__ == '__main__':
    print(json.dumps(prepare_east_campus_north_gate(), ensure_ascii=False, indent=2))
