# Millimetre fabrication scene -> metres for optical rendering and glTF.
s.unit_settings.scale_length=1
for o in P.values():
 o.data.transform(Matrix.Scale(.001,4));o.data.update()
 o['plate']=guide[o.name][0];o['explode_mm']=list(guide[o.name][2]);o['bond_to']=guide[o.name][1]
 # Keep the original triangulation. Only blend normals across gentle edges.
 bm=bmesh.new();bm.from_mesh(o.data)
 for f in bm.faces:f.smooth=True
 for e in bm.edges:e.smooth=e.calc_face_angle(0)<.47
 bm.to_mesh(o.data);bm.free()
bpy.context.view_layer.update()
if 'publish' in sys.argv:
 bpy.ops.export_scene.gltf(filepath=str(ROOT/'model.glb'),export_format='GLB',export_animations=False,export_yup=True,export_cameras=False,export_lights=False)
# Satin rubber studio deck and edge of dark blue pool of light
mat('indigo','151B2E',.33)
deck=use(B('ink',-4,4,-4,4,-.01,-.00004));deck.name='Studio / ink';deck.data.materials.clear();deck.data.materials.append(M['indigo'])
for p in deck.data.polygons:p.material_index=0
s.world=bpy.data.worlds.new('Blue hour');s.world.color=(.018,.033,.085);s.world.use_nodes=True
bg=next(a for a in s.world.node_tree.nodes if a.type=='BACKGROUND');bg.inputs[0].default_value=(.002,.003,.009,1);bg.inputs[1].default_value=.55
for name in ['pave1','pave2','pave3','navy','cedar','wood','ink','indigo','noren']:
 m=M[name];nt=m.node_tree;nodes=nt.nodes;link=nt.links.new;b=next(i for i in nodes if i.type=='BSDF_PRINCIPLED');noise=nodes.new('ShaderNodeTexNoise');coord=nodes.new('ShaderNodeTexCoord');coord.location=(-900,150);noise.location=(-470,150);wet=name.startswith('pave');wood=name in ['cedar','wood'];noise.inputs['Scale'].default_value=290 if wet else 480 if wood else 1500;noise.inputs['Detail'].default_value=4.5
 mp=nodes.new('ShaderNodeVectorMath');mp.operation='MULTIPLY';mp.inputs[1].default_value=(2,.13,2) if wood else (1.2,.72,1);mp.location=(-680,150);link(coord.outputs['Object'],mp.inputs[0]);link(mp.outputs[0],noise.inputs[0]);bump=nodes.new('ShaderNodeBump');bump.location=(-200,-160);bump.inputs['Strength'].default_value=.38 if wet else .15;bump.inputs['Distance'].default_value=.00019 if wet else .000055;link(noise.outputs[0],bump.inputs['Height']);link(bump.outputs[0],b.inputs['Normal'])
 r=nodes.new('ShaderNodeMapRange');r.location=(-220,220);r.inputs[1].default_value=.22;r.inputs[2].default_value=.78;r.inputs[3].default_value=.055 if wet else .26;r.inputs[4].default_value=.28 if wet else .53;link(noise.outputs[0],r.inputs[0]);link(r.outputs[0],b.inputs['Roughness'])
 if wet:b.inputs['Coat Weight'].default_value=.54;b.inputs['Coat Roughness'].default_value=.10
 if wood:
  ramp=nodes.new('ShaderNodeValToRGB');ramp.location=(-200,450);ramp.color_ramp.elements[0].position=.21;ramp.color_ramp.elements[0].color=tuple(q*.32 for q in m.diffuse_color[:3])+(1,);ramp.color_ramp.elements[1].position=.72;ramp.color_ramp.elements[1].color=m.diffuse_color;link(noise.outputs[0],ramp.inputs[0]);link(ramp.outputs[0],b.inputs[0])
rig=bpy.data.collections.new('Light • midnight service');s.collection.children.link(rig)
def loc(p):return Vector(p)*.001
def lamp(n,p,power,col,rad,aim=None):
 l=bpy.data.lights.new(n,'AREA' if aim else 'POINT');l.energy=power;l.color=col;o=bpy.data.objects.new(n,l);rig.objects.link(o);o.location=loc(p)
 if aim:o.rotation_euler=(loc(aim)-o.location).to_track_quat('-Z','Y').to_euler();l.shape='DISK';l.size=rad*.001
 else:l.shadow_soft_size=rad*.001
 return o
warm=(1,.235,.045);cool=(.035,.51,1);scarlet=(1,.048,.026)
lamp('Softbox • dawn',(-180,-158,320),1.85,(1,.64,.45),240,(45,40,110));lamp('Softbox • right',(290,-42,285),2.38,(.34,.58,1),225,(55,85,130));lamp('Rim • violet',(100,290,275),2.15,(.32,.25,1),160,(60,90,140));lamp('Pool • left',(-133,145,115),1.02,(.025,.25,.69),142,(-104,80,0));lamp('Pool • right',(282,177,135),1.02,(.76,.05,.105),182,(214,121,0))
lamp('Menu glow',(33,9,158),.018,scarlet,20);lamp('Chochin • key',(25,17,76),.014,warm,10);lamp('Counter • task',(33,57,79),.023,(1,.4,.085),16);lamp('Counter • deep',(39,113,68),.019,warm,10);lamp('Vendor • ice',(88,29,41),.014,cool,12);lamp('Pool • tiles',(50,54,27),.005,warm,8);lamp('Gate • iris',(61,148,56),.025,(.08,.34,1),15);lamp('Rim • mint',(86,34,132),.019,cool,12);lamp('Moon • spill',(63,156,153),.04,(1,.16,.055),16);lamp('Right • lantern',(80,117,94),.014,scarlet,9)
for y,col in [(27,(.28,.55,1)),(84,(.18,.66,.78)),(153,(.36,.34,1))]:lamp('Skylight '+str(y),(57.5,y,216),.047,col,23,(57,y,55))
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=64;s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL';s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.045;s.cycles.max_bounces=5;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=3;s.cycles.sample_clamp_indirect=4;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.resolution_percentage=100;s.render.resolution_x=1600;s.render.resolution_y=1200;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=.35
ng=bpy.data.node_groups.new('Rain • halation','CompositorNodeTree');s.compositing_node_group=ng;ng.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor');rl=ng.nodes.new('CompositorNodeRLayers');glow=ng.nodes.new('CompositorNodeGlare');glow.inputs['Type'].default_value='Fog Glow';glow.inputs['Quality'].default_value='High';glow.inputs['Threshold'].default_value=1.05;glow.inputs['Strength'].default_value=.52;glow.inputs['Size'].default_value=.45;out=ng.nodes.new('NodeGroupOutput');rl.location=(-360,60);out.location=(300,60);ng.links.new(rl.outputs['Image'],glow.inputs[0]);ng.links.new(glow.outputs[0],out.inputs[0])
def cam(n,p,at,lens,ortho=None):
 data=bpy.data.cameras.new(n);o=bpy.data.objects.new(n,data);rig.objects.link(o);o.location=loc(p);o.rotation_euler=(loc(at)-o.location).to_track_quat('-Z','Y').to_euler();data.lens=lens;data.clip_start=.001;data.clip_end=10
 if ortho:data.type='ORTHO';data.ortho_scale=ortho*.001
 return o
s.camera=cam('Cover',(211,-536,172),(72,59,108),57)
cam('Front',(57.5,-373,112.5),(57.5,75,112.5),54)
cam('Quarter',(521,-371,265),(57.5,92.5,106),60)
cam('Plan',(58,-47,578),(57.5,90,100),60,302)
cam('Exploded',(295,-665,410),(58,87,137),60,563)
cam('Broth',(88,-66,79),(33,57,53),46)
cam('Lane',(61,-113,86),(54,70,87),30)
# Front opening has a concealed switch-on beat in the orbit camera shot.
for key in ['Menu glow','Chochin • key','Counter • task','Counter • deep','Pool • tiles','Moon • spill']:
 l=bpy.data.lights[key];power=l.energy
 for f,factor in [(1,.11),(20,.11),(23,1),(25,.47),(29,1),(145,1)]:l.energy=power*factor;l.keyframe_insert('energy',frame=f)
for key in ['hot','amber','paper']:
 mt=M[key];socket=next(i for i in mt.node_tree.nodes if i.type=='BSDF_PRINCIPLED').inputs['Emission Strength'];power=socket.default_value
 for f,factor in [(1,.02),(20,.02),(23,1),(25,.38),(29,1),(145,1)]:socket.default_value=power*factor;socket.keyframe_insert('default_value',frame=f)
s.render.fps=24;s.frame_start=1;s.frame_end=144
movie=cam('Orbit',(57,-380,122),(57,50,110),55)
for f in range(1,146):
 u=(f-1)/144;a=math.radians(-23+43*(.5-.5*cos(pi*u)));r=546-83*sin(pi*u)**2;movie.location=loc((57.5+r*sin(a),72-r*cos(a),164-48*sin(pi*u)));movie.rotation_euler=(loc((57.5+42*sin(a),54,109))-movie.location).to_track_quat('-Z','Y').to_euler();movie.keyframe_insert('location',frame=f);movie.keyframe_insert('rotation_euler',frame=f)
s.frame_set(72);s.render.filepath='//renders/cover.png'
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  space=area.spaces.active;space.region_3d.view_perspective='CAMERA';space.clip_start=.001;space.overlay.show_overlays=False;space.shading.color_type='MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'scene.blend' if 'publish' in sys.argv else W/'look.blend'))
