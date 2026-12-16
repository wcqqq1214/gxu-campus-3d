"""Deterministic near and far tree templates, shared by full and vegetation-only builds."""

import json
import math
from pathlib import Path

import bmesh

from geometry import Mesh


def areca_palm(C, detail):
    """Slender ringed trunk, a green crownshaft and pinnate, arching fronds."""
    mesh = Mesh()
    sides = 12 if detail else 7
    mesh.cylinder(0, 0, 0.44, 0.17, 0.88, C['palmLimewash'], sides, topr=0.14)
    mesh.cylinder(0, 0, 3.39, 0.14, 5.02, C['palmStem'], sides, topr=0.115)
    mesh.cylinder(0, 0, 6.35, 0.13, 0.9, C['leaf2'], sides, topr=0.11)
    if detail:
        for i in range(12):
            z = 1.1 + i * 0.41
            radius = 0.142 - (z - 0.88) * 0.005
            mesh.cylinder(0, 0, z, radius, 0.024, C['bark'], sides)
    # Outer mature fronds hang below the crownshaft; newer fronds stand higher.
    for i in range(11):
        angle = i * 2.39996
        ux, uy = math.cos(angle), math.sin(angle)
        tier = i % 3
        reach = (2.55, 2.25, 1.45)[tier]
        rise = (1.25, 2.05, 2.5)[tier]
        drop = (2.15, 1.8, 1.30)[tier]
        material = C[('leaf', 'leaf2', 'leaf3')[tier]]

        def point(t, side=0, sag=0):
            r = reach * t
            z = 6.76 + rise * t - drop * t * t
            return (ux * r - uy * side, uy * r + ux * side, z - sag)

        sections = 15 if detail else 7
        for j in range(sections):
            t, end = j / sections, (j + 1) / sections
            if detail:
                mesh.line(point(t), point(end), 0.018 * (1 - 0.7 * t), material, 4)
                if j == 0:
                    continue
                # Each leaf tapers from a narrow base, with a slight fold and drooping tip.
                length = 0.15 + 0.58 * math.sin(math.pi * t) ** 0.7
                for sign in (-1, 1):
                    base = point(t)
                    tip = point(t + 0.7 * length / reach, sign * length, 0.48 * length)
                    mid = t + 0.24 * length / reach
                    spread = sign * length * 0.47
                    mesh.face(
                        [
                            base,
                            point(mid - 0.024, spread, 0.12 * length),
                            tip,
                            point(mid + 0.024, spread, 0.16 * length),
                        ][::-sign],
                        material,
                    )
            else:
                # Joined, folded blades retain an unbroken silhouette in the far model.
                def edge(u, sign):
                    width = 0.38 * math.sin(math.pi * u)
                    return point(u, sign * width, width * 0.42)

                for sign in (-1, 1):
                    blade = [point(t), edge(t, sign), edge(end, sign), point(end)]
                    if j == 0:
                        blade.pop(1)
                    elif j == sections - 1:
                        blade.pop(2)
                    mesh.face(blade[::-sign], material)
    return mesh


def spreading_palm(C, detail):
    """Connect the wide palm's trunk and fronds at the same height in both LODs."""
    mesh = Mesh()
    hub = 6.18
    mesh.cylinder(0, 0, 2.82, 0.24, 5.64, C['bark'], 9, topr=0.14)
    mesh.cylinder(0, 0, 5.93, 0.156, 0.62, C['leaf2'], 8, topr=0.19)
    if detail:
        for i in range(15):
            z = 0.38 + 0.35 * i
            mesh.cylinder(0, 0, z, 0.247 - z * 0.0177, 0.032, C['palmStem'], 9)
    for i in range(12):
        angle = i * 2.39996
        ux, uy = math.cos(angle), math.sin(angle)
        tier = i % 3
        reach = (3.93, 3.42, 2.42)[tier]
        rise = (0.86, 1.07, 1.18)[tier]
        drop = (1.56, 1.03, 0.44)[tier]
        material = C[('leaf', 'leaf2', 'leaf3')[tier]]

        def point(t, side=0, sag=0):
            r = reach * t
            z = hub + rise * math.sin(t * math.pi) - drop * t
            return (ux * r - uy * side, uy * r + ux * side, z - sag)

        count = 12 if detail else 5
        for j in range(count):
            t, end = j / count, (j + 1) / count
            if detail:
                mesh.line(point(t), point(end), 0.036 - 0.023 * t, material, 4)
                if not j:
                    continue
                width = 0.66 * math.sin(t * math.pi) ** 0.68
                for sign in (-1, 1):
                    tip = point(t + 0.08, width * sign, 0.46 * width)
                    mid = point(t + 0.025, width * sign * 0.55, 0.11 * width)
                    mesh.face([point(t), mid, tip, point(end)][::sign], material)
            else:
                # Two halves share the midrib and every adjacent cross-section.
                for sign in (-1, 1):

                    def edge(u):
                        width = 0.5 * math.sin(u * math.pi)
                        return point(u, sign * width, 0.35 * width)

                    blade = [point(t), edge(t), edge(end), point(end)]
                    if j == 0:
                        blade.pop(1)
                    elif j == count - 1:
                        blade.pop(2)
                    mesh.face(blade[::sign], material)
    return mesh


def tree_templates(C, collection, detail):
    prefix = 'Tree-template' if detail else 'Tree-far-template'
    templates = []
    # The fine branch sprays use the exact original lobe centres and radii.
    spec = Path(__file__).resolve().parents[1] / 'data/crown-clusters.json'
    for typ, clusters in enumerate(json.loads(spec.read_text())):
        m = Mesh()
        m.cylinder(0, 0, 2.5, 0.24, 5, C['bark'], 8, topr=0.12)
        for i, (x, y, z, rx, ry, rz) in enumerate(clusters):
            m.ellipsoid(
                x,
                y,
                z,
                rx,
                ry,
                rz,
                C[['leaf', 'leaf2', 'leaf3'][i % 3]],
                12 if detail else 8,
                8 if detail else 5,
            )
            if detail and i:
                elbow = (x * 0.51, y * 0.51, 2.95 + 0.09 * (i % 3))
                m.line((0, 0, 1.85 + 0.13 * (i % 3)), elbow, 0.076, C['bark'], 5)
                m.line(elbow, (x, y, z), 0.049, C['bark'], 5)
        template = m.object(f'{prefix}-{typ}', collection, {'template': typ})
        if detail:
            bm = bmesh.new()
            bm.from_mesh(template.data)
            bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.0001)
            bm.to_mesh(template.data)
            bm.free()
            for poly in template.data.polygons:
                poly.use_smooth = True
            template.data.update()
        templates.append(template)
    for typ, build in [(2, spreading_palm), (3, areca_palm)]:
        templates.append(
            build(C, detail).object(f'{prefix}-{typ}', collection, {'template': typ})
        )
    return templates
