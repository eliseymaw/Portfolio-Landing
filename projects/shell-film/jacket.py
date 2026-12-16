"""Shell 07. An original garment study built from parametric panels, tape and piping."""

import sys
import os
from pathlib import Path
from math import *
import bpy
import bmesh
from mathutils import Vector

project = Path(__file__).resolve().parent
cache = project / "build"
cache.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "Shell 07"
sc.render.engine = "CYCLES"
sc.cycles.samples = 6
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 1
sc.render.threads_mode = "FIXED"
sc.render.threads = 4
sc.render.use_persistent_data = True
sc.render.resolution_x = 1024
sc.render.resolution_y = 1024
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"
sc.render.film_transparent = True
sc.render.image_settings.compression = 28
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.25
sc.render.fps = 30
scene_objects = []
V = Vector
paints = {}
palettes = {
    "Jet": [
        (0.027, 0.034, 0.045),
        (0.012, 0.017, 0.024),
        (0.036, 0.044, 0.055),
        (0.95, 0.118, 0.007),
    ],
    "Flame": [
        (0.92, 0.087, 0.013),
        (0.602, 0.039, 0.006),
        (0.99, 0.158, 0.016),
        (0.98, 0.624, 0.047),
    ],
    "Cobalt": [
        (0.014, 0.054, 0.612),
        (0.009, 0.021, 0.291),
        (0.026, 0.097, 0.823),
        (0.41, 0.967, 0.044),
    ],
}


def material(name, color, rough=0.52, metal=0, fabric=False):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    t = m.node_tree
    b = t.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if fabric:
        b.inputs["Sheen Weight"].default_value = 0.123
        b.inputs["Coat Weight"].default_value = 0.031
        b.inputs["Specular IOR Level"].default_value = 0.32
        b.inputs["Coat Roughness"].default_value = 0.405
        uv = t.nodes.new("ShaderNodeTexCoord")
        uv.location = (-1050, 0)
        noise = t.nodes.new("ShaderNodeTexNoise")
        noise.location = (-820, 0)
        noise.inputs["Scale"].default_value = 621
        noise.inputs["Detail"].default_value = 1.6
        noise.inputs["Roughness"].default_value = 0.6
        t.links.new(uv.outputs["Object"], noise.inputs["Vector"])
        bumpy = t.nodes.new("ShaderNodeBump")
        bumpy.location = (-340, -50)
        bumpy.inputs["Strength"].default_value = 0.17
        bumpy.inputs["Distance"].default_value = 0.00069
        t.links.new(noise.outputs["Fac"], bumpy.inputs["Height"])
        t.links.new(bumpy.outputs["Normal"], b.inputs["Normal"])
    paints[name] = m
    return m


for i, name in enumerate(("Shell", "Guard", "Panel", "Signal")):
    material(name, palettes["Jet"][i], 0.589 if i < 3 else 0.34, fabric=i != 3)
material("Tape", (0.005, 0.007, 0.010), 0.61)
material("Lining", (0.012, 0.014, 0.017), 0.75)
material("Metal", (0.085, 0.096, 0.105), 0.33, 0.79)
material("Reflect", (0.712, 0.74, 0.698), 0.35, 0.2)
material("Stitch", (0.132, 0.14, 0.154), 0.63)


def dye(code):
    for name, color in zip(("Shell", "Guard", "Panel", "Signal"), palettes[code]):
        m = paints[name]
        m.diffuse_color = (*color, 1)
        m.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (
            *color,
            1,
        )


def mesh(name, verts, faces, mat, ids=None, smooth=True, closed=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    if isinstance(mat, str):
        mat = [mat]
    for m in mat:
        data.materials.append(paints[m])
    for i, p in enumerate(data.polygons):
        p.use_smooth = smooth
        if ids is not None:
            p.material_index = ids[i]
    if closed:
        bm = bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(data)
        bm.free()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    scene_objects.append(obj)
    return obj


def surface(name, fun, mat, nu=96, nv=92, matfun=None, loop=True, reverse=False):
    verts = []
    faces = []
    ids = []
    w = nu if loop else nu + 1
    for j in range(nv + 1):
        for i in range(w):
            verts.append(tuple(fun(i / nu, j / nv)))
    for j in range(nv):
        for i in range(nu):
            a = j * w + i
            b = j * w + (i + 1) % w
            faces.append((a, b, b + w, a + w) if not reverse else (a, a + w, b + w, b))
            if matfun is not None:
                ids.append(matfun((i + 0.5) / nu, (j + 0.5) / nv))
    return mesh(name, verts, faces, mat, ids if matfun else None)


def cord(name, points, r, mat="Tape", res=2, loop=False):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions = "3D"
    c.resolution_u = 1
    c.bevel_depth = r
    c.bevel_resolution = res
    c.use_fill_caps = True
    line = c.splines.new("POLY")
    line.points.add(len(points) - 1)
    for p, v in zip(line.points, points):
        p.co = (*v[:3], 1)
        if len(v) == 4:
            p.radius = v[3]
    line.use_cyclic_u = loop
    c.materials.append(paints[mat])
    ob = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(ob)
    scene_objects.append(ob)
    return ob


def box(name, p, sz, mat="Tape", r=0, angles=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p)
    ob = bpy.context.object
    ob.name = name
    ob.dimensions = sz
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    ob.rotation_euler = angles
    ob.data.materials.append(paints[mat])
    scene_objects.append(ob)
    if r:
        m = ob.modifiers.new("Rolled edge", "BEVEL")
        m.width = r
        m.segments = 3
    return ob


def sat(t):
    return max(0, min(1, t))


def smooth(t):
    t = sat(t)
    return t * t * (3 - 2 * t)


def sstep(a, b, x):
    return smooth((x - a) / (b - a))


def mix(a, b, t):
    return a + (b - a) * t


def curve(seq, t):
    for (x, a), (y, b) in zip(seq, seq[1:]):
        if t <= y:
            return mix(a, b, smooth((t - x) / (y - x)))
    return seq[-1][1]


def power(x, q):
    return abs(x) ** q * copysign(1, x)


def gp(x, s):
    return exp(-0.5 * (x / s) ** 2)


def crease(x, w):
    return (
        gp(x, w) - 0.64 * gp(x - 1.6 * w, w * 0.68) - 0.28 * gp(x + 1.4 * w, w * 0.74)
    )


def lin(n):
    return [j / n for j in range(n + 1)]


def torso(u, t, offset=0):
    a = 2 * pi * u
    si, co = sin(a), cos(a)
    k = abs(si)
    side = copysign(1, si)
    # Dropped hem, ease at the side and tapered shoulder line.
    width = curve(
        [
            (0, 0.277),
            (0.057, 0.28),
            (0.129, 0.297),
            (0.325, 0.29),
            (0.59, 0.295),
            (0.761, 0.301),
            (0.866, 0.291),
            (0.925, 0.252),
            (1, 0.123),
        ],
        t,
    )
    depth = curve(
        [
            (0, 0.135),
            (0.057, 0.136),
            (0.126, 0.152),
            (0.298, 0.144),
            (0.635, 0.155),
            (0.817, 0.151),
            (0.90, 0.134),
            (1, 0.108),
        ],
        t,
    )
    x = power(si, 0.89) * width
    z = (
        0.024
        + 0.695 * t
        + 0.017 * co * (1 - t) ** 4
        - 0.027 * (k**1.5) * t**7
        + 0.006 * sin(4 * a + 11 * t) * (1 - t) ** 4
    )
    z -= 0.034 * max(0, co) * t**5
    # Folds follow the drape from the shoulders and compress above the hem.
    h = 0.0053 * sin(13 * a + 0.77 * sin(7 * t) + 2 * t) * (0.68 + 0.35 * sin(5 * t))
    h += 0.0043 * sin(21 * a - 0.95 * sin(8 * t + a) - 3.4 * t)
    h += 0.0018 * sin(41 * a + 0.91 * sin(17 * t) + 1.2 * sin(34 * t + 4 * a))
    h += 0.001 * sin(69 * a + 2.7 * sin(17 * t - 3 * a))
    h += 0.0096 * sin(37 * a + 5.41 * t + sin(54 * t)) * gp(t - 0.102, 0.063)
    h += 0.0044 * sin(76 * a - 4.1 * t) * gp(t - 0.079, 0.058)
    h += 0.0092 * crease(t - 0.14 - 0.105 * k + 0.046 * sin(a * 3 + 2 * t), 0.014)
    h += (
        0.0133
        * crease(t - 0.242 - 0.137 * k - 0.029 * sin(7 * a + 0.29), 0.021)
        * gp(k - 0.62, 0.39)
    )
    h += (
        0.0098
        * crease(t - 0.493 + 0.21 * k + 0.018 * sin(19 * a + t), 0.0095)
        * gp(k - 0.737, 0.305)
    )
    h += (
        0.0147
        * crease(t - 0.552 - 0.267 * k - 0.038 * sin(5 * a + 2.6 * t), 0.023)
        * gp(k - 0.814, 0.275)
    )
    h += (
        0.0133
        * crease(t - 0.739 - 0.18 * k + 0.027 * sin(13 * a), 0.018)
        * gp(k - 0.882, 0.311)
    )
    h += (
        0.0096
        * crease(t - 0.749 + 0.146 * k - 0.045 * sin(a * 4), 0.012)
        * gp(k - 0.78, 0.248)
    )
    h += (
        0.0052
        * crease(t - 0.942 + 0.199 * k + 0.025 * sin(8 * a), 0.018)
        * gp(k - 0.559, 0.322)
    )
    h += (
        0.00052
        * cos(116 * t + 1.77 * sin(14 * a + 0.2) + 4 * sin(22 * t - a))
        * sin(30 * a + t * 3)
    )
    h *= (
        0.54
        * sstep(0.031, 0.102, t)
        * sstep(1.02, 0.918, t)
        * (1 - 0.91 * gp(a if u < 0.5 else a - 2 * pi, 0.137))
    )
    x += si * (h + offset)
    y = -power(co, 0.82) * depth - co * (h + offset) + 0.011 * t
    return (x, y, z)


def body():
    surface("Body", lambda u, t: torso(u, t), "Shell", 208, 185)
    for n, z in [("Lower binding", 0), ("Hem channel", 0.036)]:
        cord(n, [torso(u, z, 0.001) for u in lin(208)[:-1]], 0.0021, "Guard", 2, True)
    surface("Lining", lambda u, v: torso(u, v, -0.019), "Lining", 116, 68, reverse=True)
    surface("Under hem", lambda u, v: torso(u, 0.001, -0.019 * v), "Lining", 100, 3)
    # Front and back yokes.
    for side in (-1, 1):

        def start(u):
            return 0.723 + 0.036 * sin(2.15 * u) - 0.007 * sqrt(u)

        surface(
            "Front storm flap",
            lambda u, v: torso(
                side * (0.010 + u * 0.236), mix(start(u), 1, v), 0.006 * (1 - v) + 0.002
            ),
            "Panel",
            64,
            38,
            loop=False,
            reverse=side < 0,
        )
        for dt, depth, r, material in [
            (0, 0.008, 0.0026, "Guard"),
            (0.009, 0.008, 0.00075, "Shell"),
        ]:
            cord(
                "Welded yoke",
                [
                    torso(side * (0.010 + u * 0.236), start(u) + dt, depth)
                    for u in lin(110)
                ],
                r,
                material,
            )

        # Angled hand pockets with welt binding, hidden zip and bright pull tab.
        def pos(t, w=0, depth=0.009):
            return torso(side * (0.080 + 0.048 * t + w), 0.194 + 0.229 * t, depth)

        surface(
            "Pocket tape",
            lambda u, t: pos((t - 0.05) * 1.1, (u - 0.5) * 0.021, 0.003),
            "Guard",
            8,
            49,
            loop=False,
            reverse=side < 0,
        )
        cord("Pocket mouth", [pos(t, 0, 0.009) for t in lin(74)], 0.0052, "Tape")
        for d in (-1, 1):
            cord(
                "Pocket binding",
                [pos(t, 0.005 * d, 0.008) for t in lin(74)],
                0.00125,
                "Shell",
            )
        x, y, z = pos(0.963, 0, 0.015)
        box(
            "Pocket slider",
            (x, y - 0.003, z),
            (0.011, 0.006, 0.02),
            "Metal",
            0.002,
            (0, 0.416 * side, 0),
        )
        cord(
            "Cord loop",
            [
                (x, y - 0.004, z),
                (x - 0.006 * side, y - 0.013, z - 0.013),
                (x - 0.007 * side, y - 0.015, z - 0.028),
                (x + 0.002 * side, y - 0.014, z - 0.028),
                (x + 0.002 * side, y - 0.012, z - 0.01),
                (x, y - 0.004, z),
            ],
            0.00166,
        )
        box(
            "Zip end",
            (x - 0.004 * side, y - 0.018, z - 0.038),
            (0.009, 0.005, 0.021),
            "Tape",
            0.0015,
            (0, 0.155 * side, 0),
        )
        box(
            "Signal",
            (x - 0.005 * side, y - 0.020, z - 0.046),
            (0.0093, 0.003, 0.006),
            "Signal",
            0.001,
            (0, 0.155 * side, 0),
        )
    surface(
        "Rear storm flap",
        lambda u, v: torso(
            0.245 + 0.51 * u,
            0.698 + 0.302 * v - 0.045 * sin(pi * u) * (1 - v),
            0.005 + 0.006 * (1 - v),
        ),
        "Guard",
        84,
        40,
        loop=False,
    )
    cord(
        "Rear flap seam",
        [torso(0.245 + 0.51 * u, 0.698 - 0.045 * sin(pi * u), 0.011) for u in lin(122)],
        0.0024,
        "Tape",
    )


def sleeve_point(side, u, t, offset=0):
    a = 2 * pi * u
    si = sin(a)
    co = cos(a)
    # Raglan sleeve, bent elbow and gathered elastic cuff.
    xx = 0.111 + 0.41 * t + 0.095 * sin(pi * t) + 0.034 * sin(2 * pi * t) - 0.051 * t**5
    zz = 0.611 - 0.596 * t + 0.021 * sin(pi * t * 1.94)
    xx += 0.032 * sin(pi * t) ** 0.66
    yy = 0.004 - 0.033 * t + 0.035 * sin(1.32 * pi * t)
    dx = (
        0.41
        + 0.095 * pi * cos(pi * t)
        + 0.068 * pi * cos(2 * pi * t)
        - 0.255 * t**4
        + 0.032 * pi * cos(pi * t)
    )
    dz = -0.596 + 0.021 * 1.94 * pi * cos(pi * 1.94 * t)
    mag = sqrt(dx * dx + dz * dz)
    q = curve(
        [
            (0, 0.057),
            (0.10, 0.102),
            (0.221, 0.11),
            (0.423, 0.101),
            (0.55, 0.088),
            (0.7, 0.083),
            (0.846, 0.077),
            (0.913, 0.076),
            (0.948, 0.055),
            (1, 0.052),
        ],
        t,
    )
    h = 0.0039 * sin(11 * a + 0.85 * sin(5.5 * t) + t * 7 + 0.9 * side) + 0.00158 * cos(
        23 * a + 2 * sin(17 * t - 4 * a)
    )
    h += 0.0081 * sin(17 * a + 2.1 * sin(22 * t + 0.33 * side)) * gp(t - 0.904, 0.083)
    h += 0.004 * sin(41 * a + 1.5 * sin(19 * t - 5 * a)) * gp(t - 0.889, 0.088)
    for b, k, w, c, phase in [
        (0.229, 0.072, 0.020, 0.008, 1),
        (0.29, 0.089, 0.014, 0.01, -1.7),
        (0.4, -0.052, 0.014, 0.012, 0.2),
        (0.484, 0.099, 0.022, 0.015, 2.1),
        (0.576, 0.076, 0.019, 0.018, -2.61),
        (0.656, -0.033, 0.014, 0.013, 0.21),
        (0.785, 0.055, 0.018, 0.012, 0.73),
        (0.846, -0.029, 0.016, 0.009, -0.3),
        (0.901, 0.025, 0.009, 0.005, 1.3),
    ]:
        h += (
            c
            * crease(
                t - b - k * sin(a + phase) - 0.012 * cos(4 * a + phase + side * 0.6), w
            )
            * (0.63 + 0.36 * cos(a + phase + 0.57 * t))
        )
    h += (
        0.0017
        * sin(107 * t + 1.82 * sin(3 * a + 9 * t) + 1.4 * sin(5 * a + t))
        * cos(4 * a - 0.77 * side)
    )
    h *= 0.62 * sstep(0.024, 0.141, t) * sstep(0.977, 0.922, t)
    w = q * (0.93 + 0.09 * gp(t - 0.136, 0.13)) + h + offset
    return (
        side * (xx - dz / mag * si * w),
        yy - co * w * 1.035,
        zz + dx / mag * si * w,
    )


def arms():
    for s in (-1, 1):

        def a(u, t, off=0):
            return sleeve_point(s, u, t, off)

        surface("Sleeve", lambda u, t: a(u, t), "Shell", 106, 176, reverse=s > 0)
        surface(
            "Cuff",
            lambda u, v: a(u, 0.939 + 0.061 * v, 0.002 + 0.0013 * cos(u * 57 * 2 * pi)),
            "Guard",
            177,
            14,
            reverse=s > 0,
        )
        surface(
            "Wrist lining",
            lambda u, v: a(u, 1 - v * 0.20, -0.007),
            "Lining",
            70,
            14,
            reverse=s < 0,
        )
        surface(
            "Turned cuff",
            lambda u, v: a(u, 1, mix(0.001, -0.007, v)),
            "Guard",
            90,
            3,
            reverse=s > 0,
        )
        for z in [0.94, 0.949, 0.996]:
            cord(
                "Elastic",
                [a(u, z, 0.003) for u in lin(130)[:-1]],
                0.00155,
                "Shell",
                2,
                True,
            )
        for u in [0.108, 0.613]:
            cord(
                "Arm seam",
                [a(u, 0.12 + t * 0.81, 0.0006) for t in lin(180)],
                0.00135,
                "Guard",
            )
        coord = lambda t: 0.249 - 0.177 * t
        cord(
            "Elbow weld",
            [a(u, 0.649 + 0.044 * sin(2 * pi * u), 0.0004) for u in lin(130)],
            0.0017,
            "Guard",
        )
        # A reflective safety strip appears only outside the sleeve.
        surface(
            "Shoulder flash",
            lambda u, t: a(0.062 + 0.117 * u, 0.30 + 0.011 * t + 0.023 * u, 0.0022),
            "Reflect",
            32,
            3,
            loop=False,
            reverse=s > 0,
        )
        if s < 0:
            surface(
                "Arm tab",
                lambda u, t: a(0.011 + 0.073 * u, 0.388 + 0.063 * t + 0.012 * u, 0.005),
                "Tape",
                26,
                15,
                loop=False,
                reverse=s > 0,
            )
            for i in range(3):
                surface(
                    "Signal mark",
                    lambda u, t: a(
                        0.024 + 0.012 * u + 0.017 * i + 0.005 * t,
                        0.404 + 0.031 * t + 0.014 * u,
                        0.007,
                    ),
                    "Signal",
                    6,
                    7,
                    loop=False,
                    reverse=s > 0,
                )
