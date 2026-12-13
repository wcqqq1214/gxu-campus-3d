"""East lake crossings, in metres. Image evidence and limits are in data/sources.json and data/provenance-archive.json."""

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from east_lake_junctions import (
    ISLAND_ARMS,
    NORTH_ARMS,
    SOUTH_ARMS,
    Section,
    approach,
    grade,
    junction,
)
from geometry import Mesh, tile_material


@dataclass(frozen=True)
class Crossing:
    width: float
    walk: float  # Sidewalk on each side of a road crossing.
    paving: str
    ends: tuple
    crown: float
    landings: tuple
    offset: float = 0  # Left of the mapped axis, measured in the orthophoto.
    shore_grades: tuple = (0, 0)  # Signed tangent looking from deck towards land.


WEST = 'way/822812181'
SOUTH = 'way/845251806'
ISLAND_NORTH = 'way/833506388'
ISLAND_SOUTH = 'way/834160220'
CROSSINGS = {
    WEST: Crossing(
        16.4,
        3.7,
        'pavingRed',
        (5.25, 4.585),
        0.025,
        (Section((199, -53.1), (-1, -0.308), 3.8, (3.454, 3.478, 3.493)), None),
    ),
    SOUTH: Crossing(15.2, 4.0, 'stone', (4.50, 4.60), -0.13, (None, None), 1.6),
    'way/1492215405': Crossing(
        4.8,
        0,
        'path',
        (3.71, 3.75),
        0.24,
        (
            Section((171.38, -38.25), (0.984, 0.18), 3.10, (3.403, 3.451, 3.461)),
            Section((139, -18.5), (-0.32, 0.95), 1.55, (3.329, 3.316, 3.307)),
        ),
        shore_grades=(-0.065, -0.060),
    ),
    'way/835748952': Crossing(
        4.5,
        0,
        'road',
        (3.98, 4.11),
        0.16,
        (
            Section((57.6, 75.3), (0.97, -0.24), 2.3, (3.274, 3.281, 3.297)),
            Section((34.05, 96.02), (-0.526, 0.851), 2.15, (4.047, 4.06, 4.092)),
        ),
    ),
    ISLAND_NORTH: Crossing(
        8.4,
        1.6,
        'pavingRed',
        (2.94, 2.69),
        0,
        (None, None),
    ),
    ISLAND_SOUTH: Crossing(
        8.4,
        1.6,
        'pavingRed',
        (2.56, 2.00),
        0.015,
        (None, Section((246.76, 112.67), (0.712, -0.702), 2.15, (1.493, 1.539, 1.571))),
        shore_grades=(0, -0.055),
    ),
}


@lru_cache(maxsize=1)
def mapped_crossings():
    path = Path(__file__).resolve().parents[1] / 'public/data/infrastructure.json'
    return {b['id']: b for b in json.loads(path.read_text())['lakeBridges']}


def deck_axis(b):
    a, end = b['path'][0][:2], b['path'][-1][:2]
    length = math.dist(a, end)
    ux, uy = (end[0] - a[0]) / length, (end[1] - a[1]) / length
    if b['osmId'] == SOUTH:
        # The stone parapets begin south of the mapped node. The intervening
        # pavement is part of the broad intersection visible in the orthophoto.
        a = (a[0] + 6 * ux, a[1] + 6 * uy)
    if b['osmId'] == WEST:
        # The northwest residential road and west bridge already share a
        # paved throat here. Generate these last metres in the junction mesh.
        end = (end[0] - 8 * ux, end[1] - 8 * uy)
    return a, end, (ux, uy)


def deck_section(profile, xy, bearing, sign, z):
    dx, dy = bearing
    size = math.hypot(dx, dy)
    centre = (xy[0] - dy / size * profile.offset, xy[1] + dx / size * profile.offset)
    kerb = (0.025 if profile.paving == 'stone' else 0.12) if profile.walk else 0
    return Section(
        centre,
        (sign * dx, sign * dy),
        profile.width / 2,
        (z,) * 3,
        profile.walk,
        kerb,
        profile.paving,
    )


def culvert_wall(
    mesh, left, right, half, floor, level, top, center, radius, material, C
):
    """Two perforated wall faces and a continuous open bore, in deck coordinates.

    The bore sits on the water level, so it straddles the surface instead of
    hanging above it when the lake datum is corrected.
    """
    bore = level + radius * 0.3
    mouth = []
    for i in range(24):
        a = math.pi / 4 + math.tau * i / 24
        dx, dz = math.cos(a), math.sin(a)
        scale = max(abs(dx), abs(dz))
        x = (left + right) / 2 + (right - left) / 2 * dx / scale
        roof = top(x)
        mouth.append(
            (
                (x, floor + (roof - floor) * (1 + dz / scale) / 2),
                (
                    center + (radius + 0.10) * dx,
                    bore + (radius + 0.10) * dz,
                ),
                (center + radius * dx, bore + radius * dz),
            )
        )
    for p, q in zip(mouth, mouth[1:] + mouth[:1]):
        for side in (-1, 1):

            def v(pos, lip=0):
                return (pos[0], side * (half + lip), pos[1])

            surround = [v(p[0]), v(q[0]), v(q[1]), v(p[1])]
            mesh.face(surround if side < 0 else surround[::-1], material)
            rim = [v(p[1]), v(q[1]), v(q[2], 0.045), v(p[2], 0.045)]
            mesh.face(rim if side < 0 else rim[::-1], C['wallStone'])
        x, z = p[2]
        u, h = q[2]
        mesh.face(
            [
                (x, -half - 0.045, z),
                (u, -half - 0.045, h),
                (u, half + 0.045, h),
                (x, half + 0.045, z),
            ],
            C['bridgeConcrete'],
        )


def panel_relief(mesh, x, y, pitch, height, kerb, material):
    # Two low bevelled panels per bay, on both visible faces.
    for j in range(2):
        mid = x + (j + 0.5) * pitch / 2
        w = pitch / 4 - 0.15
        outline = [
            (-w + 0.07, 0.23),
            (w - 0.07, 0.23),
            (w, 0.30),
            (w, 0.55),
            (w - 0.07, 0.62),
            (-w + 0.07, 0.62),
            (-w, 0.55),
            (-w, 0.30),
        ]
        for face_side in (-1, 1):
            back = [
                (
                    mid + d,
                    y + face_side * 0.085,
                    height(mid + d) + kerb + h,
                )
                for d, h in outline
            ]
            front = [
                (
                    mid + d * 0.95,
                    y + face_side * 0.11,
                    height(mid + d * 0.95) + kerb + 0.425 + (h - 0.425) * 0.87,
                )
                for d, h in outline
            ]
            mesh.face(front if face_side < 0 else front[::-1], material)
            for k in range(8):
                n = (k + 1) % 8
                face = [back[k], back[n], front[n], front[k]]
                mesh.face(
                    face if face_side < 0 else face[::-1],
                    material,
                )


def refined_bridge(b, C, detail, crossings=None):
    profile = CROSSINGS[b['osmId']]
    mesh = Mesh()
    a, end, (ux, uy) = deck_axis(b)
    angle = math.atan2(uy, ux)
    length = math.dist(a[:2], end[:2])
    half = profile.width / 2
    key = b['osmId']
    road = bool(profile.walk)
    major = key in (WEST, SOUTH)
    causeway = key == WEST
    deck = [
        deck_section(profile, xy, (ux, uy), sign, z)
        for xy, sign, z in zip((a, end), (-1, 1), profile.ends)
    ]
    count = max(3, round(length / (2.65 if road else 2.05)))
    pitch = length / count
    stations = [i * pitch for i in range(count + 1)]

    # Hermite endpoint terms carry the shore tangent across the first rail bay.
    def tangent(t):
        first, last = profile.shore_grades
        return -length * t * (1 - t) * (first * (1 - t) + last * t)

    elevations = [
        profile.ends[0]
        + (profile.ends[1] - profile.ends[0])
        * ((i / count) ** 1.45 if causeway else grade(i / count))
        + tangent(i / count)
        + profile.crown * math.sin(math.pi * i / count) ** 2
        for i in range(count + 1)
    ]

    def height(x):
        index = min(count - 1, max(0, math.floor(x / pitch)))
        return elevations[index] + (elevations[index + 1] - elevations[index]) * (
            x / pitch - index
        )

    def strip(x, u, y0, y1, offset, mat):
        mesh.face(
            [
                (x, y0, height(x) + offset),
                (u, y0, height(u) + offset),
                (u, y1, height(u) + offset),
                (x, y1, height(x) + offset),
            ],
            mat,
        )

    def beam(x, u, y, width, lo, hi, mat):
        # All longitudinal members follow the deck, including their underside.
        rings = [
            [
                (s, y - width / 2, height(s) + lo),
                (s, y + width / 2, height(s) + lo),
                (s, y + width / 2, height(s) + hi),
                (s, y - width / 2, height(s) + hi),
            ]
            for s in (x, u)
        ]
        mesh.face(rings[0][::-1], mat)
        mesh.face(rings[1], mat)
        for k in range(4):
            j = (k + 1) % 4
            mesh.face([rings[0][k], rings[0][j], rings[1][j], rings[1][k]], mat)

    walk = profile.walk
    kerb = deck[0].kerb
    road_half = half - walk
    carriage = ('asphalt' if causeway else 'road') if road else profile.paving
    surface = C[carriage]
    if major and detail:
        tile_material(
            C,
            'materialsRetainingStone',
            'materials-retaining-stone.jpg',
            (0.47, 0.42, 0.36),
        )
    wall = C['materialsRetainingStone'] if major and detail else C['wallStone']
    floor = b['waterLevel'] - 1.7
    level = b['waterLevel']
    thickness = 0.32
    for x, u in zip(stations, stations[1:]):
        strip(x, u, -road_half, road_half, 0, surface)
        if not major:
            mesh.face(
                [
                    (x, -half, height(x) - thickness),
                    (x, half, height(x) - thickness),
                    (u, half, height(u) - thickness),
                    (u, -half, height(u) - thickness),
                ],
                C['bridgeConcrete'],
            )
        for side in (-1, 1):
            if road:
                y = side * road_half
                strip(x, u, *sorted((y, side * half)), kerb, C[profile.paving])
                face = [
                    (x, y, height(x)),
                    (u, y, height(u)),
                    (u, y, height(u) + kerb),
                    (x, y, height(x) + kerb),
                ]
                mesh.face(face if side > 0 else face[::-1], C['curb'])
            if not major:
                y = side * half
                face = [
                    (x, y, height(x) - thickness),
                    (u, y, height(u) - thickness),
                    (u, y, height(u) + kerb),
                    (x, y, height(x) + kerb),
                ]
                mesh.face(face if side < 0 else face[::-1], C['bridgeEdge'])

    if major:
        # The two large adjacent outlets and two smaller flanking mouths are
        # visible on the south elevation in GXU's student-centre photograph.
        openings = (
            [
                (math.dist(b['path'][0][:2], b['path'][-1][:2]) * t, r)
                for t, r in ((0.34, 0.18), (0.376, 0.51), (0.408, 0.51), (0.43, 0.20))
            ]
            if causeway
            else []
        )
        cuts = [(x - r - 0.18, x + r + 0.18) for x, r in openings]
        points = sorted(
            set(
                [s for s in stations if not any(l < s < h for l, h in cuts)]
                + [s for cut in cuts for s in cut]
            )
        )

        def top(x):
            return height(x) + kerb

        for x, u in zip(points, points[1:]):
            if (x, u) in cuts:
                i = cuts.index((x, u))
                culvert_wall(mesh, x, u, half, floor, level, top, *openings[i], wall, C)
                continue
            for side in (-1, 1):
                y = side * half
                face = [(x, y, floor), (u, y, floor), (u, y, top(u)), (x, y, top(x))]
                mesh.face(face if side < 0 else face[::-1], wall)
    else:
        # Keep the narrow crossings open below the soffit. Only the longer
        # approach to the academy needs an intermediate support in this model.
        supports = [0.45, length - 0.45]
        if length > 20:
            supports.append(length / 2)
        for x in supports:
            h = height(x) - thickness
            mesh.box(
                x,
                0,
                (floor + h) / 2,
                0.68,
                profile.width - 0.45,
                h - floor,
                C['bridgeConcrete'],
            )

    for side in (-1, 1):
        y = side * (half - 0.19)
        for i, x in enumerate(stations):
            foot = height(x) + kerb
            mesh.box(
                x,
                y,
                foot + 0.57,
                0.28 if road else 0.14,
                0.28 if road else 0.14,
                1.14,
                C['gateStone'] if road else C['bridgeEdge'],
            )
            if detail and road:
                mesh.box(x, y, foot + 1.15, 0.30, 0.30, 0.07, C['gateStone'])
            if i == count:
                break
            u = stations[i + 1]
            beam(
                x,
                u,
                y,
                0.18 if road else 0.09,
                kerb + 0.88,
                kerb + 1.00,
                C['gateStone'] if road else C['lampMetal'],
            )
            if road:
                beam(
                    x + 0.14,
                    u - 0.14,
                    y,
                    0.17,
                    kerb + 0.14,
                    kerb + 0.71,
                    C['gateStone'],
                )
                if detail:
                    panel_relief(mesh, x, y, pitch, height, kerb, C['gateStone'])
            else:
                beam(x, u, y, 0.07, 0.40, 0.46, C['lampMetal'])
                if detail:
                    for j in (1, 2, 3):
                        p = x + pitch * j / 4
                        mesh.box(
                            p, y, height(p) + 0.67, 0.043, 0.043, 0.42, C['lampMetal']
                        )

    if major:
        # White edge lines and the interrupted yellow centreline are visible
        # from both directions. Break marking strips at deck grade stations.
        for i, (x, u) in enumerate(zip(stations, stations[1:])):
            for side in (-1, 1):
                y = side * (road_half - 0.29)
                if causeway or i % 3 != 2:
                    strip(x, u, y - 0.055, y + 0.055, 0.013, C['roadWhite'])
                if key == SOUTH and i % 2 == 0:
                    mid = (x + u) / 2
                    y = side * (road_half + 0.28)
                    foot = height(mid) + kerb
                    mesh.cylinder(mid, y, foot + 0.05, 0.20, 0.10, C['gateStone'], 10)
                    mesh.ellipsoid(
                        mid, y, foot + 0.25, 0.22, 0.22, 0.21, C['gateStone'], 10, 6
                    )
            if i % 3 == 1:
                strip(x, u, -0.065, 0.065, 0.013, C['roadYellow'])
    if not major:
        # Close the bank-facing slab and the abutment beneath it at both ends.
        for x in (0, length):
            face = [
                (x, -half, floor),
                (x, half, floor),
                (x, half, height(x)),
                (x, -half, height(x)),
            ]
            mesh.face(face if x else face[::-1], C['bridgeConcrete'])
    mesh.rotate_z(0, 0, angle)
    ax, ay = deck[0].xy
    mesh.v = [(x + ax, y + ay, z) for x, y, z in mesh.v]
    for start, shore, slope in zip(deck, profile.landings, profile.shore_grades):
        if shore:
            approach(mesh, C, start, shore, carriage, floor, slope=slope)
    if causeway:
        other = (crossings if crossings is not None else mapped_crossings())[
            'lake-bridge-845251806'
        ]
        start, _, bearing = deck_axis(other)
        north = deck_section(
            CROSSINGS[SOUTH], start, bearing, 1, CROSSINGS[SOUTH].ends[0]
        )
        west = deck_section(profile, end, (ux, uy), -1, profile.ends[1])
        junction(mesh, C, (335.84, -16.73, 4.50), (west, north), NORTH_ARMS, floor)
    elif key == SOUTH:
        north = deck_section(profile, end, (ux, uy), -1, profile.ends[1])
        junction(mesh, C, (325.52, -76.1, 4.43), (north,), SOUTH_ARMS, floor)
    elif key == ISLAND_NORTH:
        south = deck_section(profile, a, (ux, uy), 1, profile.ends[0])
        junction(
            mesh,
            C,
            (219.92, 146.34, 2.96),
            (south,),
            ISLAND_ARMS,
            floor,
            surface='road',
        )
        other = CROSSINGS[ISLAND_SOUTH]
        neighbour = (crossings if crossings is not None else mapped_crossings())[
            'lake-bridge-834160220'
        ]
        start, _, bearing = deck_axis(neighbour)
        far = deck_section(other, start, bearing, 1, other.ends[0])
        approach(mesh, C, deck[1], far, 'road', floor)
    return mesh
