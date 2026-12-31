# MIT | Creative Guild Contributors 2026. Run from 02_studio.blend
import bpy,json,math,struct,sys,csv
from mathutils import Vector
from pathlib import Path
out=Path(__file__).resolve().parents[1];work=out.parent/'work';s=bpy.context.scene
s.frame_set(1);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
objects=[o for o in s.objects if o.type in ('EMPTY','MESH') and o.name!='Stage'];mesh=[o for o in objects if o.type=='MESH']
with (out/'assembly.csv').open('w',encoding='utf-8-sig') as f:
    writer=csv.writer(f);writer.writerow(['object','motion_parent','triangles','X_mm','Y_mm','Z_mm','materials'])
    for o in sorted(mesh,key=lambda v:v.name):
        o.data.calc_loop_triangles();pts=[o.matrix_world@v.co for v in o.data.vertices];writer.writerow([o.name,o.parent.name if o.parent else 'fixed',len(o.data.loop_triangles),*[round((max(v[j] for v in pts)-min(v[j] for v in pts))*1000,4) for j in range(3)],' / '.join(m.name for m in o.data.materials)])
# Evaluate every output angle and the duplicate endpoint, including the 2.5 degree seam.
import numpy as np
lo=np.array([1.]*3);hi=-lo;rot=[];static=[]
for o in mesh:
    xyz=np.empty(len(o.data.vertices)*3,dtype='f');o.data.vertices.foreach_get('co',xyz);xyz=xyz.reshape(-1,3);world=np.array(o.matrix_world);xyz=xyz@world[:3,:3].T+world[:3,3];xyz*=1000
    if o.parent:rot.append((o.name,xyz,o.parent.location.z*1000))
    else:static.append(xyz)
xyz=np.concatenate(static);lo=np.minimum(lo,xyz.min(0));hi=np.maximum(hi,xyz.max(0));radius=0
for name,p,z in rot:
    r=np.hypot(p[:,1],p[:,2]-z).max();lo=np.minimum(lo,[p[:,0].min(),-r,z-r]);hi=np.maximum(hi,[p[:,0].max(),r,z+r]);
    if name.startswith('Vane'):radius=max(radius,r)
angles=[]
for i in range(1,146):
    s.frame_set(i);angles.append([o.rotation_euler.x for o in objects if o.type=='EMPTY'])
assert np.allclose(np.diff(angles,axis=0),math.radians(2.5),atol=2e-6)
print('Sweep',lo,hi,hi-lo,radius);(work/'motion.json').write_text(json.dumps(dict(lo=lo.tolist(),hi=hi.tolist(),envelope=(hi-lo).tolist(),radius=float(radius),steps=144)))
s.frame_set(1);bpy.ops.object.select_all(action='DESELECT');s.frame_end=145
for o in objects:o.select_set(True)
bpy.context.view_layer.objects.active=mesh[0]
bpy.ops.export_scene.gltf(filepath=str(out/'model.glb'),export_format='GLB',use_selection=True,export_extras=True,export_animations=True,export_animation_mode='SCENE',export_frame_range=True,export_force_sampling=True,export_optimize_animation_size=False,export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
s.frame_end=144;bpy.ops.object.select_all(action='DESELECT');s.frame_set(23);bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'))
blob=(out/'model.glb').read_bytes();magic,ver,total,l,tag=struct.unpack_from('<4sIIII',blob);assert total==len(blob) and magic==b'glTF' and ver==2
j=json.loads(blob[20:20+l]);buf=blob[28+l:];print(len(j['nodes']),len(j['meshes']),len(j['materials']),len(j['animations']));results=[]
def array(idx,width):
    a=j['accessors'][idx];v=j['bufferViews'][a['bufferView']];return np.frombuffer(buf,'<f4',count=width*a['count'],offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,width)
# Some web viewers start just the first action. Merge both rigid channels on one zero-based timeline.
buf=bytearray(buf);clip={'name':'HelixWave | one revolution','samplers':[],'channels':[]};seen=set()
for anim in j['animations']:
    base=len(clip['samplers']);clip['samplers'].extend(anim['samplers'])
    for sam in anim['samplers']:
        i=sam['input']
        if i in seen:continue
        seen.add(i);t=array(i,1);assert len(t)==145 and abs(t[-1,0]-t[0,0]-6)<1.e-5;t[:,0]=np.arange(145)/24;j['accessors'][i].update(min=[0.],max=[6.])
    for ch in anim['channels']:ch['sampler']+=base;clip['channels'].append(ch)
j['animations']=[clip];meta=json.dumps(j,ensure_ascii=False,separators=(',',':')).encode();meta+=b' '*(-len(meta)%4)
(out/'model.glb').write_bytes(struct.pack('<4sIIII',magic,ver,28+len(meta)+len(buf),len(meta),tag)+meta+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
blob=(out/'model.glb').read_bytes();l=struct.unpack_from('<I',blob,12)[0];j=json.loads(blob[20:20+l]);buf=blob[28+l:]
for anim in j['animations']:
    for ch in anim['channels']:
        if ch['target']['path']!='rotation':continue
        sampler=anim['samplers'][ch['sampler']];t=array(sampler['input'],1);q=array(sampler['output'],4).astype(float);q/=np.linalg.norm(q,axis=1,keepdims=True);delta=2*np.degrees(np.arccos(np.clip(abs((q[1:]*q[:-1]).sum(1)),0,1)))
        if delta.max()<.01:continue
        name=j['nodes'][ch['target']['node']]['name'];print(name,t.min(),t.max(),len(q),delta.min(),delta.max(),abs(q[-1]@q[0]));assert abs(q[-1]@q[0])>.999999 and abs(t.max()-6)<1.e-5 and np.allclose(delta,2.5,atol=.001);results.append(name)
assert len(results)==2
(work/'gltf.json').write_text(json.dumps(dict(animated=results,meshes=len(j['meshes']),materials=len(j['materials']),clips=len(j['animations']),triangles=sum(j['accessors'][p['indices']]['count']//3 for m in j['meshes'] for p in m['primitives']))))
