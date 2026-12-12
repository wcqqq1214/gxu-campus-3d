"""Close measured gaps at the ends of existing building plinths in both LODs."""

import json
import math
from pathlib import Path

from geometry import Mesh
from terrain_building_contacts import lower_edges, support_spans

# ENU metres: outward-wound survey endpoints, wall base relative to the
# building datum and depth to below the lowest ground on this short run.
RUNS = json.loads(Path(__file__).with_suffix('.json').read_text())


def add_wall_footings(mesh, building, datum, colors):
    runs = RUNS.get(building['id'])
    if not runs:
        return mesh

    walls = list(lower_edges(mesh, datum))
    # Existing skirts are quads with the last two vertices on the wall.
    covered = [
        (mesh.v[i + 3], mesh.v[i + 2])
        for name, start, end in mesh.parts
        if name == '顺地基裙墙'
        for i in range(start, end, 4)
    ]
    skirt = Mesh()
    for x, y, u, v, base, depth in runs:
        length = math.hypot(u - x, v - y)
        axis = (u - x) / length, (v - y) / length
        line = axis, (x, y), length, datum + base
        occupied = support_spans(*line, covered)
        cursor = 0
        for lo, hi, a, b in support_spans(*line, walls):
            cursor = max(lo, cursor)
            end = min(hi, length)
            for left, right, *_ in occupied + [(end, end)]:
                if cursor >= end:
                    break
                stop = min(left, end)
                if stop - cursor > 0.0001:
                    tops = []
                    for t in (cursor, stop):
                        f = (t - lo) / (hi - lo)
                        tops.append(tuple(c + f * (d - c) for c, d in zip(a, b)))
                    feet = [(px, py, z - depth) for px, py, z in tops]
                    skirt.face([*feet, *reversed(tops)], colors['stone'])
                    covered.append(tops)
                cursor = max(cursor, min(right, end))
    if skirt.f:
        mesh.add_part('墙脚接地补段', skirt)
    return mesh
