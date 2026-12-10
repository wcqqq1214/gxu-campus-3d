"""Photo-calibrated additions to the civil engineering college and Shaw buildings.

The published catalogue keeps the mapped massing and the calibrated facade
rules. This module adds the components the photographs show but the catalogue
has no field for, and suppresses the generic window grid where a photographed
opening replaces it. Every dimension here is a photograph-constrained estimate;
the sources and the measurements are listed in work/civil-bld/report.md.
"""

import math

from geometry import Mesh

CIVIL = 'relation/12875606'
SHAW = 'relation/12875607'
IDS = (CIVIL, SHAW)

ANNEX = 'southwest-annex'
TERRACE = 'southwest-terrace'
NORTH = 'north-rear'
WEST_LINK = 'west-connector'

# The north aerial shows charcoal roof decks on the main block and east link,
# with light parapets and a red tiled roof on the separate north wing.
AERIAL_ROOF_DECKS = ('south-main', 'east-connector')
AERIAL_ROOF_FINISH = 'civilCharcoalRoof'

# Common east roof edge from the registered north oblique and satellite views.
WEST_LINK_COURT_EASTING = -523.5

SOUTH_TOWER_PANEL = 'upper-entry-glazing'
SOUTH_TOWER_COLUMNS = 12
SOUTH_TOWER_ROWS = 14
# The archive shows three vertical stacks of operable panes, indexed east to
# west and top to bottom. Capture the clearly open positions in that view.
SOUTH_TOWER_RECESSES = {
    1: (6, 10),
    3: (2, 6, 10),
    5: (6, 10),
    9: (2, 6, 10),
    11: (6, 10),
}


def south_tower_curtain(form, z, C, detail):
    """One continuous south curtain wall across the main wall and roof crown."""
    crown = form['roofCrown']
    panel = next(
        p
        for facade in form['facades']
        for p in facade['rule'].get('panels', ())
        if p.get('id') == SOUTH_TOWER_PANEL
    )
    mesh = Mesh()
    a, u, v = crown['corner'], crown['u'], crown['v']
    left, right = 0.10, crown['frontEnd']
    top, bottom = crown['glassTop'], panel['bottom']
    cell_width = (right - left) / SOUTH_TOWER_COLUMNS
    row_height = (top - bottom) / SOUTH_TOWER_ROWS
    pane_depth, recess_depth = 0.24, 0.06

    def at(s, h, out):
        return (a[0] + u[0] * s - v[0] * out, a[1] + u[1] * s - v[1] * out, z + h)

    def rectangle(s0, s1, lo, hi, depth):
        return [
            at(s0, lo, depth),
            at(s0, hi, depth),
            at(s1, hi, depth),
            at(s1, lo, depth),
        ]

    # Far glazing and its frame share a plane. Wider flat strips preserve the
    # grid at aerial scale without overlapping the pane faces.
    far_bar_width = 0.12
    half_bar = far_bar_width / 2

    def strip(center, low, high):
        start = min(high - far_bar_width, max(low, center - half_bar))
        return start, start + far_bar_width

    columns = [
        strip(left + col * cell_width, left, right)
        for col in range(SOUTH_TOWER_COLUMNS + 1)
    ]
    rows = [
        strip(top - row * row_height, bottom, top)
        for row in range(SOUTH_TOWER_ROWS + 1)
    ]

    def pane(first, last, lo, hi):
        mesh.face(
            rectangle(
                left + first * cell_width, left + last * cell_width, lo, hi, pane_depth
            ),
            C['glass'],
        )

    for row in range(SOUTH_TOWER_ROWS):
        hi, lo = top - row * row_height, top - (row + 1) * row_height
        recesses = SOUTH_TOWER_RECESSES.get(row, ())
        if not detail:
            for col in range(SOUTH_TOWER_COLUMNS):
                if col not in recesses:
                    mesh.face(
                        rectangle(
                            columns[col][1], columns[col + 1][0],
                            rows[row + 1][1], rows[row][0], pane_depth,
                        ),
                        C['glass'],
                    )
        first = 0
        for col in recesses:
            if detail:
                pane(first, col, lo, hi)
            s0, s1 = left + col * cell_width, left + (col + 1) * cell_width
            front = rectangle(s0, s1, lo, hi, pane_depth)
            back = rectangle(s0, s1, lo, hi, recess_depth)
            mesh.face(back, C['dark'])
            for i, j in ((0, 1), (1, 2), (2, 3), (3, 0)):
                mesh.face([front[i], front[j], back[j], back[i]], C['dark'])
            first = col + 1
        if detail:
            pane(first, SOUTH_TOWER_COLUMNS, lo, hi)

    # Turn the outer frame back to the original wall plane at the glazing edges.
    rim = rectangle(left, right, bottom, top, pane_depth)
    wall = rectangle(left, right, bottom, top, 0)
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 0)):
        mesh.face([rim[j], rim[i], wall[i], wall[j]], C['dark'])

    if detail:
        angle = math.atan2(u[1], u[0])
        bar_width = 0.07

        def bar(s, h, width, height):
            x, y, zz = at(s, h, pane_depth)
            mesh.box(x, y, zz, width, 0.09, height, C['dark'], angle)

        for col in range(SOUTH_TOWER_COLUMNS + 1):
            s = min(
                right - bar_width / 2,
                max(left + bar_width / 2, left + col * cell_width),
            )
            bar(s, (top + bottom) / 2, bar_width, top - bottom)
        for row in range(SOUTH_TOWER_ROWS + 1):
            h = min(
                top - bar_width / 2, max(bottom + bar_width / 2, top - row * row_height)
            )
            # Individual runs meet the vertical mullions without coplanar overlap.
            for col in range(SOUTH_TOWER_COLUMNS):
                start = left + col * cell_width + bar_width * (0.5 if col else 1)
                end = left + (col + 1) * cell_width
                end -= bar_width * (1 if col == SOUTH_TOWER_COLUMNS - 1 else 0.5)
                bar((start + end) * 0.5, h, end - start, bar_width)
    else:
        for start, end in columns:
            mesh.face(rectangle(start, end, bottom, top, pane_depth), C['dark'])
        for lo, hi in rows:
            for (_, start), (end, _) in zip(columns, columns[1:]):
                mesh.face(rectangle(start, end, lo, hi, pane_depth), C['dark'])
    return mesh


# The north wing's open ground-floor colonnade and its two upper corridors.
# The north street view shows six bays between the two end blocks, square
# ground columns, slim posts above and solid beige balustrades with planters.
CORRIDOR_DEPTH = 2.0
CORRIDOR_BAYS = 6
STOREY = 3.6
SLAB = 0.18
# The design institute's corner entrance on the east front of the north wing.
# Distances along the east front measured from the north-east corner.
ENTRANCE_FROM = 1.1
ENTRANCE_TO = 4.7
PIER_FROM = 0.0
ARCH_RADIUS = 1.95
ARCH_BAND = 0.45
PLATES = ('广西大学设计研究院', '广西南宁高图设计咨询有限公司')

# The annex's cantilevered roof plate. Its top is the terrace part's roof
# level (7.2 m) rounded to the photographed 7.4 m; the east street view puts
# the underside about 3.5 m above the 2.52 m stair landing.
EAVE_BOTTOM = 6.0
EAVE_TOP = 7.4
# The south street view looks up into a soffit about as deep as the storey is
# tall; the east view shows a shorter overhang above the stairs.
EAVE_SOUTH = 3.6
EAVE_EAST = 2.8
# The plate stops short of the walls' outer faces so that no face is coplanar
# with a wall or with the terrace parapet the plate swallows.
EAVE_INSET = 0.15
# The upstand that closes the plate's west end, seen in the south-west view.
EAVE_FIN = 0.9

# Piers under the plate: 0.7 m wide, 0.6 m proud, with a two-step bracket.
PIER_WIDTH = 0.7
PIER_PROJECTION = 0.6
PIER_STEP = 0.35
PIER_STEP_HEIGHT = 0.45
PIER_SPACING = 5.15
# Piers start inside the wall and end inside the plate, so neither end face is
# coplanar with the wall or the plate's underside.
PIER_EMBED = 0.1

# The storey under the plate. The south street view shows one tall storey with
# dark multi-pane windows and a dark red-brown double door; the window heads
# sit just under the soffit.
WINDOW_SILL = 1.2
WINDOW_HEAD = 4.4
WINDOW_WIDTH = 3.0
SMALL_SILL = 1.7
SMALL_HEAD = 3.6
SMALL_WIDTH = 1.3
DOOR_WIDTH = 2.6
DOOR_HEIGHT = 2.9
# The east front's storey stands on the 2.52 m stair landing.
TERRACE_FLOOR = 2.52
EAST_SILL = 3.1
EAST_HEAD = 5.7
EAST_WINDOW_WIDTH = 2.6

# The round window and the door of the annex's east front, measured on the
# south-east street view: window centre about 4.0 m above the forecourt,
# diameter about 2.0 m; the door serves the upper stair flight.
WINDOW_CENTER = 4.0
WINDOW_RADIUS = 1.0
WINDOW_SIDES = 24
STAIR_DOOR_WIDTH = 2.0
STAIR_DOOR_HEIGHT = 2.4
STAIR_DOOR_OFFSET = 3.2


def annex_front(b):
    """Corners of the annex's single-storey front, west to east."""
    parts = {p['id']: p for p in b['form']['parts']}
    ring = parts[ANNEX]['polygons'][0][0]
    terrace = parts[TERRACE]['polygons'][0][0]
    # ring[2] is the annex's south-west corner and ring[3] its south-east one;
    # ring[5] is the notch that ends the front's east wall and terrace[2] the
    # north-east corner of the front's east wall.
    return {
        'west': ring[2][0],
        'south': (ring[2][1] + ring[3][1]) / 2,
        'north': (ring[5][1] + terrace[2][1]) / 2,
        'east': terrace[1][0],
    }


def suppresses(b, facade):
    """True where a photographed opening replaces the generic window grid."""
    if b['id'] != CIVIL or facade.get('part') not in (ANNEX, TERRACE):
        return False
    nx, ny = facade['normal']
    # The annex's south wall and the terrace's two street fronts.
    return ny < -0.9 or (facade['part'] == TERRACE and nx > 0.9)


def north_wing(facades):
    """The north wing's outer facades by edge."""
    return {
        f['edge']: f
        for f in facades
        if f['part'] == NORTH and f.get('ring', 0) == 0
    }


def fit_west_link(form):
    """Narrow the west link on its courtyard side, keeping both end joints."""
    part = next(p for p in form['parts'] if p['id'] == WEST_LINK)
    ring = part['polygons'][0][0]
    west_south, old_south, old_north, west_north = ring[:4]
    x = WEST_LINK_COURT_EASTING
    south, north = [
        [x, west[1] + (east[1] - west[1]) * (x - west[0]) / (east[0] - west[0])]
        for west, east in ((west_south, old_south), (west_north, old_north))
    ]
    # The original roof triangulation still spans the same ordered corners.
    fitted = {**part, 'polygons': [[[west_south, south, north, *ring[3:]]]]}
    facades = [
        {**f, 'start': north, 'end': south, 'normal': [1.0, 0.0]}
        if f['part'] == WEST_LINK and f['start'] == old_north and f['end'] == old_south
        else f
        for f in form['facades']
    ]
    return {
        **form,
        'parts': [fitted if p is part else p for p in form['parts']],
        'facades': facades,
    }


def civil_bld_facades(facades):
    """Photographed rules for the facades the published catalogue leaves generic."""
    out = []
    for facade in facades:
        rule = facade['rule']
        if facade['part'] == NORTH and facade.get('ring', 0) == 0:
            if facade['edge'] == 13:
                length = math.dist(facade['start'], facade['end'])
                rule = {**rule, 'openCorridor': corridor_rule(rule['openCorridor'], length)}
            elif facade['edge'] in (12, 14, 16):
                # The roller shutter, the blank lane wall and the corner
                # entrance replace these three generic window grids.
                rule = {**rule, 'windows': False}
        out.append({**facade, 'rule': rule})
    return out


def corridor_rule(rule, length):
    """One colonnade storey plus two corridor storeys on the north front."""
    inset = rule['endInset']
    lo, hi = inset, length - inset
    bay = (hi - lo) / CORRIDOR_BAYS
    openings = []
    for i in range(CORRIDOR_BAYS):
        centre = lo + bay * (i + 0.5)
        for offset in (-1.05, 1.05):
            t = (centre + offset) / length
            openings.append(
                {'kind': 'window', 't': t, 'width': 1.3, 'height': 1.5, 'sill': 1.0, 'levels': [1, 2]}
            )
            door = i in (0, CORRIDOR_BAYS - 1) and offset < 0
            openings.append(
                {
                    'kind': 'door' if door else 'window',
                    't': t,
                    'width': 1.4,
                    'height': 2.5,
                    'sill': 0.05,
                    'levels': [0],
                }
            )
    return {
        **rule,
        'depth': CORRIDOR_DEPTH,
        'firstLevel': 0,
        'lastLevel': 2,
        'piers': {'bays': CORRIDOR_BAYS, 'width': 0.28, 'depth': 0.3, 'firstLevel': 1},
        'finish': {'wall': 'white', 'rail': 'stoneWarm'},
        'openings': openings,
    }


def civil_annex_front(b, z, C, detail):
    """The annex's cantilevered eave, its piers and the fronts' openings."""
    m = Mesh()
    f = annex_front(b)
    west, south, north, east = f['west'], f['south'], f['north'], f['east']
    eave(m, west, south, north, east, z, C)

    # South front: eight piers land on both corners and every 5.16 m between.
    length = east - west
    count = round(length / PIER_SPACING)
    bay = length / count
    for i in range(count + 1):
        pier(m, west + bay * i, south, 0, -1, z, C)
    # The bays the street views show, west to east: blank wall, the double
    # door, a small window beside a wide one, three wide windows, and the
    # terrace's own south face with a small window.
    centre = lambda i: west + bay * (i + 0.5)
    for i in (3, 4, 5):
        window(m, centre(i), south, 0, -1, z + WINDOW_SILL, z + WINDOW_HEAD, WINDOW_WIDTH, C, detail)
    window(m, centre(2) + 0.85, south, 0, -1, z + WINDOW_SILL, z + WINDOW_HEAD, 2.6, C, detail)
    window(m, centre(2) - 1.5, south, 0, -1, z + SMALL_SILL, z + SMALL_HEAD, SMALL_WIDTH, C, detail)
    door(m, centre(1), south, 0, -1, z, DOOR_WIDTH, DOOR_HEIGHT, C, detail)
    window(m, centre(6) + 0.4, south, 0, -1, z + SMALL_SILL, z + SMALL_HEAD, SMALL_WIDTH, C, detail)

    # East front: piers at both ends and between the windows and the round
    # window, two wide windows, the round window and the stair door.
    pier(m, east, south, 1, 0, z, C)
    pier(m, east, north, 1, 0, z, C)
    pier(m, east, south + 6.8, 1, 0, z, C)
    for offset in (2.4, 5.1):
        window(
            m,
            east,
            south + offset,
            1,
            0,
            z + EAST_SILL,
            z + EAST_HEAD,
            EAST_WINDOW_WIDTH,
            C,
            detail,
        )
    mid = (south + north) / 2
    round_window(m, east, mid, z + WINDOW_CENTER, 1, 0, C, detail)
    door(m, east, mid + STAIR_DOOR_OFFSET, 1, 0, z + TERRACE_FLOOR, STAIR_DOOR_WIDTH, STAIR_DOOR_HEIGHT, C, detail)
    return m


def eave(m, west, south, north, east, z, C):
    """The plate over the south and east fronts, with its west end upstand."""
    inset = EAVE_INSET
    x0 = west + inset
    bottom, top = z + EAVE_BOTTOM, z + EAVE_TOP
    # Two convex pieces keep the plate planar without a concave polygon the
    # exporter would have to triangulate across the annex.
    pieces = [
        [(x0, south - EAVE_SOUTH), (east + EAVE_EAST, south - EAVE_SOUTH), (east + EAVE_EAST, south + inset), (x0, south + inset)],
        [(east - inset, south + inset), (east + EAVE_EAST, south + inset), (east + EAVE_EAST, north), (east - inset, north)],
    ]
    for piece in pieces:
        m.face([(x, y, top) for x, y in piece], C['paleRoof'])
        m.face([(x, y, bottom) for x, y in reversed(piece)], C['white'])
    outline = [
        (x0, south - EAVE_SOUTH),
        (east + EAVE_EAST, south - EAVE_SOUTH),
        (east + EAVE_EAST, north),
        (east - inset, north),
        (east - inset, south + inset),
        (x0, south + inset),
    ]
    for a, c in zip(outline, outline[1:] + outline[:1]):
        m.face(
            [
                (a[0], a[1], bottom),
                (c[0], c[1], bottom),
                (c[0], c[1], top),
                (a[0], a[1], top),
            ],
            C['white'],
        )
    m.box(
        x0 + 0.15,
        (south - EAVE_SOUTH + south + inset) / 2,
        top + EAVE_FIN / 2,
        0.3,
        EAVE_SOUTH + inset,
        EAVE_FIN,
        C['stone'],
    )


def pier(m, x, y, nx, ny, z, C):
    """A pier from the ground into the plate, with a two-step bracket on top."""
    theta = math.atan2(ny, nx) + math.pi / 2
    height = EAVE_BOTTOM + PIER_EMBED
    depth = PIER_PROJECTION + PIER_EMBED
    # The pier runs from PIER_EMBED inside the wall to PIER_PROJECTION outside.
    m.box(
        x + nx * (depth / 2 - PIER_EMBED),
        y + ny * (depth / 2 - PIER_EMBED),
        z + height / 2,
        PIER_WIDTH,
        depth,
        height,
        C['stone'],
        theta,
    )
    for step in (1, 2):
        # Each step widens the pier towards the plate, the lower one further.
        step_depth = depth + PIER_STEP * step
        step_top = EAVE_BOTTOM + PIER_EMBED
        step_bottom = step_top - PIER_STEP_HEIGHT * (3 - step)
        m.box(
            x + nx * (step_depth / 2 - PIER_EMBED),
            y + ny * (step_depth / 2 - PIER_EMBED),
            z + (step_top + step_bottom) / 2,
            PIER_WIDTH,
            step_depth,
            step_top - step_bottom,
            C['stone'],
            theta,
        )


def window(m, x, y, nx, ny, z0, z1, width, C, detail, *, cols=3, rows=3):
    """A dark multi-pane window: white frame, dark glass, glazing bars."""
    theta = math.atan2(ny, nx) + math.pi / 2
    height = z1 - z0
    tx, ty = -ny, nx
    m.box(x + nx * 0.03, y + ny * 0.03, (z0 + z1) / 2, width, 0.06, height, C['white'], theta)
    m.box(x + nx * 0.04, y + ny * 0.04, (z0 + z1) / 2, width - 0.16, 0.08, height - 0.16, C['dark'], theta)
    if not detail:
        return
    for i in range(1, cols):
        offset = (i / cols - 0.5) * (width - 0.16)
        m.box(
            x + nx * 0.05 + tx * offset,
            y + ny * 0.05 + ty * offset,
            (z0 + z1) / 2,
            0.05,
            0.1,
            height - 0.16,
            C['white'],
            theta,
        )
    for j in range(1, rows):
        level = z0 + 0.08 + (height - 0.16) * j / rows
        m.box(x + nx * 0.05, y + ny * 0.05, level, width - 0.16, 0.1, 0.05, C['white'], theta)


def door(m, x, y, nx, ny, z0, width, height, C, detail):
    """A dark red-brown double door in a pale surround."""
    theta = math.atan2(ny, nx) + math.pi / 2
    m.box(x + nx * 0.025, y + ny * 0.025, z0 + (height + 0.15) / 2, width + 0.3, 0.05, height + 0.15, C['stone'], theta)
    m.box(x + nx * 0.04, y + ny * 0.04, z0 + height / 2, width, 0.08, height, C['wood'], theta)
    if detail:
        m.box(x + nx * 0.05, y + ny * 0.05, z0 + height / 2, 0.05, 0.1, height, C['wood'], theta)


def round_window(m, x, y, zc, nx, ny, C, detail):
    """A round window: white ring proud of the wall, dark glass inside it."""
    tx, ty = -ny, nx
    n = WINDOW_SIDES
    ring = WINDOW_RADIUS + 0.12
    outer, inner = [], []
    for i in range(n):
        angle = math.tau * i / n
        u, v = math.cos(angle), math.sin(angle)
        outer.append((tx * ring * u, ty * ring * u, ring * v))
        inner.append((tx * WINDOW_RADIUS * u, ty * WINDOW_RADIUS * u, WINDOW_RADIUS * v))
    proud, glass = 0.08, 0.03

    def point(local, out):
        return (x + local[0] + nx * out, y + local[1] + ny * out, zc + local[2])

    for i in range(n):
        j = (i + 1) % n
        m.face(
            [point(outer[i], proud), point(outer[j], proud), point(inner[j], proud), point(inner[i], proud)],
            C['white'],
        )
        # The ring's rim closes the gap back to the wall.
        m.face(
            [point(outer[i], 0), point(outer[j], 0), point(outer[j], proud), point(outer[i], proud)],
            C['white'],
        )
        m.face(
            [point(inner[i], glass), point(inner[j], glass), (x + nx * glass, y + ny * glass, zc)],
            C['dark'],
        )
    if detail:
        # The grille the street view shows: three vertical bars.
        for offset in (-0.5, 0.0, 0.5):
            half = math.sqrt(max(0.0, WINDOW_RADIUS**2 - offset**2))
            m.box(
                x + nx * 0.06 + tx * offset,
                y + ny * 0.06 + ty * offset,
                zc,
                0.05,
                0.05,
                half * 2,
                C['white'],
            )


def civil_design_institute(b, z, C, detail):
    """The north wing: its colonnade, lane walls and corner entrance."""
    m = Mesh()
    wing = north_wing(b['form']['facades'])
    beige = C.get('stoneWarm', C['stone'])
    ochre = C.get('eastNorthPier', beige)
    brass = C.get('collegeBronze', C.get('sixthBronze', beige))

    def frame(facade):
        a, c = facade['start'], facade['end']
        length = math.dist(a, c)
        u = [(c[k] - a[k]) / length for k in (0, 1)]
        n = facade['normal']
        theta = math.atan2(u[1], u[0])
        return (
            lambda t, d: (a[0] + u[0] * t - n[0] * d, a[1] + u[1] * t - n[1] * d),
            length,
            n,
            theta,
        )

    # North front: square ground columns under the first slab, ochre rear
    # walls in the two corridors and the planters on the top balustrade.
    point, length, n, theta = frame(wing[13])
    inset = wing[13]['rule']['openCorridor']['endInset']
    lo, hi = inset, length - inset
    bay = (hi - lo) / CORRIDOR_BAYS
    for i in range(CORRIDOR_BAYS + 1):
        x, y = point(lo + bay * i, 0.25)
        m.box(x, y, z + (STOREY - SLAB) / 2, 0.5, 0.5, STOREY - SLAB, C['white'], theta)
    for level in (1, 2):
        x, y = point((lo + hi) / 2, CORRIDOR_DEPTH - 0.01)
        m.box(x, y, z + level * STOREY + (STOREY - SLAB) / 2, hi - lo, 0.02, STOREY - SLAB, ochre, theta)
    if detail:
        for i in range(CORRIDOR_BAYS):
            x, y = point(lo + bay * (i + 0.5), 0.07)
            m.box(x, y, z + 2 * STOREY + 0.9 + 0.17, bay * 0.72, 0.3, 0.34, C['leaf2'], theta)

    # The north-east block's north wall: red brick facing on the ground storey.
    point, length, n, theta = frame(wing[15])
    x, y = point(length / 2, -0.015)
    m.box(x, y, z + STOREY / 2, length, 0.03, STOREY, C['red'], theta)

    # The north-west block's lane wall: a roller shutter over a parapet.
    point, length, n, theta = frame(wing[12])
    x, y = point(length / 2, -0.075)
    m.box(x, y, z + STOREY + 0.45, length - 0.5, 0.15, 0.9, beige, theta)
    x, y = point(length / 2, -0.03)
    m.box(x, y, z + STOREY + 0.9 + 1.0, length - 0.8, 0.06, 2.0, C['wood'], theta)

    # The north-east block's lane wall: one small barred ground-floor window.
    point, length, n, theta = frame(wing[14])
    window(m, *point(1.7, 0), n[0], n[1], z + 1.5, z + 2.8, 1.2, C, detail, cols=2, rows=2)

    # The east front: the corner entrance, then three window bays. The corner
    # is the facade's northern end, whichever way the ring runs.
    point, length, n, theta = frame(wing[16])
    if wing[16]['end'][1] > wing[16]['start'][1]:
        corner = lambda d: length - d
    else:
        corner = lambda d: d
    for bay_centre in (7.85, 12.35, 16.85):
        for offset in (-1.0, 1.0):
            for level in range(3):
                floor = z + level * STOREY
                window(
                    m,
                    *point(corner(bay_centre + offset), 0),
                    n[0],
                    n[1],
                    floor + 1.0,
                    floor + 2.6,
                    1.5,
                    C,
                    detail,
                    cols=2,
                    rows=2,
                )
    x, y = point(corner((ENTRANCE_TO + 0.5) / 2), -0.015)
    m.box(x, y, z + STOREY / 2, ENTRANCE_TO + 0.5, 0.03, STOREY, C['red'], theta)
    entrance(m, lambda t, d: point(corner(t), d), n, z, C, detail, brass)
    return m


def entrance(m, point, n, z, C, detail, brass):
    """The glazed corner entrance, its red arch and the two nameplates."""
    centre = (ENTRANCE_FROM + ENTRANCE_TO) / 2
    width = ENTRANCE_TO - ENTRANCE_FROM
    theta = math.atan2(n[0], -n[1])
    x, y = point(centre, -0.03)
    m.box(x, y, z + 1.78, width, 0.06, 3.46, C['dark'], theta)
    for offset in (-width / 2, -width / 6, width / 6, width / 2):
        x, y = point(centre + offset, -0.05)
        m.box(x, y, z + 1.78, 0.07, 0.1, 3.46, C['white'], theta)
    x, y = point(centre, -0.05)
    m.box(x, y, z + 2.45, width, 0.1, 0.07, C['white'], theta)
    # Two door leaves with the red New Year squares the street view shows.
    for offset in (-0.45, 0.45):
        x, y = point(centre + offset, -0.04)
        m.box(x, y, z + 1.15, 0.86, 0.08, 2.3, C['dark'], theta)
        x, y = point(centre + offset, -0.07)
        m.box(x, y, z + 1.5, 0.38, 0.06, 0.38, C['gateRed'], theta)

    # The arch: a flat red band with its rim, and dark glass inside it.
    spring = z + STOREY
    inner = ARCH_RADIUS - ARCH_BAND
    steps = 14
    proud = 0.07

    def arch_point(radius, angle, out):
        x, y = point(centre + radius * math.cos(angle), -out)
        return (x, y, spring + radius * math.sin(angle))

    for i in range(steps):
        a0 = math.pi * i / steps
        a1 = math.pi * (i + 1) / steps
        m.face(
            [arch_point(inner, a0, proud), arch_point(ARCH_RADIUS, a0, proud), arch_point(ARCH_RADIUS, a1, proud), arch_point(inner, a1, proud)],
            C['gateRed'],
        )
        m.face(
            [arch_point(ARCH_RADIUS, a0, 0), arch_point(ARCH_RADIUS, a1, 0), arch_point(ARCH_RADIUS, a1, proud), arch_point(ARCH_RADIUS, a0, proud)],
            C['gateRed'],
        )
        m.face(
            [arch_point(inner, a1, 0), arch_point(inner, a0, 0), arch_point(inner, a0, proud), arch_point(inner, a1, proud)],
            C['gateRed'],
        )
        m.face([arch_point(0, 0, 0.04), arch_point(inner, a0, 0.04), arch_point(inner, a1, 0.04)], C['dark'])

    # The nameplates on the corner pier's east face, the institute's name on
    # the left as a passer-by on the road reads it.
    for i, text in enumerate(PLATES):
        t = PIER_FROM + 0.3 + 0.42 * (len(PLATES) - 1 - i)
        x, y = point(t, -0.03)
        m.box(x, y, z + 1.65, 0.32, 0.06, 2.1, brass, theta)
        if not detail:
            continue
        from south_gate import inscription

        size = 1.9 / len(text)
        for j, char in enumerate(text):
            x, y = point(t, -0.065)
            glyphs = inscription(char, x, y, z + 2.55 - size * (j + 0.5), 0.22, size * 0.86, C['dark'], True, flat=True, curve_resolution=2)
            glyphs.rotate_z(x, y, theta)
            m.extend(glyphs)
