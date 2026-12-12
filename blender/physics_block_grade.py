"""Finished grades around way/957404989, in campus metres (east, north, up)."""

import numpy as np

BOUNDS = (-827, -925, -575, -749)


def _ramp(t):
    return np.clip(t, 0, 1)


def _mix(a, b, fraction):
    return a + (b - a) * _ramp(fraction)


def _profile(s, *stations):
    return np.interp(s, *zip(*stations))


def _east(x, y):
    # The two east stair aprons and the small north entrance are built into
    # different meshes. Level the street at the *road* end of each apron.
    road = _profile(
        y,
        (-924, 2.62),
        (-916, 3.00),
        (-888, 4.37),
        (-877, 4.81),
        (-871, 5.02),
        (-863.24, 6.18),
        (-854.04, 6.19),
        (-836, 5.99),
        (-828, 5.99),
        (-822, 5.92),
        (-817, 5.81),
        (-799, 4.74),
        (-790, 4.34),
    )
    # Roll the crossfall out onto the two east branches. The southern
    # branch has only 19 metres before the fixed Yucai pavement.
    south = _profile(x, (-623, 4.88), (-605, 2.19), (-602, 2.03))
    north = _profile(x, (-623, 4.34), (-580, 1.02))
    branch = _mix(south, north, (y + 863) / 66)
    south_turn = _ramp((21 - abs(y + 874)) / 17)
    north_turn = _ramp((y + 809) / 11)
    local = road + (south - 4.88) * south_turn
    local = _mix(local, south, _ramp((x + 618) / 13) * south_turn)
    local = _mix(local, branch, _ramp((x + 624) / 6) * north_turn)
    return _mix(local, branch, (x + 619) / 23 * _ramp((y + 893) / 16))


def _north(x, y):
    # The lower end of the north ramp is at 6.55 m. The structural lab
    # immediately north of this street has its own sunken court at -4.8 m.
    run = np.maximum(y + 798.0, 0)
    street = _profile(
        x + np.minimum(run, 30) * 0.507,
        (-722, 4.86),
        (-695, 6.31),
        (-674, 6.55),
        (-651, 6.55),
        (-635, 5.26),
        (-628, 4.74),
    )
    # The diagonal service drive falls to the lab over its full length.
    street = _mix(street, 5.38, run / 16) - 0.176 * run
    return _mix(street, _east(x, y), (x + 635) / 7)


def _block(x, y):
    # The west exit of the raised court climbs from 8.00 to 8.60 m.
    # Keep the two wings either side of it clear up to the 7.40 m sill.
    west = _profile(
        y,
        (-921, 5.03),
        (-903, 6.30),
        (-879, 7.24),
        (-862, 7.46),
        (-840, 7.96),
        (-830, 7.75),
        (-803, 5.02),
        (-800, 4.86),
        (-779, 2.49),
        (-750, 0.18),
    )
    wx = -710.77 - 0.18575 * np.maximum(0, y + 864.85)
    west_side = _mix(west, 7.36, (x - wx - 3) / np.maximum(4, -705 - wx))
    lane = _profile(x, (-713, 7.96), (-703, 8.79), (-694, 8.01), (-691, 7.9))
    west_side = _mix(
        west_side,
        lane,
        np.minimum.reduce(
            [
                (x - wx - 3) / 6,
                (-690 - x) / 4,
                (10 - abs(y + 839.8)) / 6,
            ]
        ),
    )
    north = _north(x, y)
    ny = -801.60 + (x + 722.5) * 0.01408
    terrace = _mix(north, west_side, (ny - y - 2.95) / 5.8)
    terrace = _mix(terrace, west_side, (-713 - x) / 6)
    terrace = _mix(terrace, west, (wx + 4 - x) / 1.2)
    # South wing and the mechanical teaching centre share a narrow verge.
    south = _profile(x, (-711, 5.03), (-682, 4.53), (-658, 4.35), (-624, 2.86))
    terrace = _mix(terrace, south, (-906 - y) / 10.8)
    east = _east(x, y)
    # Fit the recessed plinth and the east-facing lower galleries. The stone
    # margin and the gallery stair are part of the building, not the grass.
    facade = _profile(
        y,
        (-909, 6.14),
        (-886, 6.54),
        (-868, 6.83),
        (-864, 6.62),
        (-853, 6.63),
        (-825, 6.56),
        (-821, 6.51),
        (-810, 6.16),
    )
    apron = _mix(facade, east, (x + 635.6) / 7.18)
    apron = _mix(apron, north, (y + 810) / 6.25)
    apron = _mix(apron, east, (x + 629.5) / 1.2)
    apron = _mix(apron, south, (-907 - y) / 9.8)
    terrace = _mix(terrace, apron, (x + 646) / 9)
    return _mix(terrace, east, (x + 629) / 2)


def heights(x, y, z, *, road=False, offset=0):
    """Common pavement and soil datum. Blend into the untouched adjacent lots."""
    target = _block(x, y)
    west = -710.77 - 0.18575 * np.maximum(0, y + 864.85)
    # The high DEM lobe is outside the west drive. Spread its return over
    # the open land beyond the drive, leaving the drive itself level across.
    weight = np.minimum.reduce(
        [
            (x + 827) / 26,
            (y + 925) / 2.4,
            (-749 - y) / 10,
            (-575 - x) / 10,
        ]
    )
    # Carry the bank to the blind south wall of the lab. Recover the
    # low survey level before its north glazing, clear of the side drives.
    arm = np.maximum(-652, -636.3 - 0.507 * (y + 798))
    lab = _ramp(np.minimum((x - west - 3) / 7, (arm - 3.3 - x) / 10))
    drop = _ramp((y + 797.45) / 18)
    bed = _mix(_north(x, np.full_like(y, -800)), -4.77, drop)
    target = _mix(target, bed, lab * _ramp((y + 798) / 2))
    target = _mix(target, -2.45, _ramp((x + 665) / 7) * _ramp((y + 759) / 5))
    weight = np.minimum(weight, 1 - _ramp((lab - 0.8) * 5) * _ramp((y + 784) / 7))
    weight = np.minimum(weight, _ramp((arm + 17 - x) / 12) + _ramp((-776 - y) / 12))

    # Leave the materials facade, the mechanical block, and the residential
    # lots east of the junction in their independent height domains.
    boundary = _profile(
        y,
        (-885, -608.5),
        (-877, -601),
        (-870, -601),
        (-863, -591),
        (-818, -590),
        (-795, -575),
    )
    blend = _profile(y, (-883, 9), (-877, 4), (-870, 4), (-864, 14), (-798, 14))
    weight = np.minimum(weight, (boundary - x) / blend)
    weight = np.minimum(weight, (y + 924) / 10 + _ramp((-618 - x) / 5))
    if not road:
        target -= 0.095 + 0.05 * _ramp((y + 808) / 4) * _ramp((-666 - x) / 8)
    return _mix(z, target + offset, weight)


def apply(base, colors):
    for name in ('terrain', 'roads'):
        mesh = base[name]
        a, b, c, d = BOUNDS
        ids = [i for i, (x, y, _) in enumerate(mesh.v) if a < x < c and b < y < d]
        x, y, z = np.asarray([mesh.v[i] for i in ids]).T
        offset = 0
        if name == 'roads':
            marking = {
                k
                for f, m in zip(mesh.f, mesh.m)
                if m == colors['roadYellow']
                for k in f
            }
            offset = np.array([0.024 if i in marking else 0 for i in ids])
        levels = heights(x, y, z, road=name == 'roads', offset=offset)
        for i, h in zip(ids, levels):
            mesh.v[i] = (*mesh.v[i][:2], float(h))
