"""Surveyed sidewalk joins in campus ENU metres, with local navigation surfaces."""

import json
from math import dist
from pathlib import Path

from geometry import Mesh

PROFILES = Path(__file__).with_suffix('.json')


def walk_layer(name):
    if name.startswith('navigation-west-walk-'):
        return 'navigation'
    if name.startswith('site-west-walk-'):
        return 'roads'
    return None


def _overlap(seam, next_row):
    # The older, district-wide Draco node can round its edge by about a
    # centimetre. A short taper below the old top closes this seam.
    length = dist(seam[:2], next_row[:2])
    fraction = 0.045 / length
    row = [v + (v - w) * fraction for v, w in zip(seam, next_row)]
    row[2] -= 0.015
    row[5] -= 0.015
    return row


def _ribbon(rows, finish, side=None, caps=()):
    mesh = Mesh()
    a, b = rows[:2]
    flip = (b[0] - a[0]) * (a[4] - a[1]) < (b[1] - a[1]) * (a[3] - a[0])
    distance = 0.0

    def face(points, mat, uv=None):
        mesh.face(
            points[::-1] if flip else points, mat, uv[::-1] if flip and uv else uv
        )

    for a, b in zip(rows, rows[1:]):
        a0, a1 = a[:3], a[3:6]
        b0, b1 = b[:3], b[3:6]
        s = distance
        distance += dist(a0[:2], b0[:2])
        ta, tb = s / 0.8, distance / 0.8
        wa, wb = dist(a0[:2], a1[:2]) / 0.8, dist(b0[:2], b1[:2]) / 0.8
        face([a0, b0, b1], finish, [(ta, 0), (tb, 0), (tb, wb)])
        face([a0, b1, a1], finish, [(ta, 0), (tb, wb), (ta, wa)])
        if side is not None:
            face([b0, a0, (*a0[:2], a[6]), (*b0[:2], b[6])], side)
            face([a1, b1, (*b1[:2], b[7]), (*a1[:2], a[7])], side)
    # Only exposed ends of the original joins need faces. Keep the short
    # overlap, its two existing foot heights and the navigation strip intact.
    for end in caps:
        row = rows[end]
        a, b = row[:3], row[3:6]
        points = [a, b, (*b[:2], row[7]), (*a[:2], row[6])]
        face(points if end == 0 else points[::-1], side)
    return mesh


def add_west_walk_connections(base, colors):
    """Add local visible and navigation meshes after the preserved mainwalks."""
    for site, profile in json.loads(PROFILES.read_text()).items():
        paving = Mesh()
        for rows in profile['paving']:
            supported = [
                _overlap(rows[0], rows[1]),
                *rows,
                _overlap(rows[-1], rows[-2]),
            ]
            paving.extend(
                _ribbon(
                    supported,
                    colors['yucaiSidewalkAggregate'],
                    colors['curb'],
                    profile.get('caps', ()),
                )
            )
        base[f'site-west-walk-{site}'] = paving
        base[f'navigation-west-walk-{site}'] = _ribbon(
            profile['navigation'], colors['curb']
        )

    network = Path(__file__).with_name('west_walk_network.json')
    for district, data in json.loads(network.read_text()).items():
        paving, navigation = _district_meshes(data, colors)
        base[f'site-west-walk-{district}'] = paving
        base[f'navigation-west-walk-{district}'] = navigation


def _district_meshes(data, colors):
    """Share surveyed deck triangles between the visible and collision layers."""
    paving, navigation = Mesh(), Mesh()
    curb = colors['curb']
    # Integer ENU millimetres keep the same edge coordinates across tile cuts.
    paving.v = [(e / 1000, n / 1000, z / 1000) for e, n, z, _ in data['mm']]
    paving.f = [tuple(face) for face in data['top']]
    paving.m = [colors['yucaiSidewalkAggregate']] * len(paving.f)
    # Keep the visual junctions clear. Only the hidden surface follows
    # existing road and walk triangles through the crossing.
    offset = len(paving.v)
    navigation.v = paving.v + [
        (e / 1000, n / 1000, z / 1000) for e, n, z in data.get('joins', [])
    ]
    navigation.f = paving.f + [
        tuple(offset + i for i in face) for face in data.get('links', [])
    ]
    navigation.m = [curb] * len(navigation.f)
    for index, face in enumerate(paving.f):
        paving.face_uvs[index] = [
            (paving.v[i][0] / 0.8, paving.v[i][1] / 0.8) for i in face
        ]

    # Only exposed edges have skirts. Internal tile boundaries stay open.
    foot = {}
    for a, b in data['rim']:
        for i in (a, b):
            if i not in foot:
                foot[i] = len(paving.v)
                paving.v.append((*paving.v[i][:2], data['mm'][i][3] / 1000))
        paving.f.append((b, a, foot[a], foot[b]))
        paving.m.append(curb)
    return paving, navigation
