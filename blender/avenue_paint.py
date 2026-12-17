"""Observed white lines and crossings on the streets beside Yucai Plaza.

W01/W03 and E01–03 street views and the June 2025 ride show edge stripes,
paired crossings and a retained yellow centre line. Stationing is approximate.
Keep clear of side roads and set the paint on the real triangulated carriageway.
"""

from functools import cache

from geometry import Mesh

# Campus coordinates. X is linear over each measured, nearly straight segment.
# From south to north, gaps include road junctions and entrance drop kerbs.
STREETS = [
    (
        'junwu',
        '君武路',
        -457.27,
        -1036,
        -0.0086,
        (-1065.1, -1047.0),
        [(-1093, -1085), (-1057, -1044), (-998, -990), (-970, -964), (-938, -929)],
    ),
    (
        'chongwen',
        '崇文路',
        -294.82,
        -980,
        -0.0121,
        (-1037.2, -974.6, -956.55),
        [(-1098, -1090), (-1048, -1038), (-988, -984), (-964, -956), (-936, -930)],
    ),
]


def avenue_marks(road):
    @cache
    def asphalt(x, n):
        ok, point, _, face = road.ray_cast((x, n, 16), (0, 0, -1))
        if (
            ok
            and road.data.materials[road.data.polygons[face].material_index].name
            == 'asphalt'
        ):
            return point.z

    for key, name, origin, station, slope, crossings, openings in STREETS:
        mesh = Mesh()

        def at(u, n):
            return origin + (n - station) * slope + u, n - slope * u

        def rect(a, b, s, t, tint):
            pts = [at(a, s), at(b, s), at(b, t), at(a, t)]
            zz = [asphalt(*p) for p in pts]
            if None in zz:
                return False
            mid = asphalt(*at((a + b) / 2, (s + t) / 2))
            if mid is None or abs(mid - sum(zz) / 4) > 0.009:
                return False
            mesh.face([(*p, z + 0.014) for p, z in zip(pts, zz, strict=True)], tint)
            return True

        for side in (-1, 1):
            x = side * 2.56
            for j in range(-1092 * 2, -924 * 2):
                n = j / 2
                if any(a <= n + 0.25 <= b for a, b in openings):
                    continue
                if any(abs(n + 0.25 - c) < 2.7 for c in crossings):
                    continue
                rect(x - 0.064, x + 0.064, n, n + 0.5, 'e7e3d2')

        for n in crossings:
            for i in range(9):
                centre = (i - 4) * 0.808
                tint = ('ece7d3', 'e6e3d2', 'eae5d0')[i % 3]
                placed = 0
                for j in range(10):
                    s = n - 1.80 + j * 0.36
                    placed += rect(centre - 0.213, centre + 0.213, s, s + 0.36, tint)
                if placed != 10:
                    raise ValueError(
                        ('Crosswalk conflicts with existing paint', name, n, i, placed)
                    )
            for side in (-1, 1):
                # The limit line stops at the centre and spans only the
                # inbound lane. Keep it off the crossing itself.
                n0 = n - 3.05 * side
                if any(a <= n0 <= b for a, b in openings):
                    continue
                for j in range(6):
                    u = side * (0.225 + j * 0.425)
                    rect(u - 0.2125, u + 0.2125, n0 - 0.094, n0 + 0.094, 'e4dfcd')
        yield key, name, mesh
