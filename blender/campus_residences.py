"""Estimated courtyard elevations. All dimensions follow the catalogue shell.

The west lane photographs and west_homes inform the hoods, vented bases and
alternating screened and open bays. These are neighbourhood types, not surveys
of individual apartments. No lettering or changes to the directory.
"""

import math
from typing import NamedTuple

from geometry import Mesh


class Row(NamedTuple):
    pitch: float
    depth: float
    apron: str
    rhythm: tuple
    screened: bool = False


DOCTOR = 'way/759348008'
COURT = 'relation/12874252'
NORTH = 'way/948683801'
SOUTH = 'way/948683803'
UNCONFIRMED = 'way/760144445'

# Apron positions within each repeat, counted from the ends of the wing.
WEST = Row(4.15, 0.93, 'stone', (True, False, False), True)
LANES = Row(4.65, 1.04, 'pink', (False, True, False), True)
LAKE = Row(3.85, 0.86, 'white', (True, False))
CENTRAL = Row(4.38, 1.03, 'stone', (False, True, True, False))
EAST = Row(4.12, 0.92, 'white', (False, True, False), True)
GARDEN = Row(4.55, 1.08, 'pink', (True, False, True))
PAIR = Row(4.25, 0.78, 'stone', (False, True))


def _ways(row, *numbers):
    return {f'way/{n}': row for n in numbers}


ROWS = {
    DOCTOR: Row(3.6, 1.05, 'stone', (True, False, False), True),
    COURT: Row(3.86, 0.94, 'white', (False, True, True, False)),
    NORTH: PAIR,
    SOUTH: PAIR,
    UNCONFIRMED: Row(4, 0.94, 'white', (False, True, False)),
    **_ways(
        WEST,
        759337791,
        759337792,
        759337795,
        759337796,
        759337805,
        759337806,
        759337813,
        759337818,
        759340894,
        759340896,
        759340897,
        759340899,
        957503103,
    ),
    **_ways(
        LANES,
        759342787,
        759342788,
        759342790,
        759342791,
        759342792,
        759345894,
        759345896,
        759345897,
        759345898,
        759345899,
        759345900,
        759345901,
        759345903,
    ),
    **_ways(
        LAKE,
        759147051,
        759147052,
        759170260,
        759170261,
        760093701,
        760093702,
        760093703,
        760093704,
        760093715,
        760144446,
        760144447,
        760144448,
        760144449,
    ),
    **_ways(
        CENTRAL,
        *range(760144450, 760144465),
        760144468,
        760144469,
        760144470,
        760144471,
    ),
    **_ways(EAST, *range(760176679, 760176695)),
    **_ways(GARDEN, *range(957503097, 957503103), *range(1474800682, 1474800687)),
}
IDS = frozenset(ROWS)


class Wall:
    """Coordinates along a clockwise exterior (or CCW court), outward, up."""

    def __init__(self, mesh, origin, normal, z, C, detail):
        self.mesh = mesh
        self.x, self.y = origin
        self.nx, self.ny = normal
        self.z, self.C, self.detail = z, C, detail

    def point(self, u, d, h):
        return (
            self.x + self.ny * u + self.nx * d,
            self.y - self.nx * u + self.ny * d,
            self.z + h,
        )

    def panel(self, u, d, low, w, h, color, *, reverse=False):
        a, b = u - w / 2, u + w / 2
        if reverse:
            a, b = b, a
        p = self.point
        self.mesh.face(
            [p(b, d, low), p(a, d, low), p(a, d, low + h), p(b, d, low + h)],
            self.C[color],
        )

    def ledge(
        self,
        u,
        d,
        low,
        w,
        h,
        color,
        *,
        back=0,
        bottom=True,
        top=True,
        rear_face=False,
        front_face=True,
    ):
        """Only exposed faces. Leave mating surfaces out of stacked elements."""
        a, b = u - w / 2, u + w / 2
        p = self.point
        high = low + h
        front = [p(b, d, low), p(a, d, low), p(a, d, high), p(b, d, high)]
        rear = [p(b, back, low), p(a, back, low), p(a, back, high), p(b, back, high)]
        if front_face:
            self.mesh.face(front, self.C[color])
        for i in range(4):
            if (i == 1 and not bottom) or (i == 3 and not top):
                continue
            self.mesh.face(
                [front[i], front[i - 1], rear[i - 1], rear[i]], self.C[color]
            )
        if rear_face:
            self.mesh.face(rear[::-1], self.C[color])

    def window(self, u, floor, w, glass, hood=False, grille=False):
        self.panel(u, 0.046, floor + 0.91, w, 1.66, glass)
        if self.detail:
            if grille:
                for j in range(-3, 4):
                    self.panel(u + j * w / 8, 0.083, floor + 0.91, 0.039, 1.66, 'metal')
            else:
                self.panel(u, 0.071, floor + 0.91, 0.063, 1.66, 'white')
            self.panel(u, 0.104, floor + 2.14, w, 0.061, 'white')
            self.ledge(
                u,
                0.36 if hood else 0.2,
                floor + (2.57 if hood else 0.81),
                w + 0.16,
                0.1,
                'stone',
            )

    def compressor(self, u, floor):
        # On a short corbel below the sill. The fan and slots are decals.
        self.ledge(u, 0.46, floor + 0.12, 0.95, 0.09, 'metal')
        self.ledge(u, 0.415, floor + 0.21, 0.85, 0.51, 'paleRoof', bottom=False)
        self.mesh.face(
            [
                self.point(
                    u - 0.108 + 0.194 * math.cos(i * math.pi / 4),
                    0.437,
                    floor + 0.465 + 0.194 * math.sin(i * math.pi / 4),
                )
                for i in reversed(range(8))
            ],
            self.C['slate'],
        )
        for j in range(3):
            self.panel(
                u + 0.236, 0.438, floor + 0.34 + j * 0.102, 0.205, 0.045, 'metal'
            )

    def balcony(self, u, floor, w, row, closed):
        d = row.depth
        if not self.detail:
            self.panel(u, 0.045, floor + 0.95, w - 0.24, 1.84, 'shadeGlass')
            self.panel(u, 0.067, floor + 0.03, w, 0.92, row.apron)
            return
        if closed:
            self.ledge(u, d, floor + 0.03, w, 0.92, row.apron)
        else:
            # Return the front lip around both sides, leaving the slab open.
            self.ledge(u, d, floor + 0.03, w, 0.16, 'white')
            self.ledge(
                u, d, floor + 0.19, w, 0.76, row.apron, back=d - 0.13, bottom=False
            )
            self.panel(
                u, d - 0.13, floor + 0.19, w - 0.264, 0.76, row.apron, reverse=True
            )
            for side in (-1, 1):
                self.ledge(
                    u + side * (w / 2 - 0.066),
                    d - 0.13,
                    floor + 0.19,
                    0.132,
                    0.76,
                    row.apron,
                    bottom=False,
                    front_face=False,
                )
        self.panel(u, d + 0.021, floor + 0.8, w, 0.13, 'white')
        if closed:
            self.ledge(
                u,
                d - 0.065,
                floor + 0.95,
                w - 0.08,
                2.12,
                'shadeGlass',
                bottom=False,
                top=False,
            )
            for j in range(-4, 5):
                self.panel(
                    u + j * w / 10, d - 0.043, floor + 0.95, 0.042, 2.12, 'metal'
                )
            self.panel(u, d - 0.021, floor + 2.46, w - 0.08, 0.055, 'white')
            self.ledge(u, d + 0.14, floor + 3.07, w + 0.14, 0.095, 'stone')
        else:
            self.panel(u, 0.043, floor + 0.19, w - 0.36, 2.6, 'dark')
            self.panel(u, 0.067, floor + 0.19, 0.065, 2.6, 'white')
            self.panel(u, 0.086, floor + 2.31, w - 0.36, 0.073, 'white')
            # Thin rail with posts sitting on the masonry apron.
            for offset in (-0.46, 0, 0.46):
                self.panel(u + offset * w, d - 0.05, floor + 0.95, 0.055, 0.21, 'metal')
            self.ledge(
                u, d, floor + 1.16, w, 0.071, 'metal', back=d - 0.095, rear_face=True
            )

    def stair(self, u, height, step, levels, paired):
        self.panel(u, 0.027, 3.04, 2.24, height - 3.04, 'stone')
        for level in range(1, levels):
            low = level * step + 0.37
            for offset in (-0.49, 0.49) if paired else (0,):
                w = 0.67 if paired else 1.54
                self.panel(u + offset, 0.056, low, w, 1.96, 'dark')
                if self.detail:
                    self.panel(u + offset, 0.082, low + 1.27, w, 0.072, 'white')
            if self.detail:
                self.ledge(u, 0.245, low - 0.11, 2.18, 0.11, 'white', back=0.027)
        if self.detail:
            for side in (-1, 1):
                self.ledge(u + side * 1.21, 0.15, 3.04, 0.18, height - 3.04, 'white')


def _court(wall, length, height, levels, step):
    # All four inside edges face the void. Pull back the gallery ends at
    # the slightly skew corners so adjacent projecting decks never cross.
    run = length - 3
    bays = round(run / 3.36)
    pitch = run / bays
    for level in range(levels):
        floor = level * step
        for i in range(bays):
            u = 1.5 + pitch * (i + 0.5)
            wall.panel(u - 0.65, 0.045, floor + 0.21, 0.85, 2.33, 'dark')
            wall.panel(u + 0.58, 0.045, floor + 1.05, 1.22, 1.49, 'shadeGlass')
            if wall.detail:
                wall.panel(u + 0.58, 0.07, floor + 1.05, 0.055, 1.49, 'white')
                wall.panel(u - 0.65, 0.07, floor + 2.08, 0.85, 0.07, 'stone')
        if level:
            wall.ledge(length / 2, 1.26, floor, run, 0.19, 'white')
            wall.ledge(
                length / 2,
                1.205,
                floor + 0.19,
                run,
                0.72,
                'stone',
                back=1.07,
                bottom=False,
                rear_face=True,
            )
            if wall.detail:
                wall.ledge(
                    length / 2,
                    1.2,
                    floor + 1.12,
                    run,
                    0.073,
                    'metal',
                    back=1.085,
                    rear_face=True,
                )
                for j in range(2 * bays + 1):
                    wall.panel(
                        1.57 + (run - 0.14) * j / (2 * bays),
                        1.15,
                        floor + 0.91,
                        0.054,
                        0.21,
                        'metal',
                    )
    wall.ledge(length / 2, 1.34, height - 0.27, run + 0.26, 0.18, 'white')


def _pair(wall, length, levels, step):
    # Two white low wings. The recessed-looking paired lights and deep
    # common lintels face one another across the central space.
    pitch = length / 6
    for i in range(6):
        u = (i + 0.5) * pitch
        for level in range(levels):
            floor = level * step
            wall.ledge(u, 0.64, floor + 2.74, 7.81, 0.145, 'stone')
            for side in (-1, 1):
                x = u + side * 1.83
                wall.window(x, floor, 2.57, 'shadeGlass', grille=level == 0)
                if wall.detail and level and side == 1:
                    wall.compressor(x + 0.64, floor)
            if wall.detail:
                wall.ledge(u, 0.37, floor + 0.41, 0.23, 2.11, 'stoneCool')


def facade(b, edge, segment, z, C, detail, windows):
    fid = b['id']
    if fid not in IDS:
        return False
    row = ROWS[fid]
    a, c = segment['start'], segment['end']
    length = math.dist(a, c)
    if length < 2.3:
        return True
    wall = Wall(windows, a, segment['normal'], z, C, detail)
    height = segment['height']
    levels = int(segment['levels'])
    step = height / levels
    entry = (
        math.dist(wall.point(length / 2, 0, 0)[:2], b['form']['entrances'][0]['center'])
        < 0.01
    )
    # Outside drip edge along the existing 0.8 m parapet.
    if length > 5:
        wall.ledge(
            length / 2,
            0.295,
            height + 0.55,
            length - 0.74,
            0.15,
            'stone' if row == PAIR else 'paleRoof',
            back=0.125,
        )
    if fid == COURT and edge >= 4:
        _court(wall, length, height, levels, step)
        return True
    if (fid, edge) in ((NORTH, 3), (SOUTH, 1)):
        _pair(wall, length, levels, step)
        return True

    end = abs(wall.ny) < 0.6 and fid != COURT and not entry
    bays = max(1, round(length / (5.7 if end else row.pitch)))
    if entry and bays % 2 == 0:
        bays += 1
    pitch = length / bays
    for i in range(bays):
        u = (i + 0.5) * pitch
        if entry and i == bays // 2:
            wall.stair(
                u,
                height,
                step,
                levels,
                fid in (DOCTOR, COURT, UNCONFIRMED) or row in (CENTRAL, GARDEN),
            )
            continue
        repeat = min(i, bays - 1 - i)
        stacked = (
            not end
            and length > 11
            and row.rhythm[repeat % len(row.rhythm)]
            and segment['rule'].get('balconies', True)
        )
        for level in range(levels):
            floor = level * step
            if stacked and level:
                wall.balcony(
                    u,
                    floor,
                    min(3.68, pitch - 0.55),
                    row,
                    row.screened and (i + level) % 3 != 0,
                )
            elif not level and row in (WEST, LANES) and (end or stacked):
                wall.panel(u, 0.044, 1.35, 1.04, 0.65, 'dark')
                if detail:
                    for j in (-1, 0, 1):
                        wall.panel(u + j * 0.26, 0.067, 1.35, 0.062, 0.65, 'stone')
                    wall.panel(u, 0.09, 1.64, 1.04, 0.064, 'stone')
            elif fid == DOCTOR and not end:
                for side in (-1, 1):
                    wall.window(
                        u + side * 0.66, floor, 1.0, 'shadeGlass', True, level == 0
                    )
            else:
                w = min(1.18 if end else 2.28, pitch * 0.55)
                wall.window(
                    u,
                    floor,
                    w,
                    'glass' if (level + 2 * i) % 4 else 'shadeGlass',
                    row.screened,
                    not level and not end,
                )
                if detail and not end and level and (i + level * 2) % 3 == 1:
                    wall.compressor(u + w * 0.23, floor)
    return True


def _roof(wall, fid, span):
    """Roof level is the datum. Negative outward distances go into the plan."""
    row = ROWS[fid]

    def housing(u, inset, width, depth, h, finish, cap):
        front = -inset + depth / 2
        wall.ledge(
            u,
            front,
            0,
            width,
            h,
            finish,
            back=front - depth,
            bottom=False,
            top=False,
            rear_face=True,
        )
        wall.ledge(
            u,
            front + 0.16,
            h,
            width + 0.32,
            0.15,
            cap,
            back=front - depth - 0.16,
            rear_face=True,
        )
        if wall.detail:
            if h > 2:
                wall.panel(u - 0.62, front + 0.028, 0, 0.94, 2.04, 'slate')
                wall.panel(u + 0.68, front + 0.028, 1.05, 0.88, 0.89, 'shadeGlass')
                wall.panel(u + 0.68, front + 0.054, 1.44, 0.88, 0.063, 'white')
            else:
                wall.panel(u, front + 0.024, h * 0.22, width - 0.25, h * 0.59, 'slate')
                for j in (0.4, 0.6):
                    wall.panel(u, front + 0.045, h * j, width - 0.25, 0.055, 'metal')

    # The notched west rows have short central roof spans. Keep their access
    # hatches low. The east L has room for a stair only over the wider leg.
    if fid == 'way/760176683':
        housing(3.5, 3.1, 3, 3.6, 2.35, 'pink', 'white')
        return
    if fid == COURT:
        for u, d in ((0, 3.8), (0, 43.4)):
            housing(u, d, 4.18, 4.74, 2.65, 'pink', 'white')
        for u in (-19.1, 19.1):
            for d in (10, 36):
                housing(u, d, 2.44, 1.6, 1.04, 'stone', 'paleRoof')
            wall.ledge(
                u, -12, 0, 0.32, 0.32, 'stone', back=-34, bottom=False, rear_face=True
            )
        return
    elif row == PAIR:
        housing(0, 4.4, 4.22, 5.04, 2.4, 'stone', 'white')
        for u in (-17, 17):
            housing(u, 14, 3.24, 1.9, 1.07, 'white', 'paleRoof')
            wall.ledge(
                u, -5, 0, 0.42, 0.34, 'stone', back=-12.6, bottom=False, rear_face=True
            )
    elif row in (WEST, LANES) and (span < 34 or fid == 'way/759337805'):
        housing(0, 1.37, 1.93, 1.13, 0.76, 'stone', 'paleRoof')
    else:
        housing(0, 2.83, 3.16, 3.45, 2.34, 'stone' if row.screened else 'pink', 'white')
    # Distributed short vent curbs on the service side of long wings.
    for sign in (-1, 1) if span > 27 else (1,):
        u = sign * span * 0.355
        housing(
            u, 1.75, 1.49, 1.02, 1.08 if row.screened else 0.83, 'stone', 'paleRoof'
        )


def finish_building(b, z, C, detail):
    mesh = Mesh()
    if b['id'] not in IDS:
        return mesh
    entry = b['form']['entrances'][0]
    bearing = math.radians(entry['bearing'])
    wall = Wall(
        mesh, entry['center'], (math.sin(bearing), math.cos(bearing)), z, C, detail
    )
    ring = b['polygons'][0][0]
    span = next(
        math.dist(a, c)
        for a, c in zip(ring, ring[1:])
        if math.dist(a, entry['center']) + math.dist(c, entry['center'])
        < math.dist(a, c) + 0.001
    )
    roof = Wall(
        mesh, entry['center'], (wall.nx, wall.ny), z + b['form']['height'], C, detail
    )
    _roof(roof, b['id'], span)
    width = entry['width']
    for sign in (-1, 1):
        wall.ledge(
            sign * (width / 2 + 0.11),
            0.31,
            0.22,
            0.16,
            2.555,
            'stone',
            bottom=False,
            top=False,
        )
    wall.panel(0, 0.195, 0.22, 0.077, 2.38, 'white')
    wall.panel(0, 0.216, 2.19, width, 0.08, 'white')
    wall.panel(0, 1.272, 2.8, width + 1.3, 0.14, 'slate')
    if detail:
        wall.ledge(0, 0.29, 2.6, width + 0.04, 0.175, 'stone', top=False, bottom=False)
        for side in (-1, 1):
            wall.panel(side * 0.147, 0.22, 1.01, 0.045, 0.47, 'metal')
    return mesh
