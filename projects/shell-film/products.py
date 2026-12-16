from studio import *

body()
arms()
collar()
badge()
cam = setup()
orbit(cam)
dye("Jet")
sc.render.threads = 3
bpy.context.preferences.filepaths.save_version = 0
sc.render.filepath = "//stills/"
bpy.ops.wm.save_as_mainfile(
    filepath=str(cache / "Shell-07.blend"), compress=True, relative_remap=True
)
views = [
    ("front", 0, 4, (0, 0, 0.42), 1.217),
    ("side", -38, 7, (0, 0, 0.42), 1.217),
    ("rear", 166, 8, (0, 0, 0.42), 1.217),
    ("detail", -9, 11, (0.025, -0.054, 0.598), 0.565),
]
for name, angle, el, target, scale in views:
    for color in ("Flame", "Jet", "Cobalt"):
        label = color + "-" + name
        if not (cache / (label + ".png")).exists():
            shot(label, color, angle, el, 1152, 14, target, scale)
            print("Studio render", label, flush=True)
