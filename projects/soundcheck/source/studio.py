"""Soft-shouldered studio monitor with headphones and a mechanical shock mount.
Run with bpy 5.3. All shapes, materials, lighting and poses are constructed here.
The face is a live display. Its glass corners are projected for each mechanical pose.
"""
import bpy,math,sys,os,json,time
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi,radians
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parent
os.chdir(root)
folder=root/'studio'
folder.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
S=bpy.context.scene; R=S.render
S.name='Studio 03'
S.world=bpy.data.worlds.new('Midnight')
S.world.node_tree.nodes.get('Background').inputs[0].default_value=(.084,.154,.24,1)
S.world.node_tree.nodes.get('Background').inputs[1].default_value=.28
R.engine='CYCLES'; R.fps=24
R.threads_mode='FIXED';R.threads=7;R.use_persistent_data=True
R.image_settings.file_format='PNG'; R.image_settings.color_mode='RGB'; R.image_settings.compression=11
R.resolution_x=R.resolution_y=int(os.getenv('SIZE','1664'));R.resolution_percentage=100
S.cycles.samples=int(os.getenv('SP','10'));S.cycles.use_denoising=True
S.cycles.use_adaptive_sampling=False; S.cycles.use_animated_seed=False
S.cycles.max_bounces=4;S.cycles.diffuse_bounces=2;S.cycles.glossy_bounces=2
S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast'
S.view_settings.exposure=.17
def rgb(v):return tuple((int(v[i:i+2],16)/255)**2.2 for i in [0,2,4])
def mat(n,color,r=.42,metal=0,emit=0):
 m=bpy.data.materials.new(n);p=m.node_tree.nodes.get('Principled BSDF')
 c=rgb(color);p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=metal
 if emit:p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=emit
 return m
yellow=mat('Taxi enamel','FAA53A',.28,.19);edge=mat('Safety orange','BA4A17',.31,.45)
black=mat('Midnight rubber','192329',.49,.12);dark=mat('Stamped steel','29383E',.30,.51)
leather=mat('Earpad','171617',.49);brass=mat('Champagne','D19B62',.23,.83)
silver=mat('Aluminium','BAC3C2',.29,.83);grey=mat('Faders','889599',.29,.54)
screen=mat('CRT','081821',.29,.14,.12)
ss=screen.node_tree.nodes.get('Principled BSDF'); ss.inputs['Specular IOR Level'].default_value=.14
red=mat('Red key','D62D22',.28,.11);hot=mat('Tally','FF4621',.28,0,4)
light=mat('Pilot lamps','FFB53E',.3,0,4.0);mint=mat('Gain','47EACC',.34,0,2.4)
wood=mat('Maple console','764331',.53,.1);slat=mat('Oak','784433',.56)
felt=mat('Acoustic liner','13323B',.72);ivory=mat('Ivory keys','EDDABB',.34,.15)
darkled=mat('Unlit','422920',.31,.28)
def empty(n,p):
 ob=bpy.data.objects.new(n,None);bpy.context.collection.objects.link(ob);ob.location=p;return ob
pivot=empty('Elastic joint',(0,0,.49))
moving=True
def put(n,ob,m,b=0,smooth=True):
 ob.name=n;ob.data.materials.append(m)
 if smooth:
  for f in ob.data.polygons:f.use_smooth=True
 if b>0:
  mod=ob.modifiers.new('Roundover','BEVEL');mod.segments=5;mod.width=b
  mod.harden_normals=True
  w=ob.modifiers.new('Face weighting','WEIGHTED_NORMAL');w.keep_sharp=True
 if moving:ob.parent=pivot;ob.location-=pivot.location
 return ob
def box(n,x,y,z,w,d,h,m,b=0,ang=(0,0,0)):
 bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z))
 ob=bpy.context.object;ob.dimensions=(w,d,h);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 ob.rotation_euler=ang
 return put(n,ob,m,b,bool(b))
def cyl(n,x,y,z,r,d,m,b=0,axis='z',segs=64):
 rot={'z':(0,0,0),'y':(pi/2,0,0),'x':(0,pi/2,0)}[axis]
 bpy.ops.mesh.primitive_cylinder_add(vertices=segs,radius=r,depth=d,location=(x,y,z),rotation=rot)
 return put(n,bpy.context.object,m,b)
def ring(n,x,y,z,r,t,m,axis='x'):
 rot={'z':(0,0,0),'y':(pi/2,0,0),'x':(0,pi/2,0)}[axis]
 bpy.ops.mesh.primitive_torus_add(major_radius=r,minor_radius=t,major_segments=64,minor_segments=12,location=(x,y,z),rotation=rot)
 return put(n,bpy.context.object,m)
def wire(n,points,r,m):
 c=bpy.data.curves.new(n,'CURVE');c.dimensions='3D';c.resolution_u=9;c.bevel_depth=r;c.bevel_resolution=4
 a=c.splines.new('BEZIER');a.bezier_points.add(len(points)-1)
 for e,v in zip(a.bezier_points,points):e.co=v;e.handle_left_type='AUTO';e.handle_right_type='AUTO'
 ob=bpy.data.objects.new(n,c);bpy.context.collection.objects.link(ob);c.materials.append(m)
 if moving:ob.parent=pivot;ob.location=-pivot.location
 return ob
def screw(x,y,z):
 cyl('Rivet',x,y,z,.037,.018,brass,.005,'y',28);box('Slot',x,y-.011,z,.047,.005,.009,black,.002,(0,.6,0))
# Steel monitor, gently protruding bezel, curved rails, pilot and ventilated grille.
box('Rear cap',0,.112,1.465,2.38,1.10,1.837,edge,.205)
box('Seal',0,-.053,1.465,2.425,.945,1.86,dark,.202)
box('Cabinet',0,-.197,1.465,2.445,.865,1.879,yellow,.215)
box('Recess',0,-.504,1.711,2.19,.347,1.204,brass,.162)
box('Display surround',0,-.542,1.72,2.147,.376,1.158,black,.174)
box('Phosphor glass',0,-.632,1.72,1.965,.220,.989,screen,.108)
for side in [-1,1]:
 for z in [1.052,2.267]:screw(side*1.013,-.630,z)
for i in range(10):box('Speaker slot',-.567+.065*i,-.637,.879,.035,.038,.208,black,.017)
for i in range(3):
 cyl('Knob recess',.286+i*.265,-.634,.879,.119,.047,dark,.017,'y')
 cyl('Knob',.286+i*.265,-.682,.879,.095,.123,[ivory,ivory,red][i],.014,'y')
 a=[-.4,.2,.91][i]
 box('Index',.286+i*.265+.039*sin(a),-.746,.879+.039*cos(a),.013,.009,.077,black,.003,(0,a,0))
cyl('Tally frame',-.853,-.637,.878,.119,.06,brass,.018,'y')
cyl('Recording pilot',-.853,-.676,.878,.081,.065,hot,.024,'y')
for side in [-1,1]:
 for x,r,d,m,b in [(1.241,.501,.20,leather,.088),(1.389,.458,.165,dark,.056),(1.477,.426,.116,brass,.043),(1.526,.393,.125,black,.054),(1.587,.284,.071,edge,.035),(1.623,.224,.036,dark,.015)]:
  cyl('Headset',x*side,0,1.592,r,d,m,b,'x')
 ring('Earcup seam',side*1.34,0,1.592,.406,.022,yellow)
 ring('Driver ring',side*1.645,0,1.592,.171,.011,brass)
 box('Hanger',side*1.445,0,2,.119,.246,.602,dark,.046)
 for y in [-.129,.129]:
  pts=[(side*1.461,y,2.106),(side*1.315,y,2.535),(side*.879,y,2.785),(side*.336,y,2.859),(0,y,2.864)]
  wire('Sprung steel hoop',pts,.029,brass)
 box('Slider',side*1.428,0,2.269,.142,.352,.198,black,.05,(0,-.155*side,0))
box('Cushioned headband',0,0,2.849,1.476,.399,.18,leather,.088)
box('Stitched band',0,0,2.925,1.282,.34,.045,edge,.019)
moving=False
# Foot, suspension and desk
for z,r,d,m,b in [(.047,.69,.095,black,.035),(.119,.652,.086,dark,.026),(.171,.491,.049,brass,.019),(.31,.252,.315,silver,.033),(.456,.33,.16,black,.047),(.531,.431,.073,edge,.018)]:cyl('Stand',0,0,z,r,d,m,b)
for j in range(3):ring('Bellows',0,0,.26+j*.056,.266,.027,black,'z')
box('Worktop',0,.6,-.139,19,5.9,.26,wood,.075)
box('Console',0,-1.47,.012,9.40,1.398,.087,dark,.043)
for j in range(-10,11):
 x=j*.377
 box('Channels',x,-1.5,.049,.35,1.265,.08,black,.02)
 box('Fader rail',x,-1.674,.095,.035,.8,.013,grey,.006)
 box('Fader',x,-1.77+.198*sin(j*2.7),.132,.212,.126,.086,red if j in [-6,-2,4] else ivory,.018)
 cyl('Trim',x,-1.129,.16,.105,.17,dark,.019)
 cyl('Trim cap',x,-1.129,.246,.082,.022,grey,.008)
 for l in range(4):box('LED',x-.09+l*.06,-.937,.093,.044,.058,.016,[mint,mint,light,darkled][l if j%3 else 3],.005)
# Recording room beyond the console
box('Studio wall',0,4.5,2.1,24,.4,14,felt)
for j in range(-32,33):
 if -6<j<8:continue
 box('Acoustic strip',j*.236,4.19,2.3,.142,.135,9,slat if j%3 else wood,.02)
for x in [-2.84,2.84]:
 box('Monitor speaker',x,1.033,1.107,1.32,.803,2.21,black,.093)
 for z,r in [(1.434,.46),(.539,.278)]:
  for y,k,m in [(.628,1.13,dark),(.586,.95,black),(.546,.53,dark),(.508,.36,brass)]:cyl('Cone',x,y,z,r*k,.068,m,.032,'y')
  ring('Surround',x,.535,z,r*.862,.049,leather,'y')
 cyl('Power',x-.413,.594,.188,.032,.04,light,.012,'y')
for x in [-3.88,3.8]:
 box('Light bar',x,3.90,1.98,.049,.09,6,light,.021)
# Capsule above operator's desk
x=-2.016
cyl('Talkback foot',x,-.671,.054,.299,.099,dark,.037)
cyl('Talkback column',x,-.671,.397,.036,.68,brass,.006)
wire('Neck',[(x,-.671,.59),(x,-.682,.759),(x+.124,-.721,.941),(x+.193,-.751,1.076)],.042,black)
x+=.193
box('Ribbon microphone',x,-.744,1.305,.31,.267,.494,silver,.127)
for i in range(7):
 box('Ribbon slots',x,-.877,1.161+i*.047,.215-.015*abs(i-3),.015,.024,black,.007)
box('Mic badge',x,-.888,1.303,.042,.022,.286,brass,.009)
def lamp(name,xyz,aim,power,size,col):
 data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=rgb(col)
 ob=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(ob)
 ob.location=xyz;ob.rotation_euler=(Vector(aim)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
lamp('Window',(-3.9,-3.9,5.25),(0,0,1.58),488,3.7,'FFE1B7')
lamp('Bounce',(3.61,-4.88,2.415),(0,0,1.31),290,3.95,'A1D9FF')
lamp('Cold rim',(-.34,2,4.81),(0,0,1.873),575,2.88,'77C8FF')
lamp('Edge',(3.4,.344,3.128),(0,0,1.46),183,1.52,'FF9D54')
lamp('Wall',(-2,1.6,2.8),(.09,4,2.36),181,3.8,'72D8FF')
cd=bpy.data.cameras.new('Studio');cam=bpy.data.objects.new('Studio',cd);bpy.context.collection.objects.link(cam);S.camera=cam
cam.location=(.979,-9.41,2.595);cam.rotation_euler=(Vector((-.069,0,1.445))-cam.location).to_track_quat('-Z','Y').to_euler()
cd.lens=54.1;cd.dof.use_dof=True;cd.dof.focus_distance=(Vector((0,-.67,1.55))-cam.location).length;cd.dof.aperture_fstop=1.5;cd.dof.aperture_blades=9
# Rotations in degrees at joint. Streamlined holds are animated on the display in post.
poses=[(0,0,0),(2,-2,-1),(4,-4,-1.7),(6,-5,-2.5),(9,-4,-2.8),(14,-2,-3.1),(19,1,-2.1),(22,3,-1),(23,3.6,.6),(22,3,1.3),(19,2,.9),(16,1,.6),(13,0,0),(10,-1,-.7),(7,-2,-.8),(4,-1,-.6),(1,0,0),(-2,.8,.6),(-3,.7,.5),(-3,0,.4),(-2,-.5,.3),(-1,0,0),(0,0,0),(0,-3,0),(0,-5,0),(0,-7,0),(0,-8,0)]
for j,v in enumerate(poses):
 pivot.rotation_euler=tuple(radians(k) for k in (-v[0],v[1],v[2]));pivot.keyframe_insert(data_path='rotation_euler',frame=j+1)
S.frame_end=len(poses)
S.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
def project(a):
 co=world_to_camera_view(S,cam,pivot.matrix_world@Vector((a[0],-.747,a[1]-.49)))
 return [float(co.x),float(1-co.y)]
R.filepath='//render/Booth-'
if 'save' in sys.argv:bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Studio.blend'),compress=True)
for arg in sys.argv[1:]:
 if not arg.lstrip('0').isdigit() and arg!='0':continue
 i=int(arg);tag=f'p{i:02}'
 S.frame_set(i+1);bpy.context.view_layer.update()
 data={k:project(v) for k,v in {'tl':(-.882,2.107),'tr':(.882,2.107),'bl':(-.882,1.333),'br':(.882,1.333),'mid':(0,1.72)}.items()}
 R.filepath=str(folder/(tag+'.png'));start=time.perf_counter()
 bpy.ops.render.render(write_still=True)
 (folder/(tag+'.json')).write_text(json.dumps(data))
 print(i,time.perf_counter()-start,flush=True)
