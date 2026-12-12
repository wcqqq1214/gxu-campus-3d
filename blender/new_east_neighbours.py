"""Photo-informed finishes for the buildings adjoining 新东园门.

newEastTour2025 / newEastRoute2026 show ochre render, white floor bands,
slender frames and East 25 window guards. Dimensions, window spacing and
hidden elevations remain estimates; mapped forms and floor counts stay intact.
newEastExterior2021 supplements the street-side upper window proportions only.
"""

import json
import math
from functools import lru_cache
from pathlib import Path

import bpy

import geometry
from facade_bands import add_band_windows
from geometry import Mesh

EAST_25 = 'way/1501460952'
WEST_SHOPS = 'way/1501460953'
SHOP_BUILDINGS = frozenset((EAST_25, WEST_SHOPS))
BUILDING_IDS = frozenset((EAST_25, 'way/1501460937', WEST_SHOPS))
SHOP_START, SHOP_BAYS, SHOP_PITCH = 1.40, 9, 3.90


@lru_cache(maxsize=1)
def paving_terrain():
    return json.loads(
        (Path(__file__).resolve().parents[1] / 'public/data/terrain.json').read_text()
    )


def paving_height(x, y):
    t = paving_terrain()
    x0, y0, x1, y1 = t['bounds']
    cols, rows = t['cols'], t['rows']
    u = max(0, min(cols - 1.001, (x - x0) / (x1 - x0) * (cols - 1)))
    v = max(0, min(rows - 1.001, (y - y0) / (y1 - y0) * (rows - 1)))
    i, j = int(u), int(v)
    a, b, h = u - i, v - j, t['heights']
    return (
        (h[j * cols + i] * (1 - a) + h[j * cols + i + 1] * a) * (1 - b)
        + (h[(j + 1) * cols + i] * (1 - a) + h[(j + 1) * cols + i + 1] * a) * b
    ) + 0.035


def ensure_materials(C, *, refresh=False):
    palette = [
        ('eastNeighbourOchre', (0.63, 0.52, 0.34), 0.92, 0),
        ('eastNeighbourCream', (0.69, 0.67, 0.57), 0.92, 0),
        ('eastNeighbourWhite', (0.80, 0.81, 0.76), 0.80, 0),
        ('eastNeighbourSpandrel', (0.73, 0.68, 0.53), 0.92, 0),
        ('eastNeighbourGlass', (0.095, 0.145, 0.155), 0.36, 0.12),
        ('eastNeighbourShade', (0.052, 0.078, 0.080), 0.42, 0.10),
        ('eastShopRed', (0.42, 0.025, 0.020), 0.82, 0),
        ('eastShopNeutral', (0.24, 0.27, 0.26), 0.82, 0),
        ('eastShopFrame', (0.075, 0.085, 0.080), 0.46, 0.25),
        ('eastShopPaving', (0.40, 0.41, 0.38), 0.96, 0),
        ('eastShopPavingJoint', (0.26, 0.28, 0.26), 0.98, 0),
        ('eastShopDisplayGlass', (0.17, 0.22, 0.20), 0.30, 0.15),
        ('eastShopReflectGlass', (0.23, 0.29, 0.28), 0.32, 0.12),
        ('eastShopMetal', (0.36, 0.38, 0.36), 0.68, 0.22),
    ]
    for name, color, roughness, metallic in palette:
        if name not in C:
            existing = bpy.data.materials.get(name)
            if existing:
                C[name] = len(geometry.MATERIALS)
                geometry.MATERIALS.append(existing)
            else:
                C[name] = geometry.material(name, color, roughness, metallic)
        if refresh:
            mat = geometry.MATERIALS[C[name]]
            mat.diffuse_color = (*color, 1)
            bs = mat.node_tree.nodes['Principled BSDF']
            bs.inputs['Base Color'].default_value = (*color, 1)
            bs.inputs['Roughness'].default_value = roughness
            bs.inputs['Metallic'].default_value = metallic


def wall_finish(b, C):
    ensure_materials(C)
    return C['eastNeighbourOchre' if b['id'] == EAST_25 else 'eastNeighbourCream']


def shop_layout(b, facade):
    """Only street-facing frontage; the East 25 location is user-confirmed.

    East-side bay count, neutral sign panels and opening sizes are estimates,
    not a recovered tenant layout. Keep clear of the gate-facing corner.
    """
    length = math.dist(facade['start'], facade['end'])
    if b['id'] not in SHOP_BUILDINGS or facade['normal'][1] >= -0.99 or length <= 60:
        return None
    if b['id'] == WEST_SHOPS:
        return SHOP_START, SHOP_BAYS, SHOP_PITCH
    return length - 1.8 - 5 * 3.9, 5, 3.9


class Elevation:
    """Metres along a clockwise exterior edge, positive depth facing out."""

    def __init__(self, mesh, facade, z):
        from facade_bands import frame

        self.mesh = mesh
        self.length, _, _, self.angle, self.point = frame(facade)
        self.z = z

    def vertex(self, u, d, h):
        return (*self.point(u / self.length, d), self.z + h)

    def face(self, profile, mat):
        self.mesh.face([self.vertex(*p) for p in profile], mat)

    def panel(self, a, b, lo, hi, depth, mat):
        self.face([(a, depth, lo), (a, depth, hi), (b, depth, hi), (b, depth, lo)], mat)

    def box(self, u, h, width, back, front, tall, mat):
        self.mesh.box(
            *self.vertex(u, (back + front) / 2, h),
            width,
            front - back,
            tall,
            mat,
            self.angle,
        )

    def vertical(self, u, lo, hi, w, back, front, mat):
        # Channel section. Ends buried in rails, open back against substrate.
        a, b = u - w / 2, u + w / 2
        self.panel(a, b, lo, hi, front, mat)
        for p, q, r, s in [(a, back, a, front), (b, front, b, back)]:
            self.face([(p, q, lo), (p, q, hi), (r, s, hi), (r, s, lo)], mat)

    def horizontal(self, u, h, w, back, front, tall, mat):
        # Same channel turned on its side, returned into the end jambs.
        a, b = u - w / 2, u + w / 2
        lo, hi = h - tall / 2, h + tall / 2
        self.panel(a, b, lo, hi, front, mat)
        self.face([(a, back, hi), (b, back, hi), (b, front, hi), (a, front, hi)], mat)
        self.face([(a, front, lo), (b, front, lo), (b, back, lo), (a, back, lo)], mat)


def sash(w, C, u, sill, width, tall, panes, glass, *, depth=0, guard=False):
    """Glazed units set between projecting jambs, with a high fanlight."""
    trim = C['eastNeighbourWhite']
    a, b = u - width / 2, u + width / 2
    head = sill + tall
    rail = head - 0.245 * tall
    w.panel(a, b, sill, head, depth + 0.076, glass)
    for side in (a - 0.037, b + 0.037):
        w.vertical(
            side, sill - 0.012, head + 0.012, 0.074, depth - 0.01, depth + 0.155, trim
        )
    w.box(u, sill - 0.045, width + 0.21, depth - 0.014, depth + 0.218, 0.09, trim)
    w.box(u, head + 0.043, width + 0.168, depth - 0.012, depth + 0.171, 0.086, trim)
    w.horizontal(u, rail, width, depth + 0.066, depth + 0.123, 0.05, trim)
    for i in range(1, panes):
        middle = panes >= 6 and i * 2 == panes
        w.vertical(
            a + i * width / panes,
            sill,
            head,
            0.125 if middle else 0.043,
            depth + 0.059,
            depth + (0.15 if middle else 0.108),
            trim,
        )
    if guard:
        # The white grille stands ahead of the sash, fixed at head and sill.
        bars = round(width / 0.175)
        for i in range(1, bars):
            w.vertical(
                a + i * width / bars,
                sill - 0.017,
                head + 0.017,
                0.018,
                depth + 0.151,
                depth + 0.174,
                trim,
            )
        for ratio in (0.38, 0.72):
            w.horizontal(
                u,
                sill + tall * ratio,
                width + 0.1,
                depth + 0.145,
                depth + 0.184,
                0.025,
                trim,
            )


def corner_rails(w, C, u, sill, width):
    """Four dark horizontal rails below the end windows on both returns."""
    for i in range(4):
        w.box(u, sill - 0.21 - i * 0.16, width, 0.196, 0.272, 0.091, C['eastShopFrame'])
    for side in (-1, 1):
        w.box(
            u + side * (width / 2 - 0.065),
            sill - 0.443,
            0.056,
            -0.025,
            0.22,
            0.64,
            C['eastShopMetal'],
        )


def south_ribbons(w, f, C, detail):
    band = f['rule']['windowBands']
    floor = f['height'] / f['levels']
    tall = band['heightRatio'] * floor
    for level in range(band['firstLevel'], int(f['levels'])):
        sill = (level + 0.56) * floor - tall / 2
        for j, bay in enumerate(band['windows']):
            a, b = bay['from'] * w.length, bay['to'] * w.length
            # At the turn to the gate a narrower window returns round the
            # corner. The next opening resumes the lighter ochre field.
            if j == 0:
                width = 2.68
                sash(
                    w,
                    C,
                    a + width / 2,
                    sill,
                    width,
                    tall,
                    4,
                    C['eastNeighbourShade'],
                    guard=detail,
                )
                corner_rails(w, C, a + width / 2, sill, width)
                sash(w, C, b - 1.42, sill, 2.84, tall, 3, C['eastNeighbourGlass'])
            else:
                glass = C[
                    'eastNeighbourShade'
                    if (j + level) % 5 == 0
                    else 'eastNeighbourGlass'
                ]
                sash(
                    w,
                    C,
                    (a + b) / 2,
                    sill,
                    b - a,
                    tall,
                    2 * bay['panes'],
                    glass,
                    guard=detail and level == 1 and j <= 3,
                )
    # Tree cover conceals much of the western stretch. Continue larger
    # lights below the structural bays, without assigning more shop names.
    end = SHOP_START + SHOP_BAYS * SHOP_PITCH
    n = round((w.length - end) / 4.0)
    pitch = (w.length - end - 0.6) / n
    for i in range(n):
        u = end + (i + 0.5) * pitch
        sash(w, C, u, 0.39, pitch - 0.56, 2.1, 4, C['eastNeighbourShade'])
        w.box(u, 2.889, pitch - 0.11, -0.012, 0.18, 0.53, C['eastNeighbourSpandrel'])
    w.box((w.length + end) / 2, 3.23, w.length - end, -0.01, 0.34, 0.11, C['white'])


def court_gallery(w, f, C, detail, entry):
    """157° shows high lights, paired windows, solid rails and a peach base."""
    rule = f['rule']['openCorridor']
    depth = -rule['depth']
    trim = C['eastNeighbourWhite']
    inset = rule['endInset']
    count = round(w.length / 3.85)
    pitch = (w.length - 2 * inset) / count
    floor = f['height'] / f['levels']
    door_u = entry['t'] * w.length if f['edge'] == entry['edge'] else None
    for level in range(rule['firstLevel'], int(f['levels'])):
        base = level * floor
        rail = base + rule['railHeight']
        w.box(
            w.length / 2,
            rail + 0.023,
            w.length - 2 * inset,
            -0.16,
            0.06,
            0.068,
            C['stone'],
        )
        w.box(
            w.length / 2,
            base - 0.102,
            w.length - 2 * inset - 0.024,
            -0.07,
            0.105,
            0.134,
            trim,
        )
        for i in range(count):
            u = inset + (i + 0.5) * pitch
            if i % 4 == 1:
                # A dark leaf beside the narrow fanlight, backed onto the
                # existing 1.1 m recessed wall, clear of the outer rail.
                w.box(
                    u + 0.66,
                    base + 1.15,
                    1.04,
                    depth - 0.01,
                    depth + 0.08,
                    2.30,
                    C['wood'],
                )
                w.panel(
                    u + 0.236,
                    u + 1.084,
                    base + 1.16,
                    base + 2.205,
                    depth + 0.09,
                    C['eastNeighbourShade'],
                )
                sash(
                    w,
                    C,
                    u - 0.8,
                    base + 0.84,
                    1.19,
                    1.92,
                    2,
                    C['eastNeighbourGlass'],
                    depth=depth,
                )
            else:
                sash(
                    w,
                    C,
                    u,
                    base + 0.84,
                    pitch - 0.64,
                    1.92,
                    4,
                    C['eastNeighbourGlass'],
                    depth=depth,
                )
            if i and i % 2 == 0:
                w.box(
                    u - pitch / 2, base + 2.989, 0.21, depth - 0.01, 0.008, 0.284, trim
                )
    # Stop the warm ground-floor finish at both cheeks of the actual entry.
    strips = [(0.06, w.length - 0.06)]
    if door_u is not None:
        half = entry['stairFlight']['width'] / 2
        strips = [(0.06, door_u - half), (door_u + half, w.length - 0.06)]
    for a, b in strips:
        w.box((a + b) / 2, 1.40, b - a, -0.016, 0.036, 3.37, C['livingWarm'])
        for h in (0.87, 2.74):
            w.box((a + b) / 2, h, b - a - 0.02, 0.024, 0.066, 0.078, trim)
        n = round((b - a) / 3.8)
        step = (b - a) / n
        for i in range(n):
            u = a + (i + 0.5) * step
            if i == 0 and f['edge'] == 4:
                w.box(u, 1.15, 1.58, 0.027, 0.142, 2.38, C['wood'])
                w.box(u, 2.46, 1.96, 0.02, 0.68, 0.071, C['shadeGlass'])
                w.box(u, 1.16, 0.044, 0.12, 0.18, 2.34, C['metal'])
            else:
                sash(
                    w,
                    C,
                    u,
                    0.966,
                    min(step - 0.81, 2.22),
                    1.55,
                    3,
                    C['eastNeighbourShade'],
                    guard=detail,
                )
            if i:
                w.box(u - step / 2, 1.50, 0.215, -0.027, 0.184, 3.18, trim)
    if door_u is not None:
        portal(w, C, entry, door_u)
    for u in (0.45, w.length - 0.45):
        x, y, h = w.vertex(u, 0.144, f['height'] / 2)
        w.mesh.cylinder(x, y, h, 0.085, f['height'], C['stone'], 8)
        for i in range(int(f['levels'])):
            w.box(u, i * floor + 0.61, 0.145, -0.08, 0.134, 0.07, C['metal'])


def portal(w, C, entry, center):
    """Frames and pulls sit on the three glazed bays in the shared entrance."""
    width = entry['width']
    frame = entry['doorFrame']
    pitch = width / frame['bays']
    span = pitch - frame['pierWidth']
    low = entry['landingHeight']
    trim = C['eastShopMetal']
    for i in range(frame['bays']):
        u = center - width / 2 + (i + 0.5) * pitch
        for up in (0.078, 2.04, 2.55):
            w.box(u, low + up, span - 0.017, 0.152, 0.239, 0.074, trim)
        for side in (-1, 1):
            w.box(
                u + side * (span / 2 - 0.03),
                low + 1.293,
                0.052,
                0.163,
                0.226,
                2.58,
                trim,
            )
        x = u + span * 0.31
        for h in (1.01, 1.32):
            w.box(x, low + h, 0.034, 0.17, 0.292, 0.034, trim)
        w.box(x, low + 1.16, 0.038, 0.266, 0.318, 0.378, trim)
    for side in (-1, 1):
        sash(
            w,
            C,
            center + side * 3.735,
            low + 0.86,
            0.83,
            1.32,
            2,
            C['eastNeighbourShade'],
        )
        x, y, h = w.vertex(center + side * 1.76, 0.62, low + 2.714)
        w.mesh.cylinder(x, y, h, 0.113, 0.046, C['eastShopFrame'], 10)
        w.mesh.cylinder(x, y, h - 0.025, 0.083, 0.019, C['white'], 10)


def west_block_windows(b, z, C, detail, facades):
    mesh = Mesh()
    entry = next(e for e in b['form']['entrances'] if e['id'] == 'north-court')
    for f in facades:
        w = Elevation(mesh, f, z)
        edge = f['edge']
        h = f['height']
        floor = h / f['levels']
        if edge == 2:
            south_ribbons(w, f, C, detail)
        elif edge in (4, 6):
            court_gallery(w, f, C, detail, entry)
        elif edge == 1:
            # The lower storey is the party wall with the low annex.
            for i in range(1, int(f['levels'])):
                sill = i * floor + 0.96
                sash(
                    w,
                    C,
                    w.length / 2,
                    sill,
                    2.52,
                    1.78,
                    4,
                    C['eastNeighbourShade'],
                    guard=detail,
                )
                corner_rails(w, C, w.length / 2, sill, 2.52)
        elif edge == 7:
            # The eastern end in the 2021 approach has blind ochre-framed
            # fields adjacent to the glazed corner. Retain a short court bay.
            for u in (0.32, 3.73, w.length - 0.38):
                w.box(u, h / 2, 0.38, -0.017, 0.183, h - 0.068, C['eastNeighbourOchre'])
            for i in range(int(f['levels'])):
                w.box(
                    (w.length + 3.73) / 2,
                    i * floor + 0.17,
                    w.length - 4.13,
                    -0.01,
                    0.115,
                    0.33,
                    C['eastNeighbourOchre'],
                )
                sash(w, C, 2, i * floor + 0.91, 2.32, 1.81, 3, C['eastNeighbourGlass'])
        elif edge == 3:
            # 65°: mostly solid pale gable, small paired lights and a wide
            # gridded corner at the street. The hidden bottom is estimated.
            for i in range(int(f['levels'])):
                w.box(
                    w.length / 2,
                    i * floor + 0.123,
                    w.length,
                    -0.015,
                    0.085,
                    0.214,
                    C['white'],
                )
                sash(
                    w, C, 1.99, i * floor + 0.86, 2.89, 1.97, 4, C['eastNeighbourGlass']
                )
                for u in (7.14, 8.14):
                    sash(
                        w,
                        C,
                        u,
                        i * floor + 1.27,
                        0.64,
                        0.91,
                        1,
                        C['eastNeighbourShade'],
                    )
            for u in (0.21, 3.95, w.length - 0.28):
                w.box(u, h / 2, 0.315, -0.01, 0.185, h - 0.068, C['white'])
        elif edge == 5:
            for i in range(int(f['levels'])):
                sash(
                    w,
                    C,
                    w.length / 2,
                    i * floor + 1.12,
                    1.36,
                    1.64,
                    2,
                    C['eastNeighbourGlass'],
                )
    return mesh


def facade_details(b, z, C, detail, facades):
    if b['id'] == WEST_SHOPS and any(
        e['id'] == 'north-court' for e in b['form']['entrances']
    ):
        return west_block_windows(b, z, C, detail, facades)
    m = Mesh()
    trim = C['eastNeighbourWhite']
    east = b['id'] == EAST_25
    for facade_index, facade in enumerate(facades):
        a, c = facade['start'], facade['end']
        length = math.dist(a, c)
        if length < 0.5:
            continue
        tx, ty = (c[0] - a[0]) / length, (c[1] - a[1]) / length
        nx, ny = facade['normal']
        angle = math.atan2(ty, tx)
        h, levels = facade['height'], max(1, round(facade['levels']))
        floor = h / levels

        band = facade['rule'].get('windowBands')
        corridor = facade['rule'].get('openCorridor')
        recess = 0
        if band:
            add_band_windows(m, facade, z, C, detail)

        def box(u, height, width, depth, tall, material, offset):
            offset -= recess
            m.box(
                a[0] + tx * u + nx * offset,
                a[1] + ty * u + ny * offset,
                z + height,
                width,
                depth,
                tall,
                material,
                angle,
            )

        # The same bands, corner strips and sills survive the near/base swap.
        for level in range(1, levels):
            if band or corridor:
                continue
            box(length / 2, level * floor, length, 0.06, 0.22, trim, 0.045)
        for u in (0.12, length - 0.12):
            box(u, h / 2, 0.24, 0.055, h, trim, 0.035)
        if length < 2:
            continue
        count = max(1, int(length / 4))
        width = min(2.1, length / count * 0.60)
        shops = shop_layout(b, facade)
        street_side = b['id'] == WEST_SHOPS and shops is not None
        for level in range(levels):
            if band and band['firstLevel'] <= level <= band.get(
                'lastLevel', levels - 1
            ):
                continue
            recess = (
                corridor['depth']
                if corridor
                and corridor['firstLevel']
                <= level
                <= corridor.get('lastLevel', levels - 1)
                else 0
            )
            # The historical street view shows taller upper-storey openings
            # and pale warm panels below them; unseen elevations stay unchanged.
            street_upper = street_side and level > 0
            tall = min(2.1, floor * 0.64) if street_upper else min(1.65, floor * 0.50)
            center_z = (level + 0.56) * floor
            for column in range(count):
                u = (column + 0.5) * length / count
                if (
                    recess
                    and min(u, length - u) < corridor['endInset'] + (width + 0.24) / 2
                ):
                    continue
                if level == 0 and shops:
                    shop_start, bays, pitch = shops
                    if (
                        u + width / 2 > shop_start
                        and u - width / 2 < shop_start + bays * pitch
                    ):
                        continue
                x, y = a[0] + tx * u, a[1] + ty * u
                # Keep even estimated existing entrances unobstructed.
                if level == 0 and any(
                    abs((x - e['center'][0]) * nx + (y - e['center'][1]) * ny) < 0.25
                    and abs((x - e['center'][0]) * tx + (y - e['center'][1]) * ty)
                    < (width + e['width']) / 2 + 0.10
                    for e in b['form']['entrances']
                ):
                    continue
                if street_upper:
                    box(
                        u,
                        level * floor + 0.40,
                        width + 0.14,
                        0.018,
                        0.54,
                        C['eastNeighbourSpandrel'],
                        0.012,
                    )
                glass = C[
                    'eastNeighbourShade'
                    if (column + level * 3 + facade_index) % 7 < 2
                    else 'eastNeighbourGlass'
                ]
                box(
                    u,
                    center_z,
                    width + 0.14,
                    0.04,
                    tall + 0.14,
                    C['eastNeighbourShade'],
                    0.025,
                )
                box(u, center_z, width, 0.012, tall, glass, 0.065)
                for side in (-1, 1):
                    box(
                        u + side * (width + 0.065) / 2,
                        center_z,
                        0.065,
                        0.06,
                        tall + 0.13,
                        trim,
                        0.095,
                    )
                    box(
                        u,
                        center_z + side * (tall + 0.065) / 2,
                        width,
                        0.06,
                        0.065,
                        trim,
                        0.095,
                    )
                # A closed sloped sill meets the bottom frame and sheds outwards.
                # Keep its maximum projection at the existing 15 cm clearance.
                sill_top = center_z - tall / 2 - 0.065

                def sill_point(along, offset, height):
                    offset -= recess
                    return (
                        a[0] + tx * along + nx * offset,
                        a[1] + ty * along + ny * offset,
                        z + height,
                    )

                top_points = [
                    sill_point(u + side * (width + 0.24) / 2, offset, sill_top - drop)
                    for side, offset, drop in (
                        (-1, 0, 0),
                        (1, 0, 0),
                        (1, 0.15, 0.03),
                        (-1, 0.15, 0.03),
                    )
                ]
                vertices = top_points + [(x, y, h - 0.045) for x, y, h in top_points]
                for face in (
                    (0, 1, 2, 3),
                    (7, 6, 5, 4),
                    (0, 4, 5, 1),
                    (1, 5, 6, 2),
                    (2, 6, 7, 3),
                    (3, 7, 4, 0),
                ):
                    m.face([vertices[i] for i in face], trim)
                # The normal viewing distance must retain the window identity.
                # Stop mullions at the transom instead of overlapping coplanar faces.
                cross_z, bar = center_z + tall * 0.23, 0.035
                for division in (-1, 1):
                    for lo, hi in (
                        (center_z - tall / 2, cross_z - bar / 2),
                        (cross_z + bar / 2, center_z + tall / 2),
                    ):
                        box(
                            u + division * width / 6,
                            (lo + hi) / 2,
                            bar,
                            0.04,
                            hi - lo,
                            trim,
                            0.095,
                        )
                box(u, cross_z, width, 0.04, bar, trim, 0.095)
                if not detail:
                    continue
                # Small guards are confined to East 25's lower visible floors.
                if east and level < 3:
                    for bar in range(1, 10):
                        box(
                            u - width / 2 + width * bar / 10,
                            center_z,
                            0.016,
                            0.012,
                            tall,
                            trim,
                            0.145,
                        )
                    for row in (-0.32, 0.32):
                        box(u, center_z + tall * row, width, 0.012, 0.018, trim, 0.145)
        # The pipe is on the gate-facing west wall, inside the existing clearance.
        if east and nx < -0.99 and length > 10:
            u = length - 0.42
            m.cylinder(
                a[0] + tx * u + nx * 0.115,
                a[1] + ty * u + ny * 0.115,
                z + h / 2,
                0.03,
                h,
                trim,
                n=8,
            )
    return m


def shopfront_details(b, z, C, detail, facades):
    """Bounded street frontage: west photo-informed, east user-located.

    Bays are modeling divisions, not confirmed tenants. East 25 uses neutral
    blank sign panels because its current shop finishes are not verified.
    """
    m = Mesh()
    for facade in facades:
        layout = shop_layout(b, facade)
        if layout is None:
            continue
        start, bays, pitch = layout
        end = start + bays * pitch
        east = b['id'] == EAST_25
        a, c = facade['start'], facade['end']
        length = math.dist(a, c)
        tx, ty = (c[0] - a[0]) / length, (c[1] - a[1]) / length
        nx, ny = facade['normal']
        angle = math.atan2(ty, tx)

        def box(u, height, width, depth, tall, material, offset):
            m.box(
                a[0] + tx * u + nx * offset,
                a[1] + ty * u + ny * offset,
                z + height,
                width,
                depth,
                tall,
                C[material],
                angle,
            )

        middle, span = (start + end) / 2, end - start
        # A modest paved apron follows the existing terrain. It stops before
        # the mapped street and before the adjoining building's shared corner.
        u_cuts = {start - 0.15 + (span + 0.30) * cell / 16 for cell in range(17)}
        joints = [start + i * pitch for i in range(1, bays)] if east else []
        for joint in joints:
            u_cuts.update((joint - 0.006, joint + 0.006))
        u_cuts = sorted(u_cuts)
        offsets = [0, 1, 1.494, 1.506, 2, 3] if east else [0, 1, 2, 3]
        for u0, u1 in zip(u_cuts, u_cuts[1:]):
            for v0, v1 in zip(offsets, offsets[1:]):
                points = []
                for u, offset in ((u0, v0), (u1, v0), (u1, v1), (u0, v1)):
                    x, y = a[0] + tx * u + nx * offset, a[1] + ty * u + ny * offset
                    points.append((x, y, paving_height(x, y)))
                if tx * ny - ty * nx < 0:
                    points.reverse()
                # Partition the paving itself: no floating or coplanar overlay lines.
                in_joint = east and (
                    1.494 < (v0 + v1) / 2 < 1.506
                    or any(abs((u0 + u1) / 2 - joint) < 0.006 for joint in joints)
                )
                m.face(
                    points, C['eastShopPavingJoint' if in_joint else 'eastShopPaving']
                )
        if east:
            for bay in range(bays):
                box(
                    start + (bay + 0.5) * pitch,
                    2.91,
                    pitch - 0.16,
                    0.12,
                    0.68,
                    'eastShopNeutral',
                    0.08,
                )
            box(middle, 3.29, span + 0.08, 0.18, 0.06, 'eastNeighbourWhite', 0.10)
        else:
            # Pale end bay, a wider red fascia, then several narrower
            # finishes in the 292° panorama. No tenant lettering.
            for first, last, mat in (
                (0, 1, 'eastNeighbourSpandrel'),
                (1, 3, 'eastShopRed'),
                (3, 4, 'eastNeighbourWhite'),
                (4, 5, 'eastNeighbourOchre'),
                (5, 6, 'eastNeighbourCream'),
                (6, 8, 'eastShopFrame'),
                (8, 9, 'eastShopNeutral'),
            ):
                box(
                    start + (first + last) * pitch / 2,
                    3.026,
                    (last - first) * pitch - 0.036,
                    0.252,
                    0.812,
                    mat,
                    0.113,
                )
            box(middle, 3.471, span + 0.08, 0.324, 0.091, 'eastNeighbourWhite', 0.15)

        def point(u, offset, height):
            return (
                a[0] + tx * u + nx * offset,
                a[1] + ty * u + ny * offset,
                z + height,
            )

        # A shallow straight eave. The west follows the broad filmed treatment;
        # the east is a restrained architectural estimate, not a verified canopy.
        projection, edge_top = (0.48, 2.62) if east else (0.72, 2.57)
        top_points = [
            point(start, 0.18, 2.67),
            point(end, 0.18, 2.67),
            point(end, projection, edge_top),
            point(start, projection, edge_top),
        ]
        vertices = top_points + [(x, y, h - 0.035) for x, y, h in top_points]
        for face in (
            (0, 1, 2, 3),
            (7, 6, 5, 4),
            (0, 4, 5, 1),
            (1, 5, 6, 2),
            (2, 6, 7, 3),
            (3, 7, 4, 0),
        ):
            m.face([vertices[i] for i in face], C['eastNeighbourWhite'])
        box(
            middle,
            edge_top - 0.07,
            span,
            0.03,
            0.07,
            'eastShopMetal',
            projection - 0.015,
        )

        for bay in range(bays):
            u = start + (bay + 0.5) * pitch
            width, bottom, top = pitch - 0.32, 0.18, 2.52
            center, tall = (bottom + top) / 2, top - bottom
            # A wide display window and a narrower recessed door read as a
            # shop even at the gate overview scale, without painted lettering.
            door_width = 0.94
            split = u + width / 2 - door_width
            display_width = width - door_width - 0.075
            display_u = u - width / 2 + display_width / 2
            door_u = u + width / 2 - door_width / 2
            # Differently toned panes and thin transoms replace one opaque-looking
            # sheet. Keep these readable divisions in both shipping LODs.
            pane_width = (display_width - 0.035) / 2
            for side in (-1, 1):
                pane_u = display_u + side * (pane_width + 0.035) / 2
                box(
                    pane_u,
                    1.23,
                    pane_width,
                    0.018,
                    1.86,
                    'eastShopReflectGlass' if side == -1 else 'eastShopDisplayGlass',
                    0.20,
                )
                box(pane_u, 2.36, pane_width, 0.018, 0.32, 'eastShopReflectGlass', 0.20)
            box(display_u, 1.23, 0.035, 0.035, 1.86, 'eastShopMetal', 0.23)
            box(display_u, 2.36, 0.035, 0.035, 0.32, 'eastShopMetal', 0.23)
            box(display_u, 2.18, display_width, 0.035, 0.04, 'eastShopMetal', 0.23)
            box(
                door_u,
                center,
                door_width,
                0.018,
                tall,
                'eastNeighbourGlass' if east else 'eastNeighbourShade',
                0.065,
            )
            leaf_width = door_width - 0.06 if east else door_width - 0.078
            box(
                door_u,
                0.28,
                leaf_width,
                0.035,
                0.20 if east else 0.18,
                'eastShopMetal',
                0.09,
            )
            if east:
                # Thin leaf stiles sit behind the deeper opening frame. Rails butt
                # into the stiles instead of layering bright faces at the corners.
                for side in (-1, 1):
                    box(
                        door_u + side * (door_width - 0.03) / 2,
                        center,
                        0.03,
                        0.04,
                        tall,
                        'eastShopMetal',
                        0.09,
                    )
                for height in (bottom + 0.015, top - 0.015):
                    box(door_u, height, leaf_width, 0.04, 0.03, 'eastShopMetal', 0.09)
            for side in (-1, 1):
                box(
                    u + side * (width + 0.06) / 2,
                    center,
                    0.06,
                    0.23,
                    tall + 0.12,
                    'eastShopFrame',
                    0.13,
                )
                box(
                    u,
                    center + side * (tall + 0.06) / 2,
                    width,
                    0.23,
                    0.06,
                    'eastShopFrame',
                    0.13,
                )
            box(split - 0.0375, center, 0.075, 0.23, tall, 'eastShopFrame', 0.13)
            box(door_u, 2.18, door_width, 0.055, 0.05, 'eastShopFrame', 0.105)
            box(display_u, 0.24, display_width, 0.08, 0.12, 'eastShopMetal', 0.20)
            # Both steps extend down to the existing foundation: no thin slabs
            # suspended above the sloping street-side terrain.
            if east:
                # Seat the sill below the opening frame, without coincident top faces.
                # The shallow threshold has a closed 20 mm bevel at its outer lip.
                profile = [
                    (0, -0.50),
                    (0.32, -0.50),
                    (0.32, 0.10),
                    (0.30, 0.12),
                    (0, 0.12),
                ]
                ends = [
                    [
                        point(u + side * (width + 0.20) / 2, offset, height)
                        for offset, height in profile
                    ]
                    for side in (-1, 1)
                ]
                for i in range(len(profile)):
                    j = (i + 1) % len(profile)
                    m.face(
                        [ends[0][i], ends[0][j], ends[1][j], ends[1][i]],
                        C['eastNeighbourWhite'],
                    )
                m.face(ends[0][::-1], C['eastNeighbourWhite'])
                m.face(ends[1], C['eastNeighbourWhite'])
            else:
                box(u, -0.192, width + 0.20, 0.36, 0.636, 'eastNeighbourWhite', 0.148)
                for side in (-1, 1):
                    box(
                        door_u + side * 0.44,
                        1.447,
                        0.044,
                        0.048,
                        2.16,
                        'eastShopMetal',
                        0.094,
                    )
                box(
                    door_u,
                    2.49,
                    door_width - 0.086,
                    0.054,
                    0.06,
                    'eastShopMetal',
                    0.104,
                )
            if not east:
                box(u, -0.27, width + 0.19, 0.30, 0.46, 'eastNeighbourWhite', 0.47)
            handle_u = split + 0.15
            box(handle_u, 1.20, 0.035, 0.035, 0.40, 'eastNeighbourWhite', 0.18)
            for height in (1.03, 1.37):
                box(
                    handle_u,
                    height,
                    0.035 if east else 0.024,
                    0.10 if east else 0.126,
                    0.025,
                    'eastNeighbourWhite',
                    0.13,
                )
            if detail:
                for side in (-1, 1):
                    bracket_u = u + side * (width / 2 - 0.12)
                    m.line(
                        point(bracket_u, 0.18, 2.22),
                        point(bracket_u, projection - 0.06, edge_top - 0.03),
                        0.012,
                        C['eastShopFrame'],
                    )
        for divider in range(bays + 1):
            u = start + divider * pitch
            box(
                u,
                1.36,
                0.20,
                0.12,
                2.52,
                'eastNeighbourWhite'
                if east
                else ('eastShopRed' if divider == 2 else 'eastShopNeutral'),
                0.065,
            )
    return m
