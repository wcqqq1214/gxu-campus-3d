"""Residential elevations and courtyard of Guangxi University East Hall 27."""

import math


def dorm_window(wall, mesh, left, right, low, high, glass, trim, masonry, detail):
    """Build a recessed sash. Glazing and frame share edges within the opening."""
    depth = -0.24
    wall.reveal(mesh, left, right, low, high, depth, masonry)
    if not detail:
        wall.rect(mesh, left, right, low, high, depth, glass)
        return
    # A shallow stone sill occupies the lower part of the reveal.
    sill = low + 0.09
    wall.rect(mesh, left, right, low, sill, -0.025, masonry)
    wall.face(
        mesh,
        [
            (left, -0.025, sill),
            (right, -0.025, sill),
            (right, depth, sill),
            (left, depth, sill),
        ],
        masonry,
    )
    head = high - (high - low) * 0.24
    wall.rect(mesh, left, right, head - 0.027, head + 0.027, depth, trim)
    count = max(2, round((right - left) / 1.35))
    pitch = (right - left) / count
    for bottom, top in ((sill, head - 0.027), (head + 0.027, high)):
        cursor = left
        for i in range(1, count):
            at = left + i * pitch
            wall.rect(mesh, cursor, at - 0.026, bottom, top, depth, glass)
            wall.rect(mesh, at - 0.026, at + 0.026, bottom, top, depth, trim)
            cursor = at + 0.026
        wall.rect(mesh, cursor, right, bottom, top, depth, glass)


def residential_walls(mesh, polygon, height, shell, white, glass, trim, detail):
    from student_residences.east_high.wall import Wall

    outer, court = polygon
    for i, (start, end) in enumerate([(outer[0], outer[1]), *zip(court, court[1:])]):
        length = math.dist(start, end)
        normal = [(start[1] - end[1]) / length, (end[0] - start[0]) / length]
        wall = Wall(dict(start=start, end=end, normal=normal), 'court')
        if i == 0:
            # u runs north to south. The aerial reads south to north.
            south_bays = [
                (0.190, 0.238),
                (0.346, 0.438),
                (0.448, 0.538),
                (0.548, 0.637),
                (0.742, 0.789),
            ]
            bays = [
                ((1 - b) * length, (1 - a) * length) for a, b in reversed(south_bays)
            ]
            floors = [0.07, 3.64]
        else:
            count = max(1, round(length / 3.55))
            pitch = length / count
            bays = [((j + 0.21) * pitch, (j + 0.79) * pitch) for j in range(count)]
            floors = [3.64]
        floors.extend(3.64 + (height - 3.64) * k / 5 for k in range(1, 6))
        for floor, ceiling in zip(floors, floors[1:]):
            lo = floor + (ceiling - floor) * 0.24
            hi = floor + (ceiling - floor) * 0.76
            paint = white if floor < 1 else shell
            wall.rect(mesh, 0, length, floor, lo, 0, paint)
            wall.rect(mesh, 0, length, hi, ceiling, 0, paint)
            cursor = 0
            for left, right in bays:
                wall.rect(mesh, cursor, left, lo, hi, 0, paint)
                dorm_window(wall, mesh, left, right, lo, hi, glass, trim, paint, detail)
                cursor = right
            wall.rect(mesh, cursor, length, lo, hi, 0, paint)


def court_ground(mesh, ring, paint, colors, detail):
    # Normalised coordinates in the OSM inner ring. The two long sides
    # diverge slightly, so the ground follows both edges to their endpoints.
    nw, sw, se, ne = ring[:4]

    def point(u, v, h):
        return (
            *(
                (1 - u) * ((1 - v) * sw[i] + v * nw[i])
                + u * ((1 - v) * se[i] + v * ne[i])
                for i in (0, 1)
            ),
            h,
        )

    paving = paint('CourtPaving', (0.48, 0.47, 0.43), 0.90)
    lawn = paint('CourtLawn', (0.12, 0.24, 0.11), 0.96)
    kerb = paint('CourtEdge', (0.57, 0.55, 0.49), 0.88)
    leaf = paint('CourtCanopy', (0.081, 0.165, 0.088), 0.97)

    def strip(a, b, s0, s1, n0, n1, h, mat):
        mesh.face(
            [point(a, s0, h), point(b, s1, h), point(b, n1, h), point(a, n0, h)], mat
        )

    # The west end is a paved extension. Two clipped rectangular lawns
    # flank the crosswalk. Build the paving, kerb and lawn edge-to-edge.
    cursor = 0
    for start, end in ((0.157, 0.505), (0.557, 0.972)):
        strip(cursor, start, 0, 0, 1, 1, 0.095, paving)
        sections = [
            (start, 0.18, 0.815),
            (start + 0.008, 0.133, 0.862),
            (end - 0.008, 0.133, 0.862),
            (end, 0.18, 0.815),
        ]
        for (a, sa, na), (b, sb, nb) in zip(sections, sections[1:]):
            strip(a, b, 0, 0, sa, sb, 0.095, paving)
            strip(a, b, na, nb, 1, 1, 0.095, paving)
            strip(a, b, sa, sb, sa + 0.009, sb + 0.009, 0.095, kerb)
            strip(a, b, na - 0.009, nb - 0.009, na, nb, 0.095, kerb)
            strip(a, b, sa + 0.009, sb + 0.009, na - 0.009, nb - 0.009, 0.095, lawn)
        cursor = end
    strip(cursor, 1, 0, 0, 1, 1, 0.095, paving)

    for station in (0.243, 0.299, 0.349, 0.397, 0.652, 0.704, 0.752, 0.805, 0.855):
        x, y, _ = point(station, 0.49, 0)
        # Neither aerial resolves species or height. Shared silhouettes keep
        # both levels of detail consistent; trunks start at the lawn surface.
        mesh.cylinder(x, y, 0.795, 0.105, 1.4, colors['wood'], 7)
        mesh.ellipsoid(x, y, 2.15, 1.94, 1.74, 1.28, leaf, 10 if detail else 7, 4)


def roof_returns(mesh, height, deck, parapet):
    # Four pale-edged rectangular roof zones around the middle cross street.
    # Height is an allowance for a low upstand; aerials do not resolve its use.
    for mid in (-4.55, 38.0):
        for side in (-1, 1):
            y = mid + side * 8.37
            mesh.box(-35.9, y, height + 0.36, 7.2, 3.35, 0.42, parapet, bottom=False)
            mesh.box(-35.9, y, height + 0.59, 6.87, 3.04, 0.04, deck, bottom=False)
