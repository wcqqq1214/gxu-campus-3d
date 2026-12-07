"""Shared Blender scene, BVH/KDTree, and CLI helpers for validate_* scripts."""

import re
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree


def parse_check_paths(default_root, default_report):
    target = next(
        (
            Path(a.split('=', 1)[1]).resolve()
            for a in sys.argv
            if a.startswith('--check-root=')
        ),
        default_root,
    )
    report = next(
        (
            Path(a.split('=', 1)[1]).resolve()
            for a in sys.argv
            if a.startswith('--report=')
        ),
        default_report,
    )
    return target, report


def root_object(obj):
    while obj.parent:
        obj = obj.parent
    return obj


def root_name(obj):
    return root_object(obj).name


def point_tree(points):
    kd = KDTree(len(points))
    for i, point in enumerate(points):
        kd.insert(point, i)
    kd.balance()
    return kd


def object_bvh(obj):
    return BVHTree.FromPolygons(
        [obj.matrix_world @ v.co for v in obj.data.vertices],
        [tuple(p.vertices) for p in obj.data.polygons],
    )


def strip_material_suffix(name):
    return re.sub(r'\.\d+$', '', name)


def loop_triangle_bvhs(objects, *, material_mapper=strip_material_suffix):
    trees = []
    for obj in objects:
        if obj.type != 'MESH':
            continue
        obj.data.calc_loop_triangles()
        triangles = list(obj.data.loop_triangles)
        trees.append(
            (
                BVHTree.FromPolygons(
                    [obj.matrix_world @ v.co for v in obj.data.vertices],
                    [tuple(t.vertices) for t in triangles],
                    all_triangles=True,
                ),
                [
                    material_mapper(obj.data.materials[t.material_index].name)
                    for t in triangles
                ],
            )
        )
    return trees


def ray_cast_trees(trees, start, direction, distance, *, with_normal=False):
    hits = []
    origin = start if isinstance(start, Vector) else Vector(start)
    vec = direction if isinstance(direction, Vector) else Vector(direction)
    for tree, mats in trees:
        pos, normal, index, dist = tree.ray_cast(origin, vec, distance)
        if pos is not None:
            hits.append(
                (dist, pos, normal, mats[index])
                if with_normal
                else (dist, pos, mats[index])
            )
    return min(hits, key=lambda item: item[0], default=None)


def layer_sampler(layer):
    trees = []
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH' or root_object(obj).get('layer') != layer:
            continue
        obj.data.calc_loop_triangles()
        trees.append(
            BVHTree.FromPolygons(
                [obj.matrix_world @ v.co for v in obj.data.vertices],
                [tuple(t.vertices) for t in obj.data.loop_triangles],
                all_triangles=True,
            )
        )

    def sample(x, y):
        hits = [
            tree.ray_cast(Vector((x, y, 100)), Vector((0, 0, -1)), 200)[0]
            for tree in trees
        ]
        return max((hit.z for hit in hits if hit is not None), default=None)

    return sample


def load_gltf_objects(path, predicate):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    bpy.context.view_layer.update()
    return [obj for obj in bpy.context.scene.objects if predicate(obj)]
