"""Lighting and masonry details in the light industry building's east portico."""

import math
from pathlib import Path

from food_college import CENTRE
from geometry import Mesh
from south_gate import inscription

FONT = Path(__file__).parent / 'fonts/GXUCollegeSigns.ttf'


def plaque(m, z):
    # Fit a single stone sign over the old flat lettering on the 0.72 m
    # fascia. The two inscriptions face east and share the same centre.
    mid = CENTRE
    m.box(-564.912, mid, z + 3.897, 0.105, 6.59, 0.679, 'b4a992')
    m.box(-564.852, mid, z + 3.897, 0.029, 6.515, 0.647, 'd5c9b1')
    for side in (-1, 1):
        m.box(-564.831, mid, z + 3.895 + side * 0.314, 0.017, 6.512, 0.018, '907b5c')
    for name, y, h, w, height in [
        *(
            (letter, mid + (i - 4) * 0.546, 4.003, 0.375, 0.341)
            for i, letter in enumerate('轻工与食品工程学院')
        ),
        ('SCHOOL OF LIGHT INDUSTRY AND FOOD ENGINEERING', mid, 3.697, 5.76, 0.136),
    ]:
        front = -564.826
        letters = inscription(
            name,
            front,
            y,
            z + h,
            w,
            height,
            '32332d',
            False,
            font_path=FONT,
            flat=False,
            curve_resolution=1,
        )
        letters.rotate_z(front, y, math.pi / 2)
        m.extend(letters)


def doors(m, lights, z):
    for j in range(6):
        y = CENTRE + (j - 2.5) * 1.46
        handle = y + (-1 if j % 2 else 1) * 0.57
        for sign in (-1, 1):
            m.box(-572.085, y + 0.685 * sign, z + 1.695, 0.085, 0.048, 2.964, '75654e')
            m.box(
                -572.02, handle, z + 1.36 + sign * 0.254, 0.152, 0.033, 0.041, 'cfbb96'
            )
            m.box(-572.062, y + sign * 0.639, z + 0.324, 0.044, 0.051, 0.103, 'a49b85')
        m.line(
            (-571.961, handle, z + 1.026),
            (-571.961, handle, z + 1.692),
            0.022,
            'd4bd8c',
            9,
        )
        m.box(-572.077, y, z + 2.639, 0.102, 1.432, 0.105, '796b52')
        m.box(-572.066, y, z + 3.027, 0.064, 1.296, 0.641, '45535a')
        m.box(-572.021, y, z + 3.348, 0.067, 1.461, 0.053, 'b4a38b')
        m.box(-572.029, y, z + 0.392, 0.095, 1.382, 0.032, 'b8a687')
        m.box(-572.027, y, z + 0.191, 0.101, 1.416, 0.041, '96846d')
        m.box(-572.047, y, z + 1.081, 0.047, 1.327, 0.043, '967d58')
        m.box(-572.033, y + 0.32, z + 2.535, 0.143, 0.349, 0.073, '9b9480')
        m.line(
            (-571.91, y + 0.357, z + 2.558),
            (-572.099, y + 0.057, z + 2.691),
            0.016,
            '725f48',
            5,
        )

    for sign in (-1, 1):
        n = CENTRE + sign * 4.92
        for k in range(3):
            h = z + 1.551 + k * 0.45
            m.box(-570.912, n, h, 0.035, 0.686, 0.271, 'a89165')
            m.box(-570.89, n, h, 0.017, 0.659, 0.247, 'c5af7d')
            for i in (-1, 1):
                for side in (-1, 1):
                    m.line(
                        (-570.893, n + side * 0.301, h + i * 0.092),
                        (-570.87, n + side * 0.301, h + i * 0.092),
                        0.009,
                        '786341',
                        6,
                    )
        # The small edge returns and repeated joints make the original
        # columns read as separate dressed blocks in a side view.
        for h in (1.03, 1.603, 2.176, 2.75, 3.323):
            m.box(-565.94, n, z + h, 0.753, 0.763, 0.018, '8f826d')
        m.box(-565.94, n, z + 3.459, 0.919, 0.927, 0.17, 'b7a88f')
        m.box(-565.94, n, z + 3.338, 0.816, 0.821, 0.076, '9d907c')
        m.box(
            -565.94,
            n,
            z + (0.934 if sign == 1 else 0.689),
            0.869,
            0.864,
            0.054,
            'a99c81',
        )

        centre = CENTRE + sign * 2.32
        m.box(-567.9, centre, z + 3.482, 0.584, 0.585, 0.044, '8f846e')
        lights.box(-567.9, centre, z + 3.451, 0.491, 0.49, 0.029, 'ffefd9')
        for dn in (-0.094, 0.094):
            m.box(-567.9, centre + dn, z + 3.434, 0.497, 0.009, 0.008, 'e3dcc7')
    for n in (-5.927, -3.953, -1.976, 0, 1.976, 3.953, 5.927):
        m.box(-568.58, CENTRE + n, z + 3.53, 6.63, 0.022, 0.034, 'ad9b81')


def lab(m, lights):
    # The annex opens onto the west side of the planted court.
    # Both existing hinged leaves and the two low treads stay in place.
    y = -1069.75
    for side in (-1, 1):
        n = y + side * 1.608
        for h in (1.376, 1.823):
            m.box(-598.51, n, h, 0.105, 0.048, 0.046, 'c7af78')
        m.line((-598.46, n, 1.301), (-598.46, n, 1.898), 0.022, 'd0b47b', 8)
        m.box(-598.426, y + side * 2.109, 2.143, 0.034, 0.258, 0.387, 'af9563')
        m.box(-598.886, y + side * 1.72, 3.498, 0.24, 0.24, 0.071, '978369')
        lights.cylinder(-598.886, y + side * 1.72, 3.456, 0.096, 0.027, 'f5e3bf', 12)
    for x, z in [(-597.186, 0.375), (-596.731, 0.295)]:
        m.box(x, y, z, 0.047, 5.434, 0.014, 'a49480')


def fixtures(z):
    m, lights = Mesh(), Mesh()
    plaque(m, z)
    doors(m, lights, z)
    lab(m, lights)
    yield 'food-foyer', '东门双语门楣、铜件与西侧实验楼入口', m, 'buildings', {}
    yield 'food-lights', '东门雨篷与西侧实验楼照明', lights, 'buildings', {}
