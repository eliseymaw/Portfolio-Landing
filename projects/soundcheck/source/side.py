"""Only render the frames of the original side view visible in the landscape edit."""
from pathlib import Path
import bpy,time
root=Path(__file__).resolve().parent
frames=root/'frames'
frames.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'Fossil.blend'),load_ui=False,use_scripts=False)
sc=bpy.context.scene
assert sc.name=='Turn and call'
sc.render.resolution_percentage=100
sc.cycles.samples=9
sc.render.use_persistent_data=True
sc.render.threads_mode='FIXED'
sc.render.threads=6
for f in list(range(1,45))+list(range(58,72)):
    output=frames/f'shot-{f:03}.png'
    if output.is_file() and output.stat().st_size>10000 and output.read_bytes()[-8:-4]==b'IEND':continue
    sc.frame_set(f);sc.render.filepath=str(output)
    bpy.ops.render.render(write_still=True)
