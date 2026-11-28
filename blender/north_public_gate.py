"""Stone entrance piers at the north edge of the West Campus tennis courts."""

import math

from geometry import Mesh

# Signed distances from the access-road centre to the two breaks in the
# Nongyuan Road fence (infra-road-04). The western break already has a post.
WEST_JOIN = -12.933
EAST_JOIN = 8.175
# Ground drops 0.422 m between those two frontage stations.
GRADE = -0.422 / (EAST_JOIN - WEST_JOIN)


def build(l, b, z, C, detail):
    x, y = l['center']
    mesh = Mesh()
    stone, cap = C['stone'], C['stoneCool']
    for side in (-1, 1):
        pier = Mesh()
        u = side * 5.85
        cx = x + u
        foot = z + u * GRADE
        pier.box(cx, y, foot + 1.54, 0.99, 1.01, 3.48, cap)
        pier.box(cx, y, foot + 3.40, 1.34, 1.30, 0.24, cap)
        for course in range(3):
            pier.box(
                cx, y, foot - 0.20 + (course + 0.5) * 0.36, 1.005, 1.035, 0.355, stone
            )
        for offset in (-0.73, 0.73):
            sx = cx + offset
            if detail:
                for course in range(8):
                    pier.box(
                        sx,
                        y,
                        foot - 0.20 + (course + 0.5) * 0.376,
                        0.49,
                        1.09,
                        0.37,
                        stone,
                    )
            else:
                pier.box(sx, y, foot + 1.30, 0.49, 1.09, 3.00, stone)
        mesh.add_part('西石柱' if side < 0 else '东石柱', pier)

        wall = Mesh()
        start = u + side * 0.975
        end = WEST_JOIN + 0.24 if side < 0 else EAST_JOIN
        span = abs(end - start)
        mid = x + (start + end) / 2
        wall.box(mid, y, z + 0.29, span, 0.53, 0.98, stone)
        for height in (1.0, 2.07):
            wall.box(mid, y, z + height, span, 0.06, 0.06, C['dark'])
        # Only the continuous plinth and rails follow the street grade.
        wall.v = [(a, b, h + (a - x) * GRADE) for a, b, h in wall.v]
        # Close each wing even when the road's overview mesh hides its ironwork.
        # Leave room for the existing street post and its cap at the west joint.
        posts = ((start + end) / 2, WEST_JOIN + 0.58) if side < 0 else (end,)
        for post in posts:
            wall.box(x + post, y, z + post * GRADE + 1.59, 0.44, 0.53, 1.75, stone)
            wall.box(x + post, y, z + post * GRADE + 2.53, 0.52, 0.6, 0.16, cap)
        bars = max(1, round(span / 0.18))
        for i in range(bars):
            bar = start + (end - start) * (i + 0.5) / bars
            if all(abs(bar - post) > 0.24 for post in posts):
                wall.box(
                    x + bar, y, z + bar * GRADE + 1.52, 0.035, 0.035, 1.51, C['dark']
                )
        mesh.add_part('西侧短墙' if side < 0 else '东侧短墙', wall)

    mesh.rotate_z(x, y, -math.radians(l['frontBearing']))
    return mesh
