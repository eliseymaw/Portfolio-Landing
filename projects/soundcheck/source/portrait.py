"""A second, portrait virtual camera. Leave the rig and the lights untouched."""
import bpy,sys,os,time,math
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
p=Path(__file__).resolve().parent
os.chdir(p)
orig=Path(os.getenv('DINO_SOURCE',str(p))).resolve()
out=p/'portrait'
out.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(orig/'Fossil.blend'))
s=bpy.context.scene
s.name='Portrait booth'
cam=s.camera;cam.animation_data_clear();cam.data.animation_data_clear()
cam.data.sensor_fit='VERTICAL';cam.data.sensor_height=36
s.render.resolution_x=720;s.render.resolution_y=1280;s.render.resolution_percentage=int(os.getenv('SCALE','100'))
s.cycles.samples=int(os.getenv('SP','6'))
s.render.use_persistent_data=True;s.render.threads_mode='FIXED';s.render.threads=6
s.frame_start=7;s.frame_end=72
def lerp(a,b,t):
    return Vector(a).lerp(Vector(b),t)
def ease(a):
    t=min(1,max(0,a))
    return t*t*(3-2*t)
for f in range(7,73):
    s.frame_set(f)
    u=ease((f-7)/40)
    v=ease((f-58)/16)
    if f<58:
        xyz=lerp((6.46,-8.51,3.44),(7.22,-6.76,3.093),u)
        aim=lerp((2.26,.084,2.77),(2.62,-.17,3.42),u)
        cam.data.lens=44+11*u
    else:
        xyz=lerp((5.667,-6.97,2.915),(6.16,-7.26,3.14),v)
        aim=lerp((2.81,-.19,3.69),(2.79,-.205,3.64),v)
        cam.data.lens=63-1.6*v
    cam.location=xyz
    cam.rotation_euler=(aim-xyz).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert(data_path='location',frame=f)
    cam.keyframe_insert(data_path='rotation_euler',frame=f)
    cam.data.keyframe_insert(data_path='lens',frame=f)
    bpy.context.view_layer.update()
    if 'box' in sys.argv and f in (7,14,24,32,39,45,58,66,71):
        deps=bpy.context.evaluated_depsgraph_get()
        vs=[]
        for o in s.objects:
            if o.type=='MESH' and o.vertex_groups and o.vertex_groups[0].name in ('Skull','Jaw'):
                eo=o.evaluated_get(deps)
                vs.extend([world_to_camera_view(s,cam,eo.matrix_world@v.co) for v in list(eo.data.vertices)[::10]])
        print(f,[(round(min(x),3),round(max(x),3)) for x in zip(*vs)][:2],flush=True)
for arg in sys.argv[1:]:
    if not arg.isdigit():continue
    i=int(arg)
    tag='v' if s.render.resolution_percentage==100 else 'test'
    target=out/(tag+str(i).zfill(2)+'.png')
    if target.is_file() and target.stat().st_size>10000 and target.read_bytes()[-8:-4]==b'IEND' and 'force' not in sys.argv:continue
    then=time.perf_counter()
    s.frame_set(i);s.render.filepath=str(target)
    bpy.ops.render.render(write_still=True)
    print(i,time.perf_counter()-then,flush=True)
