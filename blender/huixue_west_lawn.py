"""Mown lawn between Chongwen Road and the rear wall of Huixue Hall.

The 2024-11-30 ortho shows a uniform gray-green band 16.4 m wide spanning
the hall's north-south extent, distinct in hue from the dry field west of the
road. OSM maps no green surface there, so the band rendered as bare terrain.
"""

from geometry import Mesh

NODE = 'site-huixue-west-lawn'
# Campus metres: Chongwen Road's east curb to the hall's rear wall, and the
# hall's own south and north faces.
X0, X1 = -298.4, -282.0
Y0, Y1 = -549.7, -471.7
# Fine enough to follow the 20 m terrain grid without the lawn poking through.
STEP = 4.0
LIFT = 0.26


def add_huixue_west_lawn(base, C, elevation):
    if NODE in base:
        return
    mesh = Mesh()
    nx = max(1, round((X1 - X0) / STEP))
    ny = max(1, round((Y1 - Y0) / STEP))
    for i in range(nx):
        for j in range(ny):
            xa, xb = X0 + (X1 - X0) * i / nx, X0 + (X1 - X0) * (i + 1) / nx
            ya, yb = Y0 + (Y1 - Y0) * j / ny, Y0 + (Y1 - Y0) * (j + 1) / ny
            mesh.face(
                [
                    (x, y, elevation(x, y) + LIFT)
                    for x, y in ((xa, ya), (xb, ya), (xb, yb), (xa, yb))
                ],
                C['green'],
            )
    base[NODE] = mesh
