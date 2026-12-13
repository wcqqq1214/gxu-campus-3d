"""Civil engineering platform. Street elevations from March 2019, roof plan from the GXU aerial."""

import math

from geometry import Mesh
from humanities_facades import finish
from south_gate import inscription


class Front:
    """Distances run left to right as seen from outside, relative to the site datum."""

    def __init__(self, mesh, f, z, colors, detail):
        self.m, self.c, self.detail = mesh, colors, detail
        self.x, self.y = f['end']
        self.far_end = tuple(f['start'])
        self.nx, self.ny = f['normal']
        self.length = math.dist(f['start'], f['end'])
        self.angle = math.atan2(self.nx, -self.ny)
        self.z = z

    def point(self, s, d, h):
        return (
            self.x - s * self.ny + d * self.nx,
            self.y + s * self.nx + d * self.ny,
            self.z + h,
        )

    def box(self, s, h, w, height, depth, mat='white', back=-0.02):
        self.m.box(
            *self.point(s, back + depth / 2, h),
            w,
            depth,
            height,
            self.c[mat],
            self.angle,
        )

    def pane(self, s, h, w, height, mat='glass', d=0.08):
        a, b = s - w / 2, s + w / 2
        lo, hi = h - height / 2, h + height / 2
        self.m.face(
            [self.point(u, d, v) for u, v in ((a, lo), (b, lo), (b, hi), (a, hi))],
            self.c[mat],
        )

    def window(self, s, h, w, height, cols=2, rows=2):
        self.pane(s, h, w, height)
        if self.detail:
            for i in range(1, cols):
                self.pane(s + w * (i / cols - 0.5), h, 0.055, height, 'dark', 0.12)
            for i in range(1, rows):
                self.pane(s, h + height * (i / rows - 0.5), w, 0.054, 'dark', 0.14)

    def shutter(self, s, w, h, sill):
        self.box(s, sill + h / 2, w, h, 0.14, 'shutter')
        self.box(s, sill + h + 0.10, w + 0.7, 0.2, 1.1)
        if self.detail:
            for i in range(1, int(h / 0.17)):
                self.pane(s, sill + i * 0.17, w, 0.023, 'bark', 0.16)

    def landing(self, s, w, depth, sill):
        # Carry the slab into the bank even at the low corner of the east door.
        self.box(s, sill - 0.15, w, 0.30, depth + 0.02, 'paleRoof')

    def title(self, text, s, h, width, height, d):
        if self.detail:
            x, y, z = self.point(s, d, h)
            letters = inscription(
                text,
                x,
                y,
                z,
                width,
                height,
                self.c['brass'],
                False,
                flat=True,
                curve_resolution=1,
            )
            letters.rotate_z(x, y, self.angle)
            self.m.extend(letters)


def screen(
    f, start, width, count, floors, pitch, base=0, door=None, link=None, footing=None
):
    """Deep white grid with recessed glazing and dark louvred balcony fronts."""
    bay = width / count
    for i in range(count + 1):
        bottom = base if footing is None else footing
        if door and door[0] < i < door[1]:
            bottom = base + pitch
        if link and i > link:
            bottom = base + 3 * pitch
        top = base + floors * pitch
        f.box(start + i * bay, (bottom + top) / 2, 0.34, top - bottom, 0.68)
    for j in range(floors):
        h = base + j * pitch
        bays = link if link and j < 3 else count
        f.box(start + bays * bay / 2, h + pitch - 0.17, bays * bay + 0.34, 0.34, 0.72)
        for i in range(bays):
            if door and door[0] <= i < door[1] and j == 0:
                continue
            s = start + (i + 0.5) * bay
            f.window(s, h + pitch * 0.55, bay - 0.39, pitch * 0.67)
            if door is None or (j and f.ny > 0):
                f.pane(s, h + 0.43, bay - 0.34, 0.86, 'dark', 0.58)
                if f.detail and i % 3 == 1:
                    for k in range(4):
                        f.pane(s, h + 0.15 + k * 0.18, bay - 0.38, 0.055, 'metal', 0.61)
    if door:
        a, b = door
        f.shutter(start + (a + b) * bay / 2, (b - a) * bay - 0.34, pitch - 0.42, base)


def hall(south, east, west, low):
    # The two loading aprons meet the finished banks above the portico datum.
    # Keep the head of the south grid under the existing clerestory at 10.78 m.
    south_sill, east_sill = 3.60, 1.00
    pitch = (10.78 - south_sill) / 2
    screen(south, 0.34, 39, 20, 2, pitch, base=south_sill, door=(8, 10), footing=2.2)
    south.landing(17.89, 4.02, 1.41, south_sill)
    south.box(47.8, 6.91, 16.6, 7.42, 0.85)
    for i in range(30):
        s = 1.28 + i * 1.86
        if i < 21:
            south.window(s, 11.43, 1.02, 0.90)
            south.window(s, 12.47, 1.02, 0.90)
        else:
            south.window(s, 11.95, 1.02, 1.94, 2, 4)
        south.box(s, 10.91, 1.24, 0.12, 0.39)
        for side in (-0.57, 0.57):
            south.box(s + side, 11.93, 0.11, 2.10, 0.30)
    for s in (57.55, 59.65):
        south.window(s, 4.72, 1.48, 0.78)
        for i in range(4):
            south.window(s, 6.40 + i * 1.88, 1.48, 1.46)
    for i in range(7):
        west.box(21.1 - i * 1.89, 4.50, 0.34, 2.74, 0.53)
        if i < 6:
            west.pane(20.155 - i * 1.89, 4.50, 1.53, 2.48, 'dark')
    east.shutter(17.2, 4.85, 3.95, east_sill)
    east.landing(17.2, 5.14, 2.22, east_sill)
    east.box(6.3, 10.55, 2.28, 2.28, 0.14, 'pink')
    east.title('土木', 6.3, 11.05, 1.93, 0.84, 0.18)
    east.title('工程', 6.3, 10.06, 1.93, 0.84, 0.18)
    east.title('大型结构试验研究平台', 13.53, 11.02, 11.36, 0.95, 0.11)
    east.box(13.53, 10.38, 11.36, 0.07, 0.13, 'brass')
    board = 4.05
    east.box(8.4, board, 5.35, 2.35, 0.18, 'dark')
    east.pane(8.4, board, 5, 1.94, 'paleRoof', 0.21)
    if east.detail:
        east.pane(8.4, board + 0.63, 4.74, 0.24, 'shadeGlass', 0.25)
        for s in (7.2, 8.4, 9.6):
            east.pane(s, board - 0.29, 1.02, 0.86, 'white', 0.25)
        for s in (12.08, 12.82):
            east.box(s, board, 0.54, 2.49, 0.14, 'metal')
        for s in (2.29, 19.84, 31.54, 60.93):
            south.m.cylinder(
                *south.point(s, 0.76, 6.6), 0.073, 13.2, south.c['white'], 8
            )
            for h in (8.13, 10.64, 12.91):
                south.box(s, h, 0.12, 0.09, 0.79)
    width = low.length - 0.72
    screen(low, 0.36, width, 18, 2, 3.6, door=(3, 6), footing=-0.10)
    low.landing(0.36 + width / 4, width / 6, 0.76, 0)
    low.box(20, 9.35, 28, 0.18, 1.65, 'white', -1.65)
    for i in range(8):
        low.box(7.4 + i * 3.6, 8.23, 0.48, 2.06, 0.48, 'white', -1.26)


def apron_bedding(east):
    # Narrow strips back the exported grass seams between the loading door
    # and the diagonal drive. Each end gives distance along the wall, outward
    # offset and height above the court. Leave the finished surface untouched.
    bedding = Mesh()
    for start, end, half_width in (
        ((11.15, 1.07, 1.47), (13.50, 1.92, 1.075), 0.25),
        ((11.50, 1.13, 1.37), (14.63, 2.00, 0.93), 0.26),
        ((12.45, 1.28, 1.22), (14.52, 1.46, 0.91), 0.20),
        ((14.10, 0.05, 0.935), (14.82, 0.76, 0.95), 0.23),
        ((14.30, 2.04, 0.98), (17.02, 3.44, 1.00), 0.17),
        ((19.66, 1.86, 0.96), (20.02, 2.12, 0.97), 0.12),
        ((20.53, 2.10, 0.91), (23.20, 1.50, 0.54), 0.13),
    ):
        corners = [
            east.point(s, max(0, d + sign * half_width), h)
            for (s, d, h), sign in ((start, -1), (start, 1), (end, 1), (end, -1))
        ]
        bedding.face(corners, east.c['grass'], [(x / 4, y / 4) for x, y, _ in corners])
    return bedding


def east_slot(shell, east):
    # Mesh.extrude owns four independent vertices per wall. Keep the base
    # of the east quad and replace its upper section with a recessed bay.
    _, _, c, d = next(
        face
        for face in shell.f
        if shell.v[face[0]][:2] == (east.x, east.y)
        and shell.v[face[0]][2] < east.z
        and shell.v[face[1]][:2] == east.far_end
    )
    center, width, depth = 7.35, 1.60, 1.45
    left, right = center - width / 2, center + width / 2
    sill, head = 3.80, 26.72
    mid = (sill + head) / 2
    height = shell.v[c][2] - east.z
    shell.v[c] = east.point(east.length, 0, sill)
    shell.v[d] = east.point(0, 0, sill)
    for start, end, bottom in (
        (0, left, sill),
        (left, right, head),
        (right, east.length, sill),
    ):
        east.pane(
            (start + end) / 2,
            (bottom + height) / 2,
            end - start,
            height - bottom,
            'white',
            0,
        )
    corners = [(left, sill), (right, sill), (right, head), (left, head)]
    for (x, h), (u, v) in zip(corners, corners[1:] + corners[:1]):
        east.m.face(
            [
                east.point(x, 0, h),
                east.point(u, 0, v),
                east.point(u, -depth, v),
                east.point(x, -depth, h),
            ],
            east.c['white'],
        )
    east.pane(center, mid, width, head - sill, 'glass', -depth)
    for level in range(7):
        h = 3.94 + 3.22 * level
        east.box(center, h, width, 0.28, 0.69, 'white', -depth - 0.02)
    if east.detail:
        east.box(center, mid, 0.075, head - sill, 0.10, 'metal', -depth - 0.03)


def office(north, south, east, west):
    for f in (north, south):
        start = 5.98 if f is north else 3.55
        width = f.length - start - (0.34 if f is north else 5.9)
        screen(f, start, width, 18, 8, 3.22, 3.94, link=6 if f is south else None)
        for i in range(9):
            s = start + (i + 0.5) * width / 9
            if f is north or s < 13:
                f.window(s, 2.12, width / 9 - 0.39, 3, 4, 3)
        ledge = width if f is north else width / 3
        f.box(start + ledge / 2, 3.85, ledge + 0.34, 0.27, 0.76)
        for j in range(9):
            h = 2.1 + j * 3.22
            f.window(1.81, h, 2.85, 1.58, 3)
            f.box(1.81, h + 1.49, 3.55, 0.27, 0.78)
        f.box(0.22, 14.85, 0.44, 29.7, 0.74)
    north.window(4.79, 16, 1.97, 25, 3, 18)
    north.box(4.79, 1.21, 1.84, 2.42, 0.15, 'wood')
    # The drive starts 0.58–0.61 m from the wall across the wooden door.
    north.landing(4.79, 2.04, 0.64, 0)
    east.window(1.12, 15.06, 2.23, 29, 3, 20)
    south.window(south.length - 1.12, 19.2, 2.23, 20.8, 3, 14)
    west.box(8.2, 14.82, 0.29, 29.64, 0.26, 'paleRoof')
    east.window(4.31, 28.48, 3.96, 1.42, 5)
    south.box(36.92, 19.16, 0.23, 20.98, 0.48)
    for i in range(6):
        south.box(35.1, 13.8 + i * 3.13, 3.5, 0.22, 0.72)
        south.window(35.1, 12.22 + i * 3.13, 3.06, 1.98, 3)


def canopy(f, entry):
    # Follow the existing 18 m parabolic front, centred on the stair.
    center = math.dist((f.x, f.y), entry['outerCenter'])
    text = '大型结构试验研究平台综合楼'
    for i, char in enumerate(text):
        u = (i - (len(text) - 1) / 2) * 0.68
        d = 0.8 * ((u / 9) ** 2 - 1)
        f.box(center + u, 8.40, 0.68, 0.66, 0.30, 'stone', d - 0.19)
        f.title(char, center + u, 8.40, 0.51, 0.49, d + 0.17)
    if f.detail:
        for side in (-1, 1):
            f.box(center + side * 0.15, 2.45, 0.055, 1.06, 0.16, 'brass', -5.91)
        # Guard the south return without extending the steps onto the service road.
        for i in range(21):
            f.box(center - 6.14 - i * 0.25, 1.51, 0.048, 0.94, 0.05, 'metal', -0.16)
        for h in (1.23, 1.96):
            f.box(center - 8.64, h, 5.1, 0.055, 0.08, 'metal', -0.18)


def roofs(mesh, parts, z, C, detail):
    for name in ('north-office', 'south-hall'):
        part = parts[name]
        ring = part['polygons'][0][0]
        if name == 'north-office':
            ring = ring[2:-1] + [ring[2]]
        h = part['height']
        for a, b in zip(ring, ring[1:]):
            dx, dy = b[0] - a[0], b[1] - a[1]
            span = math.hypot(dx, dy)
            ang = math.atan2(dy, dx)
            x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            # Long eaves cover the corners, end caps stop short of them.
            run = span - 1.8 if abs(dy) > abs(dx) else span + 1.8
            mesh.box(x, y, z + h + 0.76, run, 1.8, 0.16, C['white'], ang)
            if detail:
                for j in range(round(span / 3)):
                    t = (j + 0.5) / round(span / 3) - 0.5
                    mesh.box(
                        x + t * dx,
                        y + t * dy,
                        z + h + 0.34,
                        0.19,
                        1.16,
                        0.68,
                        C['paleRoof'],
                        ang,
                    )
    if detail:
        a, d, _, b, _ = parts['south-hall']['roof']['centerGeometry']['polygons'][0][0]
        for i in range(1, 51):
            t = i / 51
            x, y = ((a[k] + d[k]) * 0.5 + (b[k] - a[k]) * t for k in (0, 1))
            mesh.box(
                x,
                y,
                z + 13.225,
                0.064,
                math.dist(a, d),
                0.055,
                C['blueRoof'],
                math.atan2(b[1] - a[1], b[0] - a[0]),
            )


def build(b, z, C, detail, shared_form):
    colors = {
        **C,
        'glass': finish(C, 'platformGlass', (0.07, 0.086, 0.10), 0.28, 0.32),
        'dark': finish(C, 'platformBronze', (0.034, 0.026, 0.026), 0.55),
        'shutter': finish(C, 'platformShutter', (0.34, 0.34, 0.20), 0.72),
        'brass': finish(C, 'platformBrass', (0.88, 0.59, 0.21), 0.31, 0.42),
    }
    form = b['form']
    # Retain the mapped portico, its recessed door, upper lights and hall clerestory.
    keep = [f for f in form['facades'] if f['part'] in ('link-foyer', 'south-hall')]
    m = shared_form({**b, 'form': {**form, 'facades': keep}}, z, colors, detail)
    walls = Mesh()
    fronts = {
        (f['part'], f['edge']): Front(walls, f, z, colors, detail)
        for f in form['facades']
        if f['edge'] is not None
    }
    hall(*(fronts['south-hall', i] for i in (1, 0, 2)), fronts['north-low-wing', 15])
    north, south, east, west = (fronts['north-office', i] for i in (13, 11, 14, 12))
    # Edge 11 stops at the foyer. The upper floors continue to the east corner.
    south.length = math.dist((south.x, south.y), (east.x, east.y))
    east_slot(m, east)
    office(north, south, east, west)
    for i in range(3, 10):
        f = fronts['west-foyer', i]
        f.box(f.length / 2, 7.28, f.length, 0.39, 0.75)
        f.m.cylinder(*f.point(0, 0, 3.6), 0.29, 7.2, C['white'])
        count = round(f.length / 2)
        for k in range(count):
            f.window((k + 0.5) * f.length / count, 4.06, 0.96, 4.12, 1, 4)
    canopy(fronts['link-portico', 14], form['entrances'][0])
    roof = Mesh()
    roofs(roof, {p['id']: p for p in form['parts']}, z, colors, detail)
    m.add_part('蓝顶咬边、出檐与托架', roof)
    m.add_part('结构大厅、综合楼与弧厅', walls)
    m.add_part('运输门台垫层', apron_bedding(fronts['south-hall', 0]))
    return m
