"""Distinct architectural studies, using the reference catalogue and OSM footprints."""

from auditorium import auditorium
from campus_gates import campus_gate
from computer_college import computer_college
from donggao_gate import build as donggao_gate
from east_campus_north_gate import build as east_campus_north_gate
from geometry import Mesh
from huicui import huicui
from huixue import huixue
from international_residence import international_residence
from laboratory import laboratory
from library import library
from north_campus_north_gate import build as north_campus_north_gate
from north_public_gate import build as north_public_gate
from quanxue_island import build as quanxue_island
from roof_finishes import repair_roof
from south_gate import south_gate
from student_center import student_center
from teaching_six import teaching_six
from teaching_ten import teaching_ten
from teaching_two_three import teaching_two
from time_gate import time_gate
from veterinary_hospital import build as veterinary_hospital

DEDICATED_LANDMARKS = {
    'auditorium': auditorium,
    'east-campus-north-gate': east_campus_north_gate,
    'north-campus-north-gate': north_campus_north_gate,
    'north-public-gate': north_public_gate,
    'donggao-gate': donggao_gate,
    'quanxue-island': quanxue_island,
    'veterinary-hospital': veterinary_hospital,
    'computer': computer_college,
    'huixue': huixue,
    'laboratory': laboratory,
    'student-center': student_center,
    'library': library,
    'international-residence': international_residence,
    'teaching-six': teaching_six,
    'teaching-ten': teaching_ten,
    'teaching-two': teaching_two,
}


def facade(m, x, y, z, w, d, h, wall, glass, trim, floors=6, spacing=4, band=False):
    m.box(x, y, z + h / 2, w, d, h, wall)
    for sy in [-1, 1]:
        for f in range(floors):
            zz = z + (f + 0.55) * h / floors
            if band:
                m.box(
                    x,
                    y + sy * (d / 2 + 0.08),
                    zz,
                    w - 2,
                    0.12,
                    h / floors * 0.61,
                    glass,
                )
            else:
                count = max(1, int(w / spacing))
                for i in range(count):
                    m.box(
                        x - w / 2 + (i + 0.5) * w / count,
                        y + sy * (d / 2 + 0.08),
                        zz,
                        w / count * 0.56,
                        0.14,
                        h / floors * 0.55,
                        glass,
                    )
            m.box(
                x,
                y + sy * (d / 2 + 0.20),
                z + (f + 1) * h / floors,
                w + 0.5,
                0.38,
                0.2,
                trim,
            )
    for sx in [-1, 1]:
        for f in range(floors):
            count = max(1, int(d / spacing))
            for i in range(count):
                m.box(
                    x + sx * (w / 2 + 0.08),
                    y - d / 2 + (i + 0.5) * d / count,
                    z + (f + 0.55) * h / floors,
                    0.14,
                    d / count * 0.52,
                    h / floors * 0.55,
                    glass,
                )
    m.box(x, y, z + h + 0.3, w + 1.5, d + 1.5, 0.6, trim)


def landmark(l, b, z, C, detail=True):
    k = l['id']
    if k in DEDICATED_LANDMARKS:
        mesh = DEDICATED_LANDMARKS[k](l, b, z, C, detail)
        return repair_roof(mesh, k, z, l.get('height', 0), C)
    if k == 'huicui':
        return repair_roof(huicui(b, z, C, detail), k, z, l['height'], C)
    if l.get('placeKind') == 'sculpture':
        return time_gate(l, z, C, detail)
    if l.get('placeKind') == 'gate':
        return campus_gate(l, z, C, detail)
    m = Mesh()
    xmin, ymin, xmax, ymax = l['bounds']
    w = xmax - xmin
    d = ymax - ymin
    x = (xmin + xmax) / 2
    y = (ymin + ymax) / 2
    if k == 'south-gate':
        return south_gate(x, y, z, C, detail, footprint_width=w, footprint_depth=d)
    elif k == 'stadium':
        from west_gym_entrances import add_entrances
        from west_gym_shell import stadium_shell

        m = stadium_shell(l, b, z, C, detail)
        add_entrances(m, l, b, z, C, detail)
    return m
