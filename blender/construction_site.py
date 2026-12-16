"""Graduate residence, during the photographed 2026 topping-out stage.

See eastGraduateTopping and eastGraduateStructure in building-sources.json.
The stepped two-wing footprint and floors remain in east_graduate_residence.
Separate temporary objects from that building. The position of each crane,
jib azimuth, panel lengths, and the extent of compacted ground are estimates.
"""

import math

from geometry import Mesh

# The visible clearing is inset at the live campus roads. Preserve the
# northern service spur to the shell and the planted walk beside the water.
YARD = (
    (531, -237),
    (551, -240),
    (587, -234.7),
    (602, -226.6),
    (611.3, -215.3),
    (618.25, -200.5),
    (635, -189.5),
    (653.1, -178.2),
    (663, -164),
    (662, -160.5),
    (615, -161.8),
    (615, -168.9),
    (607, -169.7),
    (607, -162.2),
    (597, -162.6),
    (594, -166.5),
    (580, -167),
    (562, -167),
    (559, -173),
    (547.5, -203),
    (550, -211),
    (548, -215),
    (540, -215),
    (530, -231),
)
GOLD, PALE, COOL = 'd38c38', 'ecb758', '477e9d'
METAL, CABLE = '78828a', '575c60'


def gravel(x, y):
    # Pale aprons near each exposed frame, compacted ochre subsoil beyond.
    u, v = x - 592.6, y + 184
    angle = math.radians(5)
    a = u * math.cos(angle) + v * math.sin(angle)
    b = v * math.cos(angle) - u * math.sin(angle)
    paved = (
        (-45 < a < 15 and -42 < b < -21)
        or (-4 < a < 58 and -4 < b < 17)
        or (-3 < a < 15 and -24 < b < 0)
    )
    pale = ['bcb5a8', 'c0b8aa', 'b9b3a6', 'bdb6a9']
    earth = ['bda485', 'b9a183', 'b69d80', 'b49b7f', 'b8a284']
    noise = math.sin(x * 0.28) * math.sin(y * 0.32) + 0.65 * math.cos(
        0.69 * x + 0.63 * y
    )
    tones = pale if paved else earth
    return tones[round((len(tones) - 1) * (0.5 + 0.28 * noise))]


def hoarding(ground):
    m = Mesh()
    # Break at the service access and at the two corners near the shell.
    for i in (0, 1, 5, 6, 7, 8, 9, 13, 14, 15, 16, 17, 18, 19, 21, 22, 23):
        p, q = YARD[i], YARD[(i + 1) % len(YARD)]
        count = math.ceil(math.dist(p, q) / 2.36)

        def post(t):
            x, y = (a + (b - a) * t / count for a, b in zip(p, q, strict=True))
            return x, y, ground(x, y)

        for j in range(count):
            a, b = post(j), post(j + 1)
            z = max(a[2], b[2]) + 2.18
            for h0, h1, tint in [
                (-0.18, 0.22, '9e9c96'),
                (0.22, 2.08, 'dedfda'),
                (2.08, 2.18, '678da6'),
            ]:
                pa, pb = (a[0], a[1], z + h0 - 2.18), (b[0], b[1], z + h0 - 2.18)
                if h0 < 0:
                    pa, pb = (*a[:2], a[2] - 0.2), (*b[:2], b[2] - 0.2)
                m.face([pa, pb, (*b[:2], z + h1 - 2.18), (*a[:2], z + h1 - 2.18)], tint)
            m.box(*a[:2], (a[2] + z) / 2, 0.075, 0.075, z - a[2] + 0.09, '7193a1')
    return m


def mast(m, deck):
    for x in (-0.82, 0.82):
        for y in (-0.82, 0.82):
            m.box(x, y, deck / 2, 0.145, 0.145, deck, GOLD)
    count = math.ceil(deck / 2.32)
    for i in range(count):
        z, h = deck * i / count, deck * (i + 1) / count
        for j in range(4):
            theta = j * math.pi * 0.5

            def edge(v, z0):
                return (
                    0.82 * math.cos(theta) - v * math.sin(theta),
                    0.82 * math.sin(theta) + v * math.cos(theta),
                    z0,
                )

            w = 0.82 if (i + j) % 2 else -0.82
            m.line(edge(w, z), edge(-w, h), 0.058, PALE, 4)
            m.line(edge(w, h), edge(-w, h), 0.05, GOLD, 4)
    for z in (21, 39, 57, 75, 93):
        m.box(0, 0, z, 2.68, 2.52, 0.32, COOL)
        for side in (-1, 1):
            m.line((0.81 * side, -0.79, z), (2.46 * side, -4.3, z), 0.093, METAL, 5)
        m.line((0, 0.08, z), (0, -4.3, z), 0.095, METAL, 5)


def jib(m, h, angle, reach):
    # The tapered lattice and rear ballast rotate together on the turntable.
    arm = Mesh()
    arm.cylinder(0, 0, h + 0.24, 1.18, 0.48, METAL, 12)
    arm.box(0, 0, h + 0.63, 3.72, 2.4, 0.3, GOLD)
    arm.box(0.94, -1.28, h + 1.73, 1.67, 1.2, 1.83, 'd2d2c9')
    arm.box(1.04, -1.28, h + 1.88, 1.51, 1.24, 1.22, '364e5a')
    for x in (0.54, 1.5):
        arm.box(x, -1.91, h + 1.88, 0.041, 0.036, 1.21, 'e1d9c3')
    arm.box(0.96, -1.28, h + 2.68, 1.84, 1.39, 0.12, PALE)
    top = h + 4.35
    arm.box(-5.5, 0, top - 0.18, 13.1, 2.12, 0.43, GOLD)
    for i in range(5):
        arm.box(-11.6 + i * 0.51, 0, top - 0.32, 0.49, 1.96, 1.87, '868884')
    arm.box(-6.5, 0, top + 0.47, 3.42, 1.63, 0.9, '697277')
    for side in (-1, 1):
        arm.line((-12, side, top + 0.87), (0, side, top + 0.87), 0.038, PALE, 4)
        for x in range(-12, 1, 2):
            arm.line((x, side, top), (x, side, top + 0.87), 0.036, GOLD, 4)
        for x in (-0.8, 0.8):
            arm.line((x, side * 0.79, h + 0.68), (x, side * 0.79, top), 0.109, GOLD, 5)
            arm.line(
                (x, side * 0.79, top), (0, side * 0.27, top + 6.21), 0.083, GOLD, 5
            )
        for end in (-10, 0.40 * reach, 0.81 * reach):
            arm.line(
                (0, side * 0.27, top + 6.18),
                (end, side * 0.64, top + 0.2),
                0.033,
                CABLE,
                4,
            )

    def high(t):
        return (t, 0, top + 1.84 - 1.14 * t / reach)

    arm.line(high(0), high(reach), 0.115, PALE, 5)
    count = math.ceil(reach / 2.15)
    for side in (-1, 1):
        y = side * 0.68
        arm.line((0, y, top), (reach, y, top), 0.094, GOLD, 5)
        for i in range(count):
            a, b = i * reach / count, (i + 1) * reach / count
            for x in (a, b):
                arm.line((x, y, top), high((a + b) / 2), 0.048, PALE, 4)
            if side > 0:
                arm.line((a, -y, top), (b, y, top), 0.05, GOLD, 4)
    hook = reach * 0.62
    arm.box(hook, 0, top - 0.15, 1.24, 1.44, 0.48, '996435')
    for x in (hook - 0.25, hook + 0.25):
        arm.line((x, 0, top - 0.3), (x, 0, top - 6), 0.024, CABLE, 4)
    arm.box(hook, 0, top - 6.17, 0.69, 0.4, 0.53, GOLD)
    arm.rotate_z(0, 0, angle)
    m.extend(arm)


def site_shelters(ground):
    """The low blue and white temporary rooms behind the north hoarding."""
    result = Mesh()
    for x, y, angle, n, roof in [
        (571.5, -172.4, 0, 4, '638bb1'),
        (582.1, -172.4, 0, 2, 'cbd1ce'),
        (557.2, -188.9, 1.19, 4, '5584ac'),
        (554.32, -196.88, 1.19, 1, 'c9d2ce'),
    ]:
        block = Mesh()
        for i in range(n):
            a = (i - (n - 1) * 0.5) * 3.2
            block.box(a, 0, 1.01, 3.18, 4.7, 3.76, 'd6d5ca')
            block.box(a, 0, 2.97, 3.22, 4.93, 0.22, roof)
            for side in (-1, 1):
                block.box(a, 2.36 * side, 0.32, 3.19, 0.12, 0.39, '787972')
                block.box(a - 1.54, 2.37 * side, 1.54, 0.1, 0.11, 2.9, COOL)
                block.box(a + 0.52, 2.38 * side, 1.72, 1.38, 0.08, 1.05, '415562')
                block.box(a + 0.52, 2.43 * side, 1.72, 0.05, 0.04, 1.05, 'd9dace')
                block.box(a - 0.88, 2.42 * side, 1.22, 0.83, 0.1, 2.18, '697b85')
        block.rotate_z(0, 0, angle)
        z = max(ground(x + a, y + b) for a, b, _ in block.v)
        block.v = [(x + a, y + b, z + h) for a, b, h in block.v]
        result.extend(block)
    return result


def worksite(ground, patches, building):
    if not building.get('constructionStatus') or '在建' not in building['name']:
        return
    yield 'yard', '工地地面', patches.cut(YARD, gravel)
    yield 'fence', '白色围挡', hoarding(ground)
    yield 'shelters', '临时板房', site_shelters(ground)
    frame = building['graduateFrame']
    angle = math.radians(frame['rotationDegrees'])
    c, s = math.cos(angle), math.sin(angle)
    ox, oy = frame['origin']
    # Both masts stand on the north facades, as seen from the lakeside.
    # Keep the jibs on separate levels, over the site, above the screen.
    for key, label, u, v, level, azimuth, reach in [
        ('sw', '西南翼塔吊', -24, -20.95, 114, -52, 47),
        ('ne', '东北翼塔吊', 30, 18.05, 124, -78, 52),
    ]:
        x = ox + c * u - s * v
        y = oy + s * u + c * v
        z = ground(x, y)
        m = Mesh()
        m.box(0, 0, 0, 2.82, 2.82, 1.24, '979381')
        mast(m, level)
        jib(m, level, math.radians(azimuth), reach)
        m.v = [(x + c * a - s * b, y + s * a + c * b, z + h) for a, b, h in m.v]
        yield key, label, m
    # Repeated ties on the blue mesh screens and the temporary blue access
    # frame that stands in front of one of the western wing's concrete bays.
    m = Mesh()
    base = building['elevation']
    pitch = building['height'] / building['levels']
    for l, b, r, t, n in frame['volumes']:
        if n < 30:
            continue
        h = base + pitch * n
        for y in (b - 0.128, t + 0.128):
            for i in range(6):
                m.box(
                    (l + r) * 0.5,
                    y,
                    h - 0.21 - (i * 1.89),
                    r - l,
                    0.056,
                    0.072,
                    '77a7c1',
                )
            for i in range(30):
                m.box(
                    l + (r - l) * (i + 0.5) / 30,
                    y,
                    h - pitch * 1.5,
                    0.06,
                    0.045,
                    pitch * 3,
                    '407b9c',
                )
        for x in (l - 0.096, r + 0.096):
            for i in range(8):
                m.box(
                    x,
                    b + (t - b) * (i + 0.5) / 8,
                    h - pitch * 1.5,
                    0.05,
                    0.065,
                    pitch * 3,
                    COOL,
                )
    for z in range(27):
        h = base + z * pitch
        m.box(-33, -24.59, h + pitch * 0.5, 1.7, 0.6, pitch, '395a7c')
        m.box(-33, -24.21, h + 0.3, 2.28, 0.25, 0.32, '69a7cf')
        for x in (-34.04, -31.96):
            m.box(x, -24.41, h + pitch * 0.5, 0.14, 0.88, pitch, COOL)
        if z in (2, 6, 16, 22):
            m.box(-33, -24.11, h + 1.38, 1.76, 0.19, 1.98, '478acf')
    m.v = [(ox + c * a - s * b, oy + s * a + c * b, h) for a, b, h in m.v]
    yield 'mesh', '蓝色顶网与外架', m
