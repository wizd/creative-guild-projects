"""RainPaws 42. Blender 5.3, -P studio.py -- stage S|M work_dir package_dir [width]."""
import bpy as B,math,sys,json,os,random
from math import pi,sin,cos,sqrt,exp,atan2
from mathutils import Vector,Matrix
from pathlib import Path
stage,S,wd,od,*opts=sys.argv[sys.argv.index('--')+1:];work=Path(wd).resolve()/S;out=Path(od).resolve();work.mkdir(parents=True,exist_ok=True)
mani=json.loads((out/'patterns'/S/'pattern_manifest.json').read_text());q=mani['specs'][S];pan={p['id'][-1]:p['sew_poly'] for p in mani['pieces']}
scale=q['back_length_mm']/280;unit=.001*scale;R=q['chest_girth_mm']/(2*pi*scale);Y=q['belt']/scale
N=40;M=46
if stage=='prep' and (work/'base.blend').exists():
    B.ops.wm.open_mainfile(filepath=str(work/'base.blend'));B.ops.object.select_all(action='SELECT');B.ops.object.delete(use_global=False)
else:B.ops.wm.read_factory_settings(use_empty=True)
sc=B.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1;sc.unit_settings.length_unit='MILLIMETERS';B.context.preferences.filepaths.save_version=0
sc.world=B.data.worlds.new('Daylight');sc.world.use_nodes=True

def rgb(code):return tuple((int(code[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
def mat(label,col,rough=.52,metal=0,alpha=1,weave=False):
    m=B.data.materials.new(label);m.diffuse_color=rgb(col)[:3]+(alpha,);m.use_nodes=True;nt=m.node_tree;sh=nt.nodes.get('Principled BSDF');sh.inputs['Base Color'].default_value=rgb(col);sh.inputs['Roughness'].default_value=rough;sh.inputs['Metallic'].default_value=metal;sh.inputs['Alpha'].default_value=alpha
    if alpha!=1:m.surface_render_method='DITHERED';sh.inputs['Coat Weight'].default_value=.6
    if weave:
        noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=210;noise.inputs['Detail'].default_value=2;bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.26;bump.inputs['Distance'].default_value=.00016;nt.links.new(noise.outputs[0],bump.inputs['Height']);nt.links.new(bump.outputs[0],sh.inputs['Normal'])
    return m
sun=mat('01 / Mango TPU','FFAA09',.42,weave=True);sea=mat('02 / Deep tide','073E47',.5,weave=True);mint=mat('03 / Lagoon','00A79C',.42,weave=True);silver=mat('04 / Retroreflective bead','E2F8FA',.28,.34);black=mat('05 / Ink','112B35',.44);metal=mat('06 / Steel','A0B9BC',.23,.88);glass=mat('07 / Clear TPU','98EBEF',.18,.02,.29);red=mat('08 / Release tab','FC5425',.44);thread=mat('09 / Mustard stitch','CE710B',.52)
fur=mat('Mannequin / Biscuit','D78B4B',.8);ivory=mat('Mannequin / Ivory','FFF2D8',.8);ear=mat('Mannequin / Auburn','9C4E2A',.74);eye=mat('Mannequin / Espresso','241B20',.18);shine=mat('Catchlight','FFFFFF',.22);nose=mat('Pebble','292329',.32);pink=mat('Tongue','F47472',.55)

def V(x):return Vector(x)*unit
def mesh(name,xyz,faces,ma,sub=0,thick=0):
    me=B.data.meshes.new(name);me.from_pydata([V(a) for a in xyz],[],faces);me.update();ob=B.data.objects.new(name,me);sc.collection.objects.link(ob);me.materials.append(ma)
    for f in me.polygons:f.use_smooth=True
    if sub:
        m=ob.modifiers.new('Smooth','SUBSURF');m.levels=m.render_levels=sub
    if thick:
        m=ob.modifiers.new('Cloth gauge','SOLIDIFY');m.thickness=thick*unit;m.offset=0
    return ob

def ball(name,pt,rad,ma,rot=(0,0,0)):
    B.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=26,radius=1,location=V(pt));ob=B.context.object;ob.name=name;ob.scale=V(rad);ob.rotation_euler=rot;ob.data.materials.append(ma)
    for p in ob.data.polygons:p.use_smooth=True
    return ob

def tube(name,pts,r,ma,cyclic=False):
    cu=B.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.bevel_resolution=3;cu.bevel_depth=unit*r;cu.resolution_u=3;cu.use_fill_caps=True;sp=cu.splines.new('POLY');sp.points.add(len(pts)-1)
    for p,v in zip(sp.points,pts):p.co=(*V(v),1)
    sp.use_cyclic_u=cyclic;ob=B.data.objects.new(name,cu);sc.collection.objects.link(ob);cu.materials.append(ma);return ob

def grid(name,rows,ma,sub=1,thick=1,flip=False):
    n=len(rows[0]);f=[]
    for j in range(len(rows)-1):
        for i in range(n-1):
            a=j*n+i;face=(a,a+1,a+1+n,a+n);f.append(face[::-1] if flip else face)
    return mesh(name,sum(rows,[]),f,ma,sub,thick)
def seq(a,b,n):return [a+(b-a)*i/n for i in range(n+1)]
def cubic(A,B,C,D,n=24):return [tuple((1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d for a,b,c,d in zip(A,B,C,D)) for t in seq(0,1,n)]
def add(p,x=0,y=0,z=0):return (p[0]+x,p[1]+y,p[2]+z)

def contour(y):
    # A round measurement station at the harness axis, a raised waist and rounded rump.
    t=(y-Y)/135;rr=R*(1-.145*t*t-.09*(sin(max(0,t)*3.46))**2)
    if y<16:rr*=sqrt(max(.0001,1-((y-16)/46)**2))
    if y>236:rr*=sqrt(max(.0001,1-((y-236)/49)**2))
    return rr,154+5*t+7*max(t,0)**1.2

def body():
    pts=[];faces=[];n=64
    for i,y in enumerate(sorted(set(seq(-29.99,284.99,96)+[Y]))):
        r,z=contour(y)
        for j in range(n):
            a=j*2*pi/n;pts.append((r*sin(a),y,z+r*cos(a)));k=i*n+j;l=i*n+(j+1)%n
            if i:faces.append((k-n,l-n,l,k))
    faces.extend([tuple(reversed(range(n))),tuple(range(len(pts)-n,len(pts)))]);return mesh('MannequinBody',pts,faces,fur)

def halfwidth(key,y):
    poly=pan[key];z=-y*scale;xs=[]
    for (a,b),(c,d) in zip(poly,poly[1:]+poly[:1]):
        if abs(d-b)>1e-7 and min(b,d)-1e-5<=z<=max(b,d)+1e-5:xs.append((a+(c-a)*(z-b)/(d-b))/scale)
    return max(xs) if xs else 0

def shell(x,y):
    rr,z=contour(y);r=max(rr+7,53);a=x/(R+5);roll=max(0,abs(a)-1.55);an=min(1.55,abs(a));r+=1.1*sin(y*.12+abs(a)*3.6)*abs(sin(a))+.8*sin(4*a+y*.044)+1.3*roll
    return (math.copysign((sin(an)+roll*.055)*r,a),y,z+r*(cos(an)-roll)+5*exp(-y/42))

def back_rows():
    rows=[]
    for y in seq(0,279.95,M):
        w=halfwidth('A',y);rows.append([shell(w*t,y) for t in seq(-1,1,N)])
    return rows

if stage=='prep':
    ob=body();gar=grid('GarmentEaseShell',back_rows(),sun,0,0);uv=gar.data.uv_layers.new(name='Station')
    for l in gar.data.loops:
        i=l.vertex_index;uv.data[l.index].uv=(i%(N+1)/N,i//(N+1)/M)
    sc.render.fps=200;sc.gravity=(0,0,-9.81);sc.frame_set(1);B.ops.wm.save_as_mainfile(filepath=str(work/'fit.blend'));sys.exit(0)

# Read the simulated, UV-addressed mesh back from the solver. The accessories are fitted geometry.
B.ops.import_scene.gltf(filepath=str(work/'drape'/'draped.glb'));gar=next(o for o in sc.objects if o.name.startswith('GarmentEaseShell'));me=gar.data;uv=me.uv_layers.active;dr={}
for l in me.loops:
    u,v=uv.data[l.index].uv;dr[round(v*M),round(u*N)]=tuple(me.vertices[l.vertex_index].co/unit)
rows=[[dr[j,i] for i in range(N+1)] for j in range(M+1)];before=back_rows();dz=[b[2]-a[2] for x,y in zip(before,rows) for a,b in zip(x,y)];clearances=[sqrt(x*x+(z-contour(y)[1])**2)-contour(y)[0] for x,y,z in dr.values() if -29<y<284];
metrics=dict(size=S,vertices=len(dr),frames=10,fps=200,gravity_m_s2=9.81,back_bbox_mm=[[round(f(c[i] for c in dr.values())*scale,3) for i in range(3)] for f in [min,max]],mean_dz_mm=round(sum(dz)/len(dz)*scale,3),min_radial_clearance_mm=round(min(clearances)*scale,3),inside_torso_vertices=sum(x<0 for x in clearances),scope='A only / torso collider, accessory geometry staged separately')
print('Drape verification',metrics);(work/'fit.json').write_text(json.dumps(metrics,indent=2))
B.ops.object.select_all(action='SELECT');B.ops.object.delete(use_global=False)

def dog():
    body();ball('Neck',(0,4,190),(51,50,70),fur,(.42,0,0));ball('Chest blaze',(0,-5,162),(36,26,47),ivory)
    for d in [-1,1]:
        for hind,y in [(False,57),(True,232)]:
            x=d*(40 if hind else 37);y+=d*(8 if hind else -6)
            ball('Haunch' if hind else 'Shoulder',(x,y,120),(24 if hind else 21,38 if hind else 24,52),fur,(-.25 if hind else .11,0,0));ball('Shin',(x,y+4,71),(16.5,17,46),fur,(.14 if hind else -.09,0,0));ball('Sock',(x,y+6,34),(16.7,17.2,28),ivory);ball('Paw',(x,y-1,14),(21,26,14.3),ivory)
            for i in [-1,1]:ball('Toe',(x+8*i,y-17,10.2),(9.2,11.7,9.4),ivory)
    tail=cubic((0,258,172),(6,333,166),(18,343,234),(8,302,243),40)
    for i,pt in enumerate(tail):
        r=13+4*sin(i*pi/40)-7*(i/40)**5;ball('Tail',pt,(r,r,r),fur if i<28 else ivory)
    ball('Cranium',(0,-38,227),(61,62,61),fur);ball('Blaze',(0,-85,235),(12,16,36),ivory,(-.12,0,0));ball('Jaw',(0,-94,197),(29,30,18),ivory);ball('Smile',(0,-111,198),(25,19,9),eye);ball('Tongue',(0,-124,190),(12,10,13),pink,(-.35,0,0))
    for d in [-1,1]:
        ball('Ear',(d*53,-53,225),(15,28,38),ear,(.22,d*-.20,.13*d));ball('Brow',(d*29,-83,248),(10,5,4.6),ivory,(.18,d*.12,d*.4));ball('Eye',(d*27,-91,232),(8.3,7.5,10),eye);ball('Glint',(d*27+2,-97.6,235.4),(2.4,2,2.4),shine);ball('Muzzle',(d*13,-101,211),(22,27,18),ivory)
        for a,b in [(15,0),(20,-4),(21,3)]:ball('Whisker',(d*(a+4),-126.9+(a-15)*.43,210+b),(1.15,1.15,1.15),ear)
    ball('Nose',(0,-127,219),(17,11,11.5),nose);ball('Nose glint',(3,-136,223),(6,1,1.5),shine)

def surf(y,t):
    v=max(0,min(M-1e-6,y/279.95*M));u=max(0,min(N-.00001,(1+t)*N/2));i=int(v);j=int(u);x=u-j;f=v-i
    return tuple((1-f)*((1-x)*rows[i][j][k]+x*rows[i][j+1][k])+f*((1-x)*rows[i+1][j][k]+x*rows[i+1][j+1][k]) for k in range(3))
def at(x,y):return surf(y,x/max(1,halfwidth('A',y)))
def piping(name,points,sz=1):
    tube(name+' binding',points,3.1*sz,sea);tube(name+' silver',points,3.23*sz,silver)

def jacket():
    garment=grid('A | Simulated dorsal panel',rows,sun,1,1.0);garment['size']=S;garment['simulation']='Gravity, 10 frames, body collision'
    grid('A | Mesh facing',[[add(p,z=-1.3) for p in row] for row in rows],sea,1,.55)
    for d in [-1,1]:
        edge=[row[0 if d<0 else -1] for row in rows];tube('Hem welt',edge,3.5,sea);tube('Reflective piping',[add(p,1.9*d,0,-.8) for p in edge],1.95,silver)
        tube('Edge stitch',[surf(y,d*(1-5/max(7,halfwidth('A',y)))) for y in seq(1,278,110)],.57,thread)
        def rail(y):return d*(.63+.085*sin((y-105)/42))
        track=[[add(surf(y,rail(y)+d*j/halfwidth('A',y)),1.25*d,0,1) for j in [-5.5,0,5.5]] for y in seq(15,265,78)]
        grid('Bonded reflective carrier',track,sea,1,.7);tube('Side reflector',[add(row[1],d*.6,0,.4) for row in track],1.73,silver)
        # Fold-back keeper and three narrow reflective bars on each flank
        for i in range(3):
            y=181+i*10
            grid('Reflector / slash',[[add(surf(y+14*t+dy,d*(.76+.15*t)),d*1.6,0,.3) for dy in [-2.3,2.3]] for t in seq(0,1,6)],silver,0,.6)
        # Webbing anchored to side wing; orange peel tab.
        def wrap(y,frac,offset=0):
            return add(surf(y,d*frac),d*(2.7+offset),0,.3)
        grid('Quick release belt',[[wrap(y,f) for y in seq(Y-16/scale,Y+16/scale,8)] for f in seq(.51,1,18)],sea,1,2)
        for y in [Y-13/scale,Y+13/scale]:tube('Web selvedge',[wrap(y,f,1.15) for f in seq(.52,.99,30)],.62,mint)
        for i in [-1,1]:tube('Box stitch',[wrap(Y+11*i*(2*t-1),.56+.32*t,1.6) for t in seq(0,1,20)],.44,mint)
        grid('Lift tab',[[wrap(y,f,2.3+2*sin((f-.85)*pi/.17)) for y in seq(Y-9,Y+9,5)] for f in seq(.85,1.02,10)],red,1,1.2)
        tube('Reflector flash',[wrap(Y,.56+.27*t,1.8) for t in seq(0,1,20)],1.5,silver)
    # Bib wraps underneath the upper wing. Keep both front legs open.
    def bib(t,y):
        c=max(0,min(1,(y-133)/35));c=c*c*(3-2*c);yp=y+44*c*sin(pi*t/2)**2
        leg=max(0,min(1,(y-79)/34));leg=leg**2*(3-2*leg)
        a=t*((.29+.55*max(0,(37-y)/37)**1.7)*(1-leg)+leg*min(1.59,halfwidth('B',min(165,y))/(R+4)-.28*c));rr,z=contour(yp);rad=rr+2.5 if y>90 else max(rr+3,61);return (rad*sin(a),yp,z-rad*cos(a))
    belly=[[bib(t,y) for t in seq(-1,1,36)] for y in seq(0,168,58)];grid('B | Chest guard',belly,sea,1,1,True)
    def front_pt(t,f):
        a=t*(1.32-.48*f);r=61+8*sin(f*pi);return (r*sin(a),-44*sin(f*pi)*cos(a*.84)+5*abs(t)**3,154+r*cos(f*pi)*cos(a))
    front=[[front_pt(t,f) for t in seq(-1,1,36)] for f in seq(0,1,32)];grid('Shoulder yoke',front,sea,1,1)
    for d in [-1,1]:
        j=0 if d<0 else -1;tube('Bib piping',[x[j] for x in belly],2,mint)
        tube('Shoulder trim',[a[j] for a in front],2.5,silver)
        p=rows[0][j];edge=front[0][j];yoke=[[tuple((1-v)*a+v*b for a,b in zip(front_pt(d,f),add(p,y=f*52,z=-f*30))) for v in seq(0,1,8)] for f in seq(0,.55,14)]
        grid('Shoulder anchor',yoke,sun,1,1.5)
    tube('Front reflector',belly[-1],2.15,silver)
    y0=q['port']/scale;w=q['flap']/scale/2;h=30/scale
    def flap(x,y):return add(at(x,y),z=2+6*exp(-(x/19)**2)*((y-y0+h)/(2*h)))
    grid('E | Shingled port',[[flap(x,y) for x in seq(-w,w,24)] for y in seq(y0-h,y0+h,16)],sun,1,1.7)
    tube('Fly welt',[flap(-w,y) for y in seq(y0-h,y0+h,18)]+[flap(x,y0+h) for x in seq(-w,w,29)]+[flap(w,y) for y in seq(y0+h,y0-h,18)],1.25,sea)
    for d in [-1,1]:tube('Hinge seam',[add(flap(x,y0-h+4+d),z=.95) for x in seq(-w,w,26)],.48,thread)
    yy=y0+h;zz=at(0,yy)[2];grid('Harness / exit web',[[add((x,y,zz),z=5+(y-yy)*.24) for x in [-11,0,11]] for y in seq(yy-9,yy+12,6)],black,1,2)
    D=[(-15,yy+9,zz+9),(15,yy+9,zz+9)]+[(15*cos(t),yy+9+10*sin(t),zz+9+20*sin(t)) for t in seq(0,pi,32)[1:-1]];tube('Harness / D-ring clearance proxy',D,2.6,metal,True)

def hood():
    # Fitted canopy swept back over the shoulders, open earside rim.
    def shape(t,f):
        a=t*(2.07-.34*f);r=73*(1-.19*f**3)+2.4*sin(4*pi*f+.8*t)*f;front=-89+27*t*t;back=13+28*cos(t*1.6);y=front*(1-f)+back*f;z=226+4*sin(pi*f)-21*f**3;return (r*sin(a),y,z+r*cos(a)-27*f**4*cos(a))
    grid('C + K | Hood',[[shape(t,f) for t in seq(-1,1,44)] for f in seq(0,1,42)],sun,1,1.35)
    grid('Hood facing',[[tuple(c*.988 if i==0 else c-.9 if i==2 else c for i,c in enumerate(shape(t,f))) for t in seq(-1,1,44)] for f in seq(0,.13,6)],sea,1,1)
    rim=[shape(t,0) for t in seq(-1,1,100)];tube('Storm rim',rim,3.5,sea);tube('Hood silver',[add(p,y=-2.6) for p in rim],1.7,silver)
    for i in [-1,1]:
        tube('Crown twin needle',[add(shape(.014*i,f),z=.72) for f in seq(.01,.98,56)],.59,thread)
        a=[shape(i,f) for f in seq(0,1,50)];tube('Neck binding',a,3,sea);tube('Neck luminous',[add(p,i*2) for p in a],1.55,silver)
        grid('D | Collar',[[add(shape(t,f),2*i,0,1) for f in seq(.78,.98,8)] for t in seq(0,i,30)],sea,1,1.8)
        tube('Rear piping',[add(shape(t,.78),2.5*i,0,1.3) for t in seq(0,i,42)],1.58,silver)
        p=shape(.78*i,.86);ball('Captive cord stop',add(p,6*i),(4,6.5,6.4),black);tube('Shock cord',[add(shape(t,.88),4*i,0,1) for t in seq(.55*i,.96*i,14)],1.25,mint)
        grid('Keeper',[[add(shape(t,f),3*i,0,2) for f in [.8,.85,.9,.96]] for t in seq(.47*i,.59*i,7)],mint,1,1.8)
    collar=[]
    for f in seq(0,1,16):
        row=[]
        for t in seq(-1,1,54):
            a=shape(t,.92);b=surf(32,t);row.append(tuple((1-f)*p+f*q for p,q in zip(a,b)))
        collar.append(row)
    grid('Neck storm shield',collar,sun,1,1.1)
    for j in [0,-1]:tube('Neck tape',[row[j] for row in collar],2.6,sea)
    def peak(t,f):
        x,y,z=shape(.375*t,0);extent=q['visor_depth']/scale*sqrt(max(.0001,1-t*t));return (x*(1+f*.10),y-extent*f,z-extent*(.16*f+.12*f*f))
    val=[[peak(t,f) for t in seq(-1,1,44)] for f in seq(0,1,12)];grid('V | Clear rain shield',val,glass,1,.62,True);tube('Visor trim',val[-1],1.65,sea);tube('Visor tracer',[add(p,0,-1,0) for p in val[-1]],.65,mint)

dog();jacket();hood()
# Freeze a separate, portable glTF with the cloth result and trims, keep the scene editable.
if stage=='finish':
    B.ops.object.select_all(action='SELECT');B.ops.export_scene.gltf(filepath=str(out/'draped.glb' if S=='M' else out/'draped_S.glb'),export_format='GLB',use_selection=True,export_apply=True,export_yup=True,export_animations=False)

def studio(width):
    floor=mat('Studio / Mist','C4D9D5',.78);B.ops.mesh.primitive_plane_add(size=200*unit*100,location=(0,0,-.4*unit));B.context.object.data.materials.append(floor)
    def aim(o,at):o.rotation_euler=(V(at)-o.location).to_track_quat('-Z','Y').to_euler()
    target=(0,111,148 if S=='M' else 157);cam=B.data.cameras.new('Product');co=B.data.objects.new('Product',cam);sc.collection.objects.link(co);sc.camera=co;co.location=V((740,-386,429) if S=='M' else (690,565,525));aim(co,target);cam.type='ORTHO';cam.ortho_scale=unit*539;cam.clip_start=.005;cam.clip_end=50
    nt=sc.world.node_tree;nt.nodes.get('Background').inputs[0].default_value=(.74,.84,1,1);nt.nodes.get('Background').inputs[1].default_value=.53
    for name,pos,powr,size,c in [('Softbox', (380,-420,700),8,525,'FFF1DE'),('Rim',(-250,435,620),12,415,'DEFAFF'),('Fill',(-330,-410,300),4,430,'FFFCF4')]:
        l=B.data.lights.new(name,'AREA');l.energy=powr*scale**2;l.shape='DISK';l.size=size*unit;l.color=rgb(c)[:3];o=B.data.objects.new(name,l);sc.collection.objects.link(o);o.location=V(pos);aim(o,target)
    sc.render.engine='CYCLES';sc.cycles.samples=5 if width<1100 else 18;sc.cycles.use_denoising=True;sc.cycles.max_bounces=5;sc.render.resolution_x=width;sc.render.resolution_y=width*3//4;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=-.23
    sc.render.filepath=str(work/'test.png' if stage!='finish' else (out/'thumbnail.png' if S=='M' else out/'renders'/'rear_S.png'))
    for a in B.context.screen.areas:
        if a.type=='VIEW_3D':a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.overlay.show_overlays=False;a.spaces.active.shading.color_type='MATERIAL'
    if stage=='finish':
        path=out/('scene.blend' if S=='M' else 'scene_S.blend');B.ops.wm.save_as_mainfile(filepath=str(path),compress=True);sc.render.filepath='//thumbnail.png' if S=='M' else '//renders/rear_S.png';B.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    B.ops.render.render(write_still=True)
studio(int(opts[0]) if opts else 800)
