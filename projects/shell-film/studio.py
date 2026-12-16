from jacket import *


def neck(u, t, offset=0):
    a = 2 * pi * u
    k = sin(a)
    c = cos(a)
    x, y, z = torso(u, 1)
    h = (
        0.0037 * sin(6 * a - 0.74)
        + 0.002 * crease(t - 0.21 - 0.073 * cos(3 * a), 0.064)
        + 0.0017 * cos(9 * a + 2.6 * t) * sin(pi * t)
    )
    h *= 1 - 0.88 * gp(abs(k), 0.20)
    r = 0.01 * sin(pi * t) + h
    return (
        x + (0.019 * t + offset + r) * k,
        y - c * (r + offset + 0.013 * t) - 0.008 * t,
        mix(z - 0.004, 0.79 + 0.009 * k * k - 0.011 * c + 0.005 * sin(4 * a), t),
    )


def zipline(t):
    x, y, z = torso(0, 1)
    if t < 0.856:
        x, y, z = torso(0, t / 0.856)
        if t > 0.616:
            y -= 0.006 * sstep(0.616, 0.643, t)
    else:
        x, y, z = neck(0, (t - 0.856) / 0.144, 0.0031)
    return (x, y, z)


def collar():
    surface("Funnel collar", lambda u, t: neck(u, t), "Guard", 110, 31)
    surface(
        "Inside collar",
        lambda u, t: neck(u, t, -0.0048),
        "Lining",
        104,
        24,
        reverse=True,
    )
    surface("Collar binding", lambda u, t: neck(u, 1, -0.005 * t), "Tape", 100, 3)
    for t in (0, 0.075, 0.94, 1):
        cord(
            "Collar seam",
            [neck(u, t, 0.0011) for u in lin(125)[:-1]],
            0.00155 if t in (0, 1) else 0.0007,
            "Shell",
            2,
            True,
        )

    # Packable hood behind the collar. The asymmetric rim folds into the stand.
    def hood(u, t):
        a = u * 2 * pi
        si = sin(a)
        co = cos(a)
        r = (
            0.102
            + 0.072 * sqrt(max(0, sin(pi * t)))
            + 0.005 * cos(13 * a + 0.72 * sin(8 * t))
        )
        x = r * si
        y = (
            0.084
            - 0.081 * co * sin(t * pi / 2) ** 0.64
            + 0.025 * t
            + 0.015 * sin(2 * a + 4 * t)
        )
        z = 0.605 + t * (0.223 - 0.086 * max(co, 0)) + 0.011 * sin(4 * a + 5 * t) * t
        return x, y, z

    surface("Stowed hood", hood, "Shell", 128, 46)
    surface(
        "Inner hood",
        lambda u, t: tuple(
            c + q
            for c, q in zip(
                hood(u, t), (-0.003 * sin(u * pi * 2), 0.003 * cos(u * pi * 2), -0.002)
            )
        ),
        "Lining",
        128,
        46,
        reverse=True,
    )
    cord("Hood rim", [hood(u, 1) for u in lin(156)[:-1]], 0.0054, "Guard", 3, True)
    cord(
        "Pack seam",
        [hood(0.25 + 0.50 * u, 0.72 - 0.043 * sin(pi * 2 * u)) for u in lin(100)],
        0.0023,
        "Guard",
        2,
    )
    cord("Pack seam", [hood(0.5, t) for t in lin(80)], 0.0024, "Guard")

    # Woven zip tape and teeth.
    def ribbon(u, t, depth):
        x, y, z = zipline(t)
        return x + (u - 0.5) * 0.032, y - depth + 0.00055 * (u - 0.5) ** 2, z

    surface("Zip tape", lambda u, t: ribbon(u, t, 0.004), "Tape", 5, 177, loop=False)
    for s in [-1, 1]:
        cord(
            "Tape edge",
            [ribbon(0.5 + s * 0.46, t, 0.005) for t in lin(244)],
            0.00125,
            "Shell",
        )
        cord(
            "Coil",
            [ribbon(0.5 + s * 0.084, t, 0.006) for t in lin(244)],
            0.0019,
            "Metal",
        )
        for j in range(110):
            x, y, z = zipline(0.013 + (0.009 * j) + s * 0.00174)
            box(
                "Coil tooth",
                (x + 0.0029 * s, y - 0.0065, z),
                (0.0048, 0.0022, 0.0038),
                "Tape",
            )
    x, y, z = zipline(0.967)
    box(
        "Top slider",
        (x, y - 0.009, z),
        (0.018, 0.012, 0.030),
        "Metal",
        0.003,
        (0.114, 0, 0),
    )
    box(
        "Slider brush",
        (x, y - 0.015, z),
        (0.011, 0.005, 0.021),
        "Tape",
        0.0016,
        (0.114, 0, 0),
    )
    cord(
        "Main pull loop",
        [
            (x - 0.002, y - 0.019, z + 0.003),
            (x - 0.009, y - 0.024, z - 0.027),
            (x - 0.004, y - 0.031, z - 0.05),
            (x + 0.002, y - 0.031, z - 0.053),
            (x + 0.007, y - 0.029, z - 0.037),
            (x + 0.003, y - 0.019, z + 0.003),
        ],
        0.0025,
        "Tape",
        3,
    )
    box(
        "Main pull",
        (x - 0.002, y - 0.034, z - 0.06),
        (0.014, 0.007, 0.033),
        "Signal",
        0.0021,
        (0.11, 0.064, 0),
    )
    box(
        "Pull end",
        (x - 0.003, y - 0.037, z - 0.074),
        (0.0146, 0.0051, 0.004),
        "Tape",
        0.001,
    )
    # Lateral collar toggles
    for s in [-1, 1]:
        x, y, z = neck(s * 0.159, 0.676, 0.003)
        box(
            "Adjuster",
            (x + s * 0.004, y - 0.005, z),
            (0.015, 0.016, 0.028),
            "Tape",
            0.004,
            (0, 0.032, s * 0.65),
        )
        cord(
            "Adjuster tab",
            [
                (x, y - 0.005, z),
                (x + s * 0.014, y - 0.016, z - 0.033),
                (x + s * 0.025, y - 0.018, z - 0.047),
                (x + s * 0.033, y - 0.018, z - 0.038),
                (x + s * 0.012, y - 0.005, z - 0.005),
            ],
            0.0027,
            "Guard",
            3,
        )


def badge():
    # Original three-stroke mountain monogram.
    def at(x, z, deep=0.005):
        u = asin(min(1, (x / 0.294) ** (1 / 0.89))) / (2 * pi)
        return torso(u, (z - 0.03) / 0.681, deep)

    def mark(shape, mat):
        obj = mesh(
            "Trail badge",
            [at(x, z) for x, z in shape],
            [tuple(range(len(shape)))],
            mat,
            smooth=False,
        )
        return obj

    mark([(0.102, 0.479), (0.119, 0.509), (0.128, 0.509), (0.111, 0.479)], "Reflect")
    mark(
        [
            (0.116, 0.479),
            (0.133, 0.509),
            (0.152, 0.479),
            (0.141, 0.479),
            (0.133, 0.492),
            (0.126, 0.479),
        ],
        "Reflect",
    )
    mark([(0.15, 0.505), (0.158, 0.505), (0.158, 0.512), (0.15, 0.512)], "Signal")
    for s in [-1, 1]:
        u = s * 0.125
        x, y, z = torso(u, 0.08, 0.008)
        cord(
            "Hem cord",
            [
                (x, y, z),
                (x + s * 0.018, y - 0.003, z - 0.018),
                (x + s * 0.003, y - 0.009, z - 0.041),
                (x - 0.003 * s, y - 0.007, z - 0.009),
            ],
            0.0018,
            "Tape",
        )
        box("Lock", (x, y - 0.009, z - 0.016), (0.013, 0.013, 0.021), "Tape", 0.003)
    # Micro reflective square on the rear.
    surface(
        "Registration tab",
        lambda u, t: torso(0.492 + 0.016 * u, 0.74 + 0.028 * t, 0.013),
        "Reflect",
        6,
        7,
        loop=False,
    )


def setup():
    sc.world = bpy.data.worlds.new("Studio fill")
    sc.world.node_tree.nodes.get("Background").inputs[0].default_value = (
        0.82,
        0.866,
        0.972,
        1,
    )
    sc.world.node_tree.nodes.get("Background").inputs[1].default_value = 0.21

    def lamp(p, e, size, shade):
        light = bpy.data.lights.new("Softbox", "AREA")
        light.energy = e
        light.shape = "DISK"
        light.size = size
        light.color = shade
        ob = bpy.data.objects.new("Softbox", light)
        bpy.context.collection.objects.link(ob)
        ob.location = p
        ob.rotation_euler = (V((0, 0, 0.42)) - V(p)).to_track_quat("-Z", "Y").to_euler()

    lamp((-0.77, -1.03, 1.53), 31, 0.93, (1, 0.96, 0.93))
    lamp((0.884, -0.88, 0.80), 13.1, 0.922, (0.83, 0.93, 1))
    lamp((0.79, 0.52, 1.47), 38.5, 0.63, (0.93, 0.98, 1))
    lamp((-0.81, 0.64, 0.78), 17, 0.71, (1, 0.88, 0.79))
    cam = bpy.data.cameras.new("Studio camera")
    c = bpy.data.objects.new("Studio camera", cam)
    bpy.context.collection.objects.link(c)
    sc.camera = c
    cam.type = "ORTHO"
    cam.ortho_scale = 1.245
    cam.clip_start = 0.01
    cam.clip_end = 20
    return c


def orbit(ob, az=0, el=6, target=(0, 0, 0.425), scale=1.243):
    alpha = radians(az)
    beta = radians(el)
    center = V(target)
    ob.location = (
        center + V((sin(alpha) * cos(beta), -cos(alpha) * cos(beta), sin(beta))) * 3
    )
    ob.rotation_euler = (center - ob.location).to_track_quat("-Z", "Y").to_euler()
    ob.data.ortho_scale = scale


def shot(label, code, az=0, el=6, width=720, sp=5, target=(0, 0, 0.425), scale=1.243):
    dye(code)
    orbit(sc.camera, az, el, target, scale)
    sc.render.resolution_x = width
    sc.render.resolution_y = width
    sc.cycles.samples = sp
    sc.render.filepath = str(cache / (label + ".png"))
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    body()
    arms()
    collar()
    badge()
    cam = setup()
    orbit(cam)
    dye("Jet")
    bpy.context.preferences.filepaths.save_version = 0
    sc.render.filepath = "//stills/"
    bpy.ops.wm.save_as_mainfile(
        filepath=str(cache / "Shell-07.blend"), compress=True, relative_remap=True
    )
    print("Saved original", len(scene_objects), flush=True)
    for arg in sys.argv[1:]:
        color, angle = arg.split(":")
        shot(color + angle, color, float(angle))
