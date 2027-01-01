# MIT · Product assembly in meters. Connections in frame.py, purchased proxies excluded from print release.
import bpy,bmesh,sys,os,json,math
from pathlib import Path
from math import cos,sin,radians,pi
from mathutils import Vector,Matrix
W=Path('work').resolve();P=Path('output').resolve();bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS'
if os.getenv('OVM_BLENDER'):
    sys.path.insert(0,os.environ['OVM_BLENDER']);import assembly_helpers as ah
else:ah=None
params=json.loads((W/'params.json').read_text());parts=json.loads((W/'parts.json').read_text())
A=radians(13);H=params['H'];port='--portrait' in sys.argv
def pose(x,y,d,stand=False):
    if port:
        if stand:x=x-33
        else:x,y=y,33-x
    return (.001*x,.001*(d*cos(A)+y*sin(A)),.001*(H+y*cos(A)-d*sin(A)))
def col(name):
    c=bpy.data.collections.new(name);sc.collection.children.link(c);return c
body=col('01  •  Fabricated  /  4 parts');other=col('02  •  Purchased  /  visual proxies')
def color(h):return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)
def mat(n,h,r=.46,m=0,img=None,strength=0,bump=0):
    ma=bpy.data.materials.new(n);ma.diffuse_color=color(h);nt=ma.node_tree;p=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=color(h);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=m
    if img:
        tex=nt.nodes.new('ShaderNodeTexImage');tex.location=(-600,180);tex.image=bpy.data.images.load(str(W/img),check_existing=True);tex.image.pack()
        nt.links.new(tex.outputs[0],p.inputs['Emission Color' if strength else 'Base Color'])
        if strength:p.inputs['Emission Strength'].default_value=strength;p.inputs['Specular IOR Level'].default_value=.18
        if bump:
            b=nt.nodes.new('ShaderNodeBump');b.location=(-230,-180);b.inputs['Strength'].default_value=.28;b.inputs['Distance'].default_value=bump;nt.links.new(tex.outputs[0],b.inputs['Height']);nt.links.new(b.outputs[0],p.inputs['Normal'])
    return ma
oak=mat('Ash • oiled honey','c89862',.39,img='ash.jpg',bump=.00011);cream=mat('Mount • cotton','fff2d8',.72);linen=mat('Mount • flax','e1c79f',.64);gold=mat('Edge • champagne','c69755',.34,1);brown=mat('Rebate • walnut','653b22',.45);sage=mat('Shell • eucalyptus','475953',.46);leg=mat('Lock • juniper','253b36',.4);bright=mat('Fittings • warm brass','d8ab68',.29,1);dark=mat('Port • charcoal','171d1c',.39);screen=mat('IPS • Lakeside walk','101316',.21,img='walk.png',strength=1.05);sensor=mat('Ambient • smoked lens','253439',.14);side=mat('PCB • forest','17453b',.63)
def mesh(n,v,f,mats,collection=other):
    m=bpy.data.meshes.new(n);m.from_pydata([pose(*p,stand=n.startswith('04')) for p in v],[],[list(reversed(a)) for a in f]);m.update();o=bpy.data.objects.new(n,m);collection.objects.link(o)
    for ma in mats:m.materials.append(ma)
    bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free();m.update();return o
for i,(n,g) in enumerate(parts.items()):
    v=g['v'];o=mesh(n,v,g['f'],[[oak,brown],[cream,linen,gold,brown],[sage],[leg]][i],body);m=o.data
    if i==0:uv=m.uv_layers.new(name='Quarter cut')
    for f in m.polygons:
        x,y,d=[sum(v[k][j] for k in f.vertices)/3 for j in range(3)]
        if i==0:
            if 2.11<d<2.7 and abs(x)<86 and abs(y)<52:f.material_index=1
            hor=abs(x)-abs(y)<33
            for l in f.loop_indices:
                a,b,c=v[m.loops[l].vertex_index];aa,bb=(a,b) if hor else (b,a);uv.data[l].uv=((aa+103)/213,(abs(bb)+(c if abs(bb)>(62 if hor else 95) else -c))/120+(.32 if bb<0 else 0)-(.48 if not hor else 0))
        if i==1:
            if 2.71<d<3.55:f.material_index=1
            if 3.55<=d<3.66:f.material_index=2
            if 3.66<=d<4.65:f.material_index=1
            if 4.65<=d<5:f.material_index=3
    if ah:ah.finalize_object(o)
# Screen proxy. A single sealed panel, no transparent duplicate faces.
def box(n,x,y,z,a,b,c,ma):
    v=[(x+i*a/2,y+j*b/2,z+k*c/2) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]];o=mesh(n,v,[(0,1,2,3),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],[ma]);return o,v
lcd,v=box('Display  •  7 IPS',0,0,7.75,165,100,5,dark);lcd.data.materials.append(screen);uv=lcd.data.uv_layers.new(name='Canvas')
for f in lcd.data.polygons:
    if all(k<4 for k in f.vertices):f.material_index=1
    for l in f.loop_indices:
        a,b,c=v[lcd.data.loops[l].vertex_index];uv.data[l].uv=(a/154+.5,b/86+.5)
for y in [-46,46]:box('Perimeter tape',0,y,5.125,161,4,.25,dark)
for x in [-79.75,79.75]:box('Side tape',x,0,5.125,3.5,87,.25,dark)
def turn(n,x,y,steps,ma,N=40,slot=False):
    v=[(x+r*cos(2*pi*i/N),y+r*sin(2*pi*i/N),d) for r,d in steps for i in range(N)];f=[list(range(N))];j=0
    for j in range(len(steps)-1):
        for i in range(N):
            a=j*N+i;b=j*N+(i+1)%N;f.append([a,b,b+N,a+N])
    f.append(list(range(len(v)-N,len(v))));o=mesh(n,v,f,[ma,dark] if slot else [ma]);
    if slot:o.data.polygons[-1].material_index=1
    return o
for x,y in params['fix']+params['boards'][0]:turn('Flush • M2.5',x,y,[(1.12,19.5),(1.12,20.63),(2.39,21.9),(2.32,22),(1.05,22),(.9,21.72)],bright,12,True)
for x in (20,33,46):turn('Stop • M3',x,0,[(1.47,19.5),(1.47,26.5),(2.96,26.5),(2.96,27.55),(2.7,27.89),(1.37,27.89),(1.23,27.51)],bright,24,True)
turn('Photodiode • window',77,50,[(3.2,18.5),(3.2,19.5),(2.2,19.5),(2.2,21.7),(2,21.88)],sensor)
box('Power • socket body',-54,-48,16.8,14,7,5.4,dark);box('Power • steel lip',-54,-48,20.6,8.9,3.2,2.2,bright);box('Power • recess',-54,-48,21.76,8.25,2.62,.12,dark);box('Power • tongue',-54,-48,21.85,5.9,.55,.06,linen)
# Active mounting pattern represented by external hardware only.
bpy.context.view_layer.update()
if ah:print(ah.audit_transforms())
for o in list(body.objects)+list(other.objects):
    ctr=sum((Vector(q) for q in o.bound_box),Vector())/8;o.data.transform(Matrix.Translation(-ctr));o.location=ctr
def save(n):bpy.ops.wm.save_as_mainfile(filepath=str(W/n))
sc.world=bpy.data.worlds.new('Daylight');sc.world.color=(.65,.65,.65);save('02_portrait.blend' if port else '02_product.blend')
