# MIT | Creative Guild Contributors 2026. Open 01_form.blend before running.
import bpy,sys,math,os,json,bmesh
from pathlib import Path
from mathutils import Vector as V
from math import radians,sin,cos,pi
out=Path(__file__).resolve().parents[1];work=out.parent/'work';s=bpy.context.scene;studio=next(c for c in bpy.data.collections if c.name.startswith('07'))
R=s.render;cy=s.cycles;R.engine='CYCLES';cy.device='CPU';cy.samples=128;cy.use_denoising=True;cy.denoiser='OPENIMAGEDENOISE';cy.denoising_input_passes='RGB_ALBEDO_NORMAL';cy.use_adaptive_sampling=True;cy.adaptive_threshold=.024;cy.max_bounces=6;cy.glossy_bounces=4;cy.diffuse_bounces=2;cy.sample_clamp_indirect=5;cy.use_animated_seed=False
R.resolution_x=1920;R.resolution_y=1440;R.resolution_percentage=100;R.image_settings.file_format='PNG';R.image_settings.color_mode='RGB';R.image_settings.compression=18;R.use_persistent_data=True;R.filepath='//renders/helixwave.png'
s.view_settings.look='AgX - Medium High Contrast';s.view_settings.exposure=-.48
s.world.use_nodes=True;sky=next(n for n in s.world.node_tree.nodes if n.type=='BACKGROUND');sky.inputs[0].default_value=(.51,.62,.77,1);sky.inputs[1].default_value=.34
# Convert original wordmark to a portable mesh, keeping typography in source.
for o in list(s.objects):
    if o.type=='FONT':
        with bpy.context.temp_override(active_object=o,object=o,selected_objects=[o],selected_editable_objects=[o]):
            o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target='MESH');bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);o.select_set(False)
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0000005);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free();o.data.update()
def put(name,data,point):
    o=bpy.data.objects.new(name,data);studio.objects.link(o);o.location=V(point)*.001;return o
def aim(o,focus):o.rotation_euler=(V(focus)*.001-o.location).to_track_quat('-Z','Y').to_euler()
def cam(name,az,el,focus,width,lens=88):
    a,e=radians(az),radians(el);pos=V(focus)+V((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))*width*lens/36
    d=bpy.data.cameras.new(name);d.lens=lens;d.clip_start=.005;d.clip_end=6;o=put(name,d,pos);aim(o,focus);return o
s.camera=cam('A   |   Meridian',32,15,(3,0,79),314,85)
cam('B   |   Ripple',-35,18,(0,0,128),211,105)
cam('C   |   Drive',67,11,(71,0,91),202,98)
cam('D   |   Loop',26,12,(4,0,80),309,91)
def light(name,pos,target,w,h,power,rgb):
    d=bpy.data.lights.new(name,'AREA');d.shape='RECTANGLE';d.energy=power;d.size=w*.001;d.size_y=h*.001;d.color=rgb;o=put(name,d,pos);aim(o,target)
light('01   |   Silk',(-190,-205,340),(0,0,102),270,185,3.25,(1,.86,.71))
light('02   |   Strip',(237,-83,183),(18,0,86),85,255,2.1,(.74,.87,1))
light('03   |   Rim',(-105,138,270),(0,0,115),250,65,4,(.79,.91,1))
light('04   |   Soft return',(5,-310,76),(0,0,70),185,75,.78,(1,.9,.75))
# Continuous slate tabletop with a broad blue-grey falloff.
me=bpy.data.meshes.new('Slate');me.from_pydata([(-4,-4,0),(4,-4,0),(4,4,0),(-4,4,0)],[],[(0,1,2,3)]);o=put('Stage',me,(0,0,0));m=bpy.data.materials.new('Slate | satin');o.data.materials.append(m);p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');p.inputs['Base Color'].default_value=(.047,.066,.091,1);p.inputs['Roughness'].default_value=.37;p.inputs['Metallic'].default_value=.15
nodes=m.node_tree.nodes;links=m.node_tree.links;geo=nodes.new('ShaderNodeNewGeometry');dist=nodes.new('ShaderNodeVectorMath');dist.operation='DISTANCE';dist.inputs[1].default_value=(-.27,.54,0);links.new(geo.outputs['Position'],dist.inputs[0]);ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.123,.185,.27,1);ramp.color_ramp.elements[1].position=.72;ramp.color_ramp.elements[1].color=(0,0,0,1);ramp.color_ramp.interpolation='EASE';links.new(dist.outputs['Value'],ramp.inputs[0]);links.new(ramp.outputs[0],p.inputs['Emission Color']);p.inputs['Emission Strength'].default_value=.72
s.frame_set(1);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.clip_start=.001;sp.clip_end=10;sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_distance=.31;sp.region_3d.view_location=(0,0,.085);sp.shading.color_type='MATERIAL';sp.overlay.show_overlays=False
bpy.ops.wm.save_as_mainfile(filepath=str(work/'02_studio.blend'))
