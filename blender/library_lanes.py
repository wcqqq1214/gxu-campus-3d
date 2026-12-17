"""Side drives, courts and drains in the surveyed axes of the library.

Photographs and approach directions are catalogued in library-site-paving.json.
The north-east court has stone and two yellow outlines. The west loading court
has a mottled, brushed finish running across its mouth. Interpolate the blind
corners between the photographed sections, leaving lawn beyond the edge stones.
"""

import math

from court_surfaces import Deck, existing_deck, lit_surface, panel, stations
from geometry import Mesh
from library_lane_details import east_landing, fittings, gallery_stones, planting
from library_lane_returns import lawn, south_corners


def west_grade(road, frame, x, y):
    # The west driveway continues over a raised path from the old road
    # network. Taper its crown through the adjoining car court as well.
    edge = -71.23 + 0.043 * (14 - y) + max(0, -y - 24) * 0.097
    top = lit_surface(road, *frame.xy(edge, y), {'path'})
    return top + 0.04 - 0.071 * max(0, x - edge - 0.94)


def side_lanes(scene, frame, ground, plants):
    roof = scene.objects['图书馆']
    road = scene.objects['roads']
    grass = scene.objects.get('paving-campus-verge-0-m2')
    saved = existing_deck(
        roof,
        {
            'libraryDriveConcrete',
            'libraryPavingJoint',
            'libraryPavingIron',
            'libraryPavingKerb',
            'libraryCourtPaving',
            'libraryPavingConcrete',
        },
        frame=frame,
    )

    def soil(x, y):
        return ground(*frame.xy(x, y))

    def level(x, y):
        pt = frame.xy(x, y)
        z = ground(*pt) + 0.05
        old = saved.bvh.ray_cast((x, y, 4.6), (0, 0, -1))[0]
        if old:
            z = max(z, old.z + 0.028)
        if x < -55:
            # The mapped west path sits on a bank. Carry its grade into the
            # forecourt, leaving the foot of the gallery free of a kerb.
            z = max(z, lit_surface(road, *pt) + 0.031)
            if grass:
                z = max(z, lit_surface(grass, *pt) + 0.043)
            if -25 < y:
                z = max(z, west_grade(road, frame, x, y))
        # Carry the gallery's stone plinth to the paving, including at
        # the returns of both wings. Taper each plane to the old ground
        # before it stops. The doors sit 130 mm above the plinth.
        if x < 0:
            z = max(
                z,
                # Carry the joint crowns across the sloping edges of the
                # existing apron at the southwest stair cheek.
                3.536 - 0.042 * max(0, -x - 32.3, x + 25, -44.2 - y, y + 35),
                3.59 - 0.052 * max(0, -52.91 - x, x + 31.71, -35.2 - y, y + 10),
                3.58
                - 0.009 * max(0, -x - 20.2)
                - 0.012 * max(0, -y - 45.24)
                - 0.04 * max(0, y + 35.194),
                # The old narrow path rides a bank through the west
                # turn. Follow its crown past both shoulders.
                3.55
                - 0.015 * max(0, -y - 23.5)
                - 0.048 * max(0, y + 23.5)
                - 0.049 * max(0, x + 67.25),
                3.508 - 0.011 * max(-x - 60, 0) - 0.031 * max(y + 44, 0),
            )
        else:
            z = max(
                z,
                3.59 - 0.048 * max(0, 35.44 - x, x - 54.4, -27.58 - y, y + 9.4),
                3.59 - 0.046 * max(0, 23.8 - x, x - 35.44, -35.194 - y, y + 27.58),
            )
            # The foreground walk-in falls eastward from the south steps
            # until it meets the rising path at x=30. Carry its last
            # two metres round the corner onto the east drive.
            if y < -24:
                z = max(
                    z,
                    3.57 - 0.055 * max(0, x - 23.8),
                    3.367 - 0.051 * abs(x - 33.75) - 0.039 * max(0, y + 45.8),
                    3.3041
                    - 0.0325 * max(0, 32 - x)
                    - 0.013 * max(0, x - 32)
                    - 0.0115 * max(0, -y - 44.152),
                )
        if x > 0 and 21.8 < y < 49.624:
            z = max(z, 3.94 - 0.092 * (x - 55.81))
        if x > 0 and y >= 49.623:
            # The square and the upper reading walk already land on the
            # terrain here. Do not carry the raised gallery datum outwards.
            z = ground(*pt) + 0.05
        return z

    cast, flags, trim, metal = Mesh(), Mesh(), Mesh(), Mesh()

    def shade(i, j, a, b):
        x = (a[0] + b[0]) / 2
        y = (a[1] + b[1]) / 2
        if x < 0 and (-10 < y < 0 and x > -68):
            # The loading apron darkens toward the recessed shutter.
            return ('a29783', 'a49986', 'a79c88', 'a39683')[(i + 3 * j + i * j) % 4]
        return ('bcae97', 'bbae96', 'beae95', 'bbaa92')[(i + 3 * j + i * j) % 4]

    def granite(i, j, *_):
        return ('aba799', 'ada897', 'aaa596', 'aea999')[(i + 3 * j + i * j) % 4]

    def strip(part, sections, density=0.62):
        # Northing, west edge, east edge. All neighbouring rows share
        # their end stations, including at the turn into each courtyard.
        count = max(1, math.ceil(max(b - a for _, a, b in sections) / density))
        rows = []
        for (v, l, r), (w, ll, rr) in zip(sections, sections[1:]):
            for k in stations(v, w, density)[:-1]:
                t = (k - v) / (w - v)
                rows.append((k, l + (ll - l) * t, r + (rr - r) * t))
        rows.append(sections[-1])

        def at(i, row):
            y, a, b = row
            x = a + (b - a) * i / count
            return x, y, level(x, y)

        panel(
            part,
            part,
            range(count + 1),
            rows,
            at,
            shade if part is cast else granite,
            depth=0.56,
        )

    # East. The lane sweeps out from the south corner and touches the
    # masonry cheek beside the gallery, then continues to the bookshop.
    strip(
        cast,
        [
            (-36.92, 47.84, 54.68),
            (-32.36, 53.21, 61.7),
            (-27.55, 56.25, 65.449),
            (-23.1, 58.11, 66.17),
            (-15.5, 60.34, 67.46),
            (-9.54, 61.05, 67.98),
            (-6.86, 62.01, 68.13),
            (-1.81, 62.68, 68.413),
            (0.433, 62.443, 68.36),
            (16.92, 62.443, 68.21),
            (21.96, 62.443, 68.041),
            (22.05, 62.941, 68.036),
            (35, 62.941, 67.168),
            (49.623, 62.941, 66.31),
        ],
        0.467,
    )
    strip(
        flags,
        [(-36.92, 35.409, 47.84), (-32.36, 35.409, 53.21), (-27.55, 35.409, 56.25)],
    )
    strip(
        flags,
        [
            (-27.55, 53.702, 56.25),
            (-23.1, 53.702, 58.11),
            (-15.5, 53.702, 60.34),
            (-9.54, 53.702, 61.05),
        ],
    )
    strip(
        flags,
        [(-9.54, 38.78, 61.05), (-6.86, 38.78, 62.01), (-1.81, 38.78, 62.68)],
        0.444,
    )
    strip(flags, [(-1.81, 62.43, 62.68), (0.443, 62.43, 62.47)], 0.35)
    strip(cast, [(49.623, 53.69, 66.31), (53.45, 53.69, 65.83), (56.14, 53.69, 62.68)])

    # West. Pavement on the same plane as the road and old wash at the
    # court mouth. Return along the wing in the shade of the existing trees.
    strip(
        cast,
        [
            (-23.61, -71.442, -64.71),
            (-17.04, -71.697, -64.29),
            (-13.66, -71.732, -63.224),
            (-10.44, -71.78, -61.11),
            (-7.24, -71.901, -60.86),
            (-1.72, -72.48, -60.86),
            (0.457, -72.61, -65.23),
            (18.43, -73.39, -65.245),
            (20.707, -73.409, -65.245),
        ],
        0.505,
    )
    strip(
        cast,
        [
            (20.707, -73.409, -68.55),
            (32.74, -73.577, -68.55),
            (40.67, -73.77, -68.55),
            (45.727, -73.92, -68.55),
            (48.45, -74.04, -69.54),
            (52.07, -74.166, -71.88),
        ],
        0.505,
    )
    strip(
        cast,
        [(-10.44, -61.11, -38.229), (-7.24, -60.86, -38.229), (-1.72, -60.86, -38.229)],
        0.481,
    )
    strip(cast, [(-1.72, -60.86, -38.229), (0.457, -65.23, -38.229)])
    strip(
        flags,
        [
            (-23.61, -64.71, -52.016),
            (-17.04, -64.29, -52.016),
            (-13.66, -63.224, -52.016),
            (-10.44, -61.11, -52.016),
        ],
    )
    gardens, roots = planting(frame, level, plants)
    south_corners(cast, flags, trim, strip, level, shade, soil, gardens)

    def deck(mesh):
        return Deck.on_walk(mesh)

    slabs, concrete = deck(flags), deck(cast)
    gallery_stones(roof, frame, trim)
    east_landing(slabs, trim, metal)
    fittings(slabs, concrete, trim, metal)
    flags, extra = lawn(frame, plants, soil, flags, slabs, trim, gardens)
    roots.extend(extra)

    for name, label, m, layer, details in [
        ('library-lane', '东西两侧拉毛混凝土与卸货院', cast, 'roads', {}),
        ('library-flags', '东院与两翼回廊石铺地', flags, 'roads', {}),
        ('library-returns', '东侧平台、挡墙、车位边线和排水沿', trim, 'roads', {}),
        ('library-fittings', '院内护栏、检修盖、雨水箅子', metal, 'buildings', {}),
        (
            'library-verge',
            '通道外侧树带和树池',
            gardens,
            'roads',
            {'GXU_CourtTrees': roots},
        ),
    ]:
        yield name, label, frame.place(m), layer, details
