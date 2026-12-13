"""Wall-mounted condensers seen on the two office wings in March 2019."""

from math import cos, sin, tau

from facade_bands import frame


def condenser(mesh, facade, z, station, housing, metal):
    length, _, _, angle, at = frame(facade)

    def point(u, out, h):
        return (*at((station + u) / length, out), z + h)

    mesh.box(*point(0, 0.34, 0), 0.81, 0.36, 0.55, housing, angle)
    for u in (-0.29, 0.29):
        mesh.box(*point(u, 0.27, -0.30), 0.05, 0.56, 0.05, metal, angle)
    # A single outward-facing fan grille keeps the repeated units light.
    mesh.face(
        [
            point(0.10 + 0.215 * cos(i * tau / 12), 0.532, 0.215 * sin(i * tau / 12))
            for i in reversed(range(12))
        ],
        metal,
    )
