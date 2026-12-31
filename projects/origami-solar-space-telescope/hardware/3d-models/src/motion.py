"""Append two local Y-axis rotation tracks to the standard glTF 2.0 binary."""
from pathlib import Path
import json,math,struct
file=Path('output/model.glb');data=file.read_bytes()
size=struct.unpack_from('<I',data,12)[0];doc=json.loads(data[20:20+size]);buf=bytearray(data[28+size:]);assert not doc.get('animations') and len(buf)==doc['buffers'][0]['byteLength']
def track(vals,kind):
    n=len(vals);stride=len(vals[0]);start=len(buf);buf.extend(struct.pack('<%df'%(stride*n),*(v for a in vals for v in a)))
    desc=dict(bufferView=len(doc['bufferViews']),componentType=5126,count=n,type=kind)
    if kind=='SCALAR':desc.update(min=[vals[0][0]],max=[vals[-1][0]])
    doc['bufferViews'].append(dict(buffer=0,byteOffset=start,byteLength=len(buf)-start));doc['accessors'].append(desc);return len(doc['accessors'])-1
anim={'name':'OrigamiScope | Fold and deploy 12 deg','channels':[],'samplers':[]}
times=track([[i/20] for i in range(121)],'SCALAR')
for j,(idx,node) in enumerate((i,n) for i,n in enumerate(doc['nodes']) if n['name'].startswith('Fold ')):
    assert len(node['children'])==5 and sum(doc['nodes'][c]['name'].startswith('P9.') for c in node['children'])==3
    quats=[]
    for i in range(121):
        t=i/20-.25*j;v=max(0,min(1,(t-.35)/1.5,(5.35-t)/2));angle=-math.radians(12)*(1-math.cos(math.pi*v))/2
        quats.append([0,math.sin(angle/2),0,math.cos(angle/2)])
    anim['samplers'].append(dict(input=times,output=track(quats,'VEC4'),interpolation='LINEAR'));anim['channels'].append(dict(sampler=j,target=dict(node=idx,path='rotation')))
assert len(anim['channels'])==2
doc['animations']=[anim];doc['buffers'][0]['byteLength']=len(buf);doc['asset']['copyright']='Copyright 2026 Creative Guild Contributors | MIT'
text=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode();text+=b' '*(-len(text)%4)
file.write_bytes(struct.pack('<4s4I',b'glTF',2,len(buf)+len(text)+28,len(text),0x4E4F534A)+text+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
