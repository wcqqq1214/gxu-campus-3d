import json
import unittest
from pathlib import Path

from east_graduate_residence import build

ROOT = Path(__file__).resolve().parents[1]


class GraduateResidenceRoof(unittest.TestCase):
    def test_only_the_screen_caps_each_volume_at_both_lods(self):
        (building,) = json.loads(
            (ROOT / 'data/east-graduate-residence.json').read_text()
        )
        colors = {
            'metal': 0,
            'graduateFrameConcrete': 1,
            'graduateFrameInterior': 2,
            'graduateFrameScreen': 3,
        }
        pitch = building['height'] / building['levels']
        for volume in building['graduateFrame']['volumes']:
            frame = {**building['graduateFrame'], 'volumes': [volume]}
            roof_z = volume[-1] * pitch
            for detail in (False, True):
                with self.subTest(volume=volume, detail=detail):
                    mesh = build(
                        {**building, 'graduateFrame': frame}, 0, colors, detail
                    )
                    caps = [
                        mat
                        for face, mat in zip(mesh.f, mesh.m)
                        if all(abs(mesh.v[i][2] - roof_z) < 0.001 for i in face)
                    ]
                    self.assertEqual(caps, [colors['graduateFrameScreen']])
