"""Animal Science's stepped southwest laboratory and the west end of its north wing.

Sources: GXU agriculture anniversary film, 255 s (2022, roof and gallery),
and street panoramas 09007200011605171750039128P, 09007200011605171750069448P,
09007200121903051145166669B and 09007200121903051145139399B. The low laboratory,
five tall bays, blank end wall and entrance are visible. Dimensions, material
colours and details behind trees are estimates, in metres.
"""

import math

import numpy as np

# Outer polygon, corner 4. Local X follows the south wall towards corner 3.
ORIGIN = (235.1995454847234, -286.72692399974824)
C, S = 0.9805026749575626, 0.1965057363057482
BASE = 3.9
OLD_TOP = 16.5
LOW_TOP = 10.35
ID = 'relation/11564704'


def transform(vertices, *, datum=BASE):
    """Regrade only the southwest wing within its host building or chunk.

    ENU coordinates, in absolute metres, before the new architectural finishes.
    Recognize the old five-floor window courses as well as the roof, so reruns
    are idempotent even on separate material batches of the two quantized LODs.
    """
    result = vertices.copy()
    e, n, h = vertices.T
    x = (e - ORIGIN[0]) * C + (n - ORIGIN[1]) * S
    y = -(e - ORIGIN[0]) * S + (n - ORIGIN[1]) * C
    z = h - datum
    # The gallery roof and the lab meet at the west jamb of the open passage.
    # Its cap and return are restored by the companion fitment. Do not pull the
    # four corridor slabs, their trim or the taller office wall down with it.
    near = (x > -0.42) & (x < 48.11) & (y > -0.42) & (y < 25.87)
    roof = (np.abs(z - OLD_TOP) < 0.012) & (x < 47.8)
    # A window on the west wall straddles the northern joint at y=25.52.
    in_lab = ((y < 24.1) & ((x < 47.4) | (y < 23.70))) | ((x < 0.12) & (y < 25.87))
    panel = np.remainder(z, 3.3)
    course = np.minimum.reduce(
        [np.abs(panel - level) for level in (0.790, 0.9405, 2.7555, 2.906)]
    )
    window = (z > 0.74) & (z < 16.13) & (course < 0.017) & in_lab
    mask = near & (roof | window)
    result[mask, 2] = datum + z[mask] * (LOW_TOP / OLD_TOP)
    return result, mask


def apply_mesh(mesh, datum=BASE):
    """Apply after the ordinary office near/base mesh is assembled."""
    updated, mask = transform(np.asarray(mesh.v, dtype=float), datum=datum)
    for index in np.flatnonzero(mask):
        mesh.v[index] = tuple(updated[index])
    return int(mask.sum())


def apply_native(scene):
    """Update a previously built Blender object without altering topology."""
    obj = next(
        o for o in scene.objects if o.get('featureId') == ID and o.type == 'MESH'
    )
    if not np.allclose(obj.matrix_world, np.eye(4)):
        raise ValueError('Expected world coordinates for Animal Science')
    verts = obj.data.vertices
    points = np.empty((len(verts), 3), dtype=np.float32)
    verts.foreach_get('co', points.ravel())
    updated, mask = transform(points.astype(float))
    if mask.any():
        verts.foreach_set('co', updated.astype(np.float32).ravel())
        obj.data.update()
    return int(mask.sum())


def _panel(m, x, y, z, width, height, colour):
    """A flush finish facing the south service lane."""
    l, r = x - width / 2, x + width / 2
    m.face([(l, y, z), (r, y, z), (r, y, z + height), (l, y, z + height)], colour)


def _steel_light(m, x, y, z, w, h, i, divisions):
    # Thin glazing bars share a single draw material with the concrete. Keep
    # depth on the perimeter, profiles and the handful of open casements.
    _panel(m, x, y - 0.012, z, w, h, '474d4c')
    panes = ('536469', '697879', '536568', '59696e', '69777a', '5d7075', '546161')
    _panel(m, x, y - 0.022, z + 0.074, w - 0.106, h - 0.147, panes[i % len(panes)])
    _panel(
        m,
        x,
        y - 0.031,
        z + 0.69 * h,
        w - 0.102,
        0.278 * h,
        '77878b' if i % 3 else '667276',
    )
    for col in range(1, divisions):
        u = x + w * (col / divisions - 0.5)
        _panel(m, u, y - 0.044, z + 0.044, 0.043, h - 0.088, 'b5b6ae')
    for a in (0.32, 0.68):
        _panel(m, x, y - 0.053, z + h * a, w, 0.059, 'b3b5af')
    m.box(x, y - 0.058, z - 0.022, w + 0.095, 0.157, 0.081, 'b5b2a8')
    if i in (3, 9, 12, 18, 24, 29):
        # Pivoted sash and the darker bay immediately behind it.
        width = w / divisions
        left = x - w / 2 + width
        _panel(
            m,
            left + width * 0.5,
            y - 0.06,
            z + 0.073,
            width - 0.056,
            h * 0.68 - 0.101,
            '304244',
        )
        span = width - 0.038
        m.box(
            left + 0.5 * span * math.cos(0.81),
            y - 0.052 - 0.5 * span * math.sin(0.81),
            z + h * 0.344,
            span,
            0.042,
            h * 0.66,
            '768180',
            -0.81,
        )


def _compressor(m, x, y, z):
    # Small projecting condenser and brackets below the older steel windows.
    m.box(x, y - 0.24, z, 0.872, 0.50, 0.608, 'd5d3c8')
    _panel(m, x - 0.08, y - 0.502, z - 0.24, 0.556, 0.48, '737979')
    for i in range(4):
        _panel(m, x - 0.08, y - 0.51, z - 0.182 + i * 0.108, 0.566, 0.032, 'babdb6')
    for s in (-1, 1):
        m.box(x + s * 0.292, y - 0.259, z - 0.347, 0.067, 0.54, 0.091, '746f64')


def _labs(m):
    # The southwest bank is five bays wide. Concrete blades frame the proud
    # upper level. The lower range to its east has just two rows of tall lights.
    m.box(23.74, -0.174, 5.012, 48.30, 0.49, 10.69, 'd2cfc4')
    m.box(9.995, 5.537, 12.147, 20.81, 12.038, 3.672, 'c8c6bd')
    m.box(9.99, -0.618, 11.382, 20.82, 0.49, 4.995, 'b6b3a8')
    m.box(9.99, -0.618, 8.863, 20.84, 0.52, 0.117, '949187')
    for j in range(6):
        x = -0.318 + j * 4.122
        m.box(x, -0.858, 11.541, 0.191, 0.391, 5.210, 'd5d2c7')
        m.box(x, -0.609, 8.826, 0.178, 0.712, 0.206, 'a3a198')
    for i in range(5):
        x = 1.743 + i * 4.122
        for level, h in enumerate((0.798, 5.013, 10.003)):
            upper = level == 2
            _steel_light(
                m,
                x,
                -0.863 if upper else -0.419,
                h,
                3.88 if upper else 3.245,
                2.658 if upper else 2.995,
                5 * level + i,
                5,
            )
    for i in range(8):
        x = 22.132 + i * 3.414
        w = 2.17 if i >= 6 else 2.756
        for j, z in enumerate((0.805, 5.29)):
            _steel_light(
                m, x, -0.419, z, w, 3.068 if j == 0 else 2.791, 15 + i + j * 8, 4
            )
    for h in (0.602, 4.299, 8.411):
        m.box(23.73, -0.429, h, 48.25, 0.042, 0.035, 'aaa79e')
    for x, y, z in (
        (14.95, -0.863, 9.565),
        (21.16, -0.419, 9.038),
        (32.86, -0.419, 7.95),
        (39.66, -0.419, 7.95),
        (43.95, -0.419, 4.63),
    ):
        _compressor(m, x, y, z)
    for x in (-0.245, 20.446, 47.542):
        m.box(x, -0.51, 4.278, 0.096, 0.145, 8.456, 'aca9a2')
    # The shallow east return is blank in the oblique view from the entrance.
    m.box(47.887, 11.781, 5.105, 0.418, 24.386, 10.597, 'cdcbc1')
    for h in (0.628, 4.29, 8.394):
        m.box(48.112, 11.803, h, 0.045, 24.348, 0.032, 'aaa89f')


def _roof(m):
    # The courtyard void is retained. Only the higher western roof projects
    # past the original eaves. Short upstands and weathered coping catch light
    # in the half-second overhead pass.
    for left, right, front, back, top in [
        (-0.455, 20.46, -0.877, 11.623, 14.021),
        (20.46, 48.16, -0.489, 9.195, 10.432),
        (36.04, 48.16, 9.195, 20.75, 10.432),
        (39.93, 48.16, 20.75, 23.953, 10.432),
        (-0.445, 20.431, 11.623, 23.953, 10.432),
    ]:
        x, y = (left + right) / 2, (front + back) / 2
        w, d = right - left, back - front
        m.box(x, y, top - 0.065, w, d, 0.13, '898981', bottom=False)
        for i in range(1, round(w / 3.95)):
            m.box(
                left + w * i / round(w / 3.95),
                y,
                top + 0.004,
                0.045,
                d - 0.072,
                0.022,
                '7a7b76',
                bottom=False,
            )
    for a, b, h in [
        ((-0.422, -0.856), (20.418, -0.856), 14.018),
        ((-0.422, 11.58), (20.418, 11.58), 14.018),
        ((-0.422, -0.856), (-0.422, 11.58), 14.018),
        ((20.418, -0.856), (20.418, 11.58), 14.018),
        ((20.46, -0.43), (48.107, -0.43), 10.424),
        ((48.107, -0.43), (48.107, 23.911), 10.424),
        ((-0.408, 11.616), (-0.408, 23.936), 10.424),
        ((20.376, 11.616), (20.376, 23.936), 10.424),
        ((20.45, 9.12), (36.061, 9.12), 10.424),
        ((36.085, 9.12), (36.085, 20.701), 10.424),
        ((36.085, 20.701), (39.986, 20.701), 10.424),
        ((39.986, 20.701), (39.986, 23.936), 10.424),
    ]:
        x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        w, d = abs(a[0] - b[0]), abs(a[1] - b[1])
        m.box(x, y, h + 0.092, w or 0.127, d or 0.127, 0.228, 'b3b2a9')
        m.box(x, y, h + 0.218, w or 0.192, d or 0.192, 0.049, 'c4c2b9')


def _west(w, floor):
    # This end faces the lane from Time Gate. It is largely solid masonry.
    # Its two small barred openings, side door and short cantilever are the
    # landmarks in the ground-level views. Local horizontal runs to the south.
    w.box(-5.585, -0.18, 6.807, 12.042, 0.56, 14.341, 'd4cfc2')
    w.box(-17.745, -0.183, 4.974, 12.32, 0.56, 10.814, 'c9c5ba')
    for h in (0.465, 3.551, 7.99, 11.962):
        width = 23.81 if h < 10 else 11.9
        w.box(-width / 2 + 0.09, -0.47, h, width, 0.044, 0.037, 'a3a095')
    for y in (-0.152, 8.955):
        w.box(-y, -0.53, 6.595, 0.076, 0.108, 13.08, 'a29d92')
    for j in range(3):
        for i, u in enumerate((-1.724, -4.104)):
            z = 1.408 + 4.133 * j
            width = 1.624 if i else 1.387
            _panel(w, u, -0.479, z, width, 1.337, 'a5a395')
            _panel(w, u, -0.494, z + 0.072, width - 0.134, 1.201, '505858')
            for k in range(1, 7):
                _panel(
                    w,
                    u + width * (k / 7 - 0.5),
                    -0.518,
                    z + 0.067,
                    0.034,
                    1.188,
                    'b1afa4',
                )
            w.box(u, -0.525, z - 0.023, width + 0.081, 0.156, 0.093, 'bdb8ae')
    _panel(w, -6.89, -0.488, floor, 1.979, 3.085, '8a8271')
    for side in (-1, 1):
        x = -6.89 + 0.455 * side
        _panel(w, x, -0.51, floor + 0.013, 0.891, 2.898, '3e5b52')
        w.box(x - side * 0.31, -0.575, floor + 1.223, 0.039, 0.132, 0.4, 'acaa94')
    w.box(-6.86, -0.868, floor - 0.16, 2.446, 1.17, 0.314, 'aaa699')
    for z in (5.092, 9.341):
        _panel(w, -6.791, -0.483, z, 1.265, 2.274, '6c6b61')
        _panel(w, -6.791, -0.501, z + 0.07, 1.126, 2.09, '4c5754')
    w.box(-4.563, -1.258, 3.219, 9.327, 1.689, 0.226, 'a6a193')
    w.box(-4.563, -2.028, 3.69, 9.338, 0.183, 0.902, 'b3a994')
    w.box(-4.563, -2.03, 4.147, 9.382, 0.241, 0.091, 'c6bdac')
    for x in (-9.124, -0.003):
        w.box(x, -1.21, 3.684, 0.155, 1.512, 0.883, 'b8ae9e')
    # Yellow tiled six-level north return, with a recessed opening beside
    # its stairwell. Keep the photographed upper wall blind.
    w.box(-29.798, -0.192, 10.315, 11.867, 0.598, 21.432, 'dfc59f')
    w.box(-29.794, -0.261, 0.121, 11.873, 0.543, 0.862, 'a08e79')
    w.box(-29.808, -0.265, 21.055, 11.936, 0.607, 0.126, 'e6d3b6')
    for j in range(1, 12):
        _panel(w, -29.806, -0.501, 1.758 * j, 11.824, 0.025, 'c9b18e')
    for x in (-33.413, -30.483, -27.586):
        _panel(w, x, -0.504, 0.508, 0.025, 20.51, 'ceb695')
    _panel(w, -25.436, -0.523, -0.092, 1.698, 3.393, '84745c')
    for x in (-25.806, -25.066):
        _panel(w, x, -0.538, -0.056, 0.692, 3.173, '534f44')
        _panel(w, x, -0.556, 0.845, 0.607, 1.951, '726b57')
    for z in (4.348, 7.828):
        _panel(w, -25.51, -0.536, z, 3.02, 1.905, '665c4d')
        _panel(w, -25.51, -0.563, z + 0.08, 2.865, 1.7, '443f39')
        w.box(-25.51, -0.584, z, 3.158, 0.232, 0.123, 'e0c8a7')


def _gallery(m):
    # Restore the strip shared with the retained five-level gallery. This
    # also encloses the former roof triangles tapering towards the main core.
    m.box(55.27, 24.769, 16.559, 15.183, 1.573, 0.155, 'aaa89f')
    m.box(47.87, 24.111, 13.395, 0.347, 0.39, 6.31, 'cfccbd')
    m.box(47.576, 24.7, 13.392, 0.282, 1.652, 6.335, 'ccc9ba')
    # The higher wing behind the laboratories has continuous shaded galleries,
    # alternating door and window bays and an unbroken solid parapet.
    for a, b, h, colour in [
        (0, 35.792, 21.08, 'e5d8c3'),
        (35.792, 47.702, 20.15, 'dfd2bc'),
    ]:
        width = b - a
        x = (a + b) / 2
        m.box(x, 24.77, (10.26 + h) / 2, width, 1.591, h - 10.26, 'a8a295')
        m.box(x, 24.56, h - 0.535, width, 1.918, 1.04, colour)
        m.box(x, 24.555, h + 0.02, width, 2.002, 0.114, 'c3b9aa')
        for j in range(3):
            z = (j + 3) * h / 6
            m.box(x, 23.991, z + 0.454, width, 0.738, 0.95, colour)
            m.box(x, 23.978, z + 0.941, width, 0.804, 0.047, 'c3b498')
            _panel(m, x, 23.952, z + 0.95, width, h / 6 - 1.013, '827c6e')
            span = width / (10 if a == 0 else 4)
            for k in range(10 if a == 0 else 4):
                centre = a + span * (k + 0.5)
                if k % 3:
                    _panel(m, centre, 23.926, z + 0.937, 1.093, 1.624, '564a41')
                else:
                    _panel(m, centre, 23.926, z + 1.223, 1.55, 1.112, '57605e')
                    _panel(m, centre, 23.905, z + 1.223, 0.039, 1.112, 'c2b7a8')
        m.box(a + 0.121, 23.962, (10.26 + h) / 2, 0.256, 0.738, h - 10.26, colour)
        m.box(b - 0.158, 23.97, (10.26 + h) / 2, 0.301, 0.776, h - 10.26, colour)
    m.box(35.798, 23.894, 15.116, 1.443, 0.97, 9.75, 'e6dac6')
    for h in (11.601, 14.929, 18.286):
        _panel(m, 35.797, 23.389, h, 0.66, 1.151, '706c63')
        m.box(35.796, 23.317, h, 0.841, 0.256, 0.152, 'aba399')


def animal_wing(scene, b, ground):
    """Yield one lightweight vertex-coloured fitment in campus coordinates."""
    from geometry import Mesh

    if b['id'] != ID:
        raise ValueError('Expected the animal science college')
    datum = b['elevation']
    x, y = ORIGIN
    floor = ground(x - 0.8 * C - 6.86 * S, y - 0.8 * S + 6.86 * C) - datum + 0.115
    wing, west = Mesh(), Mesh()
    _labs(wing)
    _roof(wing)
    _gallery(wing)
    _west(west, floor)
    west.rotate_z(0, 0, -math.pi / 2)
    wing.extend(west)
    wing.v = [(x + C * u - S * v, y + S * u + C * v, datum + h) for u, v, h in wing.v]
    yield 'animal-wing', '西侧实验楼、北翼端墙及转角连廊', wing, 'buildings', {}
