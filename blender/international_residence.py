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
the wide-window bay between it and the inner corner, and the north end wall with
its recessed slot.

Estimated: the tower storey height is rounded to 3.0 m and the catalog height
of 79.2 m is kept as the main roof (22 rows above the four-storey podium); the
plan positions of the east faces; the short wing's width and depth (the two
photographs disagree by about a metre); the heights of the short wing's roof
and of the north end wall; the roof plant. The east panoramas disagree with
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
    mid = 0.34 + (STOREY - 0.34) / 2

    def base(i):
        return PODIUM + i * STOREY

    def face(ox, oy, dx, dy):
        """Boxes along a wall walked with the building on the left."""
        angle = math.atan2(dy, dx)

        def put(target, t, out, zz, w, d, hh, mat):
            target.box(
                ox + dx * t + dy * out,
                oy + dy * t - dx * out,
                z + zz,
                w,
                d,
                hh,
                mat,
                angle,
            )

        return put

    def balcony_grid(put, t0, t1, bays):
        """Recessed balconies: terracotta frame, dark reveal, glass balustrade."""
        bay = (t1 - t0) / bays
        for i in rows:
            b = base(i)
            put(balconies, (t0 + t1) / 2, 0.16, b + 0.17, t1 - t0, 0.36, 0.34, frame)
            for j in range(1, bays):
                put(
                    balconies,
                    t0 + j * bay,
                    0.16,
                    b + STOREY / 2,
                    0.44,
                    0.36,
                    STOREY,
                    frame,
                )
            for j in range(bays):
                c = t0 + (j + 0.5) * bay
                w = bay - 0.44
                put(glazing, c, 0.02, b + mid, w, 0.06, STOREY - 0.34, recess)
                put(rails, c, 0.17, b + 0.865, w, 0.06, 1.05, glass)
                if detail:
                    put(rails, c, 0.21, b + 1.42, w, 0.09, 0.06, trim)
                    put(glazing, c, 0.07, b + mid, 0.06, 0.06, STOREY - 0.34, dark)

    def grouped_grid(put, t0, t1, groups, per_group):
        """Recessed openings in equal groups, a wider pier between groups."""
        balcony_grid(put, t0, t1, groups * per_group)
        span = (t1 - t0) / groups
        for g in range(1, groups):
            put(
                balconies,
                t0 + g * span,
                0.19,
                (PODIUM + BODY) / 2,
                0.9,
                0.42,
                BODY - PODIUM,
                frame,
            )

    def crown(put, t0, t1, posts, base=BODY):
        """Open white frame over a balcony grid, about 4 m above the main roof."""
        put(roof, (t0 + t1) / 2, -0.45, FRAME - 0.6, t1 - t0, 0.85, 1.2, trim)
        for t in posts:
            put(
                roof,
                t,
                -0.45,
                (base + FRAME - 1.2) / 2,
                0.75,
                0.75,
                FRAME - 1.2 - base,
                trim,
            )

    def top_band(put, t0, t1):
        """The short wing's roof stands 2 m above the last balcony row."""
        put(balconies, (t0 + t1) / 2, 0.16, BODY + 1.0, t1 - t0, 0.36, 2.0, frame)

    def base_band(put, t0, t1):
        put(
            balconies,
            (t0 + t1) / 2,
            0.06,
            PODIUM + STOREY / 2,
            t1 - t0,
            0.12,
            STOREY,
            fin,
        )

    for part in e['parts']:
        h = part['height']
        low = h < 20
        body.extrude(
            part['polygons'],
            part['triangles'],
            z if low else z + PODIUM,
            h if low else h - PODIUM,
            podium if low else white,
            C['paleRoof'],
        )
        if not low:
            continue
        for a, bb, ln, angle, nx, ny in outline_edges(part):
            if ln < 1:
                continue
            dx = (bb[0] - a[0]) / ln
            dy = (bb[1] - a[1]) / ln

            def box_at(t, out, zz, w, d, hh, mat, target):
                target.box(
                    a[0] + dx * t + nx * out,
                    a[1] + dy * t + ny * out,
                    z + zz,
                    w,
                    d,
                    hh,
                    mat,
                    angle,
                )

            # Vertical brise-soleil stands off the glazing by 0.85 m. The
            # college block on Gujiang Road carries the screen two floors
            # higher; the fins under the south grid read dark red-brown.
            west = nx < -0.9
            south = ny < -0.9
            # The college's 22 m block ends at BY1; north of it the podium is
            # only 13.2 m high, so its four-storey facade must not grow the
            # college's two upper glazing rows or full-height fins.
            supported_ln = (
                min(ln, max(0.0, (BY1 - a[1]) / dy)) if west and dy else ln
            )
            for f in range(6 if west else 4):
                strip_ln = supported_ln if west and f >= 4 else ln
                if strip_ln <= 0.4:
                    continue
                box_at(
                    strip_ln / 2,
                    0.10,
                    1.65 + f * FLOOR,
                    strip_ln - 0.4,
                    0.12,
                    2.6,
                    glass,
                    glazing,
                )
            count = max(1, int(ln / 2.8))
            for j in range(count):
                t = (j + 0.5) * ln / count
                top = 22.0 if west and t <= supported_ln else 17.3
                box_at(
                    t, 0.65, 8.1, 0.28, 1.2, top - 8.1, fin if south else podium, fins
                )
                if detail and not south:
                    box_at(t + 0.20, 0.9, 8.1, 0.10, 0.75, top - 8.5, trim, fins)
            for hh in [3.3, 13.2]:
                box_at(ln / 2, 0.16, hh, ln + 0.6, 0.8, 0.4, trim, fins)

    # Dark college block on Gujiang Road, as wide as the white band above it and
    # about 35 m long. Its exposed east and north faces carry two glazing strips.
    blocks.box(
        (SX0 - 0.25 + WX1) / 2,
        (SY0 - 0.25 + BY1) / 2,
        z + (PODIUM + BLOCK) / 2,
        WX1 - SX0 + 0.25,
        BY1 - SY0 + 0.25,
        BLOCK - PODIUM,
        podium,
    )
    east = face(WX1, SY1, 0, 1)
    north = face(WX1, BY1, -1, 0)
    for f in (4, 5):
        east(
            glazing,
            (BY1 - SY1) / 2,
            0.10,
            1.65 + f * FLOOR,
            BY1 - SY1 - 0.4,
            0.12,
            2.6,
            glass,
        )
        north(
            glazing,
            (WX1 - SX0 + 0.25) / 2,
            0.10,
            1.65 + f * FLOOR,
            WX1 - SX0 - 0.15,
            0.12,
            2.6,
            glass,
        )

    # South facade, measured from the south-west corner on the 2019 level
    # panoramas: white band 0-5.87, dark stair column 5.87-7.10, white pier
    # 7.10-8.14, five balcony bays 8.14-33.92, east pier 33.92-36.9, blue-grey
    # glazed strip 36.9-40.4, light wall 40.4-42.9 and a narrow strip 42.9-44.3,
    # both with a column of small windows. The facade ends at x = 12.5 and no
    # roof frame shows above it from the south.
    S = face(SX0, SY0, 1, 0)
    S(body, 7.62, 0.10, (PODIUM + BODY) / 2, 1.04, 0.30, BODY - PODIUM, white)
    S(body, 35.41, 0.10, (PODIUM + BODY) / 2, 2.98, 0.30, BODY - PODIUM, white)
    S(body, 42.35, 0.03, (PODIUM + BODY) / 2, 3.9, 0.06, BODY - PODIUM, band)
    balcony_grid(S, 8.14, 33.92, 5)
    for i in rows:
        S(glazing, 6.485, 0.03, base(i) + 1.5, 1.23, 0.06, 2.5, recess)
        for t in (41.2, 43.6):
            S(glazing, t, 0.08, base(i) + 1.75, 0.9, 0.10, 1.5, glass)
        if detail:
            for t in (6.2, 6.77):
                S(glazing, t, 0.08, base(i) + 1.5, 0.07, 0.06, 2.5, dark)
    S(glazing, 38.65, 0.05, (PODIUM + BODY) / 2, 3.5, 0.10, BODY - PODIUM, glass)
    if detail:
        for t in (36.95, 38.65, 40.35):
            S(glazing, t, 0.11, (PODIUM + BODY) / 2, 0.08, 0.06, BODY - PODIUM, dark)

    # Splayed south-east face along the podium's chamfer: a dark balcony stack
    # between a light pier at the south corner and the taller block's wall at the
    # north end. Its top is level with the south facade's.
    SE = face(SE0[0], SE0[1], 0.34381, 0.93906)
    SE(body, 1.5, 0.10, (PODIUM + BODY) / 2, 3.0, 0.30, BODY - PODIUM, white)
    SE(body, 12.0, 0.03, (PODIUM + BODY) / 2, 1.77, 0.06, BODY - PODIUM, band)
    balcony_grid(SE, 3.0, 11.1, 2)

    # East wall of the taller block: plain light wall, two window columns.
    MW = face(SE1[0], SE1[1], -0.033, 0.9995)
    MW(body, 5.0, 0.03, (PODIUM + TALL) / 2, 10.0, 0.06, TALL - PODIUM, band)
    for i in range(ROWS + 1):
        for t in (3.0, 7.0):
            MW(glazing, t, 0.08, base(i) + 1.6, 1.2, 0.10, 2.2, glass)
            if detail:
                MW(glazing, t, 0.12, base(i) + 1.6, 0.06, 0.06, 2.2, dark)

    # East face of the short wing, set back from the taller block's wall: two
    # balcony bays and a pier, under a frame.
    NE = face(NX1, WY0, 0, 1)
    base_band(NE, 0.0, 6.8)
    balcony_grid(NE, 0.0, 6.8, 2)
    top_band(NE, 0.0, 6.8)
    crown(NE, 0.0, 8.2, [0.4, 3.4, 6.4, 7.8], base=WING)

    # North end of the short wing, from the east: white wall, recessed balcony
    # slot, white wall at the north-west corner. The end wall is the highest
    # part of the tower; the frames close onto it.
    NN = face(NX1, WY1, -1, 0)
    base_band(NN, 7.2, 9.6)
    for i in rows:
        NN(glazing, 8.4, 0.02, base(i) + mid, 1.9, 0.06, STOREY - 0.34, recess)
        NN(rails, 8.4, 0.17, base(i) + 0.865, 1.9, 0.06, 1.05, glass)
        NN(balconies, 8.4, 0.16, base(i) + 0.17, 2.6, 0.36, 0.34, frame)
    NN(glazing, 8.4, 0.02, BODY + 1.0, 1.9, 0.06, 2.0, recess)
    NN(body, 6.85, -0.15, (WING + TOP) / 2, 13.7, 0.3, TOP - WING, white)

    # West face of the short wing, from its north end: three openings under
    # a frame, as in the gallery photograph.
    NW = face(INNER[0], WY1, 0, -1)
    base_band(NW, 0.0, 7.6)
    balcony_grid(NW, 0.0, 7.6, 3)
    top_band(NW, 0.0, 7.6)
    crown(NW, 0.0, 8.2, [0.4, 3.8, 7.8], base=WING)

    # West face of the main roof between the short wing and the inner corner:
    # a wide-window bay behind a terracotta pier, up to the main roof. The
    # taller block stands east of it and is hidden from the north-west.
    TW = face(INNER[0], TY1, 0, -1)
    TW(balconies, 0.2, 0.16, (PODIUM + BODY) / 2, 0.4, 0.36, BODY - PODIUM, frame)
    for i in rows:
        b = base(i)
        TW(glazing, 3.8, 0.06, b + 1.7, 6.4, 0.12, 2.4, glass)
        TW(balconies, 3.75, 0.10, b + 0.21, 6.7, 0.3, 0.42, frame)
        if detail:
            for t in (2.2, 3.8, 5.4):
                TW(glazing, t, 0.14, b + 1.7, 0.07, 0.06, 2.4, trim)

    # Exposed north face of the long wing: twelve openings in four groups of
    # three, a wider pier between groups carrying the frame posts, and the
    # glazed corner bay at the west end.
    N = face(INNER[0], INNER[1], -1, 0)
    base_band(N, 0.0, 29.6)
    grouped_grid(N, 0.0, 29.6, 4, 3)
    for i in rows:
        N(glazing, 31.3, 0.06, base(i) + 1.7, 3.0, 0.12, 2.4, glass)
        N(balconies, 31.3, 0.10, base(i) + 0.21, 3.4, 0.3, 0.42, frame)
        if detail:
            N(glazing, 31.3, 0.14, base(i) + 1.7, 0.07, 0.06, 2.4, trim)
    crown(N, 0.0, 29.6, [0.4, 7.4, 14.8, 22.2, 29.3])

    # West end wall of the long wing: near-blind white wall with the glazed
    # corner bay at its north edge, broken by each floor slab.
    W = face(SX0, SY1, 0, -1)
    for i in rows:
        W(glazing, 1.85, 0.06, base(i) + 1.7, 3.7, 0.12, 2.4, glass)
        W(balconies, 1.85, 0.10, base(i) + 0.21, 4.2, 0.3, 0.42, frame)
        if detail:
            for t in (1.1, 2.6):
                W(glazing, t, 0.14, base(i) + 1.7, 0.07, 0.06, 2.4, trim)
    glazing.box(
        SX0 + 0.12, SY1 - 0.12, z + (PODIUM + BODY) / 2, 0.3, 0.3, BODY - PODIUM, dark
    )
    crown(W, 0.0, 15.0, [0.4, 7.5, 14.6])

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
                (S, 2.935, 5.87, 0.01),
                (S, 42.35, 3.9, 0.07),
                (SE, 1.5, 3.0, 0.26),
                (SE, 12.0, 1.77, 0.07),
                (MW, 5.0, 10.0, 0.07),
                (W, 9.35, 11.3, 0.01),
                (NN, 3.6, 7.2, 0.01),
                (NN, 11.65, 4.1, 0.01),
                (NE, 7.5, 1.4, 0.01),
            ]:
                put(fins, t, out, base(i), w, 0.04, 0.05, joint)
        for put, t, w, out in [
            (MW, 5.0, 10.0, 0.07),
            (NN, 3.6, 7.2, 0.01),
            (NN, 11.65, 4.1, 0.01),
            (face(TX0, TY0, 1, 0), (SE1[0] - TX0) / 2, SE1[0] - TX0, 0.03),
        ]:
            put(fins, t, out, BODY + 3.0, w, 0.04, 0.05, joint)

    for xx, yy, w, d, top in [
        (-12.0, -15.8, 8, 6, BODY),
        (8.0, 1.5, 5, 5, WING),
    ]:
        roof.box(xx, yy, z + top + 1.0, w, d, 2, white)
        if detail:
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
    entrance.box(7, -24.8, z + 2.4, 15, 0.18, 4.1, glass)
    entrance.box(7, -27, z + 4.8, 19, 5, 0.45, C['residencePodium'])
    for xx in [-1, 15]:
        entrance.box(xx, -27, z + 2.4, 0.38, 0.38, 4.8, trim)
    for j in range(6):
        entrance.box(
            7,
            -28.8 + j * 0.3,
            z + (j + 1) * 0.10,
            19,
            4 - j * 0.6,
            (j + 1) * 0.20,
            C['stone'],
        )
    # West, facing Gujiang Road. The 2026 campus map locates the college here.
    # The July group portrait and the west-side panorama agree on the two stone
    # piers, glazing, central steps and flanking planters. The bay is estimated.
    college = Mesh()
    if 'collegeBlackGranite' not in C:
        C['collegeBlackGranite'] = material(
            'collegeBlackGranite', (0.032, 0.040, 0.043), 0.29, 0.13
        )
    pier = C['collegeBlackGranite']
    entry_y = 8.4
    college.box(-32.74, entry_y, z + 3.09, 0.19, 7.5, 3.86, glass)
    # A fixed toplight and mullions divide the entrance from the continuous podium glazing.
    college.box(-32.93, entry_y, z + 4.06, 0.21, 6.43, 0.16, pier)
    for dy in (-2.75, -1.44, 0, 1.44, 2.75):
        college.box(-32.94, entry_y + dy, z + 2.67, 0.16, 0.10, 2.98, pier)
    for dy in (-0.16, 0.16):
        college.box(-33.05, entry_y + dy, z + 2.19, 0.075, 0.055, 0.62, C['metal'])
    for offset in (-3.45, 3.45):
        college.box(-33.05, entry_y + offset, z + 3.02, 0.78, 0.85, 3.76, pier)
        college.box(-33.46, entry_y + offset, z + 3.59, 0.07, 0.55, 2.25, trim)
        # Planter sides rise with the flight. The brown planting bed sits below two black copings.
        for j in range(7):
            x = -33.4 - 0.45 * j
            h = 1.54 - 0.14 * j
            college.box(x, entry_y + offset, z + h / 2, 0.46, 0.90, h, pier)
            college.box(x, entry_y + offset, z + h + 0.015, 0.46, 0.64, 0.08, C['bark'])
            if detail:
                college.ellipsoid(
                    x,
                    entry_y + offset,
                    z + h + 0.09,
                    0.24,
                    0.28,
                    0.12,
                    C['leaf2'],
                    8,
                    3,
                )
    for step in range(7):
        top = (7 - step) * 0.16
        college.box(
            -33.09 - step * 0.37, entry_y, z + top / 2, 0.39, 5.94, top, C['stone']
        )
    if detail:
        # The photo shows three titles on two plaques. B203 is an indoor room.
        for label, offset in [
            ('中国—东盟经济学院', -3.45),
            ('经济学院', 3.32),
            ('中国—东盟金融合作学院', 3.58),
        ]:
            for i, char in enumerate(label):
                glyph = inscription(char, 0, 0, 0, 0.15, 0.16, pier, False, flat=True)
                glyph.rotate_z(0, 0, -1.57079632679)
                glyph.v = [
                    (x - 33.51, y + entry_y + offset, zz + z + 4.49 - i * 0.19)
                    for x, y, zz in glyph.v
                ]
                college.extend(glyph)
    m.add_part('09_鸪江路学院入口', college)
    for name, part in [
        ('01_地图裙楼与双翼', body),
        ('02_逐层凹阳台', balconies),
        ('03_阳台栏板与扶手', rails),
        ('04_玻璃与转角窗带', glazing),
        ('05_裙楼竖向遮阳板', fins),
        ('06_屋顶女儿墙与设备', roof),
        ('07_入口雨棚与台阶', entrance),
        ('08_入口标识', None),
        ('10_鸪江路学院楼', blocks),
    ]:
        if part is not None:
            m.add_part(name, part)
    m.add_part(
        '08_入口标识',
        inscription('留学生公寓', 7, -29.58, z + 4.8, 11, 0.52, trim, False),
    )
    m.rotate_z(0, 0, e['angle'])
    ox, oy = e['origin']
    m.v = [(x + ox, y + oy, zz) for x, y, zz in m.v]
    return m
