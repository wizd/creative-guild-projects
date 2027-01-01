# Free-standing product studio. Distances in mm. Blender scene unit = 0.001 m.
sc.render.engine='CYCLES';cy=sc.cycles;cy.device='CPU';cy.use_adaptive_sampling=True;cy.samples=128;cy.adaptive_threshold=.026;cy.adaptive_min_samples=8;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.denoising_input_passes='RGB_ALBEDO_NORMAL';cy.max_bounces=9;cy.transmission_bounces=7;cy.diffuse_bounces=3;cy.glossy_bounces=4;cy.sample_clamp_indirect=4;cy.caustics_reflective=False;cy.caustics_refractive=False
sc.render.resolution_percentage=100;sc.render.resolution_x=1920;sc.render.resolution_y=1440;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB';sc.render.filepath='//renders/hero.png';sc.render.film_transparent=False;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=.1
sc.world=bpy.data.worlds.new('Soft dome');sc.world.color=(.25,.265,.32)
def light(n,p,size,sy,power,col):
 a=bpy.data.lights.new(n,'AREA');a.shape='RECTANGLE';a.size=size;a.size_y=sy;a.energy=power;a.color=col;o=bpy.data.objects.new(n,a);cs[4].objects.link(o);o.location=p;o.rotation_euler=(Vector((0,0,8))-o.location).to_track_quat('-Z','Y').to_euler()
light('Key · silk',(-88,-65,160),100,125,455000,(1,.91,.79));light('Cool return',(130,-25,98),75,135,146000,(.71,.78,1));light('Upper edge',(-30,145,85),150,30,410000,(.85,.86,1))
floor=mat('19  Studio / periwinkle','737cae',.68);stage=mesh('Sweep',[(-900,-900,-.06),(900,-900,-.06),(900,900,-.06),(-900,900,-.06)],[(0,1,2,3)],floor,4)
exec((src/'views.py').read_text());setup('hero');bpy.context.view_layer.update()
for screen0 in bpy.data.screens:
 for area in screen0.areas:
  if area.type=='VIEW_3D':
   sp=area.spaces.active;sp.clip_start=.05;sp.clip_end=4000;sp.region_3d.view_distance=173;sp.region_3d.view_location=(0,0,10);sp.region_3d.view_rotation=sc.camera.matrix_world.to_quaternion();sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL';sp.shading.light='STUDIO'
for o in sc.objects:o.select_set(False)
for x in [bpy.data.meshes,bpy.data.materials,bpy.data.images]:
 for m in list(x):
  if m.users==0:x.remove(m)
for p in ['build.py','graphics.py','studio.py','views.py','connections.md']:
 t=bpy.data.texts.new(p);t.write((src/p).read_text())
save(out/'scene.blend')
