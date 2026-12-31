# Independent export checks | MIT 2026 Creative Guild Contributors. Python + NumPy only.
import json,struct,sys,zipfile,xml.etree.ElementTree as ET,numpy as np,csv
from pathlib import Path
from collections import Counter
src=Path(__file__).resolve().parent;sys.path.insert(0,str(src));import sand
out=src.parent;report=json.load(open(out/'PRINT_CHECK.json'));z=zipfile.ZipFile(out/'model.3mf');assert z.testzip()==None;root=ET.fromstring(z.read('3D/3dmodel.model'));models=root.findall('.//{*}object');assert len(models)==len(root.findall('.//{*}item'))==len(report)==17;assert root.get('unit')=='millimeter'
for model,row in zip(models,report):
    v=np.array([[float(e.get(k)) for k in 'xyz'] for e in model.findall('.//{*}vertex')],dtype='f');idx=np.array([[int(e.get(k)) for k in ['v1','v2','v3']] for e in model.findall('.//{*}triangle')]);raw=(out/'stl'/row['file']).read_bytes();n=struct.unpack_from('<I',raw,80)[0];assert len(raw)==84+n*50 and n==len(idx)==row['triangles'];tri=np.ndarray((n,3,3),dtype='<f',buffer=raw,offset=96,strides=(50,12,4));assert np.array_equal(v[idx],tri)
    pts,f=np.unique(tri.reshape(-1,3),axis=0,return_inverse=True);f=f.reshape(-1,3);edges=Counter(zip(f.ravel(),np.roll(f,-1,axis=1).ravel()));assert all(n==1 and edges[(b,a)]==1 and a!=b for (a,b),n in edges.items());a,b,c=tri.astype('d').transpose(1,0,2);vol=(a*np.cross(b,c)).sum()/6;assert vol>0 and abs(vol/1000-row['volume_cm3'])<.001 and row['self_pairs']==0
    print(row['id'],len(f),round(vol*.001,4),'OK')
b=(out/'model.glb').read_bytes();magic,ver,size,jlen,jtag=struct.unpack_from('<4sIII4s',b,0);assert (magic,ver,size,jtag)==(b'glTF',2,len(b),b'JSON');g=json.loads(b[20:20+jlen]);base=28+jlen

def load(idx):
    a=g['accessors'][idx];v=g['bufferViews'][a['bufferView']];n={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']];assert a['componentType']==5126;return np.ndarray((a['count'],n),dtype='<f',buffer=b,offset=base+v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',4*n),4)).copy()
an=g['animations'][0];assert len(g['animations'])==1;ch={}
for c in an['channels']:
    sm=an['samplers'][c['sampler']];t=load(sm['input']).ravel();assert np.allclose(t,np.arange(145)/24);key=g['nodes'][c['target']['node']]['name'];ch[key]=load(sm['output']).reshape(145,-1);print(key,ch[key].shape)
w=ch['Spiral | growing furrow'];assert np.min(np.diff(w,axis=0))>-.0001 and np.max(w[0])<.001 and np.min(w[-1])>.999
orb=ch['Orb | 10 mm steel'].astype('d')*1000;rho=ch['02 · Rho'][:,0]*1000;quat=ch['01 · Theta'];q=np.unwrap(np.arctan2(quat[:,1],quat[:,3])*2);x=orb[:,0];y=-orb[:,2];xx,yy=np.array([sand.path(sand.timecurve(f)) for f in range(1,146)]).T;err=np.hypot(x-xx,y-yy);alignment=np.hypot(x-rho*np.cos(q),y-rho*np.sin(q));assert err.max()<.0001 and alignment.max()<.001 and np.allclose(orb[:,1],63.28);print('PATH ERROR',err.max(),'MAGNET XY ERROR',alignment.max(),'RHO',rho.min(),rho.max(),'turns',np.ptp(q)/(2*np.pi))
print('GLB',len(g['meshes']),len(g['materials']),len(g['nodes']),sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives']))
with open(out/'spiral.csv','w') as f:
    writer=csv.writer(f);writer.writerow(['sample','t_demo_s','rho_mm','theta_unwrapped_deg','x_mm','y_mm']);writer.writerows([[i,round(i/24,6),round(float(rho[i]),5),round(float(q[i]*180/np.pi),5),round(x[i],5),round(y[i],5)] for i in range(145)])
