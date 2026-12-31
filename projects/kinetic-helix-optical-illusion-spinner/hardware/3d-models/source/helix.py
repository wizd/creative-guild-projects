# MIT | Creative Guild Contributors 2026 | Blender 5.3, factory-startup only
# CONTACT PLAN in mm, see CONNECTIONS.md. Deck sandwich 2/6/7/20; feet contact z=2.
# Tenons x=+-70 embed 12, bearing counterbores 7. Journal z=129 x -81..84.
# Blades x -63..63, pitch 7, pin r=7. Bushings 4.8. Hub engagement L5 R8.
# Crank z=59, bush x76..91. Belt x80, rolling radius 14.2, center distance 70.
import bpy,bmesh,os,sys,json,math,struct,zipfile
from pathlib import Path
from math import pi,tau,sin,cos,radians,sqrt
from mathutils import Vector as V,Matrix as M
from mathutils.geometry import tessellate_polygon
if os.environ.get('OVM_BLENDER'):
    sys.path.insert(0,os.environ['OVM_BLENDER']);import assembly_helpers as ah
else: ah=None
out=Path(__file__).resolve().parents[1]; work=out.parent/'work'; work.mkdir(exist_ok=True)
for d in ['plates','renders','STL']: (out/d).mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
s.unit_settings.system='METRIC';s.unit_settings.length_unit='MILLIMETERS';bpy.context.preferences.filepaths.save_version=0
C={}
for k in ['01   PLINTH','02   BRIDGES','03   WAVE   |   18 × 20°','04   CRANK','05   HARDWARE','06   GRAPHICS','07   ATELIER']:
    c=bpy.data.collections.new(k);s.collection.children.link(c);C[int(k[:2])]=c

def material(name,rgb,met=0,rou=.35,coat=.1):
    a=bpy.data.materials.new(name);a.diffuse_color=(*rgb,1);a.metallic=met;a.roughness=rou
    p=next(n for n in a.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for k,v in [('Base Color',(*rgb,1)),('Roughness',rou),('Metallic',met),('Coat Weight',coat),('Coat Roughness',.21)]:p.inputs[k].default_value=v
    return a
black=material('Obsidian | micro satin',(.018,.024,.033),0,.33,.12);dark=material('Carbon | soft touch',(.008,.012,.017),0,.51,0)
slate=material('Gunmetal | flanks',(.061,.083,.105),.76,.3);gold=material('Champagne | lathe',(.88,.475,.134),.88,.245)
pale=material('Pale gold | polished',(.95,.68,.29),.84,.2);steel=material('Chrome steel',(.52,.61,.7),.96,.22);rubber=material('Drive | graphite TPU',(.014,.018,.021),0,.58,0)
ink=material('Champagne | print',(.87,.6,.28),.48,.31);aqua=material('Petrol | enamel',(.008,.33,.36),.52,.24,.35)
stops=[(0,(.87,.27,.036)),(4,(1.,.55,.108)),(7,(.88,.75,.31)),(9,(.29,.73,.51)),(12,(.015,.63,.57)),(15,(.006,.38,.49)),(17,(.012,.165,.31))]
def spectrum(i):
    for (j,a),(k,b) in zip(stops,stops[1:]):
        if i<=k:return tuple(x+(i-j)/(k-j)*(y-x) for x,y in zip(a,b))
def circ(r,x=0,y=0,n=96,offset=0):return [(x+r*cos(tau*i/n+offset),y+r*sin(tau*i/n+offset)) for i in range(n)]
def rect(w,h,x=0,y=0,r=0,n=10):
    if not r:return [(x+i*w/2,y+j*h/2) for i,j in [(1,1),(-1,1),(-1,-1),(1,-1)]]
    return [(x+i*(w/2-r)+r*cos((q+t/n)*pi/2),y+j*(h/2-r)+r*sin((q+t/n)*pi/2)) for q,(i,j) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]) for t in range(n+1)]
def curve(first,*segs,n=16):
    pts=[first]
    for a,b,c in segs:
        p=pts[-1];pts.extend(tuple((1-t)**3*p[j]+3*t*(1-t)**2*a[j]+3*t*t*(1-t)*b[j]+t**3*c[j] for j in range(2)) for t in [i/n for i in range(1,n+1)])
    return pts
def turn(poly,ang):return [(x*cos(ang)-y*sin(ang),x*sin(ang)+y*cos(ang)) for x,y in poly]
def raw(name,vs,fs):
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(name,me);s.collection.objects.link(o);clean(o);return o
def clean(o,tri=False):
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0101 if tri else .00003)
    if tri:bmesh.ops.triangulate(bm,faces=list(bm.faces),ngon_method='BEAUTY')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.normal_update()
    for e in bm.edges:e.smooth=e.is_manifold and e.calc_face_angle(0)<.54
    for f in bm.faces:f.smooth=True
    bm.to_mesh(o.data);bm.free();o.data.update()
def prism(name,poly,start,end,holes=()):
    loops=[poly]+list(holes);flat=sum(loops,[]);N=len(flat);vs=[(x,y,z) for z in [start,end] for x,y in flat];fs=[];i=0
    for p in loops:
        for j in range(len(p)):
            a,b=i+j,i+(j+1)%len(p);fs.append((a,b,b+N,a+N))
        i+=len(p)
    for f in tessellate_polygon([[V(p) for p in loop] for loop in loops]):fs.extend([f,tuple(i+N for i in f)])
    return raw(name,vs,fs)
def ring(name,r1,r2,a,b,x=0,y=0,n=96):return prism(name,circ(r2,x,y,n),a,b,[circ(r1,x,y,n)] if r1 else [])
def lathe(name,profile,n=128,x=0,y=0):
    vs=[(x+r*cos(i*tau/n),y+r*sin(i*tau/n),z) for r,z in profile for i in range(n)];fs=[]
    for k in range(len(profile)):
        a=k*n;b=(k+1)%len(profile)*n
        for i in range(n):j=(i+1)%n;fs.append((a+i,a+j,b+j,b+i))
    return raw(name,vs,fs)
def inset(loop,d):
    sign=1 if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(loop,loop[1:]+loop[:1]))>0 else -1
    r=[]
    for i,q in enumerate(loop):
        u=(V(q)-V(loop[i-1])).normalized();v=(V(loop[(i+1)%len(loop)])-V(q)).normalized();n=(u+v)/(1+u.dot(v))
        r.append((q[0]-sign*d*n.y,q[1]+sign*d*n.x))
    return r
class Shell:
    def __init__(self):self.v=[];self.f=[]
    def line(self,p,z):
        j=len(self.v);self.v.extend((x,y,z) for x,y in p);return list(range(j,j+len(p)))
    def wall(self,*profiles):
        loops=[self.line(p,z) for p,z in profiles]
        for a,b in zip(loops,loops[1:]):
            assert len(a)==len(b)
            self.f.extend((a[j-1],a[j],b[j],b[j-1]) for j in range(len(a)))
        return loops[0],loops[-1]
    def edge(self,poly,a,b,w,n=3):
        d=abs(w);q=[(inset(poly,w*(1-sin(t*pi/(2*n)))),d*(1-cos(t*pi/(2*n)))) for t in range(n+1)]
        return self.wall(*([(p,a+z) for p,z in q]+[(p,b-z) for p,z in reversed(q)]))
    def cap(self,*lines):
        from mathutils.geometry import delaunay_2d_cdt
        ids=sum(lines,[]);indexes={idx:i for i,idx in enumerate(ids)};coords=[V(self.v[i][:2]) for i in ids];polys=[]
        for loop in lines:
            p=[indexes[i] for i in loop];polys.append(p if sum(coords[a].cross(coords[b]) for a,b in zip(p,p[1:]+p[:1]))>0 else p[::-1])
        _,_,ts,orig,_,regions=delaunay_2d_cdt(coords,[],polys,0,1.e-6)
        assert all(len(t)==1 for t in orig)
        self.f.extend(tuple(ids[orig[i][0]] for i in t) for t,reg in zip(ts,regions) if reg==[0])
    def make(self,name):return raw(name,self.v,self.f)
def apply(o,m):
    with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o],selected_editable_objects=[o]):assert bpy.ops.object.modifier_apply(modifier=m.name)=={'FINISHED'}
    return o
def boolean(o,c,op='DIFFERENCE'):
    m=o.modifiers.new('machine','BOOLEAN');m.solver='EXACT';m.operation=op;m.object=c;apply(o,m);bpy.data.objects.remove(c,do_unlink=True);return o
def bevel(o,w,seg=3,angle=.55):
    if w and o.name.startswith(('Thrust_', 'Stop', 'Race_', 'Shield', 'Axle_head','Nut_washer','Handle_shim','Spindle_nut','Thrust_in','Thrust_out','Handle_lock','Trim_disc')):
        polyloops=[];bm=bmesh.new();bm.from_mesh(o.data);zlo=min(v.co.z for v in bm.verts);zhi=max(v.co.z for v in bm.verts)
        edges=[e for e in bm.edges if all(v.co.z==zlo for v in e.verts) and e.calc_face_angle(0)>1.0]
        while edges:
            a,b=edges.pop().verts;loop=[a,b]
            while b!=a:
                e=next(e for e in edges if b in e.verts[:]);b=e.other_vert(b);edges.remove(e);loop.append(b)
            polyloops.append([tuple(v.co.xy) for v in loop[:-1]])
        bm.free();polyloops.sort(key=lambda q:max(x for x,y in q),reverse=True);g=Shell();ends=[g.edge(q,zlo,zhi,w if i==0 else -w,seg) for i,q in enumerate(polyloops)];g.cap(*[q[0] for q in ends]);g.cap(*[q[1] for q in ends]);o.data.clear_geometry();o.data.from_pydata(g.v,[],g.f);o.data.update();return o
    if w:
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.dissolve_limit(bm,angle_limit=.0001,verts=list(bm.verts),edges=list(bm.edges));bm.to_mesh(o.data);bm.free();o.data.update()
        m=o.modifiers.new('Edge break','BEVEL');m.width=w;m.segments=seg;m.limit_method='ANGLE';m.angle_limit=angle;m.use_clamp_overlap=False;apply(o,m)
    return o
X=M(((0,0,1,0),(1,0,0,0),(0,1,0,0),(0,0,0,1)));I=M.Identity(4)
def tr(x=0,y=0,z=0):return M.Translation((x,y,z))
def rz(a):return M.Rotation(a,4,'Z')
def empty(name,z,c):
    o=bpy.data.objects.new(name,None);C[c].objects.link(o);o.location.z=z*.001;o.empty_display_size=.01;return o
wave=empty('Wave • 10 rpm',129,3);crank=empty('Flywheel • 10 rpm',59,4)
parts={};objects=[];printdata={};record=[]
def finish(o,mat,c,pose=I,root=None,printable=False,edge=None):
    clean(o,True);o.data.materials.clear();o.data.materials.append(mat);o.data.update();name=o.name
    if edge:
        o.data.materials.append(edge)
        for f in o.data.polygons:
            if .17<abs(f.normal.z)<.98:f.material_index=1
    if printable:
        bm=bmesh.new();bm.from_mesh(o.data);vol=bm.calc_volume(signed=True);bad=sum(not e.is_manifold or not e.is_contiguous for e in bm.edges);bm.free();assert vol>0 and bad==0,(name,bad,vol)
        vs=[list(v.co) for v in o.data.vertices];fs=[list(p.vertices) for p in o.data.polygons];lo=[min(p[i] for p in vs) for i in range(3)];dims=[max(p[i] for p in vs)-lo[i] for i in range(3)]
        vs=[[round(p[i]-lo[i],5) for i in range(3)] for p in vs];printdata[name]=(vs,fs,dims);record.append([name,*dims,len(fs),vol,mat.name]);print('PART',name,len(fs),round(vol,1),flush=True)
    o.data.transform(M.Scale(.001,4)@pose);o.data.update();o.parent=root
    for col in list(o.users_collection):col.objects.unlink(o)
    C[c].objects.link(o);objects.append(o);parts[name]=o
    if ah:ah.finalize_object(o)
    return o
# Plinth, two-color reveal, accessible N20 pocket and slip cover
for k in (-1,1):
    for j in (-1,1):finish(bevel(ring('Foot_%d_%d'%(k,j),0,6.5,0,2,70*k,32*j,48),.4),rubber,5)
for name,w,h,r,a,b,m,be in [('Keel',172,86,12,2,6,black,1.1),('Reveal',171.4,85.4,11.7,6,7,gold,.17),('Deck',176,90,14,7,20,black,1.7)]:
    o=bevel(prism(name,rect(w,h,-2,0,r,20),a,b),be,4)
    if name=='Deck':
        for k in (-1,1):
            for j in (-1,1):boolean(o,prism('slot',rect(10.4,12.4,k*70,j*21),6,21))
        for w,h,x,y in [(34,16,43,27),(12,7,21,27),(5,12,30,40)]:boolean(o,prism('bay',rect(w,h,x,y),6,21))
    finish(o,m,1,printable=True)
# Lid prints broad face down, plug up. Relief clears motor output and wiring.
o=bevel(prism('Bay_cover',rect(49,20,37.5,27,3),0,1.6),.36);boolean(o,prism('tab',rect(33.5,15.5,43,27,1),1.3,2.6),'UNION');finish(o,slate,1,tr(0,54,21.6)@M.Rotation(pi,4,'X'),printable=True)
# Bridges. The open arch and taper are continuous cubic curves; same datum on both sides.
right=curve((34,20),((32,33),(23,41),(22,60)),((21,83),(17,113),(16,130)),((15.5,139),(9,145),(0,145)),n=24)
border=right+[(-u,v) for u,v in reversed(right[:-1])]+[(-27,20),(-27,8),(-15,8),(-15,20),(-12,20)]
border+=curve((-12,20),((-10,36),(-8,45),(0,45)),((8,45),(10,36),(12,20)))[1:]+[(15,20),(15,8),(27,8),(27,20)]
window=curve((0,71),((10,71),(12,76),(11,87)),((10,98),(9,107),(0,107)),((-9,107),(-10,98),(-11,87)),((-12,76),(-10,71),(0,71)))[:-1]
for k in [-1,1]:
    g=Shell();t0,t1=g.edge(border,0,10,.66);w0,w1=g.edge(window,0,10,-.66);d0,d1=g.edge(circ(2.62 if k==1 else 6.6,0,59,80),0,10,-.24)
    h0,h1=g.wall(*[(circ(r,0,129,128),z) for r,z in [(8.85,0),(8.5,.35),(8.5,3),(11.05,3),(11.05,9.8),(11.25,10)]])
    g.cap(t0,w0,d0,h0);g.cap(t1,w1,d1,h1);o=g.make('Bridge_R' if k==1 else 'Bridge_L');finish(o,black,2,tr(65*k)@X@(I if k>0 else M.Rotation(pi,4,'Y')),printable=True)
    def bearing(name,ri,ro,a,b,m,w):finish(bevel(ring(name+('_L' if k<0 else '_R'),ri,ro,*sorted((a*k,b*k)),n=112),w),m,5,X,wave if name in ['Race_inner','Shim'] else None) if name in ['Race_inner','Shim'] else finish(bevel(ring(name+('_L' if k<0 else '_R'),ri,ro,*sorted((a*k,b*k)),n=112),w),m,5,tr(z=129)@X)
    bearing('Race_outer',9.35,11,68,75,steel,.14);bearing('Shield',6.15,9.35,68.32,74.68,dark,.12);bearing('Race_inner',4,6.15,68,75,steel,.15)
    finish(bevel(ring('Thrust_'+('L' if k<0 else 'R'),4.12,6,0,4.8),.2),gold,3,tr(63 if k==1 else -67.8)@X,wave,True)
    # Painted foil edge on the outside of each upper bearing seat
    finish(ring('Seat_gilt_'+str(k),11.9,12.8,*sorted([75*k,75.045*k]),0,129,128),gold,6,X)
# Rotor plates. Intrinsic index hole angle cancels each installed phase.
half=curve((11.5,0),((11,12),(21,33),(5,43)),((-2,47.5),(-11,44),(-9,36)),((-5,20),(-12,13),(-11.5,0)),n=24)[:-1]
outline=half+[(-x,-y) for x,y in half];eye=curve((0,20),((0,17),(4,17),(6,21)),((11,31),(6,39),(-1,40)),((-4,40),(-5,38),(-3,34)),((-1,29),(0,25),(0,20)),n=12)[:-1]
seg={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgecd','7':'abc','8':'abcdefg','9':'abfgcd'}
for i in range(18):
    a=radians(20*i);key=turn([(7,0)],-a)[0];name=f'Vane_{i+1:02d}_{20*i:03d}deg'
    g=Shell();l0,l1=g.edge(outline,0,3.6,.72,4);p0,p1=g.edge(eye,0,3.6,-.47);q0,q1=g.edge([(-x,-y) for x,y in eye],0,3.6,-.47)
    h0,h1=g.wall((circ(10,n=112),3.6),(circ(10,n=112),6.8),(circ(9.8,n=112),7))
    u,v=g.wall((circ(4.105),0),(circ(4.105),7));j,k=g.wall((circ(1.125,*key,n=40),0),(circ(1.125,*key,n=40),7));g.cap(l0,p0,q0,u,j);g.cap(h1,v,k);marks=[]
    for x,d in zip([-.9,2.65],f'{i+1:02d}'):
        for letter,(dx,dy,w,h) in zip('abcdefg',[(0,2.2,1.68,.64),(1.24,1.1,.63,1.66),(1.24,-1.1,.63,1.66),(0,-2.2,1.68,.64),(-1.24,-1.1,.63,1.66),(-1.24,1.1,.63,1.66),(0,0,1.68,.64)]):
            if letter in seg[d]:
                mark,tip=g.wall((rect(w,h,x+dx,14+dy),3.6),(rect(w,h,x+dx,14+dy),4.2));g.cap(tip);marks.append(mark)
    g.cap(l1,p1,q1,h0,*marks);o=g.make(name)
    mat=material(f'Silk {i+1:02d}',spectrum(i),.63,.255,.25);ed=material(f'Gloss {i+1:02d}',tuple(min(1,v*1.18+.026) for v in spectrum(i)),.71,.205,.22)
    o=finish(o,mat,3,tr(-63+7*i)@X@rz(a),wave,True,ed);o['phase_deg']=i*20;o['position']=i+1
for name,x1,x2,r,y,m in [('Journal',-81,84,4,0,steel),('Index_pin',-62.5,62.5,1,7,steel)]:
    if ah:o=ah.make_rod(name,(x1,y,0),(x2,y,0),r,segments=96);finish(bevel(o,.13),m,3,I,wave)
    else:finish(bevel(ring(name,0,r,x1,x2,y),.13),m,3,X,wave)
finish(bevel(ring('Stop',4.08,7,0,5),.44),slate,3,tr(-81)@X,wave,True)
# Gears are unnecessary. Matched 45-degree groove flanks support a polyurethane round belt.
prof=[(4.08,0),(14.7,0),(15,.3),(15,1.2),(13.2,3),(13.2,5),(15,6.8),(15,7.7),(14.7,8),(4.08,8)]
finish(lathe('Crown',prof,160),gold,3,tr(76)@X,wave,True)
for r,R,m in [(6.4,7.3,black),(12.2,12.6,pale)]:finish(ring('Crown_detail',r,R,84,84.045),m,6,X,wave)
# Wheel prints front down, integral pulley upwards; five swept windows and a running handle.
slot=curve((16,-2),((16,-5),(19,-9),(23,-9)),((26,-9),(26,4),(21,11)),((19,14),(13,10),(14,7)),((15,4),(16,2),(16,-2)),n=12)[:-1]
cy,cz=28.5,0
g=Shell();l0,l1=g.edge(circ(35,n=160),0,7,1.0,4);windows=[g.edge(turn([(20+(x-18.65)*.66,y*.86) for x,y in slot],(q+.5)*tau/5),0,7,-.48) for q in range(5)]
u,v=g.wall((circ(4.075),0),(circ(4.075),15));j,k=g.wall((circ(1.65,cy,cz,48),0),(circ(1.65,cy,cz,48),7));h0,h1=g.wall(*[(circ(r,n=160),z) for r,z in [(15,7),(15,8.2),(13.2,10),(13.2,12),(15,13.8),(15,14.7),(14.7,15)]])
m0,m1=g.wall((circ(1.65,-cy,cz,48),0),(circ(1.65,-cy,cz,48),7))
g.cap(l0,u,j,m0,*[p[0] for p in windows]);g.cap(l1,h0,k,m1,*[p[1] for p in windows]);g.cap(h1,v);wheel=g.make('Flywheel');finish(wheel,slate,4,tr(91)@X@M.Rotation(pi,4,'X'),crank,True,gold)
for r,R,m in [(33.05,33.8,gold),(32.63,32.8,pale),(9.5,10.25,gold),(6.4,9.5,black)]:finish(ring('Flywheel_band',r,R,91,91.05,n=160),m,6,X,crank)
finish(ring('Oilite',2.53,4,76,91),gold,4,X,crank)
def bolt(name,r,a,b,y=0,z=0,n=72,mat=steel,root=None,hole=0,bev=.12):
    o=prism(name,circ(r,y,z,n),a,b,[circ(hole,y,z,48)] if hole else []);finish(bevel(o,bev,2),mat,5,X,root)
bolt('Spindle',2.5,57,92,0,59);bolt('Spindle_nut',4.62,60,64,0,59,6,steel,None,2.5);bolt('Nut_washer',5,64,65,0,59,72,steel,None,2.59)
bolt('Thrust_in',5,75,76,0,59,72,steel,None,2.59);bolt('Thrust_out',5,91.2,92,0,59,72,steel,None,2.59)
finish(bevel(prism('Axle_head',circ(4.25,0,59),92,95.3,[circ(2.3,0,59,6)]),.16),gold,5,X)
bolt('Axle_recess',2.28,92,93.3,0,59,6,dark,None,0,.03)
bolt('Trim_pin',1.5,84,100,-cy,cz,48,steel,crank);bolt('Trim_head',2.8,81.65,84,-cy,cz,48,steel,crank)
for i in range(5):bolt('Trim_disc_%d'%i,4,91+i,92+i,-cy,cz,64,gold,crank,1.6,.09)
bolt('Handle_lock_trim',3.17,96,100,-cy,cz,6,slate,crank,1.5)
bolt('Handle_pin',1.5,84,109,cy,cz,48,steel,crank);bolt('Handle_head',2.8,81.65,84,cy,cz,48,steel,crank)
bolt('Handle_shim',3.0,91,91.6,cy,cz,48,gold,crank,1.55,.08)
finish(lathe('Finger_roll',[(1.7,0),(3.9,0),(4.7,.8),(4.7,2),(4.2,2.5),(4.2,10.5),(4.7,11),(4.7,12.2),(3.9,13),(1.7,13)],96),gold,4,tr(91.8,cy,cz)@X,crank,True)
bolt('Handle_lock',3.17,105,109,cy,cz,6,slate,crank,1.5)
# Continuous stationary outline. A uniform round belt has no visible moving seam.
path=[(14.2*cos(i*pi/96),129+14.2*sin(i*pi/96),i*pi/96) for i in range(97)]+[(14.2*cos(i*pi/96),59+14.2*sin(i*pi/96),i*pi/96) for i in range(96,193)]
verts=[(80+sin(t*tau/20),y+cos(t*tau/20)*cos(a),z+cos(t*tau/20)*sin(a)) for y,z,a in path for t in range(20)];faces=[]
for i in range(len(path)):
    for t in range(20):faces.append(tuple(j%len(path)*20+k%20 for j,k in [(i,t),(i,t+1),(i+1,t+1),(i+1,t)]))
finish(raw('Round_belt',verts,faces),rubber,4)
# Front hot foil wordmark and wave signature. Non-structural, excluded from STL.
def typeface(name,text,x,y,z,size,space):
    f=bpy.data.curves.new(name,'FONT');f.body=text;f.size=size;f.align_x='CENTER';f.align_y='CENTER';f.space_character=space;f.extrude=.022;f.resolution_u=6
    o=bpy.data.objects.new(name,f);C[6].objects.link(o);o.location=(x/1000,y/1000,z/1000);o.rotation_euler.x=pi/2;o.scale=(.001,)*3;f.materials.append(ink);return o
typeface('Signature','HELIXWAVE',0,-45.015,13.5,6.4,1.42)
for k in range(9):
    h=2.6+1.9*cos(k*pi/4);finish(prism('Wave_mark',rect(.66,h,-37+k*1.28,13.5+1.2*sin(k*pi/4),.3,4),45,45.04),ink,6,M.Rotation(pi/2,4,'X'))
# Check nominal assembly overlaps using measured projections and true shoulders.
if ah:
    checks=[]
    for a,b,ax,d in [('Keel','Reveal','y',80),('Reveal','Deck','y',80),('Flywheel','Oilite','x',14.9),('Crown','Journal','x',7.9),('Stop','Journal','x',4.99),('Spindle','Bridge_R','x',9.9),('Spindle','Oilite','x',14.9),('Handle_pin','Finger_roll','x',12.9),('Round_belt','Crown','x',1.99),('Round_belt','Flywheel','x',1.99)]+[(a+'_'+k,b+'_'+k if b in ('Bridge','Race_inner') else b,axis,d) for k in 'LR' for a,b,axis,d in [('Bridge','Deck','z',11.99),('Race_outer','Bridge','x',6.99),('Race_inner','Journal','x',6.99),('Thrust','Journal','x',4.79)]]+[(a,b,'x',6.48) for a in printdata if a.startswith('Vane') for b in ['Journal','Index_pin']]:
        checks.append(ah.check_overlap(parts[a],parts[b],ax,d*.001))
    audit=ah.audit_transforms();print('TRANSFORMS',audit);assert audit['ok'] and all(q['ok'] for q in checks),[q for q in checks if not q['ok']]
    (work/'contacts.json').write_text(json.dumps(checks,indent=2))
s.frame_start=1;s.frame_end=144;s.render.fps=24
for root,phase in [(wave,0),(crank,145)]:
    for frame,angle in [(1,phase),(145,phase+360)]:
        root.rotation_euler.x=radians(angle);root.keyframe_insert('rotation_euler',index=0,frame=frame)
    action=root.animation_data.action
    for fc in action.layers[0].strips[0].channelbags[0].fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
        fc.modifiers.new('CYCLES')
s.frame_set(1);bpy.context.view_layer.update()
s.world=bpy.data.worlds.new('Gallery');s.world.color=(.22,.25,.3)
s.display.render_aa='FXAA'
(work/'prints.json').write_text(json.dumps(printdata));(work/'record.json').write_text(json.dumps(record))
bpy.ops.wm.save_as_mainfile(filepath=str(work/'01_form.blend'))
