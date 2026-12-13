"""Local architectural envelopes clipped to mapped footprints, retaining inner rings."""

import math

import mapbox_earcut as earcut
import numpy as np
from shapely.affinity import rotate, translate
from shapely.geometry import Polygon, box

from library_courtyard_data import courtyard_profile


def pack(g, name, height):
    polygons = (
        [g]
        if g.geom_type == 'Polygon'
        else [p for p in g.geoms if p.geom_type == 'Polygon']
    )
    rings = [
        [list(p.exterior.coords)] + [list(r.coords) for r in p.interiors]
        for p in polygons
        if p.area > 0.01
    ]
    triangles = [
        earcut.triangulate_float64(
            np.asarray([v for r in p for v in r[:-1]], dtype=np.float64),
            np.cumsum([len(r) - 1 for r in p], dtype=np.uint32),
        ).tolist()
        for p in rings
    ]
    return {'name': name, 'height': height, 'polygons': rings, 'triangles': triangles}


def architectural_envelope(b):
    if b['landmark'] == 'teaching-ten':
        return teaching_ten_envelope(b)
    if b['landmark'] == 'teaching-six':
        return teaching_six_envelope(b)
    p = Polygon(b['polygons'][0][0], b['polygons'][0][1:])
    a, c = list(p.exterior.coords)[:2]
    angle = math.atan2(c[1] - a[1], c[0] - a[0]) % math.pi
    center = list(p.centroid.coords)[0]
    local = translate(
        rotate(p, -angle, origin=center, use_radians=True), -center[0], -center[1]
    )
    if b['landmark'] == 'library':
        # The sculpture in the 2026 photograph is NORTH of the library.
        # The low front building is the 2003 north library; the 2014 school
        # newspaper places the eleven-storey extension to its SOUTH. Keep the
        # actual footprint/recesses, rather than rotating either whole outline.
        # Cut in the open gap between the wings. A cut at y=0.5 left
        # two strips less than 6 cm thick at the height of the south tower.
        cut = -0.1
        link = box(-100, -6.85, 100, cut).union(box(-32, -12.1, 35.5, cut))
        exterior, opening, court = courtyard_profile(local)
        # Keep the surveyed exterior and the established entrance frame. The
        # scan measures a larger central lightwell inside this outer shell.
        local = exterior.difference(opening)
        (_, south_y), (east_x, _), (_, shoulder_y), (shoulder_x, _) = court[
            'shellRing'
        ][:4]
        link = link.difference(box(east_x, -100, shoulder_x, shoulder_y))
        regions = [
            ('北楼中央阅览区', box(-13.38, cut, 12.30, 100), 27.4, 6),
            ('北楼西翼', box(-100, cut, -13.38, 100), 27.2, 6),
            ('北楼东翼', box(12.30, cut, 100, 100), 27.2, 6),
            ('内院两侧连廊', link, 26.0, 6),
            (
                '南楼十一层主体',
                box(-100, -100, 100, cut).difference(link),
                48.23,
                11,
            ),
        ]
        parts = []
        for name, region, height, levels in regions:
            part = pack(local.intersection(region), name, height)
            part['levels'] = levels
            parts.append(part)
        return {
            'origin': center,
            'angle': angle,
            'parts': parts,
            'courtyard': court,
            'northEntry': {
                'id': 'north',
                'centerX': -0.55,
                'width': 25.2,
                'platformFrontY': 36.35,
                'platformDepth': 9.3,
                'landingHeight': 1.2,
                'stepCount': 8,
                'stepRun': 0.35,
                'stepRise': 0.15,
            },
            'sourceRefs': [
                'campus2026',
                'libraryHistory',
                'libraryConstruction2014',
                'librarySeats2024',
                'libraryOpening',
                'gxuLibraryCourtScan2026',
            ],
            'heightBasis': '南楼十一层据 2014 建设资料，2024 在用九、十层交叉核对；北楼六层据校方开放区域。二期建筑总高52.1米据承建方竣工报道；南楼主体檐下、北楼翼部与连廊各段高度依实拍比例估算。',
            'orientationBasis': '北侧时光之门同框照片约束北立面，南楼位于原馆以南；以 OSM 原外环定轴，井体依馆方分层扫描校正，南侧两外翼临院边依分侧影像局部内收。',
        }
    else:
        # Whole mapped irregular footprint is the four-storey academic podium.
        # The tower stands on its south and east edges: a long balcony wing
        # along the south edge, a splayed south-east face along the podium's
        # chamfer, a short wing returning north and a taller block at the east
        # end. The 2019 street views give about 3.0 m storeys and 22 balcony
        # rows above the podium, which is the catalog height of 79.2 m. The
        # 2019 east panorama and the gallery photograph from the north-west
        # put the short wing's roof about 2 m and the taller block about 5 m
        # above that; the gallery photograph shows the wide-window bay on the
        # main roof's west face between the short wing and the inner corner.
        south = Polygon(
            [
                (-31.8, -24.7),
                (12.5, -24.7),
                (16.93, -12.6),
                (8.0, -12.6),
                (8.0, -2.6),
                (1.2, -2.6),
                (1.2, -9.7),
                (-31.8, -9.7),
            ]
        )
        east = Polygon([(8.0, -12.6), (16.93, -12.6), (16.6, -2.6), (8.0, -2.6)])
        north = Polygon([(1.2, -2.6), (14.9, -2.6), (14.9, 5.6), (1.2, 5.6)])
        regions = [
            ('国际学院裙楼', box(-100, -100, 100, 100), 13.2),
            ('公寓南翼', south, 79.2),
            ('公寓东侧高区', east, 83.4),
            ('公寓北翼', north, 81.2),
        ]
    return {
        'origin': center,
        'angle': angle,
        'parts': [
            pack(local.intersection(region), name, height)
            for name, region, height in regions
        ],
    }


def entrance_tree_masks(buildings):
    """Existing modeled entrance reservations, shared by early and final passes."""
    masks = []
    for b in buildings:
        if b.get('landmark') not in (
            'library',
            'international-residence',
            'teaching-ten',
            'teaching-six',
        ):
            continue
        e = b['architecture']
        if b['landmark'] == 'teaching-six':
            for ent in e['entrances']:
                x, y = ent['center']
                w = ent['width'] + 3
                reach = 22 if ent['id'] in ('south', 'north') else 6
                local = translate(
                    rotate(
                        box(-w / 2, -reach, w / 2, 0),
                        ent['angle'],
                        origin=(0, 0),
                        use_radians=True,
                    ),
                    x,
                    y,
                )
                masks.append(
                    (
                        f'{b["id"]}:{ent["id"]}',
                        translate(
                            rotate(local, e['angle'], origin=(0, 0), use_radians=True),
                            *e['origin'],
                        ),
                    )
                )
            continue
        if b['landmark'] == 'teaching-ten':
            masks.append(
                (
                    b['id'] + ':front',
                    translate(
                        rotate(
                            box(-6, -23, 6, -17.5),
                            e['angle'],
                            origin=(0, 0),
                            use_radians=True,
                        ),
                        *e['origin'],
                    ),
                )
            )
            continue
        entrances = (
            [(-23, -45.5, 27, -35), (-13.3, 26.9, 12.2, 39.2)]
            if b['landmark'] == 'library'
            else [(-3, -32, 18, -24)]
        )
        for index, bounds in enumerate(entrances):
            masks.append(
                (
                    f'{b["id"]}:{index}',
                    translate(
                        rotate(
                            box(*bounds), e['angle'], origin=(0, 0), use_radians=True
                        ),
                        *e['origin'],
                    ),
                )
            )
    return masks


def clear_entrance_trees(trees, buildings):
    """Clear crowns from modelled stairs / colonnades, without reseeding other trees."""
    from shapely.geometry import Point
    from shapely.ops import unary_union

    mask = unary_union([geometry for _, geometry in entrance_tree_masks(buildings)])
    return [t for t in trees if mask.distance(Point(t[0], t[1])) > 4 * t[2] / 9 + 1]


def teaching_ten_envelope(b):
    """Estimated height zones partition the real footprint without filling recesses."""
    p = Polygon(b['polygons'][0][0], b['polygons'][0][1:])
    edges = list(zip(p.exterior.coords, list(p.exterior.coords)[1:]))
    a, c = max(edges, key=lambda ab: math.dist(*ab))
    angle = math.atan2(c[1] - a[1], c[0] - a[0]) % math.pi
    origin = (166, -190)
    local = translate(
        rotate(p, -angle, origin=origin, use_radians=True), -origin[0], -origin[1]
    )
    north = local.intersection(box(-100, 26, 100, 100))
    link = local.intersection(box(-5, 13, 8, 26))
    # The 2025-03-25 World Imagery tile resolves a round roof about 21 m across.
    from shapely.geometry import Point

    central = local.intersection(Point(0.8, 0).buffer(10.5, quad_segs=16))
    low = local.difference(north.union(link).union(central))
    return {
        'origin': list(origin),
        'angle': angle,
        'parts': [
            pack(low, '南侧弧形教学区', 9.9),
            pack(central, '中央圆形高屋面', 13.2),
            pack(link, '南北连接空间', 6.6),
            pack(north, '北侧六层教学翼', 19.8),
        ],
        'footprint': list(local.exterior.coords),
        'entrance': [0, -19.35],
        'heightBasis': '中央圆屋面按 2025-03-25 影像估径；基金会项目册记 A 座三层、B 座六层，分区标高按 3.3 米层高估算',
    }


def teaching_six_envelope(b):
    """2025 official entrance diagram: central N/S passage and two side portals."""
    p = Polygon(b['polygons'][0][0], b['polygons'][0][1:])
    a, c = list(p.exterior.coords)[:2]
    angle = math.atan2(c[1] - a[1], c[0] - a[0]) % math.pi
    origin = [(p.bounds[i] + p.bounds[i + 2]) / 2 for i in (0, 1)]
    local = translate(
        rotate(p, -angle, origin=origin, use_radians=True), -origin[0], -origin[1]
    )
    # Openings follow the diagram; widths and clear heights are visual estimates.
    passages = box(-4, -31, 4, 31).union(box(-7, -31, 7, -13)).union(box(-7, 13, 7, 31))
    passages = passages.union(box(-59, -3.5, -34, 3.5)).union(box(34, -3.5, 59, 3.5))
    return {
        'origin': origin,
        'angle': angle,
        'parts': [
            pack(local.difference(passages), '首层教室与门厅实墙', 5.2),
            pack(local, '二至六层及三个内院', b['height'] - 5.2),
        ],
        'footprint': list(local.exterior.coords),
        'entrances': [
            {'id': n, 'center': c, 'angle': a, 'width': w}
            for n, c, a, w in [
                ('south', [0, -29.966], 0, 14),
                ('north', [0, 29.966], math.pi, 14),
                ('west', [-57.116, 0], -math.pi / 2, 7),
                ('east', [57.116, 0], math.pi / 2, 7),
            ]
        ],
        'passageCeilings': pack(local.intersection(passages), '架空通道顶板', 0.2),
        'entranceBasis': '2025-12-17 校方六教入口示意图；宽度、净高与台阶尺寸估算',
    }
