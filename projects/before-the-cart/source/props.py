"""Original still layers for an editorial motion study, modeled from primitives."""
from pathlib import Path
import math,bpy,sys,os,random
from mathutils import Vector
from math import sin,cos,pi
P=Path(__file__).resolve().parent
os.chdir(P)
out=P/'art';out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.name='Shelf studies'
sc.world=bpy.data.worlds.new('Loft')
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.42,.51,.64,1)
sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.56
r=sc.render;r.engine='CYCLES';r.threads_mode='FIXED';r.threads=6
r.film_transparent=True;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGBA'
sc.cycles.samples=int(os.getenv('SP','14'));sc.cycles.use_denoising=True
sc.cycles.max_bounces=5;sc.cycles.glossy_bounces=3
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.15
r.resolution_percentage=int(os.getenv('SIZE','100'))
def rgb(s):return tuple((int(s[i:i+2],16)/255)**2.2 for i in [0,2,4])
def material(name,color,rough=.41,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*rgb(color),1)
    p.inputs['Metallic'].default_value=metal
    p.inputs['Roughness'].default_value=rough
    return m
chrome=material('Bright zinc','C9D0CE',.233,.97)
red=material('Persimmon','EC3D1D',.267,.1)
rubber=material('Rubber','252934',.52)
arm=material('Black satin','223D43',.34,.32)
rim=material('Soft grey','AFB3B7',.3,.46)
wh=material('Bone','F7EDDE',.3)
def add(o,m,bevel=0):
    o.data.materials.append(m)
    if bevel:
        b=o.modifiers.new('Edge','BEVEL');b.width=bevel;b.segments=3
        b=o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o
def cube(loc,sz,m,b=.0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    ob=bpy.context.object;ob.dimensions=sz
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    return add(ob,m,b)
def cylinder(loc,rad,height,m,axis='z',b=.008):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=rad,depth=height,location=loc,rotation={'y':(pi/2,0,0),'z':(0,0,0),'x':(0,pi/2,0)}[axis])
    o=bpy.context.object
    for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
    return add(o,m,b)
def wire(coords,r,m=chrome,bezier=False,closed=False):
    data=bpy.data.curves.new('Bent tube','CURVE');data.dimensions='3D';data.resolution_u=4;data.bevel_depth=r;data.bevel_resolution=3;data.use_fill_caps=True
    sp=data.splines.new('BEZIER' if bezier else 'POLY')
    if bezier:
        sp.bezier_points.add(len(coords)-1)
        for q,p in zip(sp.bezier_points,coords):
            q.co=p;q.handle_left_type='AUTO';q.handle_right_type='AUTO'
    else:
        sp.points.add(len(coords)-1)
        for q,p in zip(sp.points,coords):q.co=(*p,1)
    sp.use_cyclic_u=closed
    ob=bpy.data.objects.new('Tubing',data);bpy.context.collection.objects.link(ob)
    return add(ob,m)
def area(name,xyz,aim,power,size,col):
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=rgb(col)
    ob=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(ob)
    ob.location=xyz;ob.rotation_euler=(Vector(aim)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
cd=bpy.data.cameras.new('Paper cutout');cam=bpy.data.objects.new('Paper cutout',cd);bpy.context.collection.objects.link(cam);sc.camera=cam
def camera(xyz,tgt,lens):
    cam.location=xyz;cam.rotation_euler=(Vector(tgt)-Vector(xyz)).to_track_quat('-Z','Y').to_euler();cd.lens=lens
def cart():
    for x in (-.99,.89):
        for y in (-.5,.5):
            cylinder((x,y,.193),.19,.107,rubber,'y',.028)
            cylinder((x,y,.193),.142,.110,rim,'y',.013)
            cylinder((x,y,.193),.092,.124,arm,'y',.009)
            cylinder((x,y,.193),.055,.231,chrome,'y',.009)
            for k in (-1,1):
                ob=cube((x+.036,y+.082*k,.295),(.103,.027,.29),chrome,.009);ob.rotation_euler.y=.31
            cylinder((x+.077,y,.422),.109,.062,chrome)
            cylinder((x+.077,y,.486),.067,.10,arm)
    for k in (-1,1):
        wire([(-1.11,k*.50,.539),(.94,k*.50,.54),(.994,k*.475,.57),(1.009,k*.44,.65),(.99,k*.423,.811)],.044,chrome,False)
        wire([(.20,k*.461,.542),(-.873,k*.514,.767),(-.962,k*.524,.834),(-1.244,k*.622,1.72),(-1.524,k*.652,2.117)],.043)
        wire([(-.997,k*.493,.519),(-1.080,k*.502,.63),(-1.225,k*.6,1.68)],.035)
        wire([(-1.315,k*.627,1.84),(-1.532,k*.672,2.123)],.063,red)
        cylinder((-1.524,k*.677,2.12),.078,.114,red,'y')
    cylinder((-1.523,0,2.122),.067,1.332,red,'y')
    for x in (.98,-.916,-.03):wire([(x,-.514,.54),(x,.514,.54)],.036)
    for j in range(10):
        y=(j/9-.5)*.905
        wire([(-1.02,y,.57),(.978,y,.57)],.014)
    def xyz(u,v,h):
        return (-.97-.26*h+u*(1.97+.525*h),v*(.507+.14*h-.049*u),.833+.035*u+h*(.97-.186*u))
    for j in range(20):
        u=j/19
        wire([xyz(u,-1,1),xyz(u,-1,0),xyz(u,1,0),xyz(u,1,1)],.0118)
    for j in range(11):
        v=j/5-1
        wire([xyz(0,v,1),xyz(0,v,0),xyz(1,v,0),xyz(1,v,1)],.0123)
    for h in (0,.215,.47,.73,.92,1):
        wire([xyz(0,-1,h),xyz(1,-1,h),xyz(1,1,h),xyz(0,1,h)],.024 if h in (0,1) else .0125,chrome,False,True)
    for sign in [-1,1]:
        wire([xyz(1,sign,.76),xyz(1,sign,1),xyz(.918,sign,1)],.034,red)
        wire([xyz(0,sign,.78),xyz(0,sign,1),xyz(.077,sign,1)],.034,red)
    cube((-.964,0,1.37),(.377,1.056,.054),red,.018)
    cube((-.802,0,1.515),(.037,1.024,.28),red,.025)
    area('Softbox',(-1.89,-4.92,5.156),(0,0,1),527,4.08,'FFEBCD')
    area('Rim',(1.2,2.3,4.702),(0,0,1),834,2.81,'E2F8FF')
    area('Side',(3.53,-.115,1.645),(0,0,.8),177,1.317,'FFF2E5')
    camera((4.86,-7.898,3.825),(-.114,0,1.113),83.5)
    r.resolution_x=1440;r.resolution_y=1184
def warehouse():
    rng=random.Random(83107)
    boxes=[material('Parcel '+str(i),v,.63) for i,v in enumerate(['AE7E52','CDAD87','DBD2C0','C89466','A87244','946648','DACBB1','D04924','398A8B','185B6A','ECD18D'])]
    floor=material('Concrete','777E77',.265,.08)
    steel=material('Uprights','21594F',.38,.65)
    safety=material('Rack','E75621',.37,.34)
    cube((0,5,-.06),(30,70,.10),floor)
    cube((0,5,8.75),(30,70,.10),wh)
    cube((0,25.9,4.4),(30,.24,10.8),rim)
    for j in range(13):
        y=-5+j*2.7
        cube((0,y,8.31),(20,.08,.23),steel)
        if j%2==0:
            area('Neon',(0,y,7.89),(0,y,0),432,3,'E5F5FF')
        for k in (-1,1):
            cube((k*2.39,y,4.18),(.132,.14,8.36),steel)
            for l in range(5):
                z=l*1.63+.15
                cube((k*3.1,y+1.35,z),(1.55,2.7,.141),safety)
                height=rng.uniform(1.11,1.455)
                col=rng.choice(boxes)
                for b in range(3):
                    count=rng.choice([1,1,2,2,3])
                    for u in range(count):
                        h=height/count
                        x=k*(3.057+rng.uniform(-.041,.056))
                        pos=y+.495+b*.848
                        cube((x,pos,z+.09+(u+.5)*h),(1.23,.818,h-.012),col,.017)
                        cube((x-k*.618,pos-.12,z+.09+(u+.52)*h),(.01,.305,min(h*.54,.192)),wh)
                        if count==1:
                            cube((x-k*.62,pos+.153,z+.09+(u+.5)*h),(.013,.072,h-.012),boxes[1])
                cube((k*2.298,y+.35,z),(.031,.29,.118),wh)
            cube((k*1.972,y,.003),(.06,3,.002),boxes[-1])
    area('Rear',(0,22,6.6),(0,16,2),809,3,'EDF5FF')
    area('Sun',(0,-3.22,5.87),(0,2,2),991,5,'FFF2C8')
    camera((-.53,-4.182,1.79),(.38,8.348,2.316),25)
    r.film_transparent=False
    r.resolution_x=2016;r.resolution_y=1190
def render():
    pick=sys.argv[1]
    if pick=='cart':cart()
    elif pick=='aisle':warehouse()
    else:raise ValueError(pick)
    r.filepath=str(out/(pick+'.png'))
    print(pick,len(sc.objects),flush=True)
    bpy.ops.render.render(write_still=True)
render()
