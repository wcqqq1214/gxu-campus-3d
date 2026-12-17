"""North square, in the local axes of the library.

At 02:01 in BV15V4y1u7Eo the stone steps are flanked by two separate beds.
The east one is shorter. The west one has a clear patch beside the steps and
tree cover at the far end. Their fronts sit slightly forward of the bottom
riser. There is an uninterrupted transverse pavement beyond both of them.
"""

import math
from functools import cache

from court_garden import hedge
from court_surfaces import Deck, lit_surface, open_tree_wells, panel, stations
from geometry import Mesh


def paving(scene, frame, ground):
    """Continuous ground to the kerb. Keep the opposite red walk intact."""
    granite = Mesh()
    road = scene.objects['roads']
    verge = scene.objects['paving-campus-verge-0-m2']
    axis = scene.objects['site-library-north']
    entrance = scene.objects['图书馆']

    def color(i, j, *_):
        return ('b5b0a5', 'b5b1a7', 'b6b2a8', 'b3afa4')[(3 * i + j + i * j) % 4]

    def edge(x, outer=False):
        # The narrow footpath returning from the west reaches the
        # plaza before the road. Keep its outer verge intact.
        if outer:
            return 59.915 + 0.041 * (x + 42)
        return 67.18 + 0.00514 * x

    @cache
    def levels(x, outer=False):
        low = 54.785 if x > 0 else 54.985
        e, n = frame.xy(x, low)
        surface = lit_surface(
            entrance, e, n, {'libraryCourtPaving', 'libraryPavingJoint'}
        )
        if not math.isfinite(surface):
            surface = ground(e, n) + 0.025
        start = max(surface, lit_surface(axis, e, n))
        e, n = frame.xy(x, edge(x, outer) + 0.09)
        finish = max(ground(e, n) + 0.025, lit_surface(road, e, n))
        return low, start, finish

    def west_link(x, y):
        # Carry the actual height of the high return over its shoulders,
        # without a sudden drop in the paving beside its T junction.
        if -50.1 < x < -34.1 and y > 54:
            band = lit_surface(verge, *frame.xy(x, y))
            leg = lit_surface(road, *frame.xy(-39.47, y), {'path'})
            station = 59.915 + 0.041 * (x + 42)
            run = lit_surface(road, *frame.xy(x, station + 0.33), {'path'})
            return max(
                band + 0.032,
                run - 0.078 * max(0, abs(y - station) - 0.62),
                leg - 0.08 * max(0, abs(x + 39.47) - 1.31),
            )
        return -math.inf

    def slab(x, t, outer=False):
        low, start, finish = levels(x, outer)
        y = low + t * (edge(x, outer) + 0.049 - low)
        e, n = frame.xy(x, y)
        h = max(
            start + (finish - start) * t,
            ground(e, n) + 0.023,
            west_link(x, y),
            lit_surface(road, e, n),
            lit_surface(axis, e, n),
        )
        return x, y, h + 0.018

    def wing(x, t, start=45.727):
        # Cover both of the existing court finishes with the same
        # 606 mm granite module. Tie straight into the garden edge.
        low, _, _ = levels(x)
        y = start + t * (low - start)
        if t == 1:
            return slab(x, 0)
        e, n = frame.xy(x, y)
        top = max(
            ground(e, n) + 0.025,
            lit_surface(entrance, e, n, {'libraryCourtPaving', 'libraryPavingJoint'}),
            lit_surface(axis, e, n),
        )
        return x, y, top + 0.023

    for x0, x1 in [
        (-49.98, -43.82),
        (-43.82, -13.036),
        (11.935, 50.182),
        (50.182, 53.69),
    ]:
        panel(
            granite,
            granite,
            stations(x0, x1, 0.455),
            stations(0, 1, 0.055),
            (lambda x, t: wing(x, t, 49.623)) if x0 == 50.182 else wing,
            color,
            depth=0.31,
        )
        panel(
            granite,
            granite,
            stations(x0, x1, 0.455),
            stations(0, 1, 0.046),
            (lambda x, t: slab(x, t, True)) if x1 == -43.82 else slab,
            color,
            depth=0.32,
        )

    return frame.place(granite)


def gardens(frame, ground, plants):
    grass = Mesh()
    roots = []

    def p(x, y):
        return x, y, ground(*frame.xy(x, y)) + 0.086

    def tint(i, j, *_):
        return ('788848', '74854a', '77864a', '768445')[(i + 2 * j) % 4]

    def bed(x0, x1, y0, y1):
        panel(
            grass,
            grass,
            stations(x0, x1, 0.57),
            stations(y0, y1, 0.51),
            p,
            tint,
            depth=0.18,
        )

    bed(-39.52, -15.384, 35.89, 45.716)
    bed(14.19, 35.66, 36.32, 45.735)
    bed(35.66, 36.254, 36.32, 43.486)
    bed(36.254, 39.427, 39.422, 43.486)
    deck = Deck.on_walk(grass)

    # Existing tall crowns are planted directly in the terrain. Add just
    # the lower clusters visible on the left of the aerial view, and the
    # low return behind the right corner. Leave both landing sides open.
    for x, y, h in [
        (17.94, 42.04, 6.17),
        (22.83, 41.49, 6.81),
        (25.91, 43.09, 5.03),
        (37.97, 42.08, 6.74),
        # Set the low crown midway between the tall trees at the west end.
        (-33.28, 44.02, 6.24),
        (-22.58, 39.06, 5.83),
    ]:
        roots.append(frame.tree(x, y, h, 0, deck.height(x, y)))

    def ribbon(plan, w, h):
        run = []
        for a, b in zip(plan, plan[1:]):
            n = math.ceil(math.dist(a, b) / 1.18)
            for i in range(n):
                run.append(
                    p(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
                )
        run.append(p(*plan[-1]))
        hedge(plants, run, w, h, lime=True)

    ribbon([(-16.05, 41.52), (-16.05, 45.11), (-38.93, 45.11)], 0.91, 0.61)
    ribbon(
        [
            (14.86, 41.17),
            (14.86, 45.14),
            (35.01, 45.14),
            (35.01, 42.86),
            (38.78, 42.86),
        ],
        0.93,
        0.59,
    )
    wells = [
        (x, y, 0.397)
        for x, y in [
            (174.7, -452),
            (164, -454),
            (170, -452.1),
            (233.4, -441.2),
            (228.3, -438.9),
        ]
    ]
    return open_tree_wells(frame.place(grass), wells), roots


def north_square(scene, ground, frame, plants):
    island, trees = gardens(frame, ground, plants)
    yield (
        'library-garden',
        '北门两翼草坪及树丛',
        island,
        'roads',
        {'GXU_CourtTrees': trees},
    )
    yield (
        'library-square',
        '北门两翼石铺广场至校道',
        paving(scene, frame, ground),
        'roads',
        {},
    )
