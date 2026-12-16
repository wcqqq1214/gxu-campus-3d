"""Concrete frontage of the great lawn, facing Huixue Hall.

The May 2026 Huicui lawn photograph shows pale concrete with a centre
joint instead of a yellow broken line here. Use complete 8 m road tiles
between the two junctions. Keep the lane vertices and junctions intact.
"""

NORTH = -464
SOUTH = -568
WIDTH = 7.44
SLOPE = -0.020518
CENTER = -139.48865  # at northing -512
FINISH = ('lawnConcrete', (0.361, 0.333, 0.296), 0.864)
LANE = ('roadYellow', 'asphalt')


def centre(n):
    return CENTER + SLOPE * (n + 512)


def section(x, n):
    return (n > SOUTH) & (n < NORTH) & (abs(x - centre(n)) < 3.81)


def apply(mesh, colors):
    from geometry import material

    active = {colors[k] for k in LANE}
    target = material(*FINISH)
    colors[FINISH[0]] = target
    for i, faces in enumerate(mesh.f):
        if mesh.m[i] not in active:
            continue
        x = sum(mesh.v[k][0] for k in faces) / len(faces)
        n = sum(mesh.v[k][1] for k in faces) / len(faces)
        if section(x, n):
            mesh.m[i] = target
