"""Cassis. Original culinary still life. All curves, textures and meshes are generated here.
Scene distances use centimetres. Run in a new bpy process, not in an open project.
"""

import sys
import time
from math import cos, exp, pi, radians, sin, tau
from pathlib import Path
from random import Random

import bpy
from mathutils import Vector as V

HERE = Path(__file__).absolute().parent
OUT = HERE / "build"
OUT.mkdir(exist_ok=True)
ran = Random(17017)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "Cassis — a small dessert"
sc.render.engine = "CYCLES"
sc.render.threads_mode = "FIXED"
sc.render.threads = 5
sc.render.use_persistent_data = True
sc.cycles.max_bounces = 5
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 3
sc.cycles.transmission_bounces = 2
sc.cycles.use_denoising = True
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.055
sc.cycles.adaptive_min_samples = 3
sc.cycles.sample_clamp_indirect = 3.0
sc.cycles.seed = 91
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.render.image_settings.compression = 22
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = -0.52
sc.unit_settings.system = "METRIC"
sc.unit_settings.scale_length = 0.01
sc.world = bpy.data.worlds.new("Studio sky")
sky = sc.world.node_tree.nodes.get("Background")
sky.inputs[0].default_value = (0.85, 0.89, 1, 1)
sky.inputs[1].default_value = 0.21
mats = {}


def rgb(x):
    return (*(((int(x[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4)), 1.0)


def mat(n, c, rough=0.38, coat=0, metal=0, sss=0, scale=0.12):
    m = mats[n] = bpy.data.materials.new(n)
    m.diffuse_color = rgb(c)
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = rgb(c)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = rough * 0.55
    p.inputs["IOR"].default_value = 1.42
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Scale"].default_value = scale
        p.inputs["Subsurface Radius"].default_value = (1, 0.55, 0.3)
    return m


def noise(n, sz, bump, colors=None, cut=(0.27, 0.73), stretch=(1, 1, 1), strength=0.38):
    m = mats[n]
    nt = m.node_tree
    nodes = nt.nodes
    add = nodes.new
    link = nt.links.new
    p = nodes["Principled BSDF"]
    uv = add("ShaderNodeTexCoord")
    uv.location = (-1140, -10)
    mul = add("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = stretch
    mul.location = (-925, -15)
    link(uv.outputs["Object"], mul.inputs[0])
    t = add("ShaderNodeTexNoise")
    t.location = (-715, -15)
    t.inputs["Scale"].default_value = sz
    t.inputs["Detail"].default_value = 3.5
    t.inputs["Roughness"].default_value = 0.66
    link(mul.outputs[0], t.inputs[0])
    if colors:
        cr = add("ShaderNodeValToRGB")
        cr.location = (-380, 365)
        for e, c, u in zip(cr.color_ramp.elements, colors, cut):
            e.color = rgb(c)
            e.position = u
        link(t.outputs[0], cr.inputs[0])
        link(cr.outputs[0], p.inputs["Base Color"])
    if bump:
        b = add("ShaderNodeBump")
        b.location = (-315, -155)
        b.inputs["Distance"].default_value = bump
        b.inputs["Strength"].default_value = strength
        link(t.outputs[0], b.inputs["Height"])
        link(b.outputs[0], p.inputs["Normal"])


def mesh(n, v, f, ma, sm=True):
    m = bpy.data.meshes.new(n)
    m.from_pydata(v, [], f)
    m.update()
    if ma:
        m.materials.append(mats[ma])
    if sm:
        m.polygons.foreach_set("use_smooth", [True] * len(f))
    o = bpy.data.objects.new(n, m)
    sc.collection.objects.link(o)
    return o


def lathe(n, rz, m, wrinkle=None, N=170):
    v = []
    f = []
    for j, (r, z) in enumerate(rz):
        for i in range(N):
            t = tau * i / N
            ri, zi = (r, z) if not wrinkle else wrinkle(t, r, z, j)
            v.append((ri * cos(t), ri * sin(t), zi))
        if j == 0:
            continue
        for i in range(N):
            a = (j - 1) * N + i
            b = (j - 1) * N + (i + 1) % N
            f.append((a, b, b + N, a + N))
    f += [tuple(reversed(range(N))), tuple(range(len(v) - N, len(v)))]
    return mesh(n, v, f, m)


def curve(n, v, r, m):
    c = bpy.data.curves.new(n, "CURVE")
    c.dimensions = "3D"
    c.resolution_u = 4
    c.bevel_depth = r
    c.bevel_resolution = 2
    sp = c.splines.new("POLY")
    sp.points.add(len(v) - 1)
    for p, x in zip(sp.points, v):
        p.co = (*x[:3], 1)
        p.radius = x[3] if len(x) > 3 else 1
    c.materials.append(mats[m])
    o = bpy.data.objects.new(n, c)
    sc.collection.objects.link(o)
    return o


base = {}


def ball(n, loc, r, m="Pulp", rot=None, sides=16):
    key = (sides, m)
    if key not in base:
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=sides, ring_count=max(5, sides // 2), radius=1
        )
        o = bpy.context.object
        o.data.materials.append(mats[m])
        base[key] = o.data
        for p in o.data.polygons:
            p.use_smooth = True
    else:
        o = bpy.data.objects.new(n, base[key])
        sc.collection.objects.link(o)
    o.name = n
    o.location = loc
    o.scale = (r, r, r) if isinstance(r, (int, float)) else r
    if rot is not None:
        o.rotation_euler = rot
    return o


def grid(n, fun, nx, ny, m):
    v = [tuple(fun(i / nx, j / ny)) for j in range(ny + 1) for i in range(nx + 1)]
    f = [
        (a, a + 1, a + nx + 2, a + nx + 1)
        for j in range(ny)
        for i in range(nx)
        for a in [j * (nx + 1) + i]
    ]
    return mesh(n, v, f, m)


def table():
    mat("Basalt", "453b34", 0.67)
    noise("Basalt", 0.28, 0.13, ("221C1C", "655750"), (0.22, 0.80), (1, 3.8, 1))
    mesh(
        "Table",
        [(-80, -80, -0.001), (80, -80, -0.001), (80, 80, -0.001), (-80, 80, -0.001)],
        [(0, 1, 2, 3)],
        "Basalt",
        False,
    )
    mat("Linen", "b9aa91", 0.87)
    noise("Linen", 19, 0.022, ("715B40", "BFAA88"), (0.18, 0.85), (1, 0.48, 1))

    def cloth(u, v):
        x = u * 18 - 28.45
        y = v * 58 - 29
        return (
            x * 0.91 + y * 0.414,
            -x * 0.414 + y * 0.91,
            0.42
            + 0.27 * sin(x * 2 + 0.3 * cos(y))
            + 0.079 * cos(x * 3 + y * 0.88)
            + 0.054 * sin(x * 5 + 0.68 * y),
        )

    grid("Linen outside the plate", cloth, 112, 150, "Linen")
    mat("Ceramic", "253732", 0.30, 0.26)
    noise("Ceramic", 2.4, 0.039, ("16302e", "3a5047"), (0.28, 0.71))
    mat("Bronze", "a26b3e", 0.31, 0.1, 0.76)
    mat("Gilt", "D7aa65", 0.21, 0.23, 0.91)

    def fired(t, r, z, k):
        return (
            r + 0.016 * sin(5 * t + r) + 0.012 * sin(9 * t + 1.4) if r > 0.1 else r,
            z + (0.024 * sin(4 * t) + 0.014 * cos(7 * t + 1)) * min(1, r / 9) ** 3,
        )

    rz = [
        (0.01, 0.085),
        (5.0, 0.085),
        (5.25, 0.04),
        (5.4, 0.008),
        (5.58, 0.008),
        (5.68, 0.083),
        (5.72, 0.17),
        (6.1, 0.19),
        (8.2, 0.19),
        (9, 0.25),
        (9.9, 0.45),
        (10.7, 0.76),
        (11.3, 0.99),
        (11.48, 1.14),
        (11.50, 1.21),
        (11.48, 1.27),
        (11.39, 1.30),
        (11.28, 1.29),
        (11.17, 1.26),
        (10.55, 1.08),
        (9.9, 0.84),
        (9.0, 0.60),
        (8, 0.485),
        (7, 0.441),
        (5, 0.44),
        (0.01, 0.44),
    ]
    dish = lathe("Hand-thrown porcelain", rz, "Ceramic", fired, 224)
    dish.data.materials.append(mats["Bronze"])
    for p in dish.data.polygons:
        if p.index // 224 in (14, 15, 16):
            p.material_index = 1

    # Teaspoon behind the plate. A shallow elliptical bowl and a polished rounded stem.
    spoon = lathe(
        "Spoon bowl",
        [
            (0.01, 0),
            (0.42, 0.030),
            (0.78, 0.127),
            (1.05, 0.271),
            (1.21, 0.49),
            (1.24, 0.56),
            (1.24, 0.61),
            (1.215, 0.63),
            (1.19, 0.605),
            (1.14, 0.49),
            (0.99, 0.31),
            (0.73, 0.18),
            (0.4, 0.094),
            (0.01, 0.062),
        ],
        "Gilt",
        N=96,
    )
    spoon.scale = (1, 1.43, 1)
    spoon.rotation_euler[2] = -0.34
    spoon.location = (7.1, 3.8, 0.51)

    def handle(u, v):
        # Flattened neck and slightly wider radiused handle.
        a = tau * v
        dy = 1.54 + 10.0 * u
        width = (
            0.22
            + 0.13 * exp(-(((u - 0.84) / 0.23) ** 2))
            + 0.098 * exp(-(((u - 0.02) / 0.025) ** 2))
        )
        taper = max(0.001, 1 - max(0, (u - 0.949) / 0.051) ** 2) ** 0.5
        zz = 1.03 + 0.442 * (1 - exp(-8 * u)) - 0.2 * u**3
        return (
            7.10 + sin(0.34) * dy + cos(0.34) * width * cos(a) * taper,
            3.8 + cos(0.34) * dy - sin(0.34) * width * cos(a) * taper,
            zz - 0.088 * sin(a) * taper,
        )

    grid("Spoon handle", handle, 72, 24, "Gilt")


def ridges(t, r, z):
    return (
        r
        + (0.084 * cos(16 * t) + 0.012 * cos(32 * t) + 0.008 * sin(3 * t + z))
        * min(1, (r / 3.2) ** 4),
        z + 0.006 * cos(6 * t) * min(1, (r / 3.2) ** 3),
    )


def custard():
    mat("Vanilla", "F0DDB0", 0.32, 0.32, sss=0.32, scale=0.17)
    noise("Vanilla", 5.8, 0.034, ("dab87f", "fff0d3"), (0.235, 0.396), strength=0.31)
    mat("Vanilla seed", "774520", 0.44)
    rgen = Random(9)
    for i in range(260):
        t = rgen.uniform(-pi, pi)
        z = rgen.uniform(0.78, 3.98)
        r, z = ridges(t, 3.784 - 0.138 * (z - 0.7), z)
        sz = rgen.uniform(0.004, 0.016)
        ball(
            "Vanilla speck",
            ((r - 0.005) * cos(t), (r - 0.005) * sin(t), z),
            (sz, sz * 0.78, sz * 0.63),
            "Vanilla seed",
            sides=6,
        )
    mat("Coulis", "990c27", 0.154, 0.44, sss=0.025, scale=0.09)
    noise("Coulis", 1.72, 0.016, ("79091f", "c8122e"), (0.24, 0.81), strength=0.14)
    mat("Jam", "8c071f", 0.16, 0.52)
    noise("Jam", 0.82, 0.019, ("62091a", "ab102e"), (0.17, 0.79), strength=0.32)

    def drip(t):
        return (
            0.073
            + 0.068 * (1 + sin(t * 5 + 0.48))
            + 0.055 * (1 + cos(9 * t + 1.3))
            + sum(
                h * exp(-k * (1 - cos(t - a)))
                for a, h, k in [
                    (-1.32, 1.02, 290),
                    (-1.72, 0.55, 350),
                    (-2.51, 0.74, 80),
                    (-0.28, 0.49, 82),
                    (1.67, 0.66, 90),
                ]
            )
        )

    rz = (
        [
            (0.01, 0.444),
            (3.44, 0.444),
            (3.65, 0.45),
            (3.74, 0.472),
            (3.79, 0.525),
            (3.8, 0.602),
            (3.784, 0.7),
        ]
        + [(3.784 - 0.138 * (z - 0.7), z) for z in [1.01, 1.55, 2.1, 2.6, 3.1, 3.54, 3.95]]
        + [
            (3.31, 4.14),
            (3.28, 4.23),
            (3.215, 4.298),
            (3.14, 4.329),
            (3.03, 4.345),
            (2, 4.35),
            (0.01, 4.35),
        ]
    )
    lathe("Sixteen flutes", rz, "Vanilla", lambda t, r, z, j: ridges(t, r, z), 288)

    def film(t, r, z, j):
        if j < 9:
            h = drip(t)
            z = 4.154 - h * (1 - j / 9)
            r = (
                3.784
                - 0.138 * (z - 0.7)
                + [-0.06, 0.023, 0.042, 0.042, 0.039, 0.037, 0.036, 0.036, 0.035][j]
            )
        return ridges(t, r, z)

    lathe(
        "Redcurrant glaze",
        [(3.1, 4.11)] * 9
        + [
            (3.34, 4.16),
            (3.311, 4.249),
            (3.249, 4.326),
            (3.15, 4.369),
            (3.0, 4.389),
            (2.7, 4.396),
            (2, 4.397),
            (1, 4.395),
            (0.01, 4.395),
        ],
        "Coulis",
        film,
        384,
    )

    def pool(t, r, z, j):
        off = (
            0.26 * cos(4 * t + 0.21)
            + 0.16 * cos(7 * t - 1)
            + 0.09 * sin(11 * t)
            - 0.36 * sin(t + 0.8)
        )
        return r + off * max(0, (r - 3.5) / 1.14), z

    lathe(
        "Berry reduction",
        [
            (0.03, 0.4401),
            (4.62, 0.4401),
            (4.69, 0.448),
            (4.679, 0.467),
            (4.628, 0.492),
            (4.55, 0.499),
            (4.4, 0.50),
            (3.89, 0.516),
            (3.7, 0.53),
            (0.02, 0.53),
        ],
        "Jam",
        pool,
        180,
    )
    for x, y, r in [
        (4.73, -2.61, 0.42),
        (5.54, -1.69, 0.22),
        (5.83, -0.93, 0.105),
        (-5.45, -1.95, 0.16),
        (-5.94, -1.61, 0.081),
        (-5.9, -2.75, 0.28),
    ]:
        ball("Sauce drop", (x, y, 0.451), (r, r * 0.94, r * 0.29), "Coulis", sides=32)


def raspberry(loc, orient, size):
    loc = V(loc)
    rot = V((0, 0, 1)).rotation_difference(V(orient).normalized())
    at = lambda p: loc + rot @ (V(p) * size)

    def world(r, t, h):
        return at((r * cos(t), r * sin(t), h))

    for j, (r, h, count, s) in enumerate(
        [
            (0.00, -0.66, 1, 0.194),
            (0.305, -0.56, 6, 0.203),
            (0.516, -0.353, 10, 0.207),
            (0.622, -0.067, 13, 0.209),
            (0.656, 0.238, 14, 0.2),
            (0.601, 0.503, 13, 0.177),
            (0.5, 0.645, 11, 0.145),
        ]
    ):
        for i in range(count):
            t = tau * (i + 0.48 * (j % 2)) / count + 0.07 * j + ran.uniform(-0.041, 0.041)
            pi = world(r + ran.uniform(-0.03, 0.026), t, h + ran.uniform(-0.025, 0.025))
            dx = s * ran.uniform(0.87, 1.08) * size
            vec = rot @ V((cos(t), sin(t), 0.67 * (h - 0.15)))
            bend = V((0, 0, 1)).rotation_difference(vec.normalized())
            ball(
                "Raspberry cell",
                pi,
                (dx * 1.04, dx, dx * 1.13),
                ran.choice(["Berry", "Pulp", "Pulp", "Drupe"]),
                bend.to_euler(),
                16,
            )
            if ran.random() < 0.53:
                delta = rot @ V((-0.04 * sin(t), 0.028 * cos(t), 0.04))
                curve(
                    "Style",
                    [
                        pi + vec * dx,
                        pi + vec * dx * 1.19 + delta * 0.55,
                        (*tuple(pi + vec * dx * 1.34 + delta), 0.03),
                    ],
                    0.0065,
                    "Hair",
                )
    # A thin, concave inside wall connects the drupelets.
    p = lathe(
        "Berry shell",
        [
            (0.02, -0.64),
            (0.33, -0.60),
            (0.52, -0.4),
            (0.63, 0.08),
            (0.575, 0.41),
            (0.49, 0.59),
            (0.412, 0.59),
            (0.35, 0.38),
            (0.31, 0.03),
            (0.24, -0.26),
            (0.12, -0.36),
            (0.01, -0.36),
        ],
        "Berry",
        N=52,
    )
    p.rotation_euler = rot.to_euler()
    p.scale = (size,) * 3
    p.location = loc


def blueberry(pos, r, axis):
    rot = V((0, 0, 1)).rotation_difference(V(axis).normalized())
    pose = rot.to_euler()
    ball("Blueberry", pos, (r, r, r * 0.936), "Blue", pose, 32)
    rim = lathe(
        "Calyx",
        [
            (0.14, 0.86),
            (0.235, 0.89),
            (0.27, 0.985),
            (0.21, 0.981),
            (0.17, 0.95),
            (0.1, 0.944),
            (0.01, 0.94),
        ],
        "Blue tip",
        lambda t, a, z, j: (a * (1 + 0.17 * sin(5 * t)), z + (0.057 * sin(5 * t) if j == 2 else 0)),
        56,
    )
    rim.rotation_euler = pose
    rim.scale = (r,) * 3
    rim.location = pos


def mint(origin, ang, length, width, lift, roll):
    front = V((cos(ang), sin(ang), 0))
    side = V((-sin(ang), cos(ang), 0))
    up = V((0, 0, 1))

    def pt(t, v):
        w = width * max(0.001, sin(pi * t)) ** 0.81 * v * (1 + 0.038 * v * v * sin(29 * pi * t))
        h = (
            lift * t
            + 0.33 * sin(t * pi)
            + roll * w
            + 0.13 * w * w
            + 0.068 * abs(v) * sin(t * pi)
            + 0.052 * abs(v) * cos(10 * pi * t)
            + 0.019 * sin(21 * t + v * 2)
        )
        return V(origin) + front * (t * length) + side * (w + 0.09 * sin(t * pi)) + up * h

    grid("Mint leaf", lambda a, b: pt(a, 2 * b - 1), 74, 14, "Leaf")
    curve(
        "Midrib",
        [(*tuple(pt(i / 32, 0) + up * 0.013), 1 - i / 33) for i in range(33)],
        0.026,
        "Vein",
    )
    for sgn in [-1, 1]:
        for i in range(1, 8):
            curve(
                "Fine vein",
                [
                    (
                        *tuple(pt(i / 10 + 0.16 * k / 8, sgn * (k / 8) ** 0.81) + up * 0.012),
                        1 - k / 8.35,
                    )
                    for k in range(9)
                ],
                0.012,
                "Vein",
            )


def garnish():
    for k, c in [("Pulp", "c50f30"), ("Berry", "99122a"), ("Drupe", "de2339")]:
        mat(k, c, 0.42, 0.12, sss=0.22, scale=0.065)
        noise(k, 15, 0.029, strength=0.3)
    mat("Hair", "e9b18a", 0.74)
    mat("Blue", "3B4254", 0.49, 0.12)
    noise("Blue", 3.3, 0.014, ("202336", "53648d"), (0.21, 0.724))
    mat("Blue tip", "1e1b31", 0.36)
    mat("Leaf", "4a7b27", 0.53, 0.07)
    noise("Leaf", 6.82, 0.045, ("194319", "71a536"), (0.25, 0.777), strength=0.64)
    mat("Vein", "7ba249", 0.5)
    raspberry((-0.76, 0.44, 5.119), (-0.15, -0.34, 1), 1.01)
    raspberry((0.94, 0.11, 5.065), (0.46, 0.13, 1), 0.895)
    blueberry((-0.05, -0.76, 4.876), 0.538, (0.03, -0.21, 1))
    blueberry((-1.678, -0.47, 4.788), 0.437, (-0.55, -0.91, 0.37))
    raspberry((-4.44, -1.69, 1.154), (-0.28, -0.85, 0.65), 0.9)
    blueberry((-3.741, -2.942, 1.01), 0.575, (0.73, -0.51, 0.7))
    blueberry((-5.363, -0.74, 0.966), 0.552, (-0.04, -0.3, 1))
    blueberry((3.45, 3.126, 0.942), 0.49, (0.3, -0.48, 0.93))
    raspberry((4.424, 1.917, 1.133), (0.58, 0.42, 0.94), 0.81)
    mint((-0.13, 0.34, 4.481), 2.02, 2.38, 0.67, 2.016, 0.31)
    mint((-0.15, 0.37, 4.57), 0.895, 2.257, 0.69, 1.56, -0.58)
    mint((-0.23, 0.39, 4.59), 1.356, 1.97, 0.46, 1.126, -0.28)
    mint((-4.362, -1.02, 0.755), 2.941, 1.73, 0.65, 0.199, 0.23)
    mat("Nut", "bd813b", 0.58)
    mat("Pistachio", "a8ac42", 0.58)
    for i in range(93):
        if i < 49:
            a = ran.uniform(2.94, 4.1)
            r = ran.uniform(4.72, 6.52)
            h = 0.481
        elif i < 74:
            a = ran.uniform(-0.25, 1.2)
            r = ran.uniform(4.62, 5.52)
            h = 0.481
        else:
            a = ran.uniform(3.28, 5.65)
            r = ran.uniform(1.63, 2.54)
            h = 4.425
        sz = ran.uniform(0.015, 0.083)
        ball(
            "Crumb",
            (r * cos(a), r * sin(a), h + 0.06 * sz),
            (sz, sz * 0.64, sz * 0.86),
            ran.choice(["Nut", "Pistachio"]),
            (ran.random(), ran.random(), ran.random()),
            6,
        )


def lamp(n, pos, aim, power, dx, dy, color):
    d = bpy.data.lights.new(n, "AREA")
    d.shape = "RECTANGLE"
    d.energy = power
    d.size = dx
    d.size_y = dy
    d.color = color
    o = bpy.data.objects.new(n, d)
    sc.collection.objects.link(o)
    o.location = pos
    o.rotation_euler = (V(aim) - V(pos)).to_track_quat("-Z", "Y").to_euler()
    return o


def studio():
    lamp("Soft window", (-14, 6, 16), (0, 0, 2), 5710, 10, 17, (1, 0.87, 0.76))
    lamp("Cold silver edge", (11, 9, 13), (0, 0, 4), 2350, 8, 7, (0.83, 0.898, 1))
    lamp("Warm bounce", (-4, -13, 7), (0, 0, 3), 930, 12, 8, (1, 0.90, 0.812))
    lamp("Narrow strip", (13, -2, 7), (0, 0, 3), 370, 0.9, 11, (1, 0.85, 0.67))
    d = bpy.data.cameras.new("Table lens 65 mm")
    d.lens = 65
    d.sensor_width = 36
    d.clip_start = 0.025
    d.clip_end = 245
    d.dof.use_dof = True
    d.dof.aperture_fstop = 0.32
    d.dof.aperture_blades = 9
    cam = bpy.data.objects.new("Dessert lens", d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def place(cam, p):
    x = sin(p * tau)
    z = cos(p * tau)
    yaw = radians(7 + 18 * x)
    angle = radians(30 - 5.3 * z)
    dist = 33.85 - 1.5 * z
    cam.location = (
        sin(yaw) * cos(angle) * dist,
        -cos(yaw) * cos(angle) * dist,
        2.56 + sin(angle) * dist,
    )
    cam.rotation_euler = (
        (V((0.15, -0.21, 2.581)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    )
    cam.data.dof.focus_distance = (V((0, -1.28, 3.74)) - cam.location).length


def photo(dst, w, h, samples):
    sc.cycles.samples = samples
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.filepath = str(dst)
    bpy.ops.render.render(write_still=True)


def shoot():
    now = time.perf_counter()
    table()
    custard()
    garnish()
    cam = studio()
    length = 96
    sc.frame_start = 1
    sc.frame_end = length
    sc.render.fps = 24
    print(len(bpy.data.objects), "objects", flush=True)
    for i in range(length + 1):
        place(cam, i / length)
        cam.keyframe_insert(data_path="rotation_euler", frame=i + 1)
        cam.keyframe_insert(data_path="location", frame=i + 1)
        cam.data.dof.keyframe_insert(data_path="focus_distance", frame=i + 1)
    sc.frame_set(1)
    if "save" in sys.argv:
        sc.render.resolution_x = 1440
        sc.render.resolution_y = 900
        sc.cycles.samples = 36
        sc.render.filepath = "//frames/food-"
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(
            filepath=str(OUT / "Cassis.blend"), compress=True, relative_remap=True
        )
    if "photo" in sys.argv:
        sc.frame_set(10)
        photo(OUT / "Cassis.png", 1800, 1125, 32)
    if "loop" in sys.argv:
        d = OUT / "frames"
        d.mkdir(exist_ok=True)
        for i in range(length):
            file = d / f"food-{i + 1:04}.png"
            if file.is_file() and file.read_bytes()[-8:-4] == b"IEND":
                continue
            sc.frame_set(i + 1)
            photo(file, 1152, 720, 8)
            print(
                "Frame",
                i + 1,
                "of",
                length,
                "elapsed",
                round(time.perf_counter() - now, 1),
                flush=True,
            )
    if "proof" in sys.argv:
        for i in [1, 26, 52, 75]:
            sc.frame_set(i)
            photo(OUT / f"test-{i}.png", 640, 400, 5)
    elif not set(sys.argv) & {"save", "photo", "loop"}:
        photo(OUT / "test.png", 800, 500, 7)
    print("Elapsed", round(time.perf_counter() - now, 1), flush=True)


if __name__ == "__main__":
    shoot()
