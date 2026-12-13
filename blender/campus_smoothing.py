"""Fair road grades after campus grading, using the same ENU grid format."""

from pathlib import Path

import campus_road_repairs


def applies(name):
    return name.removesuffix('.001') in ('roads', 'north-campus-roads')


def heights(name, x, y, z):
    """Move road decks, curbs and paint together without changing plan geometry."""
    if not applies(name):
        return z
    name = name.removesuffix('.001')
    fields = campus_road_repairs._fields(Path(__file__))
    apply = campus_road_repairs._apply
    z = apply(fields[name], x, y, z)
    if name == 'roads':
        # Quarter-metre controls lift the short dip at the civil engineering apron.
        z = apply(fields['civil'], 4 * x, 4 * y, z)
        # Four overlapping path seams have two elevations at the same XY.
        # Blend toward their shared level (stored preweighted in millimetres).
        z = apply(fields['weight'], x, y, z, attenuate=True)
        z = apply(fields['level'], x, y, z)
    return z
