"""Two original freeform studies, defined as tensor-product periodic cubic splines in mm."""

import numpy as np
from math import cos, sin, pi

names = ("Tide", "Fold")
nu, nv = 32, 16


def pole(name, u, v):
    a = cos(u)
    b = sin(u)
    if name == "Tide":
        # Heavier at the foot, offset eye and a turning ridge.
        radius = 93 + 6 * cos(3 * u - 0.45) + 4.8 * sin(2 * u - 0.4) - 5 * b
        width = 43 - 19 * b + 9 * sin(2 * u + 0.3) - 6 * a
        depth = 35 - 12 * b + 4 * cos(2 * u + 0.24)
        angle = 0.72 * cos(u - 0.52) + 0.4 * sin(2 * u)
        sx, sz = 0.945, 1.27
        y = 23 * sin(2 * u - 0.17) + 4 * b
        shear = 0.148
        ridge = 1 + 0.088 * cos(3 * v - 0.6 + u)
    elif name == "Fold":
        radius = 94 + 18 * cos(3 * u - 0.9) + 5 * sin(2 * u + 0.42)
        width = 37 - 8 * cos(3 * u - 0.64) + 10 * cos(u + 0.9)
        depth = 31 + 4 * sin(2 * u)
        sx, sz = 1.28, 1.02
        y = 32 * sin(3 * u - 0.46) + 9 * sin(u - 0.4)
        shear = -0.081
        ridge = 1 + 0.135 * cos(4 * v)
        # One full turn of the control frame keeps both parameter seams aligned.
        angle = u + 0.55 * sin(3 * u - 0.4)
    else:
        raise KeyError(name)
    dx = width * ridge * cos(v)
    dy = depth * ridge * sin(v)
    radial = radius + dx * cos(angle) - dy * sin(angle)
    y -= dx * sin(angle) + dy * cos(angle)
    return (sx * radial * (a + shear * b), y, sz * radial * b)


def poles(name):
    pts = np.array(
        [
            [pole(name, i * 2 * pi / nu, j * 2 * pi / nv) for j in range(nv)]
            for i in range(nu)
        ]
    )
    pts -= 0.5 * (pts.max((0, 1)) + pts.min((0, 1)))
    return np.pad(pts, ((0, 3), (0, 3), (0, 0)), mode="wrap")
