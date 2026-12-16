"""Library north entry. The two flights are visible in the 2022 and 2026 photos.

https://fls.gxu.edu.cn/info/1205/4151.htm
https://news.gxu.edu.cn/info/1002/43647.htm
The site file defines the graded apron, the original eight rises and the
level of the first landing. The portico projects beyond that grading line.
The inner rise, returns and joints are estimates from columns and door height.
"""

from geometry import Mesh

FRONT_ROW = 37.89
BACK_ROW = 31.55
INNER_COUNT = 6
INNER_RUN = 0.35
INNER_LIFT = 0.90
INNER_TOE = 36.26
UPPER_FRONT = INNER_TOE - (INNER_COUNT - 1) * INNER_RUN
OVERHANG = 2.28
RETURN = 10.70
SIDE_FRONT = 38.85


def stone_flight(m, cx, z, toe, count, run, rise, width, slab, edge, detail):
    # A single skin per flight, closed against its landing and the stone cheeks.
    left, right = cx - width / 2, cx + width / 2
    for i in range(count):
        y = toe - i * run
        high = z + (i + 1) * rise
        cap = 0.037 if detail else 0
        lip = 0.025 if detail else 0
        low = high - rise if i else z - 0.14
        m.face(
            [
                (left, y, low),
                (left, y, high - cap),
                (right, y, high - cap),
                (right, y, low),
            ],
            slab,
        )
        if detail:
            m.face(
                [
                    (left, y, high - cap),
                    (right, y, high - cap),
                    (right, y + lip, high - cap),
                    (left, y + lip, high - cap),
                ][::-1],
                edge,
            )
            m.face(
                [
                    (left, y + lip, high - cap),
                    (left, y + lip, high),
                    (right, y + lip, high),
                    (right, y + lip, high - cap),
                ],
                edge,
            )
        if i < count - 1:
            m.face(
                [
                    (left, y - run, high),
                    (right, y - run, high),
                    (right, y + lip, high),
                    (left, y + lip, high),
                ],
                slab,
            )
        elif detail:
            m.face(
                [
                    (left, y, high),
                    (right, y, high),
                    (right, y + lip, high),
                    (left, y + lip, high),
                ],
                slab,
            )


def _cheek(m, x, z, cap, stone, trim):
    # Each profile station names one finished point on the sloping plinth.
    w = 0.39
    for (a, u), (b, v) in zip(cap, cap[1:]):
        for pad, low, high, mat in (
            (0, (-0.19, -0.19), (u - 0.08, v - 0.08), stone),
            (0.035, (u - 0.08, v - 0.08), (u, v), trim),
        ):
            l, r = x - w / 2 - pad, x + w / 2 + pad
            p = [
                (t, y, z + h)
                for t in (l, r)
                for y, h in ((a, low[0]), (b, low[1]), (b, high[1]), (a, high[0]))
            ]
            for ids in (
                (0, 3, 2, 1),
                (4, 5, 6, 7),
                (3, 7, 6, 2),
                (0, 4, 7, 3),
                (1, 2, 6, 5),
                (0, 1, 5, 4),
            ):
                m.face([p[i] for i in ids], mat)


def _gallery(m, x0, x1, y, z, metal, detail):
    # Steel guards between the stair corners and the battered piers.
    def rail(a, b, r):
        m.line((a[0], y, z + a[1]), (b[0], y, z + b[1]), r, metal)

    for h in (0.135, 0.935):
        rail((x0, h), (x1, h), 0.038 if h > 0.5 else 0.025)
    bays = 6
    step = (x1 - x0) / bays
    for j in range(bays + 1):
        x = x0 + step * j
        rail((x, 0), (x, 0.94), 0.032)
        if detail and j < bays:
            for i in (-1, 1):
                for end in (0.15, 0.925):
                    rail(
                        (x + step / 2, end), (x + step * (0.5 + 0.25 * i), 0.535), 0.017
                    )
            for t in (0.16, 0.84):
                rail((x + step * t, 0.135), (x + step * t, 0.94), 0.014)


def north_steps(spec, z, C, detail):
    m = Mesh()
    cx = spec['centerX']
    ground = spec['landingHeight']
    upper = ground + INNER_LIFT
    w = spec['width'] / 2
    # Keep the existing flat site, spanning the apron up to the real column line.
    toe = spec['platformFrontY'] + spec['stepCount'] * spec['stepRun'] + OVERHANG
    front = toe - (spec['stepCount'] - 1) * spec['stepRun']
    back = spec['platformFrontY'] - spec['platformDepth']
    stone, trim, metal = C['libraryStone'], C['libraryLimestone'], C['metal']
    slab, top = C['libraryTread'], C['libraryLanding']
    inner = w - 0.39
    m.box(
        cx,
        (INNER_TOE + front) / 2,
        z + (ground - 0.16) / 2,
        2 * inner,
        front - INNER_TOE,
        ground + 0.16,
        slab,
    )
    m.box(
        cx,
        (back + UPPER_FRONT) / 2,
        z + (upper - 0.16) / 2,
        2 * RETURN,
        UPPER_FRONT - back,
        upper + 0.16,
        top,
    )
    stone_flight(
        m,
        cx,
        z,
        toe,
        spec['stepCount'],
        spec['stepRun'],
        spec['stepRise'],
        2 * inner,
        slab,
        trim,
        detail,
    )
    stone_flight(
        m,
        cx,
        z + ground,
        INNER_TOE,
        INNER_COUNT,
        INNER_RUN,
        INNER_LIFT / INNER_COUNT,
        2 * RETURN,
        top,
        slab,
        detail,
    )
    stations = [(SIDE_FRONT, upper), (front + 0.19, ground + 0.31), (toe + 0.13, 0.30)]
    for side in (-1, 1):
        x = cx + side * (w - 0.195)
        _cheek(m, x, z, stations, stone, trim)
        # The terraces continue past the elevated outermost pairs of columns.
        end = 21.2
        # Return the higher landing on either side of the inner flight.
        # This preserves access past the wing piers and behind the end columns.
        m.box(
            cx + side * (end + RETURN) / 2,
            (SIDE_FRONT + back) / 2,
            z + (upper - 0.16) / 2,
            end - RETURN,
            SIDE_FRONT - back,
            upper + 0.16,
            top,
        )
        _gallery(
            m,
            cx + side * (w - 0.195),
            cx + side * 21.09,
            SIDE_FRONT - 0.075,
            z + upper,
            metal,
            detail,
        )
        u = cx + side * (RETURN + 0.08)
        for h in (0.135, 0.935):
            m.line(
                (x, SIDE_FRONT - 0.075, z + upper + h),
                (u, SIDE_FRONT - 0.075, z + upper + h),
                0.035,
                metal,
            )
            m.line(
                (u, SIDE_FRONT - 0.075, z + upper + h),
                (u, UPPER_FRONT, z + upper + h),
                0.035,
                metal,
            )
        for j in range(5):
            y = UPPER_FRONT + (SIDE_FRONT - 0.075 - UPPER_FRONT) * j / 4
            m.line((u, y, z + upper), (u, y, z + upper + 0.94), 0.032, metal)
        # Two handrails follow the rake. Posts stand on the coping, not the treads.
        for a, b in zip(stations, stations[1:]):
            for h in (0.39, 0.78) if detail else (0.78,):
                m.line(
                    (x, a[0], z + a[1] + h), (x, b[0], z + b[1] + h), 0.036, metal, 8
                )
        for a, b in zip(stations, stations[1:]):
            for t in (0, 0.5) if (b[0] - a[0]) > 1.5 else (0,):
                y = a[0] + (b[0] - a[0]) * t
                h = z + a[1] + (b[1] - a[1]) * t
                m.line((x, y, h), (x, y, h + 0.78), 0.032, metal)
        y, h = stations[-1]
        m.line((x, y, z + h), (x, y, z + h + 0.78), 0.032, metal)
    return m
