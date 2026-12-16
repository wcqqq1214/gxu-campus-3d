"""Details within the open gallery of the comprehensive laboratory.

Bilibili BV18T411X7PP, 00:08 and 01:33–01:36, shows the four dark
screens and their surrounds, plinth, plates and bin. The regular joints
on the ceiling and the return wall are visible in the 2022 GXU visit
photo. Hardware layout and lighting are inferred. Do not bake in an
announcement or speculate about the contents of the small wall signs.
"""

from geometry import Mesh
from laboratory import DECK, OPENING, PILLARS, PLATFORM, gallery_lines

SIDES = (-1, 1)
ALLOY = 'a5a8a2'
STEEL = '787e7c'
GREY = '505858'
TRIM = 'd5d1c2'


def doors(m, glow, side):
    """Use the six actual glazed divisions, including the two outer fixed leaves."""
    u = side * OPENING

    def face(d, v, z, width, height, depth, tint):
        m.box(u - side * d, v, z, depth, width, height, tint)

    face(0.183, 0, 0.017, 5.796, 0.038, 0.367, '8d8d83')
    face(0.147, 0, 0.087, 5.619, 0.117, 0.109, STEEL)
    face(0.159, 0, 3.566, 5.756, 0.131, 0.141, ALLOY)
    for sign in SIDES:
        face(0.167, sign * 2.817, 1.825, 0.096, 3.615, 0.106, ALLOY)
        face(0.145, sign * 2.303, 1.208, 0.894, 0.052, 0.103, 'c2c3b7')
        for j in range(2):
            y = sign * (0.46 + j * 0.92)
            face(0.155, y, 0.239, 0.843, 0.186, 0.124, '89918c')
            face(0.114, y, 1.245, 0.841, 0.061, 0.037, 'bec1ad')
            face(0.159, y, 2.472, 0.841, 0.069, 0.131, '9ca19a')
            for h in (0.516, 2.244):
                face(0.151, sign * (0.081 + j * 1.68), h, 0.061, 0.138, 0.119, GREY)
            for h in (0.849, 1.532):
                face(0.204, sign * (0.806 + j * 0.227), h, 0.049, 0.049, 0.229, STEEL)
            m.cylinder(
                u - side * 0.312,
                sign * (0.806 + j * 0.227),
                1.189,
                0.028,
                0.78,
                'c8b995',
                8,
            )
        face(0.056, sign * 3.156, 1.347, 0.221, 0.387, 0.131, '6d7472')
        face(0.126, sign * 3.156, 1.415, 0.163, 0.169, 0.022, '293b3a')
        face(0.144, sign * 3.156, 1.304, 0.121, 0.019, 0.021, 'b1b69f')
    # A pair of shallow light boxes above the transom.
    for y in (-1.245, 1.245):
        face(0.274, y, 3.813, 1.696, 0.127, 0.571, STEEL)
        glow.box(u - side * 0.329, y, 3.741, 0.279, 1.591, 0.031, 'ffeed8')


def display(m, side, end):
    """The screen and grey backing are already part of the original shell."""
    v = end * 10.65

    def surround(d, w, z, thick, length, height, tint):
        m.box(side * (OPENING - d), v + w, z, thick, length, height, tint)

    for j in SIDES:
        surround(0.269, j * 4.022, 3.269, 0.061, 0.115, 3.393, '697371')
        surround(0.305, j * 3.952, 3.269, 0.03, 0.042, 3.249, '343d40')
        for h in (1.367, 4.677):
            surround(0.143, j * 3.769, h, 0.259, 0.127, 0.363, STEEL)
        # Little recessed service catches at the external edge.
        for h in (1.845, 2.783, 3.68, 4.691):
            surround(0.312, j * 4.036, h, 0.017, 0.037, 0.056, 'bdc1b6')
    for h in (1.616, 4.916):
        surround(0.254, 0, h, 0.108, 8.174, 0.093, ALLOY)
    surround(0.158, 0, 1.491, 0.329, 8.328, 0.096, 'a4a8a2')
    surround(0.228, 0, 1.437, 0.203, 8.216, 0.017, '585f61')
    for k in range(-7, 8):
        surround(0.329, k * 0.494, 1.49, 0.021, 0.014, 0.09, STEEL)
    # Plaques on the pier nearest the portico and the electrical box below.
    for d, width, h, depth, color in (
        (0.038, 1.509, 0.484, 0.081, '706251'),
        (0.079, 1.451, 0.429, 0.026, '9f895f'),
    ):
        surround(d, end * 5.797, 3.489, depth, width, h, color)
    for a in (-0.648, 0.648):
        for h in (3.336, 3.647):
            surround(0.096, end * 5.797 + a, h, 0.011, 0.024, 0.024, 'c5b88e')
    surround(0.043, -end * 5.731, 1.947, 0.092, 1.024, 0.281, '736c5d')
    for w in (-5.38, 5.272):
        surround(0.071, end * w, 1.146, 0.161, 0.133, 0.167, '848b83')
        surround(0.155, end * w, 1.157, 0.052, 0.089, 0.073, 'c4c5b0')


def base_course(m, side, end):
    # A thin coping over the staggered stone skirting, clear of the sliding doors.
    for i in range(14):
        a = 2.904 + 1.145 * i
        tint = ('b6a591', 'b6a896', 'b9a592', 'b4a28e')[(i + side + end) % 4]
        m.box(
            side * (OPENING - 0.026), end * (a + 0.569), 0.17, 0.078, 1.132, 0.342, tint
        )
    m.box(side * (OPENING - 0.036), end * 10.908, 0.356, 0.098, 16.09, 0.037, 'b8ad97')


def service_bin(m, x, n):
    m.box(x, n, 0.046, 0.594, 0.712, 0.094, '333b3a')
    m.box(x, n, 0.44, 0.552, 0.67, 0.756, '42534e')
    m.box(x, n, 0.831, 0.574, 0.685, 0.082, '272f30')
    m.box(x, n, 1.064, 0.628, 0.749, 0.068, '485251')
    for sign in SIDES:
        m.box(x, n + sign * 0.306, 0.956, 0.564, 0.074, 0.197, '34433e')
        m.box(x + sign * 0.279, n, 0.605, 0.022, 0.268, 0.186, '708d82')
        m.box(x + sign * 0.295, n, 0.616, 0.018, 0.149, 0.034, 'cfcdb7')
    m.box(x, n, 0.959, 0.23, 0.533, 0.237, '212825')


def returns(m, side, end):
    """Narrow inset lights above the screen banks on both inner walls."""
    x = side * (OPENING - 0.107)
    v = end * 4.1
    for level in range(4):
        h = 7.65 + level * 3.65 - PLATFORM
        for direction in SIDES:
            m.box(x, v + direction * 0.497, h, 0.137, 0.061, 1.781, ALLOY)
            m.box(x, v, h + direction * 0.847, 0.111, 1.028, 0.071, STEEL)
        m.box(x, v, h + 0.384, 0.082, 1.019, 0.042, ALLOY)
        m.box(x, v, h - 0.192, 0.087, 0.044, 1.138, ALLOY)
        m.box(side * (OPENING - 0.151), v, h - 0.918, 0.332, 1.194, 0.083, TRIM)


def ceiling(m, glow, eave):
    # The underside of the bridge has regular long panels all the way
    # between the two deep lintels. Use strips, not a new enclosing box.
    top = DECK - PLATFORM
    for k in range(-21, 22):
        m.box(k * 0.599, 0, top - 0.024, 0.027, 37.91, 0.073, '888a80')
    for k in range(-10, 11):
        m.box(0, k * 1.826, top - 0.057, 25.68, 0.048, 0.047, '95998d')
    for a in (-9.584, -3.594, 3.594, 9.584):
        for k in range(-2, 3):
            n = k * 7.304
            m.box(a, n, top - 0.106, 0.702, 1.356, 0.128, '7c827b')
            m.box(a, n, top - 0.183, 0.661, 1.307, 0.053, 'a9aaa1')
            glow.box(a, n, top - 0.208, 0.501, 1.167, 0.031, 'efe8d8')
    for j in SIDES:
        for sign in SIDES:
            for u in PILLARS:
                # The thin band at the change of section under the round
                # shafts is visible when looking across the landing.
                x, y = sign * u, j * eave
                for h, r in ((0.278, 1.019), (1.294, 0.966)):
                    m.cylinder(x, y, h, r, 0.041, 'b6b09e', 32)
                m.cylinder(x, y, 1.457, 0.998, 0.021, 'b1a98f', 32)
            # Continue the same rhythm over the central stair opening.
            for i in range(5):
                loc = sign * (i + 0.5) * 7.88
                y = j * eave
                m.box(loc, y, 18.277, 0.671, 0.664, 0.097, '908f82')
                glow.box(loc, y, 18.219, 0.493, 0.495, 0.043, 'f1e8d5')


def nosing(m, stair, width):
    """Honed edges, leaving the original four-metre rose inlay unobscured."""
    from laboratory import NORTH_RISERS, NORTH_TREAD

    for v, rise, n, tread, step in (
        (stair + 9, 0.0, 4, 0.8, 0.15),
        (stair + 4.8, 0.6, 8, 0.6, 0.15),
    ):
        for i in range(n):
            y = -v + i * tread
            h = rise - PLATFORM + step * (i + 1)
            for sign in SIDES:
                outer = width - 0.213
                inner = 2.037
                a = sign * (inner + outer) / 2
                m.box(a, y + 0.077, h, outer - inner, 0.083, 0.018, '9a9990')
                m.box(a, y + 0.145, h - 0.001, outer - inner, 0.027, 0.019, 'a6a59c')
    for i in range(NORTH_RISERS):
        v = stair + (i + 1) * NORTH_TREAD
        m.box(
            0, v - 0.046, -i * 0.158 - 0.001, 2 * width - 0.479, 0.045, 0.02, '96968d'
        )


def hall(b):
    a, c, d, e = b['bounds']
    x, n, h = (a + d) / 2, (c + e) / 2, b['elevation'] + PLATFORM
    eave, stair = gallery_lines(e - c)
    if b['id'] != 'relation/11970474' or abs(h - 5.48) > 0.003:
        raise ValueError('Revisit laboratory plinth, reflection and lights')
    low, upper, lights = Mesh(), Mesh(), Mesh()
    for side in SIDES:
        doors(low, lights, side)
        for end in SIDES:
            display(upper, side, end)
            returns(upper, side, end)
            base_course(low, side, end)
            service_bin(low, side * (OPENING - 0.447), end * 5.347)
    ceiling(upper, lights, eave)
    nosing(low, stair, (d - a) * 0.145)
    for m in (low, upper, lights):
        m.v = [(x + u, n + v, h + z) for u, v, z in m.v]
    yield 'lab-entrance', '穿堂门扇、墙脚石与磨边', low, 'buildings', {}
    yield 'lab-gallery', '显示屏外框、竖窗、柱箍与吊顶', upper, 'buildings', {}
    yield 'lab-lights', '穿堂顶灯与门楣灯', lights, 'buildings', {}
