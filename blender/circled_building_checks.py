"""Survey witnesses in campus ENU metres for three authored ordinary buildings.

The activity centre's two roof levels are dimensioned in Nanning drawing 1-1
(2026-11-25), relative to exterior grade. Other heights pin the reconstruction
of the photographed silhouettes, not surveyed absolute heights. Fixed EN points
keep these tests independent of the production mesh and its modelling axes.
"""

from mathutils import Vector

EXPERT = 'relation/12874259'
ACTIVITY = 'way/1502721915'
OFFICE = 'way/759096575'
IDS = {EXPERT, ACTIVITY, OFFICE}

# East, north, height above the catalogue ground datum. These points are clear
# of parapets, roof lattice, antennae and the dark main-wing roof equipment.
ROOFS = {
    EXPERT: [
        ('north-high-wing', -507, -490, 22.48),
        ('middle-high-wing', -508, -529, 22.48),
        ('south-low-wing', -508, -552, 8.10),
        ('south-entrance-canopy', -507.600, -558.907, 4.84),
    ],
    ACTIVITY: [
        ('main-roof', -376, -478, 14.75),
        ('stair-roof', -395, -473, 18.95),
    ],
    OFFICE: [
        ('main-roof-original-witness', -413.78857, -495.81557, 9.66),
        ('main-roof-independent-witness', -412, -498, 9.66),
    ],
}


def check_surveyed_rays(building, trees, lod, tolerance):
    fid = building['id']
    ground = building['elevation']
    results = []

    def witness(label, origin, direction, reach, expected):
        distances = []
        for tree in trees:
            hit = tree.ray_cast(Vector(origin), Vector(direction), reach)
            if hit[0] is not None:
                distances.append(hit[3])
        actual = min(distances, default=None)
        if expected is None:
            passed = actual is None
        else:
            low, high = expected
            passed = (
                actual is not None and low - tolerance <= actual <= high + tolerance
            )
        assert passed, (fid, lod, label, origin, actual, expected, tolerance)
        results.append(
            {
                'kind': label,
                'originENU': list(origin),
                'directionENU': list(direction),
                'reachMeters': reach,
                'expectedDistanceMeters': expected,
                'toleranceMeters': tolerance,
                'errorOutsideRangeMeters': round(
                    max(expected[0] - actual, actual - expected[1], 0), 6
                )
                if expected is not None
                else None,
                'hitU': round(origin[2] + direction[2] * actual, 5)
                if actual is not None
                else None,
                'actualDistanceMeters': round(actual, 5)
                if actual is not None
                else None,
            }
        )

    def roof(label, east, north, height):
        witness(label, (east, north, ground + 40), (0, 0, -1), 40, (40 - height,) * 2)

    for label, east, north, height in ROOFS[fid]:
        roof(label, east, north, height)
    if fid == EXPERT:
        # Both courts are open to the sky. End the ray above the ground.
        for label, east, north in [
            ('west-open-north-court', -507, -509),
            ('enclosed-south-court', -508, -542),
        ]:
            witness(label, (east, north, ground + 30), (0, 0, -1), 29, None)
        # The east link is open at eye height and crosses overhead. Limit the
        # ray to the link and courtyard, clear of other buildings in this chunk.
        for label, height, expected in [
            ('east-gate-clear', 1.8, None),
            ('east-link-above-gate', 6.2, (5.6, 6.2)),
        ]:
            witness(
                label, (-471.136, -508.704, ground + height), (-1, 0, 0), 21, expected
            )
        # Side-on pairs through the north and middle roof frames, offset
        # from the end posts to distinguish a lattice from a solid parapet.
        for wing, north in [('north', -497.862), ('middle', -537.202)]:
            for detail, east, expected in [
                ('post', -534.04, (0.75, 1.25)),
                ('bay', -531.44, None),
            ]:
                witness(
                    wing + '-frame-' + detail,
                    (east, north - 1, ground + 23.6),
                    (0, 1, 0),
                    2.1,
                    expected,
                )
    elif fid == ACTIVITY:
        # The north street view shows a recessed gallery on both middle floors.
        # Cast from one metre north of its front. The upper-row glass is flush.
        for label, height, expected in [
            ('north-second-storey-parapet', 4.6, (0.89, 1.11)),
            ('north-third-storey-parapet', 8.15, (0.89, 1.11)),
            ('north-second-storey-gallery', 6.0, (2.15, 2.62)),
            ('north-third-storey-gallery', 9.5, (2.15, 2.62)),
            ('north-fourth-storey-glazing', 12.6, (0.85, 1.25)),
        ]:
            witness(label, (-380.60, -470.40, ground + height), (0, -1, 0), 3, expected)
    else:
        # The 2019 southeast photo and historical orthophotos show a separate
        # east roof cap. The near model includes the thin projecting cover.
        roof('east-roof-cap', -405, -497.5, 11.10 if lod == 'base' else 11.18)
        # Two exposed south stair landings visible in the 2014 photo. Only
        # the detailed representation has the external flights and landings.
        for label, east, north, height in [
            ('south-intermediate-landing', -417.01, -504.84, 7.40),
            ('south-upper-landing', -409.30, -504.73, 9.66),
        ]:
            if lod == 'base':
                witness(
                    label + '-simplified',
                    (east, north, ground + 15),
                    (0, 0, -1),
                    14,
                    None,
                )
            else:
                roof(label, east, north, height)
        # South wing clear bay between columns: the lower enclosure is recessed
        # behind the upper ribbon window in both the 2014 and 2019 street views.
        for label, height, expected in [
            ('south-ground-recess', 1.6, (2.50, 2.95)),
            ('upper-glazing-over-recess', 7.0, (1.35, 1.70)),
        ]:
            witness(label, (-404.0, -505, ground + height), (0, 1, 0), 4, expected)
    return results
