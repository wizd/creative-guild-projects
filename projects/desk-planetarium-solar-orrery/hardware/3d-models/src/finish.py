# A metric studio scene. Keep the ground out of print and GLB export.
col('90 | Studio');sc.world=bpy.data.worlds.new('Arctic studio');sc.world.use_nodes=True;sky=next(q for q in sc.world.node_tree.nodes if q.type=='BACKGROUND');sky.inputs[0].default_value=(.29,.38,.57,1);sky.inputs[1].default_value=.42
floor=pipe('Backdrop',20e3,0,-3.05,3,'Slate',n=48,bev=0,prt=False);floor.hide_set(True)
sc.render.engine='CYCLES';c=sc.cycles;c.device='CPU';c.samples=64;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_input_passes='RGB_ALBEDO_NORMAL';c.use_adaptive_sampling=True;c.adaptive_threshold=.032;c.max_bounces=5;c.diffuse_bounces=2;c.glossy_bounces=3;c.sample_clamp_indirect=4
r=sc.render;r.resolution_x=1600;r.resolution_y=1200;r.resolution_percentage=100;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.filepath='//renders/hero.png'
sc.view_settings.exposure=-.76;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
def area(name,loc,tar,sx,sy,energy,color):
 d=bpy.data.lights.new(name,'AREA');o=bpy.data.objects.new(name,d);CC.objects.link(o);o.location=Vector(loc)*M;o.rotation_euler=(Vector(tar)*M-o.location).to_track_quat('-Z','Y').to_euler();d.shape='RECTANGLE';d.size=sx*M;d.size_y=sy*M;d.energy=energy;d.color=color
area('Key • silk',(-215,-210,370),(0,0,80),240,195,2.6,(1,.825,.635));area('Porcelain',(260,-95,215),(50,0,113),120,255,1.75,(.76,.87,1));area('Edge • honey',(-45,180,270),(0,0,91),280,85,3.3,(1,.72,.4));area('Top window',(50,40,445),(0,0,0),230,260,1.95,(.8,.9,1));area('Card',(-90,-300,93),(0,0,70),45,185,.62,(1,.8,.54))
def camera(name,az,alt,target,width,lens=67):
 d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);CC.objects.link(o);d.lens=lens;d.clip_start=.002;d.clip_end=40;v=Vector((sin(radians(az))*cos(radians(alt)),-cos(radians(az))*cos(radians(alt)),sin(radians(alt))));o.location=Vector(target)*M+v*width*M*lens/36;o.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();return o
sc.camera=camera('Hero',-20,24,(6,0,68),337,72);camera('Transit',-12,28,(0,0,68),360,78);camera('Dial',10,59,(-12,0,84),352,77);camera('Exploded',-21,19,(0,0,175),467,82)
sc.frame_set(1)
for a in bpy.context.screen.areas:
 if a.type=='VIEW_3D':
  sp=a.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.clip_start=.001;sp.clip_end=5;sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL';sp.shading.light='STUDIO'
sc['project']='desk-planetarium-solar-orrery';sc['note']='Frame 145 is the shared endpoint. Render 1–144 @ 24 fps. Print dimensions in mm.'
bs['Slate'].inputs['Specular IOR Level'].default_value=.15;bs['Slate'].inputs['Roughness'].default_value=.68;bs['Ink'].inputs['Roughness'].default_value=.35;bs['Ink'].inputs['Coat Weight'].default_value=.05
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'scene.blend'),compress=True)
