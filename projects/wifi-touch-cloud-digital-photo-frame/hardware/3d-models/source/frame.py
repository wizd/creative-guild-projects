# MIT · Creative Guild Contributors 2026 · Blender 5.3, run in project root
# Contact plan (mm), x right, y up, z = rearward depth in this construction scene.
# 01 lip -> 02 shoulder 2.7 / 02 -> adhesive 5.0 / LCD 5.25..10.25
# 01 rim -> 03 cover 19.5 (six pilots, depth 9) / 03 -> 04 rotor 22
# 04 blade fused into disk at y -17.7..-25.5 / front heel d18.5 and rear toe coplanar.
import bpy,bmesh,os,sys,json,math
from math import sin,cos,pi,radians,acos,tan
from mathutils import Vector
from pathlib import Path
root=Path.cwd(); W=root/'work';W.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
if os.getenv('OVM_BLENDER'):
    sys.path.insert(0,os.environ['OVM_BLENDER']);import assembly_helpers as ah
    print('rule matches:',ah.query_design_rules('snap fit wall thickness')['count'])
else: ah=None
sc=bpy.context.scene;sc.unit_settings.scale_length=.001
A=radians(13); H=66*cos(A)+18.5*sin(A)
fix=[(x,y) for x in (-92,92) for y in (-54,54)]+[(0,y) for y in (-60,60)]
boards=[[(x-29,y) for x in (-w,w) for y in (-h,h)] for w,h in [(29,11.5),(41,26)]]
def arc(x,y,r,a,b,n=12):return [(x+r*cos(a+(b-a)*i/n),y+r*sin(a+(b-a)*i/n)) for i in range(n+1)]
def circle(x,y,r,n=48):return arc(x,y,r,0,2*pi,n)[:-1]
def rect(w,h,r,x=0,y=0,n=12):
    return sum([arc(x+sx*(w/2-r),y+sy*(h/2-r),r,i*pi/2,(i+1)*pi/2,n) for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1)))],[])
def cap(x,y,w,h):
    r=w/2;return arc(x,y+h/2-r,r,0,pi)+arc(x,y-h/2+r,r,pi,2*pi)
def normalize(o,tri=False):
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=0.012)
    if tri:bmesh.ops.triangulate(bm,faces=list(bm.faces),ngon_method='BEAUTY')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update();return o
def obj(name,v,f):
    m=bpy.data.meshes.new(name);m.from_pydata(v,[],f);m.update();o=bpy.data.objects.new(name,m);sc.collection.objects.link(o);return normalize(o)
def loft(name,loops,ring=False):
    n=len(loops[0]);m=len(loops);v=sum(loops,[]);f=[]
    for j in range(m if ring else m-1):
        a=j*n;b=((j+1)%m)*n
        for i in range(n):
            k=(i+1)%n;f.append((a+i,a+k,b+k,b+i))
    if not ring:f.extend([list(range(n))[::-1],list(range((m-1)*n,m*n))])
    return obj(name,v,f)
def extrusion(name,path,d,e):return loft(name,[[(x,y,z) for x,y in path] for z in (d,e)])
def profile(name,steps):return loft(name,[[(x,y,d) for x,y in rect(w,h,r)] for w,h,r,d in steps],True)
def merge(o,cut,how='DIFFERENCE'):
    if not isinstance(cut,list):cut=[cut]
    c=bpy.data.collections.new('Jigs');sc.collection.children.link(c)
    for t in cut:c.objects.link(t)
    mod=o.modifiers.new('Machining','BOOLEAN');mod.operation=how;mod.solver='EXACT';mod.operand_type='COLLECTION';mod.collection=c
    with bpy.context.temp_override(active_object=o,object=o):assert bpy.ops.object.modifier_apply(modifier=mod.name)=={'FINISHED'}
    for t in cut:bpy.data.objects.remove(t,do_unlink=True)
    bpy.data.collections.remove(c);return normalize(o)
def drill(x,y,r,b=18,e=24):return extrusion('bit',circle(x,y,r,32),b,e)
def sink(x,y,r,top):return loft('sink',[[(u,v,d) for u,v in circle(x,y,s,32)] for s,d in [(r,18),(r,22-top+r-.1),(top,21.9),(top,23)]])
frame=profile('01_Oak',[(198,132,7,18.5),(198,132,7,1.8),(197.84,131.84,6.92,1.23),(197.34,131.34,6.67,.69),(196.64,130.64,6.32,.29),(195.8,129.8,5.9,.07),(194.4,128.4,5.2,0),(181,113,4.3,0),(180.2,112.2,4.1,.12),(171,103,3,2.10),(170,102,2.8,2.45),(170,102,2.8,2.7),(177,109,5,2.7),(177,109,5,19.5),(196,130,6,19.5)])
bottom=loft('USB C underside',[[(x,y,d) for x,d in rect(12,6,2.7,-54,14)] for y in (-68,-53)])
merge(frame,[drill(x,y,1.02,10.5,21) for x,y in fix]+[bottom])
mat=profile('02_Passepartout',[(176,108,4.5,2.7),(164,96,3.0,2.7),(161,93,2.5,3.55),(158,90,2,3.55),(157.5,89.5,1.8,3.65),(154,86,1.0,4.65),(154,86,1.0,5),(176,108,4.5,5)])
cover=loft('03_Back',[[(x,y,d) for x,y in rect(w,h,r)] for w,h,r,d in [(194,128,6,19.5),(194,128,6,21.25),(193.8,127.8,5.9,21.62),(193.24,127.24,5.62,21.9),(192.5,126.5,5.25,22)]])
cs=[sink(x,y,1.42,2.65) for x,y in fix+sum(boards,[])]
cs += [drill(x,0,1.72) for x in (20,33,46)]
vents=[(x,y) for x in range(-75,76,5) for y in (-37,37) if abs(x)>5]
cs += [extrusion('flute',cap(x,y,2.4,8.4),18,24) for x,y in vents]
def lock(x,y,a):
    th=math.asin(2.1/4.25);p=arc(0,0,4.25,th,2*pi-th,38)+arc(6.35 if a==pi else 7.5,0,2.1,-pi/2,pi/2,18)
    return extrusion('key',[(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a)) for u,v in p],18,24)
cs.extend([lock(0,43,pi/2),lock(-78,0,pi),drill(77,50,2.4),extrusion('socket',rect(12,6,2.7,-54,-48),18,24)])
merge(cover,cs)
# Four exact concentric bayonet tracks; the entry bulb meets each track tangentially in position.
def bay(a):
    r=13;t=1.95;b=3.65;end=a+radians(35)
    def join(s):return end-acos((s*s+r*r-b*b)/(2*s*r))
    u,v=join(r+t),join(r-t);X=r*cos(end);Y=r*sin(end)
    def bearing(s,z):return math.atan2(s*sin(z)-Y,s*cos(z)-X)
    c=bearing(r+t,u);d=bearing(r-t,v)
    while d<c:d+=pi*2
    p=arc(0,0,r+t,a,u,10)[:-1]+arc(X,Y,b,c,d,32)[:-1]+arc(0,0,r-t,v,a,10)[:-1]+arc(r*cos(a),r*sin(a),t,a+pi,a+2*pi,18)[:-1]
    return extrusion('J',[(33+x,y) for x,y in p],21,28)
rotor=loft('04_TwistStand',[[(x,y,d) for x,y in circle(33,0,r,128)] for r,d in [(26.5,22),(27,22.5),(27,25.8),(26.3,26.5)]])
merge(rotor,[bay(i*pi/2) for i in range(4)]+[drill(33,0,1.8,21,29)])
def toe(d):return -66+(d-18.5)*tan(A)
# Blade silhouette in y,d, including broad flat sole and rounded return lips.
p=[(-17.8,25),(-17.8,28),(-18.3,30),(-19.6,32),(-21,33.5),(-45,66),(-46.3,69),(-46.6,72),(-46.6,77),(-47.1,78.6),(-48.3,79.5),(-49.7,80),(-51.1,79.75),(toe(78),78),(toe(61),61),(-55.4,60),(-54.1,59),(-51.1,58),(-48.7,56.5),(-30,31.5),(-28.9,29),(-28.9,27),(-28.5,26.2),(-27.8,25.5),(-26,25)]
blade=loft('blade',[[(x,y,d) for y,d in p] for x in [19,47]])
bev=blade.modifiers.new('edge','BEVEL');bev.width=.75;bev.segments=3;bev.limit_method='ANGLE';bev.angle_limit=.65
with bpy.context.temp_override(active_object=blade,object=blade):bpy.ops.object.modifier_apply(modifier=bev.name)
merge(rotor,blade,'UNION')
parts=[frame,mat,cover,rotor]; raw={}
for o in parts:
    normalize(o,True);bm=bmesh.new();bm.from_mesh(o.data);print(o.name,len(bm.faces),'bad edges',sum(not e.is_manifold for e in bm.edges),'min mm2',min(f.calc_area() for f in bm.faces),'volume',bm.calc_volume(signed=True));bm.free()
    raw[o.name]={'v':[list(v.co) for v in o.data.vertices],'f':[list(p.vertices) for p in o.data.polygons]}
if ah:
    for o in parts:ah.finalize_object(o)
    for a,b in [(frame,mat),(frame,cover),(cover,rotor)]:print(ah.check_overlap(a,b,'x',5),ah.world_bounds(a)['z'],ah.world_bounds(b)['z'])
    print(ah.audit_transforms())
(W/'parts.json').write_text(json.dumps(raw));(W/'params.json').write_text(json.dumps(dict(boards=boards,fix=fix,H=H,vents=vents)))
bpy.ops.wm.save_as_mainfile(filepath=str(W/'01_machining.blend'))
