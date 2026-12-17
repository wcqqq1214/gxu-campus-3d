"""Luban Road entrance, in project metres.

The five canopies originally stood on one local datum. The road mesh is
nearly two metres higher at the north corner than at the south. Share the
same grade between the furniture in both gate LODs and the paving layer.
The hardscape extent follows westGateStreet2016Paving and the gate study.
The levels below are sections of our road mesh, not a site survey.
"""

from bisect import bisect_right

from mathutils.bvhtree import BVHTree

from geometry import MATERIALS, Mesh

# Easting, northing and elevation at the driveway kerbs. Keep the two
# short returns where the carriageway changes width at the white posts.
NORTH = (
    (-830.165, -229.123, 1.259),
    (-829, -229.136, 1.163),
    (-828.1, -229.146, 1.09),
    (-827, -229.158, 0.99),
    (-826, -229.17, 0.918),
    (-825.26, -229.178, 0.877),
    (-823, -229.204, 0.825),
    (-822, -229.215, 0.815),
    (-817.47, -229.267, 0.787),
    (-817.45, -229.717, 0.758),
    (-816, -229.733, 0.733),
    (-815.6, -229.738, 0.702),
    (-815, -229.738, 0.681),
    (-812.62, -229.727, 0.65),
    (-808.47, -229.705, 0.597),
)
SOUTH = (
    (-828.793, -238.016, 1.008),
    (-826, -238.044, 0.692),
    (-825.25, -238.052, 0.609),
    (-824, -238.067, 0.522),
    (-823, -238.078, 0.479),
    (-822, -238.09, 0.45),
    (-817.28, -238.143, 0.392),
    (-816.7, -238.15, 0.385),
    (-816.68, -237.70, 0.383),
    (-815.6, -237.712, 0.376),
    (-811.6, -237.695, 0.403),
    (-808, -237.677, 0.499),
    (-806.706, -237.67, 0.543),
)
# At the western edge sample against the slant of Luban Road.
STREET = (
    (-245.36, -827.746, 0.57),
    (-244, -827.936, 0.615),
    (-243, -828.077, 0.665),
    (-241, -828.358, 0.803),
    (-238.016, -828.793, 1.008),
    (-229.123, -830.165, 1.259),
    (-228, -830.365, 1.323),
    (-226, -830.727, 1.546),
    (-224, -831.09, 1.717),
    (-219, -831.995, 2.099),
)


def mix(a, b, w):
    return a + (b - a) * max(0, min(1, w))


def section(rows, key):
    i = max(1, min(len(rows) - 1, bisect_right(rows, (key,))))
    a, b = rows[i - 1], rows[i]
    t = (key - a[0]) / (b[0] - a[0])
    return mix(a[1], b[1], t), mix(a[2], b[2], t)


def apron(x, y, side):
    """Pad under the tents, blending out to the street and driveway."""
    kerb, z = section(side, x)
    west, h = section(STREET, y)
    if side is NORTH:
        flat = 0.957 - 0.038 * (x + 820) + 0.049 * (y + 224)
        edge, end = -825.26, -225.83
    else:
        flat = mix(0.371, 0.56 + 0.052 * (y + 244.85), (-x - 821.5) / 6)
        edge, end = -827.36, -238.85
    near = mix(0, 1, (y - end) / (kerb - end))
    left = mix(0, 1, (edge - x) / (edge - west))
    slab = mix(flat, z + 0.011, near)
    # Interpolate the corner without raising one kerb by the rise of
    # the other. On each boundary its own section gets the whole weight.
    if left == 1:
        return h + 0.012
    return mix(slab, h + 0.012, left * (1 - near) / (1 - left * near))


def seat_equipment(mesh, datum):
    """Preserve the gate wing, arch, name wall and all horizontal positions."""
    pad = hardscape()
    tree = BVHTree.FromPolygons(pad.v, pad.f)

    def seat_z(x, y, fallback):
        hit, _, _, _ = tree.ray_cast((x, y, 4), (0, 0, -1))
        return hit.z if hit else fallback

    mats = [None] * len(mesh.v)
    for face, mat in zip(mesh.f, mesh.m, strict=True):
        label = MATERIALS[mat].name.split('.')[0]
        for i in face:
            mats[i] = label

    def seat(x, y, z, material):
        if x > -807 or x < -830:
            return z
        north = y > -226 and -824.5 < x < -818.7
        south = y < -238.8 and x < -821.48
        if (north or south) and material not in {
            'path',
            'stone',
            'marble',
            'bronze',
            'stoneSeam',
        }:
            canopy = material in {'aluminium', 'fabric', 'fabricEdge'}
            foot = datum + (0.03 if canopy else 0)
            side = NORTH if north else SOUTH
            floor = seat_z(x, y, apron(x, y, side))
            if canopy and z > 1.9:
                # The uprights have unequal exposed lengths but each roof
                # is level. Boundaries are the seams in the authored cloth.
                if north:
                    cx, cy = (
                        (-820.12, -224.41)
                        if x > -821.57
                        else (-823.05, -220.39 if y > -221.762 else -223.13)
                    )
                else:
                    cx, cy = -825.8, -240.41 if y > -241.77 else -243.12
                floor = apron(cx, cy, side) + 0.048
            return z + floor - foot - 0.002
        if material in {'dark', 'curtain', 'paleRoof', 'white'}:
            if x < -816.8 and -229.95 < y < -228.3:
                return z + seat_z(x, y, apron(x, y, NORTH)) - datum - 0.009
            if -238.79 < y < -237.75:
                return z + seat_z(x, y, apron(x, y, SOUTH)) - datum - 0.009
            if x > -812.9 and -232.6 < y < -226.36 and z < 1.5:
                drive = 0.56 + 0.026 * (y + 232.5) - 0.006 * (x + 810)
                return z + seat_z(x, y, drive) - datum - 0.008
        if -816.8 < x < -816.3 and -231.43 < y < -229.1:
            deck = 0.727 + 0.062 * (y + 230) if y < -229.73 else apron(x, y, NORTH)
            return z + deck - datum - 0.036
        if -821.48 < x < -817.91 and -237.49 < y < -235:
            # The small island has a level top with a buried base.
            return 0.39 if z < datum + 0.02 else z + 0.18
        return z

    mesh.v = [
        (x, y, seat(x, y, z, mat)) for (x, y, z), mat in zip(mesh.v, mats, strict=True)
    ]


def hardscape():
    # The inner walkway already has a short red brick connector on the
    # north. Stop on its first course, and clear the hedge south of the drive.
    mesh = Mesh()
    stone = ('b9b3a7', 'b3b1a7', 'b3aea3', 'b6b2a9', 'b9b4aa', 'b5afa7')
    for side in (NORTH, SOUTH):
        north = side is NORTH
        toe, back, join = (
            (-225.83, -218.27, -812.62) if north else (-238.85, -245.36, -817.28)
        )
        start, end = side[0][0], side[-1][0]
        pad = -825.26 if north else -827.36
        anchors = sorted({pad, join, *(p[0] for p in side)})
        xs = [start]
        for a, b in zip(anchors, anchors[1:]):
            steps = max(1, round((b - a) / 0.72))
            xs.extend(mix(a, b, i / steps) for i in range(1, steps + 1))

        def point(x, band, u):
            kerb, _ = section(side, x)
            y = mix(kerb, toe, u) if band == 0 else mix(toe, back, u)
            if x > join:
                w = (x - join) / (end - join)
                if north:
                    grade = apron(join, y, side)
                    return (
                        x,
                        mix(y, mix(-229.5, -227.4, u), w),
                        mix(grade, mix(0.458, 0.389, u), w),
                    )
                y = mix(y, mix(-237.676, -239.07, u), w**4)
                height = apron(x, y, side)
                return x, y, mix(height, mix(0.55, 0.361, u), w**4)
            if x < pad:
                t = (pad - x) / (pad - start)
                if north and band == 1:
                    y -= t * u * 1.17  # clear the Luban Road palm
                edge, _ = section(STREET, y)
                x = mix(pad, edge, t)
            return x, y, apron(x, y, side)

        for i, (left, right) in enumerate(zip(xs, xs[1:])):
            if north and left >= join:
                # The colonnade walk is lower than the carriageway. A
                # tapered kerb closes the gap at the first red brick.
                rim = []
                for x in (left, right):
                    _, y, _ = point(x, 0, 0)
                    n, z = section(NORTH, x)
                    rim.extend([(x, n, z + 0.011), (x, y, z + 0.011)])
                a, c, b, d = rim
                mesh.face([a, b, d] if left == join else [a, b, d, c], 'aaa394')
                mesh.face(
                    [d, (*d[:2], d[2] - 0.55), (*c[:2], c[2] - 0.55), c], '918a7d'
                )
                if right == end:
                    mesh.face(
                        [b, (*b[:2], b[2] - 0.55), (*d[:2], d[2] - 0.55), d], '918a7d'
                    )
            for band, rows in enumerate((6 if north else 2, 13 if north else 11)):
                if band and right > join:
                    continue
                for j in range(rows):
                    top = [
                        point(x, band, k / rows)
                        for k in (j, j + 1)
                        for x in (left, right)
                    ]
                    a, b, c, d = top
                    color = stone[(i * 53 + j * 13 + i * j) % len(stone)]
                    if not band and not j:
                        color = '928d83'
                    elif i in (0, 1) or (band and j == rows - 1):
                        color = 'a6a094'
                    elif left >= join:
                        color = ('a87264', 'aa7869', 'ac7b68')[(i + j) % 3]
                    mesh.face([a, b, d, c] if north else [b, a, c, d], color)
                    # Close only exposed edges. A skirt down to the terrain
                    # hides the step at the back of the name wall.
                    rims = []
                    if left == start:
                        rims.append((c, a))
                    if not band and j == 0 and not (north and left >= join):
                        rims.append((a, b))
                    if right == end or (band and right == join):
                        rims.append((b, d))
                    if j == rows - 1 and (band or left >= join):
                        rims.append((d, c))
                    for p, q in rims:
                        if not north:
                            p, q = q, p
                        mesh.face(
                            [p, (*p[:2], p[2] - 0.84), (*q[:2], q[2] - 0.84), q],
                            '918a7d',
                        )
    return mesh
