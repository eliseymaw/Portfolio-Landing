"""Build, rig, light and render a four-second original maquette. No external assets."""
from pathlib import Path
import math,sys,os
from math import sin,cos,pi,radians
import bpy
import numpy as np
from mathutils import Vector, Matrix
from fossil import fossil,H

root=Path(__file__).resolve().parent
folder=root/'build'
folder.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.name='Turn and call'
sc.render.fps=24
sc.frame_start=1; sc.frame_end=97
sc.unit_settings.system='METRIC'
sc.world=bpy.data.worlds.new('Studio fill')
sc.world.node_tree.nodes.get('Background').inputs[0].default_value=(.092,.143,.206,1)
sc.world.node_tree.nodes.get('Background').inputs[1].default_value=.31
sc.render.engine='CYCLES'
sc.cycles.samples=6
sc.cycles.use_denoising=True
sc.cycles.max_bounces=3
sc.cycles.diffuse_bounces=2
sc.cycles.glossy_bounces=2
sc.cycles.use_adaptive_sampling=False
sc.cycles.use_animated_seed=False
sc.render.threads_mode='FIXED'
sc.render.threads=6
sc.render.use_persistent_data=True
sc.render.resolution_x=1280;sc.render.resolution_y=720;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.image_settings.compression=28
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=.22

def texture():
    r=np.random.default_rng(3495)
    n=1024
    def noise(b):
        m=r.standard_normal((b,b)).astype('f')
        t=np.arange(n)*b/n
        i=t.astype('i')
        j=(i+1)%b
        a=(t-i).astype('f')
        a=a*a*(3-2*a)
        v=m[i,:]*(1-a[:,None])+m[j,:]*a[:,None]
        return v[:,i]*(1-a)+v[:,j]*a
    tone=np.zeros((n,n),'f')
    for s,w in [(4,.046),(8,.043),(16,.043),(33,.035),(80,.03),(135,.029),(340,.03),(800,.042)]:
        tone+=noise(s)*w
    pores=np.maximum(0,-noise(510)-1.21)*.151
    tone-=pores
    colors=np.empty((n,n,4),'f')
    for i,(base,strength) in enumerate(((.825,.88),(.659,1.04),(.474,1.02))):
        colors[:,:,i]=np.clip(base+strength*tone,.14,.96)
    colors[:,:,3]=1
    im=bpy.data.images.new('Mineral',width=n,height=n,alpha=False)
    im.pixels.foreach_set(colors.ravel())
    im.update()
    im.filepath_raw=str(folder/'Ochre.png')
    im.file_format='PNG'
    im.save()
    im.pack()
    return im

def material(name,color,rough=.52,metal=0,tex=None):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    t=m.node_tree
    bs=t.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    if tex:
        ix=t.nodes.new('ShaderNodeTexImage');ix.image=tex;ix.location=(-620,200)
        t.links.new(ix.outputs[0],bs.inputs['Base Color'])
        b=t.nodes.new('ShaderNodeBump');b.location=(-315,-130)
        b.inputs['Strength'].default_value=.36;b.inputs['Distance'].default_value=.0075
        t.links.new(ix.outputs[0],b.inputs['Height'])
        t.links.new(b.outputs[0],bs.inputs['Normal'])
    return m

mats={'Fossil':material('Warm fossil',(.62,.42,.201),.663,0,texture()),
      'Enamel':material('Polished teeth',(.859,.665,.398),.404)}
model=fossil()
parts=model.create(mats)
del model
rig_data=bpy.data.armatures.new('Neck and jaw')
rig=bpy.data.objects.new('Fossil rig',rig_data)
bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig
rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
joints=[
 ('Root',None,(0,0,3.12),(.59,0,3.12)),
 ('Neck01','Root',(1.625,0,3.30),(1.834,0,3.592)),
 ('Neck02','Neck01',(1.834,0,3.592),(1.915,0,3.895)),
 ('Skull','Neck02',(1.915,0,3.895),(3.615,0,3.895)),
 ('Jaw','Skull',H,(3.56,0,3.54))]
for name,parent,a,b in joints:
    e=rig_data.edit_bones.new(name);e.head=a;e.tail=b;e.align_roll(Vector((0,0,1)))
    if parent:e.parent=rig_data.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
for ob,group in parts:
    ob.parent=rig
    g=ob.vertex_groups.new(name=group);g.add(list(range(len(ob.data.vertices))),1,'REPLACE')
    mod=ob.modifiers.new('Rigid bone','ARMATURE');mod.object=rig
    ob.data.calc_loop_triangles()
print('Rig:',len(parts),'parts,',sum(len(o.data.loop_triangles) for o,g in parts),'triangles',flush=True)

def pose(name,pitch,yaw,roll,f):
    p=rig.pose.bones[name]
    r=p.bone.matrix_local.to_3x3()
    p.rotation_mode='QUATERNION'
    rr=Matrix.Rotation(radians(yaw),3,'Z')@Matrix.Rotation(radians(pitch),3,'Y')@Matrix.Rotation(radians(roll),3,'X')
    p.rotation_quaternion=(r.inverted()@rr@r).to_quaternion()
    p.keyframe_insert(data_path='rotation_quaternion',frame=f,group=name)

def interp(keys,f):
    for (x,a),(y,b) in zip(keys,keys[1:]):
        if f<=y:
            t=max(0,(f-x)/(y-x))
            v=t*t*(3-2*t)
            if isinstance(a,tuple):return tuple(j+(k-j)*v for j,k in zip(a,b))
            return a+(b-a)*v
    return keys[-1][1]

def animate():
    for frame in range(1,98):
        yaw=interp([(1,9),(10,9),(18,12),(34,-17),(45,-23),(63,-18),(76,-21),(97,-21)],frame)
        pitch=interp([(1,5),(10,5),(18,1),(32,9),(43,-9),(52,-14),(58,-10),(64,-12),(76,-4),(97,-4)],frame)
        roll=interp([(1,0),(13,0),(25,-4),(36,1),(54,4),(67,-2),(76,-1),(97,-1)],frame)
        jaw=interp([(1,1.3),(14,1.3),(24,3),(32,1),(37,6),(44,38),(53,44),(58,38),(62,41),(69,29),(73,24),(76,27),(97,27)],frame)
        bend=interp([(1,-2),(12,-2),(23,1),(33,-7),(49,5),(62,1),(76,2),(97,2)],frame)
        pose('Root',0,0,0,frame)
        pose('Neck01',bend,.235*yaw,roll*.22,frame)
        pose('Neck02',-.73*bend,.225*yaw,roll*.28,frame)
        pose('Skull',pitch-.27*bend,.54*yaw,roll*.50,frame)
        pose('Jaw',jaw,0,0,frame)
    rig.animation_data.action.name='Turn_Call_Hold'
animate()

def studio():
    slate=material('Slate blue',(.017,.041,.067),.71)
    basalt=material('Plinth',(.011,.026,.043),.43,.30)
    trim=material('Rim',(.52,.263,.077),.29,.70)
    profile=[(-29,-.105),(3,-.105)]
    for i in range(1,21):
        a=pi*.5*i/20;profile.append((3+4*sin(a),-.105+4*(1-cos(a))))
    profile.append((7,23))
    vs=[];fs=[]
    for y,z in profile:
        vs.extend([(-30,y,z),(30,y,z)])
    for i in range(len(profile)-1):
        a=2*i;fs.append((a,a+1,a+3,a+2))
    mesh=bpy.data.meshes.new('Sweep');mesh.from_pydata(vs,[],fs);mesh.update()
    for f in mesh.polygons:f.use_smooth=True
    mesh.materials.append(slate)
    s=bpy.data.objects.new('Cyclorama',mesh);bpy.context.collection.objects.link(s)
    for r,z,height,m in [(3.02,-.054,.116,basalt),(3.04,-.048,.013,trim),(3.025,-.087,.015,basalt)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=192,radius=r,depth=height,location=(.024,0,z))
        ob=bpy.context.object;ob.name='Exhibit';ob.data.materials.append(m)
        b=ob.modifiers.new('Edge glint','BEVEL');b.width=min(.016,height*.35);b.segments=3
    def lamp(name,xyz,target,power,size,rgb):
        data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=rgb
        ob=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(ob)
        ob.location=xyz;ob.rotation_euler=(Vector(target)-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
    lamp('Soft key',(2.7,-4.42,8.42),(1.72,0,3.23),863,4.0,(1.0,.844,.652))
    lamp('Ice rim',(-.77,3.243,5.5),(.48,0,2.816),1417,3.1,(.426,.766,1))
    lamp('Broad fill',(-5.3,-4.7,4.61),(-1.3,0,2.081),480,5.9,(.412,.674,1))
    lamp('Crown',(3.7,2.18,7.355),(2.57,0,3.93),677,2.51,(1,.719,.382))
    lamp('Background',(-4.2,2.8,4.3),(-4.431,6.51,3.3),346,6,(.536,.866,1))
studio()

cd=bpy.data.cameras.new('Exhibit camera')
cam=bpy.data.objects.new('Exhibit camera',cd);bpy.context.collection.objects.link(cam);sc.camera=cam
cd.lens=40;cd.clip_start=.06;cd.clip_end=90
for f in range(1,98):
    u=interp([(1,0),(8,.008),(57,1),(76,1.0),(97,1.0)],f)
    xyz=Vector((2.3,-13.81,3.072)).lerp(Vector((5.27,-6.984,3.05)),u)
    target=Vector((-.772,.091,2.234)).lerp(Vector((2.02,-.128,3.686)),u)
    cam.location=xyz
    cam.rotation_euler=(target-xyz).to_track_quat('-Z','Y').to_euler()
    cd.lens=40+14.5*u
    cam.keyframe_insert(data_path='location',frame=f)
    cam.keyframe_insert(data_path='rotation_euler',frame=f)
    cd.keyframe_insert(data_path='lens',frame=f)
for i,n in [(1,'Full body'),(18,'Notice'),(33,'Inhale'),(44,'Call'),(76,'Hold')]:
    sc.timeline_markers.new(n,frame=i)

def save():
    sc.frame_set(1)
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    for ob,g in parts:ob.select_set(True)
    bpy.context.view_layer.objects.active=rig
    sc.render.filepath='//render/Shot-'
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Fossil.blend'),compress=True,relative_remap=True)
    print('Saved original',flush=True)

def render(f,res=55,sp=4,label='test'):
    sc.render.resolution_percentage=res
    sc.cycles.samples=sp
    sc.frame_set(f)
    sc.render.filepath=str(folder/f'{label}-{f:03}.png')
    bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    save()
    for f in sys.argv[1:]:
        render(int(f),res=65,sp=5)
