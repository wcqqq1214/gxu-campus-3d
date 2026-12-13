"""Restore the generated base palette in an existing editable scene."""

import bpy


def base_texture(mat):
    """File behind the Base Color image node, if the material has one."""
    shader = mat.node_tree.nodes['Principled BSDF']
    for link in shader.inputs['Base Color'].links:
        node = link.from_node
        if node.type == 'TEX_IMAGE' and node.image is not None:
            return node.image.filepath
    return None


def material_records(materials):
    """Capture generated finishes before opening the retained editable scene."""
    return [
        (
            m.name,
            tuple(m.diffuse_color),
            m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value,
            m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value,
            base_texture(m),
        )
        for m in materials
    ]


def restore_materials(records):
    """Reuse retained materials and recreate unsaved generated ones, with textures."""
    materials = []
    for name, color, rough, metal, texture in records:
        mat = bpy.data.materials.get(name)
        if mat is None:
            # Unused generated palette entries are not retained in a saved blend.
            mat = bpy.data.materials.new(name)
            mat.use_nodes = True
            mat.diffuse_color = color
            bs = mat.node_tree.nodes.get('Principled BSDF')
            bs.inputs['Base Color'].default_value = color
            bs.inputs['Roughness'].default_value = rough
            bs.inputs['Metallic'].default_value = metal
        if texture is not None and base_texture(mat) is None:
            # A retained material from an earlier worker can lack the generated
            # texture; repair it instead of leaving the source and GLB divergent.
            bs = mat.node_tree.nodes['Principled BSDF']
            tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
            tex.image = bpy.data.images.load(texture, check_existing=True)
            tex.image.pack()
            mat.node_tree.links.new(tex.outputs['Color'], bs.inputs['Base Color'])
        materials.append(mat)
    return materials
