"""Curtain wall returns, sunshades and forecourt at the two library entrances.

Keep the public-art axis and the area used for large gatherings clear.
Reference directions, openings and overhangs follow library-exterior-evidence.
Edge profiles, door mats and fixture layouts are visual estimates.
"""

from court_surfaces import existing_deck
from geometry import Mesh
from study_details import luminaire, strip


def screen(m, z):
    # The existing south mullions project 110 mm in front of a single
    # pane. Use this space for separate shadow boxes on the floor lines.
    for i in (2, 5, 8, 11, 14, 17, 20):
        floor = z + 10.4 + i * (36.55 / 23)
        for j in range(18):
            x = -11.9 + (j + 0.5) * 27.4 / 18
            m.box(
                x,
                -35.571,
                floor + 0.15,
                1.471,
                0.064,
                0.244,
                ('394c4e', '32464c', '354952')[j % 3],
            )
        strip(
            m, 1.8, 35.677, floor - 0.042, 27.411, 0.113, 0.042, -1, '435152', '809296'
        )
    for side in (-1, 1):
        x = 1.8 + 7.64 * side
        m.box(x - side * 0.309, -35.798, z + 28.481, 0.073, 0.108, 36.242, 'a2a497')
        # Thin drip edge and setback on the paired flat caps. The existing
        # underside and the six small windows below remain visible.
        mid = 1.8 + side * 13.55
        for height, width, depth, tone in [
            (27.178, 11.836, 7.258, '979587'),
            (27.603, 14.226, 9.652, 'c9c5b6'),
        ]:
            for direction in (-1, 1):
                m.box(
                    mid,
                    -37.01 + direction * depth * 0.5,
                    z + height,
                    width,
                    0.075,
                    0.068,
                    tone,
                )
                m.box(
                    mid + direction * width * 0.5,
                    -37.01,
                    z + height,
                    0.075,
                    depth,
                    0.068,
                    tone,
                )
        for j in range(3):
            u = mid + (j - 1) * 1.7
            # Recess the dark reveal behind the three pale bosses.
            m.box(u, -38.794, z + 23.65, 0.647, 0.076, 0.641, '957f70')
        for j in (-1, 0, 1):
            u = mid + 2.43 * j
            for h in (24.612, 25.862):
                m.box(u, -38.879, z + h, 1.878, 0.232, 0.073, '9f9990')
    # Shallow returns on the open book surround on the north side.
    for side in (-1, 1):
        for h in (15.65, 17.61, 19.57):
            m.box(-0.55 + side * 5.27, 27.488, z + h, 6.912, 0.092, 0.067, 'a7aaa0')
        for h in (14.02, 16.96):
            m.box(-0.55 + side * 8.994, 27.487, z + h, 0.592, 0.035, 0.024, 'aaa899')


def portico(m, lights, z, north):
    if north:
        cx, side, y, w, h = -0.55, 1, 39.025, 35.18, 9.615
        backing, width, cap = 38.63, 11, 12.60
    else:
        cx, side, y, w, h = 1.8, -1, -41.45, 33.98, 10.275
        backing, width, cap = -40.575, 13, 13.305
    # Front fascia with a recessed soffit channel. The downlights in the
    # original portico are inboard of the channel.
    m.box(cx, y + side * 0.018, z + h + 0.091, w, 0.088, 0.097, 'aca292')
    m.box(cx, y - side * 0.185, z + h - 0.009, w, 0.079, 0.055, '8e877c')
    for j in range(-12, 13):
        x = cx + j * (w / 25)
        m.box(x, y + side * 0.009, z + h + 0.463, 0.017, 0.027, 0.638, '979385')
    # The sign backing stays in its surveyed plane with the original
    # lettering and does not protrude through the open lip.
    m.box(
        cx,
        backing + side * 0.104,
        z + cap - 0.028,
        width - 0.06,
        0.219,
        0.078,
        '9b9183',
    )
    for j in (-1, 1):
        m.box(
            cx + j * (width * 0.5 - 0.017),
            backing + side * 0.084,
            z + cap - 0.767,
            0.052,
            0.198,
            1.46,
            'b7a997',
        )
    if north:
        # Close the side edges of the exposed skylight.
        for j in (-1, 1):
            m.box(cx + j * 9.522, 32.444, z + 10.345, 0.165, 8.442, 0.19, '7a8989')
            for u in (-7.65, -3.18, 3.18, 7.65):
                if u * j < 0:
                    continue
                luminaire(m, lights, cx + u, 27.735, z + 9.615, 1.612, 0.172)
    else:
        for side in (-1, 1):
            # Small adjustable fittings project up the two sloping stone
            # piers, clear of the central lettering.
            x = cx + side * 13.55
            m.box(x, -39.812, z + 11.394, 0.466, 0.372, 0.11, '726d65')
            for k in (-1, 1):
                m.box(x + k * 0.201, -39.82, z + 11.533, 0.048, 0.203, 0.274, '554f47')
            m.box(x, -39.82, z + 11.616, 0.368, 0.301, 0.163, '665e57')
            lights.box(x, -39.81, z + 11.704, 0.289, 0.229, 0.029, 'efe7d7')
            # The two entrance returns are in shadow at the back of the
            # canopy. Keep their ceiling lights behind the main row.
            for u in (2.29, 6.99):
                luminaire(m, lights, cx + side * u, -36.513, z + 10.275, 1.293, 0.194)


def north_walk(scene, frame):
    site = scene.objects['site-library-north']
    base = existing_deck(site, {'path'}, frame=frame)
    x0, x1 = -13.041, 11.941
    y0 = 41.486

    def curb(u):
        # Match the skew of the north road and leave the kerb uncovered.
        return 67.229 + 0.00514 * u

    return base.patch.cut(
        [(x0, y0), (x1, y0), (x1, curb(x1)), (x0, curb(x0))],
        lambda *_: 'b3afa3',
        0.018,
        convex=True,
    )


def closeups(scene, frame, z):
    wall, metal, lights = Mesh(), Mesh(), Mesh()
    screen(wall, z)
    for north in (True, False):
        portico(metal, lights, z, north)
    pad = north_walk(scene, frame)
    for key, name, part, layer in (
        ('library-court', '北广场石材铺装', pad, 'roads'),
        ('library-screen', '南幕墙层间带与北面书形窗框', wall, 'buildings'),
        ('library-portico', '南北门楣与天窗', metal, 'buildings'),
        ('library-portico-lights', '两翼投光与檐下灯', lights, 'buildings'),
    ):
        yield key, name, frame.place(part), layer, {}
