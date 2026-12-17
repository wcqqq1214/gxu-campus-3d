"""Street-facing details on the two Mechanical College entrances.

The recesses, slabs, piers and glass belong to mechanical_college. The street
images resolve the stone returns, panel joints, light fittings and the metal
legs of the lettering. Obscured interiors and hardware sizes are estimates.
"""

import math

from court_surfaces import Frame, stations
from entry_hardware import Span
from geometry import Mesh
from mechanical_college import DOOR_FLOOR, SIGN_Y, SOUTH_DOOR, STEP_FOOT, WEST_DOOR
from teaching_lane import outside_unit, pipe

BRONZE = '917855'
ALLOY = 'b1b3aa'
JAMB = '635949'
JOINT = '9f9078'
RIM = 'e0d5ba'


def name_frame(m, z):
    """Two thin battens behind each letter row, carried on raked brackets."""
    for top in (4.425, 4.661, 5.107, 5.612):
        m.box(
            SOUTH_DOOR,
            SIGN_Y + 0.071,
            z + top,
            9.98 if top < 5 else 9.101,
            0.046,
            0.031,
            '989990',
        )
    for j in range(6):
        x = SOUTH_DOOR + (j - 2.5) * 1.655
        y = SIGN_Y + 0.132
        m.box(x, y, z + 4.927, 0.054, 0.087, 1.439, '8b887c')
        m.line((x, y, z + 5.366), (x, y + 0.691, z + 4.246), 0.029, '81837c', 5)
        for dy, top in ((0, 4.21), (0.687, 4.21)):
            m.box(x, y + dy, z + top + 0.012, 0.183, 0.156, 0.034, '72736a')
        for dx in (-0.282, 0.282):
            m.box(x + dx, SIGN_Y + 0.033, z + 5.355, 0.027, 0.067, 0.577, 'bdb8a7')
        m.box(x, SIGN_Y + 0.029, z + 4.558, 0.026, 0.071, 0.265, 'b8b39f')


def coping(m, z, a, b, top=4.21):
    span = Span(m, a, b)
    for i, h, d, depth, c in [
        (3.821, 0.058, 0.029, 0.068, JOINT),
        (top - 0.057, 0.041, 0.043, 0.092, 'bfb399'),
        (top + 0.012, 0.056, 0.019, 0.089, RIM),
        (top - 0.115, 0.017, 0.012, 0.031, '8a7b66'),
    ]:
        span.box(0, d, z + i, span.width + 0.009, depth, h, c)
    n = max(1, round(span.width / 1.024))
    for j in range(n):
        span.box(
            span.width * (j / n - 0.5),
            0.004,
            z + (top + 3.724) / 2,
            0.015,
            0.013,
            top - 3.913,
            JOINT,
        )


def soffit(m, lights, z):
    for x0, x1, y, top in [
        (-281.4, -275.95, -1028, 4.21),
        (-275.95, -260.75, -1028.12, 4.31),
        (-260.75, -248.75, -1028, 4.21),
    ]:
        coping(m, z, (x0, y), (x1, y), top)
    coping(m, z, (-284.2, -1005.1), (-284.2, -1024.92))
    arc = [
        (-281.4 - 2.834 * math.cos(t), -1024.92 - 3.076 * math.sin(t))
        for t in stations(0, math.pi / 2, math.pi / 23)
    ]
    for a, b in zip(arc, arc[1:]):
        coping(m, z, a, b)
    for h in (0.623, 0.695, 3.651, 3.751):
        for side in (-1, 1):
            m.cylinder(
                SOUTH_DOOR + 2.8 * side,
                -1027.18,
                z + h,
                0.406 if h in (0.623, 3.751) else 0.374,
                0.093 if h == 3.751 else 0.031,
                'ad9170' if h == 0.695 else 'c1a789',
                20,
            )
    for j in range(-5, 6):
        x = SOUTH_DOOR + j * 1.01
        m.box(x, -1026.502, z + 3.779, 0.013, 2.937, 0.021, 'a99b87')
    for y in (-1027.398, -1026.374, -1025.368):
        m.box(SOUTH_DOOR, y, z + 3.778, 11.175, 0.014, 0.019, 'a99b87')
    for dx in (-4.547, -1.512, 1.512, 4.547):
        for y in (-1026.87, -1025.795):
            m.cylinder(SOUTH_DOOR + dx, y, z + 3.769, 0.125, 0.051, '948772', 12)
            lights.cylinder(SOUTH_DOOR + dx, y, z + 3.741, 0.104, 0.015, 'ffe6b8', 12)
    for x in (-282.666, -280.756, -278.917):
        m.box(x, -1015, z + 3.141, 0.186, 0.632, 0.074, '847e6a')
        lights.box(x, -1015, z + 3.093, 0.162, 0.61, 0.035, 'ffedc9')


def south_doors(m, z):
    span = Span(m, (SOUTH_DOOR - 4.56, -1025.283), (SOUTH_DOOR + 4.56, -1025.283))
    # Keep the fanlights independent of the door stiles.
    for level, h, depth in [
        (0.575, 0.064, 0.085),
        (3.045, 0.107, 0.103),
        (3.56, 0.076, 0.128),
    ]:
        span.box(0, 0.039, z + level, 9.127, depth, h, BRONZE)
    for j in range(-2, 3):
        span.box(2.216 * j, 0.023, z + 2.074, 0.121, 0.112, 3.035, JAMB)
        span.box(2.216 * j, 0.082, z + 2.074, 0.064, 0.015, 3.028, BRONZE)
    for dx in (-3.32, -1.10, 1.10, 3.32):
        for side in (-1, 1):
            u = dx + 0.516 * side
            span.box(u, 0.025, z + 0.702, 1.012, 0.064, 0.166, BRONZE)
            span.box(u, 0.039, z + 1.518, 1.025, 0.019, 0.046, 'ccbe98')
            span.box(dx + 0.024 * side, 0.046, z + 1.791, 0.032, 0.065, 2.442, 'b2a07e')
            span.pull(
                dx + 0.115 * side, 0.058, z + 1.762, length=0.841, finish='cfb584'
            )
            for top in (0.968, 2.754):
                span.box(dx + 1.012 * side, 0.105, z + top, 0.062, 0.062, 0.166, ALLOY)
        span.box(dx, 0.027, z + 3.302, 0.046, 0.074, 0.451, 'ac946b')
    for side in (-1, 1):
        span.box(5.066 * side, -0.116, z + 2.102, 0.997, 0.241, 3.243, 'd0c4af')
        span.box(4.617 * side, 0.028, z + 2.102, 0.086, 0.124, 3.243, 'c5b498')
    m.box(SOUTH_DOOR, -1025.658, z + 0.531, 8.854, 0.469, 0.024, '948775')
    for j in range(3):
        y = STEP_FOOT + 0.36 * j
        h = z + (j + 1) * (0.52 / 3)
        m.box(SOUTH_DOOR, y + 0.012, h - 0.016, 11.194, 0.056, 0.041, 'cdc5b4')
        for dy in (0.053, 0.083):
            m.box(SOUTH_DOOR, y + dy, h + 0.004, 11.162, 0.016, 0.009, '968f80')


def west_doors(m, glass, z):
    """Fixed fanlight and folded leaves at the sides of the open passage."""
    span = Span(m, (-283.564, WEST_DOOR[1]), (-283.564, WEST_DOOR[0]))
    sill = z + DOOR_FLOOR
    for u in (-1.466, -1.103, 1.103, 1.466):
        span.box(u, 0.056, z + 2.181, 0.071, 0.124, 3.071, JAMB)
        span.box(u, 0.123, z + 2.182, 0.022, 0.023, 3.066, ALLOY)
    for h in (3.202, 3.702):
        span.box(0, 0.089, z + h, 3.078, 0.09, 0.064, BRONZE)
    for side in (-1, 1):
        x = side * 1.286
        glass.box(-283.594, -1015 - x, sill + 1.232, 0.058, 0.332, 2.455, '759397')
        # Keep a single central route from the sloped paving to the inner door.
        pane = Span(
            m,
            span.xyz(1.096 * side, -0.05, 0)[:2],
            span.xyz(1.348 * side, -1.12, 0)[:2],
        )
        leaf = Span(glass, pane.xyz(-0.55, 0, 0)[:2], pane.xyz(0.55, 0, 0)[:2])
        leaf.box(0, 0, sill + 1.214, 1.06, 0.058, 2.351, '769599')
        for u in (-0.531, 0.531):
            pane.box(u, 0, sill + 1.232, 0.052, 0.095, 2.416, BRONZE)
        for h in (0.107, 2.397):
            pane.box(0, 0, sill + h, 1.065, 0.089, 0.091, ALLOY)
        pane.pull(0.427, 0.044, sill + 1.221, finish='c3af89')
        span.box(side * 1.549, -3.583, sill + 0.197, 0.079, 3.804, 0.375, '918574')
        span.box(side * 0.596, -5.619, sill + 1.235, 0.074, 0.134, 2.458, 'aa9c7d')
    span.box(0, -0.678, sill + 0.012, 2.083, 1.173, 0.024, '514c47')
    for x in (-0.806, -0.418, -0.191, 0.021, 0.179, 0.422, 0.678, 0.813):
        span.box(x, -0.678, sill + 0.026, 0.011, 1.15, 0.008, '696159')
    span.box(0, -5.594, sill + 1.974, 3.078, 0.117, 0.079, 'a39680')


def west_gallery(m, z):
    for floor in range(5):
        h = z + 4.13 + 3.35 * floor
        for j, y in enumerate((-1022, -1018.7, -1015.4, -1012.1, -1008.8, -1005.5)):
            opening = Span(m, (-281.688, y + 0.95), (-281.688, y - 0.95))
            for x in (-0.93, 0, 0.93):
                opening.box(x, 0, h + 1.47, 0.047, 0.098, 1.712, ALLOY)
            for level in (0.617, 1.923, 2.316):
                opening.box(0, 0.009, h + level, 1.954, 0.087, 0.045, ALLOY)
            opening.bottom_rail(0, 0.069, h + 0.648, 1.892, divisions=10, high=1.619)
            if j < 5:
                opening.box(0.849, 0.563, h - 0.191, 0.145, 1.311, 0.181, 'ded9cb')
        for j, y in enumerate((-1020.346, -1013.742, -1010.44)):
            x = -281.559
            m.box(x, y, h + 1.232, 0.094, 1.131, 2.246, '725840')
            m.box(
                x - 0.056,
                y,
                h + 1.193,
                0.057,
                0.981,
                2.145,
                'b37849' if (j + floor) % 2 else 'a66842',
            )
            for dy in (-0.241, 0.241):
                m.box(x - 0.097, y + dy, h + 1.723, 0.032, 0.377, 0.677, '604532')
                m.box(x - 0.121, y + dy, h + 1.723, 0.031, 0.318, 0.606, '596163')
            m.box(x - 0.111, y + 0.366, h + 1.084, 0.074, 0.155, 0.051, 'c3ae87')
            m.box(x - 0.131, y, h + 2.419, 0.085, 0.311, 0.122, '50748a')
    for y in (-1023.446, -1007.185):
        x = -281.646
        pipe(m, x, y, z + 4.151, z + 22.204)
    units = Mesh()
    for u in (8.847, 7.779):
        outside_unit(units, u, -0.465, z + 1.179)
    Frame(-283.564, -1015, -math.pi / 2).place(units)
    m.extend(units)


def south_wing(m, z):
    """The photo shows overhanging courses and AC units in the narrower piers.

    Stop at the eastern set-back. Keep the windows that are already in the
    base and draw a shallow grille only across the exposed end of the wing.
    """
    end = -184.155
    x0 = -261.32
    pitch = (-151.5 - x0) / 31
    length = end - x0
    center = (x0 + end) / 2
    for floor in range(4):
        center_z = z + 5.6 + floor * 3.35
        for h, w, d, c in [
            (0.966, 0.294, 0.141, 'e0dbcd'),
            (0.88, 0.278, 0.035, 'a39784'),
        ]:
            m.box(center, -1020.166, center_z + h, length, w, d, c)
        for j in range(22):
            x = x0 + (j + 0.5) * pitch
            m.box(x, -1020.173, center_z - 0.85, 2.345, 0.159, 0.077, 'cfc6b6')
            if j < 7:
                for k in (-4, -3, -2, -1, 1, 2, 3, 4):
                    m.box(
                        x + 0.231 * k, -1020.26, center_z, 0.021, 0.026, 1.684, '97988e'
                    )
                m.box(x, -1020.266, center_z + 0.459, 2.248, 0.039, 0.028, 'aaa99d')
        for index in [
            (2, 6, 12, 14, 17),
            (5, 7, 10, 14, 16),
            (1, 3, 6, 9, 15),
            (2, 5, 7, 14, 18),
        ][floor]:
            outside_unit(m, x0 + index * pitch, -1020.366, center_z - 0.127)
    for j in (4, 8, 13, 19):
        x = x0 + j * pitch
        pipe(m, x, -1020.115, z + (4.055 if x < -246.61 else 0.321), z + 18.821)
    for x0, x1, y, h in [
        (-281.53, -261.35, -1024.97, 22.2),
        (-261.35, -184.07, -1019.96, 18.7),
    ]:
        m.box(
            (x0 + x1) / 2,
            y - 0.08,
            z + h - 0.076,
            x1 - x0 + 0.153,
            0.245,
            0.196,
            'd8d1c0',
        )
        m.box((x0 + x1) / 2, y - 0.066, z + h - 0.217, x1 - x0, 0.141, 0.087, 'a59c89')


def front(z):
    metal, glass, lights = Mesh(), Mesh(), Mesh()
    name_frame(metal, z)
    west_doors(metal, glass, z)
    south_doors(metal, z)
    soffit(metal, lights, z)
    joinery = Mesh()
    west_gallery(joinery, z)
    south_wing(joinery, z)
    yield 'mech-entry', '南、西门 · 檐口、门扇及院名支架', metal, 'buildings', {}
    yield 'mech/glass', '西门 · 折扇及侧窗', glass, 'buildings', {}
    yield 'mech-lights', '机械学院 · 檐灯及穿堂灯', lights, 'buildings', {}
    yield (
        'mech-gallery',
        '机械学院 · 西廊门窗、南窗分格、设备及托梁',
        joinery,
        'buildings',
        {},
    )
