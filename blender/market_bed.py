"""Replace the isolated upper market links after campus grading, in ENU metres."""

import json
from pathlib import Path

import numpy as np

NAME = 'navigation-west-walk-grid-0-0'


def _ribbon(rows):
    # The first three columns follow the curb, brick crossfall and ramp.
    # The last one sits just inside the existing northern earth bed.
    vertices, faces = [], []
    for x, y, z in rows:
        west = min(1, max(0, (-580.49 - x) / 1.25))
        ramp = min(1, max(0, (x + 525.65) / 4.80))
        lip = min(1, max(0, (x + 522.85) / 0.95))
        landing = min(1, max(0, (x + 521.90) / 1.05))
        end = min(1, max(0, (x + 520.85) / 2.10))
        drops = (
            0.125 * lip + 0.80 * end,
            0.125 * landing + 0.105 * ramp * (1 - landing) + 0.66 * end,
            0.125 * ramp + 0.265 * west + 0.36 * end,
            0.28 + 0.125 * landing,
        )
        first = len(vertices)
        for d, drop in zip((0, 1.35, 2.65, 3.8), drops):
            vertices.append((x, y + d, z + 0.017 * d - 0.004 - drop))
        if first:
            for i in range(first, first + 3):
                faces.extend(((i - 4, i, i + 1), (i - 4, i + 1, i - 3)))
    return np.asarray(vertices, 'f'), np.asarray(faces, 'i')


def reconnect(xyz, faces, rows):
    """Replace the isolated upper links, keeping the shared grid and street intact."""
    x, y, z = xyz.T
    upper = (x > -537) & (x < -520.84) & (y > -227.6) & (y < -224.5) & (z > 5)
    remove = upper[faces].all(axis=1)
    keep = ~upper
    keep[faces[~remove]] = True
    points, links = _ribbon(rows)
    renumber = np.cumsum(keep) - 1
    return (
        np.vstack([xyz[keep], points]),
        np.vstack([renumber[faces[~remove]], links + keep.sum()]),
    )


def apply(base):
    """Run once after the district has received the final pavement grades."""
    mesh = base[NAME]
    rows = json.loads(Path(__file__).with_suffix('.json').read_text())
    vertices, triangles = reconnect(np.asarray(mesh.v), np.asarray(mesh.f), rows)
    mesh.v = list(map(tuple, vertices.tolist()))
    mesh.f = list(map(tuple, triangles.tolist()))
    mesh.m = [mesh.m[0]] * len(mesh.f)
