"""Register the library's measured open court in its original footprint frame."""

import json
from pathlib import Path

from shapely.geometry import Polygon


def courtyard_profile(local):
    path = Path(__file__).resolve().parents[1] / 'data/library-courtyard-profile.json'
    raw = json.loads(path.read_text(encoding='utf-8'))
    registration = raw['scanRegistration']
    ox = registration['localXAtScanX0']
    oy = registration['localYAtD0']
    oz = registration['localZAtH0']
    left, right = (ox + x for x in raw['centerX'])
    shoulder = ox + raw['eastShoulderX']
    left -= raw['sideDeckDepth']
    right += raw['sideDeckDepth']
    north = oy - raw['northBackingD']
    south = oy - raw['southBackingD']
    shoulder_y = oy - raw['eastShoulderD']
    ring = [
        [left, south],
        [right, south],
        [right, shoulder_y],
        [shoulder, shoulder_y],
        [shoulder, north],
        [left, north],
        [left, south],
    ]
    profile = dict(
        shellRing=ring,
        northGlassY=oy - raw['northD'],
        topSoffit=oz + raw['topSoffitH'],
        sideDeckDepth=raw['sideDeckDepth'],
        floorX=[ox + x for x in raw['groundStone']['scanX']],
        floorSections=[
            dict(y=oy - row['d'], heights=[oz + h for h in row['h']])
            for row in raw['groundStone']['sections']
        ],
        doorLintel=oz + raw['doorLintelH'],
        southDoorY=oy - raw['groundSouthDoorD'],
        northDoorY=oy - raw['groundNorthDoorD'],
        galleries=[
            dict(
                level=row['level'],
                floor=oz + row['floorH'],
                soffit=oz + row['soffitH'],
                edgeY=oy - row['lipD'],
                glassY=oy - row['wallD'],
            )
            for row in raw['galleryFloors']
        ],
    )
    # The two south end wings have independent inner setbacks. The north
    # galleries, both main entrances, and the opposite south wall stay fixed.
    exterior = list(local.exterior.coords)
    returns = []
    for i, (a, b) in enumerate(zip(exterior, exterior[1:])):
        if abs(a[1] - b[1]) > 0.05 or not -7.1 < a[1] < -6.6 or abs(a[0] - b[0]) < 10:
            continue
        side = 'west' if a[0] < 0 else 'east'
        shift = raw['wingRecess'][side]
        new = [(x, y - shift) for x, y in (a, b)]
        exterior[i : i + 2] = new
        outer = max((a, b), key=lambda p: abs(p[0]))
        returns.append(dict(side=side, oldEdge=[a, b], newEdge=new, outerCorner=outer))
    if len(returns) != 2:
        raise ValueError(
            'Expected two south wing returns in the mapped library footprint'
        )
    profile['wingReturns'] = returns
    return Polygon(exterior), Polygon(ring), profile
