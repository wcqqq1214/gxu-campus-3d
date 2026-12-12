"""Shared geometry dispatch for campus building chunks and their incremental updates."""

import campus_offices
import civil_west_block
import courtyard_homes
import east_graduate_residence
import east_lake_services
import east_north_buildings
import east_quartet
import expert_house
import faculty_residences
import library_east_pair
import old_high_housing
import stand_neighbour_detail
import student_residences
import teaching_classrooms
import teaching_two_three
import west_lawn_neighbours
import west_tennis
from generic_buildings import ordinary_building
from roof_finishes import repair_roof
from terrain_building_contacts import add_building_contacts
from wall_footings import add_wall_footings
from yucai_plaza import pavilions

SURVEYED = {
    fid: module.build
    for module in (
        west_lawn_neighbours,
        west_tennis,
        civil_west_block,
        library_east_pair,
        stand_neighbour_detail,
        teaching_classrooms,
        teaching_two_three,
        east_north_buildings,
        expert_house,
        faculty_residences,
        old_high_housing,
        east_graduate_residence,
        east_lake_services,
        east_quartet,
    )
    for fid in module.IDS
}


def building_mesh(b, z, colors, detail):
    mesh = _building_mesh(b, z, colors, detail)
    mesh = repair_roof(mesh, b['id'], z, b['height'], colors)
    add_building_contacts(mesh, b, z, colors)
    return add_wall_footings(mesh, b, z, colors)


def _building_mesh(b, z, colors, detail):
    if b['id'] in pavilions.IDS:
        return pavilions.build(b, z, colors, detail)
    if b['id'] in SURVEYED:
        return SURVEYED[b['id']](b, z, colors, detail)
    if b['id'] in student_residences.IDS:
        return student_residences.build(b, z, colors, detail)
    if b['id'] in campus_offices.IDS:
        return campus_offices.build(b, z, colors, detail, ordinary_building)
    if b['id'] in courtyard_homes.FRONTS:
        return courtyard_homes.build(b, z, colors, detail)
    return ordinary_building(b, z, colors, detail)
