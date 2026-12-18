"""Blender material nodes and face UVs shared by Cycles and the embedded GLB."""

import bpy
from surfaces import BASE, COPPER, DIR, SPECS


def install(materials):
    for key in SPECS:
        mat = bpy.data.materials.new(key)
        mat.use_nodes = True
        mat.diffuse_color = (0.235, 0.355, 0.37, 1) if key == COPPER else (0.65, 0.58, 0.5, 1)
        mat["source"] = "RuLive / 4178 / procedural / see phase-3a/README.md"
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        shader = nodes.get("Principled BSDF")

        def image_node(role, y, key=key, nodes=nodes):
            file = DIR / (key + "_" + role + (".jpg" if role == "base" else ".png"))
            image = bpy.data.images.load(str(file))
            if role != "base":
                image.colorspace_settings.name = "Non-Color"
            image.pack()
            tex = nodes.new("ShaderNodeTexImage")
            tex.image = image
            tex.extension = "REPEAT"
            tex.location = (-1050, y)
            return tex.outputs["Color"]

        links.new(image_node("base", 400), shader.inputs["Base Color"])
        sep = nodes.new("ShaderNodeSeparateColor")
        sep.location = (-570, 40)
        links.new(image_node("mr", 40), sep.inputs[0])
        links.new(sep.outputs[1], shader.inputs["Roughness"])
        links.new(sep.outputs[2], shader.inputs["Metallic"])
        bump = nodes.new("ShaderNodeNormalMap")
        bump.location = (-570, -370)
        links.new(image_node("normal", -365), bump.inputs["Color"])
        links.new(bump.outputs["Normal"], shader.inputs["Normal"])
        materials[key] = mat


def coordinates(mesh, points, c, s):
    # Per-loop UVs in the local street frame. Horizontal seams stay level across
    # mesh boundaries and the offset jambs. Z is absolute, independent of the slope.
    uv = mesh.uv_layers.new(name="Metres").data

    def street(i):
        x, y, z = points[i]
        return (c * (x - 65) - s * (y + 4), s * (x - 65) + c * (y + 4), z + 35)

    for face in mesh.polygons:
        key = mesh.materials[face.material_index].name
        if key not in SPECS:
            continue
        w, h, nx, ny = SPECS[key]
        dx, dy, dz = face.normal
        nu, nv = c * dx - s * dy, s * dx + c * dy
        for k in face.loop_indices:
            u, v, z = street(mesh.loops[k].vertex_index)
            if abs(dz) > 0.5:  # Head and underside of the projecting surround
                a, b = u - 50.64, v + 4.68
            else:
                # Unfold the two principal facades at the street corner.
                if abs(nu) > abs(nv):
                    a = v + 4.68 if nu > 0 else -v
                else:
                    a = u - 50.64 if nv < 0 else -u
                b = z - BASE
            uv[k].uv = (a / (w * nx), b / (h * ny))


# Visible finishes estimated from the B1, K1, K4, K5 and G1 plates.
JOINERY = {
    "B_Silver": "c4c7c8",
    "B_Cap": "d6d8d8",
    "B_Gasket": "30383c",
    "B_ResidentialGlass": "536e7a",
    "B_ShopGlass": "94adb1",
    "B_Door": "e8e9e4",
    "B_CinemaRed": "a63431",
    "B_Spandrel": "657680",
    "B_Shadow": "253036",
    "B_Blind": "a3a19a",
    "B_Linen": "ccc7ba",
    "B_ShadeEdge": "777873",
    "B_Plaster": "d0be9e",
    "B_Lamp": "fff8dc",
    "B_Lounge": "494744",
    "B_Wall": "967d61",
    "B_Warm": "ddbb8c",
}
GLASS = {"B_ResidentialGlass": 0.34, "B_ShopGlass": 0.19}


def finish(key, mat, p):
    if key in GLASS:
        mat.surface_render_method = "BLENDED"
        p.inputs["Alpha"].default_value = GLASS[key]
        p.inputs["Roughness"].default_value = 0.12 if key == "B_ResidentialGlass" else 0.085
    elif key in ("B_Silver", "B_Cap", "B_Spandrel"):
        p.inputs["Metallic"].default_value = 0.61 if key != "B_Spandrel" else 0.31
        p.inputs["Roughness"].default_value = {"B_Silver": 0.34, "B_Cap": 0.29, "B_Spandrel": 0.46}[
            key
        ]
    elif key in ("B_Door", "B_Gasket"):
        p.inputs["Roughness"].default_value = 0.49
    elif key in (
        "B_Lamp",
        "B_Blind",
        "B_Linen",
        "B_ShadeEdge",
        "B_CinemaRed",
        "B_Plaster",
        "B_Lounge",
        "B_Wall",
        "B_Shadow",
    ):
        # Soft indirect fill behind single-pane glazing and beneath deep overhangs.
        p.inputs["Emission Color"].default_value = p.inputs["Base Color"].default_value[:]
        p.inputs["Emission Strength"].default_value = 2.4 if key == "B_Lamp" else 0.28
    elif key == "B_Warm":
        p.inputs["Emission Color"].default_value = (0.77, 0.5, 0.255, 1)
        p.inputs["Emission Strength"].default_value = 0.42


def cycles_glass(materials, world):
    # The portable GLB uses alpha blending. In Blender trace the reflected
    # scene, retaining clear transmission through single surface glazing.
    for key in GLASS:
        shop = key == "B_ShopGlass"
        tree = materials[key].node_tree
        nodes, link = tree.nodes, tree.links.new
        spec = nodes["Principled BSDF"]
        spec.location = (-480, 40)
        spec.inputs["Base Color"].default_value = (0.73, 0.84, 0.91, 1)
        spec.inputs["Alpha"].default_value = 1
        spec.inputs["Metallic"].default_value = 1
        spec.inputs["Roughness"].default_value = 0.055 if shop else 0.083
        through = nodes.new("ShaderNodeBsdfTransparent")
        through.location = (-445, 230)
        through.inputs[0].default_value = (0.87, 0.925, 0.93, 1) if shop else (0.68, 0.795, 0.845, 1)
        fresnel = nodes.new("ShaderNodeFresnel")
        fresnel.location = (-440, 460)
        fresnel.inputs["IOR"].default_value = 1.82 if shop else 2.15
        mix = nodes.new("ShaderNodeMixShader")
        mix.location = (-108, 240)
        link(fresnel.outputs[0], mix.inputs[0])
        link(through.outputs[0], mix.inputs[1])
        link(spec.outputs[0], mix.inputs[2])
        link(mix.outputs[0], nodes["Material Output"].inputs[0])
    # A cooler sky in glossy rays only. Preserve existing diffuse lighting.
    nodes, link = world.node_tree.nodes, world.node_tree.links.new
    light = nodes.new("ShaderNodeLightPath")
    light.location = (-850, 620)
    tex = nodes.new("ShaderNodeTexCoord")
    tex.location = (-1040, 0)
    axis = nodes.new("ShaderNodeSeparateXYZ")
    axis.location = (-820, 0)
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-616, 35)
    ramp.color_ramp.elements[0].color = (0.96, 1.04, 1.13, 1)
    ramp.color_ramp.elements[1].position = 0.48
    ramp.color_ramp.elements[1].color = (0.29, 0.59, 0.94, 1)
    mix = nodes.new("ShaderNodeMixRGB")
    mix.location = (-270, 156)
    bg = nodes["Background"]
    mix.inputs[1].default_value = bg.inputs[0].default_value[:]
    link(light.outputs["Is Glossy Ray"], mix.inputs[0])
    link(tex.outputs["Generated"], axis.inputs[0])
    link(axis.outputs["Z"], ramp.inputs[0])
    link(ramp.outputs[0], mix.inputs[2])
    link(mix.outputs[0], bg.inputs[0])
