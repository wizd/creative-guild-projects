# glTF transfer copy. Bake rotations at 24 Hz, keep the map packed and use PBR factors for studio procedurals.
import bpy,sys,os,json,struct,math
from pathlib import Path
D=Path(__file__).resolve().parent;OUT=D.parent;s=bpy.context.scene;s.frame_set(1)
for o in list(s.objects):
 if o.type not in {'MESH','EMPTY'} or o.name=='Backdrop':bpy.data.objects.remove(o,do_unlink=True);continue
 # Same closed nominal solids as in the print kit
 o.modifiers.clear()
for m in bpy.data.materials:
 if m.name in {'Sun','Nut','Pearl','Slate'}:
  tree=m.node_tree;node=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
  for k in ('Base Color','Normal'):
   for l in list(node.inputs[k].links):tree.links.remove(l)
  if m.name=='Nut':node.inputs[0].default_value=(.182,.043,.012,1)
p=OUT/'model.glb'
bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',export_animations=True,export_animation_mode='SCENE',export_force_sampling=True,export_anim_slide_to_zero=True,export_frame_range=True,export_frame_step=1,export_anim_scene_split_object=False,export_optimize_animation_size=True,export_cameras=False,export_lights=False,export_extras=True,export_yup=True)
b=p.read_bytes();jlen=struct.unpack_from('<I',b,12)[0];g=json.loads(b[20:20+jlen]);offset=28+jlen
print('SUMMARY',len(g['meshes']),len(g['materials']),len(g['images']),len(g['animations']));assert len(g['animations'])==1
import numpy as np
def data(i,n):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.frombuffer(b,dtype='<f4',count=n*a['count'],offset=offset+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape((-1,n))
results={}
for x in g['animations'][0]['channels']:
 if x['target']['path']!='rotation':continue
 k=g['animations'][0]['samplers'][x['sampler']];t=data(k['input'],1);q=data(k['output'],4);name=g['nodes'][x['target']['node']]['name'];angle=np.unwrap(np.arctan2(q[:,1],q[:,3])*2);rev=(angle[-1]-angle[0])/math.tau
 if abs(rev)>.1:results[name]=[round(float(t[0,0]),4),round(float(t[-1,0]),4),len(t),round(float(rev),4)]
print('Turns',results);assert len(results)==8 and all(v[0]==0 and v[1]==6 and abs(float(n.split()[-1])-v[3])<.001 for n,v in results.items());(OUT.parent/'work'/'motion.json').write_text(json.dumps(results,indent=2))
