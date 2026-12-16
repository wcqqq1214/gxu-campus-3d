"""South side of the north teaching courts.

The external stair, blue skirting and white paired piers are visible in the
2018 Xingjian exterior (data/building-sources.json, northCampusExterior2018).
The assignment of a current building number is uncertain. Leave it unmarked.
Use the surveyed building axis, real void, and existing flight geometry.
"""

from geometry import Mesh
from north_campus_architecture import Frame
from sixteen_passage import fan
from teaching_passages import lining, notice, side_door

SOUTH = 'north-campus/teaching-south-middle'
CREAM = 'f4eee1'
IVORY = 'ded9cd'
STONE = 'acabb4'
BASE = '262d49'
STEEL = '4f4e4a'


def flight(f, trim, metal, u, j, k):
    """Support the existing treads and both directions of the far stair."""
    width = f.form['openStair']['width']
    run = width - 0.4
    half = f.form['bodyHeight'] / f.b['levels'] * 0.5
    z0 = (2 * j + k) * half
    v = f.v0 + 0.9 + 1.7 * k
    sign = 1 if k == 0 else -1

    def pos(t, y, h):
        return (u + sign * (t - 0.5) * run, v + y, z0 + t * half + h)

    def plank(lo, hi, bottom, top, mat):
        corners = [
            pos(t, y, z)
            for z in (bottom, top)
            for t, y in ((0, lo), (1, lo), (1, hi), (0, hi))
        ]
        for idx in [
            (3, 2, 1, 0),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        ]:
            f.face(trim, [corners[i] for i in idx[::sign]], mat)

    plank(-0.801, 0.801, -0.262, -0.018, 'ddd7c8')
    plank(-0.874, -0.768, -0.281, 0.307, 'f3eddf')
    plank(-0.88, -0.754, 0.304, 0.344, IVORY)
    plank(0.734, 0.799, -0.226, 0.094, IVORY)
    # Support the original dark handrail about a metre above each flight.
    for i in range(22):
        t = (i + 0.5) / 22
        x, y, h = pos(t, -0.806, 0.656)
        f.box(metal, x, y, h, 0.023, 0.035, 0.659, STEEL)
    metal.line(
        f.point(*pos(0, -0.805, 0.994)),
        f.point(*pos(1, -0.805, 0.994)),
        0.032,
        STEEL,
        6,
    )
    # Turn out onto the shared landing where one flight meets the other.
    x = u + sign * (width * 0.5 - 0.11)
    f.box(trim, x, f.v0 + 1.773, z0 + half - 0.118, 0.412, 3.538, 0.247, CREAM)
    f.box(trim, x, f.v0 + 0.006, z0 + half + 0.044, 0.421, 0.117, 0.49, IVORY)
    f.box(metal, x, f.v0 + 0.076, z0 + half + 0.981, 0.461, 0.092, 0.065, STEEL)
    for dx in (-0.145, 0, 0.145):
        f.box(metal, x + dx, f.v0 + 0.076, z0 + half + 0.61, 0.024, 0.038, 0.714, STEEL)


def open_stair(f, trim, metal):
    stair = f.form['openStair']
    u = stair['centerFraction'] * f.w
    v = f.v0
    h = f.form['bodyHeight']
    half = stair['width'] / 2
    for j in range(f.b['levels'] - 1):
        for flight_id in (0, 1):
            flight(f, trim, metal, u, j, flight_id)
    # The back wall is visible between the flights. Recessed openings
    # overlook the half-landings and the ground-level return.
    for j in range(f.b['levels']):
        z = j * h / f.b['levels']
        f.box(trim, u, v + 3.642, z + 1.749, 5.184, 0.122, 3.496, 'b8b7b0')
        for x in (u - 1.517, u + 1.491):
            f.box(metal, x, v + 3.574, z + 1.233, 1.543, 0.063, 2.423, '706958')
            f.box(metal, x, v + 3.535, z + 1.243, 1.426, 0.045, 2.315, '314954')
            f.box(metal, x, v + 3.505, z + 1.245, 0.049, 0.049, 2.336, '63645c')
            f.box(metal, x, v + 3.506, z + 1.994, 1.444, 0.055, 0.054, '666258')
    f.box(trim, u, v + 1.46, 20.916, 5.332, 4.272, 0.392, CREAM)
    f.box(trim, u, v - 0.632, 20.914, 5.282, 0.361, 0.652, IVORY)
    # Stone cheeks and vertical reveals on both sides of the void.
    for side in (-1, 1):
        x = u + (half + 1.412) * side
        for j in range(6):
            z = j * 3.5
            if j:
                f.box(
                    trim,
                    x,
                    v - 0.378,
                    z + 1.741,
                    2.839,
                    0.899,
                    3.48,
                    STONE if j % 2 else 'a6a6b1',
                )
                opening(f, metal, x, v - 0.847, z + 1.129, 1.458, 1.678)
            else:
                f.box(trim, x, v - 0.345, 1.735, 2.839, 0.817, 3.473, CREAM)
                f.box(trim, x, v - 0.357, 0.385, 2.886, 0.883, 0.748, BASE)
                opening(f, metal, x, v - 0.832, 1.022, 1.712, 1.729)
                f.box(trim, x, v - 0.392, 3.14, 2.86, 0.913, 0.433, BASE)
                f.box(trim, x, v - 0.405, 3.163, 2.88, 0.937, 0.042, IVORY)
            f.box(trim, x, v - 0.377, z + 3.477, 2.852, 0.846, 0.047, '747680')
        f.box(trim, x, v - 0.499, 20.992, 3.063, 1.198, 0.448, CREAM)
        f.box(trim, x, v - 0.263, 21.644, 2.883, 0.778, 1.049, 'e5e2dd')


def opening(f, metal, x, v, z, w, h):
    f.box(metal, x, v + 0.022, z + h * 0.5, w + 0.108, 0.117, h + 0.099, '655f58')
    # Bronzed aluminium with a tall transom and offset sliding leaves.
    tone = round((x * 1.3 + z * 2.7)) % 4
    for i, side in enumerate((-1, 1)):
        t = (i + tone) % 4
        a = x + side * w * 0.25
        f.window(
            metal,
            a,
            v - 0.048 - i * 0.012,
            z,
            w * 0.501,
            h * 0.789,
            ('59717e', '5f7580', '68787f', '586e79')[t],
        )
        f.window(metal, a, v - 0.065, z + h * 0.386, w * 0.493, 0.035, '7d898e')
        f.window(metal, a, v - 0.066, z + h * 0.763, w * 0.499, 0.028, '38464f')
        if t == 2:
            # Light grey blind partially lowered behind the transom.
            f.window(metal, a, v - 0.07, z + h * 0.499, w * 0.461, h * 0.258, '8c9390')
            for j in range(6):
                f.window(
                    metal,
                    a,
                    v - 0.076,
                    z + h * (0.5 + j * 0.043),
                    w * 0.467,
                    0.009,
                    '707c7c',
                )
        f.box(
            metal,
            x + side * (w * 0.5 - 0.016),
            v - 0.067,
            z + h * 0.499,
            0.038,
            0.067,
            h,
            '968d79',
        )
    f.window(metal, x, v - 0.057, z + h * 0.791, w, h * 0.204, '778992')
    f.box(metal, x, v - 0.066, z + h * 0.776, w, 0.048, 0.058, '867b63')
    f.box(metal, x, v - 0.065, z + h * 0.388, 0.041, 0.052, h * 0.776, '787669')
    f.box(metal, x, v - 0.061, z - 0.011, w + 0.206, 0.163, 0.054, 'b4b3b0')


def classroom_cooler(f, metal):
    # One low cabinet below the third-storey classroom in the historical view.
    x, v, z = 1.533, f.v0 - 1.594, 7.45
    for dx in (-0.338, 0.338):
        f.box(metal, x + dx, v - 0.253, z - 0.346, 0.057, 0.56, 0.045, STEEL)
        metal.line(
            f.point(x + dx, v - 0.442, z - 0.346),
            f.point(x + dx, v - 0.002, z - 0.558),
            0.021,
            STEEL,
        )
    f.box(metal, x, v - 0.265, z, 0.979, 0.389, 0.641, 'dddcd5')
    fan(f, metal, x - 0.164, v - 0.463, z)
    for i in range(6):
        f.window(
            metal, x + 0.257, v - 0.472, z - 0.21 + 0.077 * i, 0.229, 0.022, '9b9c93'
        )
    metal.line(
        f.point(x + 0.473, v - 0.222, z - 0.089),
        f.point(x + 0.731, v - 0.11, z + 0.017),
        0.039,
        'c5bfb1',
    )
    metal.line(
        f.point(x + 0.731, v - 0.11, z + 0.017),
        f.point(x + 0.826, v + 0.016, z + 0.248),
        0.035,
        'c9c4b6',
    )


def court_piers(f, trim, metal):
    v = f.v0
    # The upper pair stop at the projecting brow. The navy bands turn
    # around the shafts below the second storey.
    for side in (-1, 1):
        for offset in (3.273, 7.731):
            x = side * offset
            f.box(trim, x, v - 1.353, 3.492, 0.759, 0.731, 6.984, CREAM)
            f.box(trim, x, v - 1.371, 0.342, 0.859, 0.782, 0.621, BASE)
            f.box(trim, x, v - 1.376, 0.696, 0.881, 0.796, 0.073, '43485e')
            f.box(trim, x, v - 1.358, 3.197, 0.819, 0.79, 0.419, BASE)
            f.box(trim, x, v - 1.351, 3.222, 0.848, 0.821, 0.054, 'e9e6db')
            f.box(trim, x, v - 1.373, 6.886, 0.919, 0.79, 0.226, IVORY)
        # Dark backing and raised inset where the plaques hang. No inferred
        # names, floor labels or sign copy on the unidentified south row.
        x = 3.273 * side
        f.box(metal, x, v - 1.723, 1.843, 0.36, 0.083, 1.872, '6b5b48')
        f.box(metal, x, v - 1.776, 1.843, 0.297, 0.033, 1.801, '8f392d')
        lining(f, trim, side * 2.563, 1.725, 0.092, 3.421, 'e5dfd0')
        lining(f, trim, side * 2.551, 0.273, 0.161, 0.537, BASE)
        side_door(f, metal, side, side * 2.384)
        notice(f, metal, side, -3.449 * side)
        for y in (v + 1.34, v + 5.021, 0, 5.126, f.v1 - 1.556):
            f.box(trim, side * 2.492, y, 1.772, 0.192, 0.434, 3.522, IVORY)
            f.box(trim, side * 2.49, y, 0.291, 0.227, 0.469, 0.562, BASE)
        f.box(trim, side * 4.724, v - 0.48, 1.884, 3.827, 0.963, 3.694, 'e7e2d4')
        f.box(trim, side * 4.733, v - 0.514, 0.369, 3.859, 1.057, 0.721, BASE)
        f.box(trim, side * 4.67, v - 0.506, 3.192, 3.92, 1.074, 0.396, BASE)
        f.box(trim, side * 4.67, v - 0.508, 3.197, 3.92, 1.092, 0.051, IVORY)
        opening(f, metal, side * 4.998, v - 0.982, 0.887, 2.326, 1.932)

    # Portal spandrel and classroom windows, below the larger grey block.
    f.box(trim, 0, v - 0.419, 4.164, 6.158, 0.981, 0.879, 'a4a4ad')
    f.box(trim, 0, v - 0.447, 3.714, 6.169, 1.032, 0.082, '898886')
    f.box(trim, 0, v - 0.883, 4.597, 6.129, 0.18, 0.073, IVORY)
    f.box(trim, 0, v - 0.264, 5.461, 6.142, 0.595, 1.837, '464b45')
    for i in range(8):
        x = (i - 3.5) * 0.745
        f.window(
            metal,
            x,
            v - 0.602,
            4.636,
            0.725,
            1.63,
            ('41535e', '4e6064', '4b5653', '3d515e')[i % 4],
        )
        f.box(metal, x - 0.359, v - 0.674, 5.441, 0.041, 0.133, 1.689, '817867')
        f.window(metal, x, v - 0.659, 5.724, 0.73, 0.051, '968976')
        f.window(metal, x, v - 0.655, 5.802, 0.73, 0.409, '5c6b70')
    for sign in (-1, 1):
        f.box(trim, sign * 4.984, v - 0.315, 5.217, 3.855, 0.745, 3.605, STONE)
        opening(f, metal, sign * 4.884, v - 0.704, 4.54, 1.851, 1.706)
    # Deep sunshade and a continuous head returning across the pier tops.
    f.box(trim, -1.681, v - 1.062, 6.372, 16.598, 2.282, 0.164, CREAM)
    f.box(trim, -1.681, v - 2.151, 6.467, 16.694, 0.152, 0.104, 'afaca4')
    f.box(trim, -1.681, v - 0.473, 6.801, 16.686, 1.169, 0.811, '9b9ba1')
    f.box(trim, -1.681, v - 0.627, 8.691, 16.693, 1.912, 3.113, 'b0afba')
    f.box(trim, -1.681, v - 0.657, 10.272, 16.731, 1.971, 0.357, CREAM)
    for i in range(5):
        opening(f, metal, (i - 2) * 3.211 - 1.681, v - 1.593, 7.811, 1.721, 1.722)
    for z in (7.143, 7.558, 9.844):
        f.window(trim, -1.681, v - 1.589, z, 16.66, 0.025, '81818b')
    for i in range(5):
        f.window(
            trim, (i - 2.5) * 3.211 - 1.681, v - 1.59, 7.208, 0.018, 2.922, '9796a0'
        )


def ceiling(f, trim, metal, lights):
    lining(f, trim, 0, 3.655, 5.078, 0.325, 'e5dfce')
    for y in (-9.553, -6.569, -3.177, 0.0, 3.177, 6.569, 9.553):
        f.box(trim, 0, y, 3.429, 5.107, 0.318, 0.279, 'dbd5c8')
    for y in (-8.021, -1.562, 4.757, 10.489):
        for side in (-1, 1):
            x = side * 1.278
            f.box(metal, x, y, 3.464, 0.219, 1.13, 0.081, '8d8982')
            f.box(lights, x, y, 3.411, 0.159, 1.042, 0.049, 'ffe8c6')


def steps(f, trim, metal):
    v = f.v0
    # Small raised office to the right of the passage.
    for i in range(5):
        y = v - 2.181 - i * 0.319
        height = 0.893 - i * 0.154
        f.box(trim, 5, y, height * 0.5, 2.665, 0.326, height, '827e79')
        f.box(trim, 5, y, height + 0.006, 2.701, 0.352, 0.028, 'bcb6a9')
        f.box(trim, 5, y - 0.166, height - 0.057, 2.636, 0.019, 0.045, '574f46')
    f.box(trim, 5, v - 1.473, 0.442, 2.664, 1.147, 0.887, 'a6a6a1')
    f.box(trim, 5, v - 1.491, 0.898, 2.675, 1.114, 0.029, 'ccc4b5')
    for side in (-1, 1):
        for i in range(3):
            d = 2.088 + i * 0.753
            z = 0.893 - i * 0.349
            f.box(
                metal, 5 + side * 1.288, v - d, z + 0.37, 0.044, 0.044, 0.887, '706d61'
            )
        metal.line(
            f.point(5 + side * 1.288, v - 2.032, 1.736),
            f.point(5 + side * 1.288, v - 3.669, 0.973),
            0.038,
            '585b58',
            8,
        )
    for x in (4.884, 5.101):
        for z in (1.62, 2.057):
            f.box(metal, x, v - 1.075, z, 0.038, 0.124, 0.036, 'ad9879')
        f.box(metal, x, v - 1.123, 1.839, 0.028, 0.041, 0.483, 'c2b08a')


def south_portal(building):
    assert building['id'] == SOUTH
    f = Frame(building)
    trim, metal, lights = Mesh(), Mesh(), Mesh()
    court_piers(f, trim, metal)
    classroom_cooler(f, metal)
    open_stair(f, trim, metal)
    ceiling(f, trim, metal, lights)
    steps(f, trim, metal)
    return trim, metal, lights


def south_apron(f, ground, mesh):
    """Meet the through path inside the portal and the raised walk outside.

    The street lamp and two trees stay on the lawn, outside this return.
    The short wing of the apron runs inside the open stair as far as its foot.
    """
    strips = [
        -4.791,
        -4.51,
        -3.546,
        -2.47,
        -2.2,
        -1.93,
        -0.965,
        0,
        0.965,
        1.93,
        2.2,
        2.47,
        3.521,
        4.573,
        5.626,
        6.678,
        7.73,
        8.782,
        9.86,
        10.716,
        11.574,
        12.431,
        13.286,
        13.618,
    ]
    main = [4.93, 4.676, 4.329, 3.992, 3.19, 2.49, 1.658, 0.829, 0.0]

    def row(axes, d):
        # This matches the through strip exactly at d=0 and rises above
        # the slanted stone verge at the road. No coplanar strip beneath.
        rise = 0.062 + min(max(d / 4.14, 0), 1) * 0.124
        points = []
        for x in axes:
            e, n, _ = f.point(x, f.v0 - d, 0)
            points.append((e, n, ground(e, n) + rise))
        return points

    def skirt(a, b):
        def foot(p):
            return (*p[:2], p[2] - 0.225)

        mesh.face([foot(a), foot(b), b, a], '96978c')

    def surface(axes, distances):
        prev = row(axes, distances[0])
        for i, d in enumerate(distances[1:]):
            curr = row(axes, d)
            for j, x in enumerate(axes[:-1]):
                tone = ('c7bdab', 'cec5b3', 'c5bca9', 'c2baa9')[
                    (i * 3 + j + (i * j) % 5) % 4
                ]
                if x in (-2.2, 1.93):
                    tone = '808684'
                elif (
                    j in (0, len(axes) - 2)
                    or i in (1, 2)
                    and abs((axes[j] + axes[j + 1]) / 2) > 2.47
                ):
                    tone = '908c84' if i != 1 else 'b0a394'
                elif x in (-2.47, 2.2):
                    tone = 'b4b09e'
                mesh.face([prev[j], prev[j + 1], curr[j + 1], curr[j]], tone)
                if i == 0:
                    skirt(prev[j], prev[j + 1])
            skirt(curr[0], prev[0])
            skirt(prev[-1], curr[-1])
            prev = curr

    surface(strips, main)
    for i in range(4):
        a = row(strips[-6:], -0.863 * i)
        b = row(strips[-6:], -0.863 * (i + 1))
        for j in range(5):
            mesh.face(
                [a[j], a[j + 1], b[j + 1], b[j]], 'b6b5ab' if (j + i) % 2 else 'bcbcb1'
            )
