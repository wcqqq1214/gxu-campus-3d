"""Common wall, door and daylight details for the aligned north campus gates."""

import numpy as np

from north_campus_architecture import Frame


def passage_light(buildings, points):
    """Approximate the diminishing view of the sky inside each through gate.

    Values scale the existing linear colours, including the two floor stripes.
    Nothing changes outside the passage or on the emitting faces of its lamps.
    """
    east, north, height = np.asarray(points, dtype=np.float64).T
    light = np.ones_like(east, dtype=np.float32)
    for b in buildings:
        f = Frame(b)
        x, y = east - f.cx, north - f.cy
        u = np.abs(x * f.ux + y * f.uy)
        v = y * f.ux - x * f.uy
        half = f.form['portalWidth'] / 2
        inside = (u <= half + 0.062) & (height <= f.z + 3.863)
        depth = np.minimum(v - f.v0, f.v1 - v)
        inside &= depth >= -0.04

        # Overlapping sky from the two ends leaves a soft minimum near
        # the middle of the passage. The recesses darken towards the wall.
        def end(distance):
            return 1 / (1 + ((distance + 0.742) / half) ** 2)

        sky = end(v[inside] - f.v0) + end(f.v1 - v[inside])
        edge = np.clip((u[inside] / half - 0.773) * 4.6, 0, 1)
        light[inside] = (0.241 + 0.743 * sky) * (1 - 0.19 * edge)
    return light


def lining(f, m, x, z, width, height, color):
    """Break long panels at daylight samples. No new surfaces face the eye."""
    length = f.d / 12
    for i in range(12):
        v = f.v0 + length * (i + 0.5)
        f.box(m, x, v, z, width, length, height, color)


def side_door(f, metal, side, y):
    """Inferred corridor joinery in the deeper bays. Keep the sight line clear."""

    def box(x, offset, z, w, d, h, tint):
        f.box(metal, side * x, y + offset, z, w, d, h, tint)

    box(2.498, 0, 1.486, 0.113, 1.858, 2.828, 'b1ada2')
    box(2.439, 0, 1.467, 0.031, 1.739, 2.751, '514d45')
    box(2.415, 0, 2.561, 0.021, 1.638, 0.434, '54646a')
    box(2.397, 0, 2.571, 0.026, 0.052, 0.469, '8f8a77')
    for s in (-1, 1):
        dy = s * 0.422
        box(2.409, dy, 1.211, 0.045, 0.805, 2.144, '827562')
        box(2.379, dy, 1.603, 0.023, 0.709, 1.254, '44555e')
        box(2.371, dy, 0.559, 0.015, 0.701, 0.634, '776b58')
        box(2.356, dy, 0.209, 0.051, 0.789, 0.137, '928d7e')
        for h in (1.074, 1.448):
            box(2.348, 0.12 * s, h, 0.115, 0.034, 0.043, 'baae93')
        box(2.292, 0.12 * s, 1.261, 0.035, 0.034, 0.402, 'b8a980')


def notice(f, metal, side, y):
    """A shallow board with a pin rail and paper edges. No invented copy."""

    def box(x, offset, z, w, d, h, tint):
        f.box(metal, side * x, y + offset, z, w, d, h, tint)

    box(2.486, 0, 1.746, 0.084, 2.163, 1.106, '9d998d')
    box(2.432, 0, 1.746, 0.035, 2.098, 1.043, '536765')
    box(2.402, 0, 2.212, 0.023, 2.042, 0.052, '8eafbb')
    for j, dy in enumerate((-0.769, -0.403, -0.037, 0.337, 0.656)):
        box(
            2.404,
            dy,
            1.826 - (j % 3) * 0.032,
            0.014,
            0.294,
            0.422,
            'd8d7be' if j % 3 == 0 else 'cacccb',
        )
        box(2.392, dy, 2.014 - (j % 3) * 0.032, 0.021, 0.021, 0.026, 'a75844')
        for h in (1.867, 1.806, 1.771, 1.736):
            box(2.389, dy, h - (j % 3) * 0.032, 0.012, 0.216, 0.012, '918980')
