"""Apply the final site survey to both the visible and walkable surfaces."""

import numpy as np

import campus_ground_repairs
import campus_road_bed
import campus_road_repairs


def heights(name, x, y, z):
    if name in ('terrain', 'green'):
        z = campus_ground_repairs.heights(name, x, y, z)
        return campus_road_bed.heights(name, x, y, z)
    surface = name.replace('navigation-west-walk-', 'site-west-walk-')
    return campus_road_repairs.heights(surface, x, y, z)


def grade(mesh, name):
    for start in range(0, len(mesh.v), 100_000):
        x, y, z = np.asarray(mesh.v[start : start + 100_000], dtype=float).T
        adjusted = heights(name, x, y, z)
        for i in np.flatnonzero(adjusted != z):
            mesh.v[start + i] = (float(x[i]), float(y[i]), float(adjusted[i]))


def grade_pavements(base):
    for name in campus_road_repairs._fields():
        if name in base:
            grade(base[name], name)
            if name.startswith('site-west-walk-'):
                walk = name.replace('site-', 'navigation-', 1)
                grade(base[walk], walk)
