"""Library paving decals must sit on the fitted paving surface."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry import Mesh, material  # noqa: E402
from library_site_paving import (  # noqa: E402
    FINISHES as DECAL_FINISHES,
)
from library_site_paving import (
    LIFT,
    _data,
    _feature_polygons,
    _Surface,
    site_paving,
)

DATUM = 3.57
FINISHES = (
    'libraryCourtPaving',
    'libraryPavingJoint',
    'libraryPavingKerb',
    'libraryPavingIron',
    'libraryDriveConcrete',
    'libraryPavingConcrete',
    'libraryForecourtPaving',
)


class LibrarySitePavingTests(unittest.TestCase):
    def build(self, detail, colors=None):
        colors = colors or {name: material(name, (0.5, 0.5, 0.5)) for name in FINISHES}
        return site_paving(DATUM, colors, detail), colors

    def test_every_feature_lands_on_its_paving_area(self):
        data = _data()
        surfaces = {
            area['id']: _Surface(area, [(x, y, h) for x, y, h in area['vertices']])
            for area in data['areas']
        }
        for feature in data['features']:
            probe = Mesh()
            for poly in _feature_polygons(feature):
                surfaces[feature['area']].lay(probe, poly, None)
            self.assertGreater(len(probe.f), 0, feature['id'])

    def test_every_decal_vertex_sits_one_lift_above_the_paving(self):
        mesh, _ = self.build(True)
        _, start, _ = mesh.parts[-1]
        cells = {}
        for face in mesh.f:
            if max(face) >= start:
                continue
            tri = [mesh.v[i] for i in face]
            area = (tri[1][0] - tri[0][0]) * (tri[2][1] - tri[0][1]) - (
                tri[2][0] - tri[0][0]
            ) * (tri[1][1] - tri[0][1])
            if abs(area) < 1e-9:
                continue
            xs = [p[0] for p in tri]
            ys = [p[1] for p in tri]
            for cx in range(math.floor(min(xs)), math.floor(max(xs)) + 1):
                for cy in range(math.floor(min(ys)), math.floor(max(ys)) + 1):
                    cells.setdefault((cx, cy), []).append((tri, area))
        self.assertGreater(len(mesh.v) - start, 1000)
        for x, y, z in mesh.v[start:]:
            hits = []
            for (a, b, c), area in cells.get((math.floor(x), math.floor(y)), ()):
                u = ((b[0] - x) * (c[1] - y) - (c[0] - x) * (b[1] - y)) / area
                v = ((c[0] - x) * (a[1] - y) - (a[0] - x) * (c[1] - y)) / area
                if u >= -1e-9 and v >= -1e-9 and 1 - u - v >= -1e-9:
                    hits.append(u * a[2] + v * b[2] + (1 - u - v) * c[2])
            self.assertTrue(hits, f'decal vertex {(x, y)} is off the paving')
            self.assertAlmostEqual(z, max(hits) + LIFT, delta=1e-3)

    def test_far_layer_drops_slab_joints_and_keeps_facilities(self):
        near, colors = self.build(True)
        far, _ = self.build(False, colors)

        def count(mesh, name):
            return sum(1 for mat in mesh.m if mat == colors[name])

        self.assertEqual(count(far, 'libraryPavingJoint'), 0)
        self.assertGreater(count(near, 'libraryPavingJoint'), 1000)
        for name in (
            'libraryPavingKerb',
            'libraryPavingIron',
            'libraryPavingConcrete',
            'libraryDriveConcrete',
            'libraryForecourtPaving',
        ):
            self.assertGreater(count(far, name), 0)

    def test_decals_never_share_a_finish_with_a_paving_base(self):
        data = _data()
        bases = {
            data.get('surface', {})
            .get(area['id'], {})
            .get('finish', 'libraryCourtPaving')
            for area in data['areas']
        }
        decals = {DECAL_FINISHES[f['finish']] for f in data['features']}
        self.assertEqual(bases & decals, set())
        # The forecourt lies over the released stone; it needs its own depth bias.
        self.assertNotEqual(
            data['surface']['south-forecourt']['finish'], 'libraryCourtPaving'
        )
