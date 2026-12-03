"""West court approach, viewed from the two 2019 interior panorama stations."""


def west_landing(mesh, point, block, rod, landing, stone):
    mid = 1.05
    # Two short flights run in opposite directions alongside one turning landing.
    joint = -1.28

    def cross_face(t, out0, out1, low, high, toward_end):
        if high <= low:
            return
        face = [
            point(t, out0, low),
            point(t, out1, low),
            point(t, out1, high),
            point(t, out0, high),
        ]
        mesh.face(face if toward_end else face[::-1], stone)

    outline = [(-3.45, 0.04), (joint, 0.04), (joint, 4.25), (-3.45, 4.25)]
    top = [point(t, out, mid) for t, out in outline]
    bottom = [point(t, out, mid - 0.21) for t, out in outline]
    mesh.face(top[::-1], stone)
    mesh.face(bottom, stone)
    for i in (0, 2, 3):
        k = (i + 1) % 4
        mesh.face([top[i], top[k], bottom[k], bottom[i]], stone)
    for u, v in ((0.04, 0.07), (1.94, 2.40)):
        cross_face(joint, u, v, mid - 0.21, mid, False)
    block(-2.94, -2.44, 1.12, 1.65, -0.36, mid - 0.21, stone)
    block(-1.97, -1.49, 2.92, 3.40, -0.36, mid - 0.21, stone)

    def flight(out0, out1, run, rises, start, finish):
        step = run / (rises - 1)
        rise = (finish - start) / rises

        def section(q, out, level):
            return point(joint + q, out, level)

        # Sloping soffit: keep the approach open below the upper flight.
        top0, top1 = start + rise, finish - rise
        low0, low1 = min(start, top0) - 0.20, min(finish, top1) - 0.20
        for j in range(rises - 1):
            q0, q1 = j * step, (j + 1) * step
            level = start + (j + 1) * rise
            below0 = low0 + (low1 - low0) * j / (rises - 1)
            below1 = low0 + (low1 - low0) * (j + 1) / (rises - 1)
            corners = [
                section(q0, out0, level),
                section(q1, out0, level),
                section(q1, out1, level),
                section(q0, out1, level),
            ]
            underside = [
                section(q0, out0, below0),
                section(q1, out0, below1),
                section(q1, out1, below1),
                section(q0, out1, below0),
            ]
            # In this frame +t is east and +out is south.
            mesh.face(corners[::-1], stone)
            mesh.face(underside, stone)
            for i in (0, 2):
                k = (i + 1) % 4
                mesh.face([corners[i], corners[k], underside[k], underside[i]], stone)
            # Expose only the vertical riser, not coincident internal cross sections.
            q = q0 if rise > 0 else q1
            lower = level - abs(rise)
            riser = [
                section(q, out0, lower),
                section(q, out1, lower),
                section(q, out1, level),
                section(q, out0, level),
            ]
            if 0 < q < run - 1e-6:
                mesh.face(riser if rise > 0 else riser[::-1], stone)
        # At the shared landing edge only the difference of the two sections is
        # exposed. The horizontal tread meets this single vertical face.
        slab_low = mid - 0.21
        cross_face(joint, out0, out1, low0, min(top0, slab_low), True)
        cross_face(joint, out0, out1, max(low0, mid), top0, True)
        cross_face(joint, out0, out1, slab_low, min(mid, low0), False)
        cross_face(joint, out0, out1, max(slab_low, top0), mid, False)
        if rise < 0:
            cross_face(joint + run, out0, out1, low1, top1, False)
        # The upper flight ends against the existing gallery's stone jamb.
        for out in (out0 + 0.045, out1 - 0.045):
            for height in (0.45, 0.88):
                rod(
                    (joint, out, start + height),
                    (joint + run, out, finish + height),
                    0.036,
                )
            for j in (0, (rises - 1) // 2, rises - 2):
                q = (j + 0.5) * step
                tread = start + (j + 1) * rise
                rod(
                    (joint + q, out, tread),
                    (joint + q, out, start + (finish - start) * q / run + 0.88),
                    0.033,
                )

    flight(0.07, 1.94, -joint, 5, mid, landing)
    # The released west-court grade is 0.164–0.170 m below the building datum.
    flight(2.40, 4.25, 1.74, 7, mid, -0.17)
    for t in (-3.38, joint - 0.04):
        rod((t, 4.19, mid), (t, 4.19, mid + 0.88), 0.04)
    for height in (0.42, 0.88):
        rod((-3.38, 4.19, mid + height), (joint - 0.04, 4.19, mid + height), 0.035)

    for height in (0.42, 0.88):
        rod((-3.40, 0.04, mid + height), (-3.40, 4.19, mid + height), 0.035)

    # The raised strip turns along the west wall to the existing end canopy.
    # Only the visible deck, exposed soffit and outside handrail are represented.
    ends = [(0.04, mid), (-8.35, 1.23), (-11.3, 1.23)]
    for (u, h), (v, k) in zip(ends, ends[1:]):
        upper = [
            point(t, out, level)
            for t, out, level in [
                (-3.45, u, h),
                (-1.28, u, h),
                (-1.28, v, k),
                (-3.45, v, k),
            ]
        ]
        lower = [(x, y, z - 0.21) for x, y, z in upper]
        mesh.face(upper, stone)
        mesh.face(lower[::-1], stone)
        for i in (1, 3):
            j = (i + 1) % 4
            mesh.face([lower[i], lower[j], upper[j], upper[i]], stone)
        for height in (0.42, 0.88):
            rod((-3.40, u, h + height), (-3.40, v, k + height), 0.035)
        bays = max(1, round(abs(v - u) / 2.1))
        for j in range(bays):
            f = j / bays
            rod(
                (-3.4, u + (v - u) * f, h + (k - h) * f),
                (-3.4, u + (v - u) * f, h + (k - h) * f + 0.88),
                0.036,
            )
    block(-1.28, 0.04, -11.30, -8.35, 1.02, 1.23, stone)
    # A cap closes the visible end of the return at the existing door landing.
    block(-3.45, -1.28, -11.34, -11.30, 1.02, 1.23, stone)
    for out in (-4.8, -10.1):
        block(-2.72, -2.23, out - 0.22, out + 0.22, -0.28, 1.02, stone)


def shutter_approach(mesh, point, block, center, width, edge, sill, head, C, detail):
    back = edge - 0.78
    shutter = C['libraryCourtShutter']
    block(center - width / 2, center + width / 2, 0, back, sill, head, shutter)
    slats = 15 if detail else 8
    for j in range(1, slats):
        h = sill + (head - sill) * j / slats
        block(
            center - width / 2 + 0.05,
            center + width / 2 - 0.05,
            back,
            back + 0.021,
            h - 0.012,
            h + 0.012,
            shutter,
        )
    for side in (-1, 1):
        # The wing walls splay in plan and their coping drops towards the court.
        previous = None
        for j in range(9):
            f = j / 8
            t = center + side * (width / 2 + 0.14 + 0.72 * f * f)
            out = edge + 2.62 * f
            h = 1.23 - 0.77 * f * f
            face = [
                point(t + v, out, k)
                for v, k in [(-0.17, -0.16), (0.17, -0.16), (0.17, h), (-0.17, h)]
            ]
            if previous is None:
                mesh.face(face[::-1], C['libraryCourtStone'])
            else:
                for i in range(4):
                    k = (i + 1) % 4
                    mesh.face(
                        [previous[i], previous[k], face[k], face[i]],
                        C['libraryTrim'] if i == 2 else C['libraryCourtStone'],
                    )
            previous = face
        mesh.face(previous, C['libraryCourtStone'])


def west_court_paving(mesh, point, paving):
    # Clipped from the released terrain in gallery coordinates, raised 18 mm.
    vertices = [
        point(-3.480000, 0.040000, -0.129001),
        point(-3.480000, 5.040208, -0.196381),
        point(-3.480000, 6.100000, -0.193451),
        point(0.000000, 0.040000, -0.119344),
        point(0.000000, 2.220000, -0.148721),
        point(0.820516, 2.220000, -0.146444),
        point(9.000000, 6.100000, -0.025907),
        point(12.715362, 5.449812, 0.022175),
        point(13.000000, 5.400000, 0.022175),
        point(13.380483, 2.220000, 0.022175),
        point(18.200000, 2.220000, 0.022175),
        point(18.200000, 5.400000, 0.022175),
    ]
    for i, j, k in [
        (1, 4, 0),
        (1, 5, 4),
        (2, 5, 1),
        (2, 6, 5),
        (3, 0, 4),
        (6, 7, 9),
        (6, 9, 5),
        (7, 8, 9),
        (11, 9, 8),
        (11, 10, 9),
    ]:
        mesh.face([vertices[i], vertices[j], vertices[k]], paving)
