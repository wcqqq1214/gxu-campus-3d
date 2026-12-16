"""Battered granite kerbs and paired drainage grates by the great lawn.

The gaps under the covers are modelled slots. Both curbs follow the road
crown instead of the lower DEM. Drop positions are inferred from the three
walks at Huixue. The older red sidewalk profiles and endpoints are retained.
"""

from court_surfaces import lit_surface
from geometry import Mesh
from lawn_drive import NORTH, SLOPE, SOUTH, centre


def cap(kerb, a, b, sign, color):
    def edge(n, height, sidewalk):
        # Drop the stone lip at the two junctions and at the hall approaches.
        gap = min(n - SOUTH, NORTH - n, abs(n + 510.725) - 3.1, abs(n + 551.65) - 1.52)
        taper = max(0.0, min(1.0, gap / 1.47))
        high = height + 0.021 + taper * (0.081 if sign > 0 else 0.061)
        outer = max(high, sidewalk + 0.024)
        return [
            (centre(n) + sign * u, n, h)
            for u, h in (
                (3.715, height - 0.131),
                (3.715, high - 0.012),
                (3.733, high),
                (3.982, outer),
                (4.003, outer - 0.013),
                (4.003, height - 0.131),
            )
        ]

    start, end = edge(*a), edge(*b)
    if sign < 0:
        start, end = end, start
    kerb.face(start[::-1], '9c9d92')
    kerb.face(end, 'a5a69e')
    for j, tint in enumerate(('8f918a', 'c4c4bb', color, 'c2c1b8', '93958e')):
        kerb.face([start[j], start[j + 1], end[j + 1], end[j]], tint)


def grate(m, x, n, z, tilt, cross):
    def xy(a, b, h):
        return x + a + SLOPE * b, n + b - SLOPE * a, z + h + tilt * b + cross * a

    def plate(u, v, w, d, h, tone):
        corners = [
            (u + a * w * 0.5, v + b * d * 0.5)
            for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        ]
        top = [xy(a, b, h) for a, b in corners]
        m.face(top, tone)
        for i, t in enumerate(top):
            a, b = corners[i - 1]
            c, e = corners[i]
            m.face([top[i - 1], xy(a, b, h - 0.023), xy(c, e, h - 0.023), t], '38403b')

    plate(0, 0, 0.442, 0.822, 0.009, '252a27')
    for s in (-1, 1):
        plate(0.212 * s, 0, 0.031, 0.841, 0.029, '626a66')
        plate(0, 0.406 * s, 0.394, 0.032, 0.029, '7b8079')
    plate(0, 0, 0.033, 0.778, 0.031, '565f5c')
    for k in range(-6, 7):
        plate(0, k * 0.06, 0.393, 0.032, 0.028, '616b68' if k % 2 else '666f69')


def borders(scene):
    road = scene.objects['roads']
    stone = Mesh()
    sidewalks = [
        scene.objects[key]
        for key in (
            'site-mainwalk--1--1',
            'site-mainwalk--1--2',
            'site-west-walk-grid-2-1',
            'site-west-walk-rongjiang-lawn',
        )
    ]

    def shoulder(x, n):
        return max(lit_surface(o, x, n) for o in sidewalks)

    def sample(x, n):
        ok, v, _, i = road.ray_cast((x, n, 10), (0, 0, -1))
        if not ok:
            raise ValueError(('Missing lawn road', x, n))
        key = road.data.materials[road.data.polygons[i].material_index].name
        if key not in {'curb', 'asphalt', 'roadYellow', 'lawnConcrete'}:
            raise ValueError(('Lawn road edge', x, n, key))
        return v.z

    for sign in (-1, 1):
        for j, n in enumerate(range(SOUTH, NORTH)):
            start, end = n + 0.006, n + 0.994
            heights = [
                (
                    s,
                    sample(centre(s) + sign * 3.855, s),
                    shoulder(centre(s) + sign * 4.082, s),
                )
                for s in (start, end)
            ]
            cap(
                stone,
                *heights,
                sign,
                ('bfbab1', 'bebcb3', 'b5b5ad', 'c3c1b6')[(j * 3 + j // 7) % 4],
            )
        for n in (-558.4, -535.8, -518.32, -495.73, -476.16):
            x = centre(n) + sign * 3.442
            z = sample(x, n)
            rise = (sample(x + 0.195, n) - sample(x - 0.195, n)) / 0.39
            tilt = (sample(x, n + 0.399) - sample(x, n - 0.399)) / 0.798
            grate(stone, x, n, z, tilt + SLOPE * rise, rise - SLOPE * tilt)
    return stone
