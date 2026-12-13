"""Window and door reveals for the computing tower and training workshops."""

import math


class BayWall:
    """Along a clockwise footprint edge. Depth is measured into the building."""

    def __init__(self, mesh, a, b, z, detail):
        self.mesh = mesh
        self.a = a
        self.length = math.dist(a, b)
        self.tx, self.ty = ((q - p) / self.length for p, q in zip(a, b))
        self.z = z
        self.detail = detail

    def point(self, u, h, depth=0):
        return (
            self.a[0] + self.tx * u + self.ty * depth,
            self.a[1] + self.ty * u - self.tx * depth,
            self.z + h,
        )

    def panel(self, left, right, low, high, finish, depth=0):
        self.mesh.face(
            [
                self.point(u, h, depth)
                for u, h in ((left, low), (left, high), (right, high), (right, low))
            ],
            finish,
        )

    def reveal(self, left, right, low, high, depth, finish):
        corners = ((left, low), (right, low), (right, high), (left, high))
        for p, q in zip(corners, corners[1:] + corners[:1]):
            self.mesh.face(
                [
                    self.point(*p),
                    self.point(*p, depth),
                    self.point(*q, depth),
                    self.point(*q),
                ],
                finish,
            )

    def glazing(self, left, right, low, high, depth, frame, glass, bays, transoms):
        """Partition the opening into flush lights and bars without hidden boxes."""
        if not self.detail:
            self.panel(left, right, low, high, glass, depth)
            return
        pitch = (right - left) / bays
        last = low
        for head in (*transoms, high):
            sill = last + 0.055
            self.panel(left, right, last, sill, frame, depth)
            start = left
            end = head - 0.055 if head == high else head
            for i in range(bays):
                stop = left + (i + 1) * pitch
                if i == bays - 1:
                    stop = right - 0.055
                self.panel(start, start + 0.055, sill, end, frame, depth)
                self.panel(start + 0.055, stop, sill, end, glass, depth)
                start = stop
            self.panel(start, right, sill, end, frame, depth)
            last = head
        self.panel(left, right, high - 0.055, high, frame, depth)
