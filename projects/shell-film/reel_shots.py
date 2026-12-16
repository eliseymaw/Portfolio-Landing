from studio import *
from time import perf_counter

t0 = perf_counter()
body()
arms()
collar()
badge()
cam = setup()
sc.render.threads = 4
sc.render.resolution_x = 1024
sc.render.resolution_y = 1024
sc.cycles.samples = 6
sc.render.filepath = "//shots/"
sc.frame_start = 1
sc.frame_end = 45
sc.render.fps = 30
turn = cache / "turn"
turn.mkdir(exist_ok=True)
dye("Flame")
for j in range(45):
    v = j / 44
    rate = v * v * (3 - 2 * v)
    angle = -18 + 345 * rate + 33 * v
    orbit(
        cam,
        angle,
        6 + 8 * sin(v * pi),
        target=(0, 0, 0.423),
        scale=1.2 - 0.098 * sin(v * pi) ** 4,
    )
    cam.keyframe_insert(data_path="rotation_euler", frame=j + 1)
    cam.keyframe_insert(data_path="location", frame=j + 1)
    cam.data.keyframe_insert(data_path="ortho_scale", frame=j + 1)
bpy.context.preferences.filepaths.save_version = 0
sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(
    filepath=str(cache / "Turntable.blend"), compress=True, relative_remap=True
)
for j in range(45):
    source = turn / f"angle-{j:03}.png"
    if source.is_file() and source.read_bytes()[-8:-4] == b"IEND":
        continue
    sc.frame_set(j + 1)
    sc.render.filepath = str(source)
    bpy.ops.render.render(write_still=True)
    print(f"Angle {j + 1} of 45, elapsed {perf_counter() - t0:.1f} s", flush=True)
