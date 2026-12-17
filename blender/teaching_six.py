"""六教: three mapped courtyards, four entrances and an open north–south ground floor.

Portal locations follow the university's 2025 entrance diagram. Dimensions,
back/side facade details and thresholds are estimates, not a measured survey.
"""

from geometry import Mesh
from sixth_bull import add_sixth_bull
from sixth_courts import APRON_LEVELS, LANDING, SOFFIT, SOUTH_RISERS, courts
from sixth_frontage import (
    corner_pavilions,
    east_end,
    finishes,
    forecourt,
    long_front,
    portico,
    southwest_stair,
)


def teaching_six(l, b, z, C, detail=True):
    finishes(C)
    e = b['architecture']
    m = Mesh()
    wall = C['stone']
    trim = C['white']
    glass = C['glass']
    h = b['height'] - 3.0
    for i, p in enumerate(e['parts']):
        part = Mesh()
        part.extrude(
            p['polygons'],
            p['triangles'],
            z + (SOFFIT if i else -0.3),
            (h - SOFFIT) if i else p['height'] + 0.3,
            wall,
            trim,
        )
        # The packed shells run clockwise outside and CCW around voids.
        # Earcut roof triangles already face up. Reverse only the wall quads.
        part.f = [face[::-1] if len(face) == 4 else face for face in part.f]
        m.add_part(p['name'], part)
    ceiling = Mesh()
    cp = e['passageCeilings']
    for poly, tri in zip(cp['polygons'], cp['triangles']):
        flat = [v for ring in poly for v in ring[:-1]]
        for i in range(0, len(tri), 3):
            ceiling.face(
                [
                    (flat[k][0], flat[k][1], z + SOFFIT)
                    for k in reversed(tri[i : i + 3])
                ],
                trim,
            )
    m.add_part('南北及侧门架空通道顶板', ceiling)
    # The long fronts and east end have their own surveyed bay rhythms.
    facade = Mesh()
    for i in range(13):
        y = (i - 6) * 59.932 / 13
        for f in range(6):
            if f == 0 and abs(y) < 6:
                continue
            wh = 2.8 if f == 0 else 1.9
            zz = z + (2.8 if f == 0 else SOFFIT + (f - 0.5) * (h - SOFFIT) / 5)
            if detail:
                facade.box(-57.254, y, zz, 0.16, 3.41, wh + 0.18, trim)
                facade.box(-57.364, y, zz, 0.09, 3.23, wh, glass)
                facade.box(-57.434, y, zz, 0.1, 0.06, wh, trim)
            else:
                facade.face(
                    [
                        (-57.254, y + dy, zz + dz)
                        for dy, dz in [
                            (1.615, -wh / 2),
                            (-1.615, -wh / 2),
                            (-1.615, wh / 2),
                            (1.615, wh / 2),
                        ]
                    ],
                    glass,
                )
    if detail:
        for f in range(5):
            level = z + SOFFIT + (f + 0.5) * (h - SOFFIT) / 5
            facade.box(-57.294, 0, level - 1.19, 0.5, 59.932, 0.25, trim)
        for i in range(14):
            facade.box(
                -57.464,
                (i - 6.5) * 59.932 / 13,
                z + (h + SOFFIT) / 2,
                0.72,
                0.65,
                h - SOFFIT,
                trim,
            )
    facade.box(-57.114, 0, z + h + 0.25, 0.8, 60.282, 0.55, trim)
    m.add_part('窗框、层间线脚与竖向石材立柱', facade)
    roof = Mesh()
    # Thin canopy along the perimeter, lifted on posts like the official photograph.
    for y in [-29.966, 29.966]:
        roof.box(0, y, z + 25.85, 100, 2.4, 0.28, C['wood'])
        for x in range(-48, 49, 9):
            roof.box(x, y, z + (25.85 + h) / 2, 0.28, 0.3, 25.85 - h, trim)
    m.add_part('平屋顶挑檐与架空顶层框架', roof)
    raised = Mesh()
    # Four short roofs on the strips between courts in the 2025 orthophoto.
    for x in [-20.5, 20.5]:
        for y in [-14.3, 14.3]:
            raised.box(x, y, z + h + 0.82, 13.8, 4.1, 1.66, C['sixthLimestone'])
            raised.box(x, y, z + h + 1.75, 14.4, 4.5, 0.20, C['libraryStone'])
    m.add_part('中庭两旁 · 两组南北成对凸起屋面', raised)
    for side in [-1, 1]:
        long_front(m, side, z, C, detail)
        portico(m, side, z, C, detail)
    corner_pavilions(m, z, C, detail)
    east_end(m, z, C, detail)
    forecourt(m, C, detail)
    add_sixth_bull(m, C, detail)
    southwest_stair(m, z, C)
    courts(m, e, z, h, C, detail)
    for ent in e['entrances']:
        part = Mesh()
        w = 26.9 if ent['id'] == 'south' else ent['width']
        major = ent['id'] in ('south', 'north')
        # Open portals: do not insert a cosmetic door slab across the through passage.
        if not major:
            cw = 10
            part.box(0, -1.5, z + 4.85, cw, 4, 0.35, trim)
            part.box(0, -1.52, z + 5.08, cw + 0.6, 4.5, 0.18, C['wood'])
            for x in [-4.1, 4.1]:
                part.box(x, -1, z + 2.25, 0.85, 0.85, 4.9, C['sixthGranite'])
                if detail:
                    part.box(x, -1, z + 4.62, 1.08, 1.08, 0.22, trim)
        # The oblique 2017 south view shows seven nosings against the
        # right pier. The separate southwest flight has its own datum.
        # The side and rear flights tie into the same through hall. Their
        # counts are inferred from the approach heights, not photographed.
        stair_base = APRON_LEVELS[ent['id']]
        count = (
            SOUTH_RISERS
            if ent['id'] == 'south'
            else round((LANDING - stair_base) / 0.15)
        )
        rise = (LANDING - stair_base) / count
        going = 0.35
        slabs = round(w / 1.8)
        for i in range(count):
            front = -4 + i * going
            run = going if i < count - 1 else -front
            top = stair_base + rise * (i + 1)
            part.box(
                0,
                front + run / 2,
                z + (top - 0.3) / 2,
                w + 0.4,
                run,
                top + 0.3,
                C['gateStone'],
                bottom=False,
            )
            if detail:
                part.box(0, front + 0.03, z + top - 0.024, w + 0.41, 0.1, 0.043, trim)
                for j in range(1, slabs):
                    x = (w + 0.4) * (j / slabs - 0.5)
                    part.face(
                        [
                            (x + dx, front + dy, z + top + 0.006)
                            for dx, dy in [
                                (-0.009, 0.035),
                                (0.009, 0.035),
                                (0.009, run),
                                (-0.009, run),
                            ]
                        ],
                        C['libraryStone'],
                    )
        if detail and ent['id'] != 'south':
            for sx in (-1, 1):
                x = sx * (6.45 if major else w / 2 + 0.06)
                for i in (0, (count - 1) // 2, count - 1):
                    y = -3.8 + i * going
                    foot = z + stair_base + rise * (i + 1)
                    part.line(
                        (x, y, foot - 0.02), (x, y, foot + 0.95), 0.035, C['metal'], 6
                    )
                part.line(
                    (x, -3.8, z + stair_base + rise + 0.95),
                    (x, -3.8 + (count - 1) * going, z + LANDING + 0.95),
                    0.045,
                    C['metal'],
                    6,
                )
        part.rotate_z(0, 0, ent['angle'])
        ex, ey = ent['center']
        part.v = [(x + ex, y + ey, zz) for x, y, zz in part.v]
        m.add_part(
            {'south': '南门', 'north': '北门', 'west': '西侧门', 'east': '东侧门'}[
                ent['id']
            ]
            + ' · 开放门厅、雨棚、台阶',
            part,
        )
    m.rotate_z(0, 0, e['angle'])
    ox, oy = e['origin']
    m.v = [(x + ox, y + oy, zz) for x, y, zz in m.v]
    return m
