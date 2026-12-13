"""Shop street and the lane behind it, March 2019."""

from .gate_wings import grille, recessed
from .surveyed_details import condenser, street_shops
from .walls import Edge, cap, cell


def screen(m, e, l, r, lo, hi, p, cols, rows):
    e.rect(m, l, r, lo, hi, -0.12, p['shade'])
    e.reveal(m, l, r, lo, hi, 0, -0.12, p['cream'])
    for i in range(1, cols):
        t = l + i * (r - l) / cols
        e.rect(m, t - 0.038, t + 0.038, lo, hi, 0, p['band'])
    for j in range(1, rows):
        h = lo + j * (hi - lo) / rows
        e.rect(m, l, r, h - 0.04, h + 0.04, 0.012, p['band'])


def south_rooms(m, e, z, h, p, near, central):
    step = h / 7
    n = 7 if central else 4
    if not central:
        street_shops(
            m, e, 0, e.length, z, step * 3, p, near, (p['blueGrey'], p['render'])
        )
    else:
        for i in range(1, 4):
            t = i * e.length / 4
            e.beam(
                m, t - 0.1, t + 0.1, z + h - 0.1, z + h + 0.79, 0.16, 0.32, p['band']
            )
    for j in range(3, 7):
        lo = z + j * step
        for i in range(n):
            l, r = i * e.length / n, (i + 1) * e.length / n
            mid = (l + r) / 2
            for a, b in [(l, mid - 1.24), (mid + 1.24, r)]:
                recessed(m, e, a, b, lo, lo + step, p['cream'], p, near, barred=j == 3)
                e.beam(m, a, b, lo + 0.05, lo + 0.21, 0.046, 0.14, p['shellPink'])
            for a, b in [(mid - 1.24, mid), (mid, mid + 1.24)]:
                cell(
                    m,
                    e,
                    a,
                    b,
                    lo,
                    lo + step,
                    a + 0.17,
                    b - 0.17,
                    lo + 1.35,
                    lo + step - 0.49,
                    0,
                    0.14,
                    p['cream'],
                    p,
                    near,
                )
                condenser(m, e, (a + b) / 2, lo + 1, p, near)
    e.beam(m, 0, e.length, z + h + 0.76, z + h + 0.92, 0.04, 0.72, p['band'])


def fifteen(m, b, z, p, near):
    # Low tiled annex at the east end of the mapped T. The central staircase
    # on the lane has half-level screens directly over a sheltered door.
    r = b['polygons'][0][0]
    north = Edge(r[7], r[0])
    join = north.length - 7.2
    corner = north.p(join, 0, 0)[:2]
    # One continuous plinth up to the door sill. Starting the wall at datum
    # would also generate a coincident stone skirt on the old north profile.
    sill = z + 0.06
    # Published ground relative to the 2.54 m datum, west to east.
    embed = 0.08
    grade = (
        (0, -0.114),
        (12.26, -0.133),
        (14.13, -0.151),
        (join, -0.334),
        (23.42, -0.390),
        (north.length, -0.525),
    )
    plinth_start = len(m.v)
    for (l, hl), (v, hv) in zip(grade, grade[1:]):
        m.face(
            [
                north.p(v, 0, z + hv - embed),
                north.p(l, 0, z + hl - embed),
                north.p(l, 0, sill),
                north.p(v, 0, sill),
            ],
            p['plinth'],
        )
    core_start = len(m.v)
    m.parts.append(('北侧顺坡勒脚', plinth_start, core_start))
    core = r[2:8] + [corner]
    h = b['height']
    step = h / 6
    cap(m, core, z + h, p['roof'])
    for i, (a, c) in enumerate(zip(core, core[1:] + core[:1])):
        e = Edge(a, c)
        w = e.length
        if i != 5:
            e.rect(m, 0, w, z - 0.5, z, 0, p['plinth'])
        e.beam(m, 0, w, z + h, z + h + 0.48, -0.08, 0.24, p['shade'])
        e.beam(m, 0, w, z + h - 0.13, z + h + 0.03, 0.08, 0.63, p['band'])
        if i == 5:
            mid = w / 2
            for j in range(6):
                lo = z + j * step
                for k in (0, 1, 3, 4):
                    l, rgt = k * w / 5, (k + 1) * w / 5
                    cell(
                        m,
                        e,
                        l,
                        rgt,
                        lo if j else sill,
                        lo + step,
                        l + 1.26,
                        rgt - 1.26,
                        lo + 0.86,
                        lo + 2.59,
                        0,
                        0.22,
                        p['cream'],
                        p,
                        near,
                    )
                    if j < 3:
                        grille(
                            m, e, l + 1.26, rgt - 1.26, lo + 0.86, lo + 2.59, p, near
                        )
                if j < 3:
                    for t in (w / 5, 4 * w / 5):
                        for off in (1.22, 1.97):
                            condenser(m, e, t, lo + off, p, near)
            for side in (-1, 1):
                t = mid + side * 1.16
                e.rect(
                    m,
                    min(t, mid + side * w / 10),
                    max(t, mid + side * w / 10),
                    sill,
                    z + h,
                    0,
                    p['cream'],
                )
                e.beam(m, t - 0.06, t + 0.06, z, z + h, 0.07, 0.18, p['band'])
            l, v = mid - 1.16, mid + 1.16
            cell(
                m,
                e,
                l,
                v,
                sill,
                z + 3,
                l + 0.22,
                v - 0.22,
                sill,
                z + 2.47,
                0,
                0.48,
                p['shade'],
                p,
                near,
            )
            e.beam(m, mid - 2, mid + 2, z + 2.68, z + 2.84, 0.83, 1.75, p['shade'])
            for j in range(5):
                lo = z + 3 + j * step
                cell_top = lo + 1.56
                e.rect(m, l, l + 0.38, lo, cell_top, 0, p['cream'])
                e.rect(m, v - 0.38, v, lo, cell_top, 0, p['cream'])
                screen(m, e, l + 0.38, v - 0.38, lo, cell_top, p, 7, 3)
                e.rect(m, l, v, cell_top, lo + step, 0, p['cream'])
            e.rect(m, l, v, z + 3 + 5 * step, z + h, 0, p['cream'])
        elif i in (1, 3):
            n = round(w / 4)
            for j in range(6):
                lo = z + j * step
                for k in range(n):
                    l, v = k * w / n, (k + 1) * w / n
                    cell(
                        m,
                        e,
                        l,
                        v,
                        lo,
                        lo + step,
                        l + 1,
                        v - 1,
                        lo + 0.86,
                        lo + 2.59,
                        0,
                        0.2,
                        p['cream'],
                        p,
                        near,
                    )
        else:
            e.rect(m, 0, w, z, z + h, 0, p['cream'])
    annex_start = len(m.v)
    m.parts.append(('主楼立面与屋顶', core_start, annex_start))
    annex = [corner, *r[:3]]
    bases = (sill, z + grade[-1][1] - embed, z - 0.5)
    for a, c, base in zip(annex, annex[1:], bases):
        e = Edge(a, c)
        e.rect(m, 0, e.length, base, z + 0.95, 0, p['plinth'])
        e.rect(m, 0, e.length, z + 0.95, z + 6.6, 0, p['cream'])
        e.beam(m, 0, e.length, z + 3.19, z + 3.34, 0.01, 0.06, p['render'])
        e.beam(m, 0, e.length, z + 6.48, z + 6.65, 0.08, 0.45, p['band'])
    a, c, d, f = [(*pt, z + 6.6) for pt in annex]
    u = Edge(a, f).p(4.6, 0, z + 7.7)
    v = Edge(c, d).p(4.6, -2, z + 7.7)
    for face in [(a, u, v, c), (c, v, d), (d, v, u, f)]:
        m.face(face, p['brick'])
    m.parts.append(('东配房与坡屋面', annex_start, len(m.v)))
