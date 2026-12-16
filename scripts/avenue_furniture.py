"""Tree grates and rain inlets on the documented Junwu/Chongwen sections.

Station windows are approximate, not a tree-by-tree survey. Use only the
measured clear portions of both released footways. Each plate is seated by
a two-axis plane fit on the actual triangulated road or footway beneath it.
"""

import json
import math
from pathlib import Path

import numpy as np


class Profiles:
    def __init__(self, path):
        meta = json.loads((path / 'avenues.json').read_text())
        self.x0, self.n0 = meta['x0'], meta['n0']
        self.scale = meta['scale']
        shape = (meta['height'], meta['width'])
        self.flags = np.memmap(
            path / 'avenues-flags', dtype=np.uint8, mode='r', shape=shape
        )
        self.z = np.memmap(path / 'avenues-z', dtype=np.float32, mode='r', shape=shape)

    def sections(self, center, n):
        y = round((n - self.n0) * self.scale)
        x = round((center - self.x0) * self.scale)
        section = self.flags[y, x - 124 : x + 125]
        deck = section == 2
        # The centre dashes are cut out of the asphalt triangulation.
        # Bridge only a painted slit between two intact half carriageways.
        paint = np.nonzero(section[99:150] == 4)[0] + 99
        if 0 < len(paint) <= 3:
            deck[paint] = True
        starts, ends = (
            np.where(np.diff(np.r_[False, deck, False].astype(int)) == 1)[0],
            np.where(np.diff(np.r_[False, deck, False].astype(int)) == -1)[0],
        )
        for lo, hi in zip(starts, ends, strict=True):
            if 71 <= hi - lo <= 80:
                left = x - 124 + lo
                return left, left + (hi - lo) - 1
        return None

    def fit(self, i, j, half_w, half_d, tag, angle):
        e = self.x0 + j / self.scale
        n = self.n0 + i / self.scale
        # Fit gradients from all samples rather than just two opposite corners.
        c, s = math.cos(angle), math.sin(angle)
        rx = math.ceil((half_w + 0.015) * self.scale)
        ry = math.ceil((half_d + 0.015) * self.scale)
        rect = np.s_[i - ry : i + ry + 1, j - rx : j + rx + 1]
        if not np.all(self.flags[rect] == tag):
            return
        z = self.z[rect]
        u, v = np.meshgrid(
            np.arange(-rx, rx + 1) / self.scale, np.arange(-ry, ry + 1) / self.scale
        )
        a, b = (
            float((z * u).sum() / (u * u).sum()),
            float((z * v).sum() / (v * v).sum()),
        )
        base = z - a * u - b * v
        if np.ptp(base) > 0.021 or math.hypot(a, b) > 0.115:
            return
        return [
            round(e, 2),
            round(n, 2),
            round(float(base.max()), 5),
            round(angle, 5),
            round(a * c + b * s, 5),
            round(a * s - b * c, 5),
        ]


def sidewalk_wells(g):
    """Reuse the cutouts in site-yucai-sidewalks, including the two original
    W1 grates. Secondary entrances and the partial E1 end cut remain clear.
    The stations and offsets follow the existing yucai_sidewalks.OPENINGS.
    """
    profiles = Profiles(g.path)
    data = Path(__file__).resolve().parents[1] / 'blender/yucai_sidewalk_profiles.json'
    rows = json.loads(data.read_text())
    stems = []
    for key, positions in {
        'W1': [(-985.13, 2.38, 8.2), (-977.16, 2.02, 8.5)],
        'W2': [(-1033.32, 1, 13.8), (-1022.37, 1, 15.2), (-1011.02, 1, 14.6)],
        'E1': [(-1008.45, 0.7, 15.0), (-1000.35, 0.7, 14.3)],
    }.items():
        profile = np.array(rows[key]).T
        for n, offset, h in positions:
            curb, edge = [np.interp(n, profile[0], col) for col in profile[1:3]]
            e = round(float(curb + math.copysign(offset, edge - curb)), 3)
            x = round((e - profiles.x0) * profiles.scale)
            y = round((n - profiles.n0) * profiles.scale)
            i, j = round((n - g.n) * g.scale), round((e - g.e) * g.scale)
            if profiles.flags[y, x] or not g.flags[i, j] & 1:
                raise ValueError(f'{key} tree opening no longer clear at {(e, n)}')
            stems.append([e, n, h, 0, round(float(g.z[i, j]), 5)])
    return stems


def avenue_details(g, trees, lamps):
    profiles = Profiles(g.path)
    scale = profiles.scale
    grates = []
    drains = []
    stems = np.asarray([p[:2] for p in trees], dtype=float)
    poles = np.asarray([p[:2] for p in lamps], dtype=float)
    for center, junctions in [
        (-457, [-1064, -1046, -995, -970, -932]),
        (-294, [-1036, -980, -960, -932]),
    ]:
        prev = {-1: -1200, 1: -1200}
        last = {-1: -1200, 1: -1200}
        for n in np.arange(-1107, -915, 0.5):
            if any(abs(n - stop) < 4.8 for stop in junctions):
                continue
            stations = [
                profiles.sections(center, n + delta) for delta in (-1.5, 0, 1.5)
            ]
            if not all(stations):
                continue
            i = round((n - profiles.n0) * scale)
            for k, side in enumerate((-1, 1)):
                j = stations[1][k]
                dx = stations[2][k] - stations[0][k]
                if abs(dx) > 5 or abs(stations[2][k] + stations[0][k] - 2 * j) > 2:
                    continue
                angle = -math.atan2(dx, 3 * scale)
                if n - last[side] > 21:
                    mat = profiles.fit(i, j - side * 4, 0.19, 0.38, 2, angle)
                    if mat:
                        drains.append(mat)
                        last[side] = n
                if n - prev[side] < 9.3:
                    continue
                # Require visible walk beyond the box. Preserve a clear path
                # behind the trunk and never place one in a crossing flare.
                if not np.all(
                    profiles.flags[i - 6 : i + 7, j + side * np.arange(19, 32)] == 1
                ):
                    continue
                fit = profiles.fit(i, j + side * 11, 0.565, 0.565, 1, angle)
                if not fit:
                    continue
                x, y = fit[:2]
                r, c = round((y - g.n) * g.scale), round((x - g.e) * g.scale)
                height = min(
                    14.5 + math.sin(n * 0.43 + x),
                    (float(g.wall[r, c]) / 10 - 0.85) / 0.447,
                )
                if height < 10.5:
                    continue
                if (
                    np.min(np.sum((stems - [x, y]) ** 2, axis=1)) < 7.25**2
                    # A mature crown can extend well past the next pole
                    # even where the two footprints are quite far apart.
                    or np.min(np.sum((poles - [x, y]) ** 2, axis=1))
                    < (0.4 * height + 0.58) ** 2
                ):
                    continue
                grates.append([*fit, round(height, 1)])
                prev[side] = n
    return grates, drains
