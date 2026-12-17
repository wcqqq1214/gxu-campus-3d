"""Fifth Teaching Building, the Guangxi Center for Mathematical Research.

The two south photographs in gxuMathCenterIntro establish the stair sign,
wood jambs, ceramic facing, plaster bands and white gallery balustrades.
Use the model's original gallery grid, actual door axis and sill levels.
"""

import math

from court_garden import planter
from court_surfaces import Frame
from geometry import Mesh
from south_gate import inscription

CREAM = 'ebc696'
SHADE = 'cfa779'
LIP = 'f0dec0'
DARK = '5b4232'


def face_frame(f):
    a, b = f['end'], f['start']
    return Frame(
        (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.atan2(b[1] - a[1], b[0] - a[0])
    ), math.dist(a, b)


def roof_edge(m, w, z):
    # Exposed rafters are kept back from the continuous folded edge tile.
    m.box(0, -0.24, z - 0.049, w + 0.178, 0.558, 0.124, LIP)
    m.box(0, -0.502, z + 0.031, w + 0.203, 0.106, 0.122, '944431')
    m.box(0, -0.561, z + 0.08, w + 0.224, 0.064, 0.063, '5d3026')
    m.box(0, -0.51, z + 0.117, w + 0.236, 0.144, 0.042, 'ba6142')
    bays = math.ceil(w / 0.343)
    for k in range(bays):
        m.box(
            -w * 0.5 + (k + 0.5) * w / bays,
            -0.556,
            z + 0.144,
            0.069,
            0.069,
            0.033,
            '9e482f',
        )


def belt(m, w, level, height, v=0):
    m.box(0, v - 0.03, level, w, 0.102, height, CREAM)
    m.box(0, v - 0.077, level - height / 2 + 0.014, w, 0.051, 0.032, SHADE)
    m.box(0, v - 0.074, level + height / 2 - 0.019, w, 0.046, 0.043, 'f0d5ae')


def sash(m, x, bottom, width, h, d, bars=1):
    # Anodised caps on the existing reveal. Keep daylight apertures clear.
    for side in (-1, 1):
        m.box(
            x + side * (width - 0.046) / 2,
            -d,
            bottom + h / 2,
            0.055,
            0.034,
            h,
            '493d35',
        )
        m.box(
            x,
            -d - 0.002,
            bottom + h / 2 + side * (h - 0.054) / 2,
            width,
            0.035,
            0.061,
            '322f29',
        )
    for i in range(1, bars + 1):
        m.box(
            x,
            -d - 0.004,
            bottom + h * i / (bars + 1),
            width - 0.067,
            0.041,
            0.052,
            '483f34',
        )


def entrance(b, m, plants, lamps, width):
    e = b['form']['entrances'][0]
    h = b['elevation'] + e['landingHeight']
    belt(m, width, 3.453, 1.054)
    for side in (-1, 1):
        u = side * (width + 4.69) * 0.25
        m.box(u, -0.046, 0.411, (width - 4.71) / 2, 0.123, 0.916, SHADE)
        m.box(u, -0.098, 0.875, (width - 4.71) / 2, 0.044, 0.057, CREAM)
    for p in next(f for f in b['form']['facades'] if f['edge'] == 7)['rule']['panels']:
        sash(
            m,
            width * (1 - p['from'] - p['to']) / 2,
            b['elevation'] + p['bottom'],
            (p['to'] - p['from']) * width,
            p['top'] - p['bottom'],
            0.25,
        )
    m.box(0, -0.135, 3.995, width * 0.476, 0.303, 0.051, '8b6d53')
    # Tapered drip course below the photographed cream entrance hood.
    m.box(0, -1.257, 3.333, 5.773, 0.077, 0.136, 'f2dfc4')
    m.box(0, -1.278, 3.251, 5.69, 0.061, 0.036, 'b5a58a')
    m.box(0, -0.789, 3.126, 5.419, 0.895, 0.033, 'e5c69e')
    m.cylinder(0, -0.836, 3.092, 0.26, 0.043, '82786a', 18)
    lamps.cylinder(0, -0.836, 3.062, 0.217, 0.034, 'fff3d1', 18)
    # Oak surrounds with a recessed pair of glazed leaves.
    m.box(0, -0.43, h + 2.642, 4.771, 0.081, 0.261, '885030')
    m.box(0, -0.244, h + 2.45, 4.094, 0.182, 0.326, '864624')
    m.box(0, -0.36, h + 2.292, 4.056, 0.067, 0.071, '673519')
    for side in (-1, 1):
        m.box(2.2 * side, -0.428, h + 1.247, 0.376, 0.106, 2.52, '834324')
        m.box(2.367 * side, -0.482, h + 1.367, 0.073, 0.053, 2.744, 'a76539')
        m.box(1.638 * side, -0.238, h + 1.139, 0.813, 0.186, 2.28, '91512e')
        for u in (1.225, 2.039):
            m.box(side * u, -0.351, h + 1.141, 0.099, 0.083, 2.293, '70391d')
        for z, height in ((0.349, 0.478), (1.446, 1.457)):
            m.box(side * 1.637, -0.339, h + z, 0.593, 0.025, height, '743b1c')
            m.box(side * 1.637, -0.359, h + z, 0.526, 0.032, height - 0.069, '9b5a32')
        u = 0.609 * side
        for t in (0.062, 1.158):
            m.box(t * side, -0.248, h + 1.147, 0.107, 0.127, 2.276, '814521')
        for z, t in ((0.137, 0.274), (1.954, 0.063), (2.23, 0.12)):
            m.box(u, -0.244, h + z, 1.131, 0.133, t, '904721')
        for z in (0.922, 1.576):
            m.line(
                (0.13 * side, -0.291, z + h),
                (0.13 * side, -0.401, z + h),
                0.022,
                'c09457',
                7,
            )
        m.line(
            (0.13 * side, -0.401, h + 0.915),
            (0.13 * side, -0.401, h + 1.582),
            0.023,
            'dda557',
            8,
        )
        # Flank plinths and the two clipped standards at the jambs.
        x = 2.768 * side
        m.box(x, -0.674, h + 0.237, 0.603, 1.266, 0.596, 'ad9a81')
        m.box(x, -0.669, h + 0.548, 0.698, 1.389, 0.099, 'eeddbd')
        m.box(x, -0.669, h + 0.484, 0.645, 1.331, 0.036, '897967')
        planter(m, plants, x, -0.579, h + 0.597, 0.679)
    for i, (x, z, w, t, tint) in enumerate(
        [
            (2.956, 1.992, 1.049, 0.676, 'b08a51'),
            (-3.414, 2.227, 0.679, 0.451, 'c7ac73'),
            (-2.671, 2.227, 0.639, 0.451, '949ba1'),
            (-2.675, 1.721, 0.635, 0.398, 'b27a52'),
        ]
    ):
        m.box(x, -0.037, z, w + 0.028, 0.099, t + 0.035, '896d4d')
        m.box(x, -0.091, z, w, 0.029, t, tint)
        for u in (-0.433, 0.433):
            for v in (-0.396, 0.396):
                m.box(x + w * u, -0.111, z + t * v, 0.023, 0.019, 0.023, 'f1d399')
        if not i:
            m.extend(
                inscription(
                    '广西数学研究中心',
                    x,
                    -0.114,
                    z,
                    0.92,
                    0.123,
                    '51351f',
                    False,
                    flat=True,
                    curve_resolution=2,
                )
            )
    for y, level in ((-0.893, h), (-1.211, h - 0.15)):
        m.box(0, y, level - 0.013, 6.23, 0.041, 0.054, 'caac83')
        for step in (0.041, 0.091):
            m.box(0, y + step, level + 0.005, 6.197, 0.018, 0.011, '887968')
    m.box(0, -0.419, h + 0.024, 4.033, 0.117, 0.046, 'ad8860')


def tower(f, m, w):
    height = 10.706
    m.box(0, -0.048, height / 2 - 0.079, w + 0.012, 0.119, height + 0.087, CREAM)
    m.box(0, -0.182, height - 0.42, w + 0.025, 0.19, 0.838, CREAM)
    m.box(0, -0.124, height, w + 0.217, 0.354, 0.096, 'c3b096')
    m.box(-0.171, -0.119, 0.412, w - 0.353, 0.076, 0.921, SHADE)
    # Leave the existing square stair lights exposed above the render.
    for p in f['rule']['panels']:
        sash(
            m,
            w * (1 - p['from'] - p['to']) / 2,
            0.02 + p['bottom'],
            (p['to'] - p['from']) * w,
            p['top'] - p['bottom'],
            0.209,
            0,
        )
    # Name in high relief on ochre render. The small roundel uses simple
    # concentric relief because the source image does not resolve its design.
    for k, c in enumerate('广西数学研究中心'):
        letter = inscription(
            c,
            -0.529,
            -0.163,
            7.946 - k * 0.864,
            0.677,
            0.714,
            '812c1f',
            False,
            curve_resolution=3,
        )
        m.extend(letter)
    caption = inscription(
        'GUANGXI CENTER FOR MATHEMATICAL RESEARCH',
        0,
        -0.144,
        0,
        6.684,
        0.205,
        '51342b',
        False,
        flat=True,
        curve_resolution=2,
    )
    # Rotate the English baseline into the same downward reading order.
    caption.v = [(z - 1.248, y, 4.903 - x) for x, y, z in caption.v]
    m.extend(caption)
    for y, r, t, c in (
        (-0.132, 0.523, 0.074, '926f56'),
        (-0.177, 0.509, 0.067, 'eaddc6'),
        (-0.22, 0.431, 0.027, 'd4be9c'),
        (-0.236, 0.387, 0.013, 'f7ebd4'),
    ):
        m.line((-0.608, y + t * 0.5, 9.126), (-0.608, y - t * 0.5, 9.126), r, c, 32)
        center = (-0.608, y - t * 0.5, 9.126)
        ring = [
            (
                center[0] + r * math.cos(i * math.pi / 16),
                center[1],
                center[2] + r * math.sin(i * math.pi / 16),
            )
            for i in range(32)
        ]
        for a, b in zip(ring, ring[1:] + ring[:1]):
            m.face([center, a, b], c)
    m.line((1.948, -0.211, 0.091), (1.948, -0.211, 10.288), 0.068, 'bd875b', 9)
    m.line((1.948, -0.211, 10.287), (1.948, -0.073, 10.409), 0.076, 'b88157', 9)
    for k in range(7):
        m.cylinder(1.948, -0.211, 0.749 + k * 1.478, 0.085, 0.068, '91603b', 9)
        m.box(1.948, -0.154, 0.749 + k * 1.478, 0.191, 0.109, 0.059, 'b57946')


def gallery(m, lamps, w, f):
    corridor = f['rule']['openCorridor']
    pitch = (w - 2 * corridor['endInset']) / corridor['piers']['bays']
    for i in range(corridor['piers']['bays']):
        u = (i + 0.5) * pitch - w / 2 + corridor['endInset']
        for k in range(3):
            z = 3.14 + 3.3 * k
            m.box(u, 0.031, z - 0.145, pitch - 0.413, 0.146, 0.47, CREAM)
            m.box(u, -0.031, z - 0.369, pitch - 0.421, 0.076, 0.046, SHADE)
            m.box(u, 0.94, z - 0.042, 0.168, 1.731, 0.099, LIP)
            if i % 2 == k % 2:
                m.cylinder(u, 0.838, z - 0.124, 0.212, 0.071, '9c8c75', 12)
                lamps.cylinder(u, 0.838, z - 0.174, 0.181, 0.036, 'f4deb2', 12)
        for u2 in (u - pitch / 2, u + pitch / 2) if i == 0 else (u + pitch / 2,):
            m.box(u2, 0.231, 0.205, 0.481, 0.557, 0.404, 'ab785b')
            m.box(u2, 0.231, 0.435, 0.487, 0.569, 0.057, 'dfb589')


def fifth(scene, b, ground):
    main, greens, lights = Mesh(), Mesh(), Mesh()
    for f in b['form']['facades']:
        frame, w = face_frame(f)
        m, plants, lamps = Mesh(), Mesh(), Mesh()
        edge = f['edge']
        if f['part'] == 'west-stair' and edge == 15:
            tower(f, m, w)
        elif f['part'] == 'west-gallery' and edge == 15:
            roof_edge(m, w, 9.92)
            gallery(m, lamps, w, f)
        elif f['part'] == 'east-two':
            if edge in (1, 3, 7, 11, 13):
                roof_edge(m, w, 6.632)
            if edge == 7:
                entrance(b, m, plants, lamps, w)
            elif edge in (5, 9):
                depth = f['attachedGallery']['depth']
                belt(m, w, 3.115, 0.557, -depth)
                m.box(0, -depth - 0.172, 6.417, w, 0.416, 0.147, CREAM)
            elif edge in (1, 3, 11, 13):
                belt(m, w, 3.48, 1.055)
                m.box(0, -0.035, 0.337, w, 0.111, 0.922, 'bd906b')
                m.box(0, -0.094, 0.798, w, 0.072, 0.072, CREAM)
        if m.v:
            main.extend(frame.place(m))
        if plants.v:
            greens.extend(frame.place(plants))
        if lamps.v:
            lights.extend(frame.place(lamps))
    yield 'five-entry', '红砖楼 · 书法竖匾、木门与外廊', main, 'buildings', {}
    yield 'five-standards', '木门盆景', greens, 'vegetation', {}
    yield 'five-lights', '外廊吸顶灯', lights, 'buildings', {}
