"""Four independent gate studies. All dimensions are estimates, not surveys.

East: 2018 inauguration photo and the Siyuan guide, fourth edition. West: 2021 video,
2025 entrance footage and six user-supplied 2026 exterior/interior photographs.
New east: November 2025 photo and September 2026 route footage. South side:
one labelled interior photograph, official maps and access notices.
Local facade faces -Y; rotation is derived from the catalogue compass bearing.
"""

import math

from east_gate import HEIGHT, WIDTH, east_gate
from new_east_gate import new_east_gate
from south_side_gate import south_side_gate
from west_gate import west_gate
from west_gate_apron import seat_equipment


def campus_gate(l, z, C, detail=True):
    m = {
        'east-gate': east_gate,
        'new-east-gate': new_east_gate,
        'south-side-gate': south_side_gate,
        'west-gate': west_gate,
    }[l['id']](C, detail)
    if l['id'] == 'east-gate':
        # Width is constrained by the actual corridor between neighbouring OSM
        # footprints. Keep the mapped gate node rather than moving neighbours.
        m.v = [
            (a * l['gateWidth'] / WIDTH, b, c * l['height'] / HEIGHT) for a, b, c in m.v
        ]
    m.rotate_z(0, 0, math.radians(180 - l['frontBearing']))
    x, y = l['center']
    m.v = [(a + x, b + y, c + z + 0.24) for a, b, c in m.v]
    if l['id'] == 'west-gate':
        seat_equipment(m, z + 0.24)
    return m
