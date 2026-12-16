from math import sin,cos,pi,sqrt
from geometry import V, Model, rng

H=(2.18,0,3.54) # hinge
def world(x,y,z):
    return (H[0]+x,y,H[2]+z)
def skull_width(x):
    return .38-.18*min(1,max(0,(x-.21)/1.42))+.034*sin(3.1*x+.2)

def build_skull(model):
    roof=model.part('Cranium','Skull','Fossil',.013)
    lower=model.part('Dentary','Jaw','Fossil',.012)
    arch=model.part('Skull ridges','Skull')
    jaw=model.part('Jaw hinge','Jaw')
    maxilla=model.part('Upper teeth','Skull','Enamel')
    mandible=model.part('Lower teeth','Jaw','Enamel')
    outside=[
        (-.13,.027),(-.048,-.008),(.12,.044),(.29,.145),(.47,.20),(.63,.14),
        (.84,.125),(1.2,.135),(1.49,.14),(1.63,.18),(1.685,.23),(1.70,.34),
        (1.667,.47),(1.59,.53),(1.30,.58),(1.15,.59),(.95,.655),(.78,.74),
        (.64,.81),(.49,.85),(.44,.929),(.34,.95),(.19,.875),(.03,.905),
        (-.18,.88),(-.22,.782),(-.15,.56),(-.14,.36),(-.17,.23)]
    temporal=[(-.072,.246),(-.073,.407),(-.116,.66),(-.109,.759),(-.046,.793),
        (.046,.747),(.110,.65),(.126,.506),(.111,.387),(.047,.285),(-.026,.218)]
    socket=[(.208,.434),(.163,.578),(.16,.671),(.203,.755),(.286,.796),
        (.371,.79),(.446,.746),(.475,.677),(.45,.603),(.364,.50),
        (.335,.33),(.289,.31),(.26,.346)]
    window=[(.523,.363),(.529,.526),(.577,.631),(.668,.635),(.843,.575),
        (1.067,.488),(1.142,.403),(1.122,.326),(.94,.278),(.69,.276),(.59,.29)]
    small=[(1.151,.30),(1.187,.385),(1.225,.38),(1.256,.316),(1.232,.272),(1.179,.262)]
    nose=[(1.218,.482),(1.358,.517),(1.499,.492),(1.581,.44),(1.573,.392),
          (1.49,.375),(1.309,.404),(1.224,.428)]
    bottom=[(-.16,-.02),(-.126,-.122),(.097,-.22),(.44,-.264),(.72,-.237),
         (1.087,-.227),(1.345,-.211),(1.491,-.181),(1.589,-.11),(1.598,-.042),(1.537,-.007),
         (1.07,-.014),(.79,-.015),(.534,.023),(.442,.075),(.239,.045),(.116,-.021),(-.04,.024)]
    under_hole=[(.24,-.108),(.31,-.062),(.481,-.046),(.61,-.099),(.527,-.162),(.351,-.175)]
    for side in (-1,1):
        def place(x,z,f):
            return world(x,side*(skull_width(x)+.036*sin(z*3.1)-.031*z-.115*f),z)
        def dent(x,z,f):
            return world(x,side*(skull_width(x)-.055-.096*f-.045*x/1.55),z)
        roof.plate([outside,temporal,socket,window,small,nose],place)
        lower.plate([bottom,under_hole],dent)
        def line(part,coords,r,depth=.05,n=10):
            part.tube([world(x,side*(skull_width(x)-depth),z) for x,z in coords],r,n,sub=2)
        line(arch,[(-.13,.76),(-.06,.841),(.11,.87),(.274,.858),(.425,.909),(.516,.808),(.667,.778),(.921,.64),(1.25,.567),(1.52,.514),(1.636,.429)],[.066,.084,.085,.092,.102,.091,.083,.061,.048,.042,.037],.073,13)
        line(arch,[(.108,.185),(.238,.227),(.383,.245),(.501,.242),(.67,.205),(1.22,.20),(1.544,.212)],[.083,.076,.057,.061,.055,.064,.05],.046)
        line(arch,[(.09,.651),(.191,.403),(.201,.321),(.359,.232),(.489,.256)],[.046,.053,.041,.045,.045],.025)
        line(arch,[(.529,.731),(.483,.582),(.454,.412),(.431,.281),(.497,.244)],[.07,.049,.043,.063,.045],.015)
        line(arch,[(-.147,.818),(-.09,.503),(-.097,.224),(-.03,.095),(.15,.16)],[.066,.05,.083,.097,.087],.068)
        line(jaw,[(-.097,-.056),(.098,-.128),(.225,-.192),(.441,-.201),(.772,-.167),(1.356,-.162),(1.518,-.121)],[.069,.072,.062,.047,.05,.042,.056],.157)
        for i in range(10):
            x=.685+.098*i
            arch.oval(world(x,side*(skull_width(x)+.006),.243+.014*cos(14*x)),(.019,.011,.014),7,5)
        arch.oval(world(.0,side*.292,.084),(.123,.092,.102),11,7)
        jaw.oval(world(.0,side*.30,-.024),(.125,.091,.083),11,7)
        # Interleaved teeth on nested arcs, with their tips recurved into the mouth.
        for i in range(13):
            u=i/12;x=.53+1.052*u
            z=.163+.043*(1-u)**7+.035*(u**10)
            y=side*(skull_width(x)-.050-.030*u**8)
            h=(.13+.121*(sin(pi*u)**.6))*rng.uniform(.87,1.08)
            w=.0425*rng.uniform(.85,1.12)
            pts=[world(x+.006*sin(a*pi)-.051*a*a,y*(1-.076*a*a),z-h*a) for a in [0,.16,.29,.53,.78,.96,1]]
            maxilla.tube(pts,[w*f for f in [1,1.02,.96,.78,.48,.15,.035]],seg=10,squish=1.1)
            t=(i+.5)/13
            x=.489+1.107*t
            y=side*max(.044,skull_width(x)-.15-.04*t)
            h=(.125+.082*sin(pi*t))*rng.uniform(.83,1.04)
            pts=[world(x-.035*a*a,y*(1-.086*a),-.054+h*a) for a in [0,.23,.47,.77,.94,1]]
            mandible.tube(pts,[.037*f for f in [1,1,.83,.5,.18,.025]],seg=9)
    # Dorsal skull bridges, palate, nose and symphysis.
    for x,z,w,r,yf in [(-.115,.755,.31,.095,.99),(.05,.81,.324,.082,1),(.4,.826,.324,.084,.98),(.615,.755,.257,.069,.95),(.86,.644,.226,.069,.9),(1.36,.535,.158,.039,1)]:
        arch.tube([world(x+.025*cos(t*pi),t*w*yf,z+.043*(1-t*t)) for t in [-1,-.53,0,.53,1]],r,seg=10,squish=.87)
    for side in [-1,1]:
        arch.tube([world(x,side*y,z) for x,z,y in [(-.18,.79,.187),(.10,.848,.11),(.34,.901,.129),(.583,.81,.157),(.832,.703,.109),(1.225,.606,.059),(1.495,.557,.038),(1.628,.448,.104)]],
               [.125,.138,.119,.13,.122,.103,.119,.079],seg=12,sub=2,squish=.63)
        arch.tube([world(x,side*y,z) for x,z,y in [(-.10,.35,.3),(.26,.305,.15),(.56,.195,.118),(1.044,.242,.077),(1.50,.245,.085)]],[.067,.047,.06,.076,.089],sub=2)
        arch.tube([world(x,side*y,z) for x,z,y in [(-.17,.45,.187),(-.103,.245,.211),(.061,.32,.12),(.04,.571,.091),(.15,.739,.083)]],[.124,.108,.094,.127,.1],seg=12)
        for x,y,z in [(1.621,.094,.237),(1.642,.025,.253)]:
            maxilla.tube([world(x,side*y,z),world(x+.012,side*y*.98,z-.058),world(x+.006,side*y*.85,z-.13),world(x-.024,side*y*.78,z-.182)],[.046,.041,.032,.002],seg=10)
    arch.oval(world(1.563,0,.347),(.124,.183,.154),14,11)
    arch.oval(world(-.1,0,.508),(.227,.267,.233),14,10)
    arch.oval(world(-.18,0,.363),(.173,.15,.155),12,9)
    jaw.oval(world(1.489,0,-.078),(.105,.108,.099),14,9)
    mandible.tube([world(1.535,0,-.05),world(1.537,0,.045),world(1.518,0,.113)],[.04,.026,.004])

# The sacrum is at the origin in plan view. Every bone is in the same rest space.
def build_spine(model):
    trunk=model.part('Trunk')
    def axis(t):
        return V((-.59+t*2.39,0,3.192+.135*sin(t*pi)+.103*t))
    for j in range(17):
        t=j/16
        pt=axis(t); x,y,z=pt
        trunk.tube([pt+V((q,0,0)) for q in (-.078,-.059,0,.061,.078)],
           [.108,.122,.089,.115,.104],10,squish=.87)
        trunk.tube([pt+V((q,0,r)) for q,r in [(0,.02),(-.012,.121),(-.027,.239),(-.069,.355-.139*t),(-.096,.387-.153*t)]],[.082,.071,.058,.052,.043],seg=8,squish=1.19)
        for side in (-1,1):
            trunk.tube([pt,pt+V((.016,.134*side,.083)),pt+V((-.04,.225*side,.046))],[.068,.056,.043],8)
    ribs=model.part('Ribs')
    for j in range(12):
        t=j/11
        x=.045+1.6*t;z=axis((x+.59)/2.39).z
        width=.315+.364*sin(pi*(.19+.735*t))
        height=.648+.674*sin(pi*(.049+.784*t))
        for side in (-1,1):
            coords=[(.01,.128,.071),(.035,.297,.013),(.045,.725,-.072),(.0,.986,-.29),(-.063,.99,-.521),(-.123,.833,-.778),(-.193,.58,-.939),(-.237,.24,-1)]
            ribs.tube([(x+dx,side*width*dy,z+dz*height) for dx,dy,dz in coords],
               [.045,.044,.043,.039,.037,.031,.023,.009],seg=8,sub=2,squish=1.18,axis=(1,0,0))
    gut=model.part('Belly basket')
    for j in range(8):
        x=.122+j*.15
        z=2.06-.09*sin(j*.36)
        for side in (-1,1):
            gut.tube([(x+.126,side*.014,z),(x+.045,side*.197,z+.033),(x-.092,side*.31,z+.091),(x-.21,side*.376,z+.224)],
              [.017,.024,.021,.006],seg=7,sub=2)
    for j in range(48):
        t=j/47
        def pos(t):
            return V((-.603-5.837*(1.297*t-.297*t*t),.83*sin(4*t)*t+1.41*t*t,3.183-1.837*sin(1.47*t)+.185*sin(6.7*t)-.197*sin(pi*t)))
        pt=pos(t);p=pos(t-.009);q=pos(t+.009)
        size=.132*(1-t)**1.39+.015
        section=model.part('Tail')
        section.tube([p,p.lerp(pt,.38),pt,q.lerp(pt,.38),q],
           [size*.92,size*1.065,size*.75,size*1.06,size*.9],8)
        if j<37:
            k=(1-t)
            section.tube([pt,pt+V((-.08*k,0,.132*k)),pt+V((-.221*k,0,.29*k**2))],
               [size*.56,size*.4,size*.18],7)
            section.tube([pt+V((-.05,0,0)),pt+V((-.125*k,0,-.187*k)),pt+V((-.205*k,0,-.32*k))],
               [size*.41,size*.37,size*.11],6)
            for s in (-1,1):
                section.tube([pt,pt+V((-.07*k,s*.164*k,.023)),pt+V((-.142*k,s*.29*k*k,.028))],[size*.46,size*.35,size*.13],7)
    neck=[(1.645,0,3.285),(1.772,0,3.33),(1.837,0,3.416),(1.86,0,3.506),(1.847,0,3.61),(1.822,0,3.708),(1.81,0,3.802),(1.856,0,3.899),(1.947,0,3.936),(2.066,0,3.945)]
    for i,pt in enumerate(neck):
        p=V(pt);d=(V(neck[min(i+1,9)])-V(neck[max(0,i-1)])).normalized()
        bone='Neck01' if i<4 else 'Neck02' if i<8 else 'Skull'
        part=model.part('Cervicals '+bone,bone)
        part.tube([p+d*t for t in (-.066,-.042,0,.04,.063)],[.101,.113,.085,.11,.099],seg=10)
        normal=V((-d.z,0,d.x))
        part.tube([p,p+normal*.108,p+normal*.168-d*.071,p+normal*.194-d*.093],[.061,.064,.053,.022],9)
        for s in [-1,1]:
            part.tube([p,p+V((0,.121*s,0)),p+V((0,.16*s,0))-d*.117-normal*.057],[.042,.055,.013],8)

def build_limbs(model):
    for side in (-1,1):
        hip=model.part('Pelvic girdle')
        # Ilium, pubis, ischium.
        boneplate=model.part('Ilium','Root','Fossil',.021)
        edge=[(-.752,3.181),(-.575,3.115),(-.368,3.049),(-.105,2.833),(.16,2.778),(.256,3.03),(.464,3.091),(.578,3.305),(.364,3.426),(.088,3.461),(-.282,3.44),(-.714,3.347)]
        hole=[(-.102,3.108),(-.062,3.238),(.11,3.211),(.158,3.092),(.059,2.994),(-.062,3.022)]
        boneplate.plate([edge,hole],lambda x,z,f:(x,side*(.29-.07*f+.017*cos(5*x)),z))
        hip.tube([(.25,.283*side,3.112),(.168,.295*side,2.856),(.206,.235*side,2.521),(.331,.143*side,2.156),(.453,.092*side,1.977),(.556,.067*side,1.917)],
            [.113,.125,.076,.076,.113,.098],seg=12,sub=2,squish=1.2)
        hip.tube([(-.314,.27*side,3.099),(-.315,.286*side,2.891),(-.512,.225*side,2.542),(-.714,.135*side,2.151),(-.729,.082*side,2.026)],
            [.11,.115,.068,.07,.085],seg=10,sub=2)
        hip.oval((.415,.065*side,1.963),(.233,.081,.099))
        leg=model.part('Near leg' if side<0 else 'Far leg')
        offset=.52 if side<0 else -.56
        root=V((.034,side*.42,3.015))
        knee=V((.577+.426*offset,side*.505,1.978-.075*offset))
        ankle=V((-.07+.974*offset,side*.524,.943+.093*offset))
        toe=V((.127+1.27*offset,side*.525,.175))
        leg.oval(root,(.18,.148,.165),13,10)
        leg.shaft(root,knee,.161,.152,(.12,.042*side,.032),seg=15)
        leg.oval(root.lerp(knee,.157),(.156,.146,.175))
        leg.tube([root.lerp(knee,.15),root.lerp(knee,.352)+V((-.123,0,-.05)),root.lerp(knee,.508)+V((-.04,0,0))],[.121,.058,.061],10)
        leg.oval(knee,(.177,.153,.143),13,9)
        leg.shaft(knee,ankle,.144,.101,(-.041,0,.027),seg=12)
        leg.shaft(knee+V((0,.132*side,.017)),ankle+V((.021,.096*side,.006)),.055,.024,(.056,side*.024,0),seg=9)
        leg.oval(ankle,(.135,.121,.113))
        for j in (-1,0,1):
            base=toe+V((-.024*abs(j),j*.118,.004))
            leg.shaft(ankle+V((0,j*.06,0)),base,.057,.067,(.01,j*.016,0),10)
            leg.oval(base,(.087,.077,.071))
            length=.715-.184*abs(j)
            tip=base+V((length,j*.234,-.111))
            prev=base
            for b in range(3):
                dest=base.lerp(tip,[.317,.549,.764][b])+V((0,.011*j,-.041*(b==1)))
                leg.shaft(prev,dest,.069-.009*b,.064-.009*b,seg=9)
                prev=dest
            leg.tube([prev,prev.lerp(tip,.33)+V((0,0,.03)),prev.lerp(tip,.73)+V((0,0,.015)),tip+V((0,0,-.041))],[.057,.059,.038,.004],seg=9,sub=2)
        leg.tube([toe+V((0,0,.207)),toe+V((-.144,-side*.021,.134)),toe+V((-.186,-side*.07,.04))],[.039,.042,.005],8)
        arm=model.part('Forelimbs')
        shoulder=V((1.444,side*.531,2.667))
        elbow=V((1.288,side*.59,2.224))
        wrist=V((1.644,side*.557,2.223))
        arm.tube([(.754,.58*side,3.388),(.97,.647*side,3.202),(1.185,.645*side,3.007),(1.448,.532*side,2.744),shoulder],
               [.061,.054,.041,.086,.084],seg=11,sub=2,squish=1.75)
        arm.tube([shoulder,(1.48,.438*side,2.57),(1.54,.236*side,2.462),(1.57,.026*side,2.403)],[.093,.082,.041,.029],seg=8,sub=2)
        arm.shaft(shoulder,elbow,.072,.058,(.054,side*.02,0))
        arm.shaft(elbow,wrist,.042,.034,(0,side*.023,.016))
        arm.shaft(elbow+V((0,0,.054)),wrist+V((0,0,.074)),.032,.024)
        arm.oval(wrist,.06)
        for j in [-1,1]:
            digit=wrist+V((.159,.019*side,.048*j))
            arm.shaft(wrist,digit,.025,.027,seg=7)
            arm.tube([digit,digit+V((.077,.003*side,.006)),digit+V((.148,-.032*side,-.036)),digit+V((.19,-.071*side,-.105))],[.034,.035,.023,.003],seg=8,sub=2)

def fossil():
    m=Model()
    build_spine(m);build_skull(m);build_limbs(m)
    return m
