"""Ceramic elevations of the Arts courtyard and the four-storey lake annex.

The university's Environment photographs show the stacked open galleries,
rose guard panels and continuous eaves next to the circular stair. The court
photographs show square tiles, a dark plinth and white frames. Joint widths,
sills and equipment on unseen returns are approximations. Leave the surveyed
openings and both sets of window geometry in place.
"""

import math

from court_surfaces import Frame, stations
from geometry import Mesh
from teaching_lane import outside_unit, pipe


def ceramic(m, a, b, base, top, out, *, unit=0.8):
    """Outward-facing courses on a local wall running along U."""
    verts = [(b, base), (a, base), (a, top), (b, top)]
    m.face(
        [(u, out, h) for u, h in verts],
        'tile',
        uvs=[(u / unit, h / unit) for u, h in verts],
    )


def axes(face):
    a, b = face['start'], face['end']
    angle = math.atan2(b[1] - a[1], b[0] - a[0])
    if (
        abs(face['normal'][1] - math.cos(angle)) > 0.0001
        or abs(face['normal'][0] + math.sin(angle)) > 0.0001
    ):
        raise ValueError('Unexpected Arts winding')
    return Frame(*a, angle), math.dist(a, b)


def sill(trim, rose, x, w, h, depth):
    trim.box(x, depth * 0.5, h - 0.062, w, depth, 0.121, 'c49886')
    ceramic(rose, x - w * 0.5, x + w * 0.5, h - 0.12, h - 0.004, depth + 0.003)
    trim.box(x, depth + 0.001, h - 0.008, w + 0.053, 0.042, 0.027, 'd6b599')


def plinth(m, a, b, z):
    if b <= a:
        return
    w = b - a
    m.box((a + b) / 2, 0.022, z - 0.087, w, 0.152, 1.166, '918982')
    m.box((a + b) / 2, 0.079, z + 0.499, w, 0.123, 0.053, 'bcb5a8')
    for h in (0.146, 0.326):
        m.box((a + b) / 2, 0.099, z + h, w, 0.011, 0.013, '716e67')
    for x in stations(a, b, 1.76)[1:-1]:
        m.box(x, 0.099, z + 0.242, 0.014, 0.011, 0.44, '746e64')


def studio(face, z, width, trim, tile, rose):
    """Three-storey wings enclosing the existing square paving."""
    edge = face['edge']
    levels = int(face['levels'])
    pitch = face['height'] / levels
    bays = max(1, int(width / face['rule'].get('spacing', 4)))
    dx = width / bays
    opening = min(2.1, dx * 0.6)
    wh = min(1.9, pitch * 0.55)
    # The original distant window quads are only 70 mm off the backing.
    # Keep the cladding and its joints behind both sets of windows.
    ceramic(tile, -0.034, width + 0.034, z + 0.417, z + face['height'], 0.034)
    plinth(trim, -0.036, width + 0.036, z)
    if edge == 8:
        # The 130-degree street view shows an uninterrupted tile wall
        # with two projecting ceramic fins flanking a full-height recess.
        left, right = width * 0.377, width * 0.541
        trim.box(
            (left + right) * 0.5, 0.062, z + 5.54, right - left, 0.039, 9.923, '74645c'
        )
        for x, s in ((left, -1), (right, 1)):
            trim.box(x, 0.49, z + 5.383, 0.236, 0.967, 10.79, 'c69e8b')
            ceramic(tile, x - 0.121, x + 0.121, z + 0.06, z + 10.765, 0.978)
            trim.box(x - s * 0.119, 0.516, z + 5.414, 0.021, 0.923, 10.619, 'ae8b7d')
        trim.box(
            (left + right) * 0.5,
            0.482,
            z + 10.79,
            right - left + 0.36,
            1.057,
            0.156,
            'c49a85',
        )
        trim.box(width * 0.5, 0.279, z + 10.85, width + 0.185, 0.632, 0.163, 'd4bca5')
        trim.box(width * 0.5, 0.602, z + 10.889, width + 0.206, 0.044, 0.061, 'a97e69')
        return
    for i in range(bays):
        x = dx * (i + 0.5)
        for level in range(levels):
            h = z + (level + 0.56) * pitch
            sill(trim, rose, x, opening + 0.397, h - wh * 0.5 - 0.137, 0.326)
            # Thin transom below the lintel and the top light of each studio.
            trim.box(
                x, 0.256, h + wh * 0.5 - 0.368, opening + 0.026, 0.043, 0.038, '796e63'
            )
            if edge in (1, 2, 3) and not level:
                for j in (-4, -3, -2, -1, 1, 2, 3, 4):
                    trim.box(
                        x + j * opening / 10,
                        0.274,
                        h,
                        0.017,
                        0.024,
                        wh + 0.01,
                        '5d5a50',
                    )
                trim.box(x, 0.278, h - 0.367, opening + 0.021, 0.032, 0.019, '5c594e')
    if edge in (1, 2, 3, 5, 7, 13):
        for level in range(1, levels):
            h = z + level * pitch
            trim.box(width / 2, 0.146, h, width, 0.307, 0.101, 'd7beaa')
            trim.box(width / 2, 0.281, h - 0.058, width, 0.064, 0.033, 'a47f70')
    for x in (0.363, width - 0.363) if width > 25 else (0.389,) if width > 9 else ():
        pipe(trim, x, 0.371, z + 0.112, z + face['height'] + 0.037)
        trim.line(
            (x, 0.371, z + face['height'] + 0.037),
            (x, 0.076, z + face['height'] + 0.152),
            0.056,
            'ada492',
            6,
        )
    # Measured height available on the existing buffer between classrooms.
    for i, level in {
        1: ((1, 1), (3, 2), (6, 1)),
        2: ((1, 2), (7, 1)),
        3: ((1, 1), (2, 1), (5, 2)),
        5: ((1, 2), (3, 2), (6, 1)),
        7: ((1, 1), (3, 2)),
        13: ((2, 1), (5, 2), (9, 2), (10, 1)),
    }.get(edge, ()):
        outside_unit(trim, i * dx, 0.421, z + pitch * level + 0.437, side=1)


def gallery(face, z, width, trim, tile, rose):
    """Recessed east corridor. Do not bridge the openings or lift the roof."""
    spec = face['rule']['openCorridor']
    end = spec['endInset']
    step = face['height'] / face['levels']
    mid = width * 0.5
    # Door and small window are already in front of this wall. Split the
    # dark plinth so it also returns to either side of the gallery door.
    door = next(b for b in spec['openings'] if b['kind'] == 'door')
    x = door['t'] * width
    for a, b in (
        (0, x - door['width'] * 0.5 - 0.049),
        (x + door['width'] * 0.5 + 0.049, width),
    ):
        plinth(trim, a, b, z)
    ceramic(tile, 0, width, z - 0.104, z + step - 0.175, 0.025)
    for level in range(spec['firstLevel'], int(face['levels'])):
        h = z + level * step
        high = h + spec['railHeight']
        reveal = spec['depth']
        # A deep shadow line behind the opening, just below the slab.
        trim.box(
            mid,
            -reveal + 0.042,
            h + step - 0.277,
            width - 2 * end,
            0.146,
            0.202,
            'b1a697',
        )
        trim.box(mid, -0.087, h + step - 0.236, width - 2 * end, 0.328, 0.116, 'dac1a3')
        trim.box(mid, -0.214, h + step - 0.303, width - 2 * end, 0.043, 0.018, '977b68')
        for opening in spec['openings']:
            if level not in opening['levels']:
                continue
            u = opening['t'] * width
            hw = opening['width'] * 0.5
            lo = h + opening['sill']
            hi = lo + opening['height']
            for x in (u - hw - 0.056, u + hw + 0.056):
                trim.box(
                    x, -reveal + 0.1, (lo + hi) * 0.5, 0.077, 0.212, hi - lo, 'ceac92'
                )
            trim.box(
                u, -reveal + 0.126, hi + 0.055, 2 * hw + 0.229, 0.314, 0.09, 'd2b39e'
            )
        trim.box(mid, 0.085, h - 0.086, width + 0.228, 0.327, 0.151, 'e3cbb3')
        trim.box(mid, 0.128, h - 0.194, width + 0.198, 0.26, 0.046, '99786b')
        ceramic(rose, end, width - end, h - 0.018, high, 0.033)
        trim.box(mid, 0.064, high + 0.026, width - 0.48, 0.235, 0.087, 'edd6bb')
        trim.box(mid, 0.076, high - 0.045, width - 0.49, 0.178, 0.049, 'a4735f')
        for u in (end * 0.5, width - end * 0.5):
            trim.box(
                u, 0.029, h + step * 0.5, end + 0.05, 0.136, step - 0.052, 'd9c0a7'
            )
            ceramic(tile, u - end * 0.5, u + end * 0.5, h, h + step - 0.1, 0.101)
        # Return the outer band across the corner of each slab.
        for u in (end, width - end):
            trim.box(u, 0.021, h + 0.504, 0.149, 0.157, 1.029, 'bc8873')
    for u in (-0.04, width + 0.04):
        pipe(trim, u, 0.229, z + 0.059, z + face['height'] - 0.151)
    # Projecting eave on the lake side. Its underside casts the shadow
    # above the fourth-storey doors in the school's photographs.
    trim.box(
        mid, 0.312, z + face['height'] - 0.083, width + 0.798, 0.827, 0.148, 'ead4bd'
    )
    trim.box(
        mid, 0.722, z + face['height'] - 0.184, width + 0.805, 0.077, 0.068, 'ad8666'
    )


def annex_wall(face, z, width, trim, tile, rose):
    edge = face['edge']
    if edge == 0:
        gallery(face, z, width, trim, tile, rose)
        return
    mid = width * 0.5
    # The window panes on this block are at 45 mm and the stair bridge
    # backplates at 20 mm. Use a separate, thinner bedding coat here.
    ceramic(tile, -0.014, width + 0.014, z + 0.413, z + face['height'], 0.014)
    spans = ((0, mid - 1.36), (mid + 1.36, width)) if edge == 3 else ((0, width),)
    for a, b in spans:
        plinth(trim, a, b, z)
    for x in (0.27, width - 0.27):
        pipe(trim, x, 0.205, z + 0.093, z + face['height'] - 0.092)
    for level in range(1, int(face['levels'])):
        h = z + level * face['height'] / face['levels']
        for a, b in spans:
            # Below the existing glass wall and the stair's landings.
            trim.box((a + b) / 2, 0.106, h - 0.276, b - a, 0.235, 0.112, 'cfaa98')
            ceramic(rose, a, b, h - 0.328, h - 0.225, 0.231)
            trim.box((a + b) / 2, 0.128, h - 0.201, b - a, 0.283, 0.048, 'e3c4aa')
    if edge == 2:
        for k in range(1, 4):
            outside_unit(
                trim, width * k / 4, 0.408, z + 3.3 * (1 + k % 2) + 0.367, side=1
            )
    elif edge == 1:
        for k, level in ((1, 2), (2, 1), (6, 2), (7, 3)):
            outside_unit(trim, width * k / 8, 0.408, z + level * 3.3 + 0.292, side=1)


def elevations(main, annex, details, porcelain, band):
    for b in (main, annex):
        for face in b['form']['facades']:
            # West frontage already has modelled reveals and a canopy.
            if b is main and face['edge'] in (9, 10, 11, 12):
                continue
            frame, width = axes(face)
            trim, tile, rose = Mesh(), Mesh(), Mesh()
            z = b['elevation']
            render = studio if b is main else annex_wall
            render(face, z, width, trim, tile, rose)
            roof = z + face['height']
            # Existing parapets are 1.12 m and 0.8 m. Respect these two
            # heights on every return, right up to the existing west edge.
            crown = roof + (1.12 if b is main else 0.8)
            ceramic(tile, -0.139, width + 0.139, roof, crown, 0.139)
            if b is annex:
                ceramic(
                    rose, -0.147, width + 0.147, crown - 0.583, crown - 0.132, 0.148
                )
            trim.box(
                width / 2, 0.084, crown - 0.046, width + 0.377, 0.328, 0.115, 'bc8a74'
            )
            trim.box(
                width / 2, 0.086, crown + 0.006, width + 0.401, 0.373, 0.034, 'dcc2ab'
            )
            trim.box(
                width / 2, 0.126, roof - 0.066, width + 0.343, 0.435, 0.097, 'ddc4a9'
            )
            details.extend(frame.place(trim))
            porcelain.extend(frame.place(tile))
            band.extend(frame.place(rose))
