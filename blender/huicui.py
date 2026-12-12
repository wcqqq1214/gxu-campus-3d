"""Huicui north hotel wing and shared journalism envelope; photo-scaled, not surveyed."""

import math

from dining_interiors import interior_finish
from geometry import Mesh
from huicui_arcade import arcade
from huicui_front import dining_windows, finishes, hotel_lobby
from huicui_roofs import connectors, roofs
from huicui_stair import east_stair_entry
from huicui_wings import end_wall, loggia, window, wing_front


def compact_source(obj):
    """Weld coincident source vertices while retaining face UVs and named groups."""
    import bmesh

    mesh = bmesh.new()
    mesh.from_mesh(obj.data)
    bmesh.ops.remove_doubles(mesh, verts=list(mesh.verts), dist=0.000001)
    mesh.to_mesh(obj.data)
    mesh.free()
    obj.data.update()


def huicui(b, z, C, detail=True):
    finishes(C)
    e = b['architecture']
    m = Mesh()
    x0, y0, x1, yn = e['bounds']
    half = (x1 - x0) / 2
    # The two court-side edges of the mapped footprint set the wing depth.
    rear = sum(abs(y) for _, y in e['footprint'][1][:-1]) / 4
    for north, label in [(True, '北翼'), (False, '南翼')]:
        front = yn if north else -y0
        depth = e['arcadeDepth'] if north else 3.1

        def add(group, part):
            if not north:
                part.rotate_z(0, 0, math.pi)
            m.add_part(label + ' · ' + group, part)

        add('柱网、退进玻璃与外梯', arcade(C, detail, north, half, front, rear, depth))
        add(
            '三四层方窗、五六层挑窗与竖肋',
            wing_front(C, detail, north, half, front, rear),
        )
        add('五六层开敞端廊及护栏', loggia(C, detail, half, front, rear))
        add('开敞侧山墙', end_wall(C, detail, half, front, rear, True))
        add('悬挑侧山墙', end_wall(C, detail, half, front, rear, False))
        court = Mesh()
        for h in (2.8, 6.1, 10.86, 14.58, 19.04, 22.9, 27.15):
            for i in range(20):
                x = i * 4 - 38
                site_x = x if north else -x
                if h < 16.7 and not -4 < site_x < 16.7:
                    continue
                if h < 24 and site_x > 16.7:
                    continue
                if 16.7 < h < 24 and x < -36:
                    continue
                window(court, C, detail, -x, -rear, h, 2.2, 2.35, 2, (0.52,))
        court.rotate_z(0, 0, math.pi)
        add('内院窗列（估算）', court)
    dining = Mesh()
    dining_windows(dining, yn, 0, C, detail)
    m.add_part('七楼北立面 · 石材窗框与外开扇', dining)
    m.add_part('荟萃楼北门 · 双柱雨棚与玻璃门', hotel_lobby(yn, 0, C, detail))

    def entry_glass(out, x, y, zz, w, h, angle, divisions):
        glazing = Mesh()
        window(glazing, C, detail, 0, 0, zz, w, h, divisions, (0.33, 0.58, 0.8))
        glazing.rotate_z(0, 0, angle - math.pi)
        glazing.v = [(xx + x, yy + y, v) for xx, yy, v in glazing.v]
        out.extend(glazing)

    m.add_part(
        '新闻教学区东端入口首跑',
        east_stair_entry(
            e['eastStairEntry'], 0, e['arcadeClearHeight'], C, detail, entry_glass
        ),
    )
    west, east = connectors(C, detail, rear, e['footprint'][0])
    m.add_part('西侧弧厅及金属窗肋', west)
    m.add_part('东侧连廊 · 遮阳片、天窗及底层通道', east)
    m.add_part(
        '双翼屋顶 · 女儿墙、屋面台及设备列',
        roofs(C, detail, half, yn, rear, b['height']),
    )
    if detail:
        # Preserve the backing surfaces and depth behind the seventh-floor windows.
        room = Mesh()
        stone = interior_finish(C, 'banquetWall', (0.70, 0.63, 0.50), 0.81)
        room.box(0, 0, -0.04, 6.8, 6.8, 0.08, stone)
        room.box(0, 3.26, 1.61, 6.8, 0.16, 3.22, stone)
        room.box(3.34, 0, 1.61, 0.12, 6.6, 3.22, stone)
        room.v = [(x, y + yn - 8, zz + 24.58) for x, y, zz in room.v]
        m.add_part('七楼窗后楼板与墙面', room)
    m.rotate_z(0, 0, e['angle'])
    ox, oy = e['origin']
    m.v = [(x + ox, y + oy, zz + z) for x, y, zz in m.v]
    return m
