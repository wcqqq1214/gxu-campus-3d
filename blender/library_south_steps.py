"""Steps through the library south retaining wall and the fence on its terrace.

Street view of 2019-03-05 (station 09007200121903051019354099B, headings 315 and
340): a flight of about a dozen steps cuts through the retaining wall and lands
on the terrace, and a brick-pillar iron fence stands on the crest west of the
flight. The wall rows come from :mod:`library_south_terrain`; this module turns
them into the flight, its cheek walls and the fence, and tells the terrain where
the flight has cut into the terrace.
"""

import json
import math
from functools import cache
from pathlib import Path

from geometry import Mesh
from library_south_road import surface_height

ROOT = Path(__file__).resolve().parents[1]


@cache
def spec():
    return json.loads(
        (ROOT / 'data/library-south-steps.json').read_text(encoding='utf-8')
    )


STEPS = spec()['steps']
FENCE = spec()['fence']
STAIR = (float(STEPS['stations'][0]), float(STEPS['stations'][1]))
RISERS = int(STEPS['risers'])
TREAD = float(STEPS['tread'])
RUN = (RISERS - 1) * TREAD
SETBACK = float(FENCE['setback'])
STRINGER = 0.18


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


def flight(rows, colors):
    """The flight, its cheek walls and the stone stringers beside it."""
    mesh = Mesh()
    stone = colors['wallStone']
    concrete = colors['bridgeConcrete']
    kerb = colors['curb']
    west, east = rows[0], rows[-1]
    out = _unit(
        west['xy'](west['outer'] + 1.0)[0] - west['xy'](west['outer'])[0],
        west['xy'](west['outer'] + 1.0)[1] - west['xy'](west['outer'])[1],
    )
    for a, b in zip(rows, rows[1:]):
        pa, pb = _profile(a), _profile(b)
        for i in range(RISERS):
            _emit(
                mesh,
                [
                    (*a['xy'](pa[i][0]), pa[i][1]),
                    (*b['xy'](pb[i][0]), pb[i][1]),
                    (*b['xy'](pb[i][0]), pb[i][2]),
                    (*a['xy'](pa[i][0]), pa[i][2]),
                ],
                stone,
                (-out[0], -out[1], 0.0),
            )
            if i + 1 < RISERS:
                _emit(
                    mesh,
                    [
                        (*a['xy'](pa[i][0]), pa[i][2]),
                        (*b['xy'](pb[i][0]), pb[i][2]),
                        (*b['xy'](pb[i + 1][0]), pb[i + 1][1]),
                        (*a['xy'](pa[i + 1][0]), pa[i + 1][1]),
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
        # The cheek closes the cut along the stepped profile of the flight,
        # not along its nosing line, so no gap opens beside the treads.
        ring = [(row['outer'], row['edge'] - 0.02)]
        for offset, lower, upper in _profile(row):
            if (offset, lower) != ring[-1]:
                ring.append((offset, lower))
            ring.append((offset, upper))
        ring += [(row['outer'] + RUN, row['top']), (row['outer'], row['top'])]
        world = [(*row['xy'](offset), z) for offset, z in ring]
        for j in range(1, len(world) - 1):
            _emit(mesh, [world[-1], world[j], world[j + 1]], concrete, inward)
        # The light stone band beside the flight lies on its nosing line.
        low = (*row['xy'](row['outer']), row['edge'] + 0.02)
        high = (*row['xy'](row['outer'] + RUN), row['lawn'] + 0.02)
        _emit(
            mesh,
            [
                low,
                high,
                (
                    high[0] + inward[0] * STRINGER,
                    high[1] + inward[1] * STRINGER,
                    high[2],
                ),
                (
                    low[0] + inward[0] * STRINGER,
                    low[1] + inward[1] * STRINGER,
                    low[2],
                ),
            ],
            kerb,
            (0.0, 0.0, 1.0),
        )
    return mesh


def _fence_line(rows, station):
    """Point on the fence line and the ribbon height there at a station."""
    for a, b in zip(rows, rows[1:]):
        if a['station'] <= station <= b['station']:
            break
    else:
        raise ValueError(f'No wall row beside E{station}')
    t = (station - a['station']) / (b['station'] - a['station'])

    def at(row):
        x, y = row['xy'](row['outer'] + SETBACK)
        return x, y, row['top'] + (row['ribbon'] - row['top']) * SETBACK / row['skirt']

    pa, pb = at(a), at(b)
    return tuple(pa[i] + t * (pb[i] - pa[i]) for i in range(3))


def _footing(x, y, z, ground, half):
    """Seat a pillar on the highest ground inside its own footprint."""
    heights = [
        surface_height(ground, x + dx, y + dy)
        for dx in (-half, 0.0, half)
        for dy in (-half, 0.0, half)
    ]
    return max([z, *(h for h in heights if h is not None)])


def _beam(mesh, a, b, low, high, thick, material):
    """Sloped beam between two ground points, `low` to `high` above them."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    length = math.hypot(dx, dy)
    nx, ny = -dy / length * thick / 2, dx / length * thick / 2

    def corner(base, sign, h):
        return (base[0] + sign * nx, base[1] + sign * ny, base[2] + h)

    _emit(
        mesh,
        [
            corner(a, -1, low),
            corner(b, -1, low),
            corner(b, -1, high),
            corner(a, -1, high),
        ],
        material,
        (nx, ny, 0.0),
    )
    _emit(
        mesh,
        [
            corner(b, 1, low),
            corner(a, 1, low),
            corner(a, 1, high),
            corner(b, 1, high),
        ],
        material,
        (-nx, -ny, 0.0),
    )
    _emit(
        mesh,
        [
            corner(a, -1, high),
            corner(b, -1, high),
            corner(b, 1, high),
            corner(a, 1, high),
        ],
        material,
        (0.0, 0.0, 1.0),
    )


def fence(rows, colors, ground):
    """Brick pillars with iron railings on a brick plinth along the crest."""
    mesh = Mesh()
    pillar = colors['wallStone']
    brick = colors['pavingRed']
    iron = colors['fenceIron']
    width = float(FENCE['pillar'])
    cap = float(FENCE['cap'])
    height = float(FENCE['pillarHeight'])
    plinth = float(FENCE['plinth'])
    thick = float(FENCE['plinthThickness'])
    rail = float(FENCE['rail'])
    bar = float(FENCE['railThickness'])
    spacing = float(FENCE['picketSpacing'])
    posts = []
    for station in FENCE['pillars']:
        x, y, z = _fence_line(rows, float(station))
        posts.append((x, y, _footing(x, y, z, ground, width / 2)))
    for x, y, z in posts:
        mesh.box(x, y, z + (plinth + height) / 2, width, width, plinth + height, pillar)
        mesh.box(x, y, z + plinth + height + 0.06, cap, cap, 0.12, pillar)
    for a, b in zip(posts, posts[1:]):
        length = math.hypot(b[0] - a[0], b[1] - a[1])
        angle = math.atan2(b[1] - a[1], b[0] - a[0])
        _beam(mesh, a, b, 0.0, plinth, thick, brick)
        _beam(mesh, a, b, plinth + 0.12, plinth + 0.12 + bar, bar, iron)
        _beam(mesh, a, b, plinth + rail - bar, plinth + rail, bar, iron)
        count = max(1, int((length - width) / spacing))
        for i in range(1, count):
            t = i / count
            x = a[0] + (b[0] - a[0]) * t
            y = a[1] + (b[1] - a[1]) * t
            z = a[2] + (b[2] - a[2]) * t
            mesh.box(
                x,
                y,
                z + plinth + 0.12 + (rail - 0.12) / 2,
                bar,
                bar,
                rail - 0.12,
                iron,
                angle,
            )
    return mesh
