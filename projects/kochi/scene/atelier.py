"""Procedural interior model. Metres, Z up. All fixtures and materials are original."""

import bpy
import bmesh
from math import *
from mathutils import Vector
from pathlib import Path
from random import Random

root = Path(__file__).resolve().parent
cache = root / "build"
cache.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "Morning light"
sc.render.engine = "CYCLES"
sc.cycles.samples = 48
sc.cycles.max_bounces = 10
sc.cycles.diffuse_bounces = 5
sc.cycles.glossy_bounces = 5
sc.cycles.transparent_max_bounces = 4
sc.cycles.transmission_bounces = 5
sc.cycles.use_denoising = True
sc.cycles.sample_clamp_indirect = 4.5
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.027
sc.render.resolution_x = 2000
sc.render.resolution_y = 1440
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 28
sc.render.threads_mode = "FIXED"
sc.render.threads = 3
sc.render.use_persistent_data = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -1.43
sc.unit_settings.system = "METRIC"
sc.world = bpy.data.worlds.new("Exterior")
sc.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.85, 0.939, 1, 1)
sc.world.node_tree.nodes.get("Background").inputs[1].default_value = 1.36
mats = {}
rnd = Random(84226)
V = Vector


def rgb(col):
    if isinstance(col, str):
        col = col.strip("#")
        return tuple(
            ((int(col[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in [0, 2, 4]
        )
    return col


def shader(tag):
    return mats[tag].node_tree.nodes.get("Principled BSDF")


def mat(tag, col, rough=0.52, metal=0, emit=0, coat=0):
    m = bpy.data.materials.new(tag)
    c = rgb(col)
    m.diffuse_color = (*c, 1)
    mats[tag] = m
    b = shader(tag)
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*c, 1)
        b.inputs["Emission Strength"].default_value = emit
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = rough * 0.55
    return m


def colorize(tag, col):
    c = rgb(col)
    mats[tag].diffuse_color = (*c, 1)
    shader(tag).inputs["Base Color"].default_value = (*c, 1)


def surface_noise(tag, scale, strength, distance, scale_xyz=(1, 1, 1), shade=None):
    nodes = mats[tag].node_tree.nodes
    conn = mats[tag].node_tree.links.new
    uv = nodes.new("ShaderNodeTexCoord")
    uv.location = (-1220, 0)
    mul = nodes.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    mul.location = (-980, 0)
    mul.inputs[1].default_value = scale_xyz
    conn(uv.outputs["Object"], mul.inputs[0])
    t = nodes.new("ShaderNodeTexNoise")
    t.location = (-760, 0)
    t.inputs["Scale"].default_value = scale
    t.inputs["Detail"].default_value = 4.6
    t.inputs["Roughness"].default_value = 0.593
    t.inputs["Distortion"].default_value = 0.21
    conn(mul.outputs[0], t.inputs[0])
    b = nodes.new("ShaderNodeBump")
    b.location = (-299, -90)
    b.inputs["Distance"].default_value = distance
    b.inputs["Strength"].default_value = strength
    conn(t.outputs["Fac"], b.inputs["Height"])
    conn(b.outputs["Normal"], shader(tag).inputs["Normal"])
    if shade:
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.location = (-453, 260)
        ramp.color_ramp.elements[0].position = 0.237
        ramp.color_ramp.elements[0].color = (*rgb(shade[0]), 1)
        ramp.color_ramp.elements[1].position = 0.736
        ramp.color_ramp.elements[1].color = (*rgb(shade[1]), 1)
        conn(t.outputs["Fac"], ramp.inputs[0])
        conn(ramp.outputs[0], shader(tag).inputs["Base Color"])


def stone(tag, base, tones, scale=76):
    # Irregular aggregate in a single terrazzo slab.
    m = mat(tag, base, 0.439)
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    uv = nodes.new("ShaderNodeTexCoord")
    uv.location = (-1320, 0)
    vor = nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-1030, 210)
    vor.inputs["Scale"].default_value = scale
    vor.voronoi_dimensions = "3D"
    link(uv.outputs["Object"], vor.inputs["Vector"])
    separate = nodes.new("ShaderNodeSeparateColor")
    separate.location = (-770, 64)
    link(vor.outputs["Color"], separate.inputs[0])
    mult = nodes.new("ShaderNodeMath")
    mult.operation = "MULTIPLY_ADD"
    mult.inputs[1].default_value = 0.435
    mult.inputs[2].default_value = 0.039
    mult.location = (-555, 0)
    link(separate.outputs[1], mult.inputs[0])
    less = nodes.new("ShaderNodeMath")
    less.operation = "LESS_THAN"
    less.location = (-346, 220)
    link(vor.outputs["Distance"], less.inputs[0])
    link(mult.outputs[0], less.inputs[1])
    pal = nodes.new("ShaderNodeValToRGB")
    pal.location = (-555, 515)
    r = pal.color_ramp
    r.interpolation = "CONSTANT"
    for i, c in enumerate(tones):
        e = (
            r.elements[0]
            if not i
            else r.elements[1]
            if i == 1
            else r.elements.new(i / len(tones))
        )
        e.position = i / len(tones)
        e.color = (*rgb(c), 1)
    link(separate.outputs[0], pal.inputs[0])
    tint = nodes.new("ShaderNodeMixRGB")
    tint.location = (-94, 410)
    tint.inputs[1].default_value = (*rgb(base), 1)
    link(less.outputs[0], tint.inputs[0])
    link(pal.outputs[0], tint.inputs[2])
    link(tint.outputs[0], shader(tag).inputs["Base Color"])
    surface_noise(tag, 422, 0.14, 0.00038)
    return m


# Geometry helpers
def assign(ob, tag):
    if tag:
        ob.data.materials.append(mats[tag])
    return ob


def geometry(name, points, faces, tag, smooth=False, recalc=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.update()
    if recalc:
        bm = bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(data)
        bm.free()
    for f in data.polygons:
        f.use_smooth = smooth
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    return assign(ob, tag)


def bevel(ob, amount, segments=3):
    if not amount:
        return ob
    be = ob.modifiers.new("Machined edge", "BEVEL")
    be.width = amount
    be.segments = segments
    be.harden_normals = True
    wn = ob.modifiers.new("Weighted normals", "WEIGHTED_NORMAL")
    wn.keep_sharp = True
    return ob


def block(name, loc, dimensions, tag, r=0.0, rot=None):
    x, y, z = [v * 0.5 for v in dimensions]
    coords = [
        (-x, -y, -z),
        (x, -y, -z),
        (x, y, -z),
        (-x, y, -z),
        (-x, -y, z),
        (x, -y, z),
        (x, y, z),
        (-x, y, z),
    ]
    faces = [
        (3, 2, 1, 0),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    o = geometry(name, coords, faces, tag)
    o.location = loc
    if rot:
        o.rotation_euler = rot
    return bevel(o, r, 3)


def cyl(name, loc, r, h, tag, edge=0, axis="z", n=48):
    vs = []
    fs = []
    for z in (-h * 0.5, h * 0.5):
        for i in range(n):
            a = 2 * pi * i / n
            vs.append((r * cos(a), r * sin(a), z))
    for i in range(n):
        j = (i + 1) % n
        fs.append((i, j, n + j, n + i))
    fs.append(tuple(reversed(range(n))))
    fs.append(tuple(range(n, n * 2)))
    o = geometry(name, vs, fs, tag)
    for p in list(o.data.polygons)[:-2]:
        p.use_smooth = True
    o.location = loc
    if axis == "y":
        o.rotation_euler[0] = pi / 2
    if axis == "x":
        o.rotation_euler[1] = pi / 2
    return bevel(o, edge)


def tube(name, coords, r, tag, closed=False, res=4):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions = "3D"
    c.resolution_u = 1
    c.bevel_depth = r
    c.bevel_resolution = res
    c.use_fill_caps = True
    s = c.splines.new("POLY")
    s.points.add(len(coords) - 1)
    for p, xyz in zip(s.points, coords):
        p.co = (*xyz[:3], 1)
        if len(xyz) == 4:
            p.radius = xyz[3]
    s.use_cyclic_u = closed
    ob = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(ob)
    return assign(ob, tag)


def rounded(w, d, r, n=10):
    pts = []
    r = min(w * 0.4999, d * 0.4999, r)
    for i, (sx, sy) in enumerate([(1, 1), (-1, 1), (-1, -1), (1, -1)]):
        for j in range(n + 1):
            a = (i + j / n) * pi * 0.5
            pts.append(
                ((w * 0.5 - r) * sx + r * cos(a), (d * 0.5 - r) * sy + r * sin(a))
            )
    return pts


def volume(name, loc, w, d, h, r, tag, edge=0.002, plane="xy", n=10):
    def orient(a, b, c):
        if plane == "xy":
            return (a, b, c)
        if plane == "xz":
            return (a, -c, b)
        return (c, a, b)

    poly = rounded(w, d, r, n)
    vs = []
    fs = []
    for z in [-h * 0.5, h * 0.5]:
        vs.extend([orient(a, b, z) for a, b in poly])
    size = len(poly)
    fs.append(tuple(reversed(range(size))))
    fs.append(tuple(range(size, size * 2)))
    for i in range(size):
        j = (i + 1) % size
        fs.append((i, j, size + j, size + i))
    obj = geometry(name, vs, fs, tag)
    for p in list(obj.data.polygons)[2:]:
        p.use_smooth = True
    obj.location = loc
    return bevel(obj, edge)


def ringed(name, loc, profile, tag, cap=True):
    points = []
    faces = []
    for k, item in enumerate(profile):
        z, w, h, r, dy = item
        ring = rounded(w, h, r, 16)
        n = len(ring)
        points.extend([(x, y + dy, z) for x, y in ring])
        if k:
            for i in range(n):
                j = (i + 1) % n
                a = (k - 1) * n
                faces.append((a + i, a + j, a + j + n, a + i + n))
    if cap:
        faces.append(tuple(reversed(range(n))))
        faces.append(tuple(range(len(points) - n, len(points))))
    ob = geometry(name, points, faces, tag, True, True)
    ob.location = loc
    return ob


def bulb(name, loc, target, watts, wh, col=(1, 1, 1), shape="RECTANGLE"):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = watts
    data.color = col
    data.shape = shape
    data.size = wh[0]
    if shape == "RECTANGLE":
        data.size_y = wh[1]
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler()
    if name in (
        "Bounce",
        "Ceiling bounce",
        "Daylight",
        "Mirror top glow",
        "Mirror halo",
    ):
        ob.visible_glossy = False
    return ob
