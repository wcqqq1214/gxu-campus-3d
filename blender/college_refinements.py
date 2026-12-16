"""Incremental details on previously calibrated college buildings."""

import json
import math
from functools import lru_cache
from pathlib import Path

from college_details import sign
from geometry import Mesh
from physics_east_front import far_panel, remove_region, street_registers
from physics_pilotis import GROUND_BAYS
from physics_pilotis import PORTAL as PHYSICS_PORTAL
from physics_right_wall import SOUTH as NAME_WALL_SOUTH
from physics_right_wall import trim_north_finish
from physics_stairs import SHORT_WIDTH, stair_run

PHYSICS = 'way/957404989'
CIVIL = 'relation/12875606'
MATERIALS = 'relation/11564999'
# Two dark glazed registers separated by the existing recessed fourth-level
# gallery. These edges are the outside street faces, not the two light wells.
PHYSICS_STREET = {0, 6, 14, 15, 16, 17}


def physics_fronts(b, z, C, detail):
    m = Mesh()
    for f in b['form']['facades']:
        edge = f['edge']
        if edge not in PHYSICS_STREET:
            continue
        a, e = f['start'], f['end']
        nx, ny = f['normal']
        length = math.dist(a, e)
        ux, uy = (e[0] - a[0]) / length, (e[1] - a[1]) / length
        theta = math.atan2(uy, ux)

        edge_mesh = Mesh() if edge == 15 else m

        def box(s, out, h, w, d, ht, mat):
            if not detail and mat in (
                'dark',
                'residenceGlass',
                'libraryMullion',
                'glass',
            ):
                # Applied glass/frame facing the street. Omit the backs and
                # sub-decimetre returns of these bonded veneers in the far node.
                front = out + d / 2
                edge_mesh.face(
                    [
                        (
                            a[0] + ux * (s + u) + nx * front,
                            a[1] + uy * (s + u) + ny * front,
                            z + h + v,
                        )
                        for u, v in (
                            (w / 2, -ht / 2),
                            (-w / 2, -ht / 2),
                            (-w / 2, ht / 2),
                            (w / 2, ht / 2),
                        )
                    ],
                    C[mat],
                )
                return
            edge_mesh.box(
                a[0] + ux * s + nx * out,
                a[1] + uy * s + ny * out,
                z + h,
                w,
                d,
                ht,
                C[mat],
                theta,
            )

        n = max(3, round(length / 3.65))
        bay = length / n
        if edge == 16:
            street_registers(m, f, z, C, detail)
        else:
            for low, high in ((3.3, 13.16), (16.52, 29.7)):
                box(
                    length / 2,
                    0.12,
                    (low + high) / 2,
                    length,
                    0.29,
                    high - low,
                    'huicuiFrame',
                )
                for hh in (low, high):
                    box(length / 2, 0.33, hh, length + 0.50, 0.81, 0.48, 'gateStone')
                # Deeper pale stone returns wrap the street corners.
                for s in (bay * 0.25, length - bay * 0.25):
                    box(
                        s,
                        0.28,
                        (low + high) / 2,
                        bay * 0.5,
                        0.47,
                        high - low,
                        'gateStone',
                    )
            for k in (1, 2, 3, 5, 6, 7, 8):
                h = (k + 0.56) * 3.3
                if not detail and edge != 15:
                    mat = far_panel(
                        C, 'physicsFarWindowRow', 'physics-far-lights.png', True
                    )
                    m.face(
                        [
                            (
                                a[0] + ux * t + nx * 0.436,
                                a[1] + uy * t + ny * 0.436,
                                z + h + dh,
                            )
                            for t, dh in (
                                (length, -0.955),
                                (0, -0.955),
                                (0, 0.955),
                                (length, 0.955),
                            )
                        ],
                        mat,
                        [(n, 0), (0, 0), (0, 1), (n, 1)],
                    )
                    continue
                for j in range(n):
                    s = (j + 0.5) * bay
                    if detail:
                        box(s, 0.312, h, bay * 0.7, 0.13, 2.23, 'dark')
                    box(s, 0.396, h, bay * 0.61, 0.08, 1.91, 'residenceGlass')
                    if detail:
                        box(s, 0.452, h, 0.073, 0.053, 1.91, 'libraryMullion')
                        box(
                            s,
                            0.452,
                            h + 0.43,
                            bay * 0.61,
                            0.053,
                            0.068,
                            'libraryMullion',
                        )
        if edge in (15, 16, 17):
            # The lower glazed bays are behind a deep continuous pale lintel.
            for j in range(n):
                s = (j + 0.5) * bay
                y = a[1] + s * uy
                half_panel = bay * 0.41
                if edge == 16 and (
                    y + half_panel > NAME_WALL_SOUTH
                    or abs(y + 858.64) < 4.3
                    or GROUND_BAYS[0] - half_panel < y < GROUND_BAYS[1] + half_panel
                    or PHYSICS_PORTAL[0] - 1 < y < PHYSICS_PORTAL[1] + 1
                ):
                    continue
                box(s, 0.14, 1.65, bay * 0.82, 0.29, 2.31, 'libraryMullion')
                box(s, 0.32, 1.85, bay * 0.68, 0.10, 1.74, 'glass')
        if edge == 15:
            trim_north_finish(edge_mesh, z, remove_region)
            m.extend(edge_mesh)
    # Street 283 degrees locates the raised entrance at the east return;
    # the threshold height and landing extent are estimates.
    vestibule = Mesh()
    x, y = -637.03, -858.64
    vestibule.box(x, y - 1.12, z + 0.07, SHORT_WIDTH, 2.3, 2.42, C['residencePodium'])
    vestibule.box(x, y - 0.14, z + 2.71, 6.20, 0.33, 2.85, C['libraryMullion'])
    for dx in (-1.44, 1.44):
        vestibule.box(x + dx, y - 0.35, z + 2.65, 2.73, 0.10, 2.52, C['glass'])
    vestibule.rotate_z(x, y, math.pi / 2)
    m.extend(vestibule)
    # Street view 283° shows the glazed doorway and a separate railed flight.
    # Its threshold stays on the landing. The lower datum meets the modeled turf.
    stair_run(
        m,
        x + 2.27,
        y,
        SHORT_WIDTH,
        z + 1.28,
        z - 1.08,
        14,
        0.30,
        C['residencePodium'],
        C['lampMetal'],
        detail,
    )
    return m


@lru_cache(maxsize=1)
def civil_canopy_lettering():
    path = Path(__file__).parent / 'fonts/civil-canopy-sign.json'
    return json.loads(path.read_text())


def civil_details(b, z, C, detail):
    m, finish = Mesh(), Mesh()
    entry = next(e for e in b['form']['entrances'] if e['id'] == 'southeast-main')
    corner_x, wall_y = entry['flushEntrance']['returnGlazing']['corner']
    # Local east/north metres from the glass tower's southeast corner. The
    # roof turns at the freestanding blade. The inner glazing stays on the
    # building grid. The two shoulders and depth have independent evidence.
    west = (-16.46, -1.94)
    tip = (-6.30, -9.12)
    east = (2.42, -2.02)
    end = (0.08, 5.92)
    local_ring = [
        west,
        tip,
        east,
        end,
        (-0.08, 5.92),
        (-0.08, -0.05),
        (-16.58, -0.05),
        (-16.58, 0.94),
    ]
    ring = [(corner_x + u, wall_y + v) for u, v in local_ring]
    soffit, top = z + 6.83, z + 8.21
    # Convex front and two returns, triangulated separately so neither roof
    # nor underside crosses through the tower footprint.
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon

    flat = [Vector((x, y, 0)) for x, y in ring]
    for tri in tessellate_polygon([flat]):
        coords = [ring[i] for i in tri]
        m.face([(x, y, top) for x, y in coords], C['gateStone'])
        m.face([(x, y, soffit) for x, y in reversed(coords)], C['gateTrim'])
    for a, e in zip(ring, ring[1:] + ring[:1]):
        m.face([(*a, soffit), (*e, soffit), (*e, top), (*a, top)], C['gateTrim'])

    # Both front faces share the nose. The lettering
    # belongs to the southeast face only (318°, 294° and opposite 356° views).
    nose_x, nose_y = ring[1]
    for side, (a, e) in enumerate(zip(ring[:3], ring[1:4])):
        vx, vy = e[0] - a[0], e[1] - a[1]
        span = math.hypot(vx, vy)
        ux, uy = vx / span, vy / span
        nx, ny = uy, -ux
        if detail:
            for h, finish_name in (
                (soffit + 0.06, 'gateJoint'),
                (top - 0.045, 'gateStone'),
            ):
                finish.box(
                    (a[0] + e[0]) / 2 + nx * 0.03,
                    (a[1] + e[1]) / 2 + ny * 0.03,
                    h,
                    span,
                    0.12,
                    0.09,
                    C[finish_name],
                    math.atan2(vy, vx),
                )
            for j in range(1, round(span)):
                t = j / round(span)
                finish.box(
                    a[0] + vx * t + nx * 0.012,
                    a[1] + vy * t + ny * 0.012,
                    (top + soffit) / 2,
                    0.022,
                    0.026,
                    top - soffit,
                    C['gateJoint'],
                    math.atan2(vy, vx),
                )
            finish.box(
                (a[0] + e[0]) / 2 + nx * 0.012,
                (a[1] + e[1]) / 2 + ny * 0.012,
                (top + soffit) / 2,
                span,
                0.026,
                0.023,
                C['gateJoint'],
                math.atan2(vy, vx),
            )
        if side == 1:
            # The mobile and smooth profiles keep the basic wing even
            # during a close visit. Its canopy carries the same lettering.
            wordmark = civil_canopy_lettering()
            width, height = wordmark['size']
            points = []
            for u, v in wordmark['vertices']:
                t = 0.17 + 0.70 * u / width
                points.append(
                    (
                        a[0] + vx * t + nx * 0.055,
                        a[1] + vy * t + ny * 0.055,
                        (top + soffit) / 2 + (0.5 - v / height) * 1.02,
                    )
                )
            for i, j, k in wordmark['triangles']:
                pi, pj, pk = (Vector(points[n]) for n in (i, j, k))
                if (pj - pi).cross(pk - pi).dot(Vector((nx, ny, 0))) < 0:
                    pj, pk = pk, pj
                finish.face([tuple(pi), tuple(pj), tuple(pk)], C['libraryInk'])

    # North/south blade centred on the tip, plaque stack faces the east walk.
    py = nose_y + 0.79
    m.box(nose_x, py, z + 4.66, 0.77, 1.93, 9.35, C['huicuiWall'])
    if detail:
        for i in range(1, 14):
            finish.box(nose_x, py, z + i * 0.67, 0.798, 1.958, 0.023, C['gateJoint'])
    for i in range(8):
        m.box(
            nose_x + 0.404,
            py + 0.12,
            z + 1.58 + i * 0.64,
            0.06,
            1.40,
            0.53,
            C['metal'] if i in (3, 4, 6) else C['courtMetal'],
        )
    # Four stone piers enclose three bays and the transom. Their bottoms in
    # the 356° view align with the long wing, independently of the two eaves.
    pier_x = [corner_x - 11.96 + 3.82 * i for i in range(4)]
    floor, head = z + 0.10, z + 6.86
    for px in pier_x:
        m.box(
            px,
            wall_y - 0.20,
            (head + floor) / 2,
            0.55,
            0.49,
            head - floor,
            C['huicuiWall'],
        )
    for j, (a, e) in enumerate(zip(pier_x, pier_x[1:])):
        mid = (a + e) / 2
        m.box(
            mid,
            wall_y - 0.11,
            (head + floor) / 2,
            e - a - 0.48,
            0.18,
            head - floor,
            C['huicuiFrame'],
        )
        m.box(
            mid,
            wall_y - 0.24,
            z + 1.38,
            3.27,
            0.08,
            2.54,
            C['dark'] if j == 1 else C['glass'],
        )
        m.box(mid, wall_y - 0.24, z + 4.73, 3.27, 0.08, 3.94, C['huicuiFrame'])
        m.box(mid, wall_y - 0.30, z + 2.71, 3.27, 0.10, 0.14, C['dark'])
        if detail:
            # Four door leaves, a dark panel over the middle pair of doors,
            # and a lighter row of transom lights on either side.
            for u in (-0.82, 0, 0.82):
                finish.box(
                    mid + u, wall_y - 0.295, z + 3.47, 0.061, 0.075, 6.72, C['dark']
                )
            if j == 1:
                finish.box(mid, wall_y - 0.351, z + 3.40, 3.27, 0.07, 1.22, C['dark'])
            else:
                finish.box(
                    mid, wall_y - 0.29, z + 3.09, 3.27, 0.045, 0.59, C['courtMetal']
                )
                finish.box(mid, wall_y - 0.30, z + 3.43, 3.27, 0.10, 0.09, C['dark'])
            for u in (-1.23, -0.41, 0.41, 1.23):
                finish.box(
                    mid + u, wall_y - 0.337, z + 1.16, 0.77, 0.12, 0.065, C['metal']
                )
            for u in (-0.10, 0.10):
                finish.box(
                    mid + u, wall_y - 0.395, z + 1.26, 0.048, 0.065, 0.72, C['metal']
                )
            for h in (0.18, 2.57, 5.52):
                finish.box(
                    mid, wall_y - 0.31, z + h, 3.27, 0.08, 0.084, C['courtMetal']
                )
    # Side glazing turns north into the east wall. The two-storey stone beam
    # and flat paved sill are visible under the canopy at heading 281°.
    back = 4.60
    for y0, y1 in ((0.03, 2.27), (2.36, back)):
        m.box(
            corner_x + 0.12,
            wall_y + (y0 + y1) / 2,
            z + 3.37,
            0.20,
            y1 - y0,
            6.54,
            C['huicuiFrame'],
        )
        m.box(
            corner_x + 0.25,
            wall_y + (y0 + y1) / 2,
            z + 3.02,
            0.14,
            y1 - y0,
            0.34,
            C['huicuiWall'],
        )
    for v in (0.06, 2.31, back):
        m.box(corner_x + 0.20, wall_y + v, z + 3.45, 0.34, 0.23, 6.76, C['huicuiWall'])
    # Apron slopes up to the 0.10 m threshold. The outer edge follows the
    # declared 0.3% x/y site grade; steps in the western annex are separate.
    pad = [
        (-13.0, -0.54),
        (-13.70, -6.38),
        (-7.15, -9.52),
        (2.76, -5.02),
        (2.58, 4.67),
        (0.38, 4.67),
        (0.38, -0.54),
    ]

    def paving_height(u, v):
        site = (
            z
            - 0.02
            + 0.003
            * (corner_x + u - entry['center'][0] + wall_y + v - entry['center'][1])
        )
        ramp = min(1.0, max(0.0, (-v - 0.54) / 6.5))
        return (z + 0.10) * (1 - ramp) + (site + 0.018) * ramp

    pad_xyz = [(corner_x + u, wall_y + v, paving_height(u, v)) for u, v in pad]
    for tri in tessellate_polygon([[Vector((x, y, 0)) for x, y, _ in pad_xyz]]):
        m.face([pad_xyz[i] for i in tri], C['gateStone'])
    for a, e in zip(pad_xyz, pad_xyz[1:] + pad_xyz[:1]):
        m.face([(a[0], a[1], z - 0.18), (e[0], e[1], z - 0.18), e, a], C['gateStone'])
    # Older catalogue forms without a crown still use the entrance's lights.
    if 'roofCrown' not in b['form']:
        for col, row in ((1, 10), (4, 9), (2, 7), (4, 5), (1, 3), (3, 2)):
            m.box(
                -491.75 + col * 2.5,
                -838.21,
                z + 8.64 + row * 1.50,
                0.84,
                0.09,
                1.16,
                C['dark'],
            )
    return m, finish


class MaterialsWall:
    """Distances along the clockwise exterior and out from the mapped wall."""

    def __init__(self, mesh, facade, z, colors):
        self.mesh = mesh
        self.z = z
        self.colors = colors
        self.a = facade['start']
        self.length = math.dist(self.a, facade['end'])
        self.nx, self.ny = facade['normal']
        self.angle = math.atan2(-self.nx, self.ny)

    def point(self, s, out, h):
        return (
            self.a[0] + self.ny * s + self.nx * out,
            self.a[1] - self.nx * s + self.ny * out,
            self.z + h,
        )

    def box(self, s, out, h, w, d, height, finish):
        self.mesh.box(
            *self.point(s, out, h), w, d, height, self.colors[finish], self.angle
        )

    def face(self, s, out, h, width, height, finish):
        self.mesh.face(
            [
                self.point(s + dx * width, out, h + dh * height)
                for dx, dh in ((-0.5, -0.5), (-0.5, 0.5), (0.5, 0.5), (0.5, -0.5))
            ],
            self.colors[finish],
        )


def materials_tower(wall, facade, detail):
    """Return the stone fascia around the existing, asymmetrical east lights."""
    north = facade['rule']['segment'] == 0
    length = wall.length
    box = wall.box
    # The stone surrounds turn around the inner slit on both towers. The
    # street-level frame links the two sides across the entry below the pergola.
    for h, thickness, projection in (
        (18.0, 0.72, 0.59),
        (21.86, 0.65, 0.92),
        (47.86, 0.93, 0.85),
    ):
        box(
            length / 2,
            projection / 2 - 0.04,
            h,
            length,
            projection,
            thickness,
            'gateStone',
        )
    inside = (0.96 if north else 0.05) * length
    box(
        inside,
        0.25,
        34.79,
        (0.08 if north else 0.10) * length,
        0.62,
        25.21,
        'gateStone',
    )
    # Stone jambs beside the round portal supports.
    box(
        inside,
        0.15,
        10.815,
        (0.08 if north else 0.10) * length,
        0.44,
        13.65,
        'gateStone',
    )
    strip, *lights = facade['rule']['panels']
    s = (strip['from'] + strip['to']) * length / 2
    width = (strip['to'] - strip['from']) * length
    storey = facade['height'] / facade['levels']
    for level in range(1 if north else 5, 11):
        box(s, 0.17, level * storey, width, 0.34, 0.75, 'metal')
    # The grey window matrix is recessed behind the buff frame. Use the
    # catalogue openings as clear sizes, including the different lower bays.
    for p in lights:
        left, right = p['from'] * length, p['to'] * length
        lo, hi = p['bottom'], p['top']
        if lo < 21.86 and north:
            continue
        pier = length * (0.06 if north else 0.08)
        box(right + pier / 2, 0.14, (lo + hi) / 2, pier, 0.38, hi - lo, 'metal')
        if p['from'] == 0.1:
            box(left - pier / 2, 0.14, (lo + hi) / 2, pier, 0.38, hi - lo, 'metal')
        span = right - left + 2 * pier if p['from'] == 0.1 else right - left + pier
        gap = storey - (hi - lo)
        box(right + pier - span / 2, 0.13, lo - gap / 2, span, 0.32, gap, 'metal')
        if detail:
            wall.face(
                (left + right) / 2, 0.172, hi - 0.52, right - left, 0.06, 'huicuiFrame'
            )
    if north:
        # The display stops clear of the stair slit and hangs directly
        # below the beam, with a slim aluminium bezel and a shaded return.
        width = length * 0.765
        s = width / 2 + 0.095
        box(s, 0.25, 14.43, width, 0.56, 6.26, 'metal')
        wall.face(s, 0.56, 14.43, width - 0.30, 5.97, 'gateJoint')
        if detail:
            box(s, 0.39, 11.31, width, 0.46, 0.09, 'huicuiFrame')
    else:
        # A ribbon window over the two lower bays continues to the edge
        # of the otherwise blind south shaft.
        box(length * 0.61, 0.05, 19.93, length * 0.69, 0.23, 2.95, 'glass')
        if detail:
            for j in range(9):
                box(
                    length * (0.265 + 0.69 * j / 8),
                    0.18,
                    19.93,
                    0.072,
                    0.09,
                    2.95,
                    'dark',
                )
            for h in (19.18, 20.64):
                wall.face(length * 0.61, 0.20, h, length * 0.69, 0.08, 'dark')
            for i in range(1, 8):
                wall.face(
                    length * 0.635,
                    0.035,
                    22.2 + i * 3.16,
                    length * 0.73,
                    0.033,
                    'gateJoint',
                )
            for i in range(1, 6):
                wall.face(
                    length * (0.27 + 0.73 * i / 6),
                    0.05,
                    34.78,
                    0.035,
                    25.14,
                    'gateJoint',
                )


def materials_link(wall, detail):
    """Four glazed bays across the recessed link above the main staircase."""
    span = wall.length
    pitch = span / 4
    # Keep the gallery and its clear ceiling below the curtain wall.
    base = 14.55
    floor = (48.1 - base) / 8
    for i in range(5):
        s = 0.26 + (span - 0.52) * i / 4
        wall.box(s, 0.28, (48.1 + base) / 2, 0.52, 0.65, 48.1 - base, 'stoneCool')
    for k in range(8):
        h = base + k * floor
        wall.box(span / 2, 0.25, h + 0.56, span, 0.61, 1.12, 'stoneCool')
        wall.face(
            span / 2,
            0.38,
            h + (floor + 1.12) / 2,
            span,
            floor - 1.12,
            'glass' if k >= 2 else 'dark',
        )
        if detail:
            wall.face(span / 2, 0.46, h + floor - 0.85, span, 0.08, 'huicuiFrame')
            for j in range(4):
                wall.face(
                    (j + 0.5) * pitch,
                    0.43,
                    h + (floor + 1.12) / 2,
                    0.09,
                    floor - 1.12,
                    'huicuiFrame',
                )
    wall.box(span / 2, 0.31, 48.03, span, 0.72, 0.40, 'gateStone')


def materials_screen(b, z, C, detail):
    m = Mesh()
    for facade in b['form']['facades']:
        if facade['edge'] == 10 and facade['part'] == 'high-body':
            materials_tower(MaterialsWall(m, facade, z, C), facade, detail)
        if facade['ring'] == 3 and facade['edge'] == 3:
            materials_link(MaterialsWall(m, facade, z, C), detail)
    e = next(e for e in b['form']['entrances'] if 'recessedStairEntry' in e)
    canopy = e['recessedStairEntry']['canopy']
    portal = next(
        f
        for f in b['form']['facades']
        if f['part'] == 'east-open-frame' and f['edge'] == 10
    )
    wall = MaterialsWall(m, portal, z, C)
    s = wall.length / 2
    front = canopy['frontOffset']
    top = canopy['topHeight']
    beam = canopy['portalBeam']
    wall.box(
        s,
        0.065,
        beam['topHeight'] - beam['thickness'] / 2,
        wall.length,
        0.93,
        beam['thickness'],
        'gateStone',
    )
    wall.box(s, 0.40, 21.86, wall.length, 0.98, 0.65, 'gateTrim')
    wall.box(
        s, front - canopy['columnInset'], 21.07, wall.length, 0.82, 0.32, 'gateTrim'
    )
    # The graduation photo shows a dark beam running past both front
    # shafts, a stepped nose and white shafts continuing above the lintel.
    wall.box(s, front - 0.52, top - 0.68, wall.length, 0.48, 0.56, 'huicuiFrame')
    wall.box(s, front + 0.13, top - 0.41, 9.12, 0.29, 0.31, 'huicuiFrame')
    wall.box(s, front + 0.11, top + 0.07, 10.68, 0.23, 0.14, 'dark')
    for cx, cy in e['recessedStairEntry']['columns'][::2]:
        m.cylinder(
            cx, cy, z + 19.86, canopy['columnDiameter'] / 2, 2.12, C['white'], n=16
        )
    if detail:
        for h in (0.17, 0.39):
            wall.box(s, front + 0.12, top + h, 9.77, 0.09, 0.055, 'huicuiFrame')
        for i in range(-4, 5):
            wall.box(
                s + i * 1.02, front + 0.08, top + 0.54, 0.044, 0.08, 0.85, 'huicuiFrame'
            )
        for text, lift, height in (
            ('资源环境与材料学院', 0.74, 0.84),
            ('SCHOOL OF RESOURCES ENVIRONMENT AND MATERIALS', 0.26, 0.19),
        ):
            sign(
                m,
                text,
                *wall.point(s, front + 0.26, top + lift),
                9.64,
                height,
                C['white'],
                wall.angle + math.pi,
            )
    return m


MATERIALS_REAR = {4, 5, 9}


def materials_rear(b, z, C, detail):
    """North-facing wings and west return at the 154-degree street station."""
    m = Mesh()
    for f in b['form']['facades']:
        if f['edge'] not in MATERIALS_REAR or f['part'] != 'high-body':
            continue
        wall = MaterialsWall(m, f, z, C)
        length = wall.length
        box, face = wall.box, wall.face
        bays = {4: 9, 5: 6, 9: 17}[f['edge']]
        # The dark ground floor and the continuous fifth-floor ribbon turn
        # the corner. Keep their main vertical divisions even in the base.
        for lo, hi in ((0.0, 3.72), (17.87, 21.46)):
            h = (lo + hi) / 2
            if f['edge'] == 5:
                box(-0.19, 0.19, h, 0.38, 0.38, hi - lo, 'huicuiFrame')
            face(length / 2, 0.14, h, length, hi - lo, 'glass')
            for j in range(bays + 1):
                s = 0.12 + (length - 0.24) * j / bays
                box(s, 0.19, h, 0.23, 0.42, hi - lo, 'huicuiFrame')
                if detail and j < bays:
                    for k in (1, 2):
                        face(
                            s + (length - 0.24) * k / (3 * bays),
                            0.19,
                            h,
                            0.063,
                            hi - lo,
                            'dark',
                        )
            if detail:
                face(length / 2, 0.22, hi - 0.74, length, 0.085, 'dark')
        for bottom, top, floors in ((3.72, 17.87, 3), (21.46, 48.30, 6)):
            cap = 1.20 if floors == 6 else 0.78
            lo, hi = bottom + 0.64, top - cap
            if f['edge'] == 5:
                # Close the outside corner shared with the west return.
                box(
                    -0.35,
                    0.35,
                    (bottom + top) / 2,
                    0.70,
                    0.70,
                    top - bottom,
                    'gateStone',
                )
            box(length / 2, 0.36, bottom + 0.32, length, 0.80, 0.64, 'gateStone')
            box(length / 2, 0.36, top - cap / 2, length, 0.80, cap, 'gateStone')
            jamb = 3.65 if f['edge'] == 4 else 0.96
            for s in (jamb / 2, length - jamb / 2):
                box(s, 0.32, (lo + hi) / 2, jamb, 0.73, hi - lo, 'gateStone')
            pitch = (length - 2 * jamb) / bays
            storey = (hi - lo) / floors
            # One continuous pier per stack; recessed lights are single
            # outward faces. No hidden window boxes behind the concrete.
            pier = pitch * 0.23
            for j in range(1, bays):
                box(jamb + j * pitch, 0.22, (lo + hi) / 2, pier, 0.49, hi - lo, 'metal')
            balcony_count = int(f['edge'] == 9 and floors == 6)
            start = jamb + balcony_count * pitch
            end = length - jamb
            for k in range(floors):
                floor = lo + k * storey
                box(
                    (start + end) / 2,
                    0.19,
                    floor + 0.425,
                    end - start,
                    0.42,
                    0.85,
                    'metal',
                )
                box(
                    (start + end) / 2,
                    0.18,
                    floor + storey - 0.175,
                    end - start,
                    0.40,
                    0.35,
                    'huicuiFrame',
                )
            for j in range(bays):
                left = jamb + j * pitch + (pier / 2 if j else 0)
                right = jamb + (j + 1) * pitch - (pier / 2 if j + 1 < bays else 0)
                s, width = (left + right) / 2, right - left
                for k in range(floors):
                    floor = lo + k * storey
                    if j < balcony_count:
                        face(s, 0.08, floor + storey / 2, width, storey, 'huicuiFrame')
                        box(s, 0.29, floor + 0.40, width, 0.62, 0.80, 'stoneCool')
                        if detail:
                            box(s, 0.53, floor + 1.08, width, 0.08, 0.07, 'dark')
                            for side in (-1, 1):
                                box(
                                    s + side * width * 0.46,
                                    0.53,
                                    floor + 0.93,
                                    0.06,
                                    0.08,
                                    0.26,
                                    'dark',
                                )
                        continue
                    sill = floor + 0.85
                    head = floor + storey - 0.35
                    face(s, 0.10, (sill + head) / 2, width, head - sill, 'glass')
                    if detail:
                        for dx in (-1 / 6, 1 / 6):
                            face(
                                s + dx * width,
                                0.15,
                                (sill + head) / 2,
                                0.075,
                                head - sill,
                                'dark',
                            )
                        face(s, 0.19, head - 0.66, width, 0.084, 'dark')
                        face(s, 0.19, sill + 0.47, width, 0.065, 'huicuiFrame')
    return m
