from room import *
from time import perf_counter

t = perf_counter()
build()
sc.render.threads = 5
sc.cycles.adaptive_threshold = 0.033
sc.cycles.adaptive_min_samples = 9
for view, scheme in [("Room", "Lagoon"), ("Close", "Lagoon"), ("Front", "Sunset")]:
    target = cache / f"catalogue-{view}-{scheme}.png"
    if (
        target.exists()
        and target.stat().st_size > 50000
        and target.read_bytes()[-8:-4] == b"IEND"
    ):
        continue
    shot(view, scheme, 100, 48, tag="catalogue")
    print(
        "Finished", view, scheme, "in", round(perf_counter() - t), "seconds", flush=True
    )
camera("Front")
palette("Sunset")
sc.render.filepath = "//pictures/"
bpy.ops.wm.save_as_mainfile(
    filepath=str(cache / "Apricot.blend"), compress=True, relative_remap=True
)
