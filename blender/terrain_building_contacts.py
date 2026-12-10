"""Seat surveyed ordinary wall bottoms on the published ground, in building LODs."""

import json
import math
from functools import cache
from pathlib import Path

from geometry import Mesh


@cache
def profiles():
    """Each row gives outward-wound XY endpoints, the host bottom relative to
    datum, and (distance along the line, world-Z footing) pairs in metres.
    Profiles come from actual terrain and closed base walls in both released LODs.
    """
    return json.loads(Path(__file__).with_suffix('.json').read_text())


def lower_edges(shell, datum):
    """Extract horizontal bottom edges from upright faces in the actual generated LOD."""
    for face in shell.f:
        pts = [shell.v[k] for k in face]
        lo = min(p[2] for p in pts)
        if not datum - 3.02 <= lo <= datum + 0.02:
            continue
        top = max(pts, key=lambda p: p[2])
        if top[2] - lo < 0.14:
            continue
        for a, b in zip(pts, pts[1:] + pts[:1]):
            if max(a[2], b[2]) - lo > 0.001:
                continue
            length = math.dist(a[:2], b[:2])
            if length < 0.18:
                continue
            # A sloping soffit or a flight of steps is not a vertical wall.
            cross = (b[0] - a[0]) * (top[1] - a[1]) - (b[1] - a[1]) * (top[0] - a[0])
            if abs(cross) <= 0.002 * length:
                yield a, b


def support_spans(axis, origin, length, elevation, edges):
    """Project only coincident bottom edges onto a sampled line, in metres."""
    tx, ty = axis
    x, y = origin
    spans = []
    for a, b in edges:
        if abs(a[2] - elevation) > 0.018:
            continue
        offsets = [(p[0] - x, p[1] - y) for p in (a, b)]
        lateral = max(abs(dx * ty - dy * tx) for dx, dy in offsets)
        if lateral > 0.014:
            continue
        u, v = (dx * tx + dy * ty for dx, dy in offsets)
        if u > v:
            a, b, u, v = b, a, v, u
        if v > 0 and u < length:
            spans.append((u, v, a, b))
    return sorted(spans)


def contact_mesh(building, datum, stone, shell):
    """Clip each skirt to its actual host edge; gaps and recesses in the host stay open."""
    skirt = Mesh()
    rows = profiles().get(building['id'])
    if not rows:
        return skirt
    edges = list(lower_edges(shell, datum))
    for origin, end, relative_top, profile in rows:
        length = math.dist(origin, end)
        axis = tuple((b - a) / length for a, b in zip(origin, end))
        spans = support_spans(axis, origin, length, datum + relative_top, edges)
        for (u, zu), (v, zv) in zip(profile, profile[1:]):
            start = u
            for lo, hi, a, b in spans:
                left, right = max(start, lo), min(v, hi)
                if right - left < 0.0001:
                    continue
                tops, feet = [], []
                for t in (left, right):
                    f = (t - lo) / (hi - lo)
                    p = tuple(c + f * (d - c) for c, d in zip(a, b))
                    tops.append(p)
                    ground = zu + (t - u) * (zv - zu) / (v - u)
                    feet.append((*p[:2], min(ground, p[2] - 0.015)))
                skirt.face([feet[0], feet[1], tops[1], tops[0]], stone)
                start = right
                if start >= v:
                    break
    return skirt


def add_building_contacts(mesh, building, datum, colors):
    if building['id'] in profiles() and not any(
        name == '顺地基裙墙' for name, _, _ in mesh.parts
    ):
        skirt = contact_mesh(building, datum, colors['stone'], mesh)
        if skirt.f:
            mesh.add_part('顺地基裙墙', skirt)
    return mesh


# Heights reference the actual glass sill or the lowest stone tread. All
# rectangles, shoulders and heights use Blender world metres.
WINDOW_BEDS = (
    ('way/759140884', (-62.57, -941.05, -61.74, -938.72), 3.0, 3.025),
    ('way/759494060', (-389.48, -190.02, -385.45, -180.84), 3.0, 4.291),
    ('way/759193120', (656.0, 233.65, 670.95, 240.05), 3.8, -0.64),
)


class WindowBed:
    def __init__(self, core, shoulder, sill):
        self.target = sill - 0.08
        self.core = core
        self.shoulder = shoulder
        self.contours = []
        for fraction in (1, 0.75, 0.5, 0.25, 0):
            d = fraction * shoulder
            x, y, u, v = core
            self.contours.append(
                [(x - d, y - d), (u + d, y - d), (u + d, v + d), (x - d, v + d)]
            )
        self.bounds = (*self.contours[0][0], *self.contours[0][2])

    def height(self, x, y, original):
        from terrain_patch import smooth

        left, bottom, right, top = self.core
        distance = max(0, left - x, x - right, bottom - y, y - top)
        return original - min(0.60, max(0, original - self.target)) * smooth(
            1 - distance / self.shoulder
        )


def apply_window_grades(base):
    """Expose measured window sills and the gym entrance steps before final tree seating."""
    from shore_geometry import bounds, overlaps
    from site_geometry import split_convex
    from west_sport_courts import grade_ground

    terrain = base['terrain']
    if hasattr(terrain, 'window_beds_applied'):
        return terrain.window_beds_applied
    by_id = {
        fid: WindowBed(core, shoulder, sill)
        for fid, core, shoulder, sill in WINDOW_BEDS
    }
    beds = list(by_id.values())
    # Respect the actual late-stage paving, lawns and water even after site edits.
    # A crossing in plan removes the whole cut, including its transition.
    for name, surface in base.items():
        if name not in {
            'roads',
            'water',
            'green',
            'sports',
            'east-field-beds',
        } and not name.startswith(
            (
                'site-',
                'paving-',
                'infra-',
                'shore-',
                'sports-',
                'basketball-',
                'north-campus-',
                'yucai-plaza-',
                'navigation-',
            )
        ):
            continue
        for face in surface.f:
            pts = [surface.v[k] for k in face]
            area = bounds(pts)
            beds = [
                bed
                for bed in beds
                if not overlaps(bed.bounds, area)
                or not split_convex(pts, bed.contours[0])[0]
            ]
            if not beds:
                return ()
    grade_ground(terrain, beds)
    terrain.window_beds_applied = tuple(
        fid for fid, bed in by_id.items() if bed in beds
    )
    return terrain.window_beds_applied
