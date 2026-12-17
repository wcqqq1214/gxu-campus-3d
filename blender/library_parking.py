"""West return visible to the right of the library's north facade.

The 02:03 aerial in BV15V4y1u7Eo shows light cars end-on to the lane.
The centres and the number of occupied bays are estimates. Leave a clear
route around them to the north square. No cycle racks on the square.
"""

import math

from campus_parking import parked_car
from court_garden import hedge, shrub
from court_surfaces import (
    Deck,
    lit_surface,
    open_tree_wells,
    panel,
    stations,
    tree_square,
)
from geometry import Mesh
from library_lanes import west_grade


def parking(scene, frame, ground, plants):
    road = scene.objects['roads']
    drive, island, paint = Mesh(), Mesh(), Mesh()
    pavement = Mesh()
    eave = -53.774
    curb = -39.52

    def floor(x, y):
        z = ground(*frame.xy(x, y)) + 0.048
        if x < -61.5:
            z = max(z, west_grade(road, frame, x, y))
        return z

    def stone(i, j, *_):
        return ('ada99f', 'aca99f', 'adaaa1', 'aeaba1')[(i + 3 * j + i * j) % 4]

    def plot(mesh, x0, x1, y0, y1):
        panel(
            mesh,
            mesh,
            stations(x0, x1, 0.73),
            stations(y0, y1, 0.63),
            lambda x, y: (x, y, floor(x, y)),
            stone,
            depth=0.28,
        )

    # Keep the vehicle receiver compact. The rest of the cross pavement
    # does not need wheel masks. The drivers' end of each bay meets the aisle.
    plot(drive, -60.115, eave, 22.94, 39.07)
    plot(pavement, -68.55, -60.115, 20.707, 45.727)
    plot(pavement, -60.115, curb, 20.707, 22.94)
    plot(pavement, -60.115, eave, 39.07, 45.727)
    plot(pavement, eave, curb, 43.58, 45.727)
    plot(pavement, curb, -38.127, 20.707, 35.89)

    # The return slopes back up to the existing transverse path.
    def link(x, t):
        y0 = 45.727
        y1 = 59.915 + 0.041 * (x + 42) + 0.049
        y = y0 + (y1 - y0) * t
        target = lit_surface(road, *frame.xy(x, y1 + 0.066), {'path'})
        if not math.isfinite(target):
            target = floor(x, y1)
        h = max(floor(x, y), target + 0.018 - 0.078 * max(0, y1 - y - 0.57))
        return x, y, h

    panel(
        pavement,
        pavement,
        stations(-68.55, -49.98, 0.56),
        stations(0, 1, 0.034),
        link,
        stone,
        depth=0.64,
    )
    x, y, _ = frame.local(135, -450.1, 0)
    h = Deck.on_walk(pavement).height(x, y)
    pavement = open_tree_wells(pavement, [(x, y, 0.866)])
    tree_square(pavement, x, y, h + 0.059, 1.84, 0.49, opening=0.47)

    panel(
        island,
        island,
        stations(eave, curb, 0.72),
        stations(22.94, 43.58, 0.62),
        lambda x, y: (x, y, floor(x, y) + 0.064),
        lambda i, j, *_: ('778549', '74834a', '738148')[(i * 3 + j * 5 + i * j) % 3],
        depth=0.32,
    )
    root = frame.local(148.4, -458, 0)[:2]
    deck = Deck.on_walk(island)
    island = open_tree_wells(island, [(*root, 0.43)])
    trees = [
        frame.tree(x, y, h, 0, deck.height(x, y))
        for x, y, h in [
            (-50.09, 28.74, 8.12),
            (-45.92, 36.08, 8.78),
            (-49.28, 38.62, 7.45),
        ]
    ]
    for x, y, dx, dy, count in [
        (eave + 0.49, 23.5, 0, 1.03, 16),
        (eave + 0.49, 43.07, 1.05, 0, 13),
    ]:
        line = [
            (x + dx * i, y + dy * i, deck.height(x + dx * i, y + dy * i))
            for i in range(count + 1)
        ]
        hedge(plants, line, 0.89, 0.57, lime=True)
    for x, y, r in [
        (-47.7, 42.18, 1.1),
        (-44.11, 39.2, 1.6),
        (-50.68, 35.17, 1.49),
        (-49.09, 31.14, 1.27),
    ]:
        shrub(plants, x, y, deck.height(x, y), r, r * 0.78)

    deck = Deck.on_walk(drive)
    for j in range(7):
        y = 23.015 + j * 2.663
        deck.stripe(paint, (-59.59, y), (-54.27, y), 0.087, 'e2dfd0')
    deck.stripe(paint, (-54.276, 22.973), (-54.276, 39.03), 0.087, 'e2dfd0')

    cars, seats = Mesh(), []
    pad = frame.place(drive)
    lot = Deck.on_walk(pad)
    for x, y, yaw, paintwork, hatch in [
        (-56.86, 24.37, 0.023, 'silver', True),
        (-56.96, 27.04, -0.011, 'pearl', False),
        (-56.78, 34.97, 0.035, 'pearl', True),
    ]:
        parked_car(
            cars,
            seats,
            lot.height,
            *frame.xy(x, y),
            frame.angle + math.pi / 2 + yaw,
            paintwork,
            hatch=hatch,
        )

    yield 'library-bays', '西翼靠树汽车泊位', pad, 'roads', {}
    yield 'library-cars', '西翼树下停放车辆', cars, 'roads', {'GXU_CarSeats': seats}
    yield 'library-sidewalk', '西翼车道与步行广场', frame.place(pavement), 'roads', {}
    yield 'library-edges', '西翼泊位边线', frame.place(paint), 'roads', {}
    yield (
        'library-grove',
        '西翼泊位后树丛',
        frame.place(island),
        'roads',
        {'GXU_CourtTrees': trees},
    )
