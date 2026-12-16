"""Continuation of the existing walks at the east and west entrances.

New East: retain the staggered rose-coloured brick on the documented canopy
ramp. East: join both arch decks to the red walks, including the outer link
towards Xiuling Road. Match the surveyed endpoints, infer the intermediate
widths and units. No routing or access metadata is changed.
"""

import math
from functools import lru_cache

from entrance_paving import Approach
from west_gate_apron import hardscape

RED = ('9f6055', '9b5e51', '9a5d51', '9d6053', '985b50')
ROSE = ('b6887e', 'bd8f82', 'ba8f84', 'c19286', 'b88c81', 'b58b7e')


def xindong(scene, gate):
    m = []
    for west, x0, width, rows, cols in [
        (False, 540.8, 2.797, 13, 14),
        (True, 528.9, 2.29, 18, 12),
    ]:
        north = -663.645 if west else -665.435
        slab = Approach(0, north, 0, scene.objects['roads'], 0.28, 8.5)

        @lru_cache(maxsize=64)
        def ends(x):
            # Pick up the edge of the mortar bed. On the guardhouse side
            # use the brick height, ignoring the much higher wall faces.
            hit, p, _, _ = gate.ray_cast((x, north, 0.85), (0, 0, -1))
            if not hit:
                raise ValueError(('Gate deck', x, north))
            d, z = slab.kerb(x)
            return p.z + 0.006, d, z + 0.009

        def point(x, t):
            h, d, z = ends(x)
            return x, north - d * t, h + (z - h) * t

        for i in range(cols):
            a, b = (x0 + width * k / cols for k in (i, i + 1))
            for j in range(-1, rows):
                d = max(0, (j + 0.5 * (i % 2)) / rows)
                e = min(1, (j + 1 + 0.5 * (i % 2)) / rows)
                if d >= e:
                    continue
                edges = [0] if i == 0 else [2] if i == cols - 1 else []
                # A darker course at the public kerb.
                tint = '93766c' if j == rows - 2 else ROSE[(i * 13 + j * 5) % len(ROSE)]
                slab.tile(a, b, d, e, point, tint, edges)
        m.append(slab.m)
    m[0].extend(m[1])
    return m[0]


def east(scene, gate):
    red = scene.objects['site-mainwalk-1-0']
    x = (gate.bound_box[0][0] + gate.bound_box[6][0]) * 0.5
    verge = scene.objects['paving-campus-verge-2-0']
    # Arched walkways were cast with a small 1.3% fall to the street.
    kerb = Approach(0, 10, math.pi, scene.objects['roads'], 1, 11)
    outer = Approach(x + 4.4, 0, math.pi / 2, red, 65, 69)
    x0 = x + 4.388
    length = 67.1
    width = 2.76

    @lru_cache(maxsize=32)
    def end(r):
        y = 18.475 - r
        beyond, z = outer.kerb(y)
        return x + 4.4 + beyond, y, z + 0.007

    @lru_cache(maxsize=256)
    def edge(e):
        d, h = kerb.kerb(-e)
        n = 10 + d - 0.13
        # The grass shoulder extends almost to the red walk. Its narrow
        # crest is above terrain and runs obliquely along the outer edge.
        for dx in (-0.18, 0, 0.18):
            for dy in (-0.14, -0.07, 0, 0.07, 0.14):
                hit, p, _, _ = verge.ray_cast((e + dx, n + dy, 8), (0, 0, -1))
                if hit:
                    h = max(h, p.z + 0.016)
        return n, h

    def longitudinal(e, r):
        # Preserve a flat landing at the granite arch and a gradual
        # transition at the other end to the existing sloping red walk.
        last, far_n, far_z = end(r)
        q, h = edge(e)
        weight = max(0, 1 - (e - x0) / 5.2)
        away = max(0, 1 - (x0 + length - e) / 1.64)
        n = q - r
        z = h + 0.016 - 0.055 * r
        z += weight * (2.197 - z)
        return (
            e + away * (last - x0 - length),
            n + away * (far_n - n),
            z + away * (far_z - z),
        )

    count = 88
    us = sorted([x0 + length * i / count for i in range(count + 1)] + [885.17, 885.44])
    sections = [0, 0.105, 1.36, width - 0.085, width]
    for i, (a, b) in enumerate(zip(us, us[1:])):
        for j, (r, t) in enumerate(zip(sections, sections[1:])):
            tint = 'c2baad' if j in (0, 3) else RED[(i * 7 + 3 * j) % len(RED)]
            outside = [0] if not i else [2] if i == len(us) - 2 else []
            kerb.tile(
                a,
                b,
                r,
                t,
                longitudinal,
                tint,
                outside + ([3] if j == 0 else [1] if j == 3 else []),
                0.83,
            )

    for side, lo, hi in [(-1, 10.78, 13.36), (-1, 21.89, 24.25), (1, 22.61, 25.04)]:
        deck = Approach(x + 4.389 * side, 0, side * math.pi / 2, red, 0.01, 3.6)

        @lru_cache(maxsize=32)
        def ramp(u, t):
            d, z = deck.kerb(u)
            high = 2.196 if side == 1 else 2.31
            return *deck.xy(u, t * d), high + (z + 0.008 - high) * t

        us = sorted(side * (lo + i * (hi - lo) / 9) for i in range(10))
        for i, (a, b) in enumerate(zip(us, us[1:])):
            for j in range(4):
                deck.tile(
                    a,
                    b,
                    j / 4,
                    (j + 1) / 4,
                    ramp,
                    'c3bdad' if j == 0 else RED[(i + j) % 5],
                    [0] if i == 0 else [2] if i == 8 else [],
                    0.75,
                )
        kerb.m.extend(deck.m)
    return kerb.m


def gate_walks(scene):
    yield 'west-gate', '西门 · 鲁班路铺地与柱廊接坡', hardscape()
    for key, label, builder in [
        ('new-east-gate', '新东门 · 砖坡接路', xindong),
        ('east-gate', '东门 · 两侧步道衔接', east),
    ]:
        gate = next(o for o in scene.objects if o.get('landmark') == key)
        yield key, label, builder(scene, gate)
