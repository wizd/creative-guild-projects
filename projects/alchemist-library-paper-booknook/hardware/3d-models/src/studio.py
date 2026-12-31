"""Call from Blender after model export. The environment is scene dressing only."""
from pathlib import Path
exec(compile((Path(__file__).with_name('model.py')).read_text(),'model.py','exec'))
import random
random.seed(43)
scene.render.engine='CYCLES';scene.cycles.samples=8;scene.cycles.max_bounces=3;scene.cycles.use_denoising=True
scene.render.image_settings.file_format='PNG';scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Twilight');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.1,.12,.17,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.47
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
def point(ob,to):ob.rotation_euler=(Vector(to)-ob.location).to_track_quat('-Z','Y').to_euler()
def lamp(pos,to,power,size,color,kind='AREA'):
    data=bpy.data.lights.new('Studio',kind);data.energy=power;data.color=color
    if kind=='AREA':data.shape='DISK';data.size=size
    else:data.shadow_soft_size=size
    ob=bpy.data.objects.new('Studio',data);scene.collection.objects.link(ob);ob.location=pos;point(ob,to);return ob
lamp((-.21,-.34,.32),(0,-.055,.1),2.45,.24,(1,.76,.5))
lamp((.3,-.105,.24),(.045,0,.076),1.85,.23,(.66,.88,1))
lamp((-.104,.13,.255),(0,.0,.103),2.2,.15,(1,.58,.26))
lamp((0,-.32,.1),(0,0,.1),.87,.22,(1,.85,.64))
lamp((.001,-.056,.112),(0,0,.1),.021,.019,(1,.60,.23),'POINT')
lamp((-.014,-.019,.088),(0,0,.1),.021,.018,(1,.59,.22),'POINT')
lamp((0,.012,.118),(0,0,.1),.017,.016,(1,.54,.18),'POINT')
def cube(name,pos,dim,mat,bev=.0005):
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos);o=bpy.context.object;o.dimensions=dim;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.name=name;o.data.materials.append(mat)
    if bev:mod=o.modifiers.new('Edge','BEVEL');mod.width=bev;mod.segments=3
    return o
walnut,shader=material('Oiled walnut',(.12,.047,.023));nt=walnut.node_tree;nodes=nt.nodes
coord=nodes.new('ShaderNodeTexCoord');scale=nodes.new('ShaderNodeVectorMath');scale.operation='MULTIPLY';scale.inputs[1].default_value=(2,74,2);nt.links.new(coord.outputs['Generated'],scale.inputs[0]);noise=nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=5;nt.links.new(scale.outputs[0],noise.inputs[0]);ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.027,.009,.012,1);ramp.color_ramp.elements[1].color=(.24,.103,.038,1);nt.links.new(noise.outputs[0],ramp.inputs[0]);nt.links.new(ramp.outputs[0],shader.inputs[0])
cube('Desk',(0,0,-.0123),(2,1.1,.024),walnut)
wall=material('Dusk',(.017,.028,.043))[0];cube('Backdrop',(0,.22,.31),(2,.01,.8),wall)
props=[];gilt=material('Brass',(.64,.315,.075),.53)[0];page=material('Deckle',(.52,.32,.144))[0]
for s in (-1,1):
    x=.127 if s<0 else .105
    for j in range(6):
        w=random.uniform(.026,.049);h=random.uniform(.16,.265);d=.147;y=random.uniform(.035,.073);cx=(x+w/2)*s;x+=w+.002
        leath=material('Morocco',[(.073,.018,.016),(.095,.039,.021),(.015,.049,.044),(.048,.016,.019),(.024,.021,.037)][(j+s)%5])[0]
        props.append(cube('Leaves',(cx,y+.008,h/2),(w-.004,d-.016,h-.009),page))
        props.append(cube('Book',(cx,y-d/2+.0075,h/2),(w,.018,h),leath,.004))
        for u in [-1,1]:props.append(cube('Board',(cx+(w-.002)*u/2,y,h/2),(.002,d,h),leath))
        for f in [.06,.085,.27,.68,.81,.835,.94]:props.append(cube('Tooling',(cx,y-d/2-.0015,h*f),(w*.9,.0007,.0012 if f!=.27 else .0031),gilt))
        for f in [.145,.738]:props.append(cube('Tooling',(cx,y-d/2-.0017,h*f),(w*.45,.0007,.001),gilt))
camdata=bpy.data.cameras.new('Portrait');cam=bpy.data.objects.new('Portrait',camdata);scene.collection.objects.link(cam);scene.camera=cam

def shoot(name,pos,to,lens,w,h,focus=False):
    cam.location=pos;point(cam,to);camdata.lens=lens;camdata.clip_start=.003;camdata.dof.use_dof=focus;camdata.dof.focus_distance=(Vector((0,-.046,.097))-cam.location).length;camdata.dof.aperture_fstop=13
    scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.filepath=str(W/(name+'.png'));bpy.ops.render.render(write_still=True)
if mode=='test':
    scene.cycles.samples=4;shoot('test',(.127,-.66,.171),(.009,-.023,.096),72,800,600,True)
else:
    if mode!='rear':
        scene.cycles.samples=12;shoot('hero',(.127,-.66,.171),(.009,-.023,.096),72,1920,1440,True)
    for o in props:o.hide_render=True
    scene.cycles.samples=7
    if mode!='rear':
        shoot('front',(0,-.69,.1),(0,0,.0975),83,920,1200)
        shoot('side',(-.395,-.54,.255),(0,0,.095),76,1024,1024)
    bpy.data.objects['Backdrop'].location.y=-.18
    lamp((.21,.4,.26),(0,.1,.1),2,.24,(1,.77,.51))
    objects[8].location.y+=.095
    shoot('back',(.438,.54,.31),(0,.045,.093),65,1024,1024)
