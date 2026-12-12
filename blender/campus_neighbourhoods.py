"""Infill for the walk-up quarters and their neighbours.

The catalogue labels even the numbered faculty rows as schools. Group by
contiguous streets and plan instead. Away from west_homes' surveyed spans,
bay widths and enclosures are estimates, not building identifications.
"""

import math

from geometry import Mesh
from west_homes import FRONTS, add_front


def _ways(*numbers):
    return frozenset(f'way/{n}' for n in numbers)


# Consecutive OSM runs exclude the intervening named/custom buildings.
WEST_SHORT = _ways(759348006, 759348007, *range(759348009, 759348017))
WEST_ROWS = _ways(*range(759494018, 759494043), *range(759494044, 759494048))
GARAGE_ROWS = _ways(*range(759494048, 759494054))
WEST_EAST = _ways(*range(759494060, 759494072), 759494073)
LAKE = _ways(
    *range(760093697, 760093701),
    760167432,
    *range(760170117, 760170126),
    760170131,
    760170132,
    760170133,
)
CENTRAL = _ways(
    *range(760170126, 760170131),
    *range(760170134, 760170138),
    *range(760170139, 760170144),
)
EAST_ROWS = _ways(*range(760176673, 760176679), *range(760180262, 760180274))
EAST_PAIRS = _ways(*range(760180274, 760180281))
HOMES = (
    WEST_SHORT
    | WEST_ROWS
    | GARAGE_ROWS
    | WEST_EAST
    | LAKE
    | CENTRAL
    | EAST_ROWS
    | EAST_PAIRS
)
GARDEN = _ways(759337815, 759337816, 759337817)
POWER = _ways(880036323, 880036341)
COURT = _ways(*range(880089947, 880089952), 880089954)
HALL = 'way/760176659'
LINK = 'way/880036331'
IDS = (
    HOMES
    | GARDEN
    | POWER
    | COURT
    | _ways(
        759165562,
        759337788,
        759337790,
        759494043,
        759494059,
        *range(760176656, 760176665),
        760187415,
        760187421,
        760187422,
        760187423,
        880036327,
        880036331,
        880036340,
        880669501,
        880669502,
        957404987,
        962220882,
        1076517231,
        1076517242,
        1544361463,
        1544361464,
    )
)

# Party walls measured from the clockwise start of the edge. End heights
# include the neighbour's parapet. Leave the exposed upper storeys visible.
SHARED = {
    ('way/759337815', 0),
    ('way/759337816', 7),
    (LINK, 0),
    (LINK, 1),
    (LINK, 7),
    ('way/880089947', 6),
    ('way/880089949', 0),
    ('way/880089949', 2),
    ('way/880089950', 0),
    ('way/880089951', 4),
    ('way/880669501', 2),
    ('way/880669502', 2),
    ('way/1544361463', 1),
    ('way/1544361463', 2),
    ('way/1544361464', 0),
    ('way/1544361464', 1),
}
PARTIAL = {
    ('way/880036327', 1): (19, 34, 34),
    ('way/880036327', 3): (0, 12, 7.4),
    ('way/880089948', 1): (0, 14, 10.7),
    ('way/880089950', 3): (0, 20.5, 4.1),
    ('way/880089951', 3): (0, 20.5, 7.4),
    ('way/880089954', 4): (5.9, 26.5, 7.4),
    ('way/880669502', 4): (0, 24, 7.4),
}
JOINED_WINGS = _ways(880089950, 880089951, 880089954, 880669502, 1544361463, 1544361464)


# Pitch, apron projection, finish, and balcony rhythm along the sunny wall.
# The older western rows have barred short lights, the deep street blocks
# have a dark lower storey and wider enclosed bays (759345924 / 759345926).
ROWS = {
    fid: profile
    for group, profile in (
        (WEST_SHORT, (3.48, 0.96, 'stoneCool', 3)),
        (WEST_ROWS, (3.92, 1.08, 'livingWarm', 3)),
        (GARAGE_ROWS, (4.38, 1.22, 'white', 2)),
        (WEST_EAST, (3.75, 1.13, 'livingWarm', 2)),
        (LAKE, (3.56, 0.92, 'stoneWarm', 3)),
        (CENTRAL, (4.08, 1.12, 'pink', 3)),
        (EAST_ROWS, (3.85, 1.02, 'stoneCool', 3)),
        (EAST_PAIRS, (4.24, 1.18, 'pink', 2)),
    )
    for fid in group
}
NORTH_BARS = _ways(
    760187415,
    760187421,
    760187422,
    760187423,
    760176660,
    760176661,
    760176662,
    760176663,
    760176664,
)
PAVILIONS = _ways(760176656, 760176657, 760176658, 759494059)
UTILITY = POWER | _ways(1076517242)
NANYUAN = _ways(880669501, 880669502)


class Wall:
    """Local coordinates along a clockwise wall, outward and up."""

    def __init__(self, mesh, origin, normal, z, C, detail):
        self.mesh = mesh
        self.x, self.y = origin
        self.nx, self.ny = normal
        self.z = z
        self.C = C
        self.detail = detail

    def quad(self, color, *points):
        self.mesh.face(
            [
                (
                    self.x + self.ny * u + self.nx * d,
                    self.y - self.nx * u + self.ny * d,
                    self.z + h,
                )
                for u, d, h in points
            ],
            self.C[color],
        )

    def panel(self, x, d, low, high, width, color):
        a, b = x - width / 2, x + width / 2
        self.quad(color, (b, d, low), (a, d, low), (a, d, high), (b, d, high))

    def wrap(self, x, d, low, high, width, color):
        """Front and both returns of a bay, with no face against the wall."""
        a, b = x - width / 2, x + width / 2
        self.panel(x, d, low, high, width, color)
        self.quad(color, (a, d, low), (a, 0, low), (a, 0, high), (a, d, high))
        self.quad(color, (b, 0, low), (b, d, low), (b, d, high), (b, 0, high))

    def ledge(self, x, d, low, high, width, color):
        a, b = x - width / 2, x + width / 2
        self.wrap(x, d, low, high, width, color)
        self.quad(color, (a, 0, high), (b, 0, high), (b, d, high), (a, d, high))
        self.quad(color, (a, d, low), (b, d, low), (b, 0, low), (a, 0, low))

    def light(self, x, low, high, width, color, trim, *, bars=False):
        self.panel(x, 0.045, low, high, width, color)
        if self.detail:
            if bars:
                for j in range(-3, 4):
                    self.panel(x + j * width / 8, 0.071, low, high, 0.043, 'metal')
                self.ledge(x, 0.38, high, high + 0.105, width + 0.32, trim)
            elif width > 2.55:
                for j in (-1, 1):
                    self.panel(x + j * width / 6, 0.067, low, high, 0.071, trim)
            else:
                self.panel(x, 0.067, low, high, 0.066, trim)
            self.panel(x, 0.081, high - 0.43, high - 0.37, width, trim)
            self.ledge(x, 0.205, low - 0.105, low, width + 0.18, trim)

    def balcony(self, x, base, step, width, depth, trim, closed, last):
        # Each slab is shared by the enclosure below and the apron above.
        top = base + step - 0.12
        if not self.detail:
            if base == step:
                a, b = x - width / 2, x + width / 2
                self.quad(
                    trim,
                    (a, depth, base - 0.12),
                    (b, depth, base - 0.12),
                    (b, 0, base - 0.12),
                    (a, 0, base - 0.12),
                )
            self.wrap(x, depth, base - 0.12, base + 0.96, width, trim)
            if closed:
                self.wrap(
                    x, depth, base + 0.96, base + step - 0.12, width, 'shadeGlass'
                )
            else:
                self.panel(x, 0.045, base + 0.14, top - 0.25, width - 0.38, 'dark')
                self.ledge(
                    x, depth + 0.04, base + 0.96, base + 1.04, width + 0.08, 'white'
                )
            if last:
                self.ledge(x, depth + 0.05, top, top + 0.12, width + 0.14, 'white')
            return
        self.ledge(x, depth + 0.06, base - 0.12, base, width + 0.12, 'white')
        self.wrap(x, depth, base, base + 0.97, width, trim)
        self.panel(x, depth + 0.018, base + 0.13, base + 0.21, width, 'white')
        if closed:
            self.wrap(x, depth, base + 0.97, top, width, 'shadeGlass')
            for i in range(-2, 3):
                self.panel(
                    x + i * width / 6, depth + 0.023, base + 0.97, top, 0.046, 'white'
                )
            self.panel(x, depth + 0.036, top - 0.48, top - 0.42, width, 'white')
        else:
            self.panel(x, 0.04, base + 0.14, top - 0.42, width - 0.38, 'dark')
            self.panel(x + 0.32, 0.066, base + 0.14, top - 0.42, 0.074, 'white')
            self.ledge(x, depth + 0.05, base + 0.97, base + 1.06, width + 0.06, 'white')
        if last:
            self.ledge(x, depth + 0.11, top, top + 0.12, width + 0.22, trim)

    def stair(self, x, width, levels, step, trim):
        # Transoms sit at half landings. One glass strip crosses floor lines.
        high = levels * step - 0.39
        self.panel(x, 0.055, 3.28, high, width, 'shadeGlass')
        if self.detail:
            for sign in (-1, 1):
                self.ledge(x + sign * (width / 2 + 0.085), 0.22, 3.28, high, 0.17, trim)
            self.panel(x, 0.08, 3.28, high, 0.075, 'white')
        for level in range(1, levels):
            h = step * (level + 0.45)
            self.panel(x, 0.101, h - 0.12, h + 0.12, width, trim)
            if self.detail:
                self.panel(x, 0.093, h + 0.36, h + 0.42, width, 'white')

    def vent(self, x, base, width):
        self.panel(x, 0.045, base + 1.62, base + 2.36, width, 'dark')
        if self.detail:
            for j in range(1, 4):
                self.panel(
                    x,
                    0.074,
                    base + 1.62 + j * 0.17,
                    base + 1.68 + j * 0.17,
                    width,
                    'metal',
                )
            self.ledge(x, 0.26, base + 2.36, base + 2.48, width + 0.17, 'stoneCool')

    def garage(self, x, pitch):
        width = min(3.14, pitch - 0.62)
        self.panel(x, 0.041, 0.23, 2.67, width, 'slate')
        if self.detail:
            self.ledge(x, 0.42, 2.67, 2.83, width + 0.28, 'white')
            self.panel(x, 0.077, 0.23, 2.67, 0.063, 'metal')
            for sign in (-1, 1):
                self.panel(
                    x + sign * width / 4, 0.067, 1.72, 2.19, width * 0.28, 'dark'
                )

    def hall(self, length, front):
        # The mapped sports hall has a single tall volume with high lights.
        count = round(length / 5.4)
        pitch = length / count
        for i in range(count):
            x = (i + 0.5) * pitch
            self.light(x, 3.68, 5.95, pitch - 0.68, 'shadeGlass', 'white')
            if self.detail:
                if i and (not front or abs(x - pitch / 2 - length / 2) > 2):
                    self.ledge(x - pitch / 2, 0.29, 0.34, 6.41, 0.32, 'stoneCool')
                if not front or abs(x - length / 2) > 3.5:
                    self.vent(x, 0, 1.7)
        self.ledge(length / 2, 0.38, 6.41, 6.58, length - 0.82, 'slate')


def facade(b, edge, segment, z, C, detail, windows):
    fid = b['id']
    key = fid, edge
    length = math.dist(segment['start'], segment['end'])
    if fid not in IDS:
        return False
    if key in SHARED or length < 2.8 or segment['rule'].get('windows') is False:
        return True
    wall = Wall(windows, segment['start'], segment['normal'], z, C, detail)
    levels = int(segment['levels'])
    step = segment['height'] / levels
    home = fid in HOMES
    south = wall.ny < -0.65
    end = home and abs(wall.ny) < 0.65
    entry = b['form']['entrances'][0]
    # All 154 baseline door centres are midpoints of their host edges.
    front = (
        math.dist(entry['center'], segment['start'])
        + math.dist(entry['center'], segment['end'])
        < length + 0.01
    )
    if fid == HALL:
        wall.hall(length, front)
        return True
    if fid == LINK:
        # Mapped as a roof on the adjoining building. Keep the canopy face
        # quiet instead of adding domestic windows to a narrow projection.
        wall.ledge(length / 2, 0.24, 9.54, 9.77, length - 0.56, 'stoneCool')
        return True
    if home:
        spacing, depth, trim, repeat = ROWS[fid]
        if end:
            spacing = 7.6
    elif fid in GARDEN:
        spacing, trim = 3.52, 'stoneWarm'
    elif fid in NORTH_BARS:
        spacing, trim = 4.66, 'white'
    elif fid in PAVILIONS:
        spacing, trim = 4.76, 'livingCool'
    elif fid in COURT:
        spacing, trim = 4.34, 'livingWarm'
    else:
        spacing, trim = 4.05, 'white'
    if key in FRONTS:
        # Surveyed spans use the original four-metre lattice, including
        # individual floors where only some bays were reconstructed.
        count = int(length / 4)
        taken = add_front(fid, edge, windows, segment, z, C, detail, count)
    else:
        count = max(1, round(length / spacing))
        if front and count % 2 == 0:
            count += 1
        taken = ()
    pitch = length / count
    # Narrow projecting brows on the shared pale wings. Keep the court
    # reveals and party walls clear, including the return at the open stair.
    if detail and length > 12 and key not in PARTIAL:
        if fid in COURT or fid in GARDEN or fid in NANYUAN:
            for level in range(1, levels):
                h = level * step
                if front:
                    for u in (length / 4 - 0.75, length * 0.75 + 0.75):
                        wall.ledge(u, 0.42, h - 0.16, h - 0.02, length / 2 - 2.5, trim)
                else:
                    wall.ledge(length / 2, 0.42, h - 0.16, h - 0.02, length - 1, trim)
        elif fid in PAVILIONS or fid in NORTH_BARS:
            for j in range(2, count - 1, 3):
                if not front or abs(j * pitch - length / 2) > 2.1:
                    wall.ledge(
                        j * pitch, 0.33, 0.38, segment['height'] - 0.22, 0.20, trim
                    )
    if key in PARTIAL:
        left, right, top = PARTIAL[key]
    for i in range(count):
        x = pitch * (i + 0.5)
        mid = abs(x - length / 2)
        # The external stair's landing bridges are wider than the doors.
        if key == ('way/759165562', 1):
            door = b['form']['stairAccessDoors'][0]
            if (
                abs(x - math.dist(door['center'], segment['start']))
                < 1.31 + pitch * 0.39
            ):
                continue
        if (
            front
            and mid < 0.1
            and levels > 1
            and key not in FRONTS
            and fid not in UTILITY
        ):
            wall.stair(
                x, min(2.34 if not home else 1.72, pitch * 0.59), levels, step, trim
            )
            continue
        if home and south and length >= 15 and key not in FRONTS:
            # Mirror the stacks about the common entrance, keeping the
            # central stair free even on the shorter two-unit houses.
            stack = (
                min(i, count - i - 1) % repeat
                == (0 if count <= 5 or repeat == 2 else 1)
                and mid > 1.96
            )
        else:
            stack = False
        for level in range(levels):
            base = step * level
            if (level, i) in taken or (front and not level and mid < 1.9 + pitch * 0.4):
                continue
            if (
                key in PARTIAL
                and base + 0.72 < top
                and x + pitch * 0.45 > left
                and x - pitch * 0.45 < right
            ):
                continue
            if level and stack:
                closed = (level + i) % 4 != 0 if fid not in LAKE else level == 1
                wall.balcony(
                    x,
                    base,
                    step,
                    min(3.85, pitch - 0.78),
                    depth,
                    trim,
                    closed,
                    level == levels - 1,
                )
            elif fid in GARAGE_ROWS and not level and not end and key not in FRONTS:
                wall.garage(x, pitch)
            elif fid in UTILITY or (home and not level and end):
                wall.vent(x, base, min(pitch * 0.52, 1.47))
            elif home:
                width = 1.16 if end else 1.46 if i % 3 == 2 else 2.23
                wall.light(
                    x,
                    base + 0.94,
                    base + step - 0.65,
                    min(pitch * 0.62, width),
                    'shadeGlass' if (i + level) % 3 else 'glass',
                    trim,
                    bars=level < 2 and not end,
                )
            else:
                low = 0.73 if fid in GARDEN else 1.05 if fid in NORTH_BARS else 0.89
                width = (
                    pitch * 0.84
                    if fid in COURT or fid in NORTH_BARS or fid in NANYUAN
                    else pitch * 0.69
                )
                wall.light(
                    x,
                    base + low,
                    base + step - 0.58,
                    min(width, 4.04),
                    'glass' if i % 3 else 'shadeGlass',
                    trim,
                    bars=fid in GARDEN and level == 0,
                )
    return True


def _roof(mesh, b, z, C, detail):
    """Estimated low roof structures in the axes of the entrance wall.

    Retain the uninterrupted deck and keep all plant seated on its surface.
    The shallow wings and old walk-ups get vents instead of a full stair.
    """
    fid = b['id']
    if fid == LINK:
        return
    e = b['form']['entrances'][0]
    angle = math.radians(e['bearing'])
    nx, ny = math.sin(angle), math.cos(angle)
    x, y = e['center']
    h = b['form']['height']
    ring = b['polygons'][0][0]
    # On joined wings the entrance can be on a short end wall.
    span = next(
        math.dist(a, c)
        for a, c in zip(ring, ring[1:])
        if math.dist(a, e['center']) + math.dist(c, e['center'])
        < math.dist(a, c) + 0.001
    )

    def block(u, inset, w, d, height, finish, cap):
        # Four exposed walls. The cap supplies the top, so neither contact
        # plane needs a second skin.
        cx, cy = x + u * ny - inset * nx, y - u * nx - inset * ny
        front = Wall(
            mesh, (cx + nx * d / 2, cy + ny * d / 2), (nx, ny), z + h, C, detail
        )
        back = Wall(
            mesh, (cx - nx * d / 2, cy - ny * d / 2), (nx, ny), z + h, C, detail
        )
        back.wrap(0, d, 0, height, w, finish)
        back.panel(0, 0, height, 0, w, finish)
        mesh.box(
            cx, cy, z + h + height + 0.075, w + 0.27, d + 0.27, 0.15, C[cap], -angle
        )
        return front, back

    if fid == HALL:
        # Two raised monitor strips over the clear span.
        for inset in (9, 30):
            a, _ = block(0, inset, 33, 2.3, 0.93, 'stoneCool', 'slate')
            if detail:
                for i in range(-4, 5):
                    a.panel(i * 3.55, 0.026, 0.26, 0.79, 3.26, 'shadeGlass')
        return
    if fid in NANYUAN or fid in UTILITY or b['form']['levels'] == 1:
        for u in (-span * 0.30, span * 0.30) if span > 14 else (0,):
            a, _ = block(u, 2.4, 2.1, 1.34, 0.92, 'metal', 'slate')
            if detail:
                for j in range(3):
                    a.panel(0, 0.028, 0.24 + j * 0.19, 0.33 + j * 0.19, 1.7, 'dark')
        return
    low = (
        fid in WEST_SHORT
        or fid in LAKE
        or fid in GARDEN
        or fid in JOINED_WINGS
        or fid in ('way/759337788', 'way/759494043', 'way/759165562', 'way/957404987')
    )
    if not low:
        width = 2.84 if fid in WEST_ROWS else 3.12 if fid in HOMES else 3.82
        color = ROWS[fid][2] if fid in HOMES else 'stoneCool'
        a, back = block(0, 2.8, width, 3.58, 2.38, color, 'white')
        a.panel(0, 0.032, 1.03, 1.99, width - 0.87, 'shadeGlass')
        if detail:
            a.panel(0, 0.057, 1.03, 1.99, 0.075, 'white')
            back.panel(0, -0.025, 2.08, 0.035, 1.08, 'slate')
    if low or span > 29:
        # Capped exhaust stacks on the setback line. Longer service wings
        # have wider louvred housings on the same line.
        for u in (-span * 0.32, span * 0.32) if span >= 14 else (0,):
            wide = fid not in HOMES and span >= 21
            width = 3.48 if wide else 1.14
            a, _ = block(
                u, 1.73, width, 1.32 if wide else 0.86, 1.11, 'stoneWarm', 'slate'
            )
            if detail:
                a.panel(0, 0.024, 0.51, 0.96, width - 0.26, 'dark')
                a.panel(0, 0.048, 0.72, 0.78, width - 0.26, 'metal')
    if detail and low and span >= 36 and len(ring) == 5:
        # Raised service curb with no hidden bottom, parallel to the runs.
        mesh.box(
            x - 1.22 * nx,
            y - 1.22 * ny,
            z + h + 0.13,
            span * 0.47,
            0.24,
            0.26,
            C['stoneCool'],
            -angle,
            bottom=False,
        )


def finish_building(b, z, C, detail):
    mesh = Mesh()
    fid = b['id']
    if fid not in IDS:
        return mesh
    _roof(mesh, b, z, C, detail)
    # Cap the existing 0.25 m parapet without changing the roof plane or
    # covering the roof validation probes. Stop short of each corner.
    ring = b['polygons'][0][0]
    h = b['form']['height']
    for edge, (a, c) in enumerate(zip(ring, ring[1:])):
        length = math.dist(a, c)
        key = fid, edge
        if length < 4 or key in SHARED or key in PARTIAL or key == ('way/759165562', 0):
            continue
        nx, ny = (a[1] - c[1]) / length, (c[0] - a[0]) / length
        if detail:
            color = 'slate' if fid in NANYUAN or fid in UTILITY else 'stoneCool'
            mesh.box(
                (a[0] + c[0]) / 2,
                (a[1] + c[1]) / 2,
                z + h + 0.845,
                length - 0.52,
                0.396,
                0.09,
                C[color],
                math.atan2(-nx, ny),
                bottom=False,
            )
        if length >= 15 and fid != HALL and (fid not in HOMES or ny > 0.65):
            rim = Wall(mesh, a, (nx, ny), z, C, detail)
            rim.ledge(
                length / 2,
                0.36,
                h - 0.21,
                h - 0.065,
                length - 0.85,
                'white' if fid in HOMES else 'stoneWarm',
            )
    e = b['form']['entrances'][0]
    angle = math.radians(e['bearing'])
    landing = e.get('landingHeight', 0)
    door = Wall(
        mesh, e['center'], (math.sin(angle), math.cos(angle)), z + landing, C, detail
    )
    w = e['width']
    for sign in (-1, 1):
        door.wrap(
            sign * (w / 2 + 0.095),
            0.29,
            0 if landing else 0.22,
            2.60,
            0.19,
            'stoneCool',
        )
        if detail:
            door.panel(sign * 0.115, 0.229, 1.04, 1.53, 0.046, 'white')
            # Triangular brackets meet the original canopy soffit.
            x = sign * (w / 2 + 0.31)
            door.quad(
                'metal',
                (x, 0, 2.24),
                (x, 0, 2.775),
                (x, 1.03, 2.775),
                (x, 0.86, 2.62),
            )
    door.wrap(0, 0.29, 2.60, 2.775, w + 0.38, 'stoneCool')
    door.quad(
        'stoneCool',
        (-w / 2, 0.29, 2.6),
        (w / 2, 0.29, 2.6),
        (w / 2, 0.175, 2.6),
        (-w / 2, 0.175, 2.6),
    )
    door.panel(0, 0.202, 0.22, 2.6, 0.078, 'metal')
    door.panel(0, 0.217, 2.15, 2.23, w, 'metal')
    door.panel(
        0, 1.276, 2.815, 2.975, w + 1.3, 'livingWarm' if b['id'] in HOMES else 'slate'
    )
    return mesh
