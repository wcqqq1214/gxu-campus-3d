"""Apply the campus survey to both visible and walkable surfaces."""

import numpy as np

import campus_alignment
import campus_banks
import campus_ground_repairs
import campus_leveling
import campus_road_bed
import campus_road_cleanup
import campus_road_repairs
import campus_smoothing
import campus_walk_finish
import lakeside_bank
import west22_court
import yucai_bedding


def _surface(name):
    return name.replace('navigation-west-walk-', 'site-west-walk-')


def affected(name):
    surface = _surface(name)
    return (
        surface in ('terrain', 'green')
        or campus_smoothing.applies(surface)
        or campus_walk_finish.applies(surface)
        or campus_alignment.applies(surface)
    )


def finish(name, x, y, z):
    """Use surveyed XY for every height profile before shifting road sections."""
    if name in ('terrain', 'green'):
        z = campus_leveling.heights(name, x, y, z)
        z = campus_banks.heights(name, x, y, z)
        if name == 'terrain':
            z = yucai_bedding.heights(x, y, z)
            z = campus_banks.finish_verges(x, y, z)
            z = west22_court.bed(x, y, z)
            return lakeside_bank.fit(x, y, z)
        return x, y, z
    surface = _surface(name)
    z = campus_smoothing.heights(surface, x, y, z)
    if name == 'roads':
        z = campus_road_cleanup.seat(x, y, z)
    z = campus_walk_finish.heights(surface, x, y, z)
    east, north = campus_alignment.xy(surface, x, y)
    return east, north, z


def grade(mesh, name):
    if name == 'terrain':
        stations = {}
    for start in range(0, len(mesh.v), 100_000):
        x, y, z = np.asarray(mesh.v[start : start + 100_000], dtype=float).T
        if name in ('terrain', 'green'):
            h = campus_ground_repairs.heights(name, x, y, z)
            h = campus_road_bed.heights(name, x, y, h)
        else:
            h = campus_road_repairs.heights(_surface(name), x, y, z)
        east, north, h = finish(name, x, y, h)
        if name == 'terrain':
            stations.update(lakeside_bank.fan_stations(start, east, north))
        for i in np.flatnonzero((east != x) | (north != y) | (h != z)):
            mesh.v[start + i] = (float(east[i]), float(north[i]), float(h[i]))
    if name == 'terrain':
        lakeside_bank.join_native_fan(mesh, stations)


def grade_pavements(base):
    for name, mesh in base.items():
        if name in ('terrain', 'green'):
            continue
        if affected(name) or _surface(name) in campus_road_repairs._fields():
            grade(mesh, name)

    from junwu_walk import join_walks

    join_walks(base)
