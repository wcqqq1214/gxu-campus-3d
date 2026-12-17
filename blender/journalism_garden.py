"""Return through the glazed link into Huicui's open inner court.

The central void and tree centre are retained. Paving, planting, lights
and inward-facing joinery are estimates, scaled to the two wing grids.
"""

from court_garden import hedge, shrub
from court_surfaces import grid, skirt, stations
from geometry import Mesh


def court_surface(rear, z):
    # The five metre opening has a 69 mm floor, measured in the local frame.
    # The final centimetres at the jamb must not close the adjacent window.
    m = Mesh()
    a, b = -3.91, 16.75
    c, d = -rear + 0.119, rear - 0.03
    p, q = -1.653, 14.178
    s, t = -9.145, rear - 4.91
    xs = stations(a, p, 0.579) + stations(p, q, 0.736)[1:] + stations(q, b, 0.558)[1:]
    ys = stations(c, s, 0.577) + stations(s, t, 0.636)[1:] + stations(t, d, 0.642)[1:]

    def color(x, y):
        edge = min(abs(x - a), abs(y - c), abs(y - d), abs(b - x) if y < t else 10)
        if edge < 0.32:
            return '938b7b'
        return ('c7bfaf', 'bdb7ab', 'bfb7a9', 'c3bcae', 'c9c1ae')[
            int(x * 14 - y * 3) % 5
        ]

    def surface(u, v):
        return z + 0.069

    sides = Mesh()
    for y, n in zip(ys, ys[1:]):
        for x, u in zip(xs, xs[1:]):
            if p < 0.5 * (x + u) < q and s < 0.5 * (y + n) < t:
                continue
            grid(m, (x, u), (y, n), surface, color)
    grid(m, [b, 16.82], stations(t, d, 0.481), surface, color)
    for outline in [[(p, s), (p, t), (q, t), (q, s), (p, s)], [(a, d), (a, c), (b, c)]]:
        skirt(sides, [(u, v, z + 0.069) for u, v in outline], 0.144, '8e8476')
    return m, sides


def sleeve(trim, glow, x, y, level, diameter=0.297):
    trim.cylinder(x, y, level - 0.052, 0.636 * diameter, 0.114, '596268', 14)
    trim.cylinder(x, y, level - 0.105, 0.612 * diameter, 0.024, 'b9b7b0', 14)
    glow.cylinder(x, y, level - 0.12, diameter * 0.5, 0.02, 'ffe9c2', 14)


def return_glass(trim, z, rear):
    # The existing plain glazing continues into the passage. Actual solid
    # aluminium transoms wrap this corner between the two masonry wings.
    a = rear - 5
    step = (2 * rear - 5) / 10
    for i in range(11):
        trim.box(16.711, a - i * step, z + 4.095, 0.139, 0.098, 8.122, '879098')
    for h in (0.388, 2.951, 5.336, 8.057):
        trim.box(16.72, -2.501, z + h, 0.101, 2 * rear - 5, 0.118, '868e90')
    for j in range(13):
        trim.box(16.82 + 2.051 * j, a + 0.072, z + 3.099, 0.094, 0.152, 6.079, '717a80')
    for h in (0.386, 2.95, 5.333, 6.09):
        trim.box(29.146, a + 0.051, z + h, 24.826, 0.123, 0.108, '8c9598')
    trim.box(29.225, a + 0.094, z + 0.193, 24.91, 0.206, 0.258, '6b6964')
    # Sills and rainwater pipes break up the windowless strips.
    for sign in (-1, 1):
        y = sign * (rear - 0.172)
        for i in range(5):
            x = -2 + 4 * i
            for height in (2.8, 6.1):
                trim.box(x, y, z + height - 1.242, 2.455, 0.19, 0.099, 'ada89f')
        for i in (0, 4):
            x = -0.483 + i * 3.875
            trim.cylinder(x, y, z + 5.96, 0.076, 11.87, '979690', 10)
            for h in (0.47, 3.912, 7.584, 11.357):
                trim.cylinder(x, y, z + h, 0.089, 0.095, '676d6c', 10)
                trim.box(x, y + sign * 0.084, z + h, 0.164, 0.184, 0.069, '767d7e')


def inner(frame, ground, rear, z, entry):
    paving, trim = court_surface(rear, z)
    plants, light = Mesh(), Mesh()
    return_glass(trim, z, rear)
    # Open on the east. The planted ground and tree base remain unobstructed.
    for a, b in [
        ((-1.036, 5.633), (-1.036, -8.347)),
        ((-1.036, -8.347), (11.352, -8.347)),
        ((13.532, -6.962), (13.532, 5.557)),
        ((12.584, 6.456), (2.841, 6.456)),
    ]:
        hedge(
            plants,
            [(*u, ground(*frame.xy(*u)) - 0.041) for u in (a, b)],
            0.686,
            0.519,
            flowers=a[0] > 5,
        )
    for x, y, r in (
        (1.06, 4.062, 0.835),
        (2.588, 3.29, 0.69),
        (10.64, -6.192, 0.721),
        (11.569, -4.766, 0.825),
        (11.881, 4.882, 0.941),
    ):
        shrub(
            plants, x, y, ground(*frame.xy(x, y)) - 0.048, r, 1.358 * r, lime=x > 11.5
        )
    # Ceiling lights and control joints are kept above the full 4.88 m walk.
    for i in range(7):
        x = 18.231 + i * 3.64
        trim.box(x + 1.29, rear - 2.49, z + 6.144, 0.025, 4.921, 0.04, '8c8d86')
        for side in (-1, 1):
            sleeve(trim, light, x, rear - 2.49 + side * 1.11, z + 6.16)
    for side in (-1, 1):
        trim.box(
            29.22, rear - 2.49 + side * 1.851, z + 6.142, 24.873, 0.029, 0.042, '888883'
        )

    # Brush strips, astragals and rosettes on the two leaves inside the
    # stone doorway. No department or tenant names are inferred.
    x = entry['east'] - 2.35
    y = entry['south'] + 2.75
    for sign in (-1, 1):
        yy = y + sign * 0.596
        for h in (0.589, 3.291):
            trim.box(x + 0.092, yy, z + h, 0.118, 1.128, 0.108, '555c5e')
        for k in (-1, 1):
            trim.box(
                x + 0.103, yy + k * 0.542, z + 1.933, 0.136, 0.067, 2.689, '424b50'
            )
        for h in (1.373, 2.145):
            trim.box(x + 0.159, y + sign * 0.166, z + h, 0.182, 0.035, 0.042, 'c1b598')
        trim.cylinder(x + 0.245, y + sign * 0.166, z + 1.772, 0.023, 0.998, 'babfc1', 9)
    for i in range(3):
        trim.box(
            x + 2.691 - i * 0.32, y, z + 0.164 + 0.16 * i, 0.022, 5.416, 0.011, '7a7873'
        )
    for i in (-1, 0, 1):
        sleeve(trim, light, x + 1.434, y + i * 1.533, z + 8.03)
    yield 'inner', '中庭 · 回廊步道', frame.place(paving), 'roads', {}
    yield (
        'inner-trim',
        '中庭 · 幕墙分隔与教学翼五金',
        frame.place(trim),
        'buildings',
        {},
    )
    yield 'inner-lights', '中庭 · 门廊筒灯', frame.place(light), 'buildings', {}
    yield 'inner-hedge', '中庭 · 窗下绿篱', frame.place(plants), 'vegetation', {}
