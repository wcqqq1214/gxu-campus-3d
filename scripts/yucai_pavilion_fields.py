"""Replace the generic service-building estimates for the two mapped shelters."""

import json
from pathlib import Path

SITE = json.loads(
    (Path(__file__).resolve().parents[1] / 'data/yucai-pavilions.json').read_text()
)


def apply_fields(building, properties):
    for record in (building, properties):
        for key in ('form', 'archetype', 'roofBasis'):
            record.pop(key, None)
        record.update(
            name=SITE['buildings'][building['id']]['name'],
            nameSource='方位描述名',
            customModel='yucai-pavilion',
            levels=1,
            height=SITE['height'],
            heightBasis=SITE['heightBasis'],
            facadeBasis=SITE['facadeBasis'],
        )
