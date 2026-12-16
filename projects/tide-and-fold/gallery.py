"""Gallery lighting for the exported, checked STL meshes. Units converted from mm to metres."""

import bpy, sys
from pathlib import Path
from math import sin, cos, radians, pi
from mathutils import Vector as V

root = Path(__file__).absolute().parent
cache = root / "build"


def shade(tag, rgb, rough=0.52, metal=0.0, scale=0, dist=0, strength=0.16, vein=None):
    m = bpy.data.materials.new(tag)
    shader = m.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = rough
    shader.inputs["Metallic"].default_value = metal
    if scale:
        nodes = m.node_tree.nodes
        link = m.node_tree.links.new
        tex = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 4.5
        noise.inputs["Roughness"].default_value = 0.65
        link(tex.outputs["Object"], noise.inputs["Vector"])
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = dist
        link(noise.outputs["Fac"], bump.inputs["Height"])
        link(bump.outputs["Normal"], shader.inputs["Normal"])
        if vein:
            smoke = nodes.new("ShaderNodeTexNoise")
            smoke.inputs["Scale"].default_value = 19
            smoke.inputs["Detail"].default_value = 5.8
            smoke.inputs["Distortion"].default_value = 1.6
            link(tex.outputs["Object"], smoke.inputs["Vector"])
            ramp = nodes.new("ShaderNodeValToRGB")
            ramp.color_ramp.elements[0].position = 0.243
            ramp.color_ramp.elements[0].color = (*vein, 1)
            ramp.color_ramp.elements[1].position = 0.71
            ramp.color_ramp.elements[1].color = (*rgb, 1)
            link(smoke.outputs["Fac"], ramp.inputs["Fac"])
            link(ramp.outputs["Color"], shader.inputs["Base Color"])
    return m


def addbox(tag, center, size, m, bevel=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    ob = bpy.context.object
    ob.name = tag
    ob.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.data.materials.append(m)
    if bevel:
        b = ob.modifiers.new("Radius", "BEVEL")
        b.width = bevel
        b.segments = 4
        b.harden_normals = True
    return ob


def area(label, pos, aim, power, w, h, col):
    l = bpy.data.lights.new(label, "AREA")
    l.energy = power
    l.shape = "RECTANGLE"
    l.size = w
    l.size_y = h
    l.color = col
    ob = bpy.data.objects.new(label, l)
    bpy.context.collection.objects.link(ob)
    ob.location = pos
    ob.rotation_euler = (V(aim) - V(pos)).to_track_quat("-Z", "Y").to_euler()
    return ob


def render(name, preview):
    tide = name == "Tide"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 4
    sc.cycles.use_denoising = True
    sc.cycles.samples = 6 if preview else 32
    sc.cycles.max_bounces = 5
    sc.cycles.adaptive_threshold = 0.026
    sc.cycles.sample_clamp_indirect = 4
    sc.render.resolution_x = 1440
    sc.render.resolution_y = 1560
    sc.render.resolution_percentage = 33 if preview else 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.compression = 28
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.72 if tide else -0.45
    sc.world = bpy.data.worlds.new("Studio fill")
    b = sc.world.node_tree.nodes.get("Background")
    b.inputs[0].default_value = (0.81, 0.88, 0.99, 1)
    b.inputs[1].default_value = 0.11 if tide else 0.23
    bpy.ops.wm.stl_import(
        filepath=str(cache / (name + ".stl")),
        global_scale=0.001,
        forward_axis="Y",
        up_axis="Z",
    )
    obj = bpy.context.object
    obj.name = name
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for p in obj.data.polygons:
        p.use_smooth = True
    assert 0.23 < obj.dimensions.z < 0.36 and 0.23 < obj.dimensions.x < 0.36
    height = obj.dimensions.z
    obj.location.z = -min(v.co.z for v in obj.data.vertices)
    assert 0 < obj.location.z < 0.2
    print(name, len(obj.data.polygons), list(obj.dimensions), flush=True)
    if tide:
        stone = shade(
            "Ivory limestone",
            (0.84, 0.753, 0.62),
            0.44,
            0,
            810,
            0.00048,
            0.29,
            (0.572, 0.508, 0.42),
        )
        wall = shade(
            "Ink",
            (0.047, 0.063, 0.078),
            0.83,
            0,
            135,
            0.001,
            0.12,
            (0.035, 0.051, 0.06),
        )
        podium = shade(
            "Slate",
            (0.055, 0.067, 0.071),
            0.56,
            0.09,
            320,
            0.00101,
            0.53,
            (0.025, 0.032, 0.029),
        )
    else:
        stone = shade(
            "Brown bronze",
            (0.425, 0.208, 0.072),
            0.291,
            0.87,
            437,
            0.000174,
            0.233,
            (0.133, 0.075, 0.039),
        )
        wall = shade(
            "Warm plaster",
            (0.583, 0.52, 0.444),
            0.89,
            0,
            198,
            0.001,
            0.15,
            (0.477, 0.429, 0.375),
        )
        podium = shade(
            "Sandstone",
            (0.625, 0.553, 0.455),
            0.51,
            0.02,
            435,
            0.00061,
            0.5,
            (0.425, 0.385, 0.335),
        )
    obj.data.materials.append(stone)
    addbox("Gallery wall", (0, 0.618, 0.137), (7, 0.025, 5), wall)
    addbox("Plinth", (0, 0, -0.196), (0.414, 0.337, 0.392), podium, 0.0015)
    aim = (0, 0, 0.155)
    area(
        "North",
        (-0.48, -0.38, 0.69),
        aim,
        8.5 if tide else 10,
        0.39,
        0.69,
        (1, 0.897, 0.77),
    )
    area(
        "Edge",
        (0.354, 0.332, 0.47),
        aim,
        8.7 if tide else 9.5,
        0.127,
        0.53,
        (0.94, 0.974, 1),
    )
    area(
        "Trace",
        (0.631, -0.164, 0.286),
        aim,
        1.22 if tide else 3.4,
        0.15,
        0.57,
        (0.83, 0.913, 1),
    )
    area(
        "Window",
        (-0.58, 0.15, 0.86),
        (-0.17, 0.71, 0.29),
        2.52 if tide else 9,
        0.488,
        0.313,
        (1, 0.965, 0.889),
    )
    if not tide:
        area(
            "Vertical card",
            (-0.44, -0.16, 0.124),
            aim,
            1.8,
            0.046,
            0.64,
            (1, 0.934, 0.86),
        )
    camera = bpy.data.cameras.new("105 mm")
    camera.lens = 97
    camera.sensor_width = 36
    ob = bpy.data.objects.new("Object view", camera)
    bpy.context.collection.objects.link(ob)
    sc.camera = ob
    pos = (0.451, -1.092, 0.372) if tide else (-0.472, -1.153, 0.405)
    target = V((0, 0, 0.45 * height))
    ob.location = pos
    ob.rotation_euler = (target - V(pos)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = str(
        cache / (name + ("-preview" if preview else "-gallery") + ".png")
    )
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    for name in ["Tide", "Fold"]:
        render(name, "--preview" in sys.argv)
