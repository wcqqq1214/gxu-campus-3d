"""Life Sciences. Gallery 5 looks from the SE, the 40° street view from the SW."""

import math

from college_facades import attach, wall_frame
from geometry import Mesh
from sixth_planting import _crown
from south_gate import inscription


def panel(m, x, d, h, w, height, finish):
    left, right = x - w / 2, x + w / 2
    low, high = h - height / 2, h + height / 2
    m.face(
        [(left, -d, low), (right, -d, low), (right, -d, high), (left, -d, high)], finish
    )


def ribbon(m, C, detail, x, h, w, height=2.05, *, hood=0.52):
    """Shared dark sash, high ventilators and projecting white eyebrow."""
    if detail:
        m.box(x, -0.07, h, w, 0.16, height, C['glass'])
    else:
        panel(m, x, 0.12, h, w, height, C['glass'])
    if hood:
        m.box(x, -hood / 2, h + height / 2 + 0.075, w + 0.24, hood, 0.15, C['white'])
    if not detail:
        return
    count = max(2, round(w / 1.13))
    pitch = w / count
    for i in range(count):
        u = x - w / 2 + (i + 0.5) * pitch
        shade = (i + round(h / 3.3) + round(x)) % 9
        if shade in (1, 2, 6):
            panel(
                m,
                u,
                0.17,
                h,
                pitch,
                height,
                C['residenceGlass' if shade == 6 else 'shadeGlass'],
            )
    for i in range(count + 1):
        panel(
            m,
            x - w / 2 + i * pitch,
            0.20,
            h,
            0.108 if i % 3 == 0 else 0.072,
            height,
            C['dark'],
        )
    panel(m, x, 0.22, h + height * 0.21, w, 0.065, C['dark'])
    m.box(x, -0.14, h - height / 2 - 0.045, w + 0.1, 0.32, 0.09, C['paleRoof'])


def doors(m, C, detail, x, sill, depth):
    # Paired leaves with a glazed fanlight, kick plates and pull handles.
    m.box(x, -depth / 2, sill + 1.43, 2.66, depth + 0.16, 2.86, C['dark'])
    for side in (-1, 1):
        u = x + side * 0.62
        panel(m, u, depth + 0.1, sill + 1.18, 1.14, 1.99, C['shadeGlass'])
        panel(m, u, depth + 0.1, sill + 2.51, 1.14, 0.51, C['residenceGlass'])
        if detail:
            m.box(u, -depth - 0.11, sill + 0.12, 1.18, 0.07, 0.17, C['metal'])
            m.box(
                x + side * 0.15,
                -depth - 0.15,
                sill + 1.15,
                0.055,
                0.12,
                0.76,
                C['metal'],
            )


def stairs(m, finish, x, front, width, tread, count, grade, landing, bottom):
    rise = (landing - grade) / count
    for i in range(count):
        top = grade + (i + 1) * rise
        m.box(
            x,
            front + (i + 0.5) * tread,
            (bottom + top) / 2,
            width,
            tread,
            top - bottom,
            finish,
        )
    return rise


# The rise of each planted cheek is independent of the paving crossfall.
def cheek_top(y):
    return -0.045 + (y + 11.22) * 1.525 / 3.2


WEST_RAMP = (
    (-31, -7.8, -0.17),
    (-17.6, -7.8, 1.36),
    (-17.6, -4.7, 1.36),
    (-31, -4.7, -0.05),
    (-31, -6, -0.055),
)


def porch(m, C, detail):
    # Full-width stair run between two cheeks. The west ramp rises
    # parallel to the main wall and joins the same landing.
    # Published terrain drops to -0.325 at the outer west cheek.
    bottom = -0.40
    m.box(0, -4.0, 0.48, 35.2, 8.04, 1.76, C['stone'])
    stairs(m, C['stoneCool'], 0, -11.22, 32, 0.32, 10, -0.29, 1.36, bottom)
    for sign in (-1, 1):
        start = len(m.v)
        m.box(sign * 16.8, -9.62, 0.54, 1.6, 3.2, 1.88, C['gateJoint'])
        m.v[start:] = [(x, y, cheek_top(y) if z > 0 else z) for x, y, z in m.v[start:]]
    # Follow the crossfall at the toe, then level out at the landing.
    ramp = WEST_RAMP
    for i in (0, 1, 2):
        m.face([ramp[4], ramp[i], ramp[i + 1]], C['stoneCool'])
    for i in (-1, 0, 2, 3):
        p, q = ramp[i], ramp[i + 1]
        m.face([(*p[:2], bottom), (*q[:2], bottom), q, p], C['gateJoint'])
    for x in (-15, -9, -3, 3, 9, 15):
        m.cylinder(x, -6.84, 4.02, 0.56, 5.36, C['gateJoint'], n=16)
        if detail:
            for h in (1.5, 6.53):
                m.cylinder(x, -6.84, h, 0.645, 0.25, C['stoneCool'], n=16)
        m.box(x, -4.08, 7.4, 0.92, 8.12, 0.96, C['dark'])
    m.box(0, -3.96, 6.86, 37, 7.94, 0.48, C['huicuiFrame'])
    m.box(0, -4.15, 8.04, 39.6, 8.34, 0.42, C['metal'])
    low = [(-19.8, -8.32, 8.25), (19.8, -8.32, 8.25), (19.8, 0, 8.25), (-19.8, 0, 8.25)]
    high = [
        (-21.3, -9.44, 10.48),
        (21.3, -9.44, 10.48),
        (21.3, 0, 10.48),
        (-21.3, 0, 10.48),
    ]
    for i in (-1, 0, 1):
        m.face([low[i], low[i + 1], high[i + 1], high[i]], C['huicuiFrame'])
    m.box(0, -4.77, 10.57, 42.86, 9.56, 0.18, C['dark'])
    m.box(0, -0.17, 4.02, 24.2, 0.36, 5.4, C['shadeGlass'])
    for x in (-10, -6, -2, 2, 6, 10):
        panel(m, x, 0.38, 5.61, 3.88, 1.85, C['glass'])
        if abs(x) < 8:
            doors(m, C, detail, x, 1.36, 0.46)
        else:
            panel(m, x, 0.39, 2.89, 3.84, 2.93, C['glass'])
    for x in range(-12, 13, 4):
        m.box(x, -0.43, 4.0, 0.14, 0.25, 5.35, C['metal'])
    m.box(0, -0.56, 4.86, 16.96, 0.58, 0.54, C['stoneCool'])
    for x in (-8.2, 8.2):
        m.box(x, -0.56, 2.97, 0.56, 0.58, 3.26, C['stoneCool'])
    for x in (-13.45, 13.45):
        m.box(x, -1.05, 3.97, 2.5, 2.15, 5.34, C['white'])
    m.box(25.7, -0.08, 3.53, 3.6, 0.2, 0.96, C['wood'])
    if detail:
        for x in range(-18, 19):
            panel(m, x, 7.95, 6.86, 0.022, 0.46, C['dark'])
            m.box(x, -3.96, 6.611, 0.018, 7.88, 0.022, C['metal'])
        for y in range(1, 8):
            m.box(0, -y, 6.607, 36.96, 0.018, 0.027, C['metal'])
        for x in (-10, -6, -2, 2, 6, 10):
            panel(m, x, 0.405, 5.62, 0.07, 1.78, C['dark'])
        for h in (0.82, 4.12, 7.42, 10.72, 14.02, 17.32):
            panel(m, 27.15, 0.035, h, 10.2, 0.034, C['gateJoint'])
        for x in range(-15, 16, 6):
            m.box(x, -3.75, 6.59, 1.24, 0.68, 0.085, C['white'])
        for x in (24.1, 27.3):
            for h in (3.24, 3.82):
                m.box(x, -0.19, h, 0.085, 0.05, 0.085, C['stone'])


def south(m, C, detail, top):
    porch(m, C, detail)
    # Five lab ribbons but six separate lights at the glazed SW stair.
    for floor in range(5):
        h = 2.04 + floor * 3.96
        if floor >= 3:
            ribbon(m, C, detail, 0.65, h, 55.6)
        elif floor == 2:
            ribbon(m, C, detail, -24.5, h, 5.36)
        else:
            ribbon(m, C, detail, -21.36, h, 11.64)
    for floor in range(6):
        ribbon(m, C, detail, -30.4, 1.78 + floor * 3.3, 3.46, 2.55, hood=0)
    m.box(25, 3.3, top + 3.28, 5.25, 5, 6.56, C['white'])
    m.box(25, 3.3, top + 6.9, 6.03, 5.78, 0.68, C['paleRoof'])
    for x, y, angle in (
        (25, 0.8, 0),
        (27.625, 3.3, math.pi / 2),
        (25, 5.8, math.pi),
        (22.375, 3.3, -math.pi / 2),
    ):
        light = Mesh()
        ribbon(light, C, detail, 0, 3.5, 3.16, 3.84, hood=0)
        attach(m, light, (x, y, angle, 0), top)


def curve(m, C, detail, edge, length):
    # The last, straight tangent carries the three-storey glazed link.
    if edge == 10:
        for h in (1.85, 5.06, 8.22):
            ribbon(m, C, detail, 0, h, length - 0.26, 2.55, hood=0)
        return
    for h, height in ((3.03, 3.57), (7.22, 2.38)):
        m.box(0, -0.07, h, length + 0.08, 0.16, height, C['dark'])
        if detail:
            for u in (-0.25, 0, 0.25):
                panel(m, u * length, 0.18, h, 0.058, height, C['huicuiFrame'])
    if edge in (3, 5, 7, 9):
        m.box(0, -0.12, 3.04, 1.39, 0.47, 3.64, C['white'])
    m.box(0, -0.16, 1.13, length + 0.14, 0.48, 0.18, C['stone'])
    for h in (10.81, 11.35):
        m.box(0, 0, h, length + 0.03, 0.1, 0.075, C['metal'])
    for u in (-0.4, 0, 0.4) if detail else (0,):
        m.box(u * length, 0, 11, 0.064, 0.08, 0.68, C['dark'])
    if detail:
        for h in (10.99, 11.17):
            m.box(0, 0, h, length + 0.02, 0.055, 0.045, C['metal'])


def condenser(m, C, x, h):
    m.box(x, -0.43, h, 1.21, 0.59, 0.65, C['stoneCool'])
    m.box(x, -0.43, h - 0.37, 1.44, 0.9, 0.1, C['metal'])
    for i in range(4):
        panel(m, x - 0.15, 0.745, h + 0.115 * (i - 1.5), 0.74, 0.049, C['dark'])


def east_entry(m, C, detail):
    """Street station 174538. Open galleries over the glazed entrance and raised plinth."""
    m.box(-2.7, -1.98, 0.79, 21.5, 4.04, 1.74, C['stoneCool'])
    m.box(-0.45, -0.11, 2.98, 15.8, 0.25, 2.64, C['shadeGlass'])
    for x in (-5.95, -2.28, 1.39, 5.06):
        doors(m, C, detail, x, 1.66, 0.33)
    # Road top across the first tread is +0.53 to +0.55 above the building datum.
    rise = stairs(m, C['stoneCool'], -0.4, -7, 8.6, 0.3, 10, 0.54, 1.66, -0.08)
    for x in (-4.64, 3.84):
        for h in (0.63, 0.97):
            m.line((x, -6.85, h + 0.54 + rise), (x, -4.15, h + 1.66), 0.049, C['metal'])
        for i in (0, 3, 6, 9):
            m.box(
                x, -6.85 + i * 0.3, 1.01 + (i + 1) * rise, 0.07, 0.07, 1.05, C['metal']
            )
    # Two flights fold back alongside the curved wing.
    for a, b, y, h, k in (
        (-13.4, -6.25, -6.4, 0.555, 1.175),
        (-6.25, -11.85, -4.8, 1.175, 1.66),
    ):
        for dy in (-0.8, 0.8):
            if dy > 0 and b > a:
                continue
            m.line((a, y + dy, h + 0.91), (b, y + dy, k + 0.91), 0.05, C['metal'])
            for i in range(9):
                t = i / 8
                m.box(
                    a + (b - a) * t,
                    y + dy,
                    h + (k - h) * t + 0.44,
                    0.06,
                    0.06,
                    0.94,
                    C['metal'],
                )
        corners = [(a, y - 0.8, h), (b, y - 0.8, k), (b, y + 0.8, k), (a, y + 0.8, h)]
        m.face(corners if b > a else corners[::-1], C['stone'])
        p, q = sorted(corners[:2])
        m.face([(*p[:2], -0.08), (*q[:2], -0.08), q, p], C['gateJoint'])
        if b > a:
            p, q = corners[3], corners[0]
            m.face([(*p[:2], -0.08), (*q[:2], -0.08), q, p], C['gateJoint'])
    m.box(-5.475, -5.6, 0.55, 1.55, 3.2, 1.25, C['stone'])
    m.box(-12.625, -4.8, 0.79, 1.55, 1.6, 1.74, C['stone'])
    m.box(5.95, -4.03, 0.83, 3.96, 0.14, 1.63, C['dark'])
    m.box(5.95, -4.25, 1.69, 4.38, 0.67, 0.22, C['stone'])
    for x in (-8.14, -4.16, -0.18, 3.8, 7.78):
        m.box(x, -1.98, 12.03, 0.39, 0.36, 15.39, C['white'])
    for i in range(6):
        h = 4.65 + i * 3.02
        m.box(-0.18, -1.17, h - 0.19, 16.35, 2.36, 0.38, C['white'])
        if i == 5:
            break
        doors(m, C, detail, -6.14, h, 0.22)
        for x in (-2.16, 1.82, 5.8):
            ribbon(m, C, detail, x, h + 1.4, 2.51, 1.78, hood=0)
        for lift in (0.32, 0.61, 0.93):
            m.box(-0.18, -2.26, h + lift, 16.32, 0.075, 0.069, C['metal'])
        for j in range(-6, 7):
            m.box(j * 1.3 - 0.18, -2.26, h + 0.45, 0.054, 0.075, 0.98, C['metal'])
    for i in range(5):
        ribbon(m, C, detail, -10.67, 6.04 + 3.02 * i, 3.42, 1.86, hood=0)
    # Projecting return beside the stair, including its vertical laboratory name.
    m.box(11.24, -3.14, 10.24, 6.58, 6.32, 20.55, C['white'])
    wing = Mesh()
    for i in range(6):
        ribbon(wing, C, detail, -0.57, 3.03 + 3.0 * i, 4.55, 1.8)
    if detail:
        for i, char in enumerate('亚热带农业生物资源保护与利用国家重点实验室'):
            wing.extend(
                inscription(
                    char,
                    2.49,
                    -0.1,
                    19.22 - i * 0.73,
                    0.64,
                    0.67,
                    C['gateRed'],
                    False,
                    flat=True,
                    curve_resolution=2,
                )
            )
    attach(m, wing, (7.95, -3.15, -math.pi / 2, 6.3), 0)
    end = Mesh()
    for i in range(6):
        ribbon(end, C, detail, 0, 3.03 + 3 * i, 1.63, 1.82, hood=0)
    end.box(0, -0.08, 0.6, 6.58, 0.18, 1.28, C['stoneCool'])
    attach(m, end, (11.24, -6.3, 0, 6.58), 0)


def side(m, C, detail, edge, length):
    # The SW view resolves the returning stair glass, deep sun ledges,
    # condenser shelves and the narrow slit windows on the next return.
    for floor in range(6):
        h = 2.62 + 3.02 * floor
        if edge == 12:
            ribbon(
                m, C, detail, length / 2 - 1.99, 1.78 + floor * 3.3, 3.54, 2.55, hood=0
            )
            ribbon(m, C, detail, -2.1, h, length - 6.32, 1.98, hood=1.08)
            if detail and floor in (1, 2, 4):
                for x in (-10.8, 6.2):
                    condenser(m, C, x, h - 1.02)
        elif edge == 13:
            ribbon(m, C, detail, 0, h, 1.84, 0.66, hood=0)
        elif edge == 15:
            # The north lane shows uninterrupted strip glazing past the service bay.
            ribbon(m, C, detail, 3.6, h, 76.4, 2.06, hood=0.98)
            ribbon(m, C, detail, -39.2, h, 1.82, 0.79, hood=0)
            m.box(-40, -1.43, h + 1.12, 9.92, 0.41, 0.32, C['white'])
            for x in (-44.6, -35.28):
                m.box(x, -0.69, h + 1.12, 0.42, 1.42, 0.3, C['white'])
            if detail and floor in (1, 2, 4):
                condenser(m, C, -39.2, h - 0.85)
        elif edge == 16:
            ribbon(m, C, detail, -2.4, h, 1.92, 1.85, hood=0)
            ribbon(m, C, detail, 3.2, h, 1.48, 0.65, hood=0)
            if detail:
                for j in range(3):
                    panel(m, -2.4, 0.1, h - 1.12 - j * 0.11, 1.91, 0.04, C['metal'])
        else:
            for sign in (-1, 1):
                ribbon(
                    m, C, detail, sign * length * 0.224, h, length * 0.41, 2.0, hood=0.8
                )
    if edge == 15:
        for x in (-44.6, -35.28):
            m.box(x, -1.43, 9.9, 0.46, 0.48, 19.8, C['white'])
        if detail:
            for x in (37.5, 39.1):
                condenser(m, C, x, 0.79)
    if edge == 16:
        doors(m, C, detail, -6.54, 1.36, 0.25)
        m.box(-6.54, -0.82, 4.32, 3.58, 1.72, 0.17, C['white'])
        m.box(-6.54, -0.75, 0.65, 3.44, 1.54, 1.42, C['stoneCool'])
        rise = stairs(m, C['stone'], -6.54, -3.92, 3.44, 0.3, 8, 0.56, 1.36, -0.08)
        for x in (-8.16, -4.92):
            m.line((x, -3.77, 1.46 + rise), (x, -1.67, 2.26), 0.052, C['metal'])
            for i in (0, 3, 7):
                m.box(
                    x,
                    -3.77 + i * 0.3,
                    0.98 + (i + 1) * rise,
                    0.071,
                    0.071,
                    1.02,
                    C['metal'],
                )
    if detail and edge == 14:
        for h in (4.07, 10.67, 13.97):
            condenser(m, C, 0, h)


def court(m, C, detail, edge, length):
    """Estimated walkways and window furniture keyed to the retained court lights."""
    count = int(length / 4)
    pitch = length / count
    gallery = edge in (0, 2)
    for i in range(count):
        x = (i + 0.5) * pitch - length / 2
        for floor in range(6):
            if gallery and i in ((3, 4) if floor == 0 else (1, 6)):
                doors(m, C, detail, x, 3.3 * floor if floor else 0.1, 0.44)
            elif detail:
                h = (floor + 0.56) * 3.3
                panel(m, x, 0.347, h + 0.4, 2.12, 0.073, C['dark'])
                m.box(x, -0.19, h - 1.0, 2.56, 0.5, 0.13, C['stoneCool'])
                if not gallery:
                    m.box(x, -0.34, h + 1.08, 2.82, 0.8, 0.17, C['white'])
        if detail and not gallery and i in (1, 3):
            for h in (4.01, 10.61, 17.21):
                condenser(m, C, x + pitch / 2, h)
    if gallery:
        for i in range(0, count + 1, 2):
            x = (i - count / 2) * (length - 1.9) / count
            m.box(x, -1.67, 9.88, 0.41, 0.47, 19.72, C['white'])
        for floor in range(1, 7):
            h = 3.3 * floor
            m.box(0, -1.03, h - 0.14, length + 0.02, 2.08, 0.28, C['white'])
            if floor == 6:
                continue
            m.box(0, -1.97, h + 0.32, length, 0.15, 0.68, C['stoneCool'])
            m.box(0, -1.97, h + 1.07, length, 0.092, 0.086, C['dark'])
            for j in range(-8, 9, 1 if detail else 4):
                m.box(
                    j * (length - 0.85) / 16,
                    -1.97,
                    h + 0.86,
                    0.064,
                    0.076,
                    0.47,
                    C['metal'],
                )
    else:
        for x in (-length / 2 + 0.65, length / 2 - 0.65):
            m.box(x, -0.18, 9.87, 0.21, 0.4, 19.76, C['paleRoof'])
        for floor in range(1, 6):
            m.box(0, -0.16, 3.3 * floor, length - 0.1, 0.4, 0.16, C['stoneCool'])


def garden(m, C, detail):
    """Court centred between the two long walls. Local +Y points to the north wing."""

    # The published lawn ranges from about -0.05 to +0.01. Continue both
    # 0.10 m thresholds through the cloisters and around the planted areas.
    def paving(left, right, near, far, material):
        m.box(
            (left + right) / 2,
            (near + far) / 2,
            0,
            right - left,
            far - near,
            0.2,
            C[material],
        )

    for sign in (-1, 1):
        paving(-16.1, 16.1, sign * 10.47 - 1.1, sign * 10.47 + 1.1, 'stoneCool')
        paving(-16.1, 16.1, sign * 9.26 - 0.11, sign * 9.26 + 0.11, 'gateJoint')
    paving(-16.1, 16.1, -9.15, -7.35, 'stone')
    paving(-16.1, 16.1, -1.35, 0.35, 'stone')
    paving(-16.1, 16.1, 7.55, 9.15, 'stone')
    for left, right in ((-16.1, -13.75), (-1.7, 1.7), (13.75, 16.1)):
        paving(left, right, -7.35, -1.35, 'stoneCool')
    # The north half of Esri 19/227954/419850–51 resolves two rows
    # of pale square outlines. The rims, low planting and paths are estimates.
    paving(-16.1, -1.7, 0.35, 7.55, 'gateJoint')
    paving(-1.7, 1.7, 0.35, 7.55, 'stoneCool')
    paving(1.7, 16.1, 0.35, 7.55, 'gateJoint')
    if detail:
        for sign in (-1, 1):
            for i in range(-7, 8):
                m.box(i * 2.01, sign * 8.24, 0.097, 0.035, 1.76, 0.032, C['gateJoint'])
        for y in (-6, -4.5, -3, -1.5, 0.55, 2.25, 3.95, 5.65, 7.35):
            m.box(0, y, 0.097, 3.38, 0.032, 0.032, C['gateJoint'])
    for i, x in enumerate((-7.52, -3.56, 3.56, 7.52)):
        for row, y in enumerate((1.87, 6.03)):
            m.box(x, y, 0.205, 3.12, 3.04, 0.29, C['stoneCool'])
            m.box(x, y, 0.37, 3.22, 3.14, 0.09, C['white'])
            m.box(x, y, 0.411, 2.82, 2.74, 0.07, C['leaf'])
            if detail:
                for j in range(7):
                    angle = j * 2.4 + i + row
                    radius = 0.38 * math.sqrt(j)
                    _crown(
                        m,
                        x + radius * math.cos(angle),
                        y + radius * math.sin(angle),
                        0.5,
                        0.58 - j * 0.025,
                        0.21 + 0.08 * ((i + j + row) % 3),
                        C['leaf2' if j % 3 else 'leaf'],
                    )

    # Keep the original lawn visible under the darker southern band.
    for sign in (-1, 1):
        for y in (-7.29, -1.41):
            m.box(sign * 7.725, y, 0.05, 12.05, 0.12, 0.3, C['stoneCool'])
        for x in (1.76, 13.69):
            m.box(sign * x, -4.35, 0.05, 0.12, 5.76, 0.3, C['stoneCool'])
        for i, (u, v) in enumerate(
            (
                (3.1, 0.8),
                (4.22, 0.05),
                (3.48, -1.04),
                (6.62, -0.85),
                (7.64, -1.14),
                (8.3, -0.12),
                (10.85, 1.05),
                (11.86, 0.48),
                (12.41, -0.87),
                (10.93, -0.78),
            )
        ):
            x = sign * u
            y = -4.35 + sign * v
            _crown(
                m,
                x,
                y,
                0.13,
                0.94 + 0.08 * (i % 3),
                0.62 + 0.08 * (i % 4),
                C['leaf' if i % 3 else 'leaf2'],
            )
            if detail:
                _crown(m, x + 0.28, y + 0.97, 0.09, 0.68, 0.46, C['leaf2'])
                _crown(m, x - 0.23, y - 1.01, 0.09, 0.64, 0.38, C['leaf'])


def elevations(b, z, C, detail):
    exterior, inner = b['polygons'][0]
    result = Mesh()
    for edge in range(len(exterior) - 1):
        frame = wall_frame(exterior, edge)
        m = Mesh()
        if edge == 11:
            south(m, C, detail, b['form']['height'])
        elif edge == 2:
            east_entry(m, C, detail)
        elif edge in (0, 1):
            continue
        elif 3 <= edge <= 10:
            curve(m, C, detail, edge, frame[3])
        else:
            side(m, C, detail, edge, frame[3])
        base = 0.42 if edge in (10, 11) else 1.12
        width = frame[3] - 4.02 if edge == 12 else frame[3]
        center = (width - frame[3]) / 2
        m.box(center, -0.065, base / 2 - 0.04, width, 0.17, base + 0.08, C['stoneCool'])
        if detail and base > 1:
            for h in (0.24, 0.51, 0.78):
                panel(m, center, 0.168, h, width, 0.028, C['gateJoint'])
        attach(result, m, frame, z)
    teaching = next(p for p in b['form']['parts'] if p['id'] == 'teaching')
    frame = wall_frame(teaching['polygons'][0][0], 2)
    m = Mesh()
    for h in (12.62, 16.58):
        ribbon(m, C, detail, 0, h, frame[3] - 2.54, 2.27, hood=1.04)
    attach(result, m, frame, z)
    for edge in range(len(inner) - 1):
        x, y, angle, length = wall_frame(inner, edge)
        m = Mesh()
        court(m, C, detail, edge, length)
        attach(result, m, (x, y, angle + math.pi, length), z)
    m = Mesh()
    garden(m, C, detail)
    x, y = ((a + b) / 2 for a, b in zip(inner[0], inner[2]))
    attach(result, m, (x, y, wall_frame(inner, 2)[2], 0), z)
    return result
