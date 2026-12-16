"""Visible parameter lines from the exported 3DM, culled using the checked STL surface."""

from pathlib import Path
import math, json
import bpy
import rhino3dm as r
from mathutils import Vector
from mathutils.bvhtree import BVHTree

build = Path(__file__).absolute().parent / "build"
for name in ["Tide", "Fold"]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(
        filepath=str(build / (name + ".stl")),
        global_scale=1,
        forward_axis="Y",
        up_axis="Z",
    )
    ob = bpy.context.object
    vertices = [v.co.copy() for v in ob.data.vertices]
    faces = [tuple(f.vertices) for f in ob.data.polygons]
    tree = BVHTree.FromPolygons(vertices, faces, all_triangles=True, epsilon=0.0)
    native = r.File3dm.Read(str(build / (name + ".3dm")))
    geom = next(iter(native.Objects)).Geometry
    surface = next(iter(geom.Surfaces))

    def point(u, v):
        q = surface.PointAt(u, v)
        return Vector((q.X, q.Y, q.Z))

    curves = []
    for i in range(32):
        curves.append([point(i, j / 8) for j in range(129)])
    for i in range(16):
        curves.append([point(j / 8, i) for j in range(257)])
    views = {}
    for view, horizontal, direction in [
        ("Front", 0, Vector((0, -1, 0))),
        ("Right", 1, Vector((1, 0, 0))),
    ]:

        def visible(q):
            h, _, _, d = tree.ray_cast(q + direction * 400, -direction, 401.0)
            return h is not None and d > 399.76

        paths = []
        for curve in curves:
            segment = []
            for q in curve:
                if visible(q):
                    segment.append((round(q[horizontal], 3), round(q.z, 3)))
                else:
                    if len(segment) > 1:
                        paths.append(segment)
                    segment = []
            if len(segment) > 1:
                paths.append(segment)
        adjacent = {}
        for i, face in enumerate(faces):
            front = ob.data.polygons[i].normal.dot(direction) > 0
            for pair in ((face[0], face[1]), (face[1], face[2]), (face[2], face[0])):
                edge = tuple(sorted(pair))
                if edge in adjacent:
                    if adjacent.pop(edge) != front:
                        a, b = vertices[edge[0]], vertices[edge[1]]
                        if visible((a + b) * 0.5):
                            paths.append(
                                [
                                    (round(q[horizontal], 3), round(q.z, 3))
                                    for q in (a, b)
                                ]
                            )
                else:
                    adjacent[edge] = front
        assert not adjacent
        views[view] = paths
    (build / (name + "-views.json")).write_text(
        json.dumps(views, separators=(",", ":"))
    )
    print(name, [len(v) for v in views.values()])
