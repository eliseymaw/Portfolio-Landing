"""Check both STL files for non-adjacent triangle overlaps in an independent mesh reader."""

from pathlib import Path
import bpy
import json
from mathutils.bvhtree import BVHTree

root = Path(__file__).absolute().parent / "build"
log = []
for name in ("Tide", "Fold"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(
        filepath=str(root / (name + ".stl")),
        global_scale=1,
        forward_axis="Y",
        up_axis="Z",
    )
    ob = bpy.context.object
    vertices = [v.co.copy() for v in ob.data.vertices]
    faces = [tuple(f.vertices) for f in ob.data.polygons]
    tree = BVHTree.FromPolygons(vertices, faces, all_triangles=True, epsilon=0.0)
    separate = [
        (i, j)
        for i, j in tree.overlap(tree)
        if j > i and set(faces[i]).isdisjoint(faces[j])
    ]
    summary = {
        "name": name,
        "vertices": len(vertices),
        "faces": len(faces),
        "non_adjacent_overlaps": len(separate),
    }
    print(summary, "first results", separate[:5])
    log.append(summary)
    assert not separate and len(faces) > 100000
(root / "mesh-inspection.json").write_text(json.dumps(log, indent=2))
