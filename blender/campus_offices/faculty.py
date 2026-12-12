"""Sports College dispatch and Animal Reproduction Institute facades."""

from geometry import Mesh
from humanities_facades import finish

SPORTS = 'way/948683812'
MODEL_IDS = (SPORTS, 'way/880036336')


def surface(m, l, r, b, t, d, mat):
    m.face([(l, d, b), (r, d, b), (r, d, t), (l, d, t)], mat)


def window(m, x, h, w, height, glass, frame, fine, grille=False, *, jamb_back=-0.1095):
    bottom = h - height / 2
    top = h + height / 2
    surface(m, x - w / 2, x + w / 2, bottom, top, -0.108, glass)
    front = -0.1645
    for u in (x - w / 2, x + w / 2):
        m.box(u, (front + jamb_back) / 2, h, 0.05, jamb_back - front, height, frame)
    m.box(x, -0.137, h, 0.05, 0.055, height, frame)
    for v in (bottom, top):
        m.box(x, (front + jamb_back) / 2, v, w, jamb_back - front, 0.05, frame)
    m.box(x, -0.137, top - height * 0.32, w, 0.055, 0.05, frame)
    if fine and grille:
        for i in range(1, 8):
            surface(
                m,
                x - w / 2 + w * i / 8 - 0.009,
                x - w / 2 + w * i / 8 + 0.009,
                bottom,
                top,
                -0.17,
                frame,
            )
        m.box(x, -0.16, h, w, 0.035, 0.025, frame)


def animal(b, z, C, detail):
    from college_facades import attach, wall_frame

    mesh = Mesh()
    ring = b['polygons'][0][0]
    wallmat = finish(C, 'FacultyAnimalWallTile', (0.50, 0.337, 0.275), 0.83)
    endwall = finish(C, 'FacultyAnimalEndTile', (0.54, 0.398, 0.335), 0.79)
    course = finish(C, 'FacultyAnimalTileBand', (0.36, 0.289, 0.255), 0.79)
    base = finish(C, 'FacultyAnimalBrownPlinth', (0.275, 0.206, 0.17), 0.78)
    metal = finish(C, 'FacultyAnimalMetal', (0.55, 0.532, 0.424), 0.57, 0.15)
    edgecap = finish(C, 'FacultyAnimalCapping', (0.135, 0.118, 0.097), 0.64, 0.19)
    awning = finish(C, 'FacultyAnimalMetalSash', (0.111, 0.145, 0.109), 0.53, 0.21)
    glass = finish(C, 'FacultyAnimalWindow', (0.09, 0.104, 0.102), 0.4)
    frame = finish(C, 'FacultyAnimalFrame', (0.37, 0.343, 0.30), 0.64)
    for edge in (2, 7, 8):
        wf = wall_frame(ring, edge)
        L = wf[3]
        wall = Mesh()
        if edge == 2:
            surface(wall, -L / 2, L / 2, 0, 10.65, -0.032, endwall)
            for h in (0.47, 3.41, 6.70, 9.92):
                surface(wall, -L / 2, L / 2, h - 0.11, h + 0.11, -0.057, course)
            # One narrow stack on the plain east end, independent of long southern ranges.
            for h in (1.94, 5.15, 8.37):
                window(wall, -0.13, h, 1.68, 2.18, glass, frame, detail, True)
        else:
            surface(wall, -L / 2, L / 2, 0, 6.50, -0.038, wallmat)
            wall.box(0, -0.08, 0.48, L, 0.16, 0.96, base)
            wall.box(0, -0.22, 8.20, L + 0.43, 0.43, 3.32, metal)
            wall.box(0, -0.38, 6.54, L + 0.72, 0.79, 0.20, edgecap)
            wall.box(0, -0.27, 9.98, L + 0.58, 0.57, 0.12, edgecap)
            if detail:
                for i in range(1, round(L / 0.18)):
                    x = -L / 2 + i * 0.18
                    wall.face(
                        [
                            (x, -0.44, 6.57),
                            (x + 0.024, -0.458, 6.57),
                            (x + 0.024, -0.458, 9.91),
                            (x, -0.44, 9.91),
                        ],
                        metal,
                    )
            if edge == 7:
                for i in range(6):
                    x = (i - 2.5) * L / 6.4
                    for h in (2.03, 5.07):
                        window(wall, x, h, 1.31, 1.51, glass, frame, detail, True)
                    if i >= 2:
                        # Four dark top-hinged lights in the pale corrugated cladding.
                        u = (-0.176 + 0.153 * (i - 2)) * L
                        surface(wall, u - 0.68, u + 0.68, 8.12, 9.19, -0.46, edgecap)
                        for shift in (-0.335, 0.335):
                            wall.face(
                                [
                                    (u + shift - 0.322, -0.78, 8.11),
                                    (u + shift + 0.322, -0.78, 8.11),
                                    (u + shift + 0.322, -0.49, 9.17),
                                    (u + shift - 0.322, -0.49, 9.17),
                                ],
                                awning,
                            )
                for h in (2.92, 5.96):
                    wall.box(0, -0.39, h, L - 0.60, 0.78, 0.16, course)
            else:
                wall.box(0, -1.13, 3.32, 3.61, 2.26, 0.20, course)
                window(wall, 0, 1.50, 2.02, 2.99, glass, frame, detail)
        attach(mesh, wall, wf, z)
    return mesh


def build(b, z, C, detail, ordinary):
    if b['id'] == SPORTS:
        from sports_college import sports_college

        return sports_college(b, z, C, detail)
    ring = b['polygons'][0][0]
    assert (
        not b['form']['parts']
        and len(b['polygons']) == 1
        and len(b['polygons'][0]) == 1
    )
    part = dict(
        polygons=b['polygons'],
        triangles=b['roofTriangles'],
        height=b['form']['height'],
        roof=b['form']['roof'],
        parapetEdges=[
            (a, c) for i, (a, c) in enumerate(zip(ring, ring[1:])) if i not in (7, 8)
        ],
    )
    local = {**b, 'form': {**b['form'], 'parts': [part]}}
    return ordinary(local, z, C, detail)
