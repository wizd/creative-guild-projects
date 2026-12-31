# MIT · 2026 Creative Guild Contributors. Run from project root. Coordinates in mm, finally converted to m.
# Connection plan (see connections.md): foot/base 2.5, pilot posts/base 5.5, sleeve/base 9,
# sleeve/crown 52, tray ledge 56, PMMA seat 70, retaining lip 73. Axial lands meet, never interpenetrate.
# 608 z21.5..28.5 +1 spacer -> 172T z29.5..34.5 -> carrier deck 44.75 -> rack 45 -> magnet 55.25.
import bpy,bmesh,sys,os,json,math,numpy as np
from pathlib import Path
from math import *
from mathutils import Vector,Matrix
src=Path(__file__).resolve().parent;sys.path.insert(0,str(src));import sand
if os.getenv('OVM_BLENDER'):
    sys.path.insert(0,os.environ['OVM_BLENDER']);import assembly_helpers as ah
    print(str(ah.query_design_rules('clearance',1))[:280])
else: ah=None
out=src.parent;work=out.parent/'work';work.mkdir(exist_ok=True); (out/'renders').mkdir(exist_ok=True);(out/'stl').mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.length_unit='MILLIMETERS';sc.render.fps=24;sc.frame_start=1;sc.frame_end=145
bpy.context.preferences.filepaths.save_version=0
C={}
for k in ['01 Hull','02 Optics','03 Base and control','04 Theta','05 Rho','06 Drawing','07 Studio']:
    c=bpy.data.collections.new(k);sc.collection.children.link(c);C[int(k[:2])]=c
layer=1

def mat(name,col,rough=.38,metal=0,emit=0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(*col,1);p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
    if emit:p.inputs['Emission Color'].default_value=(*col,1);p.inputs['Emission Strength'].default_value=emit
    return m
iv=mat('01 · Eggshell porcelain',(.82,.787,.69),.33); wood=mat('02 · Carbonized bamboo',(.42,.193,.071),.4); bronze=mat('03 · Satin champagne',(.77,.46,.19),.26,1);dark=mat('04 · Ink polymer',(.023,.034,.035),.42);teal=mat('05 · Sea pine',(.035,.154,.16));copper=mat('06 · Burnt orange',(.73,.218,.058));silver=mat('07 · Nickel',(.56,.61,.63),.28,1);mirror=mat('08 · Bearing steel',(.7,.77,.82),.103,1);led=mat('09 · Honey COB',(1,.46,.098),.32,0,5);pcb=mat('10 · Solder mask',(.018,.099,.088));quartz=mat('11 · Dune quartz',(.73,.49,.265),.88);glass=mat('12 · Optical PMMA',(.83,.96,.98),.05);ground=mat('13 · Basalt',(.032,.05,.059),.8);ink=mat('14 · Umber inlay',(.098,.043,.021),.37);foil=mat('15 · Ribbon brass',(.73,.426,.14),.32,1)

def tex(m,scale,cols,depth,strength,detail=3):
    tree=m.node_tree;N=tree.nodes;L=tree.links.new;p=next(n for n in N if n.type=='BSDF_PRINCIPLED');co=N.new('ShaderNodeTexCoord');co.location=(-1000,130);v=N.new('ShaderNodeVectorMath');v.operation='MULTIPLY';v.inputs[1].default_value=scale;v.location=(-805,150);L(co.outputs['Object'],v.inputs[0]);n=N.new('ShaderNodeTexNoise');n.location=(-603,135);n.inputs['Scale'].default_value=1;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=.66;L(v.outputs[0],n.inputs[0]);r=N.new('ShaderNodeValToRGB');r.location=(-331,250);r.color_ramp.elements[0].position=.25;r.color_ramp.elements[0].color=(*cols[0],1);r.color_ramp.elements[1].position=.75;r.color_ramp.elements[1].color=(*cols[1],1);L(n.outputs[0],r.inputs[0]);L(r.outputs[0],p.inputs['Base Color']);b=N.new('ShaderNodeBump');b.location=(-278,-106);b.inputs['Strength'].default_value=strength;b.inputs['Distance'].default_value=depth;L(n.outputs[0],b.inputs['Height']);L(b.outputs[0],p.inputs['Normal']);return n,r
tex(wood,(33,32,890),[(.23,.083,.023),(.68,.355,.129)],.00013,.26,4)
tex(quartz,(5100,)*3,[(.34,.201,.087),(.95,.744,.465)],.00022,.68,2)
tex(ground,(670,)*3,[(.021,.035,.037),(.061,.087,.091)],.00023,.32)
t=glass.node_tree;p=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['IOR'].default_value=1.49;p.inputs['Metallic'].default_value=1.;mix=t.nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=.022;trans=t.nodes.new('ShaderNodeBsdfTransparent');t.links.new(trans.outputs[0],mix.inputs[1]);t.links.new(p.outputs[0],mix.inputs[2]);t.links.new(mix.outputs[0],next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL').inputs[0]);mix.location=(400,0);trans.location=(100,280)

def obj(name,v,f,m,fix=True):
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new(name,me);C[layer].objects.link(o);me.materials.append(m)
    if fix:
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    return o

def lat(name,prof,m,x=0,y=0,n=256,smooth=True):
    v=[];rows=[];f=[]
    solid=prof[0][0]==0 and prof[-1][0]==0
    if solid:prof=prof[1:-1]
    for r,z in prof:
        row=[]
        for i in range(n if r else 1):
            a=tau*i/n;row.append(len(v));v.append((x+r*cos(a),y+r*sin(a),z))
        rows.append(row)
    if solid:f.extend([tuple(reversed(rows[0])),tuple(rows[-1])])
    for a,b in zip(rows,rows[1:]+([] if solid else rows[:1])):
        if len(a)+len(b)==2:continue
        for i in range(n):
            j=(i+1)%n;f.append(tuple(dict.fromkeys([a[i%len(a)],a[j%len(a)],b[j%len(b)],b[i%len(b)]])))
    o=obj(name,v,f,m)
    if smooth:
        for q in o.data.polygons:q.use_smooth=abs(q.normal.z)<.99999
    return o

def cyl(name,x,y,r,l,h,m=dark,n=64,ri=0):return lat(name,[(ri,l),(r,l),(r,h),(ri,h)],m,x,y,n)
def box(name,x,y,z,w,d,h,m=dark):
    if ah:o=ah.make_box(name,(x,y,z),(w/2,d/2,h/2),collection=C[layer]);o.data.materials.append(m);return o
    return prism(name,[(x-w/2,y-d/2),(x+w/2,y-d/2),(x+w/2,y+d/2),(x-w/2,y+d/2)],z-h/2,z+h/2,m)

def prism(name,xy,l,h,m):
    n=len(xy);return obj(name,[(x,y,z) for z in (l,h) for x,y in xy],[tuple(range(n))[::-1],tuple(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)],m)

def op(o,c,how='DIFFERENCE'):
    mod=o.modifiers.new('Tool','BOOLEAN');mod.operation=how;mod.object=c;mod.solver='EXACT';bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(c,do_unlink=True);return o

def drill(o,x,y,r,l,h,n=48):return op(o,cyl('Drill',x,y,r,l,h,dark,n))
def weld(o,c):return op(o,c,'UNION')
def bevel(o,w=.35):
    b=o.modifiers.new('Soft tool edge','BEVEL');b.width=w;b.segments=3;b.limit_method='ANGLE';b.harden_normals=True;return o

def arc(cx,cy,r,a,b,n=8):return [(cx+r*cos(t),cy+r*sin(t)) for t in np.linspace(a,b,n+1)]
# Foreground: floating shadow line, shallow curved porcelain foot, bamboo wrap, flared collar
foot=cyl('P01 Isolation shoe',0,0,103,0,2.5,dark,224,96)
base=lat('P02 Saucer',[(0,2.5),(107,2.5)]+arc(107,14.5,12,-pi/2,-.52)+[(117.64,9),(114,9),(114,5.5),(0,5.5)],iv,n=384)
# trim floor to a monotone profile before adding the rear port shelf
sleeve=lat('P03 Bamboo barrel',[(114,9),(117.64,9),(118.15,9.65),(118.15,10.8),(119,10.8),(119.7,11.6),(120,12.6),(120,49.6),(119.7,50.2),(118.4,50.6),(118.4,52),(114,52)],wood,n=512)
op(sleeve,box('Port clearance',0,117,14.35,12.4,12,5.6));op(sleeve,box('Wire path',0,114,34,4,4,41))
cyl('Lower brass fillet',0,0,118.88,9.83,10.78,bronze,384,118.15);cyl('Upper brass fillet',0,0,119.32,50.63,51.76,bronze,384,118.4)
rim=lat('P04 Light well',[(109.7,52),(119,52),(119.7,52.5),(120,53.2),(120,68.5),(119.85,70.3),(119.52,71.7),(119,73),(109.3,73),(109.3,70),(101.9,70),(101.9,68),(107.7,68),(107.7,61),(105.5,61),(105.5,56),(109.7,56)],iv,n=512)
# Continuous tray seat, stepped optical recess. Radial tunnels connect ledge to cable duct.
# inner seat must extend under tray
op(rim,box('return',0,111,57.5,4.2,8,13));op(rim,box('feed',0,106.8,62.8,4.2,5,3.4))
seat=cyl('P17 Tray support',0,0,109.45,52,56,iv,384,103.5)
tray=lat('P05 Sand pan 205',[(0,56),(105.15,56),(105.15,61),(102.5,61),(102.5,58),(0,58)],iv,n=512)
cap=lat('P06 Lift bezel',[(101.9,73),(119,73)]+arc(115,71.3333333,4.3333333,.39479112,pi/2,10)[1:]+[(114,76),(103.5,76),(102.7,75.8),(102.15,75.32),(101.9,74.68)],iv,n=512)
layer=2
cover=cyl('OPT Dust shield 218 x 3',0,0,109,70,73,glass,384);cover.visible_shadow=False
cyl('OPT Copper reveal',0,0,101.9,73.01,74.5,bronze,384,101.58)
cyl('OPT Side firing COB',0,0,107.7,61.45,67.5,led,384,106.2)
cyl('OPT Warm diffuser',0,0,106.2,61.35,67.6,led,384,104.9)
# low profile brass and ink wordmark laid on cylindrical wall, each glyph tangent
for j,ch in enumerate('ZENSAND'):
    a=.39+(j-3)*.0505;cu=bpy.data.curves.new('Glyph','FONT');cu.body=ch;cu.align_x='CENTER';cu.align_y='CENTER';cu.size=5.85;cu.extrude=.067;cu.bevel_depth=.015;cu.bevel_resolution=2;o=bpy.data.objects.new('Mark '+ch,cu);C[layer].objects.link(o);cu.materials.append(ink);o.location=(120.035*sin(a),-120.035*cos(a),26);o.rotation_euler=(pi/2,0,a);bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.convert(target='MESH');o.select_set(False);o.data.transform(o.matrix_world);o.matrix_world=Matrix.Identity(4)
# Small hand-drawn concentric horizon motif inlaid above the wordmark.
for j in range(3):
    r=2.4+1.65*j;xy=arc(0,0,r,0,pi,36)+arc(0,0,r-.78,pi,0,36);o=prism('Sunrise '+str(j),xy,119.94,120.19,bronze)
    for v in o.data.vertices:
        x,y,d=v.co;a=.39+x/120;v.co=d*sin(a),-d*cos(a),33+y
for k in range(2):
    o=box('Ripple '+str(k),0,0,120.05,11-3*k,.66,.2,bronze)
    for v in o.data.vertices:
        x,y,d=v.co;a=.39+x/120;v.co=d*sin(a),-d*cos(a),31.9+y-k*1.3
layer=3
# Replaceable control card, pillars and rear connector
for x in (-39,39):
    for y in (46,94):weld(base,cyl('standoff',x,y,3.25,5,10.5,iv));drill(base,x,y,1.06,3.2,11,32)
card=box('PCB 85 x 55',0,70,11.3,85,55,1.6,pcb)
for x in (-39,39):
    for y in (46,94):drill(card,x,y,1.45,10,13,32);cyl('M2.5 head',x,y,2.38,12.1,13.35,bronze,24)
for x in (-24,24):
    bevel(box('Driver',x,65,13.9,9,17,3.6),.5)
    for j in range(8):
        for i in (-1,1):box('Contact',x+5*i,58+j*2,12.5,1,.58,.8,silver)
bevel(box('MCU',0,65,13.7,16,21,3.2,silver));box('Input header',0,88,14.2,33,5,4.2,dark)
stand=box('P07 IO block',0,106,8.85,18,15,6.7,teal);usb=box('USB-C shield',0,110.9,14.35,10.6,17.8,4.3,silver);op(usb,box('socket',0,117,14.35,9.1,10,3.1));bevel(usb,.28);bevel(box('USB-C tongue',0,115.4,14.35,6.8,6.8,.75),.25)
ped=lat('P08 Bearing tower',[(6.55,5.5),(14.5,5.5),(14.5,28.5),(11.1,28.5),(11.1,21.5),(9.12,21.5),(9.12,20),(6.55,20)],teal,n=128);op(ped,box('cable',0,-10,7.3,6,12,4.6))
cyl('Slip capsule 8 circuits',0,0,6.25,5.5,19.5,dark);bearing=cyl('608ZZ',0,0,11,21.5,28.5,silver,96,4);cyl('Inner shim',0,0,6.05,28.5,29.5,bronze,64,4.1);tube=cyl('Axle 8 x 5',0,0,4,20.5,34.5,silver,72,2.5)
tower=box('P09 Theta sensor mount',-70,0,15.75,10,8,20.5,teal);box('Theta Hall',-70,0,27,5,4,2,pcb)
# Motor cases, fixing tabs and double-flat spindles
def motor(x,y,sx,sy,z,label):
    cyl(label+' body',x,y,14,z,z+19,silver,96);cyl(label+' crimp',x,y,14.18,z+17.2,z+18.3,silver,96,14)
    for s in [-1,1]:
        ax=x+17.5*s if x==0 else x;ay=y+17.5*s if x!=0 else y
        ear=box(label+' lug',ax if x else ax-s*1.75,ay if not x else ay-s*1.75,z+19.5,6.8 if x else 10.5,10.5 if x else 6.8,1,silver);drill(ear,ax,ay,1.9,z+18,z+21,32)
    cyl(label+' boss',sx,sy,4.5,z+19,z+21,silver);shaft=cyl(label+' spindle',sx,sy,2.5,z+21,z+29,silver);op(shaft,box('flat',sx,sy+3.5,z+26,8,4,10));op(shaft,box('flat',sx,sy-3.5,z+26,8,4,10));return shaft

def spur(name,N,phase,z,x=0,y=0,bore=False):
    R=N/2;rb=R*cos(radians(20));rf=R-1.25;rt=R+1.;inv=lambda b: tan(b)-b;pts=[]
    for k in range(N):
        a=phase+k*tau/N
        def half(r):return pi/(2*N)+(inv(radians(20))-inv(acos(min(1,rb/r))))-.046/R
        for sign in [-1,1]:
            rr=[rf]+list(np.linspace(max(rb,rf+.08),rt,6))
            for r in rr[::(-sign)]:
                b=a+sign*half(r);pts.append((x+r*cos(b),y+r*sin(b)))
    o=prism(name,pts,z,z+5,copper if bore else teal)
    if bore:
        c=cyl('shaft tool',x,y,2.62,z-1,z+6);op(c,box('flat',x,y+3.61,z+2,8,4,10));op(c,box('flat',x,y-3.61,z+2,8,4,10));op(o,c)
    return o
thshaft=motor(88.25,0,96.25,0,5.5,'Theta');br=box('P10 Theta bridge',88.25,0,27,29,43,3,teal);drill(br,96.25,0,4.9,25,29)
for s in (-1,1):
    x=88.25;y=s*17.5;weld(base,cyl('seat',x,y,3.25,5,24.5,iv,48));drill(base,x,y,1.27,14,25);drill(br,x,y,1.7,25,29);drill(br,x,y,3.06,26.25,29);cyl('Theta low head',x,y,2.75,26.25,28.25,bronze,24)
thpin=spur('P11 Theta pinion 20',20,pi/20,29.5,96.25,0,True)
layer=4
rot=spur('P12 Theta wheel 172',172,0,29.5);drill(rot,0,0,4.075,28,36,96);op(rot,box('motor aperture',0,32.5,32,45,35,9));drill(rot,-70,0,2.1,29,31.7);cyl('Theta index magnet',-70,0,2,29.7,31.7,silver)
for i in range(8):
    a=tau*(i+.5)/8;x=61*cos(a);y=61*sin(a)
    if y>48:continue
    drill(rot,x,y,12,29,35,72)
rshaft=motor(0,30.2,0,22.2,21.5,'Rho');rb=box('P13 Rho saddle',0,29,43,61,26,3,teal);drill(rb,0,22.2,4.9,41,45)
for s in (-1,1):
    x=17.5*s;drill(rb,x,30.2,1.7,41,45);cyl('Rho screw',x,30.2,2.75,44.5,46.4,bronze,32);cyl('Rho nut',x,30.2,3.06,38,40.5,bronze,6)
    weld(rb,box('leg',s*26.7,29,38.6,7,23,8.2,teal))
rpin=spur('P14 Rho pinion 24',24,0,45.5,0,22.2,True)
rail=box('P15 Captive way',0,-3.4,39.625,152,23.4,10.25,teal);weld(rail,box('fence',0,-13.72,46.2,152,2.76,5.2,teal));weld(rail,box('lip',0,-11.95,49.72,152,6.3,2.56,teal));op(rail,box('hall pocket',-7,-10.35,43.8,5,3.4,3.2));box('Rho Hall',-7,-10.35,43.3,4,3,2.2,pcb)
# access for rotor leads, routing to the motor via the saddle side
op(rail,box('Axle chase',0,4,36.35,6,16,4.7))
layer=5
# rack tooth spaces aligned to pinion. pitch-line tooth top at y=11
poly=[(-96,-8),(9,-8),(9,8.75)];q=pi/4-.05;u=tan(radians(20))
for k in range(2,-31,-1):
    cx=(k+.5)*pi;poly.extend([(cx+q+1.25*u,8.75),(cx+q-u,11),(cx-q+u,11),(cx-q-1.25*u,8.75)])
poly.append((-96,8.75));rack=prism('P16 Radial shuttle',poly,45,51,copper);weld(rack,box('tongue',-43.5,-9.75,46.5,105,4.5,3,copper));weld(rack,cyl('boss',0,0,7.8,50,55.25,copper,96));drill(rack,0,0,6.15,50.25,56,96);drill(rack,-7,-10.28,1.37,44,46.7,32);cyl('Rho index magnet',-7,-10.28,1.25,45.2,46.7,silver);mag=cyl('N52 12 x 5',0,0,6,50.25,55.25,silver,96)
# Normalize mm construction coordinates into SI meshes before any animation.
for o in list(sc.objects):
    if o.type!='MESH':continue
    if len(o.data.materials)>1:
        mat0=o.data.materials[0];o.data.materials.clear();o.data.materials.append(mat0)
        for face in o.data.polygons:face.material_index=0
    if o.type=='MESH':
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.012);bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.002)
        if o in (rack,base,br,rb,rail,rot,thpin,rpin):
            bm.normal_update();bmesh.ops.dissolve_limit(bm,angle_limit=.0008,verts=bm.verts[:],edges=bm.edges[:]);bmesh.ops.triangulate(bm,faces=bm.faces[:],ngon_method='BEAUTY')
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
    o.data.transform(Matrix.Scale(.001,4));o.data.update()
    for md in o.modifiers:
        if md.type=='BEVEL':md.width*=.001
    if ah:ah.finalize_object(o)
    if o.name[0]=='P' and o.name[1:3].isdigit():o['print_id']=o.name[:3]
if ah:
    checks=[ah.check_overlap(a,b,axis,amount) for a,b,axis,amount in [(foot,base,'z',-1e-6),(base,sleeve,'z',-1e-6),(sleeve,rim,'z',-1e-6),(tray,seat,'z',-.000001),(seat,rim,'x',.005),(cap,cover,'z',-1e-6),(ped,base,'z',-.000001),(ped,bearing,'z',.0069),(tube,bearing,'z',.0069),(rot,tube,'z',.00499),(rot,rb,'z',-.000001),(rot,rail,'z',-.000001),(thpin,rot,'z',.00499),(thpin,thshaft,'z',.00499),(rpin,rshaft,'z',.00499),(rpin,rack,'z',.00499),(rack,mag,'z',.00499),(base,card,'z',-.000001),(stand,usb,'z',-.000001),(base,tower,'z',-.000001),(br,base,'x',.005)]]
    audit=ah.audit_transforms();print('AUDIT',audit,[c for c in checks if not c['ok']]);json.dump(dict(contacts=checks,transforms=audit),open(work/'contacts.json','w'),indent=2)
    assert all(c['ok'] for c in checks) and audit['ok'];print('Gap',ah.world_bounds(tray)['z'][0]-ah.world_bounds(mag)['z'][1])
bpy.ops.wm.save_as_mainfile(filepath=str(work/'01_hardware.blend'))
if (src/'stage.py').exists():exec((src/'stage.py').read_text())
