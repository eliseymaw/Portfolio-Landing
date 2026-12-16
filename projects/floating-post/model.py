"""Metre-scale modular blockout and a cutaway image for the design sheet."""
from atelier import *
import plan as p
p.verify()
sc.name='Post | Level 00'
sc.render.threads=3
for key,col in {
 'White':'#F3EEE3','Pier':'#E97735','Station':'#1C7F91','Gallery':'#E1D2B9','Floor':'#9EACB4',
 'Sorting':'#B8C6C8','Shelf':'#84979D','Top':'#526472',
 'Lime':'#E5E5D9','Door':'#F2B046','Dark':'#364956','Slab':'#405259'}.items():mat(key,col)

def classify(places):
    if 'W' in places:return 'Station'
    if 'E' in places:return 'Pier'
    return 'White'
def cuboid(label,x,y,w,d,z1,z2,material):
    return block(label,(x-p.W/2,p.H/2-y,(z1+z2)/2),(w,d,z2-z1),material,0)
def wall(label,coords,a,b,material):
    x,y,X,Y=coords
    return cuboid(label,(x+X)/2,(y+Y)/2,abs(x-X) or p.T,abs(y-Y) or p.T,a,b,material)
def build():
    for (x,y),room in sorted(p.CELLS.items()):
        col={'W':'Station','E':'Pier','D':'Sorting','F':'Sorting','c':'Gallery'}.get(room,'Floor')
        cuboid(f'Floor_{p.EN[room]}_{x:02}_{y:02}',x*4+2,y*4+2,4,4,-.24,0,col)
    posts={}
    for e in p.EDGES:
        a,x,y=e;idx=f'{a}_{x:02}_{y:02}'
        x0,y0,x1,y1=p.line(e)
        adj=''.join(p.CELLS.get(c,'') for c in p.edge(e))
        c=classify(adj)
        for k in [(x0,y0),(x1,y1)]:
            if k not in posts or c!='White':posts[k]=c
        if e not in p.OPEN:
            wall('Wall_'+idx,p.trim(e,p.T/2,p.GRID-p.T/2),0,p.LEVEL,c)
        else:
            d=(p.GRID-p.OPENING)/2
            wall('Wall_'+idx+'_L',p.trim(e,p.T/2,d),0,p.LEVEL,c)
            wall('Wall_'+idx+'_R',p.trim(e,p.GRID-d,p.GRID-p.T/2),0,p.LEVEL,c)
            wall('Crown_'+idx,p.gap(e),p.CLEAR,p.LEVEL,'Door' if c=='White' else c)
    for (x,y),tag in posts.items():
        cuboid(f'Post_{x:02}_{y:02}',x,y,p.T,p.T,0,p.LEVEL,tag)
    print('Meshes',len(sc.objects),flush=True)

def export():
    filepath=cache/'Post.fbx'
    bpy.ops.export_scene.fbx(filepath=str(filepath),axis_forward='-Z',axis_up='Y',object_types={'MESH'},
        apply_unit_scale=True,apply_scale_options='FBX_SCALE_UNITS',bake_anim=False,
        use_triangles=True,use_mesh_modifiers=False,use_metadata=False,path_mode='STRIP')
    bpy.ops.export_scene.gltf(filepath=str(cache/'Post.glb'),export_format='GLB',export_yup=True,
        export_animations=False,export_cameras=False,export_lights=False,export_extras=False)
    for file in [filepath,cache/'Post.glb']:
        data=file.read_bytes().lower()
        normalized = data.replace(b"\\", b"/")
        local_dir = Path(__file__).resolve().parent.as_posix().encode("utf-8").lower()
        assert all(v not in normalized for v in (b"/users/", b"/home/", local_dir)), file.name
        print(file.name,len(data),flush=True)
def render():
    # Omit only the lintels in the illustration to reveal the door gaps from above.
    for obj in sc.objects:
        if obj.name.startswith('Crown_'):obj.hide_render=True
    target=V((0,0,1.8))
    bulb('Daylight',(-24,-17,41),target,46400,(25,24),(1,.945,.856))
    bulb('Soft fill',(28,12,24),target,14300,(21,23),(.686,.823,1))
    sc.world.node_tree.nodes.get('Background').inputs[1].default_value=1.38
    sc.view_settings.exposure=-1.05
    cam=bpy.data.objects.new('Cutaway camera',bpy.data.cameras.new('Level'))
    bpy.context.collection.objects.link(cam);sc.camera=cam
    cam.location=target+V((15,-42,70))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    rot=cam.rotation_euler.to_matrix().inverted()
    verts=[rot@(obj.matrix_world@V(v)-target) for obj in sc.objects if obj.type=='MESH' for v in obj.bound_box]
    X=max(abs(v.x) for v in verts);Y=max(abs(v.y) for v in verts)
    cam.data.ortho_scale=max(X*2,Y*2.7)*1.03
    sc.render.resolution_x=1728;sc.render.resolution_y=1280
    sc.render.film_transparent=True
    sc.render.image_settings.color_mode='RGBA'
    sc.cycles.samples=16
    sc.cycles.max_bounces=5
    sc.cycles.diffuse_bounces=3
    sc.render.filepath=str(cache/'cutaway.png')
    bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    build()
    bpy.context.view_layer.update()
    export()
    render()
