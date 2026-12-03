"""Photographed paving beside the library, fitted to the released terrain."""

import json
from functools import cache
from pathlib import Path

from geometry import Mesh


@cache
def _areas():
    path = Path(__file__).resolve().parents[1] / 'data/library-site-paving.json'
    return json.loads(path.read_text(encoding='utf-8'))['areas']


def site_paving(z, colors):
    mesh = Mesh()
    material = colors['libraryCourtPaving']
    for area in _areas():
        vertices = [(x, y, z + h) for x, y, h in area['vertices']]
        for face in area['triangles']:
            mesh.face([vertices[i] for i in face], material)
        for i, j, low_i, low_j in area['edgeSkirts']:
            a, b = vertices[i], vertices[j]
            mesh.face(
                [b, a, (a[0], a[1], z + low_i), (b[0], b[1], z + low_j)], material
            )
    return mesh
