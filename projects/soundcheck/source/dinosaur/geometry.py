"""Small procedural mesh toolkit for the original fossil maquette."""
import math
from math import sin, cos, pi
from random import Random
from collections import defaultdict

import bpy
import bmesh
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

rng=Random(8420)
V=Vector

class Part:
    def __init__(self, material='Fossil'):
        self.verts=[]
        self.faces=[]
        self.mat=material
    def vertex(self, p):
        self.verts.append(tuple(p))
        return len(self.verts)-1
    def face(self, *indices):
        self.faces.append(tuple(indices))
    def cap(self,ring,flipped=False):
        if flipped:ring=ring[::-1]
        self.face(*ring)
    def join(self,a,b):
        for i in range(len(a)):
            j=(i+1)%len(a)
            self.face(a[i],a[j],b[j],b[i])
    def tube(self, points, radii, seg=9, sub=1, squish=1, axis=None, rough=.035):
        if isinstance(radii,(int,float)):radii=[radii]*len(points)
        assert len(points)==len(radii) and len(points)>=2
        knots=[V(p) for p in points]
        curve=[];widths=[]
        for i in range(len(knots)-1):
            a=knots[max(i-1,0)];b=knots[i];c=knots[i+1];d=knots[min(i+2,len(knots)-1)]
            for s in range(sub):
                t=s/sub
                u=.5*((b*2)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)
                curve.append(u)
                widths.append((1-t)*radii[i]+t*radii[i+1])
        curve.append(knots[-1]);widths.append(radii[-1])
        previous=None
        initial=V(axis) if axis else None
        for i,(p,r) in enumerate(zip(curve,widths)):
            tangent=(curve[min(i+1,len(curve)-1)]-curve[max(0,i-1)]).normalized()
            if initial is None or abs(initial.dot(tangent))>.97:
                initial=V((0,1,0)) if abs(tangent.y)<.85 else V((0,0,1))
            u=(initial-initial.dot(tangent)*tangent).normalized()
            v=tangent.cross(u).normalized()
            initial=u
            ring=[]
            for j in range(seg):
                a=j*2*pi/seg
                rr=r*rng.uniform(1-rough,1+rough)
                ring.append(self.vertex(p+(u*cos(a)+v*(sin(a)*squish))*rr))
            if previous is None:self.cap(ring,True)
            else:self.join(previous,ring)
            previous=ring
        self.cap(previous)
    def oval(self,p,r,seg=10,lat=7,rough=.045):
        x,y,z=p
        if isinstance(r,(int,float)):r=(r,r,r)
        sx,sy,sz=r;prev=None
        for j in range(1,lat):
            a=pi*(j/lat-.5)
            ring=[]
            for i in range(seg):
                t=2*pi*i/seg
                f=rng.uniform(1-rough,1+rough)
                ring.append(self.vertex((x+sx*cos(t)*cos(a)*f,y+sy*sin(t)*cos(a)*f,z+sz*sin(a)*f)))
            if prev is None:self.cap(ring,True)
            else:self.join(prev,ring)
            prev=ring
        self.cap(prev)
    def shaft(self,p,q,r,other=None,bow=(0,0,0),seg=10):
        p,q=V(p),V(q)
        if other is None:other=r
        t=[0.,.042,.105,.23,.5,.75,.9,.965,1.]
        pts=[p.lerp(q,i)+V(bow)*(4*i*(1-i)) for i in t]
        sizes=[1.05,1.42,1.25,.86,.75,.86,1.22,1.32,.92]
        self.tube(pts,[s*(r*(1-a)+other*a) for s,a in zip(sizes,t)],seg=seg,rough=.056)
    def plate(self, contours, place, bevel=.0):
        """One solid plate of variable width, with through openings in the source profile."""
        loops=[[V(p) for p in ring] for ring in contours]
        triangles=tessellate_polygon(loops)
        flat=[v for loop in loops for v in loop]
        a=[self.vertex(place(x,z,0)) for x,z in flat]
        b=[self.vertex(place(x,z,1)) for x,z in flat]
        for i,j,k in triangles:
            self.face(a[i],a[j],a[k]);self.face(b[k],b[j],b[i])
        start=0
        for loop in loops:
            self.join(a[start:start+len(loop)],b[start:start+len(loop)])
            start+=len(loop)
    def make(self,name,materials,bevel=0):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts,[],self.faces);mesh.update()
        bm=bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if bevel:
            sel=[e for e in bm.edges if e.is_manifold and e.calc_face_angle(0)>0.55]
            bmesh.ops.bevel(bm,geom=sel,offset=bevel,segments=3,affect='EDGES',clamp_overlap=True,profile=.52)
            bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        for f in bm.faces:
            f.smooth=True
        for edge in bm.edges:
            edge.smooth=edge.is_manifold and edge.calc_face_angle(0)<1.02
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(materials[self.mat])
        # Each triangle gets the most face-on projection; the hand-made texture is seamless.
        uv=mesh.uv_layers.new(name="Mineral UV")
        for f in mesh.polygons:
            n=f.normal
            ax=max(range(3),key=lambda j:abs(n[j]))
            for i in f.loop_indices:
                p=mesh.vertices[mesh.loops[i].vertex_index].co
                u=p[(ax+1)%3];v=p[(ax+2)%3]
                uv.data[i].uv=(u*.75+.41,v*.75+.49)
        ob=bpy.data.objects.new(name,mesh)
        bpy.context.collection.objects.link(ob)
        return ob

class Model:
    def __init__(self):
        self.parts={}
        self.groups={}
        self.bevels={}
    def part(self,name,owner='Root',material='Fossil',bevel=0):
        if name not in self.parts:
            self.parts[name]=Part(material)
            self.groups[name]=owner
            self.bevels[name]=bevel
        assert self.groups[name]==owner
        return self.parts[name]
    def create(self,mats):
        return [(p.make(n,mats,self.bevels[n]),self.groups[n]) for n,p in self.parts.items()]
