"""Refit existing apron breakline vertices to a shallow positive reveal."""

import numpy as np


def grade_vertices(points, banks):
    # X east, Y north, Z up. Each bank already has its own graded 1.5 m halo.
    result = np.asarray(points, dtype=float).copy()
    for bank in banks:
        ring = np.asarray(bank['ground'])
        xy = result[:, :2]
        mask = ((xy >= ring.min(axis=0) - 1.25) & (xy <= ring.max(axis=0) + 1.25)).all(
            axis=1
        )
        local = xy[mask]
        distance = np.full(len(local), np.inf)
        for a, b in zip(ring, ring[1:]):
            edge = b - a
            t = np.clip(((local - a) @ edge) / (edge @ edge), 0, 1)
            distance = np.minimum(
                distance, np.linalg.norm(local - a - t[:, None] * edge, axis=1)
            )
        # Retain source elevations at 1.2 m, including the lane shoulders.
        weight = np.clip((1.2 - distance) / 0.95, 0, 1)
        if bank['id'] == 'basketball-bank-897194442':
            # The southwest turf rises abruptly outside this corner. Its original
            # shoulder already stays below the usable slab. Keep that cross-section.
            corner = ring[np.argmin(ring[:, 0] + 1.5 * ring[:, 1])]
            radius = np.linalg.norm(local - corner, axis=1)
            u = np.clip((radius - 2.3) / 2.8, 0, 1)
            weight *= u * u * (3 - 2 * u)
        height = result[mask, 2]
        desired = bank['elevation'] - 0.065
        # Existing level paving at the north volleyball joint takes priority.
        result[mask, 2] = height + weight * np.maximum(0, desired - height)
    return result
