"""International residence and academic podium, independently editable.

Official exterior photos (gjxy.gxu.edu.cn facilities gallery, Siyuan guide) and
2019-03-05 Baidu street views from the south (stations 9, 24, 25, 27), the east
(stations 63, 95, 96, 97) and the west (68, 107). The mapped footprint is the podium.

Measured: the south facade composition and its end at x = 12.5, the storey
pitch (about 3.0 m) and the number of balcony rows; the east elevation as three
parts - the south-east balcony stack (pier and two bays), a taller plain wall
with two window columns and a balcony stack under an open frame; the open
frames about 4 m above the main roof, the short wing's roof about 2 m above it
and the north end wall about 2 m above the frames; the north face with twelve
openings in four groups of three, a wider pier between groups under each frame
post, and a glazed corner bay; the short wing's west face with three openings,
the broad loggia between it and the inner corner, and the north end wall with
its recessed slot.

Estimated: the tower storey height is rounded to 3.0 m and the catalog height
of 79.2 m is kept as the main roof (22 rows above the four-storey podium); the
plan positions of the east faces; the short wing's width and depth (the two
photographs disagree by about a metre); the heights of the short wing's roof
and of the north end wall; the roof plant, service panels, screen spacing and
loggia depths. The south frame and intermediate piers follow the upward
view at 11 degrees, station 09007200121903051023042079B. The east panoramas disagree with
each other on the slab direction of the south-east stack, so only its extent
and height are used. The gallery photograph from the north-west is a long-lens
view: its row pitch is the ruler, and that ruler makes the north face 45 to 50 m
long, depending on the viewing angle, while the mapped outline and the south
facade (about 45 m) leave 33 m for it. The two cannot both hold, so the plan
keeps 33 m and the opening rhythm of the photograph instead.
"""

import math

from geometry import Mesh, material
from library import outline_edges
from south_gate import inscription

FLOOR = 3.3
PODIUM = 4 * FLOOR
# Tower storeys: 22 rows of 3.0 m above the podium. The long wing and the
# south-east face stop at the catalog height; the short wing's roof and the
# open frames stand a little higher and the north end wall highest.
STOREY = 3.0
ROWS = 22
BODY = PODIUM + ROWS * STOREY  # 79.2 main roof
WING = BODY + 2.0  # 81.2 short wing
FRAME = BODY + 4.2  # 83.4 open frames
TALL = BODY + 4.8  # 84.0 taller east block
TOP = BODY + 6.6  # 85.8 north end wall
BLOCK = 22.0
# Local frame of scripts/architecture_data.py: +x runs ENE along the south edge.
# The tower follows the podium's south edge to x = 12.5 and its chamfer to
# (16.93, -12.6); the taller block and the short wing return north from there.
SX0, SY0, SY1 = -31.8, -24.7, -9.7
INNER = (1.2, -9.7)
SE0, SE1 = (12.5, -24.7), (16.93, -12.6)
TY0, TY1, TX0, TX1 = -12.6, -2.6, 8.0, 16.6
NX1, WY0, WY1 = 14.9, -2.6, 5.6
WX1 = -25.9
BY1 = 10.0


def finish(C, name, color, rough, metal=0.0):
    if name not in C:
        v = [int(color[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        C[name] = material(
            name,
            tuple(
                ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in v
            ),
            rough,
            metal,
        )
    return C[name]


def international_residence(l, b, z, C, detail):
    m = Mesh()
    e = b['architecture']
    body, balconies, rails, glazing, fins, roof, entrance, blocks = (
        Mesh() for _ in range(8)
    )
    white = finish(C, 'residenceWhite', '#dcd9d2', 0.82)
    band = finish(C, 'residenceBand', '#d0c8bb', 0.85)
    frame = finish(C, 'residenceTerracotta', '#b58d83', 0.78)
    recess = finish(C, 'residenceRecess', '#414d57', 0.4, 0.1)
    joint = finish(C, 'residenceJoint', '#b3aea5', 0.9)
    fin = finish(C, 'residenceFin', '#63463f', 0.8)
    podium = C['residencePodium']
    trim = C['white']
    glass = C['residenceGlass']
    dark = C['libraryMullion']
    rows = range(ROWS)
    # Trim on glazing uses single outward faces. Slabs, side walls, rails and
    # projecting frames retain depth even at grazing angles.
    joinery = Mesh()
    reflection = finish(C, 'residenceSky', '#98b1ca', 0.23, 0.19)
    panel = finish(C, 'residenceSpandrel', '#695052', 0.77)
    stone = finish(C, 'residencePodiumStone', '#504f55', 0.64)
    aluminium = finish(C, 'residenceAluminium', '#adaeaf', 0.39, 0.37)
    shaded = finish(C, 'residenceLoggia', '#383136', 0.69)
    guard = finish(C, 'residenceGuard', '#76808f', 0.31, 0.2)
    if 'collegeBlackGranite' not in C:
        C['collegeBlackGranite'] = material(
            'collegeBlackGranite', (0.032, 0.040, 0.043), 0.29, 0.13
        )
    steel = C['collegeBlackGranite']

    def base(i):
        return PODIUM + i * STOREY

    def face(ox, oy, dx, dy):
        """Wall walked with the interior on the left, t along it, out toward the street."""
        angle = math.atan2(dy, dx)

        def put(target, t, out, zz, w, d, hh, mat):
            x = ox + dx * t + dy * out
            y = oy + dy * t - dx * out
            if target is joinery:
                target.face(
                    [
                        (x + dx * u * w / 2, y + dy * u * w / 2, z + zz + v * hh / 2)
                        for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))
                    ],
                    mat,
                )
            else:
                target.box(x, y, z + zz, w, d, hh, mat, angle)

        return put

    def window(put, t, out, bottom, width, height, panes, tint):
        mid = bottom + height / 2
        put(glazing, t, out, mid, width, 0.07, height, tint)
        if detail:
            for j in range(panes + 1):
                put(
                    joinery,
                    t + width * (j / panes - 0.5),
                    out + 0.046,
                    mid,
                    0.061,
                    0,
                    height,
                    steel,
                )
            for h in (0, height * 0.73, height):
                put(joinery, t, out + 0.052, bottom + h, width + 0.06, 0, 0.062, steel)
            put(
                glazing,
                t,
                out + 0.062,
                bottom - 0.071,
                width + 0.14,
                0.19,
                0.11,
                aluminium,
            )

    def balcony_grid(put, t0, t1, bays, *, wide=(), south=False, depth=1.06, first=0):
        """Full-depth returns and decks. Wider piers continue up to the crown."""
        bay = (t1 - t0) / bays
        span = t1 - t0
        center = (t1 + t0) / 2
        # The short wing has narrow, projecting blades between the openings.
        piers = [
            0.32 if j in (0, bays) else 0.78 if j in wide else 0.22
            for j in range(bays + 1)
        ]
        for j, w in enumerate(piers):
            t = t0 + j * bay
            if j == 0:
                t += w / 2
            if j == bays:
                t -= w / 2
            put(
                balconies,
                t,
                depth / 2,
                (base(first) + BODY) / 2,
                w,
                depth + 0.025,
                BODY - base(first),
                frame,
            )
        for i in range(first, ROWS + 1):
            floor = base(i)
            put(
                balconies,
                center,
                depth / 2,
                floor + 0.28,
                span,
                depth + 0.06,
                0.56,
                frame,
            )
            if detail:
                put(
                    balconies,
                    center,
                    depth - 0.13,
                    floor - 0.048,
                    span - 0.08,
                    0.28,
                    0.096,
                    panel,
                )
            if i == ROWS:
                break
            put(glazing, center, 0.041, floor + 1.78, span - 0.4, 0.07, 2.44, shaded)
            for j in range(bays):
                left = t0 + j * bay + piers[j] * (1 if j == 0 else 0.5)
                right = (
                    t0 + (j + 1) * bay - piers[j + 1] * (1 if j == bays - 1 else 0.5)
                )
                t = (left + right) / 2
                w = right - left
                # The smoked panels end short of the metal handrail. Keep the
                # reveal behind it visible rather than filling the whole opening.
                put(rails, t, depth - 0.125, floor + 0.985, w, 0.05, 0.85, guard)
                if not detail:
                    continue
                put(rails, t, depth - 0.11, floor + 1.54, w, 0.083, 0.055, aluminium)
                tone = (dark, recess, guard, recess, dark)[(j * 7 + i * 3 + i // 4) % 5]
                put(joinery, t, 0.085, floor + 1.62, w * 0.78, 0, 2.10, tone)
                put(joinery, t, 0.093, floor + 1.62, 0.058, 0, 2.10, steel)
                put(joinery, t, 0.097, floor + 2.26, w * 0.78, 0, 0.064, steel)
                for k in (-1, 0, 1):
                    put(
                        joinery,
                        t + k * (w / 2 - 0.044),
                        depth - 0.087,
                        floor + 1.05,
                        0.042,
                        0,
                        0.98,
                        aluminium,
                    )
                put(
                    joinery,
                    t + w * 0.23,
                    depth - 0.094,
                    floor + 1.018,
                    w * 0.4,
                    0,
                    0.78,
                    (glass, guard, guard, dark, guard, reflection, guard)[
                        (j * 3 + i * 5 + i // 3) % 7
                    ],
                )
                if south and (i * 7 + j * 3) % 11 not in (4, 9):
                    # Pale service panels sit behind the rail in the street view.
                    side = 1 if j % 2 else -1
                    put(
                        balconies,
                        t + side * w * 0.29,
                        0.34,
                        floor + 1.97,
                        0.43,
                        0.41,
                        0.55,
                        joint,
                    )
                    put(
                        joinery,
                        t + side * w * 0.29,
                        0.56,
                        floor + 1.97,
                        0.32,
                        0,
                        0.35,
                        dark,
                    )

    def crown(put, t0, t1, posts, base=BODY):
        """Open roof beam, set above the terrace guard and its two fine rails."""
        center = (t0 + t1) / 2
        span = t1 - t0
        put(roof, center, 0.42, FRAME - 0.68, span, 1.04, 1.36, white)
        for t in posts:
            put(
                roof,
                t,
                0.38,
                (base + FRAME - 1.36) / 2,
                0.69,
                0.82,
                FRAME - 1.36 - base,
                frame,
            )
        if detail:
            put(roof, center, 0.42, FRAME + 0.045, span + 0.04, 1.14, 0.09, trim)
            for h in (0.94, 1.33):
                put(roof, center, 0.82, base + h, span, 0.05, 0.046, aluminium)
            n = math.ceil(span / 2.6)
            for j in range(n + 1):
                put(
                    roof,
                    t0 + j * span / n,
                    0.82,
                    base + 0.68,
                    0.046,
                    0.05,
                    1.36,
                    aluminium,
                )

    def top_band(put, t0, t1):
        put(balconies, (t0 + t1) / 2, 0.46, BODY + 1.24, t1 - t0, 0.94, 1.52, frame)

    def screen(put, start, end, top, *, south=False, west=False):
        """Dark picture frame, glazed ground storey and suspended sun screens."""
        lobby = west and top == PODIUM
        width = end - start
        center = (start + end) / 2
        edge = 1.45 if west else 0.78
        clear = width - 2 * edge
        head = top - 1.65
        bottom = 5.1 if west else 4.65
        put(fins, center, 0.54, top - 0.82, width, 1.14, 1.64, stone)
        if not lobby:
            put(fins, center, 0.38, 0.38, width, 0.84, 0.76, stone)
        put(
            fins,
            center,
            0.47,
            bottom - 0.24,
            width,
            1.18,
            0.48,
            white if not south else panel,
        )
        for sign in (-1, 1):
            t = center + sign * (width - edge) / 2
            put(blocks, t, 0.54, top / 2, edge, 1.18, top, stone)
            if detail and west:
                put(glazing, t, 1.18, top * 0.55, 0.58, 0.12, top * 0.65, recess)
                for j in range(1, 5):
                    put(
                        joinery,
                        t,
                        1.252,
                        top * (0.18 + 0.14 * j),
                        0.6,
                        0,
                        0.10,
                        aluminium,
                    )
        if not lobby:
            put(
                glazing,
                center,
                0.13,
                bottom / 2 + 0.22,
                clear,
                0.21,
                bottom - 0.48,
                recess,
            )
        floors = 5 if top == BLOCK else 3
        pitch = (head - bottom) / floors
        for j in range(floors):
            put(
                glazing,
                center,
                0.145,
                bottom + (j + 0.5) * pitch,
                width - 0.44 if west else clear,
                0.23,
                pitch - 0.28,
                dark if not south else shaded,
            )
        groups = max(1, round(clear / 6.6))
        bay = clear / groups
        for j in range(groups):
            t = start + edge + (j + 0.5) * bay
            if not lobby and not (south and abs(t + WX1 - 7) < 7.6):
                put(fins, t, 0.51, bottom / 2, 0.54, 1.16, bottom, steel)
            if detail:
                for k in range(4):
                    xx = t + bay * (k / 4 - 0.5)
                    if not lobby:
                        put(
                            joinery,
                            xx,
                            0.272,
                            bottom / 2 + 0.2,
                            0.084,
                            0,
                            bottom - 0.62,
                            steel,
                        )
                    put(
                        joinery,
                        xx,
                        0.273,
                        (head + bottom) / 2,
                        0.081,
                        0,
                        head - bottom,
                        steel,
                    )
                if not lobby:
                    put(joinery, t, 0.282, 3.41, bay, 0, 0.102, steel)
            count = 7 if lobby else 6 if south else 5
            for k in range(count):
                xx = t + bay * ((k + 0.5) / count - 0.5)
                if not south and k in (count // 2 - 1, count // 2):
                    continue
                put(
                    fins,
                    xx,
                    0.89,
                    (bottom + head) / 2,
                    0.19,
                    1.17,
                    head - bottom,
                    fin if south else podium,
                )
                if detail:
                    put(
                        fins,
                        xx,
                        1.49,
                        (bottom + head) / 2,
                        0.095,
                        0.085,
                        head - bottom,
                        panel if south else aluminium,
                    )
            if not south:
                # Paired louvre cassettes alternate with narrow projecting fins.
                xx = t - 0.5 * bay / count
                w = 1.9 * bay / count
                put(fins, xx, 0.78, (bottom + head) / 2, w, 0.48, head - bottom, stone)
                if lobby:
                    put(fins, xx, 1.06, (bottom + head) / 2, w, 0.22, 0.43, steel)
                if detail:
                    for sign in (-1, 1):
                        put(
                            fins,
                            xx + sign * w / 2,
                            1.12,
                            (bottom + head) / 2,
                            0.092,
                            0.38,
                            head - bottom,
                            aluminium,
                        )
                    for k in range(floors):
                        y0 = bottom + k * pitch
                        put(fins, xx, 1.13, y0 + 0.09, w, 0.36, 0.15, aluminium)
                        for r in range(1, 13):
                            level = y0 + r * pitch / 13
                            if lobby and abs(level - (bottom + head) / 2) < 0.25:
                                continue
                            put(
                                joinery,
                                xx,
                                1.056,
                                level,
                                w - 0.1,
                                0,
                                0.082,
                                podium,
                            )
        if detail:
            for j in range(1, floors):
                put(fins, center, 0.33, bottom + j * pitch, clear, 0.32, 0.23, steel)
            for j in range(1, int(top / 0.82)):
                for sign in (-1, 1):
                    t = center + sign * (width - edge) / 2
                    put(
                        joinery,
                        t,
                        1.145,
                        j * 0.82,
                        edge,
                        0,
                        0.023,
                        podium,
                    )
            put(fins, center, 0.56, top + 0.055, width, 1.27, 0.11, podium)

    entry_y = 8.4
    west = face(SX0, entry_y, 0, -1)
    for part in e['parts']:
        h = part['height']
        low = h < 20
        body.extrude(
            part['polygons'],
            part['triangles'],
            z if low else z + PODIUM,
            h if low else h - PODIUM,
            stone if low else white,
            C['paleRoof'],
        )
        if low:
            # The podium outline is clockwise. Reverse it for the facade frame.
            for a, bb, ln, _, nx, ny in outline_edges(part):
                put = face(*bb, (a[0] - bb[0]) / ln, (a[1] - bb[1]) / ln)
                if nx < -0.9:
                    # The low screen spans the entrance. The raised frame returns
                    # over it, with an exposed staircase between the two fronts.
                    screen(west, -11.95, 11.95, PODIUM, west=True)
                    screen(west, 17.85, entry_y - a[1], BLOCK, west=True)
                    end = bb[1] - entry_y - 11.95
                    put(blocks, end / 2, 0.55, PODIUM / 2, end, 1.16, PODIUM, stone)
                elif ny < -0.9:
                    # The college block returns south as a dark stone end wall.
                    edge = WX1 - bb[0]
                    put(fins, edge / 2, 0.46, BLOCK / 2, edge, 1.01, BLOCK, stone)
                    for i in (1, 2, 3, 4):
                        window(put, edge - 1.03, 1.025, FLOOR * i, 0.96, 2.58, 2, dark)
                    screen(put, edge, ln, PODIUM, south=True)
                else:
                    screen(put, 0, ln, PODIUM)

    # Dark college block on Gujiang Road, as wide as the white band above it and
    # about 35 m long. Its exposed east and north faces carry two glazing strips.
    blocks.box(
        (SX0 + WX1) / 2,
        (SY0 - 0.25 + BY1) / 2,
        z + (PODIUM + BLOCK) / 2,
        WX1 - SX0,
        BY1 - SY0 + 0.25,
        BLOCK - PODIUM,
        stone,
    )
    east = face(WX1, SY1, 0, 1)
    north = face(WX1, BY1, -1, 0)
    for f in (4, 5):
        for put, span in ((east, BY1 - SY1), (north, WX1 - SX0)):
            window(
                put,
                span / 2,
                0.10,
                0.35 + f * FLOOR,
                span - 0.4,
                2.6,
                round(span / 1.35),
                glass,
            )
    blocks.box(
        (SX0 + WX1) / 2,
        (SY0 + BY1) / 2,
        z + BLOCK + 0.09,
        WX1 - SX0 + 0.14,
        BY1 - SY0 + 0.18,
        0.18,
        stone,
    )

    # South station 24, pitched up: three wide posts carry the open beam.
    # Between them the ten smaller openings read as 2 + 3 + 3 + 2.
    S = face(SX0, SY0, 1, 0)
    S(body, 7.62, 0.48, (PODIUM + BODY) / 2, 1.04, 1.04, BODY - PODIUM, white)
    S(body, 34.36, 0.48, (PODIUM + BODY) / 2, 0.88, 1.04, BODY - PODIUM, white)
    S(body, 40.60, 0.04, (PODIUM + FRAME) / 2, 7.4, 0.13, FRAME - PODIUM, band)
    S(body, 2.935, 0.02, (BLOCK + FRAME) / 2, 5.87, 0.12, FRAME - BLOCK, white)
    balcony_grid(S, 8.14, 33.92, 10, wide=(2, 5, 8), south=True)
    balcony_grid(S, 5.87, 7.10, 1, depth=0.81)
    balcony_grid(S, 34.8, 36.9, 1, depth=0.88)
    crown(S, -0.94, 36.9, [13.30, 21.03, 28.76])
    # The beam dies into two solid returns above the roof terrace.
    S(roof, 2.935, -0.48, (BODY + FRAME) / 2, 5.87, 1.11, FRAME - BODY, white)
    S(roof, 40.6, -1.55, (BODY + FRAME) / 2, 7.4, 3.2, FRAME - BODY, band)
    S(roof, 40.6, -1.52, FRAME + 0.065, 7.59, 3.4, 0.13, white)
    for i in rows:
        window(
            S,
            38.65,
            0.17,
            base(i) + 0.48,
            2.89,
            2.05,
            4,
            reflection if i % 5 else glass,
        )
        window(S, 43.52, 0.17, base(i) + 0.54, 0.84, 1.86, 1, glass)
    window(S, 38.65, 0.17, BODY + 1.45, 2.55, 1.18, 4, reflection)

    SE = face(SE0[0], SE0[1], 0.34381, 0.93906)
    SE(body, 1.5, 0.10, (PODIUM + BODY) / 2, 3, 0.30, BODY - PODIUM, white)
    SE(body, 12, 0.03, (PODIUM + BODY) / 2, 1.77, 0.06, BODY - PODIUM, band)
    balcony_grid(SE, 3, 11.1, 2)
    MW = face(SE1[0], SE1[1], -0.033, 0.9995)
    MW(body, 5, 0.03, (PODIUM + TALL) / 2, 10, 0.06, TALL - PODIUM, band)
    for i in range(ROWS + 1):
        for t in (3, 7):
            window(MW, t, 0.12, base(i) + 0.54, 1.2, 2.12, 2, glass)

    NE = face(NX1, WY0, 0, 1)
    balcony_grid(NE, 0, 6.8, 2)
    top_band(NE, 0, 6.8)
    crown(NE, 0, 8.2, [0.4, 3.4, 6.4, 7.8], base=WING)

    NN = face(NX1, WY1, -1, 0)
    balcony_grid(NN, 7.2, 9.6, 1, depth=0.89)
    NN(glazing, 8.4, 0.05, BODY + 1.22, 1.9, 0.08, 1.56, recess)
    for t, w in ((3.6, 7.2), (11.65, 4.1)):
        NN(body, t, 0.44, (PODIUM + TOP) / 2, w, 0.96, TOP - PODIUM, white)
    NN(roof, 8.4, 0.44, TOP - 0.73, 2.4, 0.96, 1.46, white)

    NW = face(INNER[0], WY1, 0, -1)
    balcony_grid(NW, 0, 7.6, 3, depth=1.19)
    top_band(NW, 0, 7.6)
    crown(NW, 0, 8.2, [0.4, 3.8, 7.8], base=WING)

    TW = face(INNER[0], TY1, 0, -1)
    # The inner bay has a bright recessed central return between two doors.
    balcony_grid(TW, 0, 6.15, 3, depth=0.91)
    for i in rows:
        TW(balconies, 3.075, 0.16, base(i) + 1.78, 1.73, 0.12, 2.44, band)
        TW(balconies, 3.075, 0.46, base(i) + 2.78, 1.76, 0.68, 0.22, white)
        if detail:
            for t in (2.26, 3.89):
                TW(joinery, t, 0.231, base(i) + 1.78, 0.075, 0, 2.44, trim)
    N = face(INNER[0], INNER[1], -1, 0)
    balcony_grid(N, 0.91, 29.6, 12, wide=(3, 6, 9))
    crown(N, 3.24, 33.94, [3.62, 8.08, 15.25, 22.42, 29.3])

    # The glazed oriel wraps the west corner. A slim balcony separates
    # its return from the tall, nearly blank tile wall (gallery photos 2, 4).
    W = face(SX0, SY1, 0, -1)
    # The raised podium masks the three lowest rows at this corner.
    corner_start = round((BLOCK - PODIUM) / STOREY)
    balcony_grid(W, 3.7, 5.77, 1, depth=0.96, first=corner_start)
    crown(W, 0.11, 14.89, [5.77])
    W(roof, 10.385, -0.42, (BODY + FRAME) / 2, 9.23, 0.86, FRAME - BODY, white)
    for put, t0, t1 in ((N, 29.6, 33.98), (W, -0.97, 3.7)):
        put(
            blocks,
            (t0 + t1) / 2,
            0.49,
            (base(corner_start) + BLOCK) / 2,
            t1 - t0,
            1.03,
            base(corner_start) - BLOCK,
            stone,
        )
        for i in range(corner_start, ROWS):
            t = (t0 + t1) / 2
            width = t1 - t0
            put(balconies, t, 0.49, base(i) + 0.28, width, 1.036, 0.56, frame)
            put(glazing, t, 0.928, base(i) + 1.78, width, 0.094, 2.44, reflection)
            if detail:
                for f in (0, 0.19, 0.42, 0.81, 1):
                    put(
                        joinery,
                        t0 + f * width,
                        0.987,
                        base(i) + 1.78,
                        0.07,
                        0,
                        2.44,
                        steel,
                    )
                put(joinery, t, 0.994, base(i) + 2.35, width, 0, 0.061, steel)
        put(roof, (t0 + t1) / 2, 0.49, BODY + 0.28, t1 - t0, 1.014, 0.56, frame)
    glazing.box(
        SX0 - 0.95,
        SY1 + 0.95,
        z + (base(corner_start) + BODY) / 2,
        0.13,
        0.13,
        BODY - base(corner_start),
        steel,
    )

    # Parapets stop 0.6 m above each roof slab; the open frames stand about
    # 4 m above the main roof and the north end wall about 2 m above them.
    for put, t0, t1, top in [
        (S, 0.0, 44.3, BODY),
        (SE, 0.0, 12.885, BODY),
        (N, 0.0, 33.0, BODY),
        (W, 0.0, 15.0, BODY),
        (TW, 0.0, 7.1, BODY),
        (NE, 0.0, 8.2, WING),
        (NN, 0.0, 13.7, WING),
        (NW, 0.0, 8.2, WING),
        (MW, 0.0, 10.0, TALL - 0.6),
        (face(TX1, TY1, -1, 0), 0.0, TX1 - TX0, TALL - 0.6),
        (face(TX0, TY1, 0, -1), 0.0, TY1 - TY0, TALL - 0.6),
        (face(TX0, TY0, 1, 0), 0.0, SE1[0] - TX0, TALL - 0.6),
    ]:
        put(roof, (t0 + t1) / 2, 0.08, top + 0.3, t1 - t0, 0.35, 0.6, white)
        put(roof, (t0 + t1) / 2, 0.10, top + 0.66, t1 - t0 + 0.6, 0.8, 0.16, trim)

    if detail:
        for i in range(4, ROWS + 1):
            for put, t, w, out in [
                (S, 2.935, 5.87, 0.10),
                (S, 40.6, 7.4, 0.115),
                (SE, 1.5, 3.0, 0.26),
                (SE, 12.0, 1.77, 0.07),
                (MW, 5.0, 10.0, 0.07),
                (W, 10.385, 9.23, 0.01),
                (NN, 3.6, 7.2, 0.923),
                (NN, 11.65, 4.1, 0.923),
                (NE, 7.5, 1.4, 0.01),
            ]:
                put(fins, t, out, base(i), w, 0.04, 0.05, joint)
        for put, t, w, out in [
            (MW, 5.0, 10.0, 0.07),
            (NN, 3.6, 7.2, 0.923),
            (NN, 11.65, 4.1, 0.923),
            (face(TX0, TY0, 1, 0), (SE1[0] - TX0) / 2, SE1[0] - TX0, 0.03),
        ]:
            put(fins, t, out, BODY + 3.0, w, 0.04, 0.05, joint)

    # Short parapets follow the stepped podium. The raised college end and
    # the south tower already occupy parts of the west and south edges.
    for put, span in (
        (face(-31.77, 24.61, 1, 0), 47.51),
        (face(15.74, 24.61, 0, -1), 5.88),
        (face(15.74, 18.73, 1, 0), 20.46),
        (face(36.2, 18.73, 0, -1), 26.74),
        (face(36.2, -8.013, -0.71205, -0.70213), 23.7),
    ):
        put(roof, span / 2, 0.17, PODIUM + 0.31, span, 0.32, 0.62, stone)
        put(roof, span / 2, 0.17, PODIUM + 0.67, span + 0.08, 0.42, 0.10, podium)

    for xx, yy, w, d, top in [
        (-12.0, -15.8, 8, 6, BODY),
        (8.0, 1.5, 5, 5, WING),
    ]:
        roof.box(xx, yy, z + top + 1.0, w, d, 2, white)
        roof.box(xx, yy, z + top + 2.07, w + 0.22, d + 0.22, 0.14, band)
        if detail:
            for side in (-1, 1):
                vent = face(xx, yy + side * d / 2, -side, 0)
                vent(roof, 0, 0.04, top + 1.12, w - 0.9, 0.13, 1.17, recess)
                for j in range(6):
                    vent(
                        roof,
                        0,
                        0.16,
                        top + 0.63 + j * 0.19,
                        w - 0.86,
                        0.15,
                        0.075,
                        aluminium,
                    )
            for j in range(4):
                roof.box(
                    xx - w / 2 + 1 + j * (w - 2) / 3,
                    yy,
                    z + top + 2.15,
                    0.7,
                    3,
                    0.35,
                    C['metal'],
                )
    # South entrance position and width remain estimates. Keep the inherited
    # footprint and bring the top landing up to the actual door threshold.
    entry = face(7, SY0, 1, 0)
    entry(entrance, 0, 0.43, 2.88, 15, 0.22, 3.36, dark)
    entry(entrance, 0, 1.62, 0.6, 18.94, 2.68, 1.20, C['stone'])
    if detail:
        for j in range(-5, 6):
            entry(entrance, 1.48 * j, 0.61, 2.87, 0.096, 0.16, 3.34, steel)
        entry(entrance, 0, 0.63, 3.68, 15, 0.16, 0.13, steel)
        for t in (-0.16, 0.16):
            entry(entrance, t, 0.78, 2.31, 0.046, 0.083, 0.63, aluminium)
        entry(entrance, 0, 4.79, 4.52, 19.08, 0.16, 0.09, aluminium)
        entry(entrance, 0, 4.79, 5.06, 19.08, 0.16, 0.08, stone)
    entrance.box(7, -27, z + 4.8, 19, 5, 0.45, C['residencePodium'])
    for xx in [-1, 15]:
        entrance.box(xx, -27, z + 2.4, 0.38, 0.38, 4.8, trim)
    # Stop before the diagonal road edge. All six risers now meet the
    # same apron, with a level strip between the last tread and the road.
    for j in range(6):
        h = 1.2 - j * 0.2
        entrance.box(7, -27.66 - (j + 0.5) * 0.36, z + h / 2, 19, 0.36, h, C['stone'])
    # West, looking in from Gujiang Road. The 67° street panorama places
    # the two plaques a bay north of the exterior stair. Depths are estimates.
    college = Mesh()
    granite = finish(C, 'residenceStairGranite', '#a4a6aa', 0.82)
    plaque = finish(C, 'residencePlaque', '#b6cbcc', 0.38, 0.32)
    ink = finish(C, 'residenceLettering', '#15232b', 0.48)
    hedge = finish(C, 'residenceHedge', '#785a42', 0.95)
    foliage = finish(C, 'residenceHedgeTips', '#675c39', 0.96)

    # The three doors share a threshold. The street rises to the north,
    # so each full-width flight ends at a different apron elevation.
    landing = 1.44
    west(college, 0, 0.8, landing / 2, 21, 1.6, landing, granite)
    west(college, 0, 0.86, 4.57, 21, 1.72, 0.16, white)
    for bay in (-7, 0, 7):
        west(college, bay, 0.34, 2.96, 6.2, 0.16, 3.06, recess)
        for j in range(-2, 2):
            t = bay + (j + 0.5) * 1.5
            west(college, t, 0.44, 4.08, 1.48, 0.09, 0.82, dark)
            west(
                college,
                t,
                0.44,
                landing + 1.11,
                1.48,
                0.09,
                2.22,
                (dark, recess)[j % 2],
            )
        for j in range(-2, 3):
            west(college, bay + j * 1.5, 0.5, 2.96, 0.075, 0.14, 3.06, ink)
        west(college, bay, 0.52, 3.66, 6.06, 0.14, 0.09, ink)
        if detail:
            west(college, bay, 0.52, landing + 0.05, 6.05, 0.14, 0.11, steel)
            for side in (-1, 1):
                west(college, bay + side * 0.75, 0.6, 3.60, 0.38, 0.08, 0.04, aluminium)
                t = bay + side * 0.12
                west(college, t, 0.67, landing + 1.1, 0.033, 0.04, 0.73, aluminium)
                for level in (landing + 0.81, landing + 1.39):
                    west(college, t, 0.58, level, 0.03, 0.19, 0.035, aluminium)
        steps, run = {-7: (4, 0.32), 0: (5, 0.31), 7: (6, 0.29)}[bay]
        for i in range(steps):
            h = landing - 0.16 * i
            out = 1.6 + (i + 0.5) * run
            west(college, bay, out, h / 2, 6.06, run, h, granite)
            if detail:
                west(
                    college,
                    bay,
                    out + run / 2 - 0.04,
                    h - 0.009,
                    6.04,
                    0.028,
                    0.026,
                    podium,
                )

    def slope(t, width, near, far, high, low, depth, mat):
        """Shear a slab along the stair run, retaining vertical end cuts."""
        slab = Mesh()
        west(slab, t, (near + far) / 2, 0, width, far - near, depth, mat)
        slab.v = [
            (x, y, zz + high + (SX0 - x - near) * (low - high) / (far - near))
            for x, y, zz in slab.v
        ]
        college.extend(slab)

    # Close the stair ends against the two stone jambs.
    for t in (-10.26, 10.26):
        west(college, t, 0.99, 2.84, 0.48, 1.45, 3.53, steel)
        slope(t, 0.47, 1.7, 2.83, 1.61, 1.09, 0.41, steel)
        for i in range(4):
            h = landing - 0.16 * i
            west(college, t, 1.75 + 0.30 * i, h / 2, 0.46, 0.30, h, steel)

    # The July 2026 portrait shows sloping stone copings and reddish hedges.
    for t in (-3.5, 3.5):
        west(college, t, 1.01, 2.9, 0.98, 1.4, 3.56, steel)
        for i in range(5):
            h = landing + 0.22 - 0.16 * i
            west(college, t, 1.76 + 0.32 * i, h / 2, 0.94, 0.32, h, steel)
        slope(t, 0.96, 1.7, 3.22, 1.69, 0.99, 0.32, steel)
        for side in (-1, 1):
            slope(t + side * 0.39, 0.2, 1.7, 3.22, 1.87, 1.17, 0.08, stone)
        slope(t, 0.59, 1.7, 3.22, 1.88, 1.18, 0.14, hedge)
        if detail:
            for j in range(7):
                f = (j + 0.5) / 7
                college.ellipsoid(
                    SX0 - 1.7 - 1.52 * f,
                    entry_y - t,
                    z + 1.89 - 0.70 * f,
                    0.19,
                    0.31,
                    0.145,
                    foliage if j in (0, 3, 5) else hedge,
                    8,
                    4,
                )
            for i in range(1, 6):
                west(joinery, t, 1.715, 1.12 + i * 0.59, 0.97, 0, 0.014, stone)
        west(college, t, 1.75, 3.26, 0.81 if t < 0 else 0.48, 0.08, 2.38, plaque)

    if detail:
        # Looking east, the double plaque is on the viewer's left. The
        # horizontal dash in the school names runs vertically on these signs.
        for title, t, size in (
            ('广西大学中国—东盟金融合作学院', -3.7, 0.13),
            ('广西大学经济学院', -3.32, 0.255),
            ('中国—东盟经济学院', 3.5, 0.215),
        ):
            for i, char in enumerate(title):
                level = 3.26 + (0.5 - (i + 0.5) / len(title)) * 2.20
                if char == '—':
                    west(college, t, 1.80, level, 0.019, 0.024, size, ink)
                    continue
                glyph = inscription(char, 0, 0, 0, size, size, ink, False, flat=True)
                glyph.rotate_z(0, 0, -math.pi / 2)
                glyph.v = [
                    (x + SX0 - 1.802, y + entry_y - t, zz + z + level)
                    for x, y, zz in glyph.v
                ]
                college.extend(glyph)

    # An inset glazed return with terracotta landings separates the two
    # banks of screens. Keep the upper galleries inside the raised block.
    west(blocks, 8.125, 0.54, BLOCK - 0.82, 19.45, 1.14, 1.64, stone)
    if detail:
        west(blocks, 8.125, 0.56, BLOCK + 0.055, 19.45, 1.27, 0.11, podium)
    for t in (-1.05, 4.4, 10.4, 17.35):
        west(blocks, t, 0.56, 16.8, 1.0, 1.15, 7.2, stone)
    for t, width in ((1.7, 4.5), (7.4, 5), (13.875, 5.95)):
        for h in (13.2, 16.78):
            window(west, t, 0.11, h + 0.28, width, 3.14, 4, dark)
            west(blocks, t, 0.64, h + 0.1, width, 1.2, 0.2, stone)
            west(glazing, t, 1.03, h + 0.71, width, 0.06, 0.98, glass)
            west(blocks, t, 1.03, h + 1.22, width, 0.09, 0.064, aluminium)
            if detail:
                for k in range(1, 4):
                    west(
                        blocks,
                        t + width * (k / 4 - 0.5),
                        1.03,
                        h + 0.7,
                        0.05,
                        0.1,
                        1,
                        steel,
                    )
    for h in (1.12, 5.1, 9.15):
        window(west, 14.9, 0.1, h + 0.12, 5.82, 3.78, 5, recess)
        west(blocks, 14.9, 0.73, h - 0.24, 5.9, 1.48, 0.48, frame)
        if h > 1.12:
            for side in (-1, 1):
                width = 1.55 if h == 5.1 else 2.95
                t = 14.9 + side * (2.95 - width / 2)
                west(blocks, t, 1.35, h + 0.37, width, 0.16, 0.74, frame)
                west(blocks, t, 1.35, h + 1.03, width, 0.06, 0.06, aluminium)
                for j in range(3):
                    west(
                        blocks,
                        t + (j - 1) * width * 0.47,
                        1.35,
                        h + 0.87,
                        0.04,
                        0.04,
                        0.3,
                        steel,
                    )
    west(blocks, 14.9, 0.71, 13, 5.9, 1.46, 0.4, frame)
    west(college, 14.9, 0.72, 0.32, 5.9, 1.44, 0.64, granite)
    # Keep the original run and upper landing. The regraded lane crosses
    # the foot at +1.01 to +1.13 m relative to the podium.
    foot = 1.24
    steps = 23
    run = 6.44 / steps
    rise = (5.1 - foot) / (steps - 1)
    slope(14.9, 2.77, 1.48, 7.92 - run, 5.1 - rise / 2, foot - rise / 2, rise, panel)
    for j in range(steps):
        depth = rise if j < steps - 1 else 0.30
        out = 1.48 + (j + 0.5) * run
        west(college, 14.9, out, 5.1 - j * rise - depth / 2, 2.8, run, depth, granite)
    for t in (13.55, 16.25):
        slope(t, 0.14, 1.48, 7.92, 5.1, foot, 0.36, stone)
        slope(t, 0.065, 1.48, 7.92, 6.06, foot + 0.96, 0.065, aluminium)
        posts = steps if detail else 6
        for j in range(posts + 1):
            f = j / posts
            west(
                college,
                t,
                1.48 + 6.44 * f,
                5.58 - (5.1 - foot) * f,
                0.04,
                0.04,
                0.96,
                steel,
            )
    if detail:
        m.add_part('11_窗框与百叶细部', joinery)
    m.add_part('09_鸪江路学院入口', college)
    for name, part in [
        ('01_地图裙楼与双翼', body),
        ('02_逐层凹阳台', balconies),
        ('03_阳台栏板与扶手', rails),
        ('04_玻璃与转角窗带', glazing),
        ('05_裙楼竖向遮阳板', fins),
        ('06_屋顶女儿墙与设备', roof),
        ('07_入口雨棚与台阶', entrance),
        ('10_鸪江路学院楼', blocks),
    ]:
        m.add_part(name, part)
    m.add_part(
        '08_入口标识',
        inscription(
            '留学生公寓', 7, -29.58, z + 4.8, 11, 0.52, trim, False, flat=not detail
        ),
    )
    m.rotate_z(0, 0, e['angle'])
    ox, oy = e['origin']
    m.v = [(x + ox, y + oy, zz) for x, y, zz in m.v]
    return m
