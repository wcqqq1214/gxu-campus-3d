"""Warm stone joints, open middle door and planted returns under the Civil canopy.

Use the pier and blade axes from college_refinements.civil_details. Preserve
the passage through the wall, the existing sign and all three glazing bays.
"""

import math

from court_garden import hedge, traffic_cone


def stonework(trim, metal, z):
    tones = ('cfb894', 'ceb695', 'd5be99', 'cfb995', 'd2ba93')
    for j in range(4):
        x = -11.96 + 3.82 * j
        trim.box(x, -0.20, z + 0.233, 0.621, 0.556, 0.272, '7b6e5a')
        for i in range(11):
            trim.box(
                x,
                -0.204,
                z + 0.36 + (i + 0.5) * 0.59,
                0.592,
                0.544,
                0.579,
                tones[(j * 3 + i) % 5],
            )
            if i:
                trim.box(x, -0.207, z + 0.36 + i * 0.59, 0.586, 0.539, 0.016, '9d856c')
    # The blade is freestanding, 6.3 m west of the corner. Keep the
    # badges on the east face and stand the cladding behind them.
    x, y = -6.30, -8.33
    for i in range(14):
        trim.box(
            x - 0.008,
            y,
            z + 0.335 + 0.67 * i,
            0.818,
            1.993,
            0.649,
            tones[(3 * i + 2) % 5],
        )
    trim.box(x, y, z + 9.391, 0.832, 2.023, 0.066, 'c6a77e')
    trim.box(x, y, z + 0.074, 0.874, 2.05, 0.223, '857865')
    for i in range(8):
        h = z + 1.58 + 0.64 * i
        trim.box(x + 0.437, y + 0.12, h, 0.036, 1.403, 0.544, '605848')
        metal.box(
            x + 0.461,
            y + 0.12,
            h,
            0.023,
            1.378,
            0.509,
            '898f91' if i in (2, 5) else 'aaa595',
        )
        for t in (-1, 1):
            metal.box(x + 0.478, y + 0.12, h + 0.25 * t, 0.026, 1.388, 0.018, 'd1c5b1')
            for side in (-1, 1):
                metal.line(
                    (x + 0.465, y + 0.604 * side + 0.12, h + 0.188 * t),
                    (x + 0.487, y + 0.604 * side + 0.12, h + 0.188 * t),
                    0.018,
                    '474539',
                )
    # Metal protection on the canopy nose. On the low edge the recessed
    # soffit follows the two mitres without obscuring the old lettering.
    outline = [(-16.46, -1.94), (-6.30, -9.12), (2.42, -2.02), (0.08, 5.92)]
    for a, b in zip(outline, outline[1:]):
        angle = math.atan2(b[1] - a[1], b[0] - a[0])
        dx, dy = math.sin(angle), -math.cos(angle)
        for level, offset, depth, h, finish in (
            (6.827, 0.011, 0.19, 0.081, 'ae9982'),
            (6.781, -0.162, 0.198, 0.074, 'dac9ad'),
            (8.254, 0.013, 0.207, 0.104, 'cab79d'),
            (8.168, 0.066, 0.081, 0.034, '928370'),
        ):
            trim.box(
                (a[0] + b[0]) / 2 + dx * offset,
                (a[1] + b[1]) / 2 + dy * offset,
                z + level,
                math.dist(a, b) + 0.02,
                depth,
                h,
                finish,
                angle,
            )


def glazing(m, z):
    bronze = '493e34'
    for i in range(3):
        x = -10.05 + 3.82 * i
        for j in range(-2, 3):
            # Side bay outer pair, meeting stiles, then transom. Never
            # draw a single bar across the walk-through central opening.
            u = x + 0.812 * j
            m.box(u, -0.354, z + 4.793, 0.061, 0.085, 4.067, bronze)
            if i != 1:
                m.box(u, -0.355, z + 1.44, 0.058, 0.102, 2.564, bronze)
        for h in (2.689, 3.442, 5.515, 6.665):
            m.box(x, -0.368, z + h, 3.26, 0.079, 0.082, bronze)
        if i == 1:
            # The blank dark-red notice header in the front photograph.
            m.box(x, -0.408, z + 3.384, 3.239, 0.069, 1.259, '422e29')
            m.box(x, -0.453, z + 3.374, 3.119, 0.027, 1.157, '492724')
            continue
        m.box(x, -0.355, z + 0.219, 3.246, 0.13, 0.135, '736653')
        for side in (-1, 1):
            t = x + side * 0.141
            for h in (0.907, 1.605):
                m.line((t, -0.373, z + h), (t, -0.541, z + h), 0.026, '968a73', 8)
            m.cylinder(t, -0.542, z + 1.256, 0.028, 0.824, 'cfbea1', 9)
            # Push plate and narrow horizontal band on the glazing.
            m.box(x + side * 0.847, -0.413, z + 1.161, 1.573, 0.039, 0.022, 'bdaf97')
            m.box(x + side * 0.443, -0.382, z + 1.51, 0.219, 0.026, 0.294, 'c6c3b7')
            for h in (1.463, 1.515, 1.559):
                m.box(x + side * 0.443, -0.398, z + h, 0.161, 0.008, 0.012, '65727a')
    for v in (0.082, 1.156, 2.31, 3.469, 4.593):
        for i in range(2):
            m.box(
                0.356, v, z + 1.519 + 3.31 * i, 0.062, 0.067, 2.721 + 0.381 * i, bronze
            )
    for h in (0.271, 2.759, 3.272, 5.512):
        m.box(0.353, 2.301, z + h, 0.093, 4.622, 0.079, bronze)


def lighting(frame, lights, z):
    for v, row in (
        (-1.55, (-11.94, -8.15, -4.32, -0.47, 1.299)),
        (-3.801, (-10.9, -7.337, -3.751, -0.521)),
        (-5.976, (-8.81, -6.027, -3.439)),
    ):
        for u in row:
            frame.cylinder(u, v, z + 6.791, 0.173, 0.104, 'b6a078', 14)
            frame.cylinder(u, v, z + 6.728, 0.134, 0.045, '554938', 14)
            lights.cylinder(u, v, z + 6.706, 0.109, 0.018, 'ffeac6', 14)


def portico(frame, z, ground, trim, metal, lights, plants):
    stonework(trim, metal, z)
    glazing(metal, z)
    lighting(metal, lights, z)
    # Narrow hedge on the inside of the blade. A pair of rectangular
    # troughs marks the turn towards the drive on the east.
    for x, y, w, d, h in (
        (-5.36, -8.013, 0.956, 2.296, z + 0.004),
        (3.312, 1.057, 1.042, 2.382, z + 0.249),
        (3.312, 3.531, 1.042, 2.382, z + 0.249),
    ):
        top = max(ground(*frame.xy(x, y)), h) + 0.24
        trim.box(x, y, top - 0.244, w, d, 0.468, 'a8a291')
        trim.box(x, y, top - 0.016, w + 0.026, d + 0.026, 0.076, 'bfb7a6')
        trim.box(x, y, top + 0.028, w - 0.13, d - 0.13, 0.02, '524433')
        hedge(
            plants,
            [(*frame.xy(x, y + s * (d / 2 - 0.039)), top + 0.034) for s in (-1, 1)],
            w + 0.023,
            0.716,
            lime=x < 0,
        )
    for x, v in ((-12.66, -0.906), (0.788, -0.29)):
        traffic_cone(trim, x, v, z + 0.15)
    # A small freestanding blue display behind the planters.
    for v in (1.054, 3.692):
        metal.cylinder(2.716, v, z + 1.16, 0.04, 2.051, '74777a', 8)
    metal.box(2.716, 2.371, z + 1.612, 0.099, 2.883, 1.233, '76878f')
    for i in range(3):
        v = 1.459 + 0.912 * i
        metal.box(
            2.781, v, z + 1.602, 0.046, 0.887, 1.129, ('334a84', '41879c', '70a7ba')[i]
        )
        metal.box(2.81, v, z + 1.982, 0.024, 0.616, 0.047, 'cbcbb9')
        for j in range(4):
            metal.box(2.812, v, z + 1.227 + j * 0.089, 0.013, 0.658, 0.019, 'aebaba')
