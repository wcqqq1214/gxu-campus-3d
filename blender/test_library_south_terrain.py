"""The library-side terrace and bank must hold the pavement, wall and paths."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry import Mesh  # noqa: E402
from library_south_road import (  # noqa: E402
    LIFT,
    frame,
    local_tree,
    stations,
    surface_height,
)
from library_south_steps import (  # noqa: E402
    NOSING,
    RISERS,
    RUN,
    STAIR,
    TREAD,
    _outline,
)
from library_south_terrain import (  # noqa: E402
    SKIRT,
    TERRACE,
    apply,
    edge_table,
    locate,
    notch_field,
    notch_footprint,
)

COLORS = {
    'asphalt': 0,
    'pavingRed': 1,
    'path': 2,
    'curb': 3,
    'roadYellow': 4,
    'grass': 5,
    'bridgeConcrete': 6,
    'wallStone': 7,
    'fenceIron': 8,
}
ROAD = 2.7
WALK = 2.85
CARRIAGEWAY = 5.0
OUTER = 8.5
WALL_PART = '图书馆南路 · 图书馆侧挡墙与台地'
FLIGHT_PART = '图书馆南路 · 图书馆侧台阶'
LAWN = TERRACE - 0.06


def strip(mesh, x0, x1, low, high, z, finish):
    rows = []
    for x in stations(x0, x1):
        (cx, cy), (tx, ty) = frame(x)
        rows.append([(cx - ty * d, cy + tx * d, z) for d in (low, high)])
    for a, b in zip(rows, rows[1:]):
        mesh.face([a[0], b[0], b[1], a[1]], finish)


def at(x, d):
    (cx, cy), (tx, ty) = frame(x)
    return cx - ty * d, cy + tx * d


def normal(face):
    a, b, c = face[0], face[1], face[2]
    vector = (
        (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]),
        (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]),
        (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]),
    )
    length = sum(v * v for v in vector) ** 0.5
    return tuple(v / length for v in vector) if length else vector


def area(face):
    a, b, c = face[0], face[1], face[2]
    vector = (
        (b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1]),
        (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2]),
        (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]),
    )
    return 0.5 * sum(v * v for v in vector) ** 0.5


def plane_basis(face):
    """Orthonormal 2D basis of the plane a face lies in."""
    a, b, c = face[0], face[1], face[2]
    u = tuple(b[i] - a[i] for i in range(3))
    v = tuple(c[i] - a[i] for i in range(3))
    length = math.sqrt(sum(x * x for x in u))
    u = tuple(x / length for x in u)
    dot = sum(x * y for x, y in zip(u, v))
    v = tuple(y - dot * x for x, y in zip(u, v))
    length = math.sqrt(sum(x * x for x in v))
    return a, u, tuple(x / length for x in v)


def to_plane(points, basis):
    origin, u, v = basis
    return [
        (
            sum((p[i] - origin[i]) * u[i] for i in range(3)),
            sum((p[i] - origin[i]) * v[i] for i in range(3)),
        )
        for p in points
    ]


def clipped_area(subject, clip):
    """Area of a 2D triangle clipped by another triangle."""
    out = list(subject)
    for i in range(3):
        a, b = clip[i], clip[(i + 1) % 3]
        edge = (b[0] - a[0], b[1] - a[1])
        current, out = out, []
        for j in range(len(current)):
            p, q = current[j], current[(j + 1) % len(current)]
            sp = edge[0] * (p[1] - a[1]) - edge[1] * (p[0] - a[0])
            sq = edge[0] * (q[1] - a[1]) - edge[1] * (q[0] - a[0])
            if sp >= 0:
                out.append(p)
            if sp * sq < 0:
                t = sp / (sp - sq)
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        if len(out) < 3:
            return 0.0
    return (
        abs(
            sum(
                out[i][0] * out[(i + 1) % len(out)][1]
                - out[(i + 1) % len(out)][0] * out[i][1]
                for i in range(len(out))
            )
        )
        / 2
    )


class LibrarySouthTerrainTests(unittest.TestCase):
    def setUp(self):
        approach, road, terrain = Mesh(), Mesh(), Mesh()
        for side in (-1, 1):
            low, high = sorted((side * CARRIAGEWAY, side * OUTER))
            strip(approach, 150.0, 293.0, low, high, WALK, COLORS['pavingRed'])
        strip(road, 150.0, 293.0, -CARRIAGEWAY, CARRIAGEWAY, ROAD, COLORS['asphalt'])
        # A sunken footpath inside the future terrace.
        strip(approach, 180.0, 230.0, OUTER + 3.0, OUTER + 4.5, 1.0, COLORS['path'])
        # A footpath that crosses the cut the flight makes in the terrace.
        strip(approach, 168.5, 169.5, OUTER + 0.5, OUTER + 6.0, 1.0, COLORS['path'])
        # This consumer path crosses the near edge of the terrace. Give it an
        # explicit projection so clipping must interpolate UVs as well as Z.
        crossing_start = len(road.f)
        strip(road, 195.0, 196.0, OUTER + 0.5, OUTER + 3.5, 1.0, COLORS['path'])
        for i in range(crossing_start, len(road.f)):
            road.face_uvs[i] = [(road.v[j][0] / 4, road.v[j][1] / 4) for j in road.f[i]]
        nonpath = []
        for mesh in (approach, road):
            nonpath.append(
                [
                    (
                        tuple(mesh.v[j] for j in face),
                        mesh.m[i],
                        mesh.face_uvs.get(i),
                    )
                    for i, face in enumerate(mesh.f)
                    if mesh.m[i] != COLORS['path']
                ]
            )
        for x in range(140, 300, 20):
            for y in range(-640, -500, 20):
                terrain.face(
                    [
                        (x, y, 0.5),
                        (x + 20, y, 0.5),
                        (x + 20, y + 20, 0.5),
                        (x, y + 20, 0.5),
                    ],
                    COLORS['grass'],
                )
        base = {
            'infra-approach-bocui-bridge': approach,
            'roads': road,
            'terrain': terrain,
        }
        self.footprint = notch_footprint(edge_table(approach, road, COLORS)[1])
        apply(base, COLORS)
        self.approach, self.road = approach, road
        self.nonpath = nonpath
        self.terrain = [local_tree(base['terrain'])]
        self.crossing_path = [local_tree(road, {COLORS['path']})]
        self.path = [
            approach.v[i]
            for face, finish in zip(approach.f, approach.m)
            if finish == COLORS['path']
            for i in face
        ]
        self.wall = self.part(WALL_PART, COLORS['bridgeConcrete'])
        self.ribbon = self.part(WALL_PART, COLORS['grass'])
        self.flight = self.part(FLIGHT_PART)
        self.cheeks = self._cheeks()
        self.kerbs = self.part(FLIGHT_PART, COLORS['curb'])

    def part(self, name, finish=None):
        for label, start, end in self.approach.parts:
            if label != name:
                continue
            return [
                [self.approach.v[j] for j in face]
                for i, face in enumerate(self.approach.f)
                if start <= min(face)
                and max(face) < end
                and (finish is None or self.approach.m[i] == finish)
            ]
        return []

    def _cheeks(self):
        """Concrete faces that stand in the plane of the two end rows."""
        cheeks = []
        for face in self.part(FLIGHT_PART, COLORS['bridgeConcrete']):
            centre = tuple(sum(p[i] for p in face) / len(face) for i in range(3))
            station = locate(centre[0], centre[1])[0]
            if abs(station - STAIR[0]) < 0.6 or abs(station - STAIR[1]) < 0.6:
                cheeks.append(face)
        return cheeks

    def test_cheek_triangles_never_overlap(self):
        # A tessellation that leaves a hole also overlaps somewhere, so the
        # cheeks must tile their plane without double cover.
        for side in STAIR:
            faces = [
                face
                for face in self.cheeks
                if abs(
                    locate(
                        sum(p[0] for p in face) / len(face),
                        sum(p[1] for p in face) / len(face),
                    )[0]
                    - side
                )
                < 0.6
            ]
            self.assertGreater(len(faces), 1)
            basis = plane_basis(faces[0])
            flat = [to_plane(face, basis) for face in faces]
            for i, a in enumerate(flat):
                for b in flat[i + 1 :]:
                    self.assertLess(
                        clipped_area(a, b),
                        1e-6,
                        f'cheek triangles overlap near E{side}',
                    )

    def test_terrain_stays_below_the_pavement(self):
        for x in (160.0, 200.0, 240.0, 280.0):
            for side in (-1, 1):
                for step in range(0, 36):
                    z = surface_height(self.terrain, *at(x, side * step * 0.25))
                    self.assertLessEqual(z, WALK - 0.2 + 1e-6)

    def test_terrace_is_level_between_the_wall_and_the_forecourt(self):
        for x, level in (
            (180.0, TERRACE),
            (200.0, TERRACE),
            (230.0, TERRACE),
            (250.0, 2.90),
        ):
            for d in (OUTER + 3.5, OUTER + 6.0):
                z = surface_height(self.terrain, *at(x, d))
                self.assertAlmostEqual(z, level - 0.06, delta=1e-6)

    def test_bank_rises_south_of_the_road(self):
        for x, height in ((170.0, 3.72), (200.0, 3.20), (240.0, 2.74)):
            z = surface_height(self.terrain, *at(x, -(OUTER + 6.0)))
            # Cells that straddle a bend interpolate across the crease.
            self.assertAlmostEqual(z, height, delta=0.03)
        for x in (160.0, 200.0, 240.0, 280.0):
            # The bank leaves the kerb 0.3 m below it and never steps.
            low = surface_height(self.terrain, *at(x, -(OUTER + 0.05)))
            high = surface_height(self.terrain, *at(x, -(OUTER + 1.05)))
            self.assertLessEqual(low, WALK - 0.2)
            self.assertLess(high - low, 0.35)

    def test_wall_stands_at_the_sidewalk_edge(self):
        self.assertGreater(len(self.wall), 0)
        self.assertTrue(any(abs(f[2][2] - TERRACE) < 1e-5 for f in self.wall))
        for a, b, c, d in self.wall:
            self.assertAlmostEqual(a[2], WALK - 0.02, delta=1e-5)
            # The wall tapers in from the bridge and steps down to the east.
            self.assertGreaterEqual(c[2], WALK + 0.05)
            self.assertLessEqual(c[2], TERRACE + 1e-5)
            self.assertEqual(a[:2], d[:2])
            self.assertEqual(b[:2], c[:2])
            # The face looks at the road: its normal points at the centreline.
            (cx, cy), _ = frame(a[0])
            normal_xy = (b[1] - a[1], a[0] - b[0])
            self.assertGreater(
                normal_xy[0] * (cx - a[0]) + normal_xy[1] * (cy - a[1]), 0.0
            )

    def test_wall_stops_at_the_flight(self):
        for face in self.wall + self.ribbon:
            spans = [locate(p[0], p[1])[0] for p in face]
            self.assertFalse(
                all(STAIR[0] - 1e-6 <= s <= STAIR[1] + 1e-6 for s in spans),
                f'wall face crosses the flight at {spans}',
            )

    def test_flight_rises_from_the_sidewalk_to_the_lawn(self):
        stone = self.part(FLIGHT_PART, COLORS['wallStone'])
        treads = [f for f in stone if normal(f)[2] > 0.99]
        # The flight is built between the wall rows, one band of treads each.
        self.assertEqual(len(treads) % (RISERS - 1), 0)
        heights = sorted({round(f[0][2], 4) for f in treads})
        self.assertEqual(len(heights), RISERS - 1)
        rise = (LAWN - (WALK - 0.02)) / RISERS
        self.assertAlmostEqual(heights[0], WALK - 0.02 + rise, delta=1e-3)
        self.assertAlmostEqual(heights[-1], LAWN - rise, delta=1e-3)
        # The flight starts at the wall line and ends where the cut ends.
        offsets = [locate(p[0], p[1])[1] for p in treads[0] + treads[-1]]
        low = min(offsets)
        # The first tread overhangs the wall line by the nosing.
        self.assertAlmostEqual(low, OUTER - NOSING, delta=0.3)
        self.assertAlmostEqual(max(offsets), low + RUN + NOSING, delta=0.3)
        self.assertAlmostEqual(RUN, (RISERS - 1) * TREAD, delta=1e-9)

    def test_lawn_meets_the_flight_at_its_own_edges(self):
        # The cut must follow the flight's footprint along its whole top
        # riser: the lawn may not spill over the top tread, and the cut may
        # not reach past the riser and pull the lawn down beside it.
        stone = self.part(FLIGHT_PART, COLORS['wallStone'])
        treads = [f for f in stone if normal(f)[2] > 0.99]
        top = max(f[0][2] for f in treads)
        bands = [f for f in treads if abs(f[0][2] - top) < 1e-6]
        self.assertGreater(len(bands), 0)
        for face in bands:
            # The two corners of the top tread that lie on the last riser.
            ranked = sorted(face, key=lambda p: locate(p[0], p[1])[1])
            a, b = ranked[-2], ranked[-1]
            for along in (0.2, 0.4, 0.6, 0.8):
                mid = (a[0] + (b[0] - a[0]) * along, a[1] + (b[1] - a[1]) * along)
                (cx, cy), (tx, ty) = frame(locate(mid[0], mid[1])[0])
                for reach in (0.05, 0.15, 0.30, 0.45):
                    inside = surface_height(
                        self.terrain, mid[0] + ty * reach, mid[1] - tx * reach
                    )
                    self.assertLessEqual(
                        inside, LAWN - 0.2, f'lawn over the tread at {mid}'
                    )
                    outside = surface_height(
                        self.terrain, mid[0] - ty * reach, mid[1] + tx * reach
                    )
                    self.assertGreaterEqual(
                        outside, LAWN - 0.02, f'cut past the riser at {mid}'
                    )

    def test_cheek_walls_close_the_cut(self):
        # Each cheek fills the wedge between the wall top and the stepped
        # profile of the flight; anything less leaves a gap beside the treads.
        outer = min(locate(p[0], p[1])[1] for face in self.wall for p in face)
        row = {'outer': outer, 'edge': WALK, 'lawn': LAWN, 'top': TERRACE}
        ring = _outline(row)
        ring += [(outer + RUN, TERRACE), (outer, TERRACE)]
        wedge = (
            abs(
                sum(
                    a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])
                )
            )
            / 2
        )
        self.assertGreater(len(self.cheeks), 0)
        self.assertAlmostEqual(
            sum(area(face) for face in self.cheeks), 2 * wedge, delta=1e-3
        )

    def test_flight_carries_kerbs_and_copings(self):
        # The kerbs run beside the treads and the copings cap the cheeks.
        self.assertGreater(len(self.kerbs), 0)
        stone = self.part(FLIGHT_PART, COLORS['wallStone'])
        wall_offset = min(locate(p[0], p[1])[1] for face in self.wall for p in face)
        stone_offset = min(locate(p[0], p[1])[1] for face in stone for p in face)
        self.assertAlmostEqual(wall_offset - stone_offset, NOSING, delta=0.05)
        # The kerbs never rise above the wall top they stand under.
        for face in self.kerbs:
            for point in face:
                self.assertLessEqual(point[2], TERRACE + 0.2)

    def test_terrain_stays_below_the_flight(self):
        # Nothing in the cut may poke through the treads or the nosings.
        stone = self.part(FLIGHT_PART, COLORS['wallStone'])
        self.assertGreater(len(stone), 0)
        lowest = None
        for face in stone:
            centre = tuple(sum(p[i] for p in face) / len(face) for i in range(3))
            # Sample towards the road side only: the far edge of the top tread
            # is the lawn's own boundary, where the lawn stands one riser up.
            near = sorted(face, key=lambda p: locate(p[0], p[1])[1])[:2]
            samples = [centre] + [
                tuple(centre[i] + (p[i] - centre[i]) / 2 for i in range(3))
                for p in near
            ]
            for point in samples:
                ground = surface_height(self.terrain, point[0], point[1])
                if ground is None:
                    continue
                self.assertLessEqual(ground, point[2] - 0.05, f'ground over {point}')
                lowest = ground if lowest is None else min(lowest, ground)
        # The cut really is dug out, not merely level with the lawn.
        self.assertLess(lowest, LAWN - 0.5)

    def test_path_inside_the_flight_is_removed(self):
        for mesh in (self.approach, self.road):
            for i, face in enumerate(mesh.f):
                if mesh.m[i] != COLORS['path']:
                    continue
                points = [mesh.v[j] for j in face]
                self.assertFalse(
                    all(notch_field(p, self.footprint) < -1e-6 for p in points),
                    f'path face inside the flight at {points[0]}',
                )

    def test_ribbon_rests_on_the_lawn_behind_the_wall(self):
        self.assertGreater(len(self.ribbon), 0)
        for a, b, c, d in self.ribbon:
            # a, b lie on the wall top; d, c are the ribbon's far edge.
            for top, far in ((a, d), (b, c)):
                near = [top[i] + (far[i] - top[i]) * 0.1 / SKIRT for i in range(2)]
                # The lawn never rises above the coping behind the wall...
                self.assertLessEqual(surface_height(self.terrain, *near), top[2])
                # ...and the ribbon never hangs over it.
                self.assertGreaterEqual(
                    surface_height(self.terrain, far[0], far[1]), far[2] - 0.03
                )

    def test_sunken_path_is_lifted_onto_the_terrace(self):
        self.assertGreater(len(self.path), 0)
        for point in self.path:
            self.assertAlmostEqual(point[2], LAWN + LIFT, delta=1e-6)

    def test_path_crossing_the_terrace_edge_is_not_buried(self):
        x, y = at(195.5, OUTER + 2.5)
        path = surface_height(self.crossing_path, x, y)
        soil = surface_height(self.terrain, x, y)
        self.assertIsNotNone(path)
        self.assertIsNotNone(soil)
        self.assertAlmostEqual(path, LAWN + LIFT, delta=1e-6)
        self.assertGreaterEqual(path, soil + LIFT - 1e-6)

        # Cutting the raised side must not lift the near-side remnant.
        x, y = at(195.5, OUTER + 0.75)
        self.assertAlmostEqual(
            surface_height(self.crossing_path, x, y), 1.0, delta=1e-6
        )

    def test_path_refit_preserves_uvs_and_non_path_faces(self):
        for i, face in enumerate(self.road.f):
            if self.road.m[i] != COLORS['path']:
                continue
            for j, uv in zip(face, self.road.face_uvs[i]):
                point = self.road.v[j]
                self.assertEqual(uv, (point[0] / 4, point[1] / 4))

        for mesh, expected in zip((self.approach, self.road), self.nonpath):
            actual = [
                (
                    tuple(mesh.v[j] for j in face),
                    mesh.m[i],
                    mesh.face_uvs.get(i),
                )
                for i, face in enumerate(mesh.f)
                if mesh.m[i] != COLORS['path']
            ]
            self.assertEqual(actual[: len(expected)], expected)


if __name__ == '__main__':
    unittest.main()
