"""Photographed portions of west-campus housing. Stations in physics-grade/evidence.

Distances follow the clockwise footprint edges. A row only takes over the
ordinary window slots within its photographed span, counted from edge start.
"""

import math

from humanities_facades import finish


class Front:
    def __init__(self, mesh, face, z, colors, detail, count):
        self.mesh = mesh
        self.C = colors
        self.detail = detail
        self.x, self.y = face['start']
        self.nx, self.ny = face['normal']
        self.angle = math.atan2(-self.nx, self.ny)
        self.z = z
        self.pitch = math.dist(face['start'], face['end']) / count
        self.storey = face['height'] / face['levels']
        self.replaced = set()

    def bays(self, level, start, stop):
        for i in range(start, stop):
            self.replaced.add((level, i))
            yield i, (i + 0.5) * self.pitch

    def box(self, s, out, h, width, depth, height, color):
        self.mesh.box(
            self.x + s * self.ny + out * self.nx,
            self.y - s * self.nx + out * self.ny,
            self.z + h,
            width,
            depth,
            height,
            self.C[color],
            self.angle,
        )

    def grille(self, s, out, h, w, height):
        if not self.detail:
            return

        # Keep the fine bars to one outward-facing strip per member.
        def strip(x, y, z, width, length):
            self.mesh.face(
                [
                    (
                        self.x + u * self.ny + y * self.nx,
                        self.y - u * self.nx + y * self.ny,
                        self.z + v,
                    )
                    for u, v in (
                        (x + width / 2, z - length / 2),
                        (x - width / 2, z - length / 2),
                        (x - width / 2, z + length / 2),
                        (x + width / 2, z + length / 2),
                    )
                ],
                self.C['metal'],
            )

        count = max(3, round(w / 0.27))
        for j in range(count + 1):
            strip(s + w * (j / count - 0.5), out, h, 0.036, height)
        for t in (-0.34, 0.34):
            strip(s, out + 0.012, h + height * t, w + 0.05, 0.04)

    def window(self, s, base, w, *, bars=True, hood=False):
        self.box(s, 0.055, base + 1.72, w, 0.14, 1.72, 'shadeGlass')
        self.box(s, 0.105, base + 0.81, w + 0.18, 0.26, 0.12, 'stoneWarm')
        if hood:
            self.box(s, 0.22, base + 2.66, w + 0.38, 0.51, 0.13, 'stoneCool')
        if self.detail:
            self.box(s, 0.14, base + 1.72, 0.057, 0.06, 1.72, 'white')
            if bars:
                self.grille(s, 0.19, base + 1.72, w, 1.8)

    def balcony(self, s, base, w, depth, color, *, closed, awning=False, solid=False):
        # Slab, solid apron and short returns wrap the open recess.
        if not closed:
            self.box(s, 0.06, base + 1.38, w - 0.46, 0.16, 2.48, 'dark')
        self.box(s, depth / 2, base + 0.08, w + 0.1, depth + 0.12, 0.18, color)
        apron = 0.79 if closed or solid else 0.29
        self.box(s, depth - 0.065, base + 0.15 + apron / 2, w, 0.13, apron, color)
        for side in (-1, 1):
            self.box(
                s + side * (w / 2 - 0.07),
                depth / 2 - 0.055,
                base + 0.54,
                0.14,
                depth - 0.09,
                0.79,
                color,
            )
        self.box(s, depth - 0.06, base + 0.98, w + 0.06, 0.18, 0.1, 'white')
        if closed:
            self.box(
                s, depth / 2 - 0.02, base + 2.1, w - 0.1, depth, 2.18, 'shadeGlass'
            )
            self.grille(s, depth + 0.005, base + 2.1, w - 0.1, 2.2)
            if awning:
                self.box(
                    s,
                    depth / 2 + 0.15,
                    base + 3.22,
                    w + 0.24,
                    depth + 0.37,
                    0.09,
                    'green',
                )
            else:
                self.box(s, depth / 2, base + 3.24, w, depth + 0.05, 0.115, color)
        elif not solid:
            count = round(w / (0.25 if self.detail else 0.7))
            for j in range(1, count):
                self.box(
                    s + w * (j / count - 0.5),
                    depth - 0.06,
                    base + 0.68,
                    0.084,
                    0.095,
                    0.52,
                    'white',
                )

    def vent(self, s, w=0.72):
        self.box(s, 0.04, 1.4, w, 0.1, 0.61, 'dark')
        if self.detail:
            self.box(s, 0.10, 1.4, w, 0.05, 0.075, 'stone')
            for dx in (-0.18, 0.18):
                self.box(s + dx * w, 0.12, 1.4, 0.065, 0.05, 0.61, 'stone')


# 759345906-4 / -0 / -3. The short blocks have different corner treatments.
def north25(f):
    for level in range(5):
        base = level * f.storey
        f.replaced.update((level, i) for i in range(4))
        f.balcony(
            3.5 * f.pitch,
            base + 0.29,
            3.32,
            1.05,
            'livingWarm',
            closed=level in (0, 1),
            solid=True,
        )
        # The ground row clears the estimated central door and canopy.
        for s in (1.55, 4.2, 6.85, 9.5, 12.15) if level else (1.55, 4.2, 6.1, 12.15):
            f.window(s, base, 1.17, bars=level >= 3, hood=True)


def north27(f):
    for level in range(4):
        for i, s in f.bays(level, 2, 4):
            if i == 3:
                if level:
                    f.balcony(
                        s,
                        level * f.storey,
                        3.5,
                        1.17,
                        'stoneCool',
                        closed=level == 1,
                        solid=True,
                    )
            elif level:
                for offset in (-1.05, 1.05):
                    f.window(s + offset, level * f.storey, 1.25, bars=False, hood=True)
            else:
                f.vent(s - 0.32)
                f.vent(s + 1.4, 0.48)


def north30(f):
    for level in range(3):
        for i, s in f.bays(level, 0, 1):
            if level:
                f.balcony(s, level * f.storey, 3.82, 1.26, 'pink', closed=level == 2)
            else:
                f.box(s, 0.055, 1.19, 1.22, 0.14, 2.38, 'wood')


def north30_end(f):
    for level in range(4):
        for i, s in f.bays(level, 0, 2):
            if i == 1:
                if level:
                    f.window(s, level * f.storey, 1.6, hood=True)
                else:
                    f.vent(s)


# 759345908-3. Low tiled hoods below the screened west bays of 21.
def north21(f):
    for level in range(3):
        for i, s in f.bays(level, 6, 11):
            if level:
                f.balcony(
                    s,
                    level * f.storey,
                    3.66,
                    0.93,
                    'stoneCool',
                    closed=level == 2 or i == 7,
                )
            else:
                f.box(s, 0.61, 3.05, f.pitch - 0.03, 1.3, 0.13, 'slate')
                if i == 10:
                    f.box(s, 0.06, 1.28, 1.35, 0.15, 2.56, 'wood')
                else:
                    f.window(s, 0, 2.44)


# 759345911-3 looking west. The opposite side has flush barred windows.
def north33(f):
    for level in range(4):
        for i, s in f.bays(level, 6, 15):
            if not level:
                if i % 3 != 1:
                    f.vent(s)
            elif i in (7, 10, 13):
                f.balcony(
                    s,
                    level * f.storey,
                    4.75,
                    1.18,
                    'pink',
                    closed=(level, i) not in ((2, 7), (3, 10)),
                )
            else:
                f.window(s, level * f.storey, 2.42 if i % 3 else 1.86, hood=True)


def north34(f):
    for level in range(4):
        for i, s in f.bays(level, 2, 10):
            if level:
                f.window(s, level * f.storey, 2.7 if i % 3 else 1.38, hood=True)
            else:
                f.vent(s, 0.92 if i % 2 else 0.65)


# 759345924-3 / -0 and 759150549-2. Leave a gap at the estimated entries.
def garages(f, start, stop, wide, entries=()):
    finish(f.C, 'westHousingDoor', (0.032, 0.086, 0.145), 0.64)
    for level in range(4):
        for i, s in f.bays(level, start, stop):
            if level:
                if i in wide:
                    f.balcony(s, level * f.storey, 3.78, 0.82, 'white', closed=True)
                else:
                    f.window(s, level * f.storey, 2.16)
                continue
            if i in entries:
                continue
            f.box(s, 0.042, 1.53, f.pitch - 0.01, 0.13, 3.12, 'slate')
            f.box(s, 0.16, 3.09, f.pitch - 0.015, 0.42, 0.16, 'white')
            double = i in wide
            f.box(
                s, 0.138, 1.32, 3.18 if double else 1.66, 0.09, 2.64, 'westHousingDoor'
            )
            if f.detail:
                for dx in (-0.68, 0.68) if double else (0,):
                    f.box(s + dx, 0.19, 1.92, 0.65, 0.05, 0.63, 'dark')
                    f.grille(s + dx, 0.22, 1.92, 0.65, 0.63)


def north1(f):
    garages(f, 0, 11, (1, 2, 5, 8, 9))


def north1_street(f):
    garages(f, 1, 9, (2, 3, 5, 7, 8), (6,))


def north2(f):
    garages(f, 7, 13, (7, 8, 11))


# 759345926-3: 1B's first stacks east of the gap, green hoods on the cages.
def north1b(f):
    for level in range(1, 5):
        for i, s in f.bays(level, 9, 13):
            if i in (9, 11):
                f.balcony(
                    s,
                    level * f.storey,
                    5.42,
                    1.35,
                    'white',
                    closed=True,
                    awning=level in (2, 4),
                )
            else:
                f.window(s, level * f.storey, 2.08, hood=True)


# 759345905-4: the blue 1B plate sits on the blank half above a grey base.
def north1b_end(f):
    f.replaced.update(((0, 1), (0, 2), (1, 2)))
    f.box(2 * f.pitch, 0.04, 1.14, 2 * f.pitch, 0.12, 2.34, 'slate')
    f.box(2 * f.pitch, 0.09, 2.36, 2 * f.pitch, 0.22, 0.12, 'white')
    f.box(2.45 * f.pitch, 0.045, 2.93, 0.96, 0.11, 0.44, 'shadeGlass')
    if f.detail:
        for j in range(1, 7):
            f.box(2 * f.pitch, 0.104, 0.33 * j, 2 * f.pitch, 0.018, 0.019, 'metal')


# 759150549-1. Continuous cages on projecting aprons, solid eastern return.
def east12(f):
    for level in range(4):
        for i, s in f.bays(level, 0, 4):
            if level and i in (1, 3):
                f.balcony(s, level * f.storey, 4.74, 1.23, 'livingWarm', closed=True)
            elif level:
                f.window(s, level * f.storey, 2.55)
            elif i == 0:
                f.box(s, 0.07, 1.16, 1.28, 0.16, 2.32, 'slate')


# 759494056-0: the signed east return only, below the tree canopy.
def east1(f):
    for level in (0, 1):
        f.replaced.add((level, 0))
    f.box(f.pitch / 2, 0.035, 0.24, f.pitch, 0.11, 0.5, 'slate')
    f.box(f.pitch * 0.63, 0.047, 2.57, 0.93, 0.12, 0.41, 'shadeGlass')
    if f.detail:
        f.box(f.pitch * 0.63, 0.116, 2.55, 0.054, 0.03, 0.25, 'white')


FRONTS = {
    ('way/759348009', 2): north25,
    ('way/759348010', 3): north27,
    ('way/759348014', 1): north30,
    ('way/759348014', 0): north30_end,
    ('way/759494023', 1): north21,
    ('way/759494024', 1): north33,
    ('way/759494027', 3): north34,
    ('way/759494049', 3): north1,
    ('way/759494049', 1): north1_street,
    ('way/759494050', 1): north1b,
    ('way/759494050', 0): north1b_end,
    ('way/759494051', 3): north2,
    ('way/759494063', 1): east12,
    ('way/759494064', 11): east1,
}


def add_front(fid, edge, mesh, face, z, colors, detail, count):
    build = FRONTS.get((fid, edge))
    if not build:
        return ()
    front = Front(mesh, face, z, colors, detail, count)
    build(front)
    return front.replaced
