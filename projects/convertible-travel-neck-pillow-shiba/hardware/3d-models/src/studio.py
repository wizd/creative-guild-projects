"""Blender 5.3. Static form studies. All geometry and surface shaders are procedural."""
import bpy,bmesh,sys,os,json,math,random
from math import *
from mathutils import Vector,Matrix
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from blocks import height,bib,R,D
out=Path(sys.argv[sys.argv.index('--')+1]).resolve();(out/'renders').mkdir(parents=True,exist_ok=True)
quick='draft' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=5 if quick else 17;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;sc.cycles.diffuse_bounces=2;sc.cycles.use_adaptive_sampling=True
sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.film_transparent=False;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('Diffuse skylight');sc.world.use_nodes=True;bg=sc.world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.80,.91,1,1);bg.inputs[1].default_value=.36
random.seed(41)
def linear(h):return tuple(((int(h[j:j+2],16)/255+.055)/1.055)**2.4 for j in (0,2,4))+(1,)
def fabric(n,h,kind='pile'):
    m=bpy.data.materials.new(n);m.diffuse_color=linear(h);m.use_nodes=True;t=m.node_tree;bs=t.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=m.diffuse_color;bs.inputs['Roughness'].default_value=.83 if kind=='pile' else .56
    if kind=='pile':
        bs.inputs['Sheen Weight'].default_value=.17;bs.inputs['Sheen Roughness'].default_value=.67
        tc=t.nodes.new('ShaderNodeTexCoord');noise=t.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=1750;noise.inputs['Detail'].default_value=2.4;noise.inputs['Roughness'].default_value=.6;t.links.new(tc.outputs['Object'],noise.inputs['Vector']);bump=t.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.44;bump.inputs['Distance'].default_value=.00038;t.links.new(noise.outputs['Fac'],bump.inputs['Height']);t.links.new(bump.outputs[0],bs.inputs['Normal']);r=t.nodes.new('ShaderNodeValToRGB');t.links.new(noise.outputs['Fac'],r.inputs[0]);r.color_ramp.elements[0].position=.23;r.color_ramp.elements[0].color=tuple(q*.59 for q in m.diffuse_color[:3])+(1,);r.color_ramp.elements[1].position=.77;r.color_ramp.elements[1].color=tuple(q*1.20 for q in m.diffuse_color[:3])+(1,);t.links.new(r.outputs['Color'],bs.inputs['Base Color'])
    if kind=='metal':bs.inputs['Metallic'].default_value=.67;bs.inputs['Roughness'].default_value=.29
    return m
G=fabric('G   •   burnt honey','DC771F');C=fabric('C   •   steamed milk','FFF1D6');T=fabric('T   •   lagoon','137A79');N=fabric('Cocoa embroidery','331C22','thread');W=fabric('Snow thread','FFFAEB','thread');J=fabric('Warm rose','F47E70');GS=fabric('Honey seam','B56530');CS=fabric('Milk seam','E1CBA8');F=fabric('Bronze edge','9F5324');MH=fabric('Anodised champagne','D9B978','metal');BG=fabric('Ceramic horizon','C7E3E2','paper');DK=fabric('Zip tape','42343A');TS=fabric('Sea glass thread','8CD9C6','thread')
scale=.001
A=bpy.data.collections.new('A  /  U • 310');B=bpy.data.collections.new('B  /  Shiba • 232');S=bpy.data.collections.new('Studio');
for col in [A,B,S]:sc.collection.children.link(col)
def mesh(n,v,f,m,sub=0,ids=None):
    me=bpy.data.meshes.new(n);me.from_pydata([tuple(q*scale for q in p) for p in v],[],f);me.update();ob=bpy.data.objects.new(n,me);col.objects.link(ob)
    for ma in (m if isinstance(m,list) else [m]):me.materials.append(ma)
    for p in me.polygons:
        p.use_smooth=True
        if ids is not None:p.material_index=ids[p.index]
    if sub:
        mod=ob.modifiers.new('Soft edge','SUBSURF');mod.levels=mod.render_levels=sub
    return ob
def grid(n,rows,m,sub=0,ids=None,loop=False):
    k=len(rows[0]);f=[]
    for i in range(len(rows)-1):
        for j in range(k if loop else k-1):
            a=i*k+j;b=i*k+(j+1)%k;f.append((a,b,b+k,a+k))
    return mesh(n,[p for row in rows for p in row],f,m,sub,ids)
def line(n,paths,r,m,closed=False):
    cv=bpy.data.curves.new(n,'CURVE');cv.dimensions='3D';cv.bevel_depth=r*scale;cv.bevel_resolution=2;cv.use_fill_caps=True;cv.resolution_u=1
    for path in paths:
        spl=cv.splines.new('POLY');spl.points.add(len(path)-1)
        for p,v in zip(spl.points,path):p.co=(*[q*scale for q in v],1)
        spl.use_cyclic_u=closed
    ob=bpy.data.objects.new(n,cv);col.objects.link(ob);ob.data.materials.append(m);return ob
def oval(n,c,d,m,rot=(0,0,0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,location=Vector(c)*scale);ob=bpy.context.object;ob.name=n;ob.scale=Vector(d)*scale;ob.rotation_euler=rot
    for o in list(ob.users_collection):o.objects.unlink(ob)
    col.objects.link(ob);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);ob.data.materials.append(m)
    for p in ob.data.polygons:p.use_smooth=True
    return ob
def box(n,c,d,m,r=2):
    bpy.ops.mesh.primitive_cube_add(size=1,location=Vector(c)*scale);o=bpy.context.object;o.dimensions=Vector(d)*scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.name=n
    for k in list(o.users_collection):k.objects.unlink(o)
    col.objects.link(o);o.data.materials.append(m);be=o.modifiers.new('Soft binding','BEVEL');be.width=r*scale;be.segments=5;return o
def seq(a,b,n):return [a+(b-a)*i/n for i in range(n+1)]
# A. Sweep a softly squared section through the U centreline. Rounded ends are half domes.
col=A
def powr(v,p):return copysign(abs(v)**p,v)
def frame(t):
    if t<0:return (-R,t,-1,0,0,1)
    if t>pi*R:return (R,pi*R-t,1,0,0,-1)
    a=t/R;return (-R*cos(a),R*sin(a),-cos(a),sin(a),sin(a),cos(a))
def U(t,v):
    q=max(-D,min(t,pi*R+D));x,y,nx,ny,tx,ty=frame(q);alpha=(t-q)/47.5;k=max(.00005,cos(alpha));rv=47.5*powr(cos(v),.77)*k;h=height(y)+13;z=.5*h*(1+powr(sin(v),.77)*k)
    return (x+rv*nx+47.5*sin(alpha)*tx,y+rv*ny+47.5*sin(alpha)*ty,z+.3)
ts=seq(-D-47.5*pi/2,-D,22)[:-1]+seq(-D,0,25)[:-1]+seq(0,pi*R,80)[:-1]+seq(pi*R,pi*R+D,25)[:-1]+seq(pi*R+D,pi*R+D+47.5*pi/2,22)
vs=seq(0,2*pi,80)[:-1];ob=grid('A1–A5  |  cheek bolsters + raised nape',[[U(t,v) for v in vs] for t in ts],[G,C],1,[int(j>=40 or j>=27 and j<40) for t in ts[:-1] for j in range(80)],True)
# Curved seam welts, centre zipper flap and running stitch
for a,m in [(0,GS),(27*pi/40,CS)]:line('U  /  bound join',[[U(t,a) for t in ts]],.62,m)
for a in [pi*1.78]:line('U  /  edge shaping',[[U(t,a) for t in ts]],.34,GS if a<pi else CS)
zc=pi*R/2;zt=seq(zc-95,zc+95,90)
line('Z  /  coil',[[U(t,0) for t in zt]],1.8,DK);line('Z  /  concealed lip',[[U(t,.031) for t in zt]],2.65,G)
for sign in [-1,1]:
    tt=zc+sign*9;x,y,z=U(tt,0);box('Zip carriage',(x,y+2,z),(9,4,6),MH,1.4);line('Reversible pull',[[[x,y+3,z],[x+sign*4,y+5,z-12],[x-sign*3,y+5,z-12],[x,y+3,z]]],1.25,MH)
# Two overlapping hidden snap tabs with an embroidered outline and a small abstract paw.
for sign in [-1,1]:
    def tab(t,d):return (sign*(79-91*t),-83+d,95-29*sin(1.65*t)+sign*1.9-1.8*(d/16)**2)
    ob=grid('S  /  concealed snap tab',[[tab(t,v) for v in seq(-16,16,8)] for t in seq(0,1,32)],T,1);md=ob.modifiers.new('Double ply','SOLIDIFY');md.thickness=.003;be=ob.modifiers.new('Rolled edge','BEVEL');be.width=.0014;be.segments=3
    line('Twin rows of topstitch',[[tuple(Vector(tab(t,v))+Vector((0,0,.34))) for t in seq(q,q+.024,3)] for v in [-13,13] for q in seq(.03,.95,22)],.34,TS)
for x,y,rx,ry in [(1,-85,5.5,3.9),(-5,-79,1.8,2.1),(1,-77,1.8,2.4),(7,-79,1.8,2.1)]:oval('Paw stitch',(x,y,68.9+.064*x),(rx,ry,1.3),C)
# B. Ellipsoidal six-gore cover. Register cream boundary across the adjacent cheeks.
col=B
cz=113.8
def ball(a,z,r=0):
    th=radians(a);k=sqrt(max(0,1-(z/116)**2));return ((116+r)*k*sin(th),-(101+r)*k*cos(th),cz+z*(1+r/116))
def face(x,z,r=0):return (x,-101*sqrt(max(.001,1-(z/116)**2-(x/116)**2))-r,cz+z)
def border(a):return bib(a) if abs(a)<=90 else -86
angles=seq(-180,180,288)[:-1];rows=[];idx=[]
for j in range(121):
    row=[]
    for a in angles:
        br=border(a);z=-115.999+(br+115.999)*j/44 if j<44 else br+(115.999-br)*(j-44)/76
        depression=-.70*exp(-(((a%60)-30)/1.6)**2)
        row.append(ball(a,z,depression))
        if j<120:idx.append(int(j<44 and -90<=a<90))
    rows.append(row)
ob=grid('B1–B7  |  pieced Shiba shell',rows,[G,C],1,idx,True)
for a in [-150,-90,-30,30,90,150]:
    for z1,z2,m in [(-115.99,border(a),CS if abs(a)<90 else GS),(border(a),115.99,GS)]:line('Meridian  /  '+str(a),[[ball(a,z,-.36) for z in seq(z1,z2,108)]],.31,m)
for side in [-1,1]:
    for x,z,rx,rz,m,ang,n in [(38,8,7.3,9.2,N,0,'Eye'),(34,33,10.5,5.4,C,-side*17,'Rice brow'),(47,-10,8,4.8,J,side*8,'Rose')]:
        x*=side;ob=oval(n,face(x,z,1),(rx,2.35,rz),m);ob.rotation_euler=(radians(-z*.42),radians(-ang),asin(x/116)*.86)
    oval('Catch stitch',face(side*38-2,11,3.4),(1.9,.71,2.2),W)
    line('Smile',[[face(side*18*t,-16-6*sin(t*pi)+t,.95) for t in seq(0,1,24)]],1.63,N)
line('Muzzle',[[face(0,-16,1),face(0,-9,1)]],1.72,N)
rows=[]
for a in seq(-1.57,1.57,24):rows.append([face(10.4*cos(a)*(1+.35*sin(a))*cos(v),-7.3+6.9*sin(a),1.7+3.7*cos(a)*sin(v)) for v in seq(0,2*pi,40)[:-1]])
grid('Satin nose',rows,N,1,loop=True)
# Folded rounded triangles rooted on G3/G4, ivory inset.
for s in [-1,1]:
    def ear(t,v,inner=False):
        k=(1-t)**.63;w=34*k*(1+.19*t);x=s*(54+19*t)+w*cos(v);z=cz+65+77*t+s*cos(v)*w*.24;y=-46+15*t+19*k*sin(v)+s*7*k*cos(v)
        return x,y,z
    ring=seq(0,2*pi,64)[:-1];grid('E1  /  honey ear',[[ear(t,v) for v in ring] for t in seq(0,1,40)],G,1,loop=True)
    rows=[]
    for t in seq(0,1,35):
        row=[]
        for a in seq(-1,1,24):
            u=.15+.66*t+.07*a*a*(1-t);v=1.5*pi+a*.72*sqrt(1-t);x,y,z=ear(u,v);row.append((x,y-1.2,z))
        rows.append(row)
    grid('E2  /  milk ear',rows,C,1)
# Right-side curl and cream dip tip; arch formed around a 34 mm centreline radius.
path=[]
for a in seq(-126,163,112):
    ang=radians(a);path.append(Vector((127+29*cos(ang)-18*exp(-((a+126)/21)**2),-35-27*(a+126)/289+28*exp(-((a+126)/21)**2),cz-7+32*sin(ang))))
rows=[];idx=[]
for j,pt in enumerate(path):
    t=(path[min(len(path)-1,j+1)]-path[max(0,j-1)]).normalized();v=t.cross(Vector((0,1,0))).normalized();w=v.cross(t).normalized();r=15.2 if j<103 else 15.2*sqrt(max(.0001,1-((j-103)/9)**2));rows.append([pt+r*(v*cos(a)+w*sin(a)) for a in seq(0,2*pi,36)[:-1]])
    if j:idx.extend([int(j>=77)]*36)
grid('T1  /  cinnamon curl',rows,[G,C],1,idx,True)
for a in [179,-179]:line('Z  /  backing',[[ball(a,z,.55) for z in seq(-109,109,100)]],2.35,G)
line('Z  /  hidden reverse coil',[[ball(180,z,.5) for z in seq(-109,109,100)]],1.25,DK)
for s in [-1,1]:
    box('Reverse slider',(0,103,cz+s*6),(7,5,10),MH,2);line('Teal pull',[[[0,106,cz+s*6],[5,107,cz+s*24],[-5,107,cz+s*24],[0,106,cz+s*6]]],1.6,T)
line('Luggage tab',[[(-5,14,222),(-5,21,237),(5,21,237),(5,14,222)]],3.1,T)
line('Luggage clip',[[[12*cos(t),21+3*sin(t),247+14*sin(t)] for t in seq(0,2*pi,60)]],2.55,MH,True);box('Gate',(12,21,247),(5.5,6,11),T,2)
# Layout. Metric geometry in metres, camera positions specified in mm.
for col,x,y,theta in [(A,-140,-18,-.16),(B,155,24,-.08)]:
    root=bpy.data.objects.new('Form '+col.name[:1],None);col.objects.link(root)
    for ob in list(col.objects):
        if ob!=root:ob.parent=root
    root.location=(x*scale,y*scale,0);root.rotation_euler[2]=theta
    for ob in col.objects:
        if ob.type=='MESH':
            bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
col=S;mesh('Studio sweep',[(-5000,-5000,-.6),(5000,-5000,-.6),(5000,5000,-.6),(-5000,5000,-.6)],[(0,1,2,3)],BG)
def light(n,pos,pwr,size,c):
    data=bpy.data.lights.new(n,'AREA');data.energy=pwr;data.shape='DISK';data.size=size;data.color=c;ob=bpy.data.objects.new(n,data);S.objects.link(ob);ob.location=pos;ob.rotation_euler=(Vector((0,0,.1))-ob.location).to_track_quat('-Z','Y').to_euler()
light('Softbox 01',(-.42,-.56,.80),8,.64,(1,.86,.74));light('Window 02',(.6,-.24,.42),3.1,.58,(.78,.92,1));light('Rim 03',(.06,.55,.62),10,.46,(1,.85,.66))
def cam(n,p,aim,w):
    data=bpy.data.cameras.new(n);data.type='ORTHO';data.ortho_scale=w*scale;data.clip_start=.005;data.clip_end=12;ob=bpy.data.objects.new(n,data);S.objects.link(ob);ob.location=Vector(p)*scale;ob.rotation_euler=(Vector(aim)*scale-ob.location).to_track_quat('-Z','Y').to_euler();return ob
hero=cam('01  /  DUO',(67,-1110,654),(0,0,99),707);ca=cam('02  /  TRAVEL',(-435,-668,730),(-140,-18,54),508);cb=cam('03  /  SHIBA',(299,-890,282),(165,24,123),411);cr=cam('04  /  REVERSE',(677,820,440),(163,24,120),418)
sc.camera=hero;sc.render.resolution_x=1920;sc.render.resolution_y=1080
if not quick:
    bpy.ops.object.select_all(action='DESELECT')
    for coll in (A,B):
        for ob in coll.objects:ob.select_set(True)
    links=[]
    for mat in bpy.data.materials:
        if not mat.node_tree:continue
        bs=mat.node_tree.nodes.get('Principled BSDF')
        if not bs:continue
        for pin in ('Base Color','Normal'):
            for edge in list(bs.inputs[pin].links):
                links.append((mat.node_tree,edge.from_socket,edge.to_socket));mat.node_tree.links.remove(edge)
    bpy.ops.export_scene.gltf(filepath=str(out/'draped.glb'),use_selection=True,export_format='GLB',export_apply=True,export_materials='EXPORT')
    for tree,src,dst in links:tree.links.new(src,dst)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sh=area.spaces.active;sh.region_3d.view_perspective='CAMERA';sh.overlay.show_overlays=False;sh.shading.color_type='MATERIAL';sh.clip_start=.001
    bpy.ops.object.select_all(action='DESELECT');bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'))
for camera,n,w,h in [(hero,'thumbnail',1920,1080),(ca,'renders/A_travel',1440,1080),(cb,'renders/B_shiba',1440,1080),(cr,'renders/B_reverse',1200,900)]:
    A.hide_render=camera in [cb,cr];B.hide_render=camera==ca;sc.camera=camera;sc.render.resolution_x=w//2 if quick else w;sc.render.resolution_y=h//2 if quick else h;sc.render.filepath=str(out/(n+'.png'));bpy.ops.render.render(write_still=True)
    if quick:break
