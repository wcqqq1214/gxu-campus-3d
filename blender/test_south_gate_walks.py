"""Keep both paved spaces open between the main gate and the crosswalk."""

import json
import unittest
from itertools import product
from pathlib import Path

import numpy as np
from mathutils import Matrix, Quaternion, Vector

from campus_draco import decode
from college_chunk_budget import DRACO, view_bytes
from preserve_glb_geometry import unpack
from south_gate_access import ORIGIN
from south_gate_axis import (
    WALK_STATIONS,
    WALKS,
    interpolate_walk,
    road_edges,
    tree,
    z_at,
)
from south_gate_paving import STONE

PUBLIC = Path(__file__).resolve().parents[1] / 'public'


def patches(doc, data, node):
    if 'matrix' in node:
        matrix = np.asarray(node['matrix']).reshape(4, 4).T
    else:
        rotation = node.get('rotation', [0, 0, 0, 1])
        matrix = np.array(
            Matrix.LocRotScale(
                Vector(node.get('translation', [0, 0, 0])),
                Quaternion([rotation[3], *rotation[:3]]),
                Vector(node.get('scale', [1, 1, 1])),
            )
        )

    def transform(points):
        return points @ matrix[:3, :3].T + matrix[:3, 3]

    for p in doc['meshes'][node['mesh']]['primitives']:
        bounds = doc['accessors'][p['attributes']['POSITION']]
        corners = transform(
            np.array(list(product(*zip(bounds['min'], bounds['max'], strict=True))))
        )
        x, _, z = corners.min(axis=0)
        u, _, w = corners.max(axis=0)
        if (
            u < ORIGIN[0] - 21
            or x > ORIGIN[0] + 21
            or -z < ORIGIN[1] + 5
            or -w > ORIGIN[1] + 68
        ):
            continue
        key = p['extensions'][DRACO]['attributes']['POSITION']
        vertices, triangles = decode(view_bytes(doc, data, p), {'POSITION': key})
        xyz = transform(vertices['POSITION'])[:, [0, 2, 1]]
        xyz[:, 1] *= -1
        xyz[:, :2] -= ORIGIN
        yield doc['materials'][p['material']]['name'], xyz[triangles]


def stations():
    # Sample the stone on both sides. Leave 10 cm at the edge to allow
    # for the quantization of independently encoded paving and asphalt.
    for index, side in enumerate(('west', 'east')):
        for y, left, right in interpolate_walk(WALK_STATIONS[side]):
            if 6 <= y <= 66:
                a, b = sorted((road_edges(y)[index], (left, right)[index]))
                for x in np.linspace(a + 0.1, b - 0.1, 33):
                    yield x, y


class SouthGateWalks(unittest.TestCase):
    def test_stone_and_no_planted_strips(self):
        paths, plants = [], []
        for asset in ('base', 'campus-fitments'):
            doc, data = unpack((PUBLIC / 'models' / f'{asset}.glb').read_bytes())
            for node in doc['nodes']:
                if node.get('name') == WALKS:
                    paths.extend(
                        tris for mat, tris in patches(doc, data, node) if mat == STONE
                    )
                elif (
                    node.get('extras', {}).get('layer') == 'vegetation'
                    and 'mesh' in node
                ):
                    plants.extend(tris for _, tris in patches(doc, data, node))
        stone = tree(np.concatenate(paths))
        foliage = tree(np.concatenate(plants)) if plants else None
        points = list(stations())
        self.assertGreater(len(points), 7800)
        for x, y in points:
            h = z_at(stone, x, y)
            self.assertIsNotNone(h, f'Gap in inner South Gate paving at {(x, y)}')
            if foliage:
                top = z_at(foliage, x, y)
                if top is not None:
                    self.assertLessEqual(
                        top, h + 0.015, f'Planting over South Gate paving at {(x, y)}'
                    )

    def test_no_new_tree_or_bed_on_the_paving(self):
        def read(name):
            return json.loads((PUBLIC / 'data' / f'{name}.json').read_bytes())

        plan = read('streetscape')
        sides = [np.array(interpolate_walk(r)) for r in WALK_STATIONS.values()]
        for key in (
            'vegetation',
            'trees',
            'frontage',
            'beds',
            'shrubs',
            'wells',
            'pits',
            'island',
        ):
            for east, north, *_ in read(key) if key == 'vegetation' else plan[key]:
                x, y = east - ORIGIN[0], north - ORIGIN[1]
                if 6 <= y <= 66:
                    lo = np.interp(y, sides[0][:, 0], sides[0][:, 1])
                    hi = np.interp(y, sides[1][:, 0], sides[1][:, 2])
                    self.assertFalse(
                        lo < x < hi, f'{key} blocks South Gate at {(east, north)}'
                    )
