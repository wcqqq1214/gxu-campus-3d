"""Steps through the library south retaining wall.

Street view of 2019-03-05 (station 09007200121903051019354099B, headings 315 and
340): a flight of about a dozen steps cuts through the retaining wall and lands
on the terrace. The treads are light stone slabs that overhang their risers by a
nosing, the risers are the wall's own concrete, and a light stone kerb runs up
both edges of the flight. The wall rows come from :mod:`library_south_terrain`;
this module turns them into the flight, its cheek walls and kerbs, and tells the
terrain where the flight has cut into the terrace.
"""

import json
import math
from functools import cache
from pathlib import Path

from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from geometry import Mesh

ROOT = Path(__file__).resolve().parents[1]


@cache
def spec():
    return json.loads(
        (ROOT / 'data/library-south-steps.json').read_text(encoding='utf-8')
    )


STEPS = spec()['steps']
STAIR = (float(STEPS['stations'][0]), float(STEPS['stations'][1]))
RISERS = int(STEPS['risers'])
TREAD = float(STEPS['tread'])
RUN = (RISERS - 1) * TREAD
NOSING = float(STEPS['nosing'])
KERB_WIDTH, KERB_HEIGHT = (float(v) for v in STEPS['kerb'])
COPING_WIDTH, COPING_HEIGHT = (float(v) for v in STEPS['coping'])


def floor(v, edge, top):
    """Terrain under the flight: 0.3 m below the line through its nosings."""
    t = max(0.0, min(1.0, v / RUN))
    return edge - 0.3 + (top - edge) * t


def _emit(mesh, points, material, want):
    """Add a planar face, flipped when its normal disagrees with `want`."""
    a, b, c = points[0], points[1], points[2]
    normal = (
        (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]),
        (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]),
        (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]),
    )
    if sum(x * y for x, y in zip(normal, want)) < 0.0:
        points = points[::-1]
    mesh.face(points, material)


def _unit(x, y):
    length = math.hypot(x, y)
    return (x / length, y / length) if length else (0.0, 0.0)


def _profile(row):
    """Riser offsets with their lower and upper heights at one wall row."""
    base = row['edge'] - 0.02
    rise = (row['lawn'] - base) / RISERS
    return [
        (row['outer'] + i * TREAD, base + i * rise, base + (i + 1) * rise)
        for i in range(RISERS)
    ]


def _outline(row):
    """Stepped side profile of the flight, clipped at the wall line."""
    points = [(row['outer'], row['edge'] - 0.02)]
    for i, (offset, _, upper) in enumerate(_profile(row)):
        if i == RISERS - 1:
            points.append((offset, upper))
            continue
        points.append((offset, upper - NOSING))
        points.append((offset - NOSING, upper - NOSING))
        points.append((offset - NOSING, upper))
        points.append((offset + TREAD, upper))
    # The first nosing overhangs the wall line; the cheek stops at the wall.
    return [p for p in points if p[0] >= row['outer'] - 1e-9]


def _nosing_line(row, offset):
    """Height of the line through the nosings at an offset from the wall."""
    base = row['edge'] - 0.02
    rise = (row['lawn'] - base) / RISERS
    steps = (offset - (row['outer'] - NOSING)) / TREAD
    return base + rise * (1.0 + steps)


def flight(rows, colors):
    """The flight, its cheek walls, kerbs and the coping on the cheeks."""
    mesh = Mesh()
    stone = colors['wallStone']
    concrete = colors['bridgeConcrete']
    kerb = colors['curb']
    west, east = rows[0], rows[-1]
    out = _unit(
        west['xy'](west['outer'] + 1.0)[0] - west['xy'](west['outer'])[0],
        west['xy'](west['outer'] + 1.0)[1] - west['xy'](west['outer'])[1],
    )
    roadward = (-out[0], -out[1], 0.0)
    for a, b in zip(rows, rows[1:]):
        pa, pb = _profile(a), _profile(b)
        for i in range(RISERS):
            oa, la, ua = pa[i]
            ob, lb, ub = pb[i]
            # The riser stands at the wall's line; the last one meets the lawn.
            top = ua if i == RISERS - 1 else ua - NOSING
            _emit(
                mesh,
                [
                    (*a['xy'](oa), la),
                    (*b['xy'](ob), lb),
                    (*b['xy'](ob), ub if i == RISERS - 1 else ub - NOSING),
                    (*a['xy'](oa), top),
                ],
                concrete,
                roadward,
            )
            if i == RISERS - 1:
                continue
            # The slab overhangs its riser: underside, nosing face and tread.
            _emit(
                mesh,
                [
                    (*a['xy'](oa - NOSING), ua - NOSING),
                    (*b['xy'](ob - NOSING), ub - NOSING),
                    (*b['xy'](ob), ub - NOSING),
                    (*a['xy'](oa), ua - NOSING),
                ],
                stone,
                (0.0, 0.0, -1.0),
            )
            _emit(
                mesh,
                [
                    (*a['xy'](oa - NOSING), ua - NOSING),
                    (*b['xy'](ob - NOSING), ub - NOSING),
                    (*b['xy'](ob - NOSING), ub),
                    (*a['xy'](oa - NOSING), ua),
                ],
                stone,
                roadward,
            )
            _emit(
                mesh,
                [
                    (*a['xy'](oa - NOSING), ua),
                    (*b['xy'](ob - NOSING), ub),
                    (*b['xy'](ob + TREAD), ub),
                    (*a['xy'](oa + TREAD), ua),
                ],
                stone,
                (0.0, 0.0, 1.0),
            )
    along = _unit(
        east['xy'](east['outer'])[0] - west['xy'](west['outer'])[0],
        east['xy'](east['outer'])[1] - west['xy'](west['outer'])[1],
    )
    for row, sign in ((west, 1.0), (east, -1.0)):
        inward = (along[0] * sign, along[1] * sign, 0.0)
        # The cheek closes the cut along the stepped profile of the flight.
        # The nosing notches make it non-convex, so it is triangulated in its
        # own plane rather than fanned from one corner.
        ring = _outline(row)
        ring += [(row['outer'] + RUN, row['top']), (row['outer'], row['top'])]
        flat = [Vector((offset, z, 0.0)) for offset, z in ring]
        world = [(*row['xy'](offset), z) for offset, z in ring]
        for a, b, c in tessellate_polygon([flat]):
            _emit(mesh, [world[a], world[b], world[c]], concrete, inward)
        # The kerb follows the nosing line; its inner face steps down to the
        # treads so no gap opens beside them.
        inner = (inward[0] * KERB_WIDTH, inward[1] * KERB_WIDTH)
        profile = _profile(row)
        for i in range(RISERS - 1):
            o0, _, u0 = profile[i]
            o1 = profile[i + 1][0]
            front, back = o0 - NOSING, o1 - NOSING
            top0 = _nosing_line(row, front) + KERB_HEIGHT
            top1 = _nosing_line(row, back) + KERB_HEIGHT
            base = [(*row['xy'](front), u0), (*row['xy'](back), u0)]
            shift = [(p[0] + inner[0], p[1] + inner[1], p[2]) for p in base]
            _emit(
                mesh,
                [
                    shift[0],
                    shift[1],
                    (shift[1][0], shift[1][1], top1),
                    (shift[0][0], shift[0][1], top0),
                ],
                kerb,
                inward,
            )
            _emit(
                mesh,
                [
                    (base[0][0], base[0][1], top0),
                    (base[1][0], base[1][1], top1),
                    (shift[1][0], shift[1][1], top1),
                    (shift[0][0], shift[0][1], top0),
                ],
                kerb,
                (0.0, 0.0, 1.0),
            )
            _emit(
                mesh,
                [
                    base[0],
                    shift[0],
                    (shift[0][0], shift[0][1], top0),
                    (base[0][0], base[0][1], top0),
                ],
                kerb,
                roadward,
            )
            if i == RISERS - 2:
                _emit(
                    mesh,
                    [
                        base[1],
                        shift[1],
                        (shift[1][0], shift[1][1], top1),
                        (base[1][0], base[1][1], top1),
                    ],
                    kerb,
                    (-roadward[0], -roadward[1], 0.0),
                )
        # The coping caps the cheek's level top edge.
        start = row['xy'](row['outer'])
        end = row['xy'](row['outer'] + RUN)
        mesh.box(
            (start[0] + end[0]) / 2,
            (start[1] + end[1]) / 2,
            row['top'] + COPING_HEIGHT / 2,
            math.hypot(end[0] - start[0], end[1] - start[1]),
            COPING_WIDTH,
            COPING_HEIGHT,
            kerb,
            math.atan2(end[1] - start[1], end[0] - start[0]),
        )
    return mesh
