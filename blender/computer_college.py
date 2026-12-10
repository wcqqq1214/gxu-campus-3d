"""North entrance of the computer college. The adjoining west wing is a separate ID."""

import json
import math
import sys
from functools import lru_cache
from pathlib import Path

from building_finishes import rgb
from college_details import pane, shell, sign
from computer_site import CENTER_X, COURT_Z, NORTH, WIDTH
from geometry import Mesh, material

# Storey centres above the building datum, read off the north frontage in
# Baidu street view (station 130811). The ground storey window is taller; the
# upper storeys repeat at about 3.65 m. Photo estimate.
STOREYS = (4.6, 8.65, 12.5, 16.15, 19.8, 23.45, 27.1, 30.6)
# Open top-floor gallery of the north frontage and the roof slab over it. The
# gallery floor is one sill height below the top-storey windows, so its parapet
# and the balcony railing further west end level with those sills.
GALLERY = (28.5, 32.2)
SLAB_TOP = 33.7
TOWER_TOP = 34.6
# North frontage from the east corner westward: pink corner tower, recessed
# glazed core, window wall. Widths are photo estimates.
TOWER_X = (-205.2, -194.78)
CORE_X = (-208.6, -205.2)
WALL_COLUMNS = tuple(-210.3 - i * 3.4 for i in range(7))
GALLERY_X = (-226.0, -205.2)
BAND_STEP = 1.21
# East glazed core, read off the alley views from station 130759: five bays
# recessed between two piers, over a rusticated stone plinth. Photo estimates;
# the bay width follows the mapped frontage, which is narrower than the real one.
CORE_BAYS = 5
CORE_PIER = 0.8
CORE_RECESS = 2.0
CORE_PLINTH = 1.74
CORE_COURSE = 0.28


@lru_cache(maxsize=1)
def ground_levels():
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / 'scripts'))
    from terrain_elevation import make_elevation

    return make_elevation(json.loads((root / 'public/data/terrain.json').read_text()))


def bed_exposed_walls(mesh, ring, datum, finish):
    # Extend the existing closed shell only where it would end above the
    # published ground. The eastern alley shows a stone plinth below windows.
    # The hidden southern return inherits this finish as an estimate.
    soil = ground_levels()
    for a, b in zip(ring, ring[1:]):
        if min(a[1], b[1]) > NORTH - 0.1 or max(a[0], b[0]) < -236:
            continue
        n = max(1, math.ceil(math.dist(a, b) / 2))
        pts = [
            (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
            for i in range(n + 1)
        ]
        for p, q in zip(pts, pts[1:]):
            top = datum - 0.50
            zp, zq = (min(top, soil(*v) - 0.18) for v in (p, q))
            if min(zp, zq) < top:
                # Clockwise ring: normal faces left of the edge.
                mesh.face([(*q, zq), (*p, zp), (*p, top), (*q, top)], finish)


def pier(mesh, x, y, w, d, bottom, top, finish):
    """A pier standing on the sloping alley ground: bedded like bed_exposed_walls."""
    soil = ground_levels()
    foot = min(
        bottom,
        min(soil(x + sx * w / 2, y + sy * d / 2) for sx in (-1, 1) for sy in (-1, 1))
        - 0.18,
    )
    mesh.box(x, y, (foot + top) / 2, w, d, top - foot, finish)


def remove_wall(mesh, a, b):
    index = next(
        i
        for i, face in enumerate(mesh.f)
        if {tuple(mesh.v[k][:2]) for k in face} == {tuple(a), tuple(b)}
    )
    del mesh.f[index], mesh.m[index]


def open_wall(mesh, a, b, p, q, bottom, top, finish):
    """Replace the wall quad of ring edge a-b by the parts a-p and q-b."""
    remove_wall(mesh, a, b)
    for start, end in ((a, p), (q, b)):
        mesh.face(
            [(*start, bottom), (*end, bottom), (*end, top), (*start, top)], finish
        )


def plinth_stone(C):
    """Rusticated brown stone of the glazed-core plinth; the palette has no match."""
    if 'computerPlinth' not in C:
        C['computerPlinth'] = material('computerPlinth', rgb('#92765a'), 0.95)
    return C['computerPlinth']


def roof_membrane(C):
    if 'computerRoofMembrane' not in C:
        C['computerRoofMembrane'] = material(
            'computerRoofMembrane', rgb('#625e57'), 0.92
        )
    return C['computerRoofMembrane']


def western_roof_field(mesh, C):
    """Split the main roof at the darker field seen behind the west cap."""
    from forecourt_road_bed import signed_area, split_convex

    ring = [(-235.8, -767.1), (-226.9, -767.1), (-226.9, -752.2), (-235.8, -752.2)]
    roof = C['paleRoof']
    membrane = roof_membrane(C)
    for index in reversed(range(len(mesh.f))):
        if mesh.m[index] != roof:
            continue
        points = [mesh.v[i] for i in mesh.f[index]]
        covered, remainder = split_convex(points, ring)
        if abs(signed_area(covered)) < 1e-8:
            continue
        del mesh.f[index], mesh.m[index]
        for piece in remainder:
            if abs(signed_area(piece)) >= 1e-8:
                mesh.face(piece, roof)
        mesh.face(covered, membrane)


def inset_coping(mesh, points, z, C, height=0.43):
    """Miter a narrow roof-edge upstand inside a clockwise roof outline."""
    normals = []
    for a, b in zip(points, points[1:]):
        length = math.dist(a, b)
        normals.append(((b[1] - a[1]) / length, (a[0] - b[0]) / length))
    inside = []
    for p, a, b in zip(points, normals[:1] + normals, normals + normals[-1:]):
        scale = 0.23 / (1 + math.fsum(x * y for x, y in zip(a, b)))
        inside.append(tuple(v + scale * (x + y) for v, x, y in zip(p, a, b)))
    top = z + height
    for a, b, c, d in zip(points, points[1:], inside[1:], inside):
        mesh.face([(*a, z), (*b, z), (*b, top), (*a, top)], C['gateStone'])
        mesh.face([(*c, z), (*d, z), (*d, top), (*c, top)], C['gateStone'])
        mesh.face([(*b, top), (*a, top), (*d, top), (*c, top)], C['gateTrim'])
    for a, b in ((inside[0], points[0]), (points[-1], inside[-1])):
        mesh.face([(*a, z), (*b, z), (*b, top), (*a, top)], C['gateStone'])


def recessed_window_rows(mesh, a, b, bottom, top, rows, lights, wall, C, depth):
    """Build the spandrels, jambs, reveals and glazing of one existing wall."""
    length = math.dist(a, b)
    tx, ty = ((b[i] - a[i]) / length for i in range(2))

    def point(u, z, d=0):
        return (a[0] + tx * u + ty * d, a[1] + ty * u - tx * d, z)

    def panel(left, right, low, high, finish, d=0):
        mesh.face(
            [
                point(left, low, d),
                point(right, low, d),
                point(right, high, d),
                point(left, high, d),
            ],
            finish,
        )

    last_head = bottom
    frame = C['libraryMullion']
    for sill, head in rows:
        panel(0, length, last_head, sill, wall)
        last_right = 0
        for left, right in lights:
            panel(last_right, left, sill, head, wall)
            corners = ((left, sill), (right, sill), (right, head), (left, head))
            for start, end in zip(corners, corners[1:] + corners[:1]):
                mesh.face(
                    [
                        point(*start),
                        point(*start, depth),
                        point(*end, depth),
                        point(*end),
                    ],
                    C['gateTrim'],
                )
            transom = sill + (head - sill) * 0.67
            jamb = 0.055
            glass = C['residenceGlass']
            panel(left, right, sill, sill + jamb, frame, depth)
            panel(left, right, head - jamb, head, frame, depth)
            panel(left, left + jamb, sill + jamb, head - jamb, frame, depth)
            panel(right - jamb, right, sill + jamb, head - jamb, frame, depth)
            panel(
                left + jamb,
                right - jamb,
                transom - 0.025,
                transom + 0.025,
                frame,
                depth,
            )
            panel(
                left + jamb,
                right - jamb,
                sill + jamb,
                transom - 0.025,
                glass,
                depth,
            )
            panel(
                left + jamb,
                right - jamb,
                transom + 0.025,
                head - jamb,
                glass,
                depth,
            )
            last_right = right
        panel(last_right, length, sill, head, wall)
        last_head = head
    panel(0, length, last_head, top, wall)


def computer_college(landmark, b, z, C, detail):
    m = shell(b, z, 32.4, C['gateStone'], C['paleRoof'])
    western_roof_field(m, C)
    f = Mesh()
    # Gallery 25 and the 180 degree view are taken NORTH of the building:
    # the pink mass on the left of the photograph is the geographic east end.
    north = NORTH
    ring = b['polygons'][0][0]
    ne, se = next(
        (a, c)
        for a, c in zip(ring, ring[1:])
        if min(a[0], c[0]) > -195 and abs(a[1] - c[1]) > 30
    )

    def east(y):
        """Mapped east wall line at the given northing."""
        return ne[0] + (se[0] - ne[0]) * (y - ne[1]) / (se[1] - ne[1])

    # Corner tower: taller than the rest, plain pink with tile bands on both
    # street faces and two narrow window columns beside the glazed core.
    tx0, tx1 = TOWER_X
    tower_n = north - 6.5
    tower_mid = (tower_n + north + 0.3) / 2
    m.box(
        (tx0 + tx1 + 0.15) / 2,
        tower_mid,
        z + (TOWER_TOP - 0.5) / 2,
        tx1 + 0.15 - tx0,
        north + 0.3 - tower_n,
        TOWER_TOP + 0.5,
        C['pink'],
    )
    m.box(
        (tx0 + tx1 + 0.15) / 2,
        tower_mid,
        z + TOWER_TOP + 0.05,
        tx1 - tx0 - 0.25,
        north - tower_n - 0.5,
        0.10,
        C['paleRoof'],
    )
    for i in range(26):
        band = z + 3.0 + i * BAND_STEP
        m.box(
            (tx0 + tx1 + 0.15) / 2,
            north + 0.35,
            band,
            tx1 + 0.15 - tx0,
            0.10,
            0.09,
            C['red'],
        )
        m.box(tx1 + 0.20, tower_mid, band, 0.10, north + 0.3 - tower_n, 0.09, C['red'])
    for level, h in enumerate(STOREYS):
        for x in (tx0 + 2.1, tx0 + 4.0):
            pane(
                f,
                x,
                north + 0.3,
                z + h,
                0.75,
                3.4 if level == 0 else 2.2,
                (0, 1),
                C,
                detail,
            )
    # Recessed glazed core between the tower and the window wall.
    cx0, cx1 = CORE_X
    m.box(
        (cx0 + cx1) / 2,
        north + 0.10,
        z + (GALLERY[1] + 2.0) / 2,
        cx1 - cx0,
        0.30,
        GALLERY[1] - 2.0,
        C['libraryMullion'],
    )
    m.box(cx0 - 0.3, north + 0.22, z + 15.95, 0.6, 0.45, 32.9, C['gateStone'])
    for level, h in enumerate(STOREYS):
        pane(
            f,
            (cx0 + cx1) / 2,
            north + 0.25,
            z + h,
            3.18,
            3.4 if level == 0 else 3.44,
            (0, 1),
            C,
            detail,
        )
    # Window wall: seven wide columns and two narrow ones at the west end.
    # The ground storey is the entrance glazing and the top storey is the open
    # gallery over the first five wide columns, with a balcony further west.
    west = min(p[0] for p in ring if p[1] > NORTH - 0.1)
    narrow = (west + 0.9, west + 2.2)
    for level, h in enumerate(STOREYS):
        if level == 0:
            continue
        for x in WALL_COLUMNS:
            if level == 7 and x > GALLERY_X[0]:
                continue
            pane(f, x, north, z + h, 1.95, 2.1, (0, 1), C, detail)
        for x in narrow:
            pane(f, x, north, z + h, 0.7, 2.1, (0, 1), C, detail)
    gx0, gx1 = GALLERY_X
    g0, g1 = GALLERY
    mid = (gx0 + gx1) / 2
    m.box(
        mid, north + 0.05, z + (g0 + g1) / 2, gx1 - gx0, 0.10, g1 - g0, C['huicuiFrame']
    )
    for x in (gx0, gx1, *WALL_COLUMNS[:5]):
        m.box(x, north + 0.35, z + (g0 + g1) / 2, 0.40, 0.70, g1 - g0, C['gateStone'])
    m.box(mid, north + 0.74, z + g0 + 0.525, gx1 - gx0, 0.12, 1.05, C['gateTrim'])
    # The eave stops at the tower's west face instead of crossing in front of it.
    m.box(
        (gx0 - 1.0 + gx1) / 2,
        north + 1.30,
        z + (SLAB_TOP + 32.4) / 2,
        gx1 - gx0 + 1.0,
        3.8,
        SLAB_TOP - 32.4,
        C['gateTrim'],
    )
    # The eave carries on over the balcony, where it is a plain overhang.
    mid = (west + gx0 - 1.0) / 2
    m.box(
        mid,
        north + 0.40,
        z + (SLAB_TOP + 32.4) / 2,
        gx0 - 1.0 - west,
        2.0,
        SLAB_TOP - 32.4,
        C['gateTrim'],
    )
    mid = (west + gx0) / 2
    m.box(mid, north + 0.40, z + g0 - 0.10, gx0 - west, 0.80, 0.20, C['gateTrim'])
    m.box(mid, north + 0.74, z + g0 + 0.525, gx0 - west, 0.12, 1.05, C['gateTrim'])
    # East frontage: balcony stack, glazed core, pier colonnade with a
    # top-floor ribbon and the overhanging slab (brochure photo, alley views).
    by0, by1 = north - 11.5, tower_n
    mid = (by0 + by1) / 2
    m.box(east(mid) + 0.04, mid, z + 17.4, 0.08, by1 - by0, 29.6, C['huicuiFrame'])
    for h in STOREYS[1:]:
        m.box(
            east(mid) + 0.20, mid, z + h - 1.375, 0.40, by1 - by0, 1.05, C['gateTrim']
        )
    # Canopy top sits 5 cm below the lowest balcony parapet (z + 6.75).
    m.box(east(mid) + 0.95, mid, z + 6.55, 1.90, by1 - by0, 0.30, C['gateStone'])
    ky0, ky1 = north - 16.8, by0
    mid = (ky0 + ky1) / 2
    wall = east(mid)
    gy0, gy1 = ky0 + CORE_PIER, ky1 - CORE_PIER
    gmid = (gy0 + gy1) / 2
    gx = wall - CORE_RECESS
    top = z + 32.4
    # The core is cut back from the mapped wall line between the two piers.
    corner_n, corner_s = (east(ky1), ky1), (east(ky0), ky0)
    open_wall(m, ne, se, corner_n, corner_s, z - 0.5, top, C['gateStone'])
    m.face(
        [(gx, gy0, z - 0.5), (gx, gy1, z - 0.5), (gx, gy1, top), (gx, gy0, top)],
        C['gateStone'],
    )
    for y0, y1 in ((ky0, gy0), (gy1, ky1)):
        pier(
            m,
            (gx + wall + 0.02) / 2,
            (y0 + y1) / 2,
            wall + 0.02 - gx,
            y1 - y0,
            z - 0.5,
            top - 0.02,
            C['gateStone'],
        )
    # Four rusticated courses round the piers, their returns and under the glass.
    soil = ground_levels()
    stone = plinth_stone(C)
    plinth = z + CORE_PLINTH

    def courses(x0, x1, y0, y1, nx, ny):
        """Courses in the box x0..x1, y0..y1; alternate ones stand 3 cm proud."""
        for k in range(4):
            high = plinth - k * CORE_COURSE
            low = high - CORE_COURSE
            if k == 3:
                low = min(soil(x, y) for x in (x0, x1) for y in (y0, y1)) - 0.18
            step = 0.03 if k % 2 == 0 else 0.0
            m.box(
                (x0 + x1) / 2 + nx * step / 2,
                (y0 + y1) / 2 + ny * step / 2,
                (low + high) / 2,
                x1 - x0 + abs(nx) * step,
                y1 - y0 + abs(ny) * step,
                high - low,
                stone,
            )

    courses(wall + 0.02, wall + 0.08, ky0, gy0 + 0.09, 1, 0)
    courses(wall + 0.02, wall + 0.08, gy1 - 0.09, ky1, 1, 0)
    courses(gx, wall + 0.02, gy0, gy0 + 0.06, 0, 1)
    courses(gx, wall + 0.02, gy1 - 0.06, gy1, 0, -1)
    courses(gx, gx + 0.06, gy0, gy1, 1, 0)
    # Each storey is a clear light between frosted bands, with a tiled band at
    # the floor line and dark mullions on the five bays.
    floors = [z + (a + c) / 2 for a, c in zip(STOREYS, STOREYS[1:])]
    levels = [plinth, *(f - 0.15 for f in floors), z + 32.2]
    for low, high in zip(levels, levels[1:]):
        rows = (
            (low, low + 0.6, C['residenceGlass']),
            (low + 0.6, high - 0.6, C['huicuiFrame']),
            (high - 0.6, high, C['residenceGlass']),
        )
        for a, c, finish in rows:
            f.box(gx + 0.05, gmid, (a + c) / 2, 0.07, gy1 - gy0, c - a, finish)
        if detail:
            for rail in (low + 0.035, low + 0.6, high - 1.25, high - 0.6, high - 0.035):
                f.box(
                    gx + 0.095,
                    gmid,
                    rail,
                    0.09,
                    gy1 - gy0,
                    0.07,
                    C['libraryMullion'],
                )
    for floor in floors:
        f.box(gx + 0.11, gmid, floor, 0.14, gy1 - gy0, 0.30, C['gateTrim'])
    if detail:
        for j in range(CORE_BAYS + 1):
            f.box(
                gx + 0.10,
                gy0 + j * (gy1 - gy0) / CORE_BAYS,
                (levels[0] + levels[-1]) / 2,
                0.10,
                0.07,
                levels[-1] - levels[0],
                C['libraryMullion'],
            )
    ly0, ly1 = north - 40.3, ky0
    mid = (ly0 + ly1) / 2
    bay = (ly1 - ly0) / 7
    for j in range(8):
        # The last pier abuts the corner pier's north face instead of overlapping it.
        y = ly1 - j * bay + (0.25 if j == 7 else 0.0)
        pier(m, east(y) + 0.22, y, 0.44, 0.50, z - 0.5, z + 29.2, C['gateTrim'])
    r0 = STOREYS[-1] - 1.3
    m.box(
        east(mid) + 0.05,
        mid,
        z + (r0 + g1) / 2,
        0.10,
        ly1 - ly0,
        g1 - r0,
        C['huicuiFrame'],
    )
    m.box(east(mid) + 0.40, mid, z + 6.95, 0.80, ly1 - ly0, 0.30, C['gateTrim'])
    for level, h in enumerate(STOREYS):
        for j in range(7):
            y = ly1 - (j + 0.5) * bay
            pane(
                f,
                east(y),
                y,
                z + h,
                1.7,
                2.6 if level == 0 else 2.1,
                (1, 0),
                C,
                detail,
            )
    sy = north - 41.4
    pier(m, east(sy) + 0.15, sy, 0.30, 2.2, z - 0.5, z + 32.4, C['pink'])
    for i in range(26):
        m.box(east(sy) + 0.35, sy, z + 3.0 + i * BAND_STEP, 0.10, 2.2, 0.09, C['red'])
    m.box(
        east(mid) + 1.2,
        (ky1 + north - 42.5) / 2,
        z + 32.7,
        3.6,
        31.0,
        0.6,
        C['gateTrim'],
    )
    # The shallow reveals follow the visible side windows. The west return
    # retains its mapped setbacks and previously inferred bay centres.
    rear = Mesh()
    returns = [*ring[4:], ring[1]]
    for a, c in zip(returns, returns[1:]):
        remove_wall(m, a, c)
        length = math.dist(a, c)
        n = max(1, round(length / 4))
        width = min(2.15, length / n - 0.55)
        lights = []
        for j in range(n):
            centre = length * (j + 0.5) / n
            lights.append((centre - width / 2, centre + width / 2))
        recessed_window_rows(
            rear,
            a,
            c,
            z - 0.5,
            z + 32.4,
            [(z + h - 0.9, z + h + 0.9) for h in STOREYS],
            lights,
            C['gateStone'],
            C,
            0.26,
        )
    inset_coping(rear, returns, z + 32.4, C)
    m.add_part('主楼折翼窗洞与后檐', rear)
    # The glazed core's own plinth replaces the exposed wall along its bays.
    east_index = ring.index(ne)
    bed_exposed_walls(
        m,
        [corner_s, *ring[east_index + 1 :], *ring[1 : east_index + 1], corner_n],
        z,
        C['wallStone'],
    )
    x = CENTER_X
    entry_z = COURT_Z
    m.box(x, north + 1.54, entry_z + 0.25, WIDTH, 3.17, 0.90, C['gateJoint'])
    for i in range(4):
        h = (4 - i) * 0.175
        y = north + 3.125 + (i + 0.5) * 0.34
        # Dark riser face and pale stone nosing visible in stations 6 and 7.
        m.box(
            x,
            y,
            entry_z + (h - 0.025 - 0.20) / 2,
            WIDTH,
            0.34,
            h - 0.025 + 0.20,
            C['residencePodium'],
        )
        m.box(x, y + 0.008, entry_z + h - 0.0125, WIDTH, 0.356, 0.025, C['drainStone'])
    m.box(x, north + 1.67, entry_z + 4.25, 28.5, 3.72, 0.56, C['gateStone'])
    for px in (-232.57, -224.55, -216.54, -208.52):
        m.cylinder(px, north + 3.06, entry_z + 2.34, 0.43, 3.30, C['libraryStone'], 16)
        m.cylinder(px, north + 3.06, entry_z + 0.81, 0.51, 0.22, C['libraryStone'], 16)
    for px in (-230, -225.3, -220.6, -215.9, -211.2):
        pane(
            f,
            px,
            north,
            entry_z + 2.22,
            4.15,
            2.95,
            (0, 1),
            C,
            detail,
            C['huicuiFrame'],
        )
        if detail:
            for dx in (-1.37, 1.37):
                m.box(
                    px + dx, north + 0.27, entry_z + 2.22, 0.075, 0.08, 2.92, C['metal']
                )
    if detail:
        sign(
            f,
            '计算机与电子信息学院',
            x,
            north + 3.55,
            entry_z + 4.28,
            16,
            0.49,
            C['timeLetter'],
            math.pi,
        )
    # The north composition has an open roof gallery and a raised square
    # shelter west of it. Clear space and thin piers show below each cap.
    for x in (west + 1.6, gx0 - 1.6):
        for y in (north - 0.98, north - 4.15):
            m.box(x, y, z + 33.36, 0.42, 0.53, 1.96, C['gateStone'])
    m.box((west + gx0) / 2, north - 2.55, z + 34.52, 8.80, 7.20, 0.35, C['gateTrim'])
    m.add_part('计算机学院北立面', f)
    return m


RESEARCH_WING = 'way/880036328'
RESEARCH_WING_SETBACK = 1.55


def computer_west_outline(b):
    """Use the surveyed separation for both the shell and its window grid."""
    ring = b['polygons'][0][0]
    # The north photo shows a joint at the frontage, while the aerial shows
    # separate roof edges behind it. OSM uses one shared edge for both walls.
    outline = [
        (x - RESEARCH_WING_SETBACK, y) if i in (3, 4) else (x, y)
        for i, (x, y) in enumerate(ring)
    ]
    return {**b, 'polygons': [[outline]]}


def computer_west_wing(b, z, C, detail):
    """Keep the photographed north join and recess the wall behind it."""
    h = 30.5
    west, seam_n, seam_s = b['polygons'][0][0][2:5]
    m = shell(b, z, h, C['pink'], roof_membrane(C))
    # Set back the face of the join from the two frontages. Its concealed
    # depth and the wall setback are estimates from the aerial roof break.
    join = Mesh()
    left, right = seam_n[0] - 0.06, seam_s[0] + RESEARCH_WING_SETBACK + 0.06
    north, south = seam_n[1] - 0.70, seam_n[1] - 4.00
    bottom, top = z - 0.50, z + 29.25
    join.box(
        (left + right) / 2,
        (north + south) / 2,
        (bottom + top) / 2,
        right - left,
        north - south,
        top - bottom,
        C['gateStone'],
    )
    m.add_part('西邻楼北侧退进接缝', join)
    rear = Mesh()
    rear_end, west_return = b['polygons'][0][0][:2]
    remove_wall(m, seam_s, rear_end)
    # The university's fourth-teaching-building photo shows groups of three
    # narrow, transomed lights between wider pink masonry piers.
    length = math.dist(seam_s, rear_end)
    group_pitch = (length - 0.9) / 3
    light_pitch = group_pitch * 0.77 / 3
    lights = []
    for group in range(3):
        centre = 0.45 + (group + 0.5) * group_pitch
        for bay in (-1, 0, 1):
            mid = centre + bay * light_pitch
            width = light_pitch - 0.20
            lights.append((mid - width / 2, mid + width / 2))
    recessed_window_rows(
        rear,
        seam_s,
        rear_end,
        z - 0.5,
        z + h,
        [(z + 0.75 + level * 3.69, z + 2.97 + level * 3.69) for level in range(8)],
        lights,
        C['pink'],
        C,
        0.31,
    )
    inset_coping(rear, (seam_s, rear_end, west_return, west), z + h, C)
    # Two small roof enclosures at the courtyard side appear in all three
    # aerials. Their roof edges establish plan; height is estimated.
    rear.box(
        -264.4, -764.05, z + h + 0.33, 5.5, 4.45, 0.66, C['gateStone'], bottom=False
    )
    rear.box(-264.4, -764.05, z + h + 0.72, 5.7, 4.65, 0.14, roof_membrane(C))
    rear.box(
        -257.2, -763.90, z + h + 0.67, 5.6, 4.4, 1.34, C['gateStone'], bottom=False
    )
    rear.box(-257.2, -763.90, z + h + 1.40, 5.8, 4.6, 0.14, C['paleRoof'])
    m.add_part('西邻内院三联窗与屋面收边', rear)
    f = Mesh()
    x0, y = west
    width = seam_n[0] - x0
    spacing = width / 9
    for level in range(8):
        wall_z = z + 1.42 + level * 3.81
        for j in range(9):
            x = x0 + (j + 0.5) * spacing
            # Trees hide the ground-floor door positions; keep the darker
            # recessed bays without assigning an institute entrance or sign.
            pane(
                f,
                x,
                y,
                wall_z,
                2.46,
                2.37 if level else 2.62,
                (0, 1),
                C,
                detail,
                C['libraryMullion'] if not level else C['residenceGlass'],
            )
        if level:
            m.box(
                x0 + width / 2, y + 0.16, wall_z - 1.64, width, 0.44, 0.34, C['tenWall']
            )
    for j in range(10):
        m.box(x0 + j * spacing, y + 0.30, z + 14.68, 0.44, 0.74, 29.38, C['pink'])
    for j in range(6):
        m.box(
            x0 + 0.72 + j * 6.04, y - 0.42, z + 31.18, 0.34, 0.54, 1.37, C['gateStone']
        )
    m.box(x0 + width / 2, y - 0.82, z + 32.04, width + 1.28, 3.60, 0.35, C['gateTrim'])
    for j in range(9):
        x = x0 + (j + 0.5) * spacing
        m.box(x, y + 0.24, z + 29.55, 2.61, 0.49, 1.01, C['libraryMullion'])
    m.add_part('西邻研究楼北面柱网与凹窗', f)
    return m
