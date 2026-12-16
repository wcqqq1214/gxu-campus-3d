"""Lake approach and covered arcade at the Student Activity Centre.

The electrical engineering group portrait (dqgc.gxu.edu.cn/info/1057/3975.htm)
shows grey stone flags, shallow risers and the recessed curved glazed lobby.
Dimensions and the taper to the modelled lakeside path are estimates.
"""

import math

from campus_fitments import building_datum
from court_surfaces import panel, skirt, stations
from entrance_paving import Approach
from geometry import Mesh
from student_center import SETBACK, ccw, curtain_wall

STONE = ('bcbab3', 'b6b6b0', 'c1bfb9', 'b8b7b1', 'b8b8b6', 'bdbbb5', 'c2c0b9')


def mix(a, b, t):
    return tuple(x + t * (y - x) for x, y in zip(a, b))


def frontage(outer, wall, indices):
    """Point pairs on the actual mitred soffit and curtain wall, west to east."""
    pairs = []
    for a, b in zip(indices, indices[1:]):
        for t in stations(0, 1, 0.81 / math.dist(wall[a], wall[b]))[:-1]:
            pairs.append((mix(outer[a], outer[b], t), mix(wall[a], wall[b], t)))
    j = indices[-1]
    pairs.append((outer[j], wall[j]))
    return pairs


def lake_walk(scene, b, ground):
    outer = ccw(b['polygons'][0][0])
    wall, south, _ = curtain_wall(outer)
    rows = frontage(outer, wall, south)
    z = building_datum(b)
    m = Mesh()
    n = len(rows) - 1

    def point(i, d, h):
        edge, behind = rows[i]
        return *mix(edge, behind, -d / SETBACK), z + h

    def band(left, right, tint):
        for i, (a, b, c, d) in enumerate(zip(left, right, right[1:], left[1:])):
            m.face([a, b, c], tint(i))
            m.face([a, c, d], tint(i))
        for a, b in [(left[0], right[0]), (right[-1], left[-1])]:
            if abs(a[2] - b[2]) < 0.005:
                skirt(m, [a, b], 1.02, '968f85')

    def line(d, h):
        return [point(i, d, h) for i in range(n + 1)]

    def blocks(j):
        return lambda i: STONE[(23 * i + 5 * j + 7 * i * j) % len(STONE)]

    # Four rises. Each tread ends with a small contrasting nosing, not a
    # second plane superimposed on the granite.
    back = line(-SETBACK, 0.72)
    for j, d in enumerate((-1.123, -0.68, -0.247, 0.235)):
        front = line(d, 0.72)
        band(back, front, blocks(j))
        back = front
    for j in range(4):
        h = 0.72 - j * 0.16
        d = 0.297 + j * 0.389
        rim = line(d, h)
        band(back, rim, lambda i: 'd8d3c8')
        drip = line(d, h - 0.042)
        band(rim, drip, lambda i: '948e83')
        toe = line(d, h - 0.16)
        band(drip, toe, lambda i: '726f69' if j < 3 else '8b877d')
        if j < 3:
            back = line(d + 0.327, h - 0.16)
            band(toe, back, blocks(j + 2))
    landing = line(2.102, 0.08)
    band(toe, landing, blocks(6))
    # Fan onto the existing red path. The eastern end of that mesh stops
    # before the old tree. Taper the court clear of the last planting pocket.
    path = Approach(281.1, 22.5, -0.374, scene.objects['site-mainwalk-0-0'], 2, 11)
    end = []
    for i in range(n + 1):
        u = -7.16 + 10.05 * i / n
        d, level = path.kerb(u)
        end.append((*path.xy(u, d), level + 0.013))
    back = landing
    for j in range(1, 12):
        row = []
        for a, b in zip(landing, end):
            x, y, h = mix(a, b, j / 11)
            row.append((x, y, max(h, ground(x, y) + 0.026)))
        band(back, row, blocks(j + 6))
        back = row
    skirt(m, back, 0.51, '9a958d')
    return m


def east_walk(m, outer, wall, east, z):
    """Join the east return to the mapped 2.2 m footway across the lawn."""
    pairs = frontage(outer, wall, east)
    size = len(pairs) - 1
    # First shared footway cross-section clear of the inside of the door.
    low = (325.101, 36.203, 3.933)
    high = (325.816, 38.281, 3.917)

    def at(i, t):
        edge, behind = pairs[i]
        if t < 0:
            return *mix(edge, behind, -t), z + 0.36
        goal = mix(low, high, i / size)
        return (*mix(edge, goal, t), (z + 0.36) * (1 - t) + (goal[2] + 0.019) * t)

    panel(
        m,
        m,
        range(size + 1),
        list(reversed([-1, -0.5] + stations(0, 1, 0.12))),
        at,
        lambda i, j, *_: STONE[(i + 3 * j) % len(STONE)],
        depth=0.75,
    )


def arcade(m, outer, wall, ground, z, openings):
    """Seat the recessed spandrel and all columns of the raised west wing."""
    for i, a in enumerate(outer):
        j = (i + 1) % len(outer)
        b = outer[j]
        if max(a[0], b[0]) < 256.2:
            if math.dist(a, b) > 2.7:
                x, y = wall[i]
                h = max(z - ground(x, y) + 0.44, 0.4)
                m.cylinder(x, y, z - h / 2, 0.25, h, 'c7c8bf', 16)
                m.cylinder(x, y, z - h / 2 + 0.05, 0.315, h + 0.091, '999893', 16)
                m.cylinder(x, y, z + 0.108, 0.323, 0.048, 'bcb9b1', 16)
            continue
        if i in openings:
            continue
        # Keep the sill behind the leading edge of the white ribbon.
        a0, b0 = wall[i], wall[j]
        a1, b1 = mix(a, a0, 0.27), mix(b, b0, 0.27)
        h = z + 0.18
        m.face([(*p, h) for p in (a0, a1, b1, b0)], 'bbb9af')
        for delta, depth, tint in [(0, 0.063, 'aaa69c'), (0.063, 0.91, '8e8a82')]:
            skirt(m, [(*a1, h - delta), (*b1, h - delta)], depth, tint)
        if (i - 1) % len(outer) in openings or i == 24:
            skirt(m, [(*a0, h), (*a1, h)], 0.93)
        if j in openings or j == 1:
            skirt(m, [(*b1, h), (*b0, h)], 0.93)


def student(scene, b, ground):
    from student_gallery import lobby
    from student_lakeside import lakeside

    outer = ccw(b['polygons'][0][0])
    wall, south, east = curtain_wall(outer)
    z = building_datum(b)
    pad = Mesh()
    east_walk(pad, outer, wall, east, z)
    arcade(pad, outer, wall, ground, z, set(south[:-1] + east[:-1]))
    m, l, gallery = lobby(b, z, outer, wall, south, east)
    yield 'student-arcade', '架空层柱脚与东侧回廊', pad, 'roads', {}
    yield 'student-entry', '临湖门厅、侧门与展廊', m, 'buildings', {}
    yield 'student-gallery', '玻璃后的展厅及展柜', gallery, 'buildings', {}
    yield from lakeside(scene, ground, outer, wall, l, z)
    yield 'student-lights', '入口、展柜和塔下圆灯', l, 'buildings', {}
