"""North entrance of the computer college. The adjoining west wing is a separate ID."""

import json
import math
import sys
from functools import lru_cache
from pathlib import Path

from building_finishes import rgb
from college_details import pane, shell
from computer_site import CENTER_X, COURT_Z, NORTH, WIDTH
from computing_bays import BayWall
from geometry import Mesh, material
from humanities_facades import finish

# Storey centres above the building datum, read off the north frontage in
# Baidu street view (station 130811). The ground storey window is taller; the
# upper storeys repeat at about 3.65 m. Photo estimate.
STOREYS = (4.6, 8.65, 12.5, 16.15, 19.8, 23.45, 27.1, 30.6)
# Open top-floor gallery of the north frontage and the roof slab over it. The
# gallery floor is one sill height below the top-storey windows, so its parapet
# and the balcony railing further west end level with those sills.
GALLERY_FLOOR = 28.5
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


def north_tower(m, z, C, detail):
    """Pink tiled corner. The paired slots cut through the horizontal courses."""
    left, right = TOWER_X
    right += 0.15
    front, back = NORTH + 0.30, NORTH - 6.5
    face = BayWall(m, (0, front), (1, front), z, detail)
    side = BayWall(m, (right, front), (right, back), z, detail)
    pink = C['pink']
    seam = finish(C, 'computerTerracottaJoint', rgb('#b18576'), 0.83)
    stone = plinth_stone(C)
    m.face(
        [
            (x, y, z + TOWER_TOP)
            for x, y in ((left, back), (right, back), (right, front), (left, front))
        ],
        C['paleRoof'],
    )
    for a, b in (((right, back), (left, back)), ((left, back), (left, front))):
        wall = BayWall(m, a, b, z, detail)
        wall.panel(0, wall.length, -0.5, TOWER_TOP, pink)
    for wall, a, b in ((face, left, right), (side, 0, side.length)):
        wall.panel(a, b, -0.5, 2.48, stone)
        if detail:
            for h in (1.66, 1.94, 2.22):
                wall.panel(a, b, h, h + 0.04, C['huicuiFrame'], -0.025)
    # Two additional slots are visible only at grade (gallery 25).
    rows = []
    for level, h in enumerate(STOREYS):
        slots = (1.8, 3.2) if level else (1.8, 3.2, 6.2, 7.6)
        half = 1.68 if not level else 1.08
        low, high = h - half, h + half
        ends = [left]
        for offset in slots:
            x = left + offset
            ends.extend((x - 0.41, x + 0.41))
            face.reveal(x - 0.41, x + 0.41, low, high, 0.24, pink)
            face.glazing(
                x - 0.41,
                x + 0.41,
                low,
                high,
                0.24,
                C['huicuiFrame'],
                C['libraryMullion'],
                1,
                (h - 0.4, h + 0.4),
            )
        rows.append((low, high, [*ends, right]))
    # Tile joints are flush bands, ending at each jamb.
    marks = [3.0 + i * BAND_STEP for i in range(26)]
    cuts = sorted(
        {
            2.48,
            TOWER_TOP,
            *(h for h in marks for h in (h, h + 0.067)),
            *(h for low, high, _ in rows for h in (low, high)),
        }
    )
    for low, high in zip(cuts, cuts[1:]):
        mid = (low + high) / 2
        mat = seam if any(h < mid < h + 0.067 for h in marks) else pink
        ends = next((s for a, b, s in rows if a < mid < b), (left, right))
        for a, b in zip(ends[::2], ends[1::2]):
            face.panel(a, b, low, high, mat)
        side.panel(0, side.length, low, high, mat)


def facade_units(m, z, C):
    """Outdoor units by window, east to west, as seen from the north court."""
    for level, columns in enumerate(
        ((2, 4), (1, 5), (0, 4, 5), (2, 5), (0, 1, 2, 4), (1, 2, 4, 5)), 1
    ):
        for j in columns:
            x = WALL_COLUMNS[j] + (0.58 if j in (1, 4) else -0.46)
            h = z + STOREYS[level] - 1.36
            m.box(x, NORTH + 0.215, h, 0.89, 0.43, 0.55, C['gateTrim'])
            m.box(x, NORTH + 0.23, h - 0.31, 0.98, 0.49, 0.07, C['metal'])
            cx = x + 0.135
            m.face(
                [
                    (
                        cx + 0.215 * math.cos(i * math.tau / 12),
                        NORTH + 0.445,
                        h - 0.215 * math.sin(i * math.tau / 12),
                    )
                    for i in range(12)
                ],
                C['huicuiFrame'],
            )
            for offset in (-0.11, 0, 0.11):
                m.face(
                    [
                        (cx + u, NORTH + 0.46, h + offset + t)
                        for u, t in (
                            (-0.19, -0.014),
                            (-0.19, 0.014),
                            (0.19, 0.014),
                            (0.19, -0.014),
                        )
                    ],
                    C['metal'],
                )


def north_front(m, ring, z, C, detail):
    west = ring[2][0]
    wall = BayWall(m, (0, NORTH), (1, NORTH), z, detail)
    ivory, frame = C['gateStone'], C['huicuiFrame']
    cx0, cx1 = CORE_X
    gx0, gx1 = GALLERY_X
    g0 = GALLERY_FLOOR
    # Fold the front plane back onto the slightly skewed footprint.
    m.face(
        [
            (*ring[2], z + 32.4),
            (*ring[3], z + 32.4),
            (ring[3][0], NORTH, z + 32.4),
            (west, NORTH, z + 32.4),
        ],
        ivory,
    )
    for end, x in ((ring[2], west), (ring[3], ring[3][0])):
        m.face(
            [
                (*end, z - 0.5),
                (x, NORTH, z - 0.5),
                (x, NORTH, z + 32.4),
                (*end, z + 32.4),
            ],
            ivory,
        )
    north_tower(m, z, C, detail)
    # Tall curtain wall between the two masses, with opaque floor bands.
    wall.panel(cx0, cx1, -0.5, 1.95, plinth_stone(C))
    wall.reveal(cx0, cx1, 1.95, 32.4, 1.16, ivory)
    levels = (1.95, 6.68, 10.6, 14.35, 18, 21.65, 25.3, 28.95, 32.4)
    for a, b in zip(levels, levels[1:]):
        wall.glazing(
            cx0,
            cx1,
            a,
            b - 0.74,
            1.16,
            frame,
            C['libraryMullion'],
            4,
            (a + 0.93, b - 1.52),
        )
        wall.glazing(cx0, cx1, b - 0.74, b, 1.16, frame, C['residenceGlass'], 4, ())
    # The canopy masks the junction of the renovated lobby and window wall.
    sill = COURT_Z + 4.20 - z
    lights = [(west + 0.68, west + 1.46), (west + 2.18, west + 2.96)]
    lights.extend((x - 1.04, x + 1.04) for x in reversed(WALL_COLUMNS))
    for i, h in enumerate(STOREYS[1:], 1):
        end = cx0 if i < 7 else gx0
        low, high = h - 1.08, h + 1.08
        wall.panel(west, end, sill, low, ivory)
        start = west
        for j, (a, b) in enumerate(lights):
            if b > end:
                break
            wall.panel(start, a, low, high, ivory)
            wall.reveal(a, b, low, high, 0.25, C['gateJoint'])
            glass = (C['libraryMullion'], C['residenceGlass'], C['glass'])[
                (i + 2 * j + j * i) % 3
            ]
            wall.glazing(
                a, b, low, high, 0.25, frame, glass, 1 if j < 2 else 3, (h + 0.39,)
            )
            start = b
        wall.panel(start, end, low, high, ivory)
        sill = high
        if i == 6:
            wall.panel(gx0, cx0, sill, g0, ivory)
    wall.panel(west, gx0, sill, 32.4, ivory)
    # Recess the gallery doors behind square piers; guardrail stays open.
    wall.reveal(gx0, cx0, g0, 32.4, 1.9, ivory)
    wall.glazing(gx0, cx0, g0, 32.4, 1.9, frame, C['libraryMullion'], 15, (30.98,))
    for x in (gx0, cx0, *WALL_COLUMNS[:5]):
        m.box(x, NORTH - 0.25, z + (g0 + 32.4) / 2, 0.36, 0.5, 32.4 - g0, ivory)
    m.box((west + cx0) / 2, NORTH + 0.10, z + g0 - 0.10, cx0 - west, 0.50, 0.20, ivory)
    for h in (g0 + 0.18, g0 + 1.07):
        m.box(
            (west + cx0) / 2, NORTH + 0.27, z + h, cx0 - west, 0.085, 0.085, C['metal']
        )
    n = 90 if detail else 20
    for j in range(n + 1):
        x = west + 0.05 + (cx0 - west - 0.1) * j / n
        if detail and j % 5:
            wall.panel(x - 0.016, x + 0.016, g0 + 0.18, g0 + 1.07, C['metal'], -0.27)
        else:
            m.box(x, NORTH + 0.27, z + g0 + 0.53, 0.056, 0.065, 1.06, C['metal'])
    m.box(
        (gx0 + gx1) / 2,
        NORTH + 0.48,
        z + (SLAB_TOP + 32.4) / 2,
        gx1 - gx0,
        5.44,
        SLAB_TOP - 32.4,
        C['pink'],
    )
    if detail:
        for x in WALL_COLUMNS[:5]:
            m.box(x, NORTH + 0.48, z + 32.29, 0.29, 5.37, 0.22, ivory)
        facade_units(m, z, C)
    return west


def north_lobby(m, west, z, C, detail):
    from south_gate import inscription

    x = CENTER_X
    y = NORTH
    h = COURT_Z
    front = BayWall(m, (0, y), (1, y), h, detail)
    cream = finish(C, 'computerLobbyPorcelain', rgb('#ebe7dc'), 0.75)
    brass = finish(C, 'computerBrass', rgb('#c18a36'), 0.36, 0.43)
    dark = finish(C, 'computerDoorGlass', rgb('#35454b'), 0.19, 0.28)
    # 2025 front view: off-centre portal, sign wall to its east, four drums.
    left, right = x - 4.43, x + 1.78
    low = z - h - 0.5
    for a, b in ((west, left), (right, CORE_X[0])):
        front.panel(a, b, low, 0.86, C['libraryStone'])
        front.panel(a, b, 0.86, 4.20, cream)
        if detail:
            for k in range(1, 7):
                front.panel(
                    a, b, 0.86 + k * 0.46, 0.875 + k * 0.46, C['gateStone'], -0.018
                )
    front.panel(left, right, low, 0.7, C['libraryStone'])
    front.reveal(left, right, 0.7, 4.20, 1.05, C['libraryStone'])
    front.glazing(left, right, 0.7, 4.20, 1.05, C['metal'], dark, 6, (3.36,))
    mid = (left + right) / 2
    for u in (left, right):
        m.box(u, y + 0.05, h + 2.35, 0.20, 0.23, 3.30, C['gateJoint'])
    m.box(mid, y + 0.05, h + 3.91, right - left + 0.2, 0.23, 0.18, C['gateJoint'])
    for offset in (-0.12, 0.12):
        m.box(mid + offset, y - 0.98, h + 1.94, 0.038, 0.14, 0.72, brass)
    for px in (-232.57, -224.55, -216.54, -208.52):
        for centre, radius, depth in (
            (2.38, 0.43, 3.18),
            (0.81, 0.51, 0.22),
            (0.97, 0.47, 0.10),
            (3.88, 0.50, 0.16),
        ):
            m.cylinder(
                px,
                y + 3.06,
                h + centre,
                radius,
                depth,
                C['libraryStone'],
                20 if detail else 10,
            )
    m.box(x, y + 1.67, h + 4.25, 28.5, 3.72, 0.56, cream)
    m.box(x, y + 3.54, h + 4.02, 28.56, 0.10, 0.09, C['gateJoint'])
    if detail:
        for px in (-234, -230, -226, -222, -218, -214, -210):
            m.box(px, y + 1.69, h + 3.94, 0.44, 0.44, 0.065, cream)
        for px in (-232.0, -229.8, -227.6, -217.8, -210.5):
            m.box(px, y + 0.04, h + 2.64, 0.23, 0.09, 1.00, brass)
        # The canopy letters straddle the upper edge. Use flat outlines and
        # separate their centres with spaces, keeping counters open at close range.
        letters = inscription(
            '  '.join('计算机与电子信息学院'),
            x,
            y + 3.61,
            h + 4.48,
            14.5,
            0.74,
            brass,
            False,
            flat=True,
            curve_resolution=2,
        )
        letters.rotate_z(x, y + 3.61, math.pi)
        m.extend(letters)


def roof_service(m, z, C, detail):
    """Plan positions from Google/Esri; equipment heights are approximate."""
    blue = finish(C, 'computerBlueRoof', rgb('#7388ac'), 0.56, 0.12)
    roof = z + 32.4
    m.box(-201.26, -763.8, roof + 0.9, 5.06, 8.36, 1.8, C['gateJoint'], bottom=False)
    m.box(-201.26, -763.8, roof + 1.89, 5.42, 8.66, 0.18, blue)
    # Six bright caps on a dark strip immediately south of the blue cover.
    m.box(
        -201.30, -773.64, roof + 0.09, 8.05, 5.2, 0.18, roof_membrane(C), bottom=False
    )
    for x in (-204, -201.3, -198.6):
        for y in (-772.4, -774.9):
            m.box(x, y, roof + 0.73, 1.56, 1.53, 1.10, C['gateTrim'], bottom=False)
            if detail:
                m.cylinder(x, y, roof + 1.32, 0.58, 0.08, C['huicuiFrame'], 12)
                for dy in (-0.25, 0, 0.25):
                    m.box(x, y + dy, roof + 1.38, 1.06, 0.055, 0.04, C['metal'])
    # The dark gridded field lies southwest of the corner tower.
    m.box(-211.6, -755.17, roof + 0.92, 9.6, 4.9, 1.84, C['huicuiFrame'], bottom=False)
    if detail:
        for i in range(10):
            for j in range(2):
                x, y = -215.92 + i * 0.96, -756.38 + j * 2.42
                m.face(
                    [
                        (x + a, y + b, roof + 1.87)
                        for a, b in (
                            (-0.44, -1.15),
                            (0.44, -1.15),
                            (0.44, 1.15),
                            (-0.44, 1.15),
                        )
                    ],
                    C['libraryMullion'],
                )


def alley_balconies(m, a, b, z, C, detail):
    wall = BayWall(m, a, b, z, detail)
    length = wall.length
    wall.panel(0, length, -0.5, 2.60, C['gateStone'])
    wall.reveal(0, length, 2.60, 32.4, 1.42, C['gateJoint'])
    levels = [2.60, *(h - 1.90 for h in STOREYS[1:]), 32.4]
    for i, (low, high) in enumerate(zip(levels, levels[1:])):
        wall.glazing(
            0,
            length,
            low,
            high,
            1.42,
            C['huicuiFrame'],
            C['libraryMullion'],
            5,
            (high - 0.84,),
        )
        if i:
            x, y, h = wall.point(length / 2, low, 0.53)
            m.box(x, y, h, 1.94, length, 0.17, C['gateStone'])
            m.box(x + 0.87, y, h + 0.57, 0.18, length, 0.97, C['gateTrim'])
            if detail:
                m.box(x + 0.87, y, h + 1.07, 0.23, length, 0.065, C['gateJoint'])
    x, y, h = wall.point(length / 2, 6.50, -0.95)
    m.box(x, y, h, 1.90, length, 0.26, C['gateStone'])


def alley_windows(m, a, b, z, C, detail):
    """Brochure view: deep reveals under a continuous glazed upper storey."""
    wall = BayWall(m, a, b, z, detail)
    bay = wall.length / 7
    ivory = C['gateStone']
    last = -0.5
    for level, h in enumerate(STOREYS[:-1]):
        half = 1.3 if level == 0 else 1.08
        low, high = h - half, h + half
        wall.panel(0, wall.length, last, low, ivory)
        start = 0
        for i in range(7):
            u = (i + 0.5) * bay
            left, right = u - 0.99, u + 0.99
            wall.panel(start, left, low, high, ivory)
            wall.reveal(left, right, low, high, 0.25, C['gateJoint'])
            wall.glazing(
                left,
                right,
                low,
                high,
                0.25,
                C['huicuiFrame'],
                C['libraryMullion'],
                3,
                (h + 0.42,),
            )
            start = right
        wall.panel(start, wall.length, low, high, ivory)
        last = high
    wall.panel(0, wall.length, last, 29.20, ivory)
    wall.reveal(0, wall.length, 29.20, 32.40, 0.27, C['gateJoint'])
    wall.glazing(
        0,
        wall.length,
        29.20,
        32.40,
        0.27,
        C['huicuiFrame'],
        C['residenceGlass'],
        28,
        (31.5,),
    )
    for j in range(1, 7):
        u = j * bay
        wall.panel(u - 0.062, u + 0.062, 29.20, 32.4, C['huicuiFrame'], 0.24)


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

    remove_wall(m, ring[2], ne)
    west = north_front(f, ring, z, C, detail)
    m.add_part('计算机学院北立面', f)
    f = Mesh()
    gx0 = GALLERY_X[0]
    tower_n = north - 6.5
    equipment = Mesh()
    roof_service(equipment, z, C, detail)
    m.add_part('主楼东侧屋顶设备与蓝色顶棚', equipment)
    # East frontage: balcony stack, glazed core, pier colonnade with a
    # top-floor ribbon and the overhanging slab (brochure photo, alley views).
    by0, by1 = north - 11.5, tower_n
    ky0, ky1 = north - 16.8, by0
    mid = (ky0 + ky1) / 2
    wall = east(mid)
    gy0, gy1 = ky0 + CORE_PIER, ky1 - CORE_PIER
    gmid = (gy0 + gy1) / 2
    gx = wall - CORE_RECESS
    top = z + 32.4
    # The core is cut back from the mapped wall line between the two piers.
    corner_n, corner_s = (east(ky1), ky1), (east(ky0), ky0)
    remove_wall(m, ne, se)
    alley_balconies(f, (east(by1), by1), corner_n, z, C, detail)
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
        for a, c, row_material in rows:
            f.box(gx + 0.05, gmid, (a + c) / 2, 0.07, gy1 - gy0, c - a, row_material)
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
    alley_windows(f, corner_s, (east(ly0), ly0), z, C, detail)
    m.box(east(mid) + 0.40, mid, z + 6.95, 0.80, ly1 - ly0, 0.30, C['gateTrim'])
    sy = north - 41.4
    pier(m, east(sy) + 0.15, sy, 0.30, 2.2, z - 0.5, z + 32.4, C['pink'])
    for i in range(25):
        m.box(
            east(sy) + 0.33,
            sy,
            z + 3.0 + i * BAND_STEP,
            0.065,
            2.2,
            0.067,
            C['computerTerracottaJoint'],
        )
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
    m.box(x, north + 1.5625, entry_z + 0.25, WIDTH, 3.125, 0.90, C['gateJoint'])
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
    lobby = Mesh()
    north_lobby(lobby, west, z, C, detail)
    m.add_part('北门门厅与柱廊', lobby)
    # The north composition has an open roof gallery and a raised square
    # shelter west of it. Clear space and thin piers show below each cap.
    for x in (west + 1.6, gx0 - 1.6):
        for y in (north - 0.98, north - 4.15):
            m.box(x, y, z + 33.36, 0.42, 0.53, 1.96, C['gateStone'])
    m.box((west + gx0) / 2, north - 2.55, z + 34.52, 8.80, 7.20, 0.35, C['gateTrim'])
    m.add_part('东巷窗洞与阳台', f)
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
