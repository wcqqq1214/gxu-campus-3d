"""Small fittings shared by recessed entrances. The outer face lies on d=0."""

import math


class Span:
    """Walk from left to right as seen from the pavement. Depth is outwards."""

    def __init__(self, mesh, a, b):
        self.mesh = mesh
        self.width = math.dist(a, b)
        self.x = (a[0] + b[0]) / 2
        self.y = (a[1] + b[1]) / 2
        self.angle = math.atan2(b[1] - a[1], b[0] - a[0])
        self.c = math.cos(self.angle)
        self.s = math.sin(self.angle)

    def xyz(self, x, d, z):
        return self.x + x * self.c + d * self.s, self.y + x * self.s - d * self.c, z

    def box(self, x, d, z, width, depth, height, finish):
        self.mesh.box(*self.xyz(x, d, z), width, depth, height, finish, self.angle)

    def pull(self, x, d, z, *, length=0.54, finish='b5b8af'):
        for h in (-length * 0.36, length * 0.36):
            self.box(x, d + 0.042, z + h, 0.032, 0.089, 0.036, finish)
        self.mesh.line(
            self.xyz(x, d + 0.088, z - length / 2),
            self.xyz(x, d + 0.088, z + length / 2),
            0.019,
            finish,
            8,
        )

    def bottom_rail(self, x, d, z, w, *, divisions, high):
        """A thin tubular grille with separate top and bottom rails."""
        for dy in (0, high):
            self.box(x, d, z + dy, w, 0.038, 0.034, '858988')
        for i in range(divisions + 1):
            self.box(
                x + w * (i / divisions - 0.5),
                d,
                z + high * 0.5,
                0.019 if 0 < i < divisions else 0.036,
                0.024,
                high,
                'a7aaa7',
            )

    def hinged(self, glass, x, d, top, w, h, opening):
        """Top hinge, two stay arms and an outward-opening, double-sided sash."""
        rim = 'b5b7ae'
        end = top - math.sqrt(h * h - opening * opening)
        for delta in (-w * 0.5, w * 0.5):
            a, b = self.xyz(x + delta, d, top), self.xyz(x + delta, d + opening, end)
            self.mesh.line(a, b, 0.023, rim, 5)
            self.mesh.line(
                self.xyz(x + delta, d, top - h * 0.79),
                self.xyz(x + delta, d + opening * 0.59, top + (end - top) * 0.59),
                0.012,
                '7b8081',
                5,
            )
        self.box(x, d, top, w + 0.044, 0.047, 0.045, rim)
        self.box(x, d + opening, end, w + 0.048, 0.052, 0.041, rim)
        p = [
            self.xyz(x + dx, d + dist, z)
            for dx, dist, z in (
                (-w / 2, opening, end),
                (w / 2, opening, end),
                (w / 2, 0, top),
                (-w / 2, 0, top),
            )
        ]
        glass.face(p, '546a72')
        glass.face(
            [(x - self.s * 0.009, y + self.c * 0.009, z) for x, y, z in p[::-1]],
            '475d62',
        )
