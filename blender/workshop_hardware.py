"""Street-visible metalwork, window fittings and roof drainage at the workshops."""

import math

from computing_bays import BayWall
from engineering_training import NORTH_FLOOR, porch_arc
from geometry import Mesh
from teaching_lane import outside_unit

METAL = 'a1a6a3'
FRAME = '9a9788'
GUTTER = '838d94'


def edge_box(w, u, d, h, width, depth, height, color):
    w.mesh.box(*w.point(u, h, d), width, depth, height, color, math.atan2(w.ty, w.tx))


def shutter(w, u):
    """A recessed personnel door inside the steel rolling shutter."""
    m = w.mesh
    for s in (-1, 1):
        edge_box(w, u + s * 2.048, 0.205, 1.744, 0.096, 0.317, 3.433, '929699')
        edge_box(w, u + s * 2.006, 0.042, 1.744, 0.025, 0.068, 3.43, 'd3d5d1')
    edge_box(w, u, 0.315, 3.331, 4.197, 0.383, 0.196, '747878')
    edge_box(w, u, 0.489, 0.067, 4.085, 0.076, 0.103, '8c8b77')
    gate = u - w.length / 18 + 0.28
    for du in (0.52, 1.55):
        edge_box(w, gate + du, 0.431, 1.0, 0.044, 0.052, 1.986, FRAME)
    edge_box(w, gate + 1.035, 0.428, 1.97, 1.07, 0.062, 0.051, FRAME)
    edge_box(w, gate + 1.329, 0.402, 1.028, 0.081, 0.059, 0.224, '6b6f70')
    edge_box(w, gate + 1.343, 0.339, 1.059, 0.214, 0.084, 0.036, 'bdbeae')
    for h in (0.232, 1.119, 1.771):
        edge_box(w, gate + 0.515, 0.394, h, 0.068, 0.052, 0.102, METAL)
    # Projecting junction box and a conduit running under the lintel.
    edge_box(w, gate - 0.162, -0.069, 1.43, 0.217, 0.183, 0.387, 'adafa9')
    edge_box(w, gate - 0.162, -0.166, 1.465, 0.142, 0.017, 0.135, '50585d')
    m.line(
        w.point(gate - 0.162, 1.59, -0.049),
        w.point(gate - 0.162, 3.474, -0.049),
        0.018,
        '909693',
    )
    edge_box(w, u, -0.728, 3.597, w.length / 9 + 0.071, 0.078, 0.066, 'b3afa2')


def drainage(m, w):
    length = w.length
    edge_box(w, length * 0.5, -0.103, 6.391, length, 0.148, 0.145, 'c5c5bb')
    for j in (1, 4, 8):
        u = w.length * j / 9
        pipe = [(0.149, -0.31), (0.322, -0.107), (6.119, -0.107), (6.354, -0.117)]
        for (a, b), (c, d) in zip(pipe, pipe[1:]):
            m.line(w.point(u, a, b), w.point(u, c, d), 0.049, 'd3d2c6', 9)
        for h in (0.563, 2.28, 3.674, 4.351, 5.865):
            edge_box(w, u, -0.091, h, 0.144, 0.199, 0.045, GUTTER)
    for j in (0, 3, 7):
        x, n, h = w.point((j + 0.454) * length / 9, 3.665, -0.377)
        outside_unit(m, x, n, h, side=1)
    x, n, h = w.point(7 * length / 9 + 0.449, 0.389, -0.467)
    outside_unit(m, x, n, h, side=1)
    m.box(x, n - 0.209, NORTH_FLOOR + 0.046, 1.016, 0.516, 0.216, 'a69987')


def fittings(ring):
    m, lights = Mesh(), Mesh()
    walls = [BayWall(m, a, b, NORTH_FLOOR, True) for a, b in zip(ring[:4], ring[1:5])]
    main = walls[3]
    module = main.length / 9
    shutter(main, 6.5 * module)
    drainage(m, main)
    for j in range(9):
        u = (j + 0.5) * module
        if j != 6:
            edge_box(main, u, -0.054, 1.252, module - 0.38, 0.152, 0.102, 'bdb7aa')
            for k in range(6):
                edge_box(
                    main,
                    u + (k - 2.5) * (module - 0.56) / 6,
                    0.047,
                    2.229,
                    0.021,
                    0.069,
                    1.876,
                    '929895',
                )
            for k in range(4):
                edge_box(
                    main,
                    u,
                    -0.026,
                    0.165 + k * 0.168,
                    module - 0.022,
                    0.044,
                    0.012,
                    '676969',
                )
        if j in (0, 2, 4, 6, 8):
            d, h = (-0.376, 3.411) if j == 6 else (-0.147, 3.634)
            edge_box(main, u, d, h, 0.843, 0.211, 0.104, '828588')
            lights.box(*main.point(u, h - 0.064, d), 0.76, 0.18, 0.049, 'ffe2b3')
            if j != 6:
                edge_box(main, u, -0.065, 3.647, 0.109, 0.107, 0.267, 'a6aaa9')
    west, center, east = walls[:3]
    for i, w in enumerate((west, center, east)):
        for j in (0.26, 0.74):
            u = w.length * j
            x0, n0, h = w.point(u, 6.277)
            x1, n1 = porch_arc(walls, (i + j) / 3)
            x = 0.514 * x0 + 0.486 * x1
            n = 0.514 * n0 + 0.486 * n1
            m.cylinder(x, n, h + 0.155, 0.042, 0.231, '958974', 7)
            m.cylinder(x, n, h, 0.184, 0.142, '806f61', 12)
            lights.cylinder(x, n, h - 0.073, 0.154, 0.018, 'ffe19f', 12)
        if i == 1:
            for k in range(10):
                edge_box(
                    w,
                    0.412 + (w.length - 0.824) * k / 9,
                    0.518,
                    1.96,
                    0.033,
                    0.033,
                    2.642,
                    '6b7171',
                )
    for x, n in [porch_arc(walls, t) for t in (1 / 3, 2 / 3)]:
        for h in (0.823, 3.248, 6.252):
            m.box(x, n, NORTH_FLOOR + h, 0.568, 0.594, 0.105, 'a59d8c')
    # Thin shadow strip at the head of the lower rear windows.
    a, b = ring[9:11]
    rear = BayWall(m, a, b, 0.07, True)
    edge_box(rear, rear.length * 0.5, -0.12, 6.548, rear.length, 0.289, 0.128, 'b4b2a4')
    return m, lights
