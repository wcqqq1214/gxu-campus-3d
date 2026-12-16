"""North campus, former Xingjian No. 4, now Teaching Building 16.

The photo of the name change in GXU's August 2024 maintenance bulletin
(ghjjc.gxu.edu.cn/info/1011/3371.htm) shows the court-facing opening.
Size the tablet, cable, twin-fan unit, beams and grille from that bay.
The section, back of the passage and spacing of the lights are estimates.
"""

import math
from pathlib import Path

from geometry import Mesh
from north_campus_architecture import Frame
from south_gate import inscription
from teaching_passages import lining, notice, side_door

SIXTEEN = 'north-campus/teaching-north-middle'
IVORY = 'ebe6d7'
REAM = 'd2cfc2'
STEEL = '524e47'
RACK = '424948'
FONT = Path(__file__).parent / 'fonts/GXUCollegeSigns.ttf'


def fan(f, metal, x, v, z):
    # Twin rotors share a cabinet. Keep a clipped open grille over the blades.
    for radius, depth, color in [
        (0.191, 0.0, 'a3a49a'),
        (0.176, 0.007, '565957'),
        (0.041, 0.024, 'ccd0c6'),
    ]:
        f.face(
            metal,
            [
                (x + radius * math.cos(a), v - depth, z + radius * math.sin(a))
                for a in (i * math.pi / 12 for i in range(24))
            ],
            color,
        )
    for i in range(5):
        a = i * math.tau / 5
        f.face(
            metal,
            [
                (x + r * math.cos(a + b), v - 0.014, z + r * math.sin(a + b))
                for b, r in [(0, 0.031), (0.33, 0.166), (1.04, 0.159), (0.64, 0.03)]
            ],
            '888b81',
        )
    for i in range(-5, 6):
        offset = i * 0.031
        half = math.sqrt(0.19**2 - offset**2)
        f.window(metal, x, v - 0.031, z + offset, half * 2, 0.006, 'c6c6b8')
        f.window(metal, x + offset, v - 0.034, z - half, 0.006, half * 2, '94978d')


def condenser(f, metal):
    v = f.v0 - 0.825
    u = 1.813
    for side in (-1, 1):
        x = u + side * 0.385
        f.box(metal, x, v - 0.012, 4.14, 0.036, 0.046, 0.712, RACK)
        f.box(metal, x, v - 0.246, 3.815, 0.046, 0.528, 0.042, RACK)
        metal.line(
            f.point(x, v - 0.475, 3.82), f.point(x, v - 0.021, 4.165), 0.017, RACK
        )
        f.box(metal, u + side * 0.213, v - 0.272, 3.858, 0.095, 0.318, 0.058, STEEL)
    for depth in (0.1, 0.421):
        f.box(metal, u, v - depth, 3.818, 0.768, 0.039, 0.042, RACK)
    f.box(metal, u, v - 0.271, 4.312, 0.704, 0.342, 0.859, 'e8e6db')
    f.box(metal, u + 0.235, v - 0.447, 4.326, 0.196, 0.016, 0.769, 'dadbd6')
    f.window(metal, u + 0.235, v - 0.458, 4.613, 0.141, 0.043, '45a48f')
    f.window(metal, u + 0.235, v - 0.458, 4.001, 0.074, 0.025, '85877e')
    for z in (4.11, 4.513):
        fan(f, metal, u - 0.099, v - 0.451, z)
    pipe = [
        (2.154, 0.185, 4.026),
        (2.255, 0.155, 4.063),
        (2.387, 0.07, 4.18),
        (2.507, 0.015, 4.261),
        (2.625, 0.015, 4.38),
    ]
    for a, b in zip(pipe, pipe[1:]):
        metal.line(
            f.point(a[0], v - a[1], a[2]),
            f.point(b[0], v - b[1], b[2]),
            0.021,
            'd5c9b3',
            8,
        )


def tablet(f, metal):
    # The photographed board occupies about 1/5 of the window opening.
    v, z = f.v0 - 0.859, 4.082
    f.box(metal, 0, v + 0.011, z, 1.103, 0.057, 0.44, '666877')
    f.box(metal, 0, v - 0.021, z, 1.092, 0.014, 0.429, 'faf8ff')
    ink = '56567a'
    for side in (-1, 1):
        f.window(metal, 0, v - 0.032, z + side * 0.192 - 0.005, 0.97, 0.01, ink)
        f.window(metal, side * 0.52, v - 0.032, z - 0.157, 0.01, 0.314, ink)
        for end in (-1, 1):
            f.window(
                metal,
                side * 0.481,
                v - 0.032,
                z + 0.172 * end - 0.024,
                0.009,
                0.048,
                ink,
            )
            f.window(
                metal, side * 0.50, v - 0.032, z + 0.153 * end - 0.005, 0.049, 0.01, ink
            )
    glyphs = inscription(
        '第十六教学楼',
        0,
        v - 0.039,
        z,
        0.938,
        0.194,
        '222131',
        False,
        font_path=FONT,
        flat=True,
        curve_resolution=4,
    )
    # The condensed black lettering is taller than the font's square em.
    glyphs.v = [f.point(x, y, z + (h - z) * 1.38) for x, y, h in glyphs.v]
    metal.extend(glyphs)


def curtain(f, trim, v, start, end, gather):
    # Ripples tighten at the draw tie. The room stays visible between panels.
    last = None
    for step in range(15):
        t = step / 14
        x = start + (end - start) * t
        depth = 0.044 if step % 2 else 0.012
        pleat = [
            (
                gather + (x - gather) * 0.174,
                v - 0.081 - depth * 0.35,
                4.905 + 0.017 * (step % 2),
            ),
            (gather + (x - gather) * 0.336, v - 0.105 - depth * 0.49, 5.071),
            (x, v - depth, 5.815),
            (x, v - depth, 6.169),
        ]
        if last:
            for i in range(3):
                f.face(
                    trim,
                    [last[i], pleat[i], pleat[i + 1], last[i + 1]],
                    ('739ac3', '5090c4', '8badcc', '5a83ac')[step % 4],
                )
        last = pleat
    f.box(trim, gather, v - 0.145, 5.057, 0.208, 0.036, 0.048, '91b0c0')


def gallery_window(f, trim, metal):
    v = f.v0
    # White outer returns flank a continuous band of eight opening lights.
    for side in (-1, 1):
        f.box(trim, side * 2.843, v - 0.487, 5.662, 0.529, 1.012, 4.002, IVORY)
        f.box(trim, side * 2.848, v - 0.501, 1.884, 0.551, 1.083, 3.78, 'f3efe3')
        f.box(trim, side * 2.846, v - 0.538, 0.476, 0.571, 1.055, 0.946, 'd0cdc4')
        f.box(trim, side * 4.066, v - 0.124, 1.733, 1.967, 0.264, 3.474, 'dcdad1')
        f.box(trim, side * 4.065, v - 0.155, 0.193, 1.969, 0.27, 0.37, 'b9bab0')
        f.box(trim, side * 4.067, v - 0.17, 4.492, 1.968, 0.292, 0.754, '999c98')
        # Close the two ends of the old structural beam under the infill.
        f.box(trim, side * 3.223, v - 0.423, 3.902, 0.311, 0.782, 0.338, IVORY)
        f.box(trim, side * 4.124, v - 0.207, 4.864, 1.855, 0.37, 0.081, 'bfbcb2')
        for z in (1.293, 2.816):
            f.window(trim, side * 4.093, v - 0.264, z, 1.881, 0.013, 'c9c7bd')
        # Drain line down each post, with steel straps.
        x = side * 2.787
        metal.cylinder(*f.point(x, v - 1.049, 3.732), 0.024, 7.384, 'd4cfc1', 8)
        for z in (0.35, 1.798, 3.46, 4.407, 5.86, 7.242):
            f.box(metal, x, v - 1.047, z, 0.077, 0.064, 0.036, 'aaa291')
    f.box(trim, 0, v - 0.378, 4.314, 5.213, 0.894, 1.161, 'a5a6a9')
    f.box(trim, 0, v - 0.465, 3.751, 5.289, 0.774, 0.063, 'b6b5ae')
    f.box(trim, 0, v - 0.403, 4.896, 5.25, 0.94, 0.063, '898984')
    f.box(trim, 0, v - 0.24, 6.969, 5.234, 0.61, 1.572, '92999c')
    f.box(trim, 0, v - 0.375, 6.403, 5.239, 0.974, 0.437, IVORY)
    f.box(trim, 0, v - 0.426, 6.205, 5.265, 0.885, 0.076, REAM)
    f.box(trim, 0, v - 0.214, 7.744, 5.262, 0.686, 0.212, IVORY)

    for i in range(8):
        x = (i - 3.5) * 0.638
        f.window(
            trim,
            x,
            v - 0.322,
            4.872,
            0.645,
            1.33,
            ('3c535f', '526671', '395363', '465f71')[i % 4],
        )
        f.window(
            trim, x, v - 0.351, 5.812, 0.639, 0.344, '334859' if i % 3 else '415866'
        )
        # A railing visible against the back of each glazed bay.
        f.window(trim, x, v - 0.358, 5.26, 0.638, 0.036, '77848c')
        f.window(trim, x, v - 0.36, 5.557, 0.638, 0.048, '7b8687')

    for start, end, gather in [
        (-2.552, -1.922, -2.033),
        (-1.178, -0.616, -0.918),
        (0.091, 0.707, 0.365),
        (1.937, 2.552, 2.356),
    ]:
        curtain(f, trim, v - 0.411, start, end, gather)
    for i in range(9):
        f.box(metal, (i - 4) * 0.638, v - 0.648, 5.537, 0.052, 0.173, 1.279, '716859')
    for z in (4.934, 5.788, 6.13):
        f.box(metal, 0, v - 0.669, z, 5.132, 0.155, 0.053, '8e826e')
    for i in range(32):
        f.box(
            metal, (i - 15.5) * 0.1595, v - 0.76, 5.533, 0.013, 0.016, 1.209, '6c685e'
        )
    for z in (5.303, 5.688, 6.096):
        f.box(metal, 0, v - 0.772, z, 5.149, 0.022, 0.017, STEEL)


def ironwork(f, metal):
    """The sliding gate is drawn back, leaving the centre clear."""
    v = f.v0 + 4.654
    for side in (-1, 1):
        x = 2.327 * side
        f.box(metal, x, v, 1.66, 0.339, 0.083, 3.105, '393c34')
        for i in range(4):
            f.box(
                metal,
                side * (2.155 + i * 0.113),
                v - 0.068,
                1.638,
                0.024,
                0.12,
                3.084,
                '484c47',
            )
            for z in (0.414, 1.312, 2.215):
                dx = 2.141 + 0.113 * i
                a = f.point(side * dx, v - 0.127, z)
                b = f.point(side * (dx + 0.129), v - 0.127, z + 0.641)
                metal.line(a, b, 0.011, '787977', 5)
                a = f.point(side * dx, v - 0.127, z + 0.641)
                b = f.point(side * (dx + 0.129), v - 0.127, z)
                metal.line(a, b, 0.011, '676c67', 5)
        for z in (0.243, 1.219, 2.13, 3.013):
            f.box(metal, x, v - 0.092, z, 0.451, 0.155, 0.066, '2d3735')
        f.box(metal, 2.107 * side, v - 0.023, 1.639, 0.081, 0.207, 3.052, '4c5049')
        for z in (1.084, 1.429):
            f.box(metal, side * 2.125, v - 0.166, z, 0.052, 0.084, 0.034, 'b5a892')
        f.box(metal, side * 2.125, v - 0.201, 1.253, 0.037, 0.033, 0.381, 'ac9f8d')
    f.box(metal, 0, v, 3.236, 5.083, 0.27, 0.156, '3b3d34')
    f.box(metal, 0, v - 0.144, 3.27, 5.082, 0.026, 0.041, '817c6e')


def passage(f, trim, metal, lights):
    # Plaster covers the solid cut walls. The paired beams and narrow rail
    # are modelled on the return shadows visible beyond the name tablet.
    v = f.v0
    for side in (-1, 1):
        x = side * 2.554
        lining(f, trim, x, 1.892, 0.115, 3.797, 'ede9dc')
        lining(f, trim, x, 0.215, 0.148, 0.419, '96958c')
        lining(f, trim, x, 0.442, 0.151, 0.036, REAM)
        side_door(f, metal, side, 2.986 * side)
        notice(f, metal, side, -3.633 * side)
        for y in (v + 1.583, v + 4.682, -0.033, -v - 4.732, -v - 1.712):
            f.box(trim, side * 2.496, y, 1.793, 0.204, 0.514, 3.563, IVORY)
            f.box(trim, side * 2.496, y, 0.214, 0.243, 0.55, 0.398, 'afafa4')
        # A small dark plate either side of the opening. The picture does
        # not resolve its text.
        f.box(metal, side * 2.482, v + 0.491, 1.633, 0.041, 0.278, 0.204, '353135')
        for z, w in ((1.61, 0.132), (1.663, 0.209)):
            f.box(metal, side * 2.458, v + 0.491, z, 0.014, w, 0.019, 'b0a899')
    lining(f, trim, 0, 3.772, 5.108, 0.088, 'd5cfbe')
    lining(f, trim, 0, 3.491, 0.182, 0.521, 'cfc9b7')
    for y in (
        v + 0.821,
        v + 2.709,
        v + 4.682,
        -0.033,
        -v - 4.732,
        -v - 2.921,
        -v - 1.038,
    ):
        f.box(trim, 0, y, 3.583, 5.06, 0.352, 0.342, 'e5dfcd')
    for side in (-1, 1):
        for y in (-9.734, -4.377, 2.746, 8.941):
            x = side * 1.216
            f.box(metal, x, y, 3.655, 0.202, 1.181, 0.168, '99978f')
            f.box(metal, x, y, 3.571, 0.231, 1.218, 0.069, IVORY)
            f.box(lights, x, y, 3.524, 0.158, 1.107, 0.039, 'fff1d6')
    ironwork(f, metal)


def entrance(building):
    f = Frame(building)
    assert f.b['id'] == SIXTEEN and abs(f.form['portalWidth'] - 5.2) < 0.01
    trim, metal, lights = Mesh(), Mesh(), Mesh()
    gallery_window(f, trim, metal)
    tablet(f, metal)
    condenser(f, metal)
    passage(f, trim, metal, lights)
    return trim, metal, lights
