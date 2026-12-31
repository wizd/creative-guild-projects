# Executed by build.py | MIT 2026 Creative Guild Contributors
layer=6
# Polar field. Inner bed has progressive shape keys, outer garland is stationary.
def bed(name,rs,N,center):
    r=rs[:,None];a=np.arange(N)[None,:]*tau/N;z=59.39+sand.art(r,a);xyz=np.stack([r*np.cos(a),r*np.sin(a),z],axis=-1).reshape(-1,3)*.001
    me=bpy.data.meshes.new(name);o=bpy.data.objects.new(name,me);C[6].objects.link(o);me.materials.append(quartz);me.vertices.add(len(xyz));me.vertices.foreach_set('co',xyz.astype('f').ravel());idx=np.arange(len(xyz),dtype='i').reshape(-1,N);a0=idx[:-1];a1=idx[1:];quads=np.stack([a0,a1,np.roll(a1,-1,1),np.roll(a0,-1,1)],axis=-1).reshape(-1,4);nf=len(quads);loops=quads.ravel();starts=np.arange(0,len(loops),4,dtype='i')
    if center:starts=np.append(starts,np.int32(len(loops)));loops=np.append(loops,idx[0])
    me.loops.add(len(loops));me.loops.foreach_set('vertex_index',loops);me.polygons.add(len(starts));me.polygons.foreach_set('loop_start',starts);me.polygons.foreach_set('use_smooth',np.ones(len(starts),dtype='?'));me.update(calc_edges=True)
    if center:
        o.shape_key_add(name='Flat');d,t=sand.spiral(r,a);K=32
        for i in range(K):
            sk=o.shape_key_add(name='Rake %02d'%(i+1),from_mix=False);v=xyz.copy();v[:,2]+=(d*np.clip(1.0-abs(t*K-(i+.5)),0,1)).ravel()*.001
            if i==0:v[:,2]+=(d*np.maximum(0,.5-t*K)).ravel()*.001
            if i==K-1:v[:,2]+=(d*np.maximum(0,.5-(1-t)*K)).ravel()*.001
            sk.data.foreach_set('co',v.astype('f').ravel())
            for key in (0,.5,1):
                sk.value=key;sk.keyframe_insert(data_path='value',frame=1+138*(1-(1-(i+key)/K)**(1/1.48)))
    return o
core=bed('Spiral | growing furrow',np.linspace(.62,38,152),320,True);petals=bed('Dunes | twelve leaves',np.linspace(38,102.49,267),1280,False)
bpy.ops.mesh.primitive_uv_sphere_add(segments=80,ring_count=48,radius=.005);ball=bpy.context.object;ball.name='Orb | 10 mm steel';ball.data.materials.append(mirror);C[6].objects.link(ball);sc.collection.objects.unlink(ball)
for f in ball.data.polygons:f.use_smooth=True

def axis(name,c,p=(0,0,0)):
    o=bpy.data.objects.new(name,None);C[c].objects.link(o);o.empty_display_size=.01;o.empty_display_type='PLAIN_AXES';o.location=p;return o

def link(o,par):o.parent=par;o.location-=par.location
th=axis('01 · Theta',4);rho=axis('02 · Rho',5);tp=axis('03 · Reduction',3,(.09625,0,0));rp=axis('04 · Direct drive',4,(0,.0222,0))
for o in list(C[4].objects):
    if o not in (th,rpin,rshaft):link(o,th)
for o in [thpin,thshaft]:link(o,tp)
for o in [rpin,rshaft]:link(o,rp)
for o in list(C[5].objects):
    if o!=rho:link(o,rho)
link(rho,th);link(tube,th)
# sample both pinions at subframes, preserving their unwrapped rotation
for frame in range(1,146):
    t=sand.timecurve(frame);r=sand.r0+t*sand.pitch*sand.turns;a=sand.start+t*sand.travel
    for e,v in ((th,a),(tp,-a*172/20),(rp,r/12)):
        e.rotation_euler.z=v;e.keyframe_insert(data_path='rotation_euler',index=2,frame=frame)
    rho.location.x=r*.001;rho.keyframe_insert(data_path='location',index=0,frame=frame);ball.location=(r*.001*cos(a),r*.001*sin(a),.06328);ball.keyframe_insert(data_path='location',frame=frame)
for act in bpy.data.actions:
    for lay in act.layers:
        for strip in lay.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for k in fc.keyframe_points:k.interpolation='LINEAR'
layer=7
floor=box('Backdrop | blue slate',0,0,-.012,3,3,.024,ground)
world=bpy.data.worlds.new('Blue hour studio');sc.world=world;world.use_nodes=True;bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND');bg.inputs[0].default_value=(.34,.44,.53,1);bg.inputs[1].default_value=.27

def aim(o,p,tar):o.location=Vector(p)*.001;o.rotation_euler=(Vector(tar)-Vector(p)).to_track_quat('-Z','Y').to_euler()
def light(n,loc,target,power,col,w,h):
    l=bpy.data.lights.new(n,'AREA');l.shape='RECTANGLE';l.size=w*.001;l.size_y=h*.001;l.energy=power;l.color=col;o=bpy.data.objects.new(n,l);C[7].objects.link(o);aim(o,loc,target);return o
light('Silk | left',(-310,-220,340),(0,0,22),3.5,(1,.84,.68),270,360)
light('Strip | rim',(100,290,300),(0,0,50),3.7,(.82,.92,1),300,55)
light('Bounce | portrait',(255,-260,150),(0,0,38),1.25,(1,.96,.88),205,250)
light('Grazing | honey',(-93,4,67),(0,0,58),.235,(1,.602,.257),76,7)
light('Grazing | sunset',(94,9,67),(0,0,58),.061,(1,.53,.19),75,6)

def camera(n,az,el,d,lens,target):
    cam=bpy.data.cameras.new(n);cam.lens=lens;cam.clip_start=.005;cam.clip_end=5;ob=bpy.data.objects.new(n,cam);C[7].objects.link(ob);aim(ob,Vector(target)+Vector((sin(az)*cos(el),-cos(az)*cos(el),sin(el)))*d,target);return ob
hero=camera('A | Portrait',.39,radians(43),723,82,(0,0,42));top=camera('B | Drawing',.26,radians(66),741,83,(0,0,50));bx,by=sand.path(1);close=camera('C | Texture',.62,radians(26),255,83,(bx-8,by+6,61));close.data.dof.use_dof=True;close.data.dof.focus_object=ball;close.data.dof.aperture_fstop=14
inside=camera('D | Transmission',.15,radians(59),682,84,(0,0,25));sc.camera=hero
sc.render.engine='CYCLES';cy=sc.cycles;cy.device='CPU';cy.samples=128;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.denoising_input_passes='RGB_ALBEDO_NORMAL';cy.use_adaptive_sampling=True;cy.adaptive_threshold=.035;cy.max_bounces=5;cy.diffuse_bounces=2;cy.glossy_bounces=3;cy.transparent_max_bounces=8;cy.sample_clamp_indirect=4;cy.use_animated_seed=False;sc.render.resolution_x=1920;sc.render.resolution_y=1440;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.filepath='//renders/hero.png';sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=0
sc.frame_set(145);bpy.context.view_layer.update();bpy.ops.object.select_all(action='DESELECT')
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active;sp.clip_start=.001;sp.clip_end=8;sp.region_3d.view_distance=.37;sp.region_3d.view_location=(0,0,.043);sp.region_3d.view_rotation=hero.rotation_euler.to_quaternion();sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL'
cover.display_type='WIRE';floor.display_type='WIRE'
exec((src/'look.py').read_text())
bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'),compress=True)
