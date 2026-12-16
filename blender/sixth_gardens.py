"""Sixth Teaching Building. Keep all four portals and the court axes open.

Reuse the local frame, bay pitches and ceramic UV origin from sixth_frontage.
The planted islands, traced paving, sculpture and plinths remain in that asset.
"""

import json
import math
from pathlib import Path

from court_garden import cycad, shrub
from court_surfaces import Deck, Frame, landing_walk
from geometry import Mesh
from sixth_courts import APRON_LEVELS
from study_details import balcony, sixth_canopy


def paving():
    data = json.loads(Path(__file__).with_name('sixth_forecourt.json').read_text())
    points = data['vertices']
    paving = Mesh()
    for name in ('pale', 'blue'):
        for corners in data['faces'][name]:
            paving.face([points[i] for i in corners], name)
    tiles = Mesh()
    # Both previous rectangular tree openings are empty. The third edge
    # of the eastern notch follows the grade break next to the lawn.
    for corners in [
        (203, 204, 205),
        (205, 206, 203),
        (101, 221, 222),
        (101, 222, 98),
        (101, 98, 99),
        (101, 99, 100),
    ]:
        pts = [points[i] for i in corners]
        if not all(8 <= abs(x) < 14 and -66 < y < -60 for x, y, _ in pts):
            raise ValueError('Recheck revised paving around Buyu Garden')
        tiles.face(pts, 'pale', [(x / 4, y / 4) for x, y, _ in pts])
    return tiles, Deck(paving)


def portals(scene, ground, b, frame):
    patch = ('paving-campus-verge-0-m1',)
    # Width measured across the existing step. Taper the west approach
    # slightly to leave the street light clear of the outer landing.
    links = {
        'north': ('北门', 'roads', 12.84, 14.78, 0, 10, 15),
        'west': ('西门', 'roads', 7.16, 5.08, -1.739, 5, 10),
        'east': ('东门', 'site-road-east-teaching', 7.16, 7.14, 0, 5, 10),
    }
    for ent in b['architecture']['entrances']:
        key = ent['id']
        if key not in links:
            continue
        name, road, w, outer, skew, near, far = links[key]
        gate = Frame(*frame.xy(*ent['center']), frame.angle + ent['angle'])
        walkway = landing_walk(
            scene,
            ground,
            gate,
            road,
            start=3.993,
            near=near,
            far=far,
            width=w,
            end_width=outer,
            skew=skew,
            top=b['elevation'] + APRON_LEVELS[key],
            shoulders=patch,
        )
        yield 'six-' + key, name + '台阶接路', walkway, 'roads'


def forecourt(scene, b, ground):
    style = b['architecture']
    frame = Frame(*style['origin'], style['angle'])
    tiles, deck = paving()
    yield 'six-infill', '哺育园陶砖补面', frame.place(tiles), 'roads'
    yield from portals(scene, ground, b, frame)
    yield from planting(frame, deck, ground, b['elevation'])
    yield from facade(frame, b['elevation'])
    yield from sixth_canopy(frame, b['elevation'])


def planting(frame, deck, ground, z):
    from court_garden import garden_lantern, hedge, leaf_cluster, trough

    base, green, lights = Mesh(), Mesh(), Mesh()

    def lawn(x, y):
        return ground(*frame.xy(x, y))

    # Follow the outside of the traced sweep in the 2017 photograph.
    # Three staggered low rows and occasional burgundy bracts. Keep both
    # staked tree islands and the lettering on the monument visible.
    source = json.loads(Path(__file__).with_name('sixth_forecourt.json').read_text())
    island = Mesh()
    for tri in source['faces']['plant']:
        island.face([source['vertices'][k] for k in tri], 'p')
    soil = Deck(island)
    for side in (-1, 1):
        x, y = side * 22.35, (-49.15 if side < 0 else -52.6)
        level = soil.height(x, y)
        for i in range(5):
            a = i * 2.4 + side
            c, s = math.cos(a), math.sin(a)
            for j in range(8):
                b = a + (j - 3) * 0.53
                r = 1.06 + 0.214 * math.sin(i + j)
                u = x + 1.32 * c - 0.26 * s + r * math.cos(b)
                v = y + 1.32 * s + 0.26 * c + r * math.sin(b)
                p = level + 3.55 + i * 0.35 + 0.82 * math.sin(j + side)
                leaf_cluster(green, u, v, p, 0.771 + 0.098 * (j % 2), 0.734)
        for i in range(10):
            angle = i * 2.39996
            leaf_cluster(
                green,
                x + 1.112 * math.sin(angle),
                y + 1.112 * math.cos(angle),
                level + 5.84 + i * 0.053,
                0.844,
                0.826,
            )
        for i in range(19):
            angle = i * math.tau / 19
            u, v = x + 2.472 * math.cos(angle), y + 2.911 * math.sin(angle)
            h = soil.bvh.ray_cast((u, v, 25), (0, 0, -1))[0]
            if h is not None:
                leaf_cluster(green, u, v, h.z + 0.36, 0.521, 0.41 + 0.046 * (i % 3))
        points = (
            [
                (-54.6, -44.61),
                (-50.1, -45.04),
                (-44.15, -44.77),
                (-35.4, -46.07),
                (-33.5, -47.74),
                (-32, -50.99),
                (-32, -56.74),
            ]
            if side < 0
            else [
                (54.4, -40.39),
                (46.2, -43.28),
                (39.51, -44.05),
                (36.11, -45.93),
                (33.27, -49.02),
                (32.52, -52.26),
                (34.33, -57.06),
            ]
        )
        hedge(
            green,
            [(x, y, lawn(x, y) - 0.025) for x, y in points],
            0.76,
            0.557,
            lime=True,
        )
        for i, (x, y) in enumerate(points):
            u = x + side * 1.23
            v = y - 1.45
            if i in (1, 4):
                cycad(green, u, v, lawn(u, v) - 0.016, 1.52)
            elif i != 5:
                shrub(
                    green,
                    u,
                    v,
                    lawn(u, v) - 0.05,
                    0.827 + i * 0.027,
                    0.958 + 0.15 * (i % 3),
                )
        x, y = (-31.461 if side < 0 else 31.91), -52.484
        garden_lantern(base, lights, x, y, lawn(x, y))
        for x, d, a, h in [(side * 19.5, -30.86, 6.09, 0.65 if side < 0 else 1.25)]:
            hedge(
                green,
                [(x - a / 2, d, z + 0.84 * h), (x + a / 2, d, z + 0.84 * h)],
                0.847,
                1.044,
                flowers=True,
            )
        # Provide the missing planting beneath both the lower stair landing
        # and the paired tall bays without covering any glazed opening.
        for j in range(2):
            u = side * (44.18 + 5.79 * j)
            v = -31.558
            h = deck.height(u, v)
            trough(base, green, u, v, h, 5.683, 1.45, 0.238, deep=0.26, accent=j == 0)
            hedge(
                green,
                [(u - 2.60, v + 0.404, h + 0.167), (u + 2.60, v + 0.404, h + 0.167)],
                0.39,
                0.583,
                flowers=True,
            )
        # Northern windows are close to the grass. Set the verge behind the
        # avenue trees, stopping at both ends of the portal colonnade.
        for u in (31, 43, 51.25):
            x = side * u
            y = 32.26
            hedge(
                green,
                [
                    (x + t, y, lawn(x + t, y) - 0.027)
                    for t in (-3.84, -1.34, 1.34, 3.84)
                ],
                1.047,
                0.887,
                flowers=u == 31,
            )
            for t in (-2.63, 0.229, 2.584):
                shrub(
                    green,
                    x + t,
                    y + 1.24,
                    lawn(x + t, y + 1.24) - 0.048,
                    0.776,
                    0.774 + 0.21 * math.sin(x + t),
                    lime=t < 0,
                )
        # Layer shrubs around the three step returns. These are at grade,
        # with no artificial planter surrounding the surveyed entrance stairs.
        for x in (10.63, 19.38):
            hedge(
                green,
                [
                    (side * (x + t), 35.441, lawn(side * (x + t), 35.441) - 0.022)
                    for t in (-2.33, 0, 2.33)
                ],
                1.09,
                0.631,
                lime=True,
            )
            for dx in (-1.01, 0.368, 1.48):
                u = side * (x + dx)
                v = 33.655
                shrub(green, u, v, lawn(u, v) - 0.05, 0.691, 0.961 + dx * 0.121)
        for sign in (-1, 1):
            coords = [
                (side * 59.63, sign * q) for q in (5.4, 7.52, 10.02, 14.98, 18.17)
            ]
            hedge(
                green,
                [(x, y, lawn(x, y) - 0.031) for x, y in coords],
                0.973,
                0.842,
                flowers=sign == 1,
            )
            for t in (6.37, 10.16, 15.17):
                x, y = side * 58.638, sign * t
                shrub(green, x, y, lawn(x, y) - 0.038, 0.792, 0.956 + 0.156 * (t % 3))
    # The short west stair rises from a lower flight between two reddish
    # returns. Flowering borders use the actual elevation of the plaza tile.
    for x, width in ((-40.08, 1.141), (-30.95, 1.29), (27.14, 1.22), (35.93, 1.22)):
        v = -32.318
        h = deck.height(x, v)
        trough(base, green, x, v, h, 3.516, width, 0.276, math.pi * 0.5, deep=0.21)
        hedge(
            green,
            [(x, v - 1.526, h + 0.185), (x, v + 1.526, h + 0.185)],
            width * 0.626,
            0.752,
            flowers=True,
        )
    yield 'six-borders', '花池压顶与园灯', frame.place(base), 'buildings'
    yield 'six-lights', '园灯玻璃', frame.place(lights), 'buildings'
    yield 'six-greenery', '哺育园曲线花境与门廊灌木', frame.place(green), 'vegetation'


def facade(frame, z):
    """Thin returns on the existing 5.35 m window bays and 8.55 m galleries."""
    trim, pane = Mesh(), Mesh()
    balcony(trim, z)
    for side in (-1, 1):

        def box(x, depth, h, w, d, height, color):
            trim.box(x, side * (29.966 + depth), z + h, w, d, height, color)

        for wing in (-1, 1):
            for i in range(9):
                x = wing * (9.9 + 5.35 * i)
                if side < 0 and wing < 0 and i == 5:
                    continue  # doors above the southwest flight
                for h in (0.96, 4.189, 7.236):
                    box(x, 0.262, h, 3.445, 0.163, 0.068, '60564e')
                for sign in (-1, 1):
                    box(x + sign * 1.687, 0.245, 4.09, 0.071, 0.155, 6.31, '4c433e')
                box(x, 0.257, 0.863, 3.632, 0.391, 0.094, '9c9084')
                box(x, 0.347, 6.315, 3.33, 0.067, 0.069, '534840')
                # Several of the operable transoms in the south reference
                # are tilted outwards. Leave the neighbouring bay closed.
                if i not in ((3, 6, 7) if side < 0 else (1, 4, 8)):
                    continue
                u = x + wing * 0.85
                a, b = u - 0.777, u + 0.777
                top, bottom = z + 7.192, z + 6.383
                inner, outer = side * 30.312, side * 30.587
                pts = [
                    (a, inner, top),
                    (b, inner, top),
                    (b, outer, bottom),
                    (a, outer, bottom),
                ]
                pane.face(
                    pts if side > 0 else pts[::-1], '738899' if i % 2 else '648190'
                )
                for l, r in zip(pts, pts[1:] + pts[:1], strict=True):
                    trim.line(l, r, 0.033, '625a50', 5)
                for u in (a + 0.077, b - 0.077):
                    trim.line(
                        (u, outer, bottom + 0.062),
                        (u, inner, bottom + 0.274),
                        0.013,
                        '8f8f83',
                        5,
                    )
            for t in (15, 24):
                x = t * wing
                # Broad granite plinth course and slim return on the deep piers.
                trim.box(x, 33.2 * side, z + 0.362, 2.687, 2.766, 0.271, '564a47')
                trim.box(x, 33.2 * side, z + 0.509, 2.696, 2.784, 0.038, '897362')
                trim.box(x, 33.2 * side, z + 8.64, 2.689, 2.771, 0.136, '6c5953')
            # Restrained cap seams at the eaves, following the 3 m beams.
            for i in range(9):
                box(
                    (i + 0.5) * 2.905 * wing,
                    6.612,
                    10.385,
                    0.022,
                    0.037,
                    0.377,
                    '45382e',
                )
        for i in range(10):
            x = (i - 4.5) * 8.55
            for shift in (-1, 1):
                box(x + shift * 1.176, 1.95, 15.41, 0.078, 0.072, 13.373, 'c7b89f')
            for tier in range(4):
                box(x, 1.939, 9.014 + tier * 3.65, 2.66, 0.048, 0.032, '9e917f')
        for i in range(9):
            x = (i - 4) * 8.55
            for tier in range(4):
                h = 9 + tier * 3.65
                box(x, 1.673, h + 0.12, 5.821, 0.108, 0.088, 'b3a28c')
                box(x, 1.561, h + 0.843, 5.793, 0.041, 0.037, '837466')
                for shift in (-1, 0, 1):
                    box(
                        x + shift * 2.31,
                        0.341,
                        h + 2.395,
                        2.063,
                        0.081,
                        0.063,
                        '5a5149',
                    )
    for i in range(10):
        edge = -34.42 + i * 0.34
        for inset in (0.057, 0.094):
            trim.box(
                -35.5,
                edge + inset,
                z + 0.15 * (i + 1) + 0.004,
                6.505,
                0.021,
                0.008,
                '938679',
            )
    # Vertical brushed hardware and dark kick plates on the recessed doors.
    for i in range(4):
        x = -35.5 + (i - 1.5) * 1.48
        trim.box(x, -30.454, z + 1.607, 1.379, 0.04, 0.211, '625851')
        trim.box(x, -30.454, z + 3.91, 1.392, 0.054, 0.061, '5e5449')
        u = x + (0.527 if i % 2 == 0 else -0.527)
        for h in (2.32, 3.055):
            trim.box(u, -30.497, z + h, 0.037, 0.135, 0.037, 'a99a86')
        trim.cylinder(u, -30.566, z + 2.689, 0.026, 1.03, 'c8bea6', 8)
    yield (
        'six-facade',
        '花岗岩柱脚、阳台百叶、窗楣与首层窗五金',
        frame.place(trim),
        'buildings',
    )
    yield 'six/glass', '首层上悬窗扇', frame.place(pane), 'buildings'
