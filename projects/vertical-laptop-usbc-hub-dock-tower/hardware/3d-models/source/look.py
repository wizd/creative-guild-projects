# SPDX-License-Identifier: MIT
# Product look, hardware legend and reference load. Executed inside build.py.
# Small two-pass paint masks, never used in STL files.
def printline(txt,x,z,h,ma,track=1.25):
 cv=bpy.data.curves.new('Ink','FONT');cv.body=txt;cv.align_x='LEFT';cv.align_y='CENTER';cv.size=h*.001;cv.space_character=track;cv.extrude=.000009;cv.resolution_u=8;ob=bpy.data.objects.new('Transfer_'+txt,cv);F.objects.link(ob);cv.materials.append(ma)
 ob.matrix_world=Matrix.Translation((x*.001,-.056515,z*.001))@Matrix.Rotation(pi/2,4,'X')
printline('DESKHUB',-60,12,4.3,iv,1.38);printline('T  /  02',45,12,3.35,iv,1.28)
for x in (-65.4,-62.9):
 ob=finish(prism('Transfer_Stripe',[(x-1.3,10.25),(x,10.25),(x+1.3,13.75),(x,13.75)],-56.53,-56.5,1,F),amber,0,smooth=False);metric(ob)
# Write GLB with all physical tower parts and optional generic hub. No set or computers.
bpy.context.view_layer.update();bpy.ops.object.select_all(action='DESELECT')
for ob in s.objects:
 if ob.type in ('MESH','FONT'):ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(O/'model.glb'),export_format='GLB',use_selection=True,export_apply=True,export_yup=True,export_animations=False,export_cameras=False,export_lights=False,export_materials='EXPORT',export_extras=False)
bpy.ops.object.select_all(action='DESELECT')
# Enclosures on the load-study layer, contact planes Z31.4; the two lids face outward.
champ=mat('Mist · aluminium','D6D3C9',.32,.74);slate=mat('Ink · aluminium','45515F',.27,.73)
def laptop(prefix,y,t,w,h,m,sign):
 z=h/2+31.4
 for nm,u,v,rad,ma,edge in [('lid',0,4.1,12,m,1.68),('gasket',4.1,4.95,12.5,black,.24),('base',4.95,t,12,m,2.35)]:
  yl,yh=sorted([y+sign*(u-t/2),y+sign*(v-t/2)]);inset=.95 if nm=='gasket' else 0
  q=prism(prefix+'_'+nm,rr(0,z,w-2*inset,h-2*inset,rad,18),yl,yh,1,A);finish(q,ma,edge)
 for k in range(2):
  yp=y+sign*2.6;zp=31.4+h-31-k*16;finish(prism(prefix+'_TypeC',rr(yp,zp,3.4,9.1,1.63),w/2,w/2+.1,0,A),black)
  finish(prism(prefix+'_Contact',rr(yp,zp,1.05,6.9,.47),w/2+.1,w/2+.18,0,A),alu)
 for j in range(12):
  xp=w/2-35-3.5*j;finish(prism(prefix+'_exhaust',rr(xp,y+sign*3.2,1.55,5,.74),31.4+h,31.4+h+.05,2,A),rub)
laptop('Laptop_A',(CY+FRONT)/2,GAP_A-.45,296,196,champ,1);laptop('Laptop_B',(CY+BACK)/2,GAP_B-.45,332,224,slate,-1)
# Stylus docks blunt end down. Flat clearance to both screens.
px=84.3;finish(cyl('Stylus',px,CY,33,184,4.32,A,64),white,.75);finish(cyl('Stylus_band',px,CY,184,186,4.19,A),alu,.13)
def lathe(n,x,y,profile,m,c):
 N=72;p=[(x+r*cos(i*2*pi/N),y+r*sin(i*2*pi/N),z) for r,z in profile for i in range(N)];f=[]
 for j in range(len(profile)-1):
  for i in range(N):
   v=j*N+i;w=j*N+(i+1)%N;f.append((v,w,w+N,v+N))
 f.extend([tuple(reversed(range(N))),tuple(range(len(p)-N,len(p)))]);return finish(clean(obj(n,p,f,c)),m)
lathe('Stylus_point',px,CY,[(4.1,186),(4.1,187.8),(1.15,198),(.68,199)],white,A);finish(cyl('Nib',px,CY,199,200,.64,A),rub,.23)
# Simple short-bodied connector studies, 3 parallel leads. Curved strain relief after 16mm.
for x,w,h,r in [(-21,17,7,2.55),(0,15.2,11.8,2.85),(20,11,5,1.92)]:
 ob=tilted(prism('Cable_plug',rr(x,7.5,w,h,1.0),28,44,1,A));finish(ob,rub,.48)
 y,z=yz(44,7.5);points=[(x,y,z)]
 for k in range(1,13):
  an=a*(1-k/12);points.append((x,y+32*(sin(a)-sin(an)),z-32*(cos(an)-cos(a))))
 points.extend([(x,62,points[-1][2]),(x,80,points[-1][2]),(x+8,117,points[-1][2]-2),(x+45,170,r),(x+135,236,r),(x+280,298,r)])
 cu=bpy.data.curves.new('Cable','CURVE');cu.dimensions='3D';cu.resolution_u=6;cu.bevel_depth=r*.001;cu.bevel_resolution=4;cu.use_fill_caps=True;sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(points)-1)
 for b,loc in zip(sp.bezier_points,points):b.co=Vector(loc)*.001;b.handle_left_type=b.handle_right_type='AUTO'
 cu.materials.append(rub);ob=bpy.data.objects.new('Lead_'+str(x),cu);A.objects.link(ob)
# All background props are original geometry. Oak grain is layered node noise.
oak=mat('White oak','D9B892',.48);nt=oak.node_tree;bs=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED');nodes=nt.nodes;linksnt=nt.links
coord=nodes.new('ShaderNodeTexCoord');coord.location=(-960,0);scale=nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=(2.5,75,4);scale.location=(-760,0);linksnt.new(coord.outputs['Object'],scale.inputs[0]);noise=nodes.new('ShaderNodeTexNoise');noise.location=(-560,20);noise.inputs['Scale'].default_value=3.7;noise.inputs['Detail'].default_value=5;noise.inputs['Roughness'].default_value=.61;noise.inputs['Distortion'].default_value=.36;linksnt.new(scale.outputs[0],noise.inputs['Vector']);ramp=nodes.new('ShaderNodeValToRGB');ramp.location=(-300,130);cr=ramp.color_ramp;cr.elements[0].position=.22;cr.elements[0].color=rgb('BA9875');cr.elements[1].position=.76;cr.elements[1].color=rgb('EBD8B9');cr.elements.new(.45).color=rgb('D6BC9A');linksnt.new(noise.outputs['Fac'],ramp.inputs[0]);linksnt.new(ramp.outputs[0],bs.inputs['Base Color']);bump=nodes.new('ShaderNodeBump');bump.location=(-270,-220);bump.inputs['Strength'].default_value=.14;bump.inputs['Distance'].default_value=.000085;linksnt.new(noise.outputs['Fac'],bump.inputs['Height']);linksnt.new(bump.outputs[0],bs.inputs['Normal'])
finish(box('Desk',(0,0,-16),(9000,8500,32),3,S),oak)
cloth=mat('Linen folio','65766E',.68);paper=mat('Book block','EDE6D5',.69);clay=mat('Bisque','E8DECC',.58);leaf=mat('Emerald','385D41',.55);leaf2=mat('Spring','719158',.55)
for zz,hh,ww,ma in [(0,1.9,145,cloth),(1.9,13,141,paper),(14.9,1.9,145,cloth)]:
 ob=prism('Journal',rr(0,0,ww,197,6),zz,zz+hh,2,S);ob.data.transform(Matrix.Translation((-260,45,0))@Matrix.Rotation(-.19,4,'Z'));finish(ob,ma,.6)
for j in range(4):
 zz=3+j*2.8;ob=prism('Pages',rr(0,0,141.12,197.03,6),zz,zz+.25,2,S);ob.data.transform(Matrix.Translation((-260,45,0))@Matrix.Rotation(-.19,4,'Z'));finish(ob,clay)
# Soft out-of-focus plant on the far side of the worktop.
X,Y=49,193
lathe('Cup',X,Y,[(38,0),(40,.7),(42,2.5),(43,6),(43,68),(42.6,69.8),(41,70.5),(39,70.5),(38,69.4),(37.8,64)],clay,S)
finish(cyl('Soil',X,Y,64,65,37.6,S),body)
for i in range(17):
 az=i*2.4;le=49+14*sin(i*3.7);dz=54+31*sin(i*2);v=Vector((cos(az),sin(az),0));w=Vector((-sin(az),cos(az),0));root=Vector((X,Y,65))+v*8;verts=[];faces=[]
 for j in range(15):
  t=j/14;mid=root+v*(le*t**1.55)+Vector((0,0,dz*t+24*sin(t*pi)));wid=.7+13*sin(t*pi)**1.3
  for kk in (-1,0,1):verts.append(mid+w*kk*wid+Vector((0,0,-abs(kk)*wid*.28)))
  if j:
   for kk in (0,1):k=3*j+kk;faces.append((k-3,k-2,k+1,k))
 q=obj('Leaf',verts,faces,S);m=q.modifiers.new('Thickness','SOLIDIFY');m.thickness=.35;apply(q,m);finish(q,leaf if i%3 else leaf2)
bpy.context.view_layer.update()
for ob in list(A.objects)+list(S.objects):
 if ob.type=='MESH':metric(ob)
A.hide_render=True
s.world=bpy.data.worlds.new('Skylight');s.world.use_nodes=True;bg=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.65,.77,1,1);bg.inputs[1].default_value= .21

def aim(ob,loc,at):
 ob.location=Vector(loc)*.001;ob.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
def soft(n,loc,at,size,pow,col):
 d=bpy.data.lights.new(n,'AREA');d.energy=pow;d.shape='RECTANGLE';d.size=size[0]*.001;d.size_y=size[1]*.001;d.color=col;o=bpy.data.objects.new(n,d);L.objects.link(o);aim(o,loc,at);return o
soft('Window',(-290,-205,390),(0,0,32),(175,240),5.5,(1,.90,.80));soft('Sky card',(290,-170,245),(0,0,52),(240,260),1.26,(.78,.88,1));soft('Edge',(-55,215,335),(0,0,46),(330,100),3.0,(1,.95,.84))
def camera(n,loc,at,f,stop):
 d=bpy.data.cameras.new(n);o=bpy.data.objects.new(n,d);L.objects.link(o);aim(o,loc,at);d.lens=f;d.clip_start=.001;d.clip_end=10;d.dof.use_dof=True;d.dof.focus_distance=(Vector(at)-Vector(loc)).length*.001;d.dof.aperture_fstop=stop;d.dof.aperture_blades=9;return o
cam=camera('Hero',(357,-467,420),(0,-1,33),90,12.0);use=camera('In_use',(600,-740,424),(0,0,132),70,12);detail=camera('Assembly',(365,-518,462),(0,0,83),75,16)
penview=camera('Saddle',(360,352,255),(10,14,86),51,14);penview.data.dof.focus_distance-=.044
s.camera=cam;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=128;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.026;s.cycles.adaptive_min_samples=8;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL';s.cycles.max_bounces=7;s.cycles.diffuse_bounces=4;s.cycles.glossy_bounces=3;s.cycles.sample_clamp_indirect=5
s.render.resolution_x=2000;s.render.resolution_y=1500;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.filepath='//renders/hero.png';s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.25
bpy.context.view_layer.update()
rows=[]
for o in s.objects:
 if o.type!='MESH':continue
 v,f=meshdata(o);rows.append([o.name,o.users_collection[0].name,o.data.materials[0].name,len(v),len(o.data.polygons),len(f),*np.round(np.ptp(v,axis=0)*1000,4)])
with open(O/'checks'/'scene.csv','w',encoding='utf-8-sig') as fh:csv.writer(fh).writerows([['object','collection','material','vertices','faces','triangles','X_mm','Y_mm','Z_mm']]+rows)
A.hide_viewport=True
for scn in bpy.data.screens:
 for ar in scn.areas:
  if ar.type=='VIEW_3D':ar.spaces.active.region_3d.view_perspective='CAMERA'
bpy.ops.outliner.orphans_purge(do_recursive=True);bpy.ops.wm.save_as_mainfile(filepath=str(O/'scene.blend'),compress=True)
