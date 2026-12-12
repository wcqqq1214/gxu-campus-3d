"""Street-facing window groups on East 33."""

from generic_buildings import facade_segments
from humanities_facades import finish as paint

from .wall import Wall


def wall_section(mesh, surface, patch, remove, x0, x1, bottom, top):
    """Subtract the patch rectangle from each relevant original, even at paint breaks."""
    covered = 0.0
    for i, f in enumerate(mesh.f):
        if len(f) != 4:
            continue
        pts = [mesh.v[j] for j in f]
        coords = [surface.local(v) for v in pts]
        if max(abs(d) for _, d in coords) > 0.008:
            continue
        us = [u for u, _ in coords]
        if abs(min(us)) > 0.01 or abs(max(us) - surface.length) > 0.01:
            continue
        low, high = (
            min(element[2] for element in pts),
            max(element[2] for element in pts),
        )
        cut_bottom, cut_top = max(low, bottom), min(high, top)
        if high - low < 2 or cut_top - cut_bottom < 0.01:
            continue
        mat = mesh.m[i]
        surface.rect(patch, 0, surface.length, low, cut_bottom, 0, mat)
        surface.rect(patch, 0, surface.length, cut_top, high, 0, mat)
        surface.rect(patch, 0, x0, cut_bottom, cut_top, 0, mat)
        surface.rect(patch, x1, surface.length, cut_bottom, cut_top, 0, mat)
        remove.add(i)
        covered += cut_top - cut_bottom
    if abs(covered - (top - bottom)) > 0.02:
        raise ValueError(f'Locked shell coverage mismatch on {surface.a}: {covered}')


def window(surface, patch, left, right, low, high, lining, C, detail, style):
    depth = -0.19
    surface.reveal(patch, left, right, low, high, depth, lining)
    # Frame and glazing partition the same back plane, so they cannot flicker.
    # On the long north band the 186-degree image resolves several narrow lights.
    width = right - left
    leaves = (
        (9 if width > 5 else 2 if width > 1.25 else 1)
        if detail
        else (3 if width > 5 else 1)
    )
    transom = style == 'west_light'
    glass = C['eastDormRecessGlass']
    metal = (
        paint(C, 'dormEast33DarkSash', (0.091, 0.099, 0.099), 0.65)
        if style in ('west_light', 'long_band')
        else C['eastDormWindowMetal']
    )
    edge = 0.045 if detail else 0.035
    surface.rect(patch, left, right, low, low + edge, depth, metal)
    surface.rect(patch, left, right, high - edge, high, depth, metal)
    levels = [(low + edge, high - edge)]
    if transom:
        joint = high - (0.4 if style == 'west_light' else 0.28) * (high - low)
        surface.rect(patch, left, right, joint - 0.025, joint + 0.025, depth, metal)
        levels = [(low + edge, joint - 0.025), (joint + 0.025, high - edge)]
    for a, b in levels:
        surface.rect(patch, left, left + edge, a, b, depth, metal)
        surface.rect(patch, right - edge, right, a, b, depth, metal)
        x = left + edge
        for k in range(1, leaves):
            axis = left + k * width / leaves
            surface.rect(patch, x, axis - 0.025, a, b, depth, glass)
            surface.rect(patch, axis - 0.025, axis + 0.025, a, b, depth, metal)
            x = axis + 0.025
        surface.rect(patch, x, right - edge, a, b, depth, glass)


def storey(
    patch,
    surface,
    left_end,
    right_end,
    floor,
    step,
    holes,
    wall,
    C,
    detail,
):
    """Tile the host around holes. All reveals terminate at a recessed exterior back."""
    cursor = left_end
    for left, right, lo, hi, style in holes:
        surface.rect(patch, cursor, left, floor, floor + step, 0, wall)
        surface.rect(patch, left, right, floor, lo, 0, wall)
        surface.rect(patch, left, right, hi, floor + step, 0, wall)
        window(surface, patch, left, right, lo, hi, wall, C, detail, style)
        cursor = right
    surface.rect(patch, cursor, right_end, floor, floor + step, 0, wall)


def east33(b, z, C, detail, mesh, patch, discard):
    surface = Wall(facade_segments(b)[3], 'ribbon')
    pitch = surface.length / 12
    left, right = 5 * pitch, 7 * pitch
    step = 3.13
    wall_section(mesh, surface, patch, discard, left, right, z + step, z + 7 * step)
    for level in range(1, 7):
        floor = z + level * step
        holes = []
        # The 186° station resolves the narrow west light next to the long band.
        # The 150° station resolves the pair to its east.
        for u, width, tall, style in [
            (51.90, 0.85, 0.30, 'west_light'),
            (56.75, 7.50, 0.495, 'long_band'),
            (62.8, 1.53, 0.30, 'glass'),
            (65.87, 1.59, 0.30, 'glass'),
        ]:
            holes.append(
                (
                    u - width / 2,
                    u + width / 2,
                    floor + (0.74 - tall) * step,
                    floor + 0.74 * step,
                    style if level in (1, 2) else 'glass',
                )
            )
        storey(
            patch,
            surface,
            left,
            right,
            floor,
            step,
            holes,
            C['dormXingjianOffWhite'],
            C,
            detail,
        )
