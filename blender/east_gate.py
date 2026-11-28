"""Xiuling Road east gate. Proportions follow the full elevation on p. 8 of
GXU's Siyuan guide and the 2018 inauguration close-up. Local street side is -Y.
"""

import math

from building_finishes import rgb
from geometry import Mesh, material, tile_material
from south_gate import cornice, raised_glyph, wordmark_glyphs

WIDTH = 22.0
HEIGHT = 9.6
DECK = 0.32
SOFFIT = 6.64


def arch(x, half, spring, rise, stone, trim, detail):
    """Circular segment through the two spring points and the crown."""
    mesh = Mesh()
    radius = (half * half + rise * rise) / (2 * rise)
    angle = 2 * math.atan(rise / half)
    segments = 32 if detail else 12

    def point(i, offset, y):
        theta = angle * (2 * i / segments - 1)
        return (
            x + (radius + offset) * math.sin(theta),
            y,
            spring + rise - radius + (radius + offset) * math.cos(theta),
        )

    # Stepped mouldings return into the vault, including at the spring line.
    profile = [(0, 1.18), (0, 1.24), (0.08, 1.26), (0.12, 1.22)]
    if detail:
        profile += [(0.16, 1.22), (0.19, 1.28), (0.25, 1.28)]
    profile.append((profile[-1][0] + 0.03, 1.18))

    for i in range(segments):
        a, b = [point(j, 0, -1.18) for j in (i, i + 1)]
        c, d = [point(j, 0, 1.18) for j in (i, i + 1)]
        mesh.face([a, c, d, b], stone)
        mesh.face([a, b, (b[0], b[1], SOFFIT), (a[0], a[1], SOFFIT)], stone)
        mesh.face([d, c, (c[0], c[1], SOFFIT), (d[0], d[1], SOFFIT)], stone)
        for side in (-1, 1):
            for (r, y), (s, v) in zip(profile, profile[1:]):
                quad = [
                    point(i, r, side * y),
                    point(i + 1, r, side * y),
                    point(i + 1, s, side * v),
                    point(i, s, side * v),
                ]
                mesh.face(quad if side == -1 else quad[::-1], trim)
    return mesh


def pilaster(x, stone, trim, detail):
    mesh = Mesh()
    # The fluted member is an engaged pilaster on the street face. Let the
    # rectangular masonry pier define the reveal and the campus side.
    back = -1.10

    def moulding(z, width, depth, height, mat):
        front = -depth / 2
        cornice(mesh, x, (front + back) / 2, z, width, back - front, height, mat)

    moulding(0.69, 1.93, 3.04, 0.84, stone)
    moulding(1.14, 1.88, 3.00, 0.15, trim)
    # Extrude the fluted face itself: light catches the sides of each hollow.
    half = 0.84
    profile = [(-half, -1.43)]
    if detail:
        for i in range(9):
            cx = (i - 4) * 0.169
            for j in range(7):
                t = math.pi * j / 6
                profile.append((cx - 0.062 * math.cos(t), -1.43 + 0.055 * math.sin(t)))
    profile += [(half, -1.43), (half, back), (-half, back)]
    for (u, y), (v, w) in zip(profile, profile[1:] + profile[:1]):
        mesh.face(
            [(x + u, y, 1.21), (x + v, w, 1.21), (x + v, w, 5.32), (x + u, y, 5.32)],
            stone,
        )
    moulding(5.39, 1.88, 3.04, 0.18, trim)
    # Splayed bell under two overlapping rows of carved leaves.
    rings = []
    for z, w, d in [(5.47, 1.68, 2.86), (5.95, 1.88, 2.98), (6.52, 2.16, 3.22)]:
        rings.append(
            [
                (x + sx * w / 2, -d / 2 if sy < 0 else back, z)
                for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]
        )
    for lower, upper in zip(rings, rings[1:]):
        for i in range(4):
            j = (i + 1) % 4
            mesh.face([lower[i], lower[j], upper[j], upper[i]], stone)
    if detail:
        for z, count, pitch, depth in [(5.48, 5, 0.35, 1.44), (5.99, 6, 0.35, 1.51)]:
            for i in range(count):
                cx = x + (i - (count - 1) / 2) * pitch
                # The raised midrib divides a cupped blade. Its broad lobed
                # edge rolls towards the viewer and down over the row below.
                blade = []
                for height, half_width, reach in [
                    (0.00, 0.032, 0.00),
                    (0.14, 0.089, 0.05),
                    (0.31, 0.141, 0.115),
                    (0.43, 0.166, 0.16),
                    (0.45, 0.169, 0.205),
                    (0.40, 0.154, 0.235),
                ]:
                    row = []
                    for j in range(9):
                        u = (j - 4) / 4
                        fold = 1 - abs(u)
                        lobe = 0.5 + 0.5 * math.cos(u * math.pi * 4)
                        row.append(
                            (
                                cx + u * half_width,
                                -depth
                                - reach
                                - (0.048 * fold + 0.024 * lobe) * height / 0.45,
                                z
                                + height
                                - u * u * height * 0.15
                                + (lobe - 0.5) * height * 0.13,
                            )
                        )
                    blade.append(row)
                for lower, upper in zip(blade, blade[1:]):
                    for j in range(len(lower) - 1):
                        mesh.face(
                            [lower[j], lower[j + 1], upper[j + 1], upper[j]], trim
                        )
        # A bead above each curled upper leaf catches the light under the abacus.
        for j in range(6):
            cx = x + (j - 2.5) * 0.35
            mesh.ellipsoid(cx, -1.68, 6.47, 0.087, 0.102, 0.073, trim, 10, 5)
    moulding(6.56, 2.25, 3.30, 0.16, trim)
    return mesh


def frieze(stone, trim, band, detail):
    mesh = Mesh()
    cornice(mesh, 0, 0, 6.83, WIDTH, 3.46, 0.38, stone)
    mesh.box(0, 0, 8.00, 21.64, 3.06, 1.96, stone)
    cornice(mesh, 0, 0, 9.05, 21.83, 3.27, 0.16, trim)
    cornice(mesh, 0, 0, 9.36, WIDTH, 3.46, 0.48, stone)
    mesh.box(0, -1.555, 8.06, 5.52, 0.07, 1.78, trim)
    if detail:
        # Parallel shallow-carved borders stop at the central inscription panel.
        for left, right in [(-10.82, -2.76), (2.76, 10.82)]:
            for bottom, top in [(7.17, 7.47), (8.65, 8.94)]:
                y = -1.541
                mesh.face(
                    [
                        (left, y, bottom),
                        (right, y, bottom),
                        (right, y, top),
                        (left, y, top),
                    ],
                    band,
                    [(0, 0), (25, 0), (25, 1), (0, 1)],
                )
                for z in (bottom, top):
                    mesh.box((left + right) / 2, y, z, right - left, 0.026, 0.020, trim)
    for sign in (-1, 1):
        for i in range(5):
            cx = sign * (3.46 + 1.58 * i)
            for dx, dz in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                # Four pointed petals around a raised stone boss.
                petal = [
                    (cx, -1.55, 8.02),
                    (cx + 0.10 * dx - 0.055 * dz, -1.54, 8.02 + 0.10 * dz + 0.055 * dx),
                    (cx + 0.17 * dx, -1.54, 8.02 + 0.17 * dz),
                    (cx + 0.10 * dx + 0.055 * dz, -1.54, 8.02 + 0.10 * dz - 0.055 * dx),
                ]
                peak = (cx + 0.09 * dx, -1.62, 8.02 + 0.09 * dz)
                for a, b in zip(petal, petal[1:] + petal[:1]):
                    mesh.face([b, a, peak], trim)
            if detail:
                mesh.ellipsoid(cx, -1.57, 8.02, 0.055, 0.08, 0.055, trim, 8, 4)
    return mesh


def walks(colors, detail):
    mesh = Mesh()
    for sign in (-1, 1):
        # The piers and rails sit on continuous raised side walks. Follow the
        # road's shallow rise towards campus; extend the bed below terrain.
        walk = Mesh()
        walk.box(
            sign * 7.27, 0, (DECK - 0.55) / 2, 6.99, 8.8, DECK + 0.55, colors['path']
        )
        x = sign * 3.88
        for y in (-4.2, -2.1, 0, 2.1, 4.2):
            walk.box(x, y, DECK + 0.055, 0.17, 0.18, 0.11, colors['drainStone'])
            walk.box(x, y, DECK + 0.46, 0.07, 0.07, 0.81, colors['white'])
        for z in [0.15, 0.78]:
            walk.box(x, 0, DECK + z, 0.048, 8.4, 0.045, colors['white'])
        if detail:
            for i in range(4):
                for j in range(1, 10):
                    y = -4.2 + (i + j / 10) * 2.1
                    walk.box(x, y, DECK + 0.46, 0.025, 0.025, 0.60, colors['white'])
        walk.v = [(u, y, z + 0.013 * y) for u, y, z in walk.v]
        mesh.extend(walk)
    return mesh


def street_wordmark(mat):
    # Xiuling Road has two small middle characters with independent baselines.
    # Glyph contours come from the same traced university lettering as the south gate.
    mesh = Mesh()
    layout = [
        (-1.645, 8.085, 0.77, 0.925),
        (-0.435, 7.970, 0.54, 0.515),
        (0.688, 7.994, 0.595, 0.54),
        (1.866, 8.100, 0.65, 0.79),
    ]
    for glyph, (x, z, width, height) in zip(wordmark_glyphs(), layout, strict=True):
        xs = [
            a
            for outline in glyph['outlines']
            for ring in outline['rings']
            for a, _ in ring
        ]
        raised_glyph(
            mesh, glyph, x, -1.594, z, width / (max(xs) - min(xs)), height, mat
        )
    return mesh


def east_gate(colors, detail):
    tile_material(
        colors, 'eastGateGranite', 'east-gate-granite.jpg', (0.58, 0.57, 0.53), 0.86
    )
    if detail:
        tile_material(
            colors,
            'eastGateCarvedBand',
            'east-gate-carved-band.png',
            (0.57, 0.55, 0.51),
            0.92,
        )
    if 'eastGateVermilion' not in colors:
        colors['eastGateVermilion'] = material(
            'eastGateVermilion', rgb('#b53831'), 0.63, 0.08
        )
    stone = colors['eastGateGranite']
    trim = colors['gateTrim']
    mesh = Mesh()
    for sign in (-1, 1):
        for inner, outer, shaft in [(3.96, 6.23, 5.365), (9.31, 10.76, 9.95)]:
            pier = pilaster(sign * shaft, stone, trim, detail)
            pier.box(
                sign * (inner + outer) / 2,
                0,
                (SOFFIT + 0.10) / 2,
                outer - inner,
                2.36,
                SOFFIT - 0.10,
                stone,
            )
            if detail:
                for edge, normal in [(inner, -1), (outer, 1)]:
                    # Hairline bed joints run along the tunnel returns, ending at the spring.
                    face = sign * (edge + normal * 0.004)
                    for z in (1.06, 1.92, 2.78, 3.64):
                        pier.box(face, 0, z, 0.012, 2.35, 0.012, colors['gateJoint'])
            mesh.add_part(f'石墩与槽柱_{sign * shaft:g}', pier)
    # The small vaults spring from shelves projecting beyond the lower jambs.
    seats = Mesh()
    for center in (-7.77, 7.77):
        for side in (-1, 1):
            x = center + side * (1.40 + 0.07)
            seats.box(x, 0, (SOFFIT + 4.41) / 2, 0.14, 2.36, SOFFIT - 4.41, stone)
            cornice(seats, center + side * 1.53, 0, 4.39, 0.39, 2.56, 0.14, trim)
    mesh.add_part('侧拱拱脚承托', seats)
    for x, half, spring, rise in [
        (0, 3.96, 5.07, 1.10),
        (-7.77, 1.40, 4.41, 1.09),
        (7.77, 1.40, 4.41, 1.09),
    ]:
        mesh.add_part(
            f'贯通拱券_{x:g}', arch(x, half, spring, rise, stone, trim, detail)
        )
    mesh.add_part(
        '通长门额与五对石花',
        frieze(stone, trim, colors.get('eastGateCarvedBand'), detail),
    )
    mesh.add_part('街侧手书校名', street_wordmark(colors['eastGateVermilion']))
    mesh.add_part('两侧步道与分隔栏_范围估算', walks(colors, detail))
    return mesh
