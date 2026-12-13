"""Yulin Hall. South elevation from the GXU gallery and the two south-road panoramas."""

import math
from copy import deepcopy

from facade_bands import frame
from geometry import Mesh
from humanities_facades import finish
from south_gate import inscription


def prepare(building, colors):
    # Both LODs use the same catalogue. Modify only this invocation's facade rules.
    form = deepcopy(building['form'])
    c = dict(colors)
    c['pink'] = finish(colors, 'yulinPaleRender', (0.70, 0.62, 0.58), 0.84)
    c['glass'] = finish(colors, 'yulinGreyGlass', (0.16, 0.175, 0.17), 0.30, 0.23)
    c['base'] = finish(colors, 'yulinGraphiteTile', (0.078, 0.081, 0.084), 0.77)
    c['metal'] = finish(colors, 'yulinBronze', (0.45, 0.30, 0.13), 0.39, 0.55)
    c['trim'] = finish(colors, 'yulinGreyTrim', (0.34, 0.32, 0.30), 0.69)
    for f in form['facades']:
        if f['ring'] or f['edge'] not in range(1, 9):
            continue
        r = f['rule']
        r['wallFinish'] = 'pink'
        r['windows'] = False
        r.pop('windowBands', None)
        if 'openCorridor' in r:
            # Keep the recessed slab and side returns. Jambs follow the door
            # positions in the photographs, not an evenly spaced colonnade.
            corridor = r['openCorridor']
            corridor.pop('piers')
            corridor['openings'] = []
        if f['edge'] == 4:
            panel = r['panels'][0]
            opening = panel['openings'][0]
            ring = f['roundWindowWalls'][panel['id']]['rings'][1]
            cx = math.dist(f['start'], f['end']) * (opening['t'] - panel['from'])
            cy = opening['height'] - panel['bottom']
            scale = 0.84 / opening['radius']
            ring[:] = [[cx + (x - cx) * scale, cy + (y - cy) * scale] for x, y in ring]
            opening['radius'] = 0.84
    return {**building, 'form': form}, c


class Elevation:
    def __init__(self, mesh, facade, z, colors, detail):
        self.mesh = mesh
        self.length, _, _, self.angle, self.point = frame(facade)
        self.z, self.c, self.detail = z, colors, detail

    def box(self, x, depth, h, w, d, height, color):
        xy = self.point(x / self.length, depth)
        self.mesh.box(*xy, self.z + h, w, d, height, self.c[color], self.angle)

    def vertex(self, x, depth, h):
        return (*self.point(x / self.length, depth), self.z + h)

    def panel(self, x, depth, h, w, height, color):
        # The exterior ring is clockwise, so the outside is to the left.
        self.mesh.face(
            [
                self.vertex(x + dx, depth, h + dh)
                for dx, dh in (
                    (w / 2, -height / 2),
                    (-w / 2, -height / 2),
                    (-w / 2, height / 2),
                    (w / 2, height / 2),
                )
            ],
            self.c[color],
        )

    def window(self, x, h, w, height, panes, *, depth=0, grille=False):
        self.panel(x, depth + 0.046, h, w, height, 'glass')
        if not self.detail:
            return
        self.box(x, depth + 0.07, h - height / 2, w + 0.12, 0.18, 0.075, 'white')
        for i in range(panes + 1):
            self.panel(
                x + w * (i / panes - 0.5), depth + 0.070, h, 0.052, height, 'white'
            )
        self.panel(x, depth + 0.076, h + height * 0.27, w, 0.052, 'white')
        if grille:
            bars = max(2, round(w / 0.21))
            for i in range(1, bars):
                self.panel(
                    x + w * (i / bars - 0.5), depth + 0.10, h, 0.024, height, 'trim'
                )
            self.panel(x, depth + 0.11, h, w, 0.035, 'trim')

    def arc(self, x, h, rx, ry, width, start, end, color):
        segments = 32 if self.detail else 16
        for i in range(segments):
            a = start + (end - start) * i / segments
            b = start + (end - start) * (i + 1) / segments

            def at(theta, border, d):
                return self.vertex(
                    x + (rx + border) * math.cos(theta),
                    d,
                    h + (ry + border) * math.sin(theta),
                )

            outer_a, outer_b = at(a, width, 0.25), at(b, width, 0.25)
            self.mesh.face(
                [outer_a, at(a, 0, 0.25), at(b, 0, 0.25), outer_b], self.c[color]
            )
            self.mesh.face(
                [outer_b, at(b, width, 0.08), at(a, width, 0.08), outer_a],
                self.c[color],
            )

    def fan(self, x, h, twin=False):
        height = 0.99 if twin else 0.57
        self.box(x, 0.31, h, 0.81, 0.48, height, 'white')
        for dz in (-0.235, 0.235) if twin else (0,):
            self.mesh.face(
                [
                    self.vertex(
                        x + 0.195 * math.cos(t), 0.557, h + dz + 0.195 * math.sin(t)
                    )
                    for t in (-math.tau * i / 12 for i in range(12))
                ],
                self.c['trim'],
            )
        self.box(x, 0.31, h - height / 2 - 0.045, 0.96, 0.60, 0.075, 'trim')


def entrance(e, center, corridor):
    rear = -corridor['depth']
    clear = 4.75
    e.panel(
        e.length / 2,
        rear + 0.018,
        1.56,
        e.length - 2 * corridor['endInset'],
        3.12,
        'base',
    )
    for side in (-1, 1):
        e.box(
            center + side * (clear / 2 + 0.43),
            rear / 2,
            1.56,
            0.84,
            -rear,
            3.12,
            'base',
        )
    # Two runs of glass doors share a fanlight and a mid-height push rail.
    e.box(center, rear + 0.085, 1.62, clear, 0.115, 2.70, 'dark')
    if e.detail:
        for i in range(4):
            x = center + clear * ((i + 0.5) / 4 - 0.5)
            e.panel(x, rear + 0.151, 1.44, clear / 4 - 0.075, 2.20, 'glass')
            e.panel(x, rear + 0.165, 1.36, clear / 4 - 0.075, 0.085, 'metal')
            e.panel(x, rear + 0.151, 2.77, clear / 4 - 0.075, 0.28, 'glass')
    for i in range(2):
        back, front = (rear + 0.02, 0.05) if i == 0 else (0.05, 0.39)
        top = 0.28 - 0.14 * i
        e.box(
            center,
            (front + back) / 2,
            (top - 0.16) / 2,
            clear + 1.0,
            front - back,
            top + 0.16,
            'trim',
        )
    # Recessed barred windows, individually visible on either side of both doors.
    for t in (0.082, 0.215, 0.355, 0.505, 0.64, 0.78, 0.915):
        x = t * e.length
        if abs(x - center) > clear / 2 + 1.84:
            e.window(x, 1.69, 1.82, 1.37, 2, depth=rear, grille=True)


def wing(e, west, corridor):
    # The short arched bays alternate with a long rectangular ribbon and
    # the bay next to the central block. Distances run from the outside end.
    def along(t):
        return (1 - t if west else t) * e.length

    for lo, hi, panes, arched in [
        (0, 0.205, 6, True),
        (0.205, 0.62, 13, False),
        (0.62, 0.835, 6, True),
        (0.835, 1, 5, False),
    ]:
        x = along((lo + hi) / 2)
        w = (hi - lo) * e.length - 0.62
        for floor in range(1, 6):
            e.window(
                x, (floor + 0.55) * 3.3, w, 1.72, panes, grille=not west and floor == 1
            )
        if arched:
            for at in (lo, hi):
                e.box(along(at), 0.13, 11.82, 0.35, 0.32, 17.04, 'pink')
            e.box(x, 0.115, 19.97, w + 0.54, 0.28, 0.44, 'pink')
            e.box(x, 0.22, 20.12, w + 0.49, 0.32, 0.13, 'trim')
            e.arc(x, 18.09, w * 0.52, 0.88, 0.105, 0.22, math.pi - 0.22, 'trim')
    entrance(e, along(0.695 if west else 0.655), corridor)
    if west and e.detail:
        for floor, stations in [(5, (0.35, 0.40, 0.53, 0.73)), (4, (0.36, 0.405))]:
            for t in stations:
                e.fan(along(t), floor * 3.3 + 0.62)


def center(e):
    mid, width = e.length / 2, e.length
    # Continuous central face with a horizontal crown; the concentric oculus
    # and shallow arch are independent from the straight cornice above them.
    # Carry the oculus surround flush across the front, including the flanks;
    # the resolved round window supplies the material around the aperture.
    for x in (width * 0.14, width * 0.86):
        e.box(x, 0.074, 18.325, width * 0.28, 0.152, 2.65, 'pink')
    e.box(mid, 0.074, 10.15, width, 0.152, 13.70, 'pink')
    e.box(mid, 0.074, 19.725, width, 0.152, 0.15, 'pink')
    e.box(mid, -0.37, 20.74, width, 1.04, 1.9, 'pink')
    e.box(mid, 0.069, 1.40, width, 0.16, 3.8, 'trim')
    for x in (0.11, 0.37, 0.63, 0.89):
        e.window(x * width, 1.72, 2.05, 1.69, 2, depth=0.15, grille=True)
    for h, w, d in ((21.70, width + 0.32, 0.46), (21.40, width + 0.17, 0.32)):
        e.box(mid, 0.02, h, w, d, 0.13, 'trim')
    for x in (width * 0.13, width * 0.87):
        for h in (18.92, 20.18):
            e.box(x, 0.10, h, width * 0.26, 0.34, 0.16, 'trim')
    for x in (width * 0.13, width * 0.87):
        for floor in range(1, 6):
            e.window(
                x, (floor + 0.53) * 3.3, 1.95, 1.68, 2, depth=0.15, grille=floor < 2
            )
    for floor in range(1, 5):
        e.window(
            mid,
            (floor + 0.53) * 3.3,
            width * 0.427,
            1.74,
            6,
            depth=0.15,
            grille=floor < 2,
        )
    # The two square lights flanking the oculus are lower than the circular head.
    for x in (mid - 2.50, mid + 2.50):
        e.window(x, 17.60, 1.40, 1.32, 1, depth=0.15)
    e.arc(mid, 18.10, 0.84, 0.84, 0.105, 0, math.tau, 'trim')
    e.panel(mid, 0.10, 18.10, 0.065, 1.65, 'white')
    e.arc(mid, 18.50, 4.15, 1.72, 0.16, 0.10 * math.pi, 0.90 * math.pi, 'trim')
    if e.detail:
        e.fan(mid + 2.82, 13.62)
        e.fan(mid + 0.03, 13.55, twin=True)
    # Individual glyph placement reproduces the broad spacing below the lights.
    for i, char in enumerate('育林楼'):
        x, y = e.point((mid + (1 - i) * 2.3) / width, 0.21)
        e.mesh.extend(
            inscription(
                char,
                x,
                y,
                e.z + 16.40,
                1.08,
                1.07,
                e.c['metal'],
                False,
                flat=True,
                curve_resolution=2,
            )
        )


def west_end(e):
    length = e.length
    e.box(length / 2, 0.035, 1.40, length, 0.12, 3.8, 'trim')
    # Blank north bay, recessed paired windows, gold name wall and narrow stair lights.
    for lo, hi in ((0.0, 0.10), (0.195, 0.405), (0.685, 1.0)):
        x, w = (lo + hi) * length / 2, (hi - lo) * length
        e.box(x, 0.115, 11.61, w, 0.25, 16.62, 'pink')
        e.box(x, 0.075, 19.94, w + 0.09, 0.37, 0.20, 'trim')
    e.box(length * 0.146, 0.025, 11.45, length * 0.092, 0.08, 16.3, 'trim')
    for floor in range(1, 6):
        h = (floor + 0.54) * 3.3
        for t in (0.476, 0.612):
            e.window(t * length, h, 1.88, 1.53, 2)
        e.window(length * 0.146, h, 1.30, 1.28, 2, depth=0.07)
    e.box(length / 2, 0.12, 3.37, length, 0.36, 0.16, 'trim')
    door = length * 0.47
    e.box(door, 0.12, 1.31, 2.06, 0.075, 2.42, 'dark')
    e.window(length * 0.61, 1.86, 1.68, 1.80, 2, depth=0.115, grille=True)
    if e.detail:
        # Accordion grille visible across the closed side door.
        for i in range(10):
            x = door - 0.97 + i * 0.194
            for j in range(4):
                h = 0.17 + j * 0.56
                for a, b in ((x, x + 0.194), (x + 0.194, x)):
                    e.mesh.line(
                        e.vertex(a, 0.171, h),
                        e.vertex(b, 0.171, h + 0.56),
                        0.018,
                        e.c['metal'],
                        4,
                    )
    # The grade along this gable is 0.20–0.22 m below the adopted datum.
    # Bridge it with the photographed two risers, with both bases bedded.
    for depth, height in ((0.29, 0.10), (0.63, -0.05)):
        e.box(door, depth, (height - 0.28) / 2, 2.48, 0.34, height + 0.28, 'trim')
    for i, char in enumerate('法学院'):
        x, y = e.point(0.300, 0.27)
        label = inscription(
            char,
            x,
            y,
            e.z + 14.8 - i * 3.22,
            1.36,
            1.44,
            e.c['metal'],
            False,
            flat=True,
            curve_resolution=2,
        )
        label.rotate_z(x, y, e.angle - math.pi)
        e.mesh.extend(label)


def east_end(e):
    length = e.length
    e.box(length / 2, 0.037, 1.40, length, 0.12, 3.80, 'trim')
    e.box(length / 2, 0.10, 3.36, length, 0.31, 0.14, 'white')
    for t in (0.135, 0.868):
        e.box(t * length, 0.03, 11.48, 1.62, 0.10, 16.20, 'white')
        for floor in range(1, 6):
            e.window(
                t * length,
                (floor + 0.56) * 3.3,
                1.48,
                1.64,
                2,
                depth=0.085,
                grille=floor < 3,
            )
        for offset in (-0.12, 0.12):
            e.box((t + offset) * length, 0.10, 11.64, 0.25, 0.28, 16.68, 'white')
        e.box(t * length, 0.075, 19.94, length * 0.24, 0.32, 0.22, 'trim')
    for t in (0.30, 0.418, 0.582, 0.70):
        for floor in range(6):
            e.window(
                t * length,
                (floor + 0.56) * 3.3,
                1.82,
                1.75,
                2,
                depth=0.115 if floor == 0 else 0,
                grille=floor < 2,
            )
    if e.detail:
        for t, floor in ((0.868, 4), (0.868, 3), (0.70, 4)):
            e.fan(t * length, floor * 3.3 + 0.64)


def northwest_return(e):
    # The north face of the west wing is visible beyond the teaching block.
    # Two columns at the west end have smaller square lights.
    e.box(e.length / 2, 0.033, 1.40, e.length, 0.10, 3.8, 'trim')
    count = int(e.length / 4)
    for bay in range(count):
        small = bay < 2
        for floor in range(6):
            e.window(
                (bay + 0.5) * e.length / count,
                (floor + 0.55) * 3.3,
                1.38 if small else 1.90,
                1.03 if small else 1.64,
                2,
                depth=0.09 if floor == 0 else 0,
                grille=floor == 0,
            )
    if e.detail:
        for bay, floor in ((2, 2), (2, 3), (4, 2), (4, 4)):
            e.fan((bay + 0.5) * e.length / count, floor * 3.3 + 0.65)


def yulin_front(building, z, colors, detail):
    mesh = Mesh()
    builders = {1: east_end, 4: center, 7: west_end, 8: northwest_return}
    for facade in building['form']['facades']:
        if facade['ring']:
            continue
        edge = facade['edge']
        e = Elevation(mesh, facade, z, colors, detail)
        if edge in builders:
            builders[edge](e)
        elif edge in (2, 6):
            wing(e, edge == 6, facade['rule']['openCorridor'])
    return mesh
