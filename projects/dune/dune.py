"""Dune. Original textile and furniture study in metres. Run in an empty Blender process."""

import math
import sys
import time
from math import cos, exp, pi, sin, tau
from pathlib import Path
from random import Random

import bpy
from atelier import (
    V,
    assign,
    block,
    bulb,
    cyl,
    geometry,
    mat,
    rounded,
    sc,
    shader,
    surface_noise,
    tube,
    volume,
)

root = Path(__file__).absolute().parent
cache = root / "build"
cache.mkdir(exist_ok=True)
rnd = Random(6012)
sc.name = "Dune"
sc.render.threads = 4
sc.cycles.max_bounces = 6
sc.cycles.diffuse_bounces = 3
sc.cycles.glossy_bounces = 3
sc.cycles.adaptive_threshold = 0.044
sc.cycles.adaptive_min_samples = 4
sc.view_settings.exposure = -1.24
sc.world.node_tree.nodes.get("Background").inputs[1].default_value = 0.44


def fabric(n, c1, c2, sh=0.25):
    mat(n, c1, 0.87)
    surface_noise(n, 510, 0.36, 0.00066, (0.68, 1.3, 1.8), (c1, c2))
    shader(n).inputs["Sheen Weight"].default_value = sh
    shader(n).inputs["Sheen Roughness"].default_value = 0.74


def mats():
    for k, c, rough in [
        ("Plane", "EEE7D7", 0.77),
        ("Clay", "E3D8C6", 0.81),
        ("Plinth", "DBCEBA", 0.5),
        ("Spine", "34251F", 0.38),
        ("Silk", "DCCDB0", 0.67),
        ("Dust", "B3A58F", 0.67),
        ("Bone", "F7F1DE", 0.3),
        ("Shadow", "161516", 0.43),
        ("Pot", "663929", 0.58),
        ("Book", "A6886B", 0.51),
        ("Cover", "3d4748", 0.66),
        ("Leaf", "3C4B2D", 0.54),
        ("Olive", "6B7849", 0.62),
        ("Twig", "573621", 0.66),
        ("Matte", "f4ecd8", 0.8),
        ("Raku", "cdab85", 0.6),
        ("Sun", "A95B34", 0.67),
        ("Dark", "252C26", 0.49),
        ("Coffee", "804834", 0.68),
    ]:
        mat(k, c, rough)
    mat("Gold", "BD9457", 0.33, 0.81)
    mat("Milk", "FCEDD3", 0.28, emit=3.0)
    mat("Sky", "FFF9EF", 0.47, emit=7.6)
    mat("Walnut", "5c3a2a", 0.42)
    surface_noise("Walnut", 2.93, 0.34, 0.00121, (17.5, 2, 0.63), ("3D231A", "95613D"))
    mat("Sideboard", "6b4634", 0.39)
    surface_noise("Sideboard", 5, 0.31, 0.00081, (0.78, 4, 11.2), ("3C251b", "98633F"))
    mat("Oak", "A98153", 0.51)
    surface_noise("Oak", 5.2, 0.18, 0.0012, (0.65, 7, 1), ("8E6343", "c69c6a"))
    surface_noise("Clay", 11.4, 0.15, 0.0033, (1, 1, 1), ("C8BA9F", "E6DDC5"))
    surface_noise("Plane", 20.6, 0.19, 0.00164, (1, 1, 1), ("D2CAA9", "E5DCC9"))
    surface_noise("Pot", 50, 0.27, 0.001)
    fabric("Dune", "836250", "ac8c75", 0.13)
    fabric("Piping", "b5987e", "99775c", 0.16)
    fabric("Sheets", "d8d1c5", "fffaf1")
    fabric("Pearl", "e3dfd1", "fffdf3")
    fabric("Sand", "b7a089", "dfcab0")
    fabric("Pine", "344138", "63735a", 0.17)
    fabric("Knit", "542E1C", "c26f4c", 0.15)
    fabric("Thread", "D39366", "CF8156", 0.22)
    fabric("Fog", "e4d7bf", "f6ecda", 0.29)
    fabric("Carpet", "BCA583", "EFE6D3")


def smoothstep(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def sheet(n, m, nx, ny, pos, depth=0.0):
    idx = lambda i, j: j * (nx + 1) + i
    vs = [pos(i / nx, j / ny) for j in range(ny + 1) for i in range(nx + 1)]
    fs = [
        (idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1))
        for i in range(nx)
        for j in range(ny)
    ]
    ob = geometry(n, vs, fs, m, True)
    if depth:
        mod = ob.modifiers.new("Cloth thickness", "SOLIDIFY")
        mod.thickness = depth
        mod.offset = -1.0
    return ob


def oval(n, at, sz, m, r=(0, 0, 0), seg=36):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=at)
    o = bpy.context.object
    o.name = n
    o.scale = sz
    o.rotation_euler = r
    assign(o, m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def pillow(n, c, w, h, d, m, rot, seed):
    # Two softly stuffed panels meet on a closed stitched edge. Slightly uneven
    # pressure and gathered fabric near the piping avoid rigid rounded boxes.
    def pos(t, a, side):
        st, ct = sin(t), cos(t)
        x = math.copysign(abs(ct) ** 0.29, ct)
        z = math.copysign(abs(st) ** 0.36, st)
        corner = abs(x * z)
        rr = a * (1 + 0.073 * corner**3)
        xx = w * 0.5 * rr * x
        zz = h * 0.5 * rr * z
        thick = d * 0.5 * (max(0, 1 - a**3.8) ** 0.66) * (1 - 0.22 * corner * a**2)
        seam = sin(t * 12 + seed) + 0.61 * sin(t * 23 + 1.4 * seed)
        pinch = 0.0024 * seam * a**4 + 0.003 * sin(zz * 28 + xx * 19 + seed)
        wrinkle = (
            (
                0.0047 * sin(t * 18 + 4 * a + seed)
                + 0.0038 * cos(t * 34 + seed - 4 * a)
                + 0.0016 * sin(47 * t + seed)
            )
            * (a**6)
            * (1 - a)
            * 11
        )
        sag = 0.024 * a**3 * corner**2 * sin(2 * t + seed) + 0.008 * sin(xx * 12 + seed) * a
        return (xx + 0.44 * pinch, side * (thick + wrinkle) + pinch, zz + sag)

    seg = 160
    steps = 28
    v = []
    f = []
    for j in range(2 * steps + 1):
        a = max(0.0004, 1 - abs(j - steps) / steps)
        v.extend(pos(i * tau / seg, a, -1 if j <= steps else 1) for i in range(seg))
        if j == 0:
            continue
        for i in range(seg):
            k = (j - 1) * seg + i
            next_index = (j - 1) * seg + (i + 1) % seg
            f.append((k, k + seg, next_index + seg, next_index))
    f.extend([tuple(reversed(range(seg))), tuple(range(len(v) - seg, len(v)))])
    o = geometry(n, v, f, m, True, True)
    s = tube(n + " seam", [pos(i * tau / seg, 1, 1) for i in range(seg)], 0.0024, m, True, 2)
    for ob in (o, s):
        ob.location = c
        ob.rotation_euler = rot


def fall(x, x0, r, drop):
    sign = 1 if x > 0 else -1
    s = max(0, abs(x) - x0)
    t = min(s / r, pi * 0.5)
    return (
        sign * (min(abs(x), x0) + r * sin(t) + max(0, s - r * pi * 0.5) * drop),
        r * (1 - cos(t)) + max(0, s - r * pi * 0.5),
    )


def bedding():
    for s in (-1, 1):
        for y in (-0.81, 0.83):
            cyl("Tapered foot", (s * 0.82, y, 0.098), 0.035, 0.166, "Spine", 0.009)
    volume("Recessed base", (0, 0.017, 0.155), 1.82, 2.095, 0.071, 0.091, "Spine", 0.011)
    volume("Lower welt", (0, 0.012, 0.207), 1.954, 2.206, 0.11, 0.136, "Dune", 0.018)
    volume(
        "Upholstered bed surround",
        (0, 0.012, 0.305),
        1.994,
        2.227,
        0.25,
        0.135,
        "Dune",
        0.046,
        n=16,
    )
    for z in (0.211, 0.401):
        tube(
            "Bed piping",
            [(x, y + 0.012, z) for x, y in rounded(1.988, 2.221, 0.133, 23)],
            0.0034,
            "Piping",
            True,
        )
    # Freestanding curved headboard, four upholstered flutes.
    volume(
        "Headboard", (0, 1.093, 0.762), 2.19, 1.269, 0.144, 0.158, "Dune", 0.024, plane="xz", n=20
    )
    for i in range(4):
        x = (i - 1.5) * 0.536
        volume(
            "Upholstered channel",
            (x, 1.007, 0.856),
            0.533,
            1.059,
            0.153,
            0.127,
            "Dune",
            0.04,
            plane="xz",
            n=20,
        )
        tube(
            "Headboard piping",
            [(x + a, 0.966, 0.856 + b) for a, b in rounded(0.536, 1.062, 0.129, 20)],
            0.0027,
            "Piping",
            True,
            2,
        )
    volume("Cotton liner", (0, -0.015, 0.484), 1.825, 1.98, 0.241, 0.106, "Sheets", 0.045)

    def duvet(u, v):
        x = (u - 0.5) * 2.485
        y = -1.179 + v * 1.701
        xx, dz = fall(x, 0.870, 0.138, 0.25)
        yy, ez = fall(y, 0.921, 0.118, 0.24)
        a = abs(x) / 1.3
        edge = smoothstep((a - 0.50) / 0.49)
        foot = smoothstep((-0.74 - y) / 0.55)
        folds = (
            0.015 * sin(y * 13 + x * 6)
            + 0.012 * cos(16 * x + y * 6)
            + 0.008 * sin(x * 26 - y * 7 + 0.7 * cos(y * 13))
        )
        wave = (
            0.006 * sin(34 * y + 4 * x + 1.2 * sin(x * 9))
            + 0.004 * cos(28 * x + 13 * y)
            + 0.0021 * sin(x * 70 + y * 22)
        )
        ripple = 0.02 * exp(-(((y - 0.28 - 0.057 * sin(x * 3)) / 0.082) ** 2)) - 0.018 * exp(
            -(((y - 0.37 - 0.036 * sin(x * 2)) / 0.042) ** 2)
        )
        z = 0.694 - max(ez, dz) - 0.12 * min(ez, dz) + wave + 0.54 * folds + ripple
        return (xx + (wave + folds) * edge, yy + foot * folds + 0.015 * sin(x * 5) * v**6, z)

    sheet("Down comforter", "Pearl", 145, 116, duvet, 0.026)
    for v in (0.0, 1.0):
        tube("Piqué edge", [duvet(j / 120, v) for j in range(121)], 0.0065, "Sheets", False, 3)

    def folded(u, v):
        t = duvet(u, 0.754 + v * 0.199)
        return (
            t[0],
            t[1] - 0.021 + 0.011 * cos(u * 18),
            t[2] + 0.043 + 0.016 * sin(pi * v) + 0.007 * sin(u * 13 + v * 3),
        )

    sheet("Turned-down sheet", "Sheets", 150, 34, folded, 0.042)
    tube("Turned fold edge", [folded(j / 130, 0) for j in range(131)], 0.012, "Sheets", False, 4)
    for i, s in enumerate((-1, 1)):
        pillow(
            "Large linen pillow",
            (0.437 * s, 0.717, 0.868),
            0.86,
            0.596,
            0.276,
            "Pearl",
            (-0.34, 0.062 * s, 0.046 * s),
            41 + i,
        )
        pillow(
            "Sand cushion",
            (0.38 * s, 0.477, 0.813),
            0.72,
            0.462,
            0.232,
            "Sand",
            (-0.34, -0.037 * s, -0.067 * s),
            77 + i,
        )
    pillow(
        "Sage bolster",
        (-0.058, 0.29, 0.813),
        0.61,
        0.305,
        0.178,
        "Pine",
        (-0.31, -0.044, 0.088),
        19,
    )

    def plaid(u, v):
        x = (u - 0.527) * 2.842
        y = -0.82 + 0.50 * v + 0.09 * math.sin(1.8 * x) + 0.028 * cos(4.7 * x - 0.5 * v)
        xx, dz = fall(x, 0.859, 0.172, 0.34)
        bend = smoothstep((abs(x) - 0.72) / 0.6)
        k = 0.027 * cos(v * 5 * pi + 0.88 * cos(x * 5) + x * 1.9) + 0.011 * sin(
            v * 11 * pi + 1.8 * sin(x * 7)
        )
        base = duvet(0.5 + x / 2.485, (y + 1.179) / 1.701)[2]
        height = (
            0.016
            + 0.53 * abs(k)
            + 0.005 * sin(x * 8)
            + 0.002 * sin(40 * x + 6 * v)
            + 0.002 * cos(x * 42 + v * 37)
        )
        z = base + height + 0.042 * bend
        return V((xx + k * bend, y + 0.028 * sin(6 * x + v), z))

    sheet("Knit throw", "Knit", 178, 115, plaid, 0.014)
    for row in [2, 3, 7, 94, 98]:
        tube(
            "Stripe",
            [plaid(j / 174, row / 100) + V((0, 0, 0.0014)) for j in range(175)],
            0.0019,
            "Thread",
            False,
            2,
        )
    for i in range(132):
        u = (i + 0.45) / 132
        loc = plaid(u, 0)
        dl = rnd.uniform(0.024, 0.043)
        dr = rnd.uniform(-0.014, 0.014)
        tube(
            "Fringe",
            [loc, loc + V((dr * 0.4, -0.014, -0.012)), loc + V((dr, -dl, -0.025))],
            0.0023,
            "Knit",
            False,
            1,
        )


def interior():
    block("Base floor", (0, -0.8, -0.069), (6, 7, 0.10), "Shadow")
    for i in range(38):
        y = i * 0.175 - 4.45
        for j in range(5):
            block(
                "Oak plank",
                (-4.2 + j * 1.83 + (i % 3) * 0.61, y, -0.0125),
                (1.829, 0.174, 0.025),
                "Oak",
                0.001,
            )
    volume("Wool rug", (0, -0.48, 0.013), 3.12, 2.944, 0.024, 0.065, "Carpet", 0.007)
    for k in range(12):
        tube(
            "Woven selvage",
            [
                (x, y - 0.48, 0.025)
                for x, y in rounded(3.094 - 0.008 * k, 2.917 - 0.008 * k, 0.056, 14)
            ],
            0.0016,
            "Sand",
            True,
            2,
        )
    for i in range(154):
        x = (i / 153 - 0.5) * 3.0
        tube(
            "Knot",
            [
                (x, -1.944, 0.018),
                (x, -1.962, 0.011),
                (x + rnd.uniform(-0.01, 0.01), -1.998 + rnd.uniform(-0.01, 0.01), 0.005),
            ],
            0.0046,
            "Carpet",
            False,
            1,
        )
    block("Rear wall", (0, 1.37, 1.55), (6.74, 0.22, 3.15), "Clay")
    block("Right wall", (2.75, -0.53, 1.55), (0.24, 4.0, 3.15), "Plane")
    block("Ceiling", (0, -0.44, 3.18), (6.8, 4.34, 0.19), "Plane")
    block("Trim", (0, 1.242, 0.062), (5.4, 0.039, 0.12), "Plinth", 0.006)
    block("Back right", (2.603, -0.41, 0.062), (0.039, 3.39, 0.12), "Plinth", 0.006)
    block("Wood slats backing", (1.838, 1.235, 1.55), (1.60, 0.05, 3.16), "Spine")
    for j in range(35):
        block(
            "Vertical walnut rib",
            (1.058 + 0.0455 * j, 1.192, 1.54),
            (0.037, 0.045, 3.092),
            "Walnut",
            0.0056,
        )
    block("Light slot", (1.016, 1.21, 1.55), (0.008, 0.025, 3.14), "Milk")
    block("Reveal edge", (1.037, 1.185, 1.55), (0.012, 0.042, 3.14), "Gold", 0.002)
    for s in (-1, 1):
        cx = 1.43 * s
        cy = 0.765
        cyl("Foot of table", (cx, cy, 0.084), 0.215, 0.145, "Spine", 0.009, n=84)
        cyl("Round bedside", (cx, cy, 0.312), 0.254, 0.41, "Walnut", 0.015, n=90)
        cyl("Travertine top", (cx, cy, 0.534), 0.279, 0.049, "Plane", 0.011, n=90)
        cyl("Brass trim", (cx, cy, 0.501), 0.261, 0.008, "Gold", 0.001, n=84)
        for k in range(54):
            t = tau * k / 54
            cyl(
                "Table reed",
                (cx + 0.25 * cos(t), cy + 0.25 * sin(t), 0.322),
                0.011,
                0.347,
                "Walnut",
                0.002,
                n=14,
            )
    # A warm pendant on a narrow brass stem.
    for i in range(2):
        x = 1.45 + 0.22 * i
        y = 0.81 - 0.15 * i
        z = 1.28 + 0.41 * i
        r = 0.145 - 0.046 * i
        cyl("Cord", (x, y, (3.12 + z) / 2), 0.0042, 3.12 - z, "Spine")
        cyl("Ferrule", (x, y, z + r + 0.094), 0.015, 0.227, "Gold", 0.004)
        oval("Opal glass", (x, y, z), (r,) * 3, "Milk", seg=48)
        cyl("Bulb collar", (x, y, z + r * 0.94), 0.051, 0.023, "Gold", 0.006)
    for n in range(2):
        block(
            "Book jacket",
            (1.429, 0.68, 0.58 + n * 0.042),
            (0.251, 0.171, 0.039),
            "Book" if n else "Cover",
            0.004,
            (0, 0, 0.14 * (-1) ** n),
        )
        block(
            "Book leaves",
            (1.423, 0.676, 0.58 + n * 0.042),
            (0.242, 0.175, 0.032),
            "Matte",
            0.003,
            (0, 0, 0.14 * (-1) ** n),
        )
    cx = -1.453
    cy = 0.72
    oval("Vase", (cx, cy, 0.716), (0.141, 0.138, 0.176), "Pot")
    cyl("Vase throat", (cx, cy, 0.889), 0.048, 0.113, "Pot", 0.008)
    cyl("Vase opening", (cx, cy, 0.947), 0.039, 0.003, "Shadow")
    for xoff, zoff in [
        (-0.274, 0.46),
        (0.146, 0.393),
        (0.028, 0.635),
        (-0.109, 0.464),
        (0.25, 0.32),
    ]:
        path = []
        phase = rnd.uniform(0, tau)
        for j in range(16):
            u = j / 15
            pos = V((cx + xoff * u**1.25, cy + 0.11 * u * sin(phase + 2 * u), 0.911 + zoff * u))
            path.append((*tuple(pos), 1.25 - u))
            if j < 4:
                continue
            t = phase + j * 2.39
            v = V((0.064 * cos(t), 0.059 * sin(t), 0.028 + rnd.random() * 0.033))
            d = pos + v
            rot = v.to_track_quat("Z", "Y").to_euler()
            oval(
                "Olive leaf",
                d,
                (0.0165, 0.0029, 0.062 * rnd.uniform(0.79, 1.16)),
                "Leaf" if j % 3 else "Olive",
                rot,
                14,
            )
            tube("Petiole", [pos, tuple(pos + v * 0.66)], 0.0013, "Twig", False, 1)
        tube("Branch", path, 0.0032, "Twig", False, 2)
    # Framed abstract landscape in relief.
    xx = -0.153
    zz = 2.052
    block("Picture frame", (xx, 1.225, zz), (1.385, 0.066, 0.853), "Spine", 0.007)
    block("Mount", (xx, 1.19, zz), (1.35, 0.007, 0.822), "Matte")
    block("Paper", (xx, 1.184, zz), (1.17, 0.007, 0.671), "Raku")
    cyl("Sun", (xx + 0.133, 1.174, zz + 0.081), 0.145, 0.009, "Sun", 0.0006, "y", n=112)
    for k, col in enumerate(("Silk", "Coffee", "Dark")):

        def band(u, v):
            x = u * 1.17 - 0.585
            y = (
                -0.076
                - k * 0.129
                + (0.114 + 0.041 * k) * sin(u * 3.6 + 1.0 + k * 1.76)
                + 0.038 * sin(6.6 * u + k)
            )
            return xx + x, 1.167 - 0.006 * k, zz - 0.336 + max(0.0, y + 0.336) * v

        sheet("Painted dune", col, 90, 2, band)
    block("Window", (-3.39, -0.91, 1.64), (0.08, 5.2, 3.14), "Sky")
    for i in range(4):
        block("Window mullion", (-2.609, 0.92 - 0.9 * i, 1.55), (0.08, 0.05, 3.2), "Bone", 0.004)

    def drapes(u, v):
        b = u * 13 * tau
        return (
            -2.193
            + 0.10 * cos(b)
            + 0.03 * sin(b * 2 + 0.4 * v)
            + 0.042 * sin(20 * u + 3 * v)
            - 0.054 * v,
            1.295 - u * 2.895,
            0.011 + 3.156 * v + 0.007 * cos(19 * u),
        )

    drape = sheet("Sheer curtain", "Fog", 402, 13, drapes, 0.002)
    drape.visible_shadow = False
    bulb("Daylight", (-2.03, -0.48, 1.97), (0, 0.31, 0.52), 202, (1.48, 2.16), (1.0, 0.95, 0.89))
    bulb(
        "Ceiling bounce",
        (0.15, -0.91, 2.773),
        (0, 0.328, 0.6),
        48,
        (2.3, 1.45),
        (0.975, 0.87, 0.79),
    )
    bulb("Bounce", (1.52, -2.61, 1.31), (0, 0.26, 0.56), 54, (1.93, 2.04), (0.892, 0.938, 1.0))
    bulb(
        "Pendant glow", (1.49, 0.914, 1.23), (1.49, 1.44, 0.9), 6.2, (0.58, 0.65), (1.0, 0.51, 0.19)
    )
    bulb(
        "Recess wash", (1.009, 1.133, 1.59), (0.80, 1.28, 1.58), 5.9, (0.04, 2.84), (1, 0.58, 0.25)
    )
    su = bpy.data.lights.new("Sunbeam", "SUN")
    su.energy = 2.06
    su.angle = 0.098
    su.color = (1, 0.834, 0.589)
    sun = bpy.data.objects.new("Sunbeam", su)
    sc.collection.objects.link(sun)
    sun.rotation_euler = V((0.92, 0.56, -0.39)).to_track_quat("-Z", "Y").to_euler()
    # Broad daylight enters between architectural shadows.
    for j in range(3):
        blind = block(
            "Sun shade", (-2.435, -2.44 + j * 0.62, 1.4), (0.07, 0.131 + 0.068 * j, 3.34), "Spine"
        )
        blind.visible_camera = False


def camera():
    c = bpy.data.cameras.new("40 mm")
    o = bpy.data.objects.new("Front view", c)
    sc.collection.objects.link(o)
    sc.camera = o
    o.location = (1.34, -4.334, 1.512)
    # Keep vertical lines straight and use a shifted lens.
    o.rotation_euler = (V((-0.04, -0.09, 1.512)) - o.location).to_track_quat("-Z", "Y").to_euler()
    c.lens = 37.5
    c.shift_y = -0.139
    c.clip_start = 0.025
    c.clip_end = 80
    return o


def run():
    t0 = time.perf_counter()
    mats()
    interior()
    bedding()
    camera()
    sc.render.resolution_x = 850
    sc.render.resolution_y = 638
    sc.cycles.samples = 6
    sc.cycles.adaptive_min_samples = 3
    if "final" in sys.argv:
        sc.render.resolution_x = 2000
        sc.render.resolution_y = 1500
        sc.cycles.samples = 22
        sc.cycles.adaptive_min_samples = 6
        sc.render.filepath = "//Dune.png"
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(
            filepath=str(cache / "Dune.blend"), compress=True, relative_remap=True
        )
    else:
        sc.render.filepath = str(cache / "preview.png")
    print(len(sc.objects), "objects", flush=True)
    if "save-only" not in sys.argv:
        bpy.ops.render.render(write_still=True)
    print(round(time.perf_counter() - t0, 1), "seconds", flush=True)


if __name__ == "__main__":
    run()
