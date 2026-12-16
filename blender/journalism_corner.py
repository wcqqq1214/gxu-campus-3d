"""Stone corner between the two existing walks at the Journalism entrance.

The junction and shade tree are visible at 299 degrees (March 2019).
Fit the edges to the existing stair apron, south colonnade and both kerbs.
"""

import math
from functools import cache

from court_surfaces import Deck, skirt, stations, tree_square
from entrance_paving import Approach
from geometry import Mesh


def corner(scene, frame, z, entry, south, ground):
    apron = next(
        o for o in scene.objects if o.type == 'MESH' and o.get('landmark') == 'huicui'
    )
    east = entry['east']
    a = entry['south'] - 1.0
    b = entry['south'] + 12.60
    road = Approach(frame.x, frame.n, frame.angle, scene.objects['roads'], 33.0, 36.87)
    walk = Approach(
        frame.x,
        frame.n,
        frame.angle + math.pi * 0.5,
        scene.objects['site-west-walk-grid-2-2'],
        47.7,
        50.42,
    )
    paving, grille = Mesh(), Mesh()

    @cache
    def lip(x, y):
        ok, loc, _, i = apron.ray_cast((*frame.xy(x, y), z + 1.45), (0, 0, -1))
        if (
            not ok
            or apron.data.materials[apron.data.polygons[i].material_index].name
            != 'path'
        ):
            raise ValueError(('Lost shoulder at', x, y))
        return loc.z

    # Local U heads east and V north. A small stone header closes each
    # break in the north-south sidewalk at the end of the original apron.
    far = -30.145
    span = walk.kerb(far)[0]
    for y, link, d, start in ((a, far, 1, span), (b, -15.953, -1, 48.971)):
        stop = east + (9.72 if d == 1 else 9.905)
        prev = None
        for i, u in enumerate(stations(start, stop, 0.304)):
            initial = lip(u, y + 0.015 * d) + 0.009
            x, n = frame.xy(u, link)
            ob = scene.objects['site-west-walk-grid-2-2']
            ok, p, _, _ = ob.ray_cast((x, n, 16), (0, 0, -1))
            if not ok:
                ok, p, _, _ = scene.objects['roads'].ray_cast((x, n, 16), (0, 0, -1))
            if not ok:
                raise ValueError(('Lost sidewalk', u, link))
            pair = [(u, y, initial), (u, link, p.z + 0.019)]
            if prev:
                pa, pb = prev
                pc, pd = pair
                color = '97887a' if i % 2 else 'aa988a'
                paving.face([pb, pd, pa] if d > 0 else [pa, pd, pb], color)
                paving.face([pa, pd, pc] if d > 0 else [pc, pd, pa], color)
            prev = pair

    # Interpolate between the four end profiles, including the
    # irregular section of pavement that merges with the east sidewalk.
    @cache
    def boundary(v):
        return walk.kerb(min(far, v))

    @cache
    def at(s, t):
        left = east
        v = a + (
            t * (south - a)
            if t <= 1
            else south - a + (t - 1) * (-road.kerb(left)[0] - south)
        )
        stop, shoe = boundary(max(-35.036, v))
        u = left + (stop - left) * s
        d, street = road.kerb(u)
        if t > 1:
            v = south + (t - 1) * (-d - south)
        wall = z + 0.022
        walk_z = wall * (1 - s) + s * (shoe + 0.026)
        if t <= 1:
            x0 = left + (span - left) * s
            h = lip(x0, a + 0.011) + 0.01
            grade = h + (walk_z - h) * min(1, t * 1.89)
        else:
            # Taper into the cross street, with the outside corner staying
            # high to meet the sidewalk until its return ends.
            delta = t - 1
            rim = delta ** (1 + 4 * s**5)
            grade = walk_z * (1 - rim) + (street + 0.032) * rim
        return u, v, max(grade, ground(*frame.xy(u, v)) + 0.045)

    prev = None
    ts = [*stations(0, 1, 0.125), 1.19, 1.36, 1.49, 1.68, 1.85, 1.96, 2]
    for j, t in enumerate(ts):
        row = [at(i / 16, t) for i in range(17)]
        if prev:
            for i, (p, q, r, s) in enumerate(zip(prev, prev[1:], row, row[1:])):
                color = (
                    'ae7e6d'
                    if j == 9 or i == 14
                    else ('c5bbaf', 'bdb4a6', 'bfb4a7', 'c4b7a7')[(i + j * 3) % 4]
                )
                paving.face([r, s, p], color)
                paving.face([p, s, q], color)
        prev = row
    deck = Deck(paving)
    skirt(grille, list(reversed(prev)), 0.43)
    u, v = 46.875, -32.654
    h = max(deck.height(u + i, v + j) for i in (-0.671, 0.671) for j in (-0.671, 0.671))
    top = tree_square(grille, u, v, h + 0.083, 1.401)
    root = frame.tree(u, v, 9.49, 0, top)
    yield 'corner', '新闻教学翼 · 南廊转角红边步道', frame.place(paving), 'roads', {}
    yield (
        'corner-tree',
        '新闻教学翼 · 东南角树池',
        frame.place(grille),
        'buildings',
        {'GXU_CourtTrees': [root]},
    )
