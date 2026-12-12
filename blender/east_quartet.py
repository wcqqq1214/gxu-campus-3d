"""New East Garden. Street views in the lanes and Esri roof outlines.

The ring runs clockwise. Read each elevation left to right from outside.
Keep the catalogue slab datum even where the photographs show taller bays.
"""

import math

from mathutils import Vector
from mathutils.geometry import tessellate_polygon

from campus_offices.masonry import Wall
from geometry import Mesh, material

FINS, COURT, HALL, GALLERY = ('way/15014609' + n for n in ('48', '49', '46', '45'))
IDS = frozenset((FINS, COURT, HALL, GALLERY))

# Door and landing share a datum. The south road and north lawn crest at
# +0.187 and +0.152 m respectively, relative to their building origins.
_ENTRY = {FINS: 0.24, COURT: 0.075, HALL: 0.22, GALLERY: 0.075}


def _finishes(colors):
    palette = {}
    for key, rgb in {
        'tile': 'e4e3dc',
        'cream': 'd9cbb1',
        'sand': 'c5a786',
        'rose': 'bd816d',
        'stone': 'a9a092',
        'red': '844a3b',
        'reveal': '999789',
        'glass': '435457',
        'shade': '2d3838',
        'jade': '57968c',
        'frame': 'c4c5b9',
        'iron': '757870',
        'roof': '726f65',
        'mint': '72937f',
    }.items():
        name = 'East garden ' + key
        if name not in colors:
            linear = [
                ((int(rgb[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4
                for i in (0, 2, 4)
            ]
            colors[name] = material(
                name, linear, 0.33 if key in ('glass', 'jade', 'shade') else 0.85
            )
        palette[key] = colors[name]
    return palette


class Elevation(Wall):
    def __init__(self, a, b, z, palette, detail):
        length = math.dist(a, b)
        super().__init__(
            Mesh(), a, b, ((b[1] - a[1]) / length, (a[0] - b[0]) / length), z, palette
        )
        self.detail = detail

    def recess(self, l, r, b, t, depth, start=0, trim='reveal', *, soffit=True):
        rim = [(l, start, b), (r, start, b), (r, start, t), (l, start, t)]
        back = [(x, depth, h) for x, _, h in rim]
        for i in range(4 if soffit else 3):
            self.face([rim[i - 1], rim[i], back[i], back[i - 1]], trim)

    def glass(
        self, l, r, b, t, d, n, *, color='glass', bar='frame', transom=0.74, door=False
    ):
        """Shared glazing plane, with the transom forward of the vertical bars."""
        self.panel(l, r, b, t, d, color)
        for i in range(1, n):
            u = l + (r - l) * i / n
            self.panel(u - 0.032, u + 0.032, b, t, d - 0.044, bar)
        if self.detail or door:
            y = b + transom * (t - b)
            self.panel(l, r, y - 0.036, y + 0.036, d - 0.088, bar)
        if door:
            u = (l + r) / 2
            self.panel(u - 0.23, u + 0.23, b + 0.91, b + 0.98, d - 0.101, 'frame')

    def row(
        self,
        l,
        r,
        b,
        t,
        spans,
        finish,
        *,
        d=0,
        depth=0.22,
        bar='frame',
        door_level=None,
    ):
        """Masonry around a run of openings. Each span has its own sill and head."""
        # Share the sill and head strips when an entire band lines up.
        # Keep every jamb and the full return depth in both representations.
        if spans and all(span[2:4] == spans[0][2:4] for span in spans):
            sill, head = spans[0][2:4]
            self.panel(l, r, b, sill, d, finish)
            self.panel(l, r, head, t, d, finish)
            b, t = sill, head
        x = l
        for a, c, s, h, n in spans:
            self.panel(x, a, b, t, d, finish)
            self.panel(a, c, b, s, d, finish)
            self.panel(a, c, h, t, d, finish)
            self.recess(a, c, s, h, d + depth, d)
            door = s < 0.55 or s == door_level
            self.glass(
                a,
                c,
                s,
                h,
                d + depth,
                n if self.detail else min(n, 2),
                bar=bar,
                door=door,
                color='shade' if door else 'glass',
            )
            x = c
        self.panel(x, r, b, t, d, finish)

    def screen(self, l, r, b, t, cols, rows, trim):
        self.recess(l, r, b, t, 0.36)
        self.panel(l, r, b, t, 0.36, 'shade')
        for i in range(1, cols):
            x = l + (r - l) * i / cols
            self.panel(x - 0.04, x + 0.04, b, t, 0.11, trim)
        for j in range(1, rows):
            y = b + (t - b) * j / rows
            self.panel(l, r, y - 0.045, y + 0.045, 0.055, trim)
        if self.detail:
            for j in range(0, rows, 2):
                y = b + (j + 0.5) * (t - b) / rows
                self.panel(l, r, y - 0.027, y + 0.027, 0.17, 'reveal')

    def stairs(
        self,
        l,
        r,
        depth,
        rise,
        count,
        landing=0.86,
        run=0.32,
        finish='stone',
        *,
        grade=0,
    ):
        # Single folded skin. The cheeks meet each tread along its edge.
        step = (rise - grade) / count
        for i in range(count):
            y = rise - i * step
            front = -landing - i * run
            back = depth if not i else front + run
            self.face(
                [(l, front, y), (r, front, y), (r, back, y), (l, back, y)], finish
            )
            self.panel(l, r, y - step if i < count - 1 else -0.48, y, front, finish)
            for x, a, c in [(l, back, front), (r, front, back)]:
                self.face([(x, a, -0.48), (x, c, -0.48), (x, c, y), (x, a, y)], finish)

    def cooler(self, x, h):
        if self.detail:
            self.box(x, -0.27, h, 0.85, 0.39, 0.55, 'frame')
            self.panel(x - 0.34, x + 0.15, h - 0.2, h + 0.2, -0.49, 'iron')
            for dy in (-0.09, 0.09):
                self.panel(
                    x - 0.34, x + 0.15, h + dy - 0.02, h + dy + 0.02, -0.515, 'frame'
                )
            self.box(x, -0.14, h - 0.29, 0.68, 0.36, 0.08, 'iron')


def _bays(l, r, n, s, h, ratio=0.7, panes=3):
    pitch = (r - l) / n
    return [
        (
            l + (i + 0.5 - ratio / 2) * pitch,
            l + (i + 0.5 + ratio / 2) * pitch,
            s,
            h,
            panes,
        )
        for i in range(n)
    ]


def _gallery(w, l, r, b, t, n, finish):
    """Full-depth walk with a recessed door and sash behind each parapet."""
    w.recess(l, r, b, t, 1.65, trim='stone')
    pitch = (r - l) / n
    for i in range(n):
        x = l + i * pitch
        w.row(
            x,
            x + pitch,
            b,
            t,
            [
                (x + 0.21, x + 1.18, b, b + 2.45, 2),
                (x + 1.46, x + pitch - 0.25, b + 0.86, b + 2.58, 3),
            ],
            finish,
            d=1.65,
            door_level=b,
        )
        if i:
            w.box(x, 0.23, (b + t) / 2, 0.23, 0.54, t - b + 0.06, finish)
    w.box((l + r) / 2, 0.095, b + 0.42, r - l + 0.08, 0.18, 0.88, finish)
    w.box((l + r) / 2, 0.09, b + 0.875, r - l + 0.12, 0.24, 0.09, 'stone')
    w.box((l + r) / 2, 0.10, b + 1.065, r - l + 0.06, 0.06, 0.06, 'iron')
    if w.detail:
        for i in range(n):
            x = l + (i + 0.5) * pitch
            w.box(x, 0.10, b + 0.975, 0.045, 0.045, 0.21, 'iron')


def _fins(w, i, H):
    L = w.length
    # Three tall rows on both faces of the staggered wings. The south run
    # breaks at the stair screen and the junction with the eastern gallery.
    if i in (1, 3, 5):
        right = L - 8.1 if i == 1 else L
        n = {1: 9, 3: 7, 5: 13}[i]
        for k in range(3):
            b = k * H / 3
            spans = _bays(0.28, right - 0.28, n, b + 1.02, b + 4.36, 0.85, 2)
            if i == 1 and not k:
                spans[6] = (spans[6][0], spans[6][1], _ENTRY[FINS], 3.27, 2)
            w.row(0, right, b, b + H / 3, spans, 'cream', bar='iron')
            if w.detail:
                for j, (l, r, sill, _, _) in enumerate(spans):
                    if sill < 0.55:
                        continue
                    w.panel(l, r, sill + 0.58, sill + 0.65, 0.088, 'iron')
                    if i == 1 and k == 1 and j in (1, 3, 6):
                        w.face(
                            [
                                (l, -0.32, sill + 0.16),
                                (r, -0.32, sill + 0.16),
                                (r, 0.08, sill + 0.58),
                                (l, 0.08, sill + 0.58),
                            ],
                            'glass',
                        )
                        w.box(
                            (l + r) / 2, -0.32, sill + 0.15, r - l, 0.06, 0.06, 'frame'
                        )
            if i == 1:
                w.row(
                    right,
                    L - 4.26,
                    b,
                    b + H / 3,
                    [(right + 0.24, L - 4.5, b + 0.96, b + 4.43, 5)],
                    'cream',
                    bar='iron',
                )
        for j in range(n + 1):
            x = 0.28 + j * (right - 0.56) / n
            w.box(
                x,
                -0.19,
                H / 2 + 0.24,
                0.14,
                0.49,
                H - 0.32,
                'stone' if j % 4 else 'cream',
            )
        if i == 1:
            w.panel(L - 4.26, L, 0, 1.15, 0, 'sand')
            w.panel(L - 4.26, L - 4.06, 1.15, H, 0, 'cream')
            w.panel(L - 1.30, L, 1.15, H, 0, 'cream')
            w.panel(L - 4.06, L - 1.30, H - 0.65, H, 0, 'cream')
            w.screen(L - 4.06, L - 1.30, 1.15, H - 0.65, 8, 38, 'sand')
    elif i == 9:
        w.row(0, L, 0, 4.6, _bays(0.25, L - 0.25, 3, 1.15, 3.48, 0.78, 4), 'cream')
        for b, t in [(4.6, 10.4), (10.4, H)]:
            w.panel(0, L, b, b + 0.36, 0, 'sand')
            w.panel(0, L, t - 0.58, t, 0, 'cream')
            w.panel(0, 0.32, b + 0.36, t - 0.58, 0, 'cream')
            w.panel(L - 0.32, L, b + 0.36, t - 0.58, 0, 'cream')
            _gallery(w, 0.32, L - 0.32, b + 0.36, t - 0.58, 3, 'cream')
    elif i == 8:
        w.panel(0, L, 0, 1.12, 0, 'rose')
        w.row(
            0,
            L,
            1.12,
            4.65,
            [
                (0.76, 2.28, 1.13, 2.94, 3),
                (2.74, 4.23, 1.13, 2.94, 3),
                (6, 6.9, 1.84, 2.95, 2),
            ],
            'tile',
            bar='iron',
        )
        w.row(0, L, 4.65, H, [(0.4, 4.81, 5.12, H - 0.62, 6)], 'tile', bar='iron')
    elif i == 10:
        w.row(0, L, 0, 4.35, [(0.17, L - 0.17, 0.18, 3.05, 4)], 'tile')
        w.box(L / 2, -0.57, 3.42, L + 0.12, 1.23, 0.22, 'tile')
        w.stairs(0.02, L - 0.02, 0, 0.18, 2)
        w.row(0, L, 4.35, H, [(0.32, L - 0.32, 4.93, H - 0.7, 3)], 'tile')
    else:
        w.panel(0, L, 0, H, 0, 'tile' if i in (6, 7) else 'cream')
        if i in (0, 2, 4):
            for y in (4.9, 10.4, 15.9):
                w.panel(0.02, L - 0.02, y, y + 0.065, -0.036, 'stone')


def _round_cap(w, x, r, b, t, offset=0, finish='tile'):
    # Only the exposed semicircle. The chord meets the wall.
    n = 12 if w.detail else 8
    arc = [
        (x - r * math.cos(j * math.pi / n), offset - r * math.sin(j * math.pi / n))
        for j in range(n + 1)
    ]
    for (a, d), (c, e) in zip(arc, arc[1:]):
        w.face([(a, d, b), (c, e, b), (c, e, t), (a, d, t)], finish)
    w.face([(a, d, t) for a, d in arc], finish)
    w.face([(a, d, b) for a, d in reversed(arc)], 'stone')


def _court(w, i, H):
    L = w.length
    if i == 1:
        # Recessed double gates, red stone jambs, twin display recesses.
        w.row(
            0,
            L,
            0,
            3.22,
            [
                (0.62, 3.43, 1.05, 2.43, 3),
                (3.93, 6.9, 0.32, 3.08, 4),
                (7.34, 10.31, 0.32, 3.08, 4),
                (10.8, 13.61, 1.05, 2.43, 3),
            ],
            'red',
            depth=0.46,
        )
        # Stop the bottom tread before the uphill west jamb.
        w.stairs(0.04, L - 0.04, 0, 0.32, 1, 1.07, finish='red')
        w.stairs(3.05, L - 0.04, -1.07, 0.22, 1, 1.41, finish='red')
        w.box(L / 2, -0.69, 3.24, L + 0.22, 1.5, 0.57, 'tile')
        for k in range(1, 5):
            b = k * 3.3
            w.row(
                0,
                L,
                3.22 if k == 1 else b,
                b + 3.3,
                _bays(0.1, L - 0.1, 4, b + 0.78, b + 2.75, 0.74, 4),
                'tile',
            )
        for j in range(5):
            for dx in (0.16,) if not j else (-0.16,) if j == 4 else (-0.35, 0.35):
                x = L * j / 4 + dx
                w.box(x, -0.31, 10, 0.135, 0.68, 13.38, 'tile')
                w.panel(x - 0.05, x + 0.05, 3.54, H + 0.13, -0.68, 'rose')
        for x, h in [(1.82, 9.63), (5.34, 9.63), (12.32, 6.23)]:
            w.cooler(x, h)
    elif i == 7:
        w.panel(0, 4.29, 0, 1.78, 0, 'tile')
        w.panel(0, 0.56, 1.78, H, 0, 'tile')
        w.screen(0.56, 3.79, 1.78, H - 0.48, 9, 37, 'sand')
        w.panel(0.56, 3.79, H - 0.48, H, 0, 'tile')
        w.panel(3.79, 4.29, 1.78, H, 0, 'tile')
        for x in (0.31, 4.03):
            w.box(x, -0.21, H / 2, 0.41, 0.5, H + 0.14, 'tile')
        for k in range(5):
            b = k * 3.3
            spans = _bays(4.34, L - 0.12, 6, b + 0.85, b + 2.82, 0.61)
            w.row(4.29, L, b, b + 3.3, spans, 'tile')
            w.box((L + 4.29) / 2, -0.075, b + 2.92, L - 4.34, 0.21, 0.14, 'tile')
            if w.detail and k < 3:
                for l, r, sill, _, _ in spans:
                    for j in range(4):
                        y = sill + 0.22 + j * 0.32
                        w.panel(l, r, y, y + 0.035, 0.054, 'iron')
        for x, k in [
            (8.21, 1),
            (8.21, 2),
            (8.21, 3),
            (12.12, 2),
            (16.02, 1),
            (19.94, 1),
            (23.83, 3),
        ]:
            w.cooler(x, 1.81 + 3.3 * k)
    elif i == 5:
        # Four bays over a two-storey base. A taller half drum marks the
        # recessed circulation bay, with an open grid on its upper floors.
        for k in range(5):
            b = k * 3.3
            w.row(
                0,
                15.2,
                b,
                b + 3.3,
                _bays(0.14, 15.10, 4, b + 0.76, b + 2.76, 0.52, 2),
                'tile',
            )
            w.row(
                22.7,
                L,
                b,
                b + 3.3,
                _bays(22.9, L - 0.22, 3, b + 0.83, b + 2.68, 0.71),
                'tile',
            )
            if k < 2:
                w.box(7.65, -0.085, b + 3.12, 15.22, 0.26, 0.22, 'rose')
            else:
                for j in range(3):
                    if (j + k) % 3 == 0:
                        w.cooler(1.98 + j * 3.74, b + 0.44)
        for x in (3.88, 7.62, 11.36):
            w.box(x, -0.12, 11.17, 1.62, 0.31, 9.43, 'tile')
            for dx in (-0.78, 0.78):
                w.box(x + dx, -0.26, 11.23, 0.13, 0.63, 9.47, 'cream')
            _round_cap(w, x, 1.01, 15.73, H + 0.18)
        w.row(
            15.2,
            22.7,
            0,
            3.3,
            [(15.36, 17.77, _ENTRY[COURT], 2.79, 4), (19.1, 21.95, 0.82, 2.68, 3)],
            'tile',
            depth=0.59,
        )
        for k in range(1, 5):
            b = 3.3 * k
            w.panel(15.2, 22.7, b, b + 0.36, 0, 'rose')
            w.recess(15.2, 22.7, b + 0.36, b + 3.3, 1.61, soffit=k < 4)
            w.row(
                15.2,
                22.7,
                b + 0.36,
                b + 3.3,
                _bays(15.24, 22.6, 3, b + 0.81, b + 2.83, 0.73, 2),
                'tile',
                d=1.61,
            )
            w.box(18.95, 0.29, b + 0.58, 7.59, 0.19, 0.64, 'cream')
            w.box(18.95, 0.29, b + 1, 7.57, 0.07, 0.07, 'iron')
        for x in (15.35, 17.75, 20.15, 22.55):
            w.box(x, 0.04, 9.78, 0.32, 0.48, 13.18, 'cream')
        _round_cap(w, 17.75, 2.52, 15.62, H + 0.31)
        # The wide cap projects over an open gallery. Close its chord up to
        # the roof, where the parapet takes over.
        w.face(
            [(20.27, 0, 15.62), (15.23, 0, 15.62), (15.23, 0, H), (20.27, 0, H)],
            'cream',
        )
        for k in range(1, 5):
            _round_cap(w, 24.3, 1.29, k * 3.3 + 0.41, k * 3.3 + 0.62)
    elif i == 6:
        for k in range(5):
            b = k * 3.3
            w.row(0, L, b, b + 3.3, [(6.22, 7.35, b + 0.75, b + 2.73, 2)], 'tile')
        w.box(L - 0.51, -0.13, 5.05, 0.91, 0.38, 3.41, 'tile')
    elif i in (2, 3, 4):
        for k in range(5):
            b = k * 3.3
            n = {2: 1, 3: 3, 4: 2}[i]
            spans = (
                [(5.87, 7.32, b + 1, b + 2.44, 2)]
                if i == 2
                else _bays(0.22, L - 0.22, n, b + 0.87, b + 2.74, 0.67)
            )
            w.row(0, L, b, b + 3.3, spans, 'tile')
            if i == 3:
                w.box(L / 2, -0.11, b + 2.95, L - 0.1, 0.32, 0.15, 'tile')
    else:
        w.panel(0, L, 0, H, 0, 'tile')


def _ribbon(w, l, r, s, h, count):
    w.recess(l, r, s, h, 0.26)
    # Teal sliding lights, with isolated open panes below a continuous fanlight.
    w.glass(l, r, s, h, 0.26, count, color='jade')
    pitch = (r - l) / count
    for j in (0, 2, 5, 9, 16, 21):
        if j < count:
            w.panel(
                l + j * pitch + 0.04,
                l + (j + 1) * pitch - 0.04,
                s + 0.03,
                s + 0.69 * (h - s),
                0.19,
                'shade',
            )
    if not w.detail:
        w.panel(l, r, s + 0.73 * (h - s), s + 0.77 * (h - s), 0.14, 'frame')


def _lobby(w, H):
    L = w.length
    a, r = 5.24, L - 0.42
    w.panel(0, a, 0, H, 0, 'tile')
    w.panel(r, L, 0, H, 0, 'tile')
    w.panel(a, r, 0, 1.62, 0.32, 'stone')
    # The lawn rises towards the south end. Nine full-width treads
    # and a shorter foot preserve the lobby level and a uniform 156 mm rise.
    foot = 0.216
    w.stairs(a - 0.04, r + 0.2, 2.82, 1.62, 9, 0.63, 0.31, grade=foot)
    w.stairs(a - 0.04, 23.75, -3.11, foot, 1, 3.42)
    # Double-height portal. Its floor belongs to the stair, so only build
    # the two returns and soffit. The glass box projects beyond the doors.
    w.face([(a, 0, 1.62), (a, 2.82, 1.62), (a, 2.82, 8.76), (a, 0, 8.76)], 'tile')
    w.face([(r, 2.82, 1.62), (r, 0, 1.62), (r, 0, 8.76), (r, 2.82, 8.76)], 'tile')
    w.face([(a, 0, 8.76), (a, 2.82, 8.76), (r, 2.82, 8.76), (r, 0, 8.76)], 'stone')
    l, c = a + 1.26, r - 1.37
    w.row(a, l, 1.62, 8.76, [(a + 0.17, l - 0.17, 2.48, 4.06, 2)], 'tile', d=2.82)
    w.panel(c, r, 1.62, 8.76, 2.82, 'tile')
    w.recess(l, c, 4.33, 8.76, 2.82, 1.61, 'frame', soffit=False)
    w.glass(l, c, 4.33, 8.76, 1.61, 12, color='jade', transom=0.35)
    for j in (0, 1, 2, 3):
        y = 4.45 + j * 1.36
        w.panel(l, c, y, y + 0.075, 1.48, 'frame')
    for x in (l + 0.55, l + 3.92, c - 2.62):
        w.panel(x, x + 0.66, 5.96, 7.06, 1.54, 'shade')
    pitch = (c - l) / 4
    for j in range(4):
        x = l + j * pitch
        w.glass(x, x + pitch, 1.62, 4.33, 2.82, 6, door=True, color='shade')
        w.box(x + pitch / 2, 2.22, 4.35, pitch - 0.01, 1.41, 0.19, 'cream')
    for j in range(5):
        x = l + j * pitch
        w.box(x, 1.97, 2.96, 0.5, 0.71, 2.78, 'rose')
        if w.detail:
            w.box(x, 1.55, 3.85, 0.22, 0.18, 0.38, 'cream')
    for b, t in [(8.76, 12.44), (12.44, H)]:
        w.panel(a, r, b, b + 0.96, 0, 'tile')
        _ribbon(w, a, r, b + 0.96, b + 2.88, 26)
        w.panel(a, r, b + 2.88, t, 0, 'tile')


def _outside_stair(w):
    # Two straight flights, intermediate landing and upper side exit.
    width = 1.62
    for x, base in ((13.96, 0.08), (20.84, 3.86)):
        run = 5.46
        rise = 3.78
        if not w.detail:
            w.face(
                [
                    (x, -width, base),
                    (x + run, -width, base + rise),
                    (x + run, 0, base + rise),
                    (x, 0, base),
                ],
                'stone',
            )
        for j in range(21 if w.detail else 0):
            left = x + run * j / 21
            right = x + run * (j + 1) / 21
            h = base + 0.18 * (j + 1)
            w.face(
                [(left, -width, h), (right, -width, h), (right, 0, h), (left, 0, h)],
                'stone',
            )
            w.face(
                [
                    (left, -width, h - 0.18),
                    (left, -width, h),
                    (left, 0, h),
                    (left, 0, h - 0.18),
                ],
                'stone',
            )
        top = base + rise
        w.face(
            [
                (x, 0, base - 0.32),
                (x + run, 0, top - 0.32),
                (x + run, -width, top - 0.32),
                (x, -width, base - 0.32),
            ],
            'stone',
        )
        for d in (-width, -width + 0.14):
            side = [
                (x, d, base - 0.32),
                (x + run, d, top - 0.32),
                (x + run, d, top + 0.97),
                (x, d, base + 0.97),
            ]
            w.face(side if d == -width else side[::-1], 'cream')
        w.face(
            [
                (x, -width, base + 0.97),
                (x + run, -width, top + 0.97),
                (x + run, -width + 0.14, top + 0.97),
                (x, -width + 0.14, base + 0.97),
            ],
            'tile',
        )
    for a, b, h in ((19.42, 20.84, 3.86), (26.30, 29.48, 7.64)):
        # Omit the back at the host wall and the ends shared with the flights.
        w.face([(a, -width, h), (b, -width, h), (b, 0, h), (a, 0, h)], 'stone')
        w.face(
            [
                (a, 0, h - 0.38),
                (b, 0, h - 0.38),
                (b, -width, h - 0.38),
                (a, -width, h - 0.38),
            ],
            'stone',
        )
        w.panel(a, b, h - 0.38, h + 0.97, -width, 'cream')
        w.face(
            [
                (b, -width + 0.14, h),
                (a, -width + 0.14, h),
                (a, -width + 0.14, h + 0.97),
                (b, -width + 0.14, h + 0.97),
            ],
            'cream',
        )
        w.face(
            [
                (a, -width, h + 0.97),
                (b, -width, h + 0.97),
                (b, -width + 0.14, h + 0.97),
                (a, -width + 0.14, h + 0.97),
            ],
            'tile',
        )
        w.box((a + b) / 2, -1.2, h / 2 - 0.36, 0.32, 0.32, h + 0.21, 'tile')
    w.box(29.49, -0.80, 7.96, 0.16, 1.69, 1.38, 'cream')


def _hall(w, i, H):
    L = w.length
    if i == 2:
        _lobby(w, H)
    elif i == 1:
        # Ribbon windows turn the corner. The pink stair drum sits beyond them.
        w.panel(0, L, 0, 1.62, 0, 'tile')
        w.row(0, L, 1.62, 4.33, [(0.59, 4.71, 1.83, 4.09, 5)], 'tile', depth=0.38)
        w.panel(0, L, 4.33, 4.51, 0, 'cream')
        _ribbon(w, 0.47, 5.19, 4.51, 8.28, 5)
        w.panel(0, 0.47, 4.51, 8.28, 0, 'tile')
        w.panel(5.19, L, 4.51, 8.28, 0, 'tile')
        w.panel(0, L, 8.28, 9.72, 0, 'tile')
        for b in (9.72, 13.40):
            _ribbon(w, 0.07, 8.79, b, b + 1.92, 10)
            w.panel(0, 0.07, b, b + 1.92, 0, 'tile')
            w.panel(8.79, L, b, b + 1.92, 0, 'tile')
            w.panel(0, L, b + 1.92, 13.40 if b < 10 else H, 0, 'tile')
        _round_cap(w, 11.54, 2.12, -0.47, H + 0.12, finish='rose')
    elif i in (5, 7):
        # The deeper, nearly square rear volume has clerestories over
        # broad blank wall fields. Keep its side doors and stair groups low.
        a, c = (0, L - 14.85) if i == 5 else (0, L)
        if i == 5:
            for k in range(4):
                b = k * H / 4
                w.row(
                    c,
                    L,
                    b,
                    b + H / 4,
                    _bays(c + 0.49, L - 0.42, 4, b + 0.94, b + 3.12, 0.64),
                    'tile',
                )
        x = L / 2 if i == 5 else 7.32
        sill = _ENTRY[HALL] if i == 5 else 0.15
        w.row(
            a,
            c,
            0,
            4.14,
            [(x - 1.47, x + 1.47, sill, 2.96, 4), (c - 6.54, c - 4.16, 1.11, 3.14, 3)],
            'tile',
            depth=0.46,
        )
        w.box(x, -0.87, 3.22, 4.52, 1.88, 0.26, 'cream')
        if i == 7:
            w.panel(a, c, 4.14, 7.33, 0, 'tile')
            w.panel(a, c, 7.33, 7.64, 0, 'cream')
            w.row(
                a,
                c,
                7.64,
                10.18,
                [(27.34, 28.94, 7.64, 9.97, 2)],
                'cream',
                depth=0.32,
                door_level=7.64,
            )
            w.row(
                a,
                c,
                10.18,
                12.41,
                _bays(a + 1.33, c - 1.33, 9, 10.53, 11.59, 0.70),
                'tile',
            )
            w.stairs(x - 1.71, x + 1.71, 0, sill, 1, 1.65)
            _outside_stair(w)
        else:
            w.panel(a, c, 4.14, 7.33, 0, 'tile')
            w.panel(a, c, 7.33, 8.61, 0, 'cream')
            w.row(
                a,
                c,
                8.61,
                12.41,
                _bays(a + 1.33, c - 1.33, 9, 10.36, 11.59, 0.70),
                'tile',
            )
        w.row(a, c, 12.41, H, _bays(a + 1.33, c - 1.33, 9, 13.78, 14.99, 0.70), 'tile')
        for j in range(4):
            u = 1.33 + j * (c - 2.66) / 3
            if i == 7 and j == 2:
                continue
            w.box(u, -0.135, 8.15, 0.26, 0.34, 16.69, 'tile')
    elif i == 6:
        w.panel(0, L, 0, 6.54, 0, 'tile')
        w.panel(0, L, 6.54, 8.16, 0, 'cream')
        w.panel(0, L, 8.16, 12.6, 0, 'tile')
        w.row(0, L, 12.6, H, _bays(0.86, L - 0.86, 8, 13.63, 14.91, 0.65), 'tile')
        for x in (1.07, L / 2, L - 1.07):
            w.box(x, -0.125, 8.22, 0.32, 0.36, 16.6, 'tile')
    else:
        w.panel(0, L, 0, H, 0, 'tile')


def _west_stair(w, H):
    L = w.length
    for k in range(4):
        b = k * H / 4
        for l, r in [(0, 7.24), (10.16, L)]:
            if not l and not k:
                sill = 0.36
                w.row(l, r, 0, b + H / 4, [(5.34, 6.63, sill, 2.81, 2)], 'cream')
                w.stairs(5.13, 6.84, 0, sill, 1)
                continue
            w.panel(l, r, b, b + 1.16, 0, 'sand')
            holes = []
            if l:
                holes = [
                    (11.26, 12.83, b + 1.16, b + 3.71, 2),
                    (15.14, 16.71, b + 1.16, b + 3.71, 2),
                ]
            w.row(l, r, b + 1.16, b + H / 4, holes, 'cream', depth=0.58)
            if l and not k:
                for y in range(12):
                    for x in (11.26, 15.14):
                        w.panel(
                            x, x + 1.57, 1.19 + 0.2 * y, 1.30 + 0.2 * y, 0.31, 'iron'
                        )
    w.panel(7.24, 10.16, 0, 1.82, 0, 'cream')
    w.screen(7.24, 10.16, 1.82, 15.35, 9, 39, 'stone')
    w.panel(7.24, 10.16, 15.35, H, 0, 'cream')
    for x in (7.13, 10.27, 11.16, 12.93, 15.04, 16.81):
        w.box(x, -0.13, 8.67, 0.15, 0.34, 15.53, 'cream')
    w.box(5.97, -0.58, 2.95, 2.31, 1.26, 0.15, 'stone')


def _lane(w, i, H):
    L = w.length
    if i == 2:
        _west_stair(w, H)
    elif i == 3:
        for k in range(4):
            b = k * H / 4
            spans = _bays(0.45, L - 0.45, 11, b + 0.97, b + 3.36, 0.86, 4)
            if not k:
                spans[5] = (L / 2 - 1.29, L / 2 + 1.29, _ENTRY[GALLERY], 3.02, 4)
            w.row(0, L, b, b + H / 4, spans, 'cream', depth=0.35, bar='iron')
            if k:
                w.box(L / 2, -0.095, b - 0.24, L - 0.18, 0.26, 0.55, 'sand')
            if k <= 1 and w.detail:
                for l, r, s, t, _ in spans:
                    if s > 0.5:
                        for j in range(4):
                            y = s + 0.34 + j * 0.47
                            w.panel(l, r, y, y + 0.034, 0.072, 'frame')
        for j in range(12):
            x = 0.45 + j * (L - 0.9) / 11
            w.box(x, -0.19, H / 2, 0.27, 0.46, H + 0.09, 'sand')
    elif i in (7, 0):
        n = 8 if i == 7 else 2
        for k in range(4):
            b = k * H / 4
            w.panel(0, L, b, b + 0.22, 0, 'stone')
            w.panel(0, 0.32, b + 0.22, b + H / 4, 0, 'cream')
            w.panel(L - 0.32, L, b + 0.22, b + H / 4, 0, 'cream')
            w.panel(0.32, L - 0.32, b + H / 4 - 0.31, b + H / 4, 0, 'sand')
            if k:
                _gallery(w, 0.32, L - 0.32, b + 0.22, b + H / 4 - 0.31, n, 'cream')
            else:
                w.row(
                    0.32,
                    L - 0.32,
                    0.22,
                    b + H / 4 - 0.31,
                    _bays(0.48, L - 0.48, n, 0.97, 3.11, 0.76),
                    'sand',
                )
    elif i == 1:
        for k in range(4):
            b = k * H / 4
            w.panel(0, L, b, b + 1.16, 0, 'sand')
            w.panel(0, L, b + 1.16, b + H / 4, 0, 'cream')
    elif i == 6:
        w.row(0, L, 0, H, [(1.31, 3.84, 0.27, 3.21, 4)], 'cream', depth=0.53)
        w.stairs(0.08, L - 0.08, 0, 0.27, 2, 2.32, 0.28)
        w.box(L / 2, -1.19, 3.48, L + 0.24, 2.51, 0.26, 'stone')
        for x in (0.46, L - 0.46):
            w.box(x, -2.09, 1.79, 0.27, 0.27, 3.18, 'cream')
            w.box(x, -2.09, 0.76, 0.32, 0.32, 1.01, 'mint')
    elif i == 8:
        w.panel(0, L, 0, 1.18, 0, 'mint')
        w.row(0, L, 1.18, H, [(1.08, 2.53, 1.63, 3.32, 2)], 'cream')
    else:
        w.panel(0, L, 0, H, 0, 'cream')
        if i == 4:
            w.box(0.19, -0.09, H / 2, 0.13, 0.24, H + 0.22, 'stone')


def _deck(m, ring, h, p, finish, parapet, *, abutting=False, centre=False):
    # Clockwise rim with mitred corners, including the inside elbows.
    outer = [Vector((x, y, h)) for x, y in ring]
    fields = [(outer, finish)]
    if centre:
        # Footprint corners delimit the lighter transverse middle slab.
        south = outer[2].lerp(
            outer[1], (outer[4] - outer[3]).length / (outer[1] - outer[2]).length
        )
        north = outer[5].lerp(
            outer[6], 1 - (outer[0] - outer[-1]).length / (outer[6] - outer[5]).length
        )
        fields = [
            ([south, *outer[2:5]], finish),
            ([outer[0], outer[1], south, outer[4], outer[5], north], 'cream'),
            ([north, *outer[6:], outer[0]], finish),
        ]
    for points, kind in fields:
        for tri in tessellate_polygon([points]):
            a, b, c = [points[k] for k in tri]
            m.face(
                [
                    tuple(q)
                    for q in ((a, b, c) if (b - a).cross(c - a).z > 0 else (a, c, b))
                ],
                p[kind],
            )
    normals = [
        (outer[i - 1] - q).cross(Vector((0, 0, -1))).normalized()
        for i, q in enumerate(outer)
    ]
    inner = []
    for i, q in enumerate(outer):
        a, b = normals[i], normals[(i + 1) % len(outer)]
        inner.append(q + (a + b) * (0.19 / (1 + a.dot(b))))
    if abutting:
        # Square-cut the two short parapets at the taller return wall.
        inner[0] = outer[0] + normals[1] * 0.19
        inner[-1] = outer[-1] + normals[-1] * 0.19
    dz = Vector((0, 0, parapet))
    for i, q in enumerate(outer):
        if abutting and i == 0:
            continue
        a, b, c = outer[i - 1], inner[i - 1], inner[i]
        for face, kind in [
            ((q, a, a + dz, q + dz), 'cream'),
            ((b, c, c + dz, b + dz), 'stone'),
            ((q + dz, a + dz, b + dz, c + dz), 'tile'),
        ]:
            m.face([tuple(v) for v in face], p[kind])


def _roof(b, z, p, ring, low):
    m = Mesh()
    h = z + b['height']
    fid = b['id']
    if low:
        # The last short eastward step belongs to the low entrance wing.
        _deck(m, ring[:-2] + [low], h, p, 'roof', 0.39, centre=fid == FINS)
        _deck(m, ring[-3:] + [low], z + _ANNEX[fid], p, 'stone', 0.23, abutting=True)
        a, c = ring[-3], low
        w = Elevation(c, a, z, p, False)
        w.panel(0, w.length, _ANNEX[fid], b['height'], 0, 'cream')
        m.extend(w.m)
    else:
        _deck(m, ring, h, p, 'roof', 0.42 if fid == HALL else 0.31)
    if fid == HALL:
        # Pale raised divider between the west block and the dark hall roof.
        w = Elevation(ring[6], ring[5], h, p, False)
        w.box(w.length - 13.57, 13.65, 0.19, 0.49, 26.96, 0.43, 'tile')
        for x in (5.7, 14, 22.3, 30.6, 38.9):
            w.box(x, 13.65, 0.024, 0.115, 26.83, 0.075, 'iron')
        m.extend(w.m)
    elif fid == FINS:
        w = Elevation(ring[2], ring[1], h, p, False)
        # Offset the two raised battens from the slab joints, clear of roof probes.
        for x in (13.84, 24.31):
            w.box(x, 9.54, 0.081, 0.18, 18.37, 0.21, 'stone')
        m.extend(w.m)
    elif fid == COURT:
        w = Elevation(ring[6], ring[5], h, p, False)
        w.box(12.56, 2.41, 0.97, 4.04, 3.54, 2.02, 'tile')
        w.box(12.56, 2.41, 2.01, 4.38, 3.79, 0.18, 'stone')
        w.panel(11.41, 13.63, 0.53, 1.61, 0.59, 'iron')
        m.extend(w.m)
    return m


_ANNEX = {FINS: 8.45, GALLERY: 4.18}
_LAYOUT = {
    FINS: (
        _fins,
        1,
        (
            '翼间山墙',
            '南向窗肋和花格',
            '西山墙',
            '西段后窗',
            '北翼西墙',
            '北向窗肋',
            '北翼东墙',
            '附翼北墙',
            '小楼侧窗',
            '内院外廊',
            '东侧双门',
        ),
    ),
    COURT: (
        _court,
        5,
        (
            '南部转折',
            '双门雨篷和窗肋',
            '西侧楼梯窗',
            '短翼北窗',
            '短翼折角',
            '北廊和弧形冠檐',
            '东侧楼梯窗',
            '南面花格和窗带',
        ),
    ),
    HALL: (
        _hall,
        5,
        (
            '楼梯间东墙',
            '弧形楼梯间',
            '西门厅和大台阶',
            '西北短墙',
            '北侧转折',
            '北门及高窗',
            '东侧高墙',
            '南侧楼梯与高窗',
        ),
    ),
    GALLERY: (
        _lane,
        3,
        (
            '转角短廊',
            '南端山墙',
            '西梯花格和深窗',
            '北面连窗',
            '东端山墙',
            '门厅北墙',
            '东门和柱廊',
            '南向长廊',
            '门厅南墙',
        ),
    ),
}


def build(b, z, colors, detail) -> Mesh:
    fid = b['id']
    facade, entry, names = _LAYOUT[fid]
    ring = b['polygons'][0][0][:-1]
    p = _finishes(colors)
    low = None
    edges = list(zip(ring, ring[1:] + ring[:1]))
    if fid in _ANNEX:
        a, c = edges.pop()
        span = math.dist(ring[-3], ring[-2]) / math.dist(a, c)
        low = tuple(x + (y - x) * span for x, y in zip(a, c))
        edges.extend([(low, c), (a, low)])
    mesh = Mesh()
    mesh.add_part('平屋面与压顶', _roof(b, z, p, ring, low))
    base = Mesh()
    for i, ((end, start), name) in enumerate(zip(edges, names, strict=True)):
        w = Elevation(start, end, z, p, detail)
        height = b['height']
        if low and i in (len(ring) - 3, len(ring) - 2, len(ring)):
            height = _ANNEX[fid]
        facade(w, i, height)
        mesh.add_part(name, w.m)
        w.m = base
        w.panel(0, w.length, -0.61, 0, 0, 'stone')
        if i == entry:
            mid = (15.36 + 17.77) / 2 if fid == COURT else w.length / 2
            w.stairs(mid - 1.8, mid + 1.8, 0, _ENTRY[fid], 1, 1.89)
    mesh.add_part('勒脚和入口平台', base)
    return mesh
