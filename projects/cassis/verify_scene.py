"""Verify the standalone scene without enabling embedded scripts. Run with bpy 5.3."""

import math
from itertools import pairwise
from pathlib import Path

import bpy

path = Path(__file__).resolve().parent / "build" / "Cassis.blend"
bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
sc = bpy.context.scene
assert sc.render.filepath.startswith("//")
assert sc.frame_start == 1 and sc.frame_end == 96
assert sc.render.fps == 24 and sc.render.fps_base == 1
assert sc.camera is not None
assert len(sc.objects) == 871
assert not bpy.data.libraries and not bpy.data.texts
assert all(im.source in ("VIEWER", "GENERATED") or im.packed_file for im in bpy.data.images)
assert not bpy.utils.blend_paths(absolute=False, packed=False)
samples = []
for f in range(1, 98):
    sc.frame_set(f)
    c = sc.camera
    samples.append((c.location.copy(), c.rotation_euler.copy(), c.data.dof.focus_distance))
    assert all(
        math.isfinite(x) for x in (*c.location, *c.rotation_euler, c.data.dof.focus_distance)
    )
    assert c.data.dof.focus_distance > 15
assert (samples[0][0] - samples[-1][0]).length < 0.0001
assert max(abs(a - b) for a, b in zip(samples[0][1], samples[-1][1])) < 0.0001
assert abs(samples[0][2] - samples[-1][2]) < 0.0001
steps = [(b[0] - a[0]).length for a, b in pairwise(samples)]
assert (samples[24][0] - samples[72][0]).length > 14
assert min(steps) > 0.02 and max(steps) < 0.91
print(f"Cassis | 96 frames, 24 fps | {min(steps):.2f}–{max(steps):.2f} cm per frame | closed path")
