# Lighting refinement, applied to the editable file before rendering
import bpy,math
from mathutils import Vector
s=bpy.context.scene;O=bpy.data.objects
for o in s.objects:
    if o.type=='LIGHT':
        o.data.energy*=dict(Silk=.48,Strip=.37,Bounce=.49,Grazing=.52)[o.name.split(' ')[0]]
        if o.name.startswith('Strip'):o.location.x=-.09;o.location.y=.34;o.location.z=.22;o.rotation_euler=(Vector((0,0,.047))-o.location).to_track_quat('-Z','Y').to_euler()
    if o.type=='CAMERA' and o.name[0] in 'ABD':
        k=o.name[0];o.location.z-={'A':.012,'B':.012,'D':.011}[k];o.data.lens={'A':76,'B':70,'D':75}[k]
s.world.node_tree.nodes.get('Background').inputs[1].default_value=.12
M=bpy.data.materials
m=M['12 · Optical PMMA'];next(n for n in m.node_tree.nodes if n.type=='MIX_SHADER').inputs[0].default_value=.008
m=M['13 · Basalt'];r=next(n for n in m.node_tree.nodes if n.type=='VALTORGB');r.color_ramp.elements[0].color=(.011,.021,.022,1);r.color_ramp.elements[1].color=(.025,.043,.043,1);next(n for n in m.node_tree.nodes if n.type=='BUMP').inputs['Strength'].default_value=.17
m=M['11 · Dune quartz'];t=m.node_tree;r=next(n for n in t.nodes if n.type=='VALTORGB');r.color_ramp.elements[0].color=(.24,.136,.052,1);r.color_ramp.elements[1].color=(.86,.675,.4,1);p=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');g=t.nodes.new('ShaderNodeNewGeometry');dot=t.nodes.new('ShaderNodeVectorMath');dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=(-.78,-.48,.48);g.location=(-935,-460);dot.location=(-645,-410);t.links.new(g.outputs['Normal'],dot.inputs[0]);ramp=t.nodes.new('ShaderNodeMapRange');ramp.location=(-420,-437);ramp.inputs[1].default_value=-.15;ramp.inputs[2].default_value=.96;ramp.inputs[3].default_value=.275;ramp.inputs[4].default_value=1.23;t.links.new(dot.outputs['Value'],ramp.inputs[0]);mix=t.nodes.new('ShaderNodeVectorMath');mix.operation='SCALE';t.links.new(r.outputs[0],mix.inputs[0]);t.links.new(ramp.outputs[0],mix.inputs['Scale']);mix.location=(-76,340);t.links.new(mix.outputs[0],p.inputs['Base Color']);p.location.x+=180
s.view_settings.look='AgX - High Contrast'
