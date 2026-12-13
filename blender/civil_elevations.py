"""Street-facing openings of the civil college, in metres along catalogue edges."""

import math

from facade_bands import frame
from geometry import Mesh


class Elevation:
    def __init__(self, mesh, facade, z, colors, detail):
        self.facade = facade
        self.mesh, self.z, self.colors, self.detail = mesh, z, colors, detail
        self.length, u, n, self.angle, self.point = frame(facade)
        self.direction = 1 if u[0] * n[1] > u[1] * n[0] else -1

    def at(self, s, h, out):
        return (*self.point(s / self.length, out), self.z + h)

    def box(self, s, h, out, w, height, depth, finish):
        self.mesh.box(
            *self.at(s, h, out), w, depth, height, self.colors[finish], self.angle
        )

    def strip(self, s, h, out, w, height, finish):
        # The court return runs opposite the outer ring.
        self.mesh.face(
            [
                self.at(s + self.direction * u * w / 2, h + v * height / 2, out)
                for u, v in ((-1, -1), (-1, 1), (1, 1), (1, -1))
            ],
            self.colors[finish],
        )

    def light(self, s, h, w, height, panes=2, bars=0):
        self.strip(s, h, 0.14, w, height, 'shadeGlass' if bars else 'glass')
        if not self.detail:
            return
        self.box(s, h, 0.044, w + 0.16, height + 0.16, 0.12, 'gateTrim')
        self.box(s, h - height / 2 - 0.055, 0.13, w + 0.26, 0.11, 0.32, 'stoneCool')
        for i in range(panes + 1):
            self.strip(s + w * (i / panes - 0.5), h, 0.16, 0.064, height, 'huicuiFrame')
        self.strip(s, h + height * 0.22, 0.18, w, 0.065, 'huicuiFrame')
        if bars:
            for i in range(1, bars):
                self.strip(s + w * (i / bars - 0.5), h, 0.205, 0.033, height, 'metal')
            self.box(s, h - height * 0.19, 0.163, w + 0.09, 0.043, 0.14, 'metal')

    def hood(self, s, h, w):
        self.box(s, h, 0.32, w, 0.14, 0.72, 'gateStone')
        if self.detail:
            for side in (-1, 1):
                self.box(
                    s + side * (w / 2 - 0.055),
                    h - 0.42,
                    0.31,
                    0.11,
                    0.70,
                    0.67,
                    'gateTrim',
                )

    def pipe(self, s, h):
        if self.detail:
            self.mesh.cylinder(
                *self.at(s, h / 2 + 0.13, 0.115),
                0.072,
                h - 0.26,
                self.colors['stoneCool'],
                8,
            )
            for level in range(1, int(h), 3):
                self.box(s, level, 0.095, 0.19, 0.072, 0.24, 'courtMetal')

    def unit(self, s, h):
        if not self.detail:
            return
        self.box(s, h, 0.25, 0.91, 0.61, 0.46, 'stoneCool')
        self.box(s, h - 0.34, 0.28, 0.99, 0.075, 0.58, 'courtMetal')
        self.mesh.face(
            [
                self.at(
                    s - 0.11 + self.direction * 0.238 * math.cos(a),
                    h + 0.238 * math.sin(a),
                    0.50,
                )
                for a in (-math.tau * i / 12 for i in range(12))
            ],
            self.colors['huicuiFrame'],
        )
        for dh in (-0.11, 0, 0.11):
            self.strip(s - 0.11, h + dh, 0.52, 0.45, 0.033, 'metal')


def east_link(w):
    # Facing west at heading 277: paired slots in a stone plinth, four
    # barred high lights, and an uninterrupted white spandrel between.
    length = w.length
    w.box(length / 2, 1.84, 0.017, length, 3.68, 0.085, 'huicuiWall')
    w.box(length / 2, 7.24, 0.016, length, 7.12, 0.078, 'white')
    w.box(length / 2, 3.73, 0.16, length, 0.24, 0.39, 'white')
    for s in (4.2, 6.52, 7.82, 10.15, 11.45, 13.78):
        w.light(s, 1.99, 0.91, 2.35, 1)
    for s in (3.25, 6.74, 10.23, 13.72):
        w.light(s, 8.14, 1.42, 2.08, bars=9)
    for s in (1.34, 4.94, 8.47):
        w.box(s, 8.79, 0.39, 1.10, 0.65, 0.84, 'huicuiWall')
        w.strip(s, 8.79, 0.83, 0.86, 0.40, 'huicuiFrame')
    w.unit(13.98, 6.68)
    w.pipe(length - 0.33, 10.8)


def west_annex(w):
    # Low workshop glazing below the solid flank of the stepped roof.
    w.box(w.length / 2, 5.43, 0.012, w.length, 10.74, 0.074, 'white')
    w.box(w.length / 2, 3.61, 0.20, w.length, 0.32, 0.49, 'gateTrim')
    for i in range(6):
        s = (i + 0.5) * w.length / 6
        w.light(s, 2.16 if i else 2.54, 3.86, 2.27 if i else 1.32, 4, 18)
    for i in range(1, 6):
        s = i * w.length / 6
        w.pipe(s, 10.9)
        if w.detail:
            w.mesh.line(
                w.at(s, 10.73, 0.115),
                w.at(0.72 + i * 5.4, 11.56, 0.16),
                0.072,
                w.colors['stoneCool'],
            )
    w.unit(5.56, 0.56)
    w.unit(10.38, 0.56)
    # The oblique street view resolves five teeth along the narrow west
    # range. Keep the hall's independent gable and the flat roof below.
    for i in range(5):
        s = 1.3 + i * 5.4
        profile = [(s, 10.76), (s + 5.1, 10.76), (s + 5.1, 12.72), (s, 11.26)]
        west, east = [[w.at(t, h, d) for t, h in profile] for d in (0.18, -3.12)]
        w.mesh.face(west[::-1], w.colors['white'])
        w.mesh.face(east, w.colors['stone'])
        for j, finish in ((1, 'gateTrim'), (2, 'paleRoof'), (3, 'stone')):
            k = (j + 1) % 4
            w.mesh.face([west[j], west[k], east[k], east[j]], w.colors[finish])
        w.box(s + 5.13, 11.81, -1.46, 0.12, 0.91, 2.84, 'shadeGlass')
        w.box(s + 5.28, 12.56, -1.47, 0.52, 0.22, 3.28, 'gateTrim')


def northwest(w):
    # North road, heading 163. The west end has two different shopfronts,
    # a striped awning and a separate narrow door beside the service lane.
    for s in (1.4, 5.9, 8.44, 10.98, 13.28):
        w.light(s, 9.18, 1.32, 1.78, 2, 7 if s < 6 else 0)
        w.hood(s, 10.13, 1.72)
    w.box(12.03, 5.51, 0.02, 4.86, 3.13, 0.09, 'gateJoint')
    w.box(12.03, 4.18, 0.16, 4.86, 0.43, 0.40, 'huicuiWall')
    w.light(11.18, 5.43, 1.94, 1.95, 2, 10)
    for s in (1.4, 3.93, 6.46, 8.72):
        w.light(s, 5.58, 1.26, 1.84, 2, 7)
        w.hood(s, 6.57, 1.65)
    for s in (1.06, 12.96):
        w.box(s, 1.37, 0.06, 1.34, 2.74, 0.18, 'wood' if s < 2 else 'dark')
        w.strip(s, 1.76, 0.18, 1.02, 1.42, 'huicuiFrame')
    for s in (5.77, 10.75):
        w.light(s, 1.92, 1.89, 1.92, 2, 10)
    w.box(11.94, 3.15, 0.61, 5.09, 0.21, 1.36, 'wood')
    w.box(5.76, 3.23, 0.53, 6.92, 0.21, 1.18, 'leaf2')
    if w.detail:
        for i in range(17):
            w.box(2.56 + i * 0.4, 3.24, 0.55, 0.12, 0.237, 1.2, 'stoneWarm')
    for s, h in (
        (2.96, 2.46),
        (8.06, 2.46),
        (9.01, 7.55),
        (7.87, 7.55),
        (5.02, 7.45),
        (4.80, 8.22),
    ):
        w.unit(s, h)
    w.pipe(0.22, 10.65)


def west_end(w):
    # The main end wall is blind in the south-west oblique.
    w.box(w.length / 2, 13.22, 0.017, w.length, 26.36, 0.09, 'white')
    w.box(w.length / 2, 26.25, 0.17, w.length, 0.31, 0.4, 'gateTrim')
    if w.detail:
        for i in range(1, 8):
            w.strip(w.length / 2, 3.3 * i, 0.095, w.length, 0.058, 'gateJoint')
        w.pipe(w.length - 0.26, 26.11)


def rear_bays(w):
    # The north oblique separates a narrow stack from broad divided lights.
    w.box(w.length / 2, 13.21, 0.014, w.length, 26.34, 0.076, 'white')
    for level in range(8):
        h = 3.3 * level
        w.light(1.54, h + 1.79, 1.23, 1.97)
        for s in (4.42, 8.91, 13.39):
            w.light(s, h + 1.8, 3.96, 1.92, 4)
        w.box(9.25, h + 2.94, 0.19, 13.98, 0.22, 0.46, 'gateTrim')
    w.pipe(w.length - 0.24, 26.1)


def east_tower(w):
    # The tapered screen hides the south side of this stack at street level.
    for level in range(8):
        h = level * 3.3
        w.light(2.07, h + 1.72, 1.65, 1.78, 2, 9)
        w.hood(2.07, h + 2.65, 2.02)
        w.box(2.07, h + 2.36, 0.61, 2, 0.49, 0.16, 'huicuiWall')
        w.strip(2.07, h + 2.36, 0.71, 1.78, 0.29, 'huicuiFrame')
    w.box(2.29, 3.77, 0.44, 4.57, 0.67, 0.96, 'white')
    w.pipe(0.36, 25.9)
    w.unit(0.83, 4.5)
    w.box(6.83, 0.34, 0.103, 6.36, 0.58, 0.10, 'huicuiFrame')


def court_return(w):
    # Edge starts in the court and ends behind the narrowed west link.
    # Only the westernmost 8.93 m are still masked by its roof.
    w.box(w.length / 2, 13.21, 0.013, w.length, 26.34, 0.08, 'white')
    for level in range(8):
        h = level * 3.3
        w.light(1.28, h + 1.85, 1.06, 1.74)
        w.light(5.35, h + 1.82, 4.58, 1.86, 4)
        w.box(5.35, h + 2.87, 0.15, 4.98, 0.19, 0.38, 'white')
        if level >= 4:
            w.light(12.88, h + 1.87, 2.93, 1.71, 3)
            w.light(17.71, h + 1.87, 2.69, 1.71, 3)
    w.pipe(9.82, 26.35)


def lane_lights(w):
    # The lane is obscured. Retain the three mapped bays and vary their
    # detailing between the taller link and the institute's tiled wing.
    link = w.facade['part'] == 'west-connector'
    levels = int(w.facade['levels'])
    storey = w.facade['height'] / levels
    w.box(w.length / 2, levels * storey - 0.18, 0.16, w.length, 0.28, 0.43, 'gateTrim')
    for i in range(3):
        s = w.length * (i + 0.5) / 3
        for level in range(levels):
            h = storey * level
            w.light(
                s,
                h + storey * 0.56,
                3.54 if link else 2.1,
                1.84,
                3 if link else 2,
                8 if level == 0 else 0,
            )
            if not link and level:
                w.hood(s, h + 3.04, 2.48)
        if link:
            w.box(s + 2.39, 6.54, 0.13, 0.22, 12.83, 0.34, 'white')
    w.pipe(0.29, levels * storey - 0.2)


def frontage(f):
    return f['part'], f.get('adjacentPart', f['edge'])


REPLACEMENTS = {
    ('south-main', 'west-connector'): court_return,
    ('west-connector', 8): lane_lights,
    ('north-rear', 10): lane_lights,
    ('south-main', 7): rear_bays,
    ('south-main', 16): east_tower,
    ('southwest-annex', 6): west_annex,
    ('south-main', 6): west_end,
    ('north-rear', 11): northwest,
    ('east-connector', 16): east_link,
}


def civil_elevations(b, z, C, detail):
    mesh = Mesh()
    for f in b['form']['facades']:
        key = frontage(f)
        if key in REPLACEMENTS:
            REPLACEMENTS[key](Elevation(mesh, f, z, C, detail))
    return mesh
