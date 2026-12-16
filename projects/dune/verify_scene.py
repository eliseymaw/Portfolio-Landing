"""Check the packed original bedroom scene with bpy 5.3."""

from pathlib import Path

import bpy

path = Path(__file__).resolve().parent / "build" / "Dune.blend"
bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
sc = bpy.context.scene
assert sc.render.filepath == "//Dune.png"
assert sc.camera is not None
assert sc.render.resolution_x == 2000 and sc.render.resolution_y == 1500
assert sc.render.resolution_percentage == 100
assert len(sc.objects) == 852
assert not bpy.data.libraries and not bpy.data.texts
assert not bpy.utils.blend_paths(absolute=False, packed=False)
assert sum(o.name.startswith("Upholstered channel") for o in sc.objects) == 4
assert all(bpy.data.materials.get(n) is not None for n in ("Dune", "Piping", "Knit", "Thread"))
print("Verified 852 objects, four upholstered sections, 2000 by 1500, no missing external files")
