"""Near-field details in the survey frames of Teaching Six and the library.

Balcony, eave and mullion detail follows the south-facing daytime photographs.
The night film informs the relative brightness and grouping of room lights.
The precise fixture sizes and subdivisions are inferred.
"""

from geometry import Mesh


def strip(mesh, x, plane, bottom, width, depth, height, side, front, top):
    """Folded strip with a front and a sloping top. Ends die into a jamb."""
    a, b = x - width * 0.5, x + width * 0.5
    near = plane * side
    far = (plane - depth) * side
    high = bottom + height
    lip = [(a, near, high), (b, near, high)]
    face = [(a, near, bottom), (b, near, bottom), lip[1], lip[0]]
    cap = [*lip, (b, far, high + depth * 0.26), (a, far, high + depth * 0.26)]
    for pts, colour in [(face, front), (cap, top)]:
        mesh.face(pts if side < 0 else pts[::-1], colour)


def balcony(trim, z):
    # Posts stand 1.54 m off the 29.966 m wall line. Place the four
    # louvres just behind their front edge, below the existing top rail.
    for side in (-1, 1):
        for bay in range(9):
            x = (bay - 4) * 8.55
            for tier in range(4):
                if tier == 0 and abs(x) < 26:
                    continue  # the entrance roof fills this part of the recess
                h = z + 9 + 3.65 * tier
                for j in range(4):
                    strip(
                        trim,
                        x,
                        31.484,
                        h + 0.376 + 0.111 * j,
                        5.905,
                        0.084,
                        0.063,
                        side,
                        '7f8173',
                        'bcb8a2',
                    )
                strip(
                    trim,
                    x,
                    31.667,
                    h + 0.259,
                    5.897,
                    0.19,
                    0.057,
                    side,
                    'bdad99',
                    'ead9bd',
                )
                # A lintel with a dark soffit behind the transom.
                trim.box(x, side * 30.402, h + 3.107, 5.902, 0.494, 0.216, '8c7361')
                strip(
                    trim,
                    x,
                    30.671,
                    h + 3.137,
                    5.899,
                    0.283,
                    0.111,
                    side,
                    'a78a72',
                    'b9a087',
                )
                for edge in (-1, 1):
                    trim.box(
                        x + edge * 1.156,
                        side * 30.258,
                        h + 1.841,
                        0.179,
                        0.159,
                        2.367,
                        '594a42',
                    )
                trim.box(x, side * 30.363, h + 2.837, 5.889, 0.079, 0.057, '4a413d')
        # Joints stop at the raised central stile and reappear on the return.
        for i in range(10):
            x = (i - 4.5) * 8.55
            for edge in (-1, 1):
                trim.box(
                    x + edge * 0.286,
                    side * 31.911,
                    z + 15.162,
                    0.032,
                    0.044,
                    12.36,
                    '988979',
                )
                for j in range(7):
                    h = z + 10.839 + j * 1.825
                    trim.box(
                        x + edge * 0.767,
                        side * 31.900,
                        h,
                        1.051,
                        0.031,
                        0.026,
                        'ab9b84',
                    )
                    trim.box(
                        x + edge * 1.33, side * 31.18, h, 0.029, 1.411, 0.026, '98846e'
                    )
            for level, extent in ((21.422, 2.963), (23.324, 2.875)):
                trim.box(x, side * 31.556, z + level, extent, 1.04, 0.086, 'b9a48c')
            trim.box(x, side * 31.495, z + 23.975, 3.157, 1.272, 0.132, 'e1cfb2')
        # Detail visible in the raised roof slot from the gardens.
        for y, w, h, d, t, color in [
            (31.15, 99.97, 25.712, 0.161, 0.146, '805b43'),
            (31.211, 100.082, 25.963, 0.128, 0.104, 'b08866'),
            (30.096, 85.61, 24.928, 0.157, 0.096, '9e8976'),
        ]:
            trim.box(0, side * y, z + h, w, d, t, color)


def luminaire(shell, light, x, y, h, w, d):
    """Shallow flush box, recessed inner rim and opal insert."""
    shell.box(x, y, h - 0.023, w + 0.144, d + 0.133, 0.066, '84715d')
    shell.box(x, y, h - 0.061, w + 0.053, d + 0.046, 0.033, '4d4941')
    light.box(x, y, h - 0.078, w, d, 0.029, 'fff3d3')


def sixth_canopy(frame, z):
    metal, lights, edgework = Mesh(), Mesh(), Mesh()
    for side in (-1, 1):
        # The main soffit already has sixteen square coffers. Keep the
        # luminaires inside them and align the edge trim with the beams.
        for i in range(16):
            x = (i - 7.5) * 3
            y = side * 33.14
            for edge in (-1, 1):
                metal.box(x + edge * 1.236, y, z + 9.239, 0.127, 2.849, 0.165, 'b4a489')
                metal.box(x, y + edge * 1.268, z + 9.233, 2.4, 0.153, 0.167, 'cbbba0')
            luminaire(metal, lights, x, y, z + 9.31, 0.908, 0.178)
        for depth, h, width, d, t, col in [
            (35.975, 9.329, 50.66, 0.301, 0.09, '9b8265'),
            (36.294, 9.803, 51.476, 0.186, 0.083, 'ac9172'),
            (36.466, 10.167, 52.584, 0.35, 0.087, '51362d'),
            (36.61, 10.494, 52.622, 0.128, 0.11, '996c47'),
            (36.58, 10.639, 52.632, 0.181, 0.088, '946f50'),
            (28.424, 10.636, 52.613, 0.171, 0.092, '946f50'),
        ]:
            edgework.box(0, side * depth, z + h, width, d, t, col)
        for j in range(17):
            edgework.box(
                (j - 8) * 3, side * 32.508, z + 10.616, 0.05, 8.014, 0.059, '674634'
            )
        for sx in (-1, 1):
            edgework.box(
                sx * 26.236, side * 32.5, z + 10.629, 0.121, 8.18, 0.088, '926e4e'
            )
        # At each door the existing pale rectangular infills are the
        # lamp housings, with the bottom face at 5.09 m above the datum.
        for i in range(4):
            for x in (-2.1, 2.1):
                luminaire(
                    metal, lights, x, side * (15.09 + 4.18 * i), z + 5.09, 0.298, 1.239
                )
            luminaire(
                metal, lights, side * (41.64 + 4.32 * i), 0, z + 5.09, 1.239, 0.298
            )
        # The soffit on the minor east and west doors is lower than that
        # of the main north-south passage (4.675 m).
        for u in (-1, 1):
            luminaire(metal, lights, side * 58.631, u * 1.453, z + 4.675, 0.323, 1.149)

    yield 'six-eaves', '檐板包边及分缝', frame.place(edgework), 'buildings'
    yield 'six-ceiling', '门廊灯槽、檐板与金属收边', frame.place(metal), 'buildings'
    yield 'six-ceiling-lights', '四门与通道嵌灯', frame.place(lights), 'buildings'
