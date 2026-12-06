"""物理资治楼（relation/11564998）外立面：石基、壁柱、挑檐、层间带、窗格、楼梯花格与题字。

尺寸全部是 2016/2019 年百度街景的照片估算；轮廓沿用目录，层数与高度按街景取 5 层。
高程以增量入口传入的 z（目录里的 elevation）为准。
远景只保留窗洞、幕墙、石基和挑檐这几样轮廓性的构件，壁柱、层间带、檐口、花格和题字
只在近景出现。
"""

import json
import math
from functools import lru_cache
from pathlib import Path

from facade_bands import frame
from facade_panels import add_panels, panel_replaces_window
from geometry import Mesh, material

ID = 'relation/11564998'
# 外环上由本模块重建的边：主体东墙、斜角、主体南面、北面、东端、东翼南面。
# 西面和内院没有可核实的近景，保持通用窗格。
EDGES = (2, 3, 4, 6, 7, 8)
# 窗玻璃尺寸；白色窗框每边再加 FRAME。
WINDOW = (1.56, 1.56)
FRAME = 0.12
# 上层窗台高出本层楼板；首层窗中心标高；二层窗台高出挑檐顶。
SILL = 0.95
GROUND_CENTRE = 2.35
SILL_ABOVE_CANOPY = 0.3
# 挑檐顶标高：两处门厅与通用门廊板顶齐平（校验脚本按目录里的门廊板顶探查），
# 其余各边按街景取同一标高。
CANOPY = {2: 4.5, 3: 4.5, 4: 4.5, 6: 3.86, 7: 3.86, 8: 3.86}
CANOPY_DEPTH = {2: 2.4, 4: 1.6, 6: 1.6, 7: 2.4, 8: 1.6}
STRIP_THICKNESS = 0.6
# 门厅挑檐（起止位置、出挑深度、檐口厚度）：街景里比沿立面通长的挑檐宽得多、深得多，
# 贴砖檐口也明显更厚。起止位置按街景里与幕墙、窗洞的相对关系估算。
ENTRANCE_CANOPY = {4: (0.6, 20.9, 4.6, 0.9), 8: (7.0, 27.3, 5.0, 1.0)}
# 开间划分：每段是 (起点, 终点或 None 表示到立面尽头, 开间数, 幕墙所在开间, 花格所在开间, 窗尺寸)。
# 起点、终点是沿立面坐标 s 的米数，幕墙与花格用开间序号（自起点数）。
# 主体南面 15 间（东端 3 间是幕墙）、东翼南面 17 间（中间 2 间是幕墙）、
# 主体东墙 6 间（南端 2 间是幕墙）；北面主体段窗型更宽，单独 15 间，
# 东翼段 17 间，花格在第 10、13、16 间（自西向东）。
SPANS = {
    2: ((0.0, None, 6, (4, 5), (), WINDOW),),
    4: ((0.0, None, 15, (0, 1, 2), (), WINDOW),),
    6: (
        (0.0, 66.12, 15, (), (), (1.8, 1.56)),
        (69.72, None, 17, (), (9, 12, 15), WINDOW),
    ),
    7: ((0.0, None, 4, (), (), WINDOW),),
    8: ((0.0, None, 17, (4, 5), (), WINDOW),),
}
# 东端山墙：街景里只有靠北端每层一樘窄窗，其余是整片面砖。
GABLE_BAYS = {7: (1,)}
GABLE_WINDOW = (1.2, 1.9)
# 斜角在主体东墙南端和主体南面东端之间，这两处不再放壁柱（斜角自带石柱）。
NO_PIER = {(2, 'end'), (4, 'start')}
# 幕墙：底边（('floor', 层数) 取该层楼板下 0.1 m，('canopy', 抬高) 取挑檐顶上方）、列数、行数。
PANEL_STYLE = {
    'south-glazing': (('floor', 2), 15, 8),
    'east-wall-glazing': (('canopy', 1.7), 8, 8),
    'east-wing-entrance': (('canopy', 0.04), 6, 10),
    'chamfer-strip': (('canopy', 1.9), 1, 7),
}
PANEL_TOP_GAP = 0.4
PANEL_SIDE_GAP = 0.4
# 东翼题字：字宽、字高、字距按与层高、幕墙宽度的比例估算；整体比幕墙中心偏东 1.5 m。
SIGN = {
    'width': 2.0,
    'height': 1.2,
    'pitch': 3.9,
    'lift': 0.3,
    'depth': 0.35,
    'offset': 1.5,
}
# 斜角挑出的竖排红字“资源与冶金学院”：两面都有字，从西南、东南两侧都能读。
TOWER_SIGN = {
    'bottom': 8.2,
    'top': 17.7,
    'size': 1.05,
    'margin': 0.35,
    'reach': 1.95,
    'inset': 0.35,
}


def grid(edge, length):
    """Bays of one façade as (s0, s1, kind, window size); kind is window, glazing or lattice."""
    bays = []
    for start, end, count, glazing, lattice, size in SPANS.get(edge, ()):
        end = length if end is None else end
        width = (end - start) / count
        for i in range(count):
            kind = (
                'glazing' if i in glazing else 'lattice' if i in lattice else 'window'
            )
            bays.append((start + i * width, start + (i + 1) * width, kind, size))
    return bays


def glazing_span(edge, length):
    """Curtain wall extent of one façade as (s0, s1), or None when it has none."""
    bays = [bay for bay in grid(edge, length) if bay[2] == 'glazing']
    if not bays:
        return None
    s0 = bays[0][0] + (PANEL_SIDE_GAP if bays[0][0] < 0.01 else 0.0)
    s1 = bays[-1][1] - (PANEL_SIDE_GAP if bays[-1][1] > length - 0.01 else 0.0)
    return s0, s1


def panel_extent(facade, panel_id):
    """Curtain wall rectangle of one panel id, taken from the façade's bay grid."""
    edge = facade['edge']
    length = math.dist(facade['start'], facade['end'])
    fh = facade['height'] / facade['levels']
    span = glazing_span(edge, length) or (length / 2 - 0.8, length / 2 + 0.8)
    bottom, columns, rows = PANEL_STYLE[panel_id]
    lo = bottom[1] + CANOPY[edge] if bottom[0] == 'canopy' else bottom[1] * fh - 0.1
    return {
        'from': span[0] / length,
        'to': span[1] / length,
        'bottom': lo,
        'top': facade['height'] - PANEL_TOP_GAP,
        'columns': columns,
        'rows': rows,
    }


def edge_panels(facade):
    """Curtain walls of one façade: the catalog's panels plus the ones this module adds."""
    panels = []
    for panel in facade['rule'].get('panels', []):
        panels.append({**panel, **panel_extent(facade, panel['id'])})
    if facade['edge'] == 2:
        panels.append(
            {
                'id': 'east-wall-glazing',
                'type': 'glazing',
                'frameWidth': 0.08,
                'depth': 0.1,
                **panel_extent(facade, 'east-wall-glazing'),
            }
        )
    elif facade['edge'] == 3:
        # 斜角塔柱：挑檐上方一樘玻璃窗，窗顶以上是通高的竖向玻璃条。
        length = math.dist(facade['start'], facade['end'])
        lo = CANOPY[3] + SILL_ABOVE_CANOPY
        panels.append(
            {
                'id': 'chamfer-strip',
                'type': 'glazing',
                'frameWidth': 0.08,
                'depth': 0.1,
                **panel_extent(facade, 'chamfer-strip'),
            }
        )
        panels.append(
            {
                'id': 'chamfer-window',
                'type': 'glazing',
                'frameWidth': 0.08,
                'depth': 0.1,
                'from': (length / 2 - 0.72) / length,
                'to': (length / 2 + 0.72) / length,
                'bottom': lo,
                'top': lo + WINDOW[1],
                'columns': 1,
                'rows': 1,
            }
        )
    return panels


def calibrate(b):
    """Return a copy of the building with the façade rules this module replaces."""
    facades = []
    for facade in b['form']['facades']:
        rule = {
            key: value
            for key, value in facade['rule'].items()
            if key not in ('wallFinish', 'horizontalLedges')
        }
        if facade.get('ring', 0) == 0 and facade.get('edge') in EDGES:
            # shared_form() keeps the extents for entrances but fronts() owns the faces.
            rule['panelsInFronts'] = True
        if 'panels' in rule:
            rule['panels'] = [
                {**panel, **panel_extent(facade, panel['id'])}
                for panel in rule['panels']
            ]
        facades.append({**facade, 'rule': rule})
    return {**b, 'form': {**b['form'], 'facades': facades}}


def finishes(C):
    for name, color, roughness in (
        ('wuzhiStone', (0.36, 0.25, 0.16), 0.9),
        ('wuzhiPier', (0.56, 0.45, 0.33), 0.8),
        ('wuzhiBand', (0.36, 0.42, 0.47), 0.6),
        ('wuzhiWindow', (0.09, 0.115, 0.125), 0.25),
        ('wuzhiGrille', (0.30, 0.30, 0.28), 0.6),
        ('wuzhiSign', (0.55, 0.05, 0.04), 0.6),
        ('wuzhiLobby', (0.20, 0.27, 0.29), 0.2),
        ('wuzhiPlaque', (0.80, 0.78, 0.72), 0.5),
    ):
        if name not in C:
            C[name] = material(name, color, roughness)
    return C


@lru_cache(maxsize=1)
def sign_glyphs():
    """物理学院 four glyphs cut from the pre-triangulated physics name artwork.

    Each glyph is a list of triangles in a unit box: (across, down) in 0..1.
    """
    data = json.loads((Path(__file__).parent / 'fonts/physics-name.json').read_text())
    points = data['points']
    advance = data['width'] / len(data['text'])
    cells = {}
    for tri in data['triangles']:
        centre = sum(points[i][0] for i in tri) / 3
        cells.setdefault(int(centre // advance), []).append(tri)
    glyphs = []
    for ch in '物理学院':
        tris = cells[data['text'].index(ch)]
        used = sorted({i for tri in tris for i in tri})
        us = [points[i][0] for i in used]
        vs = [points[i][1] for i in used]
        glyphs.append(
            [
                [
                    (
                        (points[i][0] - min(us)) / (max(us) - min(us)),
                        (points[i][1] - min(vs)) / (max(vs) - min(vs)),
                    )
                    for i in tri
                ]
                for tri in tris
            ]
        )
    return glyphs


@lru_cache(maxsize=1)
def tower_glyphs():
    """资源与冶金学院 glyphs as unit-box triangles, top to bottom."""
    data = json.loads(
        (Path(__file__).parent / 'fonts/wuzhi-tower-sign.json').read_text()
    )
    return [glyph['triangles'] for glyph in data['glyphs']]


def window_rect(s, centre, size):
    """White frame rectangle of one window as (s0, s1, z0, z1)."""
    half_w, half_h = size[0] / 2 + FRAME, size[1] / 2 + FRAME
    return (s - half_w, s + half_w, centre - half_h, centre + half_h)


def layout(facade, entry=None):
    """Ground-storey piers and all windows of one façade.

    Piers are (s0, s1, z0, z1); windows are (s, centre, size, grille). The
    window's white frame adds FRAME around the glass on every side.
    """
    edge = facade['edge']
    length = math.dist(facade['start'], facade['end'])
    levels = int(facade['levels'])
    fh = facade['height'] / levels
    canopy = CANOPY[edge]
    panels = facade['rule'].get('panels', [])
    gap = None
    if entry:
        centre = math.dist(facade['start'], entry['center'])
        half = entry['attachedPortico']['width'] / 2
        gap = (centre - half, centre + half)

    def under_panel(s):
        return any(p['from'] * length < s < p['to'] * length for p in panels)

    bays = grid(edge, length)
    piers, windows = [], []
    for s in sorted({round(value, 6) for bay in bays for value in bay[:2]}):
        if (gap and gap[0] - 0.3 < s < gap[1] + 0.3) or under_panel(s):
            continue
        if (
            edge,
            'end' if s > length - 0.01 else 'start' if s < 0.01 else '',
        ) in NO_PIER:
            continue
        piers.append((s - 0.4, s + 0.4, -0.5, canopy - STRIP_THICKNESS))
    for index, (s0, s1, kind, size) in enumerate(bays):
        if kind != 'window':
            continue
        gable = edge in GABLE_BAYS
        if gable and index not in GABLE_BAYS[edge]:
            continue
        s = (s0 + s1) / 2
        if gable:
            size = GABLE_WINDOW
        for level in range(levels):
            if level == 0:
                centre = GROUND_CENTRE
            elif level == 1:
                centre = canopy + SILL_ABOVE_CANOPY + size[1] / 2
            else:
                centre = level * fh + SILL + size[1] / 2
            if level == 0 and (
                (gap and gap[0] - 1.0 < s < gap[1] + 1.0) or under_panel(s)
            ):
                continue
            if panel_replaces_window(facade, s / length, size[0], centre, size[1]):
                continue
            windows.append((s, centre, size, level < 2))
    return piers, windows


def sign_triangles(facade, panel, canopy):
    """物理学院 on the entrance canopy as (character, [(s, up), ...]) triangles.

    The glyphs run left to right as seen from outside the façade, and every
    triangle is wound to face outwards.
    """
    length, u, n, theta, point = frame(facade)
    step = 1 if u[1] * n[0] - u[0] * n[1] > 0 else -1
    mid = (panel['from'] + panel['to']) / 2 * length + step * SIGN['offset']
    lo = canopy + SIGN['lift']
    result = []
    for index, glyph in enumerate(sign_glyphs()):
        s0 = mid + step * (index - 1.5) * SIGN['pitch']
        for tri in glyph:
            flat = [
                (
                    s0 + step * (across - 0.5) * SIGN['width'],
                    lo + (1 - down) * SIGN['height'],
                )
                for across, down in tri
            ]
            area = sum(
                flat[i][0] * flat[(i + 1) % 3][1] - flat[(i + 1) % 3][0] * flat[i][1]
                for i in range(3)
            )
            if abs(area) < 1e-6:
                continue
            if (area > 0) == (step < 0):
                flat.reverse()
            result.append(('物理学院'[index], flat))
    return result


def fronts(b, z, C, detail):
    C = finishes(C)
    m = Mesh()
    entries = {
        e['edge']: e
        for e in b['form']['entrances']
        if 'attachedPortico' in e and e.get('ring', 0) == 0
    }
    for facade in b['form']['facades']:
        edge = facade.get('edge')
        if facade.get('ring', 0) != 0 or edge not in EDGES:
            continue
        length, u, n, theta, point = frame(facade)
        top = facade['height']
        levels = int(facade['levels'])
        fh = top / levels
        canopy = CANOPY[edge]
        # 挑檐顶面比通用门廊板顶略高，盖住白色门廊板，避免与门廊板顶面共面闪烁。
        # 校验脚本按门廊板顶探查挑檐顶：源模型容差 1.1 cm，近景档 2 cm，远景档 5 cm。
        slab_top = canopy + (0.01 if detail else 0.03)
        entry = entries.get(edge)
        panels = edge_panels(facade)
        panel_facade = {**facade, 'rule': {'panels': panels}}
        bays = grid(edge, length)
        piers, windows = layout(panel_facade, entry)
        gap = None
        if entry:
            centre = math.dist(facade['start'], entry['center'])
            half = entry['attachedPortico']['width'] / 2
            gap = (centre - half, centre + half)

        def strip(s0, s1, d0, d1, lo, hi, mat, bottom=True):
            if s1 - s0 < 0.05:
                return
            x, y = point((s0 + s1) / 2 / length, (d0 + d1) / 2)
            m.box(
                x,
                y,
                z + (lo + hi) / 2,
                s1 - s0,
                d1 - d0,
                hi - lo,
                mat,
                theta,
                bottom=bottom,
            )

        def quad(s0, s1, lo, hi, depth, mat):
            """One outward-facing face in façade coordinates."""
            a, c = point(s0 / length, depth), point(s1 / length, depth)
            corners = [
                (a[0], a[1], z + lo),
                (c[0], c[1], z + lo),
                (c[0], c[1], z + hi),
                (a[0], a[1], z + hi),
            ]
            if u[1] * n[0] - u[0] * n[1] < 0:
                corners.reverse()
            m.face(corners, mat)

        def window(s, centre, size, grille):
            ww, wh = size
            lo, hi = centre - wh / 2, centre + wh / 2
            if not detail:
                quad(s - ww / 2, s + ww / 2, lo, hi, 0.07, C['wuzhiWindow'])
                return
            quad(
                s - ww / 2 - FRAME,
                s + ww / 2 + FRAME,
                lo - FRAME,
                hi + FRAME,
                0.05,
                C['white'],
            )
            quad(
                s - ww / 2,
                s + ww / 2,
                lo,
                hi,
                0.10,
                C['wuzhiGrille' if grille else 'wuzhiWindow'],
            )
            for ds in (-ww * 0.19, ww * 0.19):
                quad(s + ds - 0.03, s + ds + 0.03, lo, hi, 0.16, C['white'])
            quad(
                s - ww / 2,
                s + ww / 2,
                centre + wh * 0.22 - 0.03,
                centre + wh * 0.22 + 0.03,
                0.16,
                C['white'],
            )

        def slant(a, b, width, mat):
            ds, dh = b[0] - a[0], b[1] - a[1]
            size = math.hypot(ds, dh)
            vs, vh = -dh / size * width / 2, ds / size * width / 2
            corners = [
                (a[0] - vs, a[1] - vh),
                (b[0] - vs, b[1] - vh),
                (b[0] + vs, b[1] + vh),
                (a[0] + vs, a[1] + vh),
            ]
            front = [(*point(s / length, 0.20), z + up) for s, up in corners]
            back = [(*point(s / length, 0.12), z + up) for s, up in corners]
            m.face(front, mat)
            m.face(back[::-1], mat)

        def lobby(s0, s1, lo, hi, depth=0.0):
            """Full-height lobby glass with white mullions and a transom."""
            strip(s0, s1, depth, depth + 0.08, lo, hi, C['wuzhiLobby'])
            if not detail:
                return
            count = max(1, round((s1 - s0) / 1.6))
            for i in range(count + 1):
                s = s0 + (s1 - s0) * i / count
                quad(s - 0.04, s + 0.04, lo, hi, depth + 0.12, C['white'])
            quad(s0, s1, hi - 0.8, hi - 0.7, depth + 0.12, C['white'])

        def open_spans(s0, s1):
            """Sub-spans of [s0, s1] that no curtain wall covers."""
            result = []
            for p in sorted(panels, key=lambda p: p['from']):
                if p['from'] * length > s0:
                    result.append((s0, min(s1, p['from'] * length)))
                s0 = max(s0, p['to'] * length)
            return result + [(s0, s1)]

        def bands_and_cornice():
            for level in range(2, levels):
                for s0, s1 in open_spans(-0.05, length + 0.05):
                    strip(
                        s0,
                        s1,
                        0,
                        0.05,
                        level * fh - 0.08,
                        level * fh + 0.08,
                        C['wuzhiBand'],
                    )
            strip(-0.15, length + 0.15, -0.15, 0.65, top, top + 0.2, C['white'])

        def steps(s0, s1):
            strip(s0, s1, 0, 3.0, -0.15, 0.85, C['stone'])
            for k in range(1, 5):
                strip(
                    s0,
                    s1,
                    3.0 + (k - 1) * 0.32,
                    3.0 + k * 0.32,
                    -0.15,
                    0.85 - k * 0.17,
                    C['stone'],
                )

        def blade_sign():
            """资源与冶金学院 on a blade at the main south face corner, lettered on both sides."""
            s = length - TOWER_SIGN['inset']
            d0, d1 = 0.2, TOWER_SIGN['reach']
            lo, hi = TOWER_SIGN['bottom'], TOWER_SIGN['top']
            size, margin = TOWER_SIGN['size'], TOWER_SIGN['margin']
            strip(s - 0.15, s + 0.15, d0, d1, lo, hi, C['white'])
            pitch = (hi - lo - 2 * margin) / len(tower_glyphs())
            for side in (1, -1):
                # The reader's right is away from the wall on the +u face and towards it on the −u face.
                def across_to_depth(across):
                    return (
                        d0 + margin + across * size
                        if side > 0
                        else d1 - margin - across * size
                    )

                for index, glyph in enumerate(tower_glyphs()):
                    up = hi - margin - index * pitch
                    for tri in glyph:
                        corners = [
                            (
                                *point(
                                    (s + side * 0.16) / length, across_to_depth(across)
                                ),
                                z + up - down * size,
                            )
                            for across, down in tri
                        ]
                        a, c, e = corners
                        normal = (
                            (c[1] - a[1]) * (e[2] - a[2])
                            - (c[2] - a[2]) * (e[1] - a[1]),
                            (c[2] - a[2]) * (e[0] - a[0])
                            - (c[0] - a[0]) * (e[2] - a[2]),
                        )
                        if (normal[0] * u[0] + normal[1] * u[1]) * side < 0:
                            corners.reverse()
                        m.face(corners, C['wuzhiSign'])

        for panel in panels:
            add_panels(m, {**facade, 'rule': {'panels': [panel]}}, z, C, detail)

        if edge == 3:
            # The corner tower: stone pier with two name plaques and a lobby under a tiled
            # canopy, a window above the canopy and one vertical strip of glass above that.
            mid = length / 2
            strip(-0.15, length + 0.15, 0, 0.14, -0.5, 1.3, C['wuzhiStone'])
            strip(
                -0.15, length + 0.15, 0, 3.0, canopy - 0.4, slab_top, C['physicsTile']
            )
            steps(0.8, length - 0.8)
            if detail:
                strip(
                    0.0,
                    length,
                    0,
                    0.32,
                    1.3,
                    canopy - 0.4,
                    C['wuzhiPier'],
                    bottom=False,
                )
                for s in (mid - 1.75, mid + 1.75):
                    strip(s - 0.17, s + 0.17, 0.32, 0.37, 1.7, 3.6, C['wuzhiPlaque'])
                bands_and_cornice()
                blade_sign()
            lobby(mid - 0.8, mid + 0.8, 0.85, canopy - 0.4, 0.32)
            continue

        # Spans of ordinary ground storey either side of the entrance portico.
        spans = [(0.0, length)] if gap is None else [(0.0, gap[0]), (gap[1], length)]
        for s0, s1 in spans:
            strip(s0 - 0.15, s1 + 0.15, 0, 0.14, -0.5, 1.3, C['wuzhiStone'])
        entrance = ENTRANCE_CANOPY.get(edge)
        canopy_spans = (
            [(-0.15, entrance[0] + 0.02), (entrance[1] - 0.02, length + 0.15)]
            if entrance
            else [(-0.15, length + 0.15)]
        )
        for s0, s1 in canopy_spans:
            strip(
                s0,
                s1,
                0,
                CANOPY_DEPTH[edge],
                slab_top - STRIP_THICKNESS,
                slab_top,
                C['physicsTile'],
            )
            if detail:
                strip(
                    s0,
                    s1,
                    CANOPY_DEPTH[edge],
                    CANOPY_DEPTH[edge] + 0.04,
                    slab_top - 0.25,
                    slab_top - 0.13,
                    C['wuzhiBand'],
                )
        if entrance:
            strip(
                entrance[0],
                entrance[1],
                0,
                entrance[2],
                slab_top - entrance[3],
                slab_top,
                C['physicsTile'],
            )
        if edge == 2:
            # The east wall's south end is a glazed lobby under the curtain wall.
            s0, s1 = glazing_span(edge, length)
            lobby(s0, s1, 0.3, canopy - STRIP_THICKNESS)
        if detail:
            for s0, s1, lo, hi in piers:
                strip(s0, s1, 0, 0.28, lo, hi, C['wuzhiPier'], bottom=False)
            bands_and_cornice()
        for s, centre, size, grille in windows:
            window(s, centre, size, grille)

        for s0, s1, kind, _ in bays:
            if kind != 'lattice':
                continue
            s = (s0 + s1) / 2
            lo, hi = canopy, top - 0.3
            quad(s - 0.8, s + 0.8, lo, hi, 0.03, C['dark'])
            if not detail:
                continue
            up = lo
            while up < hi - 0.5:
                cell = min(fh, hi - up)
                slant((s - 0.8, up), (s + 0.8, up + cell), 0.14, C['wuzhiPier'])
                slant((s + 0.8, up), (s - 0.8, up + cell), 0.14, C['wuzhiPier'])
                up += cell

        if edge == 8 and detail and panels:
            # Red 物理学院 letters stand on the entrance canopy in front of the
            # curtain wall's lowest panes.
            for _, flat in sign_triangles(facade, panels[0], canopy):
                m.face(
                    [(*point(s / length, SIGN['depth']), z + up) for s, up in flat],
                    C['wuzhiSign'],
                )
    return m
