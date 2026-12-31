# MIT · Creative Guild Contributors 2026
# Connection plan (mm), see also connections.md:
# table z0 -> shell; front ledge d3.60 -> PSA .15 -> mat d3.45 -> PSA .20 -> glass d3.65
# pilot posts x±51 z17/87 -> PCB y32; side bushing y31 z52 -> D arbor -> crown x62.85
# rear ledge y51.9 -> 4 pairs 5x2 magnets -> door y52 -> integral cell tray y43.5
# base well z11 -> Type C. Check projected engagement >=5 mm on major joints, avoid solid interference.
import os,sys,math,json,bpy,bmesh
from math import sin,cos,pi,sqrt,tan,radians
from mathutils import Vector, Matrix
from pathlib import Path
base=Path.cwd(); work=base/'work'; out=base/'output'; work.mkdir(exist_ok=True); (out/'print').mkdir(exist_ok=True,parents=True)
if os.getenv('OVM_BLENDER'):
    sys.path.insert(0,os.environ['OVM_BLENDER']); import assembly_helpers as ah
    print('FDM rules', [v['rule'] for v in ah.query_design_rules('snap fit wall thickness',2)['matches']])
else: ah=None
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.unit_settings.system='METRIC'; sc.unit_settings.length_unit='MILLIMETERS';sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';bpy.context.preferences.filepaths.save_version=0
def coll(n):
    a=bpy.data.collections.new(n);sc.collection.children.link(a);return a
M=coll('01   /   PRINT   •   four shells'); H=coll('02   /   HARDWARE   •   interface witnesses')
def mesh(n,vs,fs,col=None):
    me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);(col or M).objects.link(o);normal(o);return o
def normal(o,clean=False):
    bm=bmesh.new();bm.from_mesh(o.data)
    if clean:
        bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.0005)
        bmesh.ops.dissolve_degenerate(bm,edges=bm.edges[:],dist=.0005)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(o.data);bm.free();o.data.update()
def stack(n,rings,loop=False,col=None):
    L=len(rings);N=len(rings[0]);fs=[]
    for i in range(L if loop else L-1):
        a=i*N;b=(i+1)%L*N
        for j in range(N):
            k=(j+1)%N;fs.append((a+j,a+k,b+k,b+j))
    if not loop:fs+=[tuple(range(N)),tuple(range((L-1)*N,L*N))]
    return mesh(n,[v for r in rings for v in r],fs,col)
def rr(w,h,r,N=12):
    return [(a*(w/2-r)+r*cos((i+j/N)*pi/2),b*(h/2-r)+r*sin((i+j/N)*pi/2)) for i,(a,b) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]) for j in range(N+1)]
def extr(n,w,h,r,a,b,fun,N=10,col=None):return stack(n,[[fun(x,z,d) for x,z in rr(w,h,r,N)] for d in (a,b)],col=col)
def rear(x,z,y):return (x,y,z+52)
def side(y,z,x):return (x,y+31,z+52)
def lathe(n,profil,transform,N=64,col=None):
    return stack(n,[[transform(r*cos(2*pi*i/N),r*sin(2*pi*i/N),d) for i in range(N)] for d,r in profil],col=col)
def cyl(r,a,b,fun,N=48,n='cut',col=None):return lathe(n,[(a,r),(b,r)],fun,N,col)
def apply(o,mod):
    bpy.context.view_layer.objects.active=o
    assert 'FINISHED' in bpy.ops.object.modifier_apply(modifier=mod.name)
def boolean(o,c,add=False):
    mod=o.modifiers.new('Tool','BOOLEAN');mod.operation='UNION' if add else 'DIFFERENCE';mod.solver='EXACT';mod.object=c;apply(o,mod);bpy.data.objects.remove(c,do_unlink=True);assert len(o.data.vertices)>0
A=radians(12);C=cos(A);S=sin(A);T=tan(A)
# Rounded tangent of the mitred front is normalized to a zero lower bound.
profile=[(2.25*(1-cos(i*pi/20)),2.25*(1-sin(i*pi/20))) for i in range(11)]
K=-min(T*e+d/C for d,e in profile);Y0=K+52*T
def page(x,q,d):return (x,Y0+S*q+C*d,52+C*q-S*d)
def shellLoop(w,h,r,s,e):return [(x,(52+z)*T+K+s/C,52+z) for x,z in rr(w-2*e,h-2*e,r-e,18)]
rings=[shellLoop(124,104,10,d,e) for d,e in profile]
for i in range(11):
    a=pi*i/20;e=1.8*(1-cos(a));rings.append([(x,54.2+1.8*sin(a),52+z) for x,z in rr(124-2*e,104-2*e,10-e,18)])
body=stack('02_Case',rings)
boolean(body,extr('rabbet',106,85,6.6,-5,3.6,page,16))
boolean(body,extr('window',96,73,3,-6,16,page,10))
# The upper and lower boundaries of the PCB clearway are horizontal, the web follows the dial.
path=rr(110,78,2,12)
boolean(body,stack('bay',[[(x,(52+z)*T+K+7/C,52+z) for x,z in path],[(x,61,52+z) for x,z in path]]))
boolean(body,extr('glass shelf',94,81.5,1.5,3.1,6.3,lambda x,q,d:page(x,q-1.5,d)))
boolean(body,extr('flex',38,11.8,1.5,4.65,15,lambda x,q,d:page(x,q-40,d)))
boolean(body,extr('door seat',115.6,95.6,7.3,51.9,60,rear,16))
boolean(body,cyl(6.2,50.2,59,lambda x,z,y:(x+54.6,y,52+z),64))
for x in (-51,51):
    for z in (17,87):
        f=lambda u,v,y:(x+u,y,z+v)
        boolean(body,cyl(3.35,z*T+K+5.30,32,f,48),True)
        boolean(body,cyl(1.05,25,33,f,40))
boolean(body,cyl(3.7,50,68,side,72));boolean(body,cyl(6.5,57.8,68,side,80))
def port(x,y,z):return (x-29,y+40.5,z)
boolean(body,extr('plug boot',16,9,3,-2,11,port,12));boolean(body,extr('port',11,5,2.45,10,17,port,12))
cover=stack('03_Door',[ [rear(x,z,y) for x,z in rr(115-2*t,95-2*t,7-t,16)] for y,t in [(52,0),(55.3,0),(55.56,.05),(55.8,.2),(55.95,.44),(56,.70)] ])
def tray(x,z,y):return (x,y,z+46)
boolean(cover,extr('tray',74,48,4,43.5,53,tray),True);boolean(cover,extr('cell',70,44,2,41,52,tray))
boolean(cover,extr('exit',12,9,1.6,41,51,lambda x,z,y:(x+18,y,z+69)))
mags=[]
for x in (-49,49):
    for z in (8.6,95.4):
        f=lambda u,v,y:(x+u,y,z+v)
        boolean(body,cyl(2.65,49.8,53,f));boolean(cover,cyl(2.65,51,54.1,f))
        for y in [49.90,52.0]:mags.append(cyl(2.5,y,y+2,f,48,'Magnet_%s_%s_%s'%(x,z,y),H))
# The two closely spaced material bands are a hot-foil detail on one continuous printed part.
bezelP=[(105.4,84.4,6.3,3.45),(105.4,84.4,6.3,.85),(105.30,84.30,6.25,.56),(105,84,6.1,.30),(104.5,83.5,5.85,.18),(104,83,5.6,.15),(102.3,81.3,4.75,.15),(101.6,80.6,4.4,.15),(95.2,74,3.6,.15),(94.0,72.8,3,.21),(93,71.8,2.5,.4),(86.6,65.4,.95,2.30),(85.8,64.6,.55,2.5),(84.8,63.6,.18,2.68),(84.8,63.6,.18,3.45)]
bezel=stack('01_Mat',[[page(x,q,d) for x,q in rr(w,h,r,16)] for w,h,r,d in bezelP],True)
for p in bezel.data.polygons:p.material_index={6:1,12:2,13:2}.get(p.index//68,0)
# Crown with 56 physical axial flutes, polished shoulders, inset enamel point, D socket.
N=56*8
knurlprofile=[(62.85,10.53,0),(63.02,10.91,0),(63.35,11.14,0),(63.75,11.14,0),(64.02,10.89,0),(64.25,10.89,.61),(68.40,10.89,.61),(68.65,10.89,0),(68.90,11.14,0),(69.36,11.14,0),(69.72,10.99,0),(69.94,10.69,0),(70,10.36,0),(70,9.52,0),(69.82,9.36,0),(69.82,9.12,0),(70,8.95,0),(70,8.64,0),(69.66,8.23,0),(69.60,7.9,0)]
knob=stack('04_Crown',[[side((r+f*(.5-.5*cos(2*pi*i/8)))*cos(2*pi*i/N),(r+f*(.5-.5*cos(2*pi*i/8)))*sin(2*pi*i/N),x) for i in range(N)] for x,r,f in knurlprofile])
def Dshaft(a,b,r,flat,name,col=None):
    ang=math.acos(flat/r);return stack(name,[[side(r*sin(t),r*cos(t),d) for t in [ang+(2*pi-2*ang)*i/64 for i in range(65)]] for d in (a,b)],col=col)
boolean(knob,Dshaft(61,68.85,3.10,2.50,'arbor'))
boolean(knob,cyl(.83,69.24,71,lambda y,z,x:side(y,z+6.15,x),48))
for p in knob.data.polygons:
    x,y,z=p.center
    if x>69.20 and sqrt((y-31)**2+(z-58.15)**2)<.87 and len(p.vertices)<100:p.material_index=1
    if 69.78<x<69.86 and 9.09<math.hypot(y-31,z-52)<9.4:p.material_index=1
parts=[bezel,body,cover,knob]
glass=extr('Paper',91,77,.45,3.65,4.95,lambda x,q,d:page(x,q-3.30,d),12,H)
arbor=Dshaft(61.03,68.35,3,2.4,'D_shaft',H);bush=cyl(3.5,54.9,61.03,side,64,'Bushing',H)
# ring nut with clearance around barrel
nut=stack('Lock_nut',[[side(r*cos(i*pi/3),r*sin(i*pi/3),x) for i in range(6)] for x,r in [(57.8,5.8),(60,5.8),(60,4.2),(57.8,4.2)]],True,H)
usb=extr('Type_C',9.2,3.45,1.65,11.05,18,port,12,H);boolean(usb,extr('mouth',8.51,2.85,1.4,10,16.8,port,12))
blade=extr('Tongue',6.6,.74,.34,12,16.8,port,8,H)
board=extr('USB_breakout',15,8,.8,13,14.15,port,8,H);boolean(board,extr('mouth',9.4,3.65,1.72,10,16.8,port,12))
# section by section color labels
colors={'Brass':(.62,.33,.112),'Clay':(.72,.60,.45),'Bronze':(.065,.032,.014),'Walnut':(.114,.045,.020),'Paper':(.84,.81,.73),'Steel':(.41,.44,.48),'Graphite':(.028,.031,.03)}
mat={}
for n,c in colors.items():
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);mat[n]=m
for o in list(M.objects)+list(H.objects):
    names={bezel:['Clay','Brass','Bronze'],body:['Walnut'],cover:['Walnut'],knob:['Brass','Bronze'],glass:['Paper'],blade:['Graphite'],board:['Graphite'],nut:['Brass']}.get(o,['Steel'])
    indices=[p.material_index for p in o.data.polygons]
    o.data.materials.clear()
    for n in names:o.data.materials.append(mat[n])
    for p,i in zip(o.data.polygons,indices):p.material_index=i if i<len(names) else 0
    normal(o,True)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=bm.faces[:],quad_method='BEAUTY',ngon_method='BEAUTY');bm.normal_update()
    for f in bm.faces:f.smooth=True
    for e in bm.edges:e.smooth=e.calc_face_angle(0)<radians(24)
    print(o.name,len(bm.faces),'vol',bm.calc_volume(signed=True),'nm',sum(not e.is_manifold for e in bm.edges),'min',min(f.calc_area() for f in bm.faces))
    bm.to_mesh(o.data);bm.free();o.data.transform(Matrix.Scale(.001,4));o.data.update()
    if ah:ah.finalize_object(o)
if ah:
    for a,b,ax in [(body,bezel,'x'),(body,cover,'x'),(body,bush,'z'),(arbor,knob,'x'),(glass,bezel,'z'),(body,usb,'x')]+[(body if i%2==0 else cover,m,'x') for i,m in enumerate(mags)]:
        match=ah.check_overlap(a,b,ax,.00499);print(match);assert match['ok']
    print(ah.audit_transforms());print(ah.world_bounds(body));assert ah.audit_transforms()['ok']
json.dump(dict(Y0=Y0,K=K,C=C,S=S),open(work/'basis.json','w'))
sc.world=bpy.data.worlds.new('Library');sc.world.color=(.17,.17,.17)
sc.view_settings.view_transform='Standard'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        r=area.spaces.active;r.clip_start=.0001;r.region_3d.view_location=(0,.026,.052);r.region_3d.view_distance=.24;r.shading.color_type='MATERIAL';r.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(work/'01_blockout.blend'))
