"""The narrow Biyun promenade opposite the glazed activity centre.

The tree belt and gaps are estimated from BV1US4y1V7dg at 00:31. Follow
the pre-existing shore rail, two surviving stretches of walk, and the
red sloping end of the causeway. No water or bridge geometry is replaced.
"""

from court_surfaces import lit_surface, skirt, stations
from student_court import mix
from student_lakeside import PLAN, causeway


def shore_walk(scene, bricks, trim):
    west = scene.objects['site-mainwalk-0-0']
    east = scene.objects['site-mainwalk-0--1']
    bridge = causeway(scene)
    # Parameters along the road, distance across to the outer edge, height
    # at each side. At five existing seams, measure the actual cut mesh.
    # Narrow the lakeside edge next to the three existing tree trunks.
    strips = [
        [
            (-59.2, 9.85, 3.467, 3.558),
            (-54.0, 9.85, 3.559, 3.584),
            (-48.0, 9.85, 3.683, 3.626),
            (-43.63, 9.85, 3.703, 3.629),
            (-41.226, 11.033, west, west),
        ],
        [
            (-26.52, 11.041, west, west),
            (-23.8, 10.018, 3.79, 3.656),
            (-18.6, 10.008, 3.776, 3.665),
            (-11.4, 9.86, 3.744, 3.636),
            (-6.86, 9.81, 3.725, 3.621),
            (-1.56, 10.26, 3.702, 3.637),
            (5.3, 10.18, 3.726, 3.642),
            (8.851, 11.033, east, east),
        ],
        [
            (17.659, 11.04, east, east),
            (19.9, 9.989, 3.844, 3.748),
            (24.1, 9.99, 3.899, 3.846),
            (29.5, 9.97, 4.081, 4.084),
            (33.0, 9.91, 4.267, 4.335),
            (36.0, 9.789, 4.432, 4.542),
            (38.14, 9.54, 4.513, 4.622),
            (39.797, 9.043, bridge, bridge),
        ],
    ]

    def edge(item, t):
        u, v, a, b = item
        n = -8.066 + (8.066 - v) * t
        if a is bridge:
            n = -7.975 + (7.975 - v) * t
            u += 0.047 * (n + 7.862)
        x, y = PLAN.xy(u, n)
        if isinstance(a, float):
            h = a + (b - a) * t
        else:
            h = lit_surface(
                a, x, y, {'pavingRed'} if a is bridge else {'yucaiSidewalkAggregate'}
            )
            if h < 1:
                raise ValueError(('Lost lakeside path', x, y))
            h += 0.012
        return x, y, h

    ts = stations(0, 1, 0.143)
    for strip in strips:
        left = [edge(strip[0], t) for t in ts]
        skirt(trim, left, 1.76, '8c8a82')
        for a, b in zip(strip, strip[1:]):
            end = [edge(b, t) for t in ts]
            begin = left
            u = a[0]
            for v in stations(a[0], b[0], 0.605)[1:]:
                right = [
                    mix(p, q, (v - a[0]) / (b[0] - a[0])) for p, q in zip(begin, end)
                ]
                for i, (p, q, r, s) in enumerate(zip(left, left[1:], right[1:], right)):
                    x, y = ts[i], ts[i + 1]
                    bricks.face(
                        [p, q, r],
                        None,
                        [
                            (u / 0.8, -x * 2.52),
                            (u / 0.8, -y * 2.52),
                            (v / 0.8, -y * 2.52),
                        ],
                    )
                    bricks.face(
                        [p, r, s],
                        None,
                        [
                            (u / 0.8, -x * 2.52),
                            (v / 0.8, -y * 2.52),
                            (v / 0.8, -x * 2.52),
                        ],
                    )
                skirt(trim, [right[0], left[0]], 1.76, '9a988c')
                skirt(trim, [left[-1], right[-1]], 1.76, '969484')
                left = right
                u = v
        skirt(trim, left[::-1], 1.76, '8c8a82')


def shore_trees(scene, trim):
    """Pockets leave the granite balustrade and centre sight line continuous."""
    from student_lakeside import local

    edge = scene.objects['site-biyun-lake']
    for u, v, h, kind in (
        (-57.7, -10.56, 8.68, 0),
        (-51.8, -10.56, 9.86, 0),
        (-46.2, -10.56, 8.2, 1),
        (-21.23, -10.93, 9.67, 0),
        (-16.07, -10.89, 8.81, 0),
        (-11.32, -10.94, 8.39, 1),
        (*local((270, 4)), 7.1, 1),
        (4.65, -11.08, 8.86, 0),
        (*local((295, -7)), 7.5, 1),
        (25.8, -10.91, 9.2, 0),
        (*local((305, -11)), 7.1, 1),
    ):
        x, n = PLAN.xy(u, v)
        z = lit_surface(edge, x, n, {'grass'})
        if z < 1:
            raise ValueError(('Moved Biyun bank', x, n))
        h0 = z + 0.067
        trim.cylinder(x, n, h0 - 0.119, 0.566, 0.228, '898d59', 14)
        trim.cylinder(x, n, h0 - 0.033, 0.473, 0.066, '665b43', 14)
        yield PLAN.tree(u, v, h, kind, h0)
