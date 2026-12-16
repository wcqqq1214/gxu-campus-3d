"""North entrance to the university library.

BV15V4y1u7Eo at 02:01–03 and BV1hNpuznEqH at 00:59–01:01 show the
flanking gardens, open crosswalk and pale surface up to the road.
Casually parked vehicles in the 2019 panorama are not permanent bays.
The edges are estimated relative to the steps and the outermost columns.
"""

from court_garden import planter
from court_surfaces import Frame
from geometry import Mesh
from library_lanes import side_lanes
from library_north_square import north_square
from library_north_steps import INNER_LIFT
from library_parking import parking
from library_reading_court import reading_court
from library_terrace import terrace
from library_trim import closeups


def cases(m, x, y, floor, side):
    # Freestanding display frames in the two window recesses. Only the
    # sheet layout is represented. No event copy or images are embedded.
    def box(u, v, h, w, d, t, color):
        m.box(x + u, y + v, floor + h, w, d, t, color)

    metal = '77514a' if side > 0 else '828f96'
    for sign in (-1, 1):
        box(sign * 1.302, 0, 0.978, 0.068, 0.095, 1.935, metal)
        box(sign * 1.302, 0, 0.034, 0.112, 0.617, 0.068, '5e6465')
    box(0, 0, 1.218, 2.573, 0.098, 1.27, metal)
    box(0, 0.052, 1.217, 2.481, 0.015, 1.153, 'c9d5d5')
    box(0, 0, 1.883, 2.747, 0.218, 0.072, metal)
    for i in range(3):
        u = (i - 1) * 0.805
        box(u, 0.068, 1.21, 0.745, 0.015, 1.035, 'f8f5ec')
        box(u, 0.08, 1.606, 0.675, 0.011, 0.098, '497898' if i != 1 else '6f9990')
        for j in range(2):
            for k in range(3):
                box(
                    u + (j - 0.5) * 0.33,
                    0.08,
                    1.418 - k * 0.28,
                    0.297,
                    0.012,
                    0.187,
                    'c6cdc9' if (i + j + k) % 3 else '95b4c0',
                )


def library_front(scene, b, ground):
    arch = b['architecture']
    spec = arch['northEntry']
    frame = Frame(*arch['origin'], arch['angle'])
    z = b['elevation']
    plants = Mesh()
    yield from north_square(scene, ground, frame, plants)
    yield from side_lanes(scene, frame, ground, plants)
    yield from parking(scene, frame, ground, plants)
    yield from reading_court(frame, ground, plants)
    furniture = Mesh()
    cx = spec['centerX']
    floor = z + spec['landingHeight'] + INNER_LIFT
    for side in (-1, 1):
        planter(furniture, plants, cx + side * 4.355, 28.256, floor, 1.072, tall=True)
        cases(furniture, cx + side * 8.654, 30.729, floor, side)
    yield 'library-front', '北厅门前陈设', frame.place(furniture), 'roads', {}
    yield from closeups(scene, frame, z)
    yield from terrace(scene, frame, ground, z, plants)
    yield (
        'library-leaves',
        '南北楼绿篱与门前盆栽',
        frame.place(plants),
        'vegetation',
        {},
    )
