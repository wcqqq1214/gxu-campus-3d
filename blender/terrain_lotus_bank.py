"""Return the southeast edge of Lotus Lake to its water datum after road grading."""

import json
from pathlib import Path

from terrain_west_central_sites import DATA, LakeBed


def seat_lotus_bank(terrain):
    lake_id = 'way/962220847'
    outline = next(
        row['outline']
        for row in json.loads(
            Path(__file__).with_name('lakes_west_profiles.json').read_text()
        )
        if row['id'] == lake_id
    )
    water_level = next(
        row['waterLevel']
        for row in json.loads((DATA / 'surfaces.json').read_text())
        if row['id'] == lake_id
    )
    # The mesh already has edges along this water outline and its shore rings.
    # Refit only existing heights between the lake and the Rongjiang Road verge.
    box = (-157, -971, -135, -939)
    bed = LakeBed(box, outline, water_level, [])
    for i, (x, y, z) in enumerate(terrain.v):
        if box[0] < x < box[2] and box[1] < y < box[3]:
            height = bed.height(x, y, z)
            if height < z:
                terrain.v[i] = (x, y, height)
