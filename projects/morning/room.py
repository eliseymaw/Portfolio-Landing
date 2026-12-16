from atelier import *


def palette(name):
    if name == "Lagoon":
        clays = [
            "#9DC5B9",
            "#97C1B5",
            "#A4C8BC",
            "#AACDC2",
            "#91BDB3",
            "#96C1AE",
            "#A2CBBE",
        ]
        accents = ["#F1AE52", "#669C91", "#D47A56", "#F9F3E2", "#C9DECC", "#E3915E"]
    else:
        clays = [
            "#EAB093",
            "#EAB296",
            "#EAB79C",
            "#E7AB89",
            "#E9B090",
            "#EBB395",
            "#ECB193",
        ]
        accents = ["#84B7BA", "#679195", "#E0A449", "#FFF1D8", "#F2D2BB", "#84AFAC"]
    for i, c in enumerate(clays):
        colorize("Glaze " + str(i), c)
    for tag, c in zip(["Yolk", "Leaf", "Terra", "Milk", "Tint", "Accent"], accents):
        colorize(tag, c)


def colors():
    mat("Mirror", (0.937, 0.962, 0.987), 0.017, 1)
    mat("Chrome", "#D0D6D9", 0.095, 1)
    mat("Brushed", "#C2C8CA", 0.317, 0.89)
    mat("Graphite", "#253840", 0.351, 0.55)
    mat("Night", "#1E3437", 0.56)
    mat("Bone", "#F1F1E9", 0.353)
    mat("Paint", "#FFF8E9", 0.69)
    mat("Ceiling", "#FEFDF8", 0.8)
    mat("Smoke", "#AAB9B3", 0.51)
    mat("Cream", "#EEEDE2", 0.4)
    mat("Biscuit", "#F7E5C5", 0.44)
    mat("Light", "#FFEAC0", 0.29, emit=3.1)
    mat("Panels", "#F8F3DE", 0.3, emit=1.35)
    mat("LED", "#FFDBA3", 0.3, emit=2.3)
    mat("Grout", "#E0DED0", 0.75)
    for tag in ["Yolk", "Terra", "Leaf", "Milk", "Tint", "Accent"]:
        mat(tag, "#FFFCEF", 0.454)
    mat("Window", "#F6FDFE", 0.0, emit=2.4)
    mat("Door", "#CAB693", 0.5)
    mat("Ash", "#E2BD8C", 0.423)
    surface_noise(
        "Ash", 2.97, 0.094, 0.00141, (8.7, 3.98, 0.49), ("#BB875A", "#F9DFB2")
    )
    mat("Birch", "#DFAD84", 0.474)
    surface_noise(
        "Birch", 3.31, 0.079, 0.0012, (0.61, 8.7, 7.53), ("#C29A6A", "#FCE9C5")
    )
    mat("Silk paper", "#FFFDF4", 0.77)
    surface_noise("Silk paper", 286, 0.18, 0.00095)
    mat("Ceramic", "#FCFDFB", 0.203, coat=0.36)
    mat("Porcelain", "#F4F4EF", 0.153, coat=0.36)
    surface_noise("Paint", 215, 0.16, 0.00071)
    for i in range(7):
        name = "Glaze " + str(i)
        mat(name, "#EDEDD2", 0.225 + 0.042 * rnd.random(), coat=0.211)
        surface_noise(name, 16, 0.22, 0.00085)
    for k, c in enumerate(["#F5BB69", "#F8F5E9", "#77AAA2", "#D88657"]):
        tag = "Cotton " + str(k)
        mat(tag, c, 0.79)
        shader(tag).inputs["Sheen Weight"].default_value = 0.28
        surface_noise(tag, 553, 0.58, 0.002)
    stone(
        "Floor",
        "#E5DCCE",
        ["#AAA99E", "#CDC5B9", "#F3EDE4", "#B7C1AF", "#FCFAF5", "#B29A7E", "#D5CDB8"],
        51,
    )
    stone(
        "Counter",
        "#F8F6EB",
        ["#E7D7C2", "#E7E5D8", "#CEC8C0", "#FCF9EE", "#C9CFCA"],
        169,
    )
    palette("Lagoon")


def tilewall():
    block("Plaster", (0, 0.058, 1.52), (5.4, 0.109, 3.04), "Paint")
    block("Grout bed", (0, -0.002, 0.676), (5.4, 0.019, 1.352), "Grout")
    for j in range(6):
        for i in range(54):
            x = -2.65 + i * 0.1
            color = rnd.choice([0, 0, 1, 1, 2, 2, 3, 4, 5, 6])
            block(
                "Vertical tile",
                (x, -0.013 + rnd.uniform(-0.0008, 0.0008), 0.1125 + 0.225 * j),
                (0.097, 0.014, 0.222),
                "Glaze " + str(color),
                0.0025,
            )
    block("Wall cap", (0, -0.01, 1.354), (5.4, 0.025, 0.009), "Bone", 0.002)
    block("Stone plinth", (0, -0.014, 0.042), (5.4, 0.038, 0.084), "Floor", 0.003)
    # Opposite painted wall and a recessed door, both visible in the mirrors.
    block("Other side", (0, -4.12, 1.52), (5.4, 0.087, 3.04), "Paint")
    block("Wall protection", (0, -4.064, 0.587), (5.4, 0.035, 1.174), "Tint", 0.004)
    block("Capping", (0, -4.037, 1.17), (5.4, 0.032, 0.039), "Birch", 0.007)
    for x in [0.69, -2.14]:
        block("Jamb", (x, -4.03, 1.077), (1.04, 0.077, 2.156), "Birch", 0.008)
        block("Door gap", (x, -3.99, 1.055), (0.958, 0.02, 2.11), "Night", 0.002)
        block("Door", (x, -3.97, 1.05), (0.938, 0.036, 2.092), "Ash", 0.006)
        cyl("Portlight rim", (x, -3.942, 1.546), 0.202, 0.034, "Cream", 0.009, "y")
        cyl("Etched glass", (x, -3.92, 1.546), 0.179, 0.014, "Panels", 0.006, "y")
        cyl("Latch", (x + 0.357, -3.932, 0.984), 0.031, 0.055, "Chrome", 0.004, "y")
        block(
            "Lever", (x + 0.307, -3.901, 0.983), (0.143, 0.019, 0.017), "Chrome", 0.006
        )
    block("Left window sill", (-2.656, -1.9115, 0.317), (0.137, 2.716, 0.634), "Paint")
    block("Left upper", (-2.656, -1.9115, 2.82), (0.137, 2.716, 0.44), "Paint")
    block("Left pier", (-2.656, -0.276, 1.51), (0.137, 0.554, 3.02), "Paint")
    block("Left pier", (-2.656, -3.682, 1.51), (0.137, 0.824, 3.02), "Paint")
    block("Sill", (-2.602, -1.908, 0.634), (0.269, 2.822, 0.052), "Birch", 0.009)
    for p in [-0.605, -1.47, -2.339, -3.215]:
        block("Glazing bar", (-2.634, p, 1.631), (0.087, 0.071, 1.992), "Cream", 0.006)
    for z in [0.673, 1.987, 2.567]:
        block("Casement", (-2.634, -1.906, z), (0.089, 2.722, 0.067), "Cream", 0.007)
    window = block(
        "Bright sky", (-2.798, -1.911, 1.633), (0.027, 2.892, 2.078), "Window"
    )
    window.visible_shadow = False
    window.visible_diffuse = False
    for i in range(5):
        block(
            "Venetian blind",
            (-2.533, -1.912, 2.54 - 0.068 * i),
            (0.084, 2.73, 0.005),
            "Cream",
            0.002,
            (0, radians(-25), 0),
        )
    block("Right wall", (2.643, -2, 1.5), (0.112, 4.32, 3.01), "Paint")
    block("Side dado", (2.57, -2, 0.568), (0.064, 4.16, 1.136), "Tint", 0.012)
    block("Terrazzo", (0, -2.024, -0.064), (5.5, 4.4, 0.128), "Floor")
    block("Ceiling", (0, -2.024, 2.918), (5.5, 4.4, 0.12), "Ceiling")
    for x in [-1.4, 0.7]:
        for y in [-1.001, -2.836]:
            cyl("Recess", (x, y, 2.846), 0.189, 0.028, "Cream", 0.008)
            cyl("Panel", (x, y, 2.828), 0.168, 0.017, "Light", 0.002)
            bulb(
                "Soft downlight",
                (x, y, 2.766),
                (x, y, 0),
                12,
                (0.35, 0.35),
                (1, 0.951, 0.876),
                "DISK",
            )


def partitions():
    # Short rounded dividers on brushed steel feet.
    for i, y in enumerate([-0.09, -1.239, -2.388, -3.537]):
        side = 1.71 if i == 0 else 1.33
        reach = 2.536 - side
        center = (2.536 + side) / 2
        tag = ["Tint", "Yolk", "Leaf", "Terra"][i]
        volume(
            "Panel", (center, y, 0.699), reach, 1.132, 0.033, 0.125, tag, 0.005, "xz"
        )
        for x in [side + 0.094, 2.414]:
            cyl("Foot", (x, y, 0.084), 0.022, 0.167, "Brushed", 0.002)
            cyl("Foot plate", (x, y, 0.011), 0.045, 0.022, "Brushed", 0.005)
        for z in [0.286, 1.008]:
            block(
                "Angle", (2.513, y - 0.017, z), (0.069, 0.046, 0.069), "Brushed", 0.005
            )
        if i:
            x = 1.407
            volume(
                "Gate",
                (x, y + 0.574, 0.655),
                1.054,
                0.994,
                0.034,
                0.127,
                ["Leaf", "Yolk", "Tint"][i - 1],
                0.005,
                "yz",
            )
            for z in [0.34, 0.957]:
                cyl("Pivot", (x - 0.013, y + 0.037, z), 0.024, 0.108, "Milk", 0.005)
            cyl("Knob", (x - 0.041, y + 0.957, 0.799), 0.057, 0.054, "Milk", 0.008, "x")
            cyl(
                "Knob inset",
                (x - 0.073, y + 0.957, 0.799),
                0.034,
                0.009,
                "Birch",
                0.003,
                "x",
            )


def sink(x):
    # A fictional softly rounded porcelain basin. The rear deck holds the mixer.
    bowls = [
        (0.00, 0.401, 0.257, 0.081, -0.022),
        (0.006, 0.439, 0.315, 0.094, -0.014),
        (0.022, 0.476, 0.353, 0.096, -0.008),
        (0.049, 0.504, 0.372, 0.088, 0),
        (0.091, 0.512, 0.383, 0.082, 0),
        (0.108, 0.511, 0.383, 0.078, 0),
        (0.117, 0.508, 0.38, 0.077, 0),
        (0.121, 0.499, 0.372, 0.076, 0),
        (0.1225, 0.487, 0.36, 0.076, 0),
        (0.123, 0.484, 0.349, 0.075, -0.002),
        (0.123, 0.479, 0.302, 0.073, -0.026),
        (0.122, 0.474, 0.287, 0.071, -0.034),
        (0.119, 0.468, 0.282, 0.076, -0.034),
        (0.112, 0.458, 0.27, 0.078, -0.034),
        (0.096, 0.446, 0.259, 0.089, -0.033),
        (0.074, 0.422, 0.242, 0.091, -0.033),
        (0.055, 0.387, 0.212, 0.089, -0.033),
        (0.044, 0.334, 0.177, 0.081, -0.033),
        (0.038, 0.278, 0.148, 0.073, -0.031),
        (0.033, 0.205, 0.117, 0.058, -0.026),
        (0.027, 0.083, 0.073, 0.036, -0.02),
        (0.026, 0.049, 0.049, 0.024, -0.018),
    ]
    y = -0.309
    height = 0.504
    ringed("Ceramic basin", (x, y, height), bowls, "Ceramic")
    cyl("Pop-up base", (x, y - 0.018, height + 0.026), 0.025, 0.004, "Graphite", 0.0012)
    cyl("Waste fitting", (x, y - 0.018, height + 0.03), 0.023, 0.0046, "Chrome", 0.002)
    py = y + 0.132
    z = height + 0.123
    cyl("Seal", (x, py, z + 0.0017), 0.027, 0.0034, "Graphite", 0.001)
    cyl("Deck flange", (x, py, z + 0.0047), 0.0269, 0.007, "Chrome", 0.002)
    cyl("Mixer", (x, py, z + 0.068), 0.0208, 0.127, "Chrome", 0.004)
    cyl("Cap seal", (x, py, z + 0.1336), 0.0198, 0.003, "Night", 0.0008)
    cyl("Cap", (x, py, z + 0.144), 0.0212, 0.018, "Chrome", 0.003)
    volume(
        "Lever", (x, py - 0.028, z + 0.155), 0.031, 0.093, 0.008, 0.014, "Chrome", 0.003
    )
    from_a = V((x, py - 0.008, z + 0.092))
    to_b = V((x, py - 0.115, z + 0.116))
    v = (to_b - from_a).normalized()
    spout = volume(
        "Spout", (from_a + to_b) * 0.5, 0.034, 0.124, 0.021, 0.012, "Chrome", 0.004
    )
    spout.rotation_euler[0] = -0.196
    cyl("Aerator", (x, py - 0.109, z + 0.104), 0.011, 0.0081, "Brushed", 0.0014)
    cyl("Outlet", (x, py - 0.109, z + 0.099), 0.008, 0.003, "Graphite", 0.001)
    # Overflow with a metal trim on the back of the bowl.
    cyl(
        "Overflow", (x, y + 0.094, height + 0.088), 0.0095, 0.009, "Brushed", 0.001, "y"
    )
    cyl(
        "Overflow opening",
        (x, y + 0.089, height + 0.088),
        0.0063,
        0.004,
        "Night",
        0.0005,
        "y",
    )


def mirror(x):
    # Soft oval lozenges with a frame and a diffuse rear light.
    mid = 1.246
    w = 0.552
    ht = 0.825
    volume(
        "Mirror stand-off",
        (x, -0.046, mid),
        w - 0.052,
        ht - 0.052,
        0.035,
        w * 0.44,
        "LED",
        0.004,
        "xz",
        24,
    )
    volume(
        "Birch mirror frame",
        (x, -0.075, mid),
        w,
        ht,
        0.049,
        w * 0.49,
        "Birch",
        0.006,
        "xz",
        28,
    )
    volume(
        "Mirror lip",
        (x, -0.098, mid),
        w - 0.026,
        ht - 0.026,
        0.01,
        (w - 0.026) * 0.49,
        "Bone",
        0.003,
        "xz",
        28,
    )
    volume(
        "Mirror",
        (x, -0.105, mid),
        w - 0.039,
        ht - 0.039,
        0.008,
        (w - 0.039) * 0.49,
        "Mirror",
        0.002,
        "xz",
        28,
    )
    for dx in [-0.22, 0.22]:
        bulb(
            "Mirror halo",
            (x + dx, -0.04, mid),
            (x + dx, 0.05, mid),
            0.78,
            (0.066, 0.368),
            (1, 0.726, 0.448),
        )
    bulb(
        "Mirror top glow",
        (x, -0.041, mid + 0.34),
        (x, 0.01, mid + 0.405),
        1.22,
        (0.228, 0.06),
        (1, 0.766, 0.54),
    )


def dispenser(x):
    volume(
        "Soap holder",
        (x, -0.074, 0.89),
        0.103,
        0.174,
        0.075,
        0.028,
        "Bone",
        0.015,
        "xz",
    )
    volume(
        "Soap fill line",
        (x, -0.115, 0.87),
        0.015,
        0.064,
        0.005,
        0.006,
        "Leaf",
        0.002,
        "xz",
    )
    block("Push rail", (x, -0.114, 0.816), (0.081, 0.022, 0.023), "Smoke", 0.006)
    cyl("Nozzle", (x, -0.089, 0.791), 0.006, 0.022, "Graphite", 0.002)


def vanity():
    left = -1.882
    right = 0.884
    cx = (left + right) * 0.5
    size = right - left
    volume(
        "Quartz top",
        (cx, -0.302, 0.479),
        size,
        0.545,
        0.052,
        0.082,
        "Counter",
        0.009,
        "xy",
        15,
    )
    volume(
        "Lower rail",
        (cx, -0.288, 0.199),
        size - 0.052,
        0.498,
        0.037,
        0.064,
        "Birch",
        0.006,
    )
    volume(
        "Carcass", (cx, -0.277, 0.316), size - 0.056, 0.461, 0.243, 0.047, "Ash", 0.005
    )
    volume(
        "Shadow line",
        (cx, -0.285, 0.444),
        size - 0.061,
        0.49,
        0.023,
        0.052,
        "Night",
        0.003,
    )
    for i in range(6):
        w = (size - 0.173) / 6
        x = left + 0.0865 + w * (i + 0.5)
        block(
            "Cabinet front", (x, -0.519, 0.323), (w - 0.004, 0.035, 0.224), "Ash", 0.005
        )
        # Routed vertical grooves on an inset timber panel.
        for j in range(18):
            xx = x - w * 0.5 + 0.013 + j * ((w - 0.026) / 17)
            block("Slat", (xx, -0.537, 0.324), (0.0206, 0.009, 0.214), "Ash", 0.0043)
    for x in (left + 0.041, right - 0.041):
        cyl("Round return", (x, -0.488, 0.319), 0.043, 0.231, "Ash", 0.007)
    block("Light below", (cx, -0.402, 0.178), (size - 0.24, 0.014, 0.009), "LED", 0.004)
    bulb(
        "Under cabinet wash",
        (cx, -0.366, 0.169),
        (cx, -0.26, 0.004),
        3.7,
        (size - 0.35, 0.036),
        (1, 0.776, 0.534),
    )
    for x in [-1.346, -0.499, 0.348]:
        sink(x)
        mirror(x)
    for x in [-0.9225, -0.0755]:
        dispenser(x)
    for i, x in enumerate([-1.732, -0.9133, -0.069, 0.737]):
        if i in (0, 3):
            # One stack of folded towels and a low lidded container.
            if i == 0:
                for j in range(3):
                    t = volume(
                        "Folded towels",
                        (x, -0.334, 0.522 + j * 0.029),
                        0.181,
                        0.244,
                        0.034,
                        0.016,
                        "Cotton " + str([2, 1, 0][j]),
                        0.013,
                    )
                    t.rotation_euler.z = [0.021, -0.021, 0.03][j]
            else:
                cyl("Lidded pot", (x, -0.237, 0.558), 0.066, 0.107, "Bone", 0.009)
                cyl("Lid", (x, -0.237, 0.615), 0.067, 0.014, "Birch", 0.004)
                cyl("Pull", (x, -0.237, 0.628), 0.012, 0.013, "Ash", 0.004)


def mural():
    # Backwall graphics made from low relief wooden shapes.
    def disk(x, z, r, d, col):
        return cyl("Mural", (x, d, z), r, 0.012, col, 0.003, "y", 80)

    def cloud(x, z, s, d):
        volume(
            "Cloud",
            (x, d, z),
            0.412 * s,
            0.098 * s,
            0.012,
            0.046 * s,
            "Milk",
            0.002,
            "xz",
        )
        disk(x - 0.029 * s, z + 0.051 * s, 0.104 * s, d + 0.001, "Milk")
        disk(x + 0.073 * s, z + 0.028 * s, 0.078 * s, d + 0.0005, "Milk")
        disk(x - 0.122 * s, z + 0.019 * s, 0.06 * s, d + 0.0017, "Milk")

    cx = -1.876
    cz = 1.855
    disk(cx, cz, 0.164, -0.026, "Yolk")
    for n in range(12):
        a = n * pi / 6
        ob = volume(
            "Sun ray",
            (cx + 0.225 * cos(a), -0.021, cz + 0.225 * sin(a)),
            0.067,
            0.021,
            0.016,
            0.010,
            "Yolk",
            0.002,
            "xz",
        )
        ob.rotation_euler.y = -a
    cloud(-1.652, 1.749, 0.91, -0.049)
    cloud(0.611, 1.919, 1.37, -0.028)
    cloud(0.945, 1.755, 0.54, -0.026)
    for k in range(3):
        x = -0.721 + 0.276 * k
        z = 1.945 + 0.084 * sin(4 * k)
        pts = []
        for i in range(41):
            q = i / 20 - 1
            pts.append(
                (
                    x + 0.067 * q,
                    -0.02,
                    z + 0.041 * (1 - (abs(q) - 1) ** 2),
                    max(0.15, 1 - q * q),
                )
            )
        tube("Bird", pts, 0.0085, "Leaf", False, 4)
    for i in range(4):
        r = 0.281 - 0.055 * i
        pts = [
            (1.055 + r * cos(a / 64 * pi), -0.034, 1.371 + r * sin(a / 64 * pi))
            for a in range(65)
        ]
        tube("Arch", pts, 0.021, ["Terra", "Yolk", "Tint", "Leaf"][i], False, 7)
    for i, x in enumerate((-0.9225, -0.0755)):
        for j in range(3):
            disk(
                x + 0.06 * cos(j * 2.39),
                1.572 + 0.072 * j,
                0.012 + 0.006 * j,
                -0.017,
                ["Leaf", "Terra", "Yolk"][j],
            )


def details():
    # A narrow towel station on the left return.
    volume(
        "Paper holder",
        (-2.15, -0.095, 1.046),
        0.247,
        0.263,
        0.146,
        0.043,
        "Milk",
        0.016,
        "xz",
    )
    volume(
        "Indicator",
        (-2.15, -0.169, 1.019),
        0.025,
        0.108,
        0.004,
        0.012,
        "Leaf",
        0.001,
        "xz",
    )
    volume(
        "Paper",
        (-2.15, -0.124, 0.895),
        0.172,
        0.092,
        0.012,
        0.009,
        "Silk paper",
        0.003,
        "xz",
    )
    for x in [-2.30, -2.08]:
        cyl("Bin body", (x, -0.387, 0.186), 0.098, 0.361, "Milk", 0.024)
        cyl("Ring", (x, -0.387, 0.365), 0.102, 0.034, "Leaf", 0.015)
        cyl("Opening", (x, -0.387, 0.383), 0.068, 0.003, "Night", 0.001)
    x = -2.443
    for i in range(3):
        volume(
            "Window towels",
            (x, -1.349, 0.687 + 0.041 * i),
            0.256,
            0.309,
            0.042,
            0.022,
            "Cotton " + str([1, 0, 2][i]),
            0.016,
        )
    for dx in [1.143]:
        volume(
            "Towel rail",
            (dx, -0.054, 1.054),
            0.29,
            0.116,
            0.048,
            0.057,
            "Birch",
            0.008,
            "xz",
        )
        for i in range(2):
            x = dx - 0.072 + 0.143 * i
            cyl("Towel peg", (x, -0.095, 1.054), 0.018, 0.06, "Leaf", 0.002, "y")
            cyl("Round cap", (x, -0.131, 1.054), 0.028, 0.018, "Yolk", 0.004, "y")
            tube(
                "Loop",
                [
                    (x - 0.01, -0.12, 1.024),
                    (x - 0.014, -0.106, 1.069),
                    (x + 0.014, -0.106, 1.069),
                    (x + 0.012, -0.122, 1.024),
                ],
                0.004,
                "Milk",
            )
            pts = []
            fs = []
            for j in range(25):
                t = j / 24
                for a in range(29):
                    u = a / 14 - 1
                    xx = (
                        x + u * (0.016 + 0.056 * min(1, t * 3)) + 0.006 * sin(6 * t + 1)
                    )
                    yy = (
                        -0.118
                        - 0.019 * cos(u * pi * 2 + 0.6 * t)
                        - 0.014 * sin(u * 8.6 + t * 3)
                        - 0.009 * sin(t * 4)
                    )
                    zz = (
                        1.024
                        - 0.309 * t
                        + 0.011 * cos(6 * u) * t**4
                        + 0.012 * abs(u) * t**2
                    )
                    pts.append((xx, yy, zz))
                    if j and a:
                        b = j * 29 + a
                        fs.append((b - 30, b - 1, b, b - 29))
            towel = geometry("Hand towel", pts, fs, "Cotton " + str([2, 0][i]), True)
            mod = towel.modifiers.new("Hem", "SOLIDIFY")
            mod.thickness = 0.003
            tube("Towel binding", pts[-29:], 0.0028, "Cotton " + str([2, 0][i]))


def light():
    bulb(
        "Sky",
        (-2.49, -1.879, 1.619),
        (-0.39, -0.76, 0.895),
        127,
        (2.43, 1.87),
        (0.778, 0.905, 1),
    )
    bulb(
        "Daylight",
        (-2.48, -1.519, 2.377),
        (0.52, -0.19, 0.536),
        46,
        (0.27, 0.27),
        (1, 0.963, 0.841),
        "DISK",
    )
    bulb(
        "Bounce",
        (-0.34, -3.65, 2.075),
        (-0.26, -0.236, 0.731),
        24,
        (2.47, 1.32),
        (1, 0.954, 0.919),
    )
    bulb(
        "Ceiling bounce",
        (-0.44, -1.25, 2.8),
        (-0.45, -1, 0.29),
        24,
        (2.7, 1.334),
        (1, 0.971, 0.906),
    )
    sun = bpy.data.lights.new("Sunlight", "SUN")
    sun.energy = 8.12
    sun.color = (1, 0.916, 0.826)
    sun.angle = 0.038
    ob = bpy.data.objects.new("Sunlight", sun)
    bpy.context.collection.objects.link(ob)
    ob.rotation_euler = V((1, 0.62, -0.39)).to_track_quat("-Z", "Y").to_euler()
    data = bpy.data.cameras.new("Catalogue")
    data.sensor_width = 36
    cam = bpy.data.objects.new("Catalogue", data)
    bpy.context.collection.objects.link(cam)
    sc.camera = cam
    data.clip_start = 0.02
    data.clip_end = 50


views = {
    "Room": ((0.975, -3.676, 1.19), (-0.366, -0.174, 1.19), 31.6, -0.032),
    "Front": ((-0.528, -3.739, 1.077), (-0.528, -0.262, 1.077), 32.7, -0.02),
    "Close": ((0.386, -1.58, 1.531), (-0.52, -0.312, 0.599), 52, 0.012),
}


def camera(view):
    origin, aim, lens, shift = views[view]
    ob = sc.camera
    ob.location = origin
    ob.rotation_euler = (V(aim) - V(origin)).to_track_quat("-Z", "Y").to_euler()
    ob.data.lens = lens
    ob.data.shift_y = shift


def build():
    colors()
    tilewall()
    partitions()
    vanity()
    mural()
    details()
    light()
    camera("Room")
    sc.render.filepath = "//pictures/"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(
        filepath=str(cache / "Morning.blend"), compress=True, relative_remap=True
    )
    print("Original scene", len(sc.objects), flush=True)


def shot(view="Room", scheme="Lagoon", pct=37, samples=6, tag="draft"):
    palette(scheme)
    camera(view)
    sc.render.resolution_percentage = pct
    sc.cycles.samples = samples
    sc.render.filepath = str(cache / f"{tag}-{view}-{scheme}.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    import sys

    build()
    for arg in sys.argv[1:]:
        shot(*arg.split(":"))
