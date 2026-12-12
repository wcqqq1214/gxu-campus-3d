"""Seat the repaired pavement on the terrain after campus_ground_repairs."""

from pathlib import Path

from campus_road_repairs import _apply, _fields


def heights(name, x, y, z):
    """Adjust the terrain only, leaving the separate green layer intact."""
    if name.removesuffix('.001') != 'terrain':
        return z
    return _apply(_fields(Path(__file__))['terrain'], x, y, z)
