"""Fresh reaction shot for the T-rex. Native 3-D camera and bone transforms."""
import bpy,sys,os,time,json,math
from math import radians
from pathlib import Path
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parent
os.chdir(root)
folder=root/'reaction';folder.mkdir(exist_ok=True)
original=Path(os.getenv('DINO_SOURCE',str(root))).resolve()
bpy.ops.wm.open_mainfile(filepath=str(original/'Fossil.blend'))
sc=bpy.context.scene
sc.name='Could you repeat that'
rig=bpy.data.objects['Fossil rig'];cam=sc.camera
sc.frame_set(76)
for ob in [rig,cam,cam.data]:ob.animation_data_clear()
sc.frame_end=27
sc.render.resolution_x=1440;sc.render.resolution_y=1184;sc.render.resolution_percentage=int(os.getenv('SCALE','100'))
sc.cycles.samples=int(os.getenv('SP','6'))
sc.render.use_persistent_data=True
sc.render.threads_mode='FIXED';sc.render.threads=6
cam.data.lens=55
cam.data.dof.use_dof=True;cam.data.dof.aperture_fstop=3.1
def pose(name,pitch,yaw,roll,f):
    p=rig.pose.bones[name]
    r=p.bone.matrix_local.to_3x3()
    p.rotation_mode='QUATERNION'
    rr=Matrix.Rotation(radians(yaw),3,'Z')@Matrix.Rotation(radians(pitch),3,'Y')@Matrix.Rotation(radians(roll),3,'X')
    p.rotation_quaternion=(r.inverted()@rr@r).to_quaternion()
    p.keyframe_insert(data_path='rotation_quaternion',frame=f,group=name)
def curve(f,keys):
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if f<=b:
            t=max(0,(f-a)/(b-a))
            return x+(y-x)*t*t*(3-2*t)
    return keys[-1][1]
for f in range(1,28):
    yaw=curve(f,[(1,-21),(5,-24),(13,-39),(18,-39),(26,-43)])
    pitch=curve(f,[(1,-4),(6,2),(13,5),(21,4),(24,-.7),(27,3)])
    roll=curve(f,[(1,-1),(7,1),(14,-13),(18,-11),(26,-10)])
    jaw=curve(f,[(1,27),(3,24),(7,1.4),(9,2.1),(13,1.2),(19,1.2),(22,9),(24,10.5),(27,1.5)])
    bend=curve(f,[(1,2),(9,-5),(17,-3),(22,-1),(27,-2)])
    pose('Root',0,0,0,f);pose('Neck01',bend,.235*yaw,roll*.22,f)
    pose('Neck02',-.73*bend,.225*yaw,roll*.28,f)
    pose('Skull',pitch-.27*bend,.54*yaw,roll*.50,f);pose('Jaw',jaw,0,0,f)
    u=curve(f,[(1,0),(18,1)])
    who=Vector((2.801-.058*u,-.566-.192*u,3.647+.055*u))
    xyz=Vector((7.835-.03*u,-5.10+.23*u,3.663+.21*u))
    cam.location=xyz;cam.rotation_euler=(who-xyz).to_track_quat('-Z','Y').to_euler()
    cam.data.dof.focus_distance=(who-xyz).length-.12
    cam.keyframe_insert(data_path='location',frame=f)
    cam.keyframe_insert(data_path='rotation_euler',frame=f)
    cam.data.dof.keyframe_insert(data_path='focus_distance',frame=f)
rig.animation_data.action.name='Hesitate'
sc.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
sc.render.filepath='//render/Reply-'
if 'save' in sys.argv:bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Reply.blend'),compress=True,relative_remap=True)
for arg in sys.argv[1:]:
 if not arg.isdigit():continue
 t=time.perf_counter();i=int(arg)
 sc.frame_set(i);bpy.context.view_layer.update()
 tag=('r' if sc.render.resolution_percentage==100 else 'test')+str(i).zfill(2)
 sc.render.filepath=str(folder/(tag+'.png'))
 bpy.ops.render.render(write_still=True)
 print(i,time.perf_counter()-t,flush=True)
