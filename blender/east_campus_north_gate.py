"""East Campus north gate on the south side of Xiuxiang Avenue.

The 2021 and 2023 street views show two beige capped piers and a pair of
closed metal leaves in the later view. The 2020 view supplements the
leaf framing. There is no evidenced gatehouse, signboard, lamp or arch.
All dimensions are image estimates; the blue construction hoarding is not
part of the permanent gate model. The bounded concrete apron follows the
visible curb cut and ends at the existing road without moving either.
"""

import math

from building_finishes import rgb
from geometry import Mesh, material

PIER_SPACING = 5.433
PIER_WIDTH = 0.72
HEIGHT = 3.18
LEAF_WIDTH = 2.32
LEAF_HEIGHT = 2.35
APRON_DEPTH = 10.8
# Relative to the DEM at the gate centre. The decoded grass reaches 4.9 cm
# above the old 2.5 cm finish at the rear edge. Keep the road end fixed.
APRON_GATE_RISE = 0.085
APRON_FAR_RISE = 0.52
APRON_NEAR_WIDTH = 6.30
APRON_FAR_WIDTH = 8.00
# Bilinear terrain samples at the fitted pier centres differ by 0.049 m.
PIER_GRADE = 0.009


def ensure_materials(C):
    for name, colour, roughness, metallic in (
        ('eastNorthPier', '#c7b78a', 0.88, 0),
        ('eastNorthPierCap', '#d2c49e', 0.84, 0),
        ('eastNorthGateMetal', '#626764', 0.55, 0.45),
        ('eastNorthGatePanel', '#777b78', 0.62, 0.35),
        ('eastNorthApron', '#aaa18f', 0.92, 0),
    ):
        if name not in C:
            C[name] = material(name, rgb(colour), roughness, metallic)


def pier(x, y, foot, C):
    mesh = Mesh()
    stone, cap = C['eastNorthPier'], C['eastNorthPierCap']
    # The photographed shaft is plain; only the base and stepped flat cap are modelled.
    mesh.box(x, y, foot + 0.06, 0.84, 0.84, 0.18, stone)
    mesh.box(x, y, foot + 1.50, PIER_WIDTH, PIER_WIDTH, 2.84, stone)
    mesh.box(x, y, foot + 2.92, 0.86, 0.86, 0.16, cap)
    mesh.box(x, y, foot + 3.09, 1.00, 0.94, 0.18, cap)
    return mesh


def leaf(cx, y, z, C, detail):
    mesh = Mesh()
    metal, panel = C['eastNorthGateMetal'], C['eastNorthGatePanel']
    half = LEAF_WIDTH / 2
    for u in (cx - half + 0.0325, cx + half - 0.0325):
        mesh.box(u, y, z + LEAF_HEIGHT / 2, 0.065, 0.085, LEAF_HEIGHT, metal)
    for h in (0.12, 0.88, LEAF_HEIGHT - 0.035):
        mesh.box(cx, y, z + h, LEAF_WIDTH, 0.085, 0.07, metal)
    # Solid lower sheeting is visible in the 2020 view. The upper part
    # remains open vertical bars; no unresolved ornament or lettering is added.
    mesh.box(
        cx,
        y,
        z + 0.50,
        LEAF_WIDTH - 0.13,
        0.035,
        0.69,
        panel,
    )
    count = 13 if detail else 7
    inner = LEAF_WIDTH - 0.16
    for i in range(count):
        u = cx - inner / 2 + inner * (i + 0.5) / count
        mesh.box(u, y, z + 1.60, 0.035, 0.045, 1.37, metal)
    return mesh


def apron(x, y, z, C):
    """Grounded ramp for the photographed curb cut; its far edge meets the road."""
    mesh = Mesh()
    rows = (
        (-0.55, APRON_NEAR_WIDTH, APRON_GATE_RISE),
        (0, APRON_NEAR_WIDTH, APRON_GATE_RISE),
        (APRON_DEPTH, APRON_FAR_WIDTH, APRON_FAR_RISE),
    )
    top = []
    for v, width, rise in rows:
        for u in (-width / 2, width / 2):
            top.append((x + u, y + v, z + u * PIER_GRADE + rise))
    # Bury the base in the existing terrain instead of leaving a floating pad.
    bottom = [(a, b, z - 0.18) for a, b, _ in top]
    material = C['eastNorthApron']
    for row in range(len(rows) - 1):
        a, b = row * 2, row * 2 + 2
        mesh.face([top[a], top[a + 1], top[b + 1], top[b]], material)
        mesh.face([bottom[a], bottom[b], bottom[b + 1], bottom[a + 1]], material)
        mesh.face([top[a], bottom[a], bottom[b], top[b]], material)
        mesh.face([top[a + 1], top[b + 1], bottom[b + 1], bottom[a + 1]], material)
    mesh.face([top[0], bottom[0], bottom[1], top[1]], material)
    mesh.face([top[-2], top[-1], bottom[-1], bottom[-2]], material)
    return mesh


def build(l, b, z, C, detail):
    ensure_materials(C)
    x, y = l['center']
    mesh = Mesh()
    gate_surface = z + APRON_GATE_RISE
    for side, label in ((1, '东'), (-1, '西')):
        u = side * PIER_SPACING / 2
        part = pier(x + u, y, gate_surface + u * PIER_GRADE, C)
        mesh.add_part(label + '侧门柱', part)
    for side, label in ((1, '东'), (-1, '西')):
        # A 4 cm centre gap and 1.6 cm jamb clearance keep the closed leaves
        # distinct without inventing a centre post or a raised threshold.
        cx = x + side * (LEAF_WIDTH / 2 + 0.02)
        # Level leaves clear the crossfall by about 2 cm at the uphill jamb.
        mesh.add_part(label + '侧门扇', leaf(cx, y, gate_surface + 0.04, C, detail))
    mesh.add_part('门前接路铺装', apron(x, y, z, C))
    # Local +Y faces the street. Rotation makes its compass bearing frontBearing.
    mesh.rotate_z(x, y, math.radians(-l['frontBearing']))
    return mesh
