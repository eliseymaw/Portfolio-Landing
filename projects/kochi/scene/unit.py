"""Furnished cutaways of four illustrative hotel and serviced-apartment types."""
from atelier import *
import sys

kind = int(sys.argv[1])  # 0 hotel, 1..3 BHK
assert 0 <= kind <= 3
beds=max(kind,1)
cell=3.45
W=cell*beds+1.93
D=3.8 if not kind else 7.24
A=D-3.8
sc.name='Kochi • room comparison'
accent=['#27685A','#C97945','#326879','#498269'][kind]
second=['#EDBA64','#6D9881','#CE7B4A','#E29A61'][kind]
for key,col in {
    'board':'#FDF8ED','plaster':'#F5F1DD','base':'#434D48','counter':'#F6EEDA','teak':'#9D6346',
    'dark':'#293C39','brass':'#AD7642','oak':'#D4A677','plank2':'#DAB488','plank3':'#E3BE91',
    'bed':'#FFFEF8','throw':accent,'piping':'#EBEAD7','cotton':second,'wool':'#EEE3CB','indigo':'#283E48',
    'towel':'#91B1A1','tile':'#80AFAB','navy':'#356B6E','clay':'#D27049','leaf':'#356542',
    'leaf2':'#618B4C','glass':'#B6D7D1','haze':'#FAF3DD','ceramic':'#F0E9D5'}.items():mat(key,col)
mat('shine','#FFF4BD',emit=.6)
def slab(tag,x,y,z,w,d,h,r=.015,rot=0):
    return block(tag,(x,y,z),(w,d,h),tag,min(r,min(w,d,h)*.43),(0,0,rot))
def drum(tag,x,y,z,r,h):
    return cyl(tag,(x,y,z),r,h,tag,min(r*.1,h*.22),n=28)
def wall(x,y,w,d,h=1.03,tag='plaster'):
    slab(tag,x,y,h/2,w,d,h,.007)
    slab('board',x,y,h+.012,w+.002,d+.002,.025,.004)
def greenery(x,y,z=0,q=1):
    drum('teak',x,y,z+.12*q,.166*q,.24*q)
    drum('clay',x,y,z+.231*q,.18*q,.05*q)
    drum('dark',x,y,z+.262*q,.154*q,.024*q)
    for n in range(10):
        theta=n*2.39
        spread=(.12+.05*(n%3))*q
        high=(.26+.2*rnd.random())*q
        stem=V((x,y,z+.255*q))
        tip=V((cos(theta)*spread,sin(theta)*spread,high))+stem
        tube('Stem',[stem,tip],.006*q,'leaf',res=1)
        pts=[stem.lerp(tip,.43)]
        ort=V((-sin(theta),cos(theta),0))
        v=tip-stem; v.z*=.38
        mid=stem.lerp(tip,.86)
        pts+=[mid-ort*.061*q,mid+V((0,0,.048*q)),mid+ort*.061*q,tip+v*.49]
        geometry('Leaf',pts,[(0,1,2),(0,2,3),(1,4,2),(2,4,3)],'leaf' if n%2 else 'leaf2')
def bed(i):
    x=cell*(i+.48);y=D-1.54
    slab('wool',x,y-.35,.015,2.52,2.72,.03)
    for t in [-1,1]:
        slab('cotton',x,y-.35+1.23*t,.032,2.44,.035,.01)
        slab('teak',x+1.12*t,D-.56,.244,.44,.47,.488,.04)
        drum('brass',x+1.12*t,D-.56,.587,.04,.205)
        drum('shine',x+1.12*t,D-.56,.715,.134,.19)
    slab('teak',x,y,.185,1.79,2.21,.29,.076)
    slab('throw',x,D-.28,.5,1.91,.145,.937,.068)
    slab('bed',x,y,.415,1.76,2.12,.28,.128)
    slab('bed',x,y-.27,.568,1.84,1.68,.189,.088)
    for n in [-1,1]:
        slab('bed',x+n*.41,D-.685,.647,.765,.535,.237,.136,n*.056)
        slab('cotton',x+n*.31,D-.99,.711,.466,.30,.15,.083,-n*.129)
    slab('throw',x,y-.787,.667,1.865,.68,.069,.032)
    for offset in [-.23,.222]:
        slab('towel',x,y-.787+offset,.704,1.86,.035,.008,.003)
    slab('teak',x,y-1.52,.211,1.05,.34,.385,.056)
    slab('cotton',x,y-1.52,.419,1.064,.349,.089,.04)
    greenery(cell*i+.45,A+.47,0,.99)
    slab('teak',x,D-.096,1.192,.891,.049,.52,.014)
    slab('haze',x,D-.13,1.192,.756,.035,.405)
    slab('cotton',x-.09,D-.155,1.212,.27,.03,.21)
    slab('throw',x+.147,D-.155,1.103,.21,.03,.15)
def water():
    x=W-1.93;y=D-2.58
    slab('tile',x+.966,D-1.29,.018,1.8,2.44,.039)
    for i in range(1,6):slab('towel',x+.069+i*.3,D-1.29,.04,.012,2.44,.012)
    for i in range(1,8):slab('towel',x+.966,D-.085-i*.3,.04,1.8,.012,.012)
    wall(x+.36,y,.72,.112)
    wall(W-.23,y,.46,.112)
    wall(x,D-1.294,.112,2.58)
    slab('ceramic',W-.492,D-.56,.086,.79,.87,.09)
    drum('dark',W-.516,D-.605,.14,.046,.006)
    slab('glass',W-.946,D-.526,.49,.032,.903,.879)
    slab('brass',W-.946,D-.526,.943,.037,.903,.026)
    slab('brass',W-.14,D-.44,.757,.069,.129,.312)
    slab('teak',x+.35,y+.45,.363,.514,.656,.643)
    slab('bed',x+.35,y+.45,.708,.549,.671,.075)
    drum('ceramic',x+.35,y+.45,.783,.207,.12)
    drum('glass',x+.35,y+.45,.849,.157,.025)
    slab('navy',x+.142,y+.449,.898,.048,.045,.216)
    slab('ceramic',x+.434,D-.301,.389,.405,.206,.699)
    volume('seat',(x+.437,D-.609,.246),.425,.633,.406,.2,'bed',edge=.037)
    volume('lid',(x+.437,D-.648,.469),.412,.589,.05,.19,'board',edge=.018)
    slab('teak',W-.358,y-.585,.443,.49,.94,.879,.04)
    slab('towel',W-.358,y-.728,.923,.364,.474,.086,.038)
def lounge():
    # Open living area, dining and kitchen
    slab('wool',1.72,1.722,.014,2.8,2.527,.028,.013)
    for i in range(6):
        slab('towel',1.72,.62+i*.433,.031,2.628,.024,.01)
    slab('teak',.728,1.761,.195,.812,2.335,.28,.047)
    slab('throw',.384,1.761,.499,.219,2.441,.667,.091)
    for y in [.588,2.944]:
        slab('throw',.759,y,.379,.899,.194,.641,.084)
    for j in range(3):
        slab('throw',.809,1.054+j*.712,.407,.731,.705,.214,.092)
        slab('throw',.527,1.054+j*.712,.644,.276,.704,.446,.113)
    for i in [0,1]:
        slab('cotton' if i else 'wool',.796,.976+i*1.53,.614,.392,.405,.199,.092,.35-i*.54)
    drum('dark',2.021,1.767,.225,.129,.389)
    drum('teak',2.021,1.767,.443,.537,.069)
    drum('ceramic',2.081,1.656,.509,.143,.056)
    greenery(1.81,1.847,.482,.48)
    greenery(.407,.333,0,1.03)
    tx=3.48 if kind==1 else 3.8+1.21*(kind-1)
    ty=1.497
    dia=.47 if kind==1 else .672
    drum('dark',tx,ty,.401,.136,.74)
    drum('oak',tx,ty,.785,dia,.081)
    greenery(tx,ty,.829,.426)
    for a in range(4 if kind<3 else 6):
        theta=a*tau/(4 if kind<3 else 6)
        dx,dy=cos(theta),sin(theta)
        x=tx+(dia+.212)*dx;y=ty+(dia+.212)*dy
        drum('teak',x,y,.274,.086,.46)
        drum('cotton',x,y,.49,.246,.115)
        slab('teak',x+.206*dx,y+.206*dy,.644,.074,.414,.429,.026,theta)
    depth=2.27 if kind==1 else 3.249
    cy=2.068 if kind==1 else 2.393
    slab('throw',W-.44,cy,.426,.677,depth,.839,.016)
    slab('counter',W-.44,cy,.87,.717,depth,.095)
    slab('navy',W-.466,cy+.418,.928,.489,.577,.025)
    slab('glass',W-.466,cy+.418,.943,.424,.523,.015)
    slab('dark',W-.44,cy-.607,.931,.475,.518,.035)
    for dy in [-.128,.128]:
        for dx in [-.108,.108]:
            drum('base',W-.44+dx,cy-.607+dy,.95,.083,.012)
    if kind>1:
        slab('board',W-1.147,3.697,.635,.606,.628,1.256,.039)
        slab('brass',W-1.147,3.373,.792,.476,.035,.051)
        for j in range(kind-1):
            x=3.66+j*cell
            slab('teak',x,.395,.429,1.13,.53,.797,.038)
            slab('board',x,.395,.862,1.176,.58,.087)
            slab('indigo',x,.349,.942,.469,.32,.073,.018,.12)
            greenery(x+.428,.421,.905,.491)
        if kind==3:
            greenery(W-2.095,2.943,0,1.183)
            slab('wool',W-2.062,1.822,.02,1.83,1.656,.04)
            slab('throw',W-2.144,1.782,.333,.918,.89,.596,.116)
            slab('throw',W-1.759,1.782,.712,.263,.922,.411,.113)
def make():
    slab('base',W/2,D/2,-.212,W+.12,D+.12,.322,.027)
    num=round(D/.223)
    for i in range(num):
        slab(rnd.choice(['plank2','plank3','oak']),W/2,(i+.5)*D/num,-.032,W,D/num-.005,.065,.003)
    wall(W/2,D,W+.126,.132,1.536)
    wall(.0,D/2,.132,D,1.18)
    wall(W,D/2,.132,D,.581)
    wall((W-1.61)/2,0,W-1.61,.126,.31)
    wall(W-.237,0,.474,.126,.31)
    for i in range(beds):
        bed(i)
        if i:wall(cell*i,A+1.899,.139,3.8)
        if kind:
            wall(cell*i+1.067,A,2.134,.129,.773)
            wall(cell*(i+1)-.127,A,.254,.129,.773)
    water()
    if kind:lounge()
    else:
        slab('teak',1.269,.209,.519,1.297,.349,.733,.033)
        slab('dark',1.269,.19,.913,.744,.108,.103,.044)
def render():
    target=V((W/2,D/2,.458))
    bulb('Sun room',(-3,1,13),target,1980,(5,6),(1,.919,.786))
    bulb('Sky',(W+2,D-.73,9),target,911,(6,6),(.692,.818,1))
    sc.world.node_tree.nodes.get('Background').inputs[1].default_value=1.04
    sc.view_settings.exposure=-.79
    cam=bpy.data.objects.new('Cutaway camera',bpy.data.cameras.new('Cutaway'))
    bpy.context.collection.objects.link(cam);sc.camera=cam
    cam.location=target+V((5.21,-12.1,18.3))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO'
    rot=cam.rotation_euler.to_matrix().inverted()
    xyz=[rot@(V((x,y,z))-target) for x in [-.21,W+.21] for y in [-.21,D+.21] for z in [-.5,1.67]]
    X=max(abs(v.x) for v in xyz);Y=max(abs(v.y) for v in xyz)
    cam.data.ortho_scale=max(X*2,Y*2.35)*1.012
    sc.render.resolution_x=940;sc.render.resolution_y=800
    sc.render.film_transparent=True
    sc.render.image_settings.color_mode='RGBA'
    sc.cycles.samples=18
    sc.cycles.max_bounces=5
    sc.cycles.diffuse_bounces=3
    sc.render.image_settings.compression=73
    sc.render.filepath=str(cache/f'unit-{kind}.png')
    print('objects',len(sc.objects),flush=True)
    bpy.ops.render.render(write_still=True)
make()
render()
