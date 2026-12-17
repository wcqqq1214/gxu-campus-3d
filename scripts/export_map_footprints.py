"""Refresh the web map's roof outlines with python3 scripts/export_map_footprints.py."""

import json
import subprocess
import sys
from collections import defaultdict
from math import cos, sin
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
TARGET = ROOT / 'lib/campus/map-roofs.json'

# These featured sites have separate wings in Blender's building form.
# The runtime catalogue omits those forms, keeping just a single overall height.
STEPPED_STOPS = {
    'way/759337794',  # Cuiyuan Dining Hall
    'relation/12875606',  # Civil Engineering and Architecture
    'relation/20369638',  # Agriculture, Forestry and Animal Science
}


def roof_faces(target):
    sys.path.insert(0, str(ROOT / 'blender'))
    import expert_house
    import west_lawn_neighbours as lawn
    from geometry import material
    from library import library

    colors = defaultdict(lambda: material('map-outline', (0.5, 0.5, 0.5)))
    buildings = json.loads((ROOT / 'public/data/buildings.json').read_text())
    result = {}
    for b in buildings:
        if b['id'] == lawn.ACTIVITY:
            heights = [14.75, 18.95]
            mesh = lawn.build(b, 0, colors, False)
        elif b['id'] == lawn.CLUB:
            heights = [9.66, 11.10]
            mesh = lawn.build(b, 0, colors, False)
        elif b['id'] in expert_house.IDS:
            heights = [expert_house.LOW, expert_house.HIGH]
            mesh = expert_house.build(b, 0, colors, False)
        elif b['landmark'] == 'library':
            heights = sorted({part['height'] for part in b['architecture']['parts']})
            mesh = library(None, b, 0, colors, False)
        else:
            continue
        faces = {h: [] for h in heights}
        for face in mesh.f:
            vertices = [mesh.v[index] for index in face]
            for h in heights:
                if all(abs(z - h) < 0.001 for _, _, z in vertices):
                    faces[h].append([[x, y] for x, y, _ in vertices])
        result[b['id']] = faces
    target.write_text(json.dumps(result))


def export():
    from shapely import union_all
    from shapely.affinity import affine_transform
    from shapely.geometry import Polygon

    work = ROOT / 'work'
    work.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=work) as temp:
        faces = Path(temp) / 'faces.json'
        subprocess.run(
            [
                'blender',
                '--background',
                '--factory-startup',
                '--python-exit-code',
                '1',
                '--python',
                __file__,
                '--',
                str(faces),
            ],
            check=True,
        )
        records = json.loads(faces.read_text())
    buildings = json.loads((ROOT / 'public/data/buildings.json').read_text())
    result = {}
    for b in buildings:
        if b['id'] in STEPPED_STOPS:
            # Preserve internal courtyards as holes. Build the same height
            # bands as the model, without shipping the full facade catalogue.
            groups = defaultdict(list)
            for part in b['form']['parts']:
                for rings in part['polygons']:
                    groups[part['height']].append(Polygon(rings[0], rings[1:]))
            roofs = {
                h: union_all(parts, grid_size=0.001) for h, parts in groups.items()
            }
        elif b['id'] in records:
            roofs = {
                float(h): union_all([Polygon(f) for f in faces], grid_size=0.001)
                for h, faces in records[b['id']].items()
            }
        else:
            continue
        # Library body sections are already available to both web entry points.
        shell = None
        if b['landmark'] == 'library':
            arch = b['architecture']
            c, s = cos(arch['angle']), sin(arch['angle'])
            matrix = [c, -s, s, c, *arch['origin']]
            shell = union_all(
                [
                    affine_transform(Polygon(p[0], p[1:]), matrix)
                    for part in arch['parts']
                    for p in part['polygons']
                ]
            )
        tiers = []
        for h, roof in roofs.items():
            if shell is not None:
                roof = roof.difference(shell, grid_size=0.001)
            else:
                # Only exposed roof boundaries belong in a selected outline.
                above = [area for height, area in roofs.items() if height > h]
                roof = roof.difference(union_all(above), grid_size=0.001)
            polygons = []
            for polygon in getattr(roof, 'geoms', [roof]):
                if polygon.geom_type != 'Polygon' or polygon.area < 0.5:
                    continue
                polygon = polygon.simplify(0.01)
                polygons.append(
                    [
                        [[round(x, 3), round(y, 3)] for x, y in ring.coords]
                        for ring in [polygon.exterior, *polygon.interiors]
                    ]
                )
            if polygons:
                tiers.append(dict(height=float(h), polygons=polygons))
        result[b['id']] = tiers
    TARGET.write_text(json.dumps(result, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    if '--' in sys.argv:
        roof_faces(Path(sys.argv[-1]))
    else:
        export()
