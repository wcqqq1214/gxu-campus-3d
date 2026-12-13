"""West hall and pool elevations observed from Rongjiang Road; metres, X east."""

from geometry import material, tile_material
from west_gym_apron import west_apron
from west_gym_entrances import SOUTH_CURTAIN, _profile


def side_finishes(colors):
    tile_material(colors, 'gymCladding', 'west-gym-panels.png', (1, 1, 1), 0.70)
    if 'gymSidePane' not in colors:
        colors['gymSidePane'] = material(
            'gymSidePane', (0.038, 0.114, 0.185), 0.24, 0.36
        )
        colors['gymSpandrel'] = material(
            'gymSpandrel', (0.022, 0.043, 0.056), 0.48, 0.25
        )


class Elevation:
    """A box in elevation coordinates: bay axis, outward projection and height."""

    def __init__(self, mesh, colors, wall, center, z, sign, north=False):
        self.mesh, self.colors = mesh, colors
        self.wall, self.center, self.z = wall, center, z
        self.sign, self.north = sign, north

    def panel(self, u0, u1, bottom, top, back, front, finish):
        along = self.center + (u0 + u1) / 2
        across = self.wall + self.sign * (front + back) / 2
        height = self.z + (bottom + top) / 2
        span, depth = u1 - u0, front - back
        if self.north:
            self.mesh.box(
                along, across, height, span, depth, top - bottom, self.colors[finish]
            )
        else:
            self.mesh.box(
                across, along, height, depth, span, top - bottom, self.colors[finish]
            )

    def glazing(self, u0, u1, bottom, top, face, detail, count, finish='gymSidePane'):
        self.panel(u0, u1, bottom, top, face - 0.09, face, finish)
        if detail:
            for i in range(1, count):
                u = u0 + (u1 - u0) * i / count
                self.panel(
                    u - 0.032, u + 0.032, bottom, top, face, face + 0.10, 'gymSpandrel'
                )


def _blades(s, left, right, detail):
    for i in range(5):
        h = 14.30 + 0.70 * i
        s.panel(left, right, h, h + 0.14, 0.57, 2.04, 'metal')
    if detail:
        spans = round((right - left) / 4.2)
        for i in range(1, spans):
            u = left + (right - left) * i / spans
            s.panel(u - 0.06, u + 0.06, 14.2, 17.95, 1.53, 1.70, 'metal')


def hall_north(mesh, colors, x, y, z, detail):
    # 00:07 shows the rack continuing behind the lower pool roof. The
    # exposed eastern bays keep the previous sill and pier positions.
    s = Elevation(mesh, colors, y + 43, x, z, 1, north=True)
    s.panel(-30, 30.8, 14, 19.79, 0, 0.21, 'gymSpandrel')
    s.panel(-30, 31.5, 17.94, 18.58, -0.04, 2.15, 'gymCladding')
    for u in (-30, 30.8):
        s.panel(u - 0.34, u + 0.34, 14.0, 17.94, 0, 2.08, 'gymCladding')
    _blades(s, -29.66, 30.46, detail)
    s.glazing(30.8, 39.5, -0.45, 19.79, 0.13, detail, 6)
    s.panel(32.6, 39.36, -0.50, 18.9, 0, 2.41, 'gymCladding')
    for i in range(3):
        h = 18.55 + i * 0.46
        s.panel(31.7, 40.3, h, h + 0.15, 0, 2.97, 'metal')
    for i in range(4):
        u = 1 + 10 * i
        s.panel(u - 0.85, u + 0.85, -0.49, 14.15, -0.03, 1.06, 'gymCladding')
        if i < 3:
            a, b = u + 0.85, u + 9.15
            s.glazing(a, b, 9.2, 14, 0.14, detail, 6)
            s.panel(a, b, 8.91, 9.2, 0, 1.15, 'metal')
            s.panel(a, b, 4.5, 5.1, 0, 0.69, 'gymCladding')
            if detail:
                for h in (10.2, 12.48):
                    s.panel(a, b, h, h + 0.095, 0.14, 0.32, 'metal')
    s.panel(0.15, 31.85, 13.94, 14.3, 0, 2.12, 'gymCladding')


def _main_screen(s, detail):
    west = s.sign < 0
    left, right = (-31.4, 23.5) if west else (-29.8, 29.8)
    for a, b in ((-42.7, left), (right, 42.7)):
        s.glazing(a, b, -0.46, 19.79, 0.13, detail, round((b - a) / 1.55))
    # The shadow band divides the lower glazing from a brighter clerestory.
    s.glazing(left, right, -0.46, 10.1, 0.13, detail, 35)
    s.panel(left, right, 10.1, 10.83, 0.0, 0.25, 'gymSpandrel')
    s.glazing(left, right, 10.83, 14.0, 0.13, detail, 35, SOUTH_CURTAIN)
    s.panel(left, right, 14.0, 19.79, 0, 0.22, 'gymSpandrel')
    for u in (left, right):
        s.panel(u - 0.68, u + 0.68, -0.5, 18.45, -0.10, 2.08, 'gymCladding')
    # Rongjiang Road, 2019-03-05: six west columns and both end jambs.
    bays = 7
    for i in range(1, bays):
        u = left + (right - left) * i / bays
        s.mesh.cylinder(
            s.wall + s.sign * 1.36,
            s.center + u,
            s.z + 9.72,
            0.78,
            9.32,
            s.colors['stone'],
            16 if detail else 10,
        )
    s.panel(left - 0.71, right + 0.71, 17.94, 18.58, -0.04, 2.15, 'gymCladding')
    _blades(s, left + 0.68, right - 0.68, detail)
    if detail:
        for h in (2.76, 7.53, 12.44):
            s.panel(left, right, h, h + 0.085, 0.13, 0.28, 'metal')
        for h in (7.82, 10.83):
            s.panel(left, right, h, h + 0.13, 0.12, 0.62, 'metal')
    for start, end in ((-42.1, left - 1.25), (right + 1.25, 42.1)):
        # A solid pier face flanked by deep blue returns, not a slit down its middle.
        mid = (start + end) / 2
        width = min(8.1, end - start - 1.6)
        s.panel(
            mid - width / 2, mid + width / 2, -0.52, 19.79, -0.08, 2.28, 'gymCladding'
        )
        for i in range(3):
            h = 18.62 + i * 0.48
            s.panel(
                mid - width / 2 - 0.8,
                mid + width / 2 + 0.8,
                h,
                h + 0.14,
                0.36,
                2.91,
                'metal',
            )


def _flight(s, toe, landing, ground, level, detail):
    # Two pitched runs and a central rest. The underside rises off the pavement.
    sign = 1 if landing > toe else -1
    length = abs(landing - toe)
    rest = 1.15
    run = (length - rest) / 2
    rise = level - ground
    steps = 15

    def height(t):
        return ground + rise * (min(t, run) + max(0, t - run - rest)) / (2 * run)

    def yz(t, h):
        return (s.center + toe + sign * t, s.z + h)

    top = [yz(0, ground - 0.06)]
    for start in (0, run + rest):
        if start:
            top.append(yz(start, height(start)))
        for i in range(steps):
            a, b = start + i * run / steps, start + (i + 1) * run / steps
            top.extend((yz(a + 0.016, height(b)), yz(b, height(b))))
    soffit = [
        yz(length, level - 0.52),
        yz(run + rest, height(run) - 0.52),
        yz(run, height(run) - 0.52),
        yz(0, ground - 0.52),
    ]

    def section(x0, x1, outline, finish):
        # _profile expects counter-clockwise (Y,Z).
        poly = outline if sign < 0 else outline[::-1]
        _profile(s.mesh, s.wall - x1, s.wall - x0, poly, s.colors[finish])

    section(2.8, 6.42, top + soffit, 'paleRoof')
    knots = (0, run, run + rest, length)
    cheek = [yz(t, height(t) + 0.90) for t in knots] + soffit
    for inner, outer in ((2.62, 2.85), (6.38, 6.64)):
        section(inner, outer, cheek, 'gymCladding')
        if detail:
            for a, b in zip(knots, knots[1:]):
                x = s.wall - (inner + outer) / 2
                s.mesh.line(
                    (x, *yz(a, height(a) + 0.99)),
                    (x, *yz(b, height(b) + 0.99)),
                    0.055,
                    s.colors['metal'],
                )


def _west_door_bollards(mesh, colors, z, detail):
    # Six exposed bases in the 2019 station-22 image. Offsets are from the
    # stadium datum to the R3 paving at each independently projected foot.
    feet = (
        (-133.816, -346.405, 0.392),
        (-133.644, -349.409, 0.361),
        (-133.537, -350.954, 0.344),
        (-133.566, -352.757, 0.334),
        (-133.306, -356.078, 0.271),
        (-133.088, -358.056, 0.229),
    )
    sides = 16 if detail else 10
    for east, north, rise in feet:
        foot = z + rise
        mesh.cylinder(east, north, foot + 0.045, 0.17, 0.13, colors['stone'], sides)
        mesh.ellipsoid(
            east,
            north,
            foot + 0.24,
            0.17,
            0.17,
            0.17,
            colors['stone'],
            sides,
            8 if detail else 5,
        )


def hall_side(mesh, colors, x, y, z, sign, detail):
    s = Elevation(mesh, colors, x + sign * 39.54, y, z, sign)
    _main_screen(s, detail)
    level = 5.10
    lo, hi = (-31.4, 23.5) if sign < 0 else (-29.8, 29.8)
    lower, upper = -16.7, 7.2
    if sign > 0:
        s.panel(lo, hi, level - 0.48, level, -0.10, 2.88, 'gymCladding')
    else:
        # Extrude a single deck so the outer landing and gallery share their top.
        west_apron(mesh, colors, z)
        _west_door_bollards(mesh, colors, z, detail)
        outline = [
            (lo, -0.10),
            (hi, -0.10),
            (hi, 2.88),
            (upper, 2.88),
            (upper, 6.64),
            (lower, 6.64),
            (lower, 2.88),
            (lo, 2.88),
        ]
        top = [(s.wall - d, y + u, z + level) for u, d in outline]
        bottom = [(a, b, c - 0.48) for a, b, c in top]
        mesh.face(top, colors['gymCladding'])
        mesh.face(bottom[::-1], colors['gymCladding'])
        for i in range(len(top)):
            j = (i + 1) % len(top)
            mesh.face([bottom[i], bottom[j], top[j], top[i]], colors['gymCladding'])
    for i in range(1, 7):
        u = lo + (hi - lo) * i / 7
        if sign < 0 and i == 3:
            # Embed 12 cm in the south jamb, clear of the stair by 5 cm.
            u = -9.10
        s.panel(u - 0.40, u + 0.40, -0.52, level - 0.45, 1.67, 2.48, 'gymCladding')
    if sign > 0:
        # The planted fence and trees conceal the lower east approach.
        s.panel(lo, hi, level, level + 0.70, 2.58, 2.88, 'gymCladding')
        return
    for a, b, front in ((lo, lower, 2.88), (lower, upper, 6.64), (upper, hi, 2.88)):
        s.panel(a, b, level, level + 0.92, front - 0.24, front, 'gymCladding')
        if detail:
            s.panel(
                a, b, level + 0.96, level + 1.04, front - 0.18, front - 0.08, 'metal'
            )
    # The central sheltered entrance is open in front, between two display windows.
    for a, b in ((lower, -8.65), (-0.80, upper)):
        for start, end in ((a, a + 1.12), (b - 1.12, b)):
            s.panel(start, end, -0.52, level - 0.48, 5.87, 6.63, 'gymCladding')
        left, right = a + 1.12, b - 1.12
        s.panel(left, right, -0.52, 0.82, 5.87, 6.63, 'gymCladding')
        s.panel(left, right, 3.26, level - 0.48, 5.87, 6.63, 'gymCladding')
        s.glazing(left, right, 0.82, 3.26, 6.12, detail, 4)
        if detail:
            s.panel(left, right, 2.61, 2.70, 6.12, 6.29, 'metal')
            s.panel(left, right, 0.79, 0.89, 6.08, 6.77, 'metal')
    for u in (-8.65, -0.80):
        s.panel(u - 0.17, u + 0.17, 0.33, 4.62, 0, 5.91, 'gymCladding')
    s.panel(-8.65, -0.80, 3.43, 4.62, 0, 0.91, 'gymCladding')
    for i in range(3):
        s.panel(
            -8.65, -0.80, -0.46, 0.09 + i * 0.12, -0.14, 6.55 - i * 0.34, 'paleRoof'
        )
    s.glazing(-8.5, -0.95, 0.33, 3.43, 0.35, detail, 6)
    s.panel(-8.5, -0.95, 2.64, 2.74, 0.34, 0.51, 'metal')
    if detail:
        for u in (-7.24, -4.725, -2.21):
            for side in (-1, 1):
                handle = u + side * 0.13
                s.panel(
                    handle - 0.03, handle + 0.03, 1.11, 1.92, 0.34, 0.55, 'paleRoof'
                )
    # Surveyed terrain is 0.41 m higher at the northern toe.
    _flight(s, -28.65, lower, -0.16, level, detail)
    _flight(s, 19.20, upper, 0.26, level, detail)


def pool_sides(mesh, colors, x, y, z, detail):
    s = Elevation(mesh, colors, x - 20.65, y, z, -1)
    # Five ground-level glazed bays. A solid return with vertical reveals
    # meets the main hall at the south end (negative Y).
    s.panel(-31.32, 31.32, -0.50, 11.97, -0.03, 0.19, 'gymCladding')
    for a, b in ((-27.8, -27.45), (-23.7, -23.35), (-19.8, -19.45)):
        s.panel(a, b, 0.55, 11.48, 0.18, 0.26, 'gymSpandrel')
    left, right = -17.45, 24.05
    s.glazing(left, right, 0.48, 10.85, 0.30, detail, 25)
    for i in range(6):
        u = left + (right - left) * i / 5
        s.panel(u - 0.42, u + 0.42, 0.41, 11.75, 0.18, 1.02, 'gymCladding')
    if detail:
        for h in (3.63, 7.16):
            s.panel(left, right, h, h + 0.06, 0.30, 0.36, 'gymSpandrel')
    for i in range(3):
        s.panel(
            left - 0.34,
            right + 0.34,
            -0.52,
            0.29 + 0.12 * i,
            -0.05,
            1.88 - 0.32 * i,
            'paleRoof',
        )
    # The north wall faces the underpass, with three narrow openings west of the glass.
    n = Elevation(mesh, colors, y + 31.25, x, z, 1, north=True)
    n.panel(-20.64, 20.64, -0.50, 11.99, -0.03, 0.19, 'gymCladding')
    n.glazing(-3.8, 13.1, 0.81, 10.78, 0.30, detail, 12)
    for u in (-3.8, 1.83, 7.46, 13.1):
        n.panel(u - 0.39, u + 0.39, 0.74, 11.46, 0.16, 1.03, 'gymCladding')
    for h in (3.63, 7.16):
        n.panel(-3.8, 13.1, h, h + 0.11, 0.30, 0.49, 'metal')
    for u in (-17.3, -13.5, -9.7):
        for edge in (u - 0.66, u + 0.66):
            n.panel(edge - 0.06, edge + 0.06, 0.9, 10.37, 0.19, 0.49, 'gymCladding')
        for h0, h1, finish in (
            (0.90, 2.49, 'gymSpandrel'),
            (3.70, 6.17, 'gymSidePane'),
            (6.17, 7.62, 'gymSpandrel'),
            (8.54, 10.37, 'gymSidePane'),
        ):
            if detail:
                n.panel(u - 0.60, u + 0.60, h0 - 0.09, h0, 0.19, 0.54, 'metal')
            n.panel(u - 0.60, u + 0.60, h0, h1, 0.18, 0.27, finish)
