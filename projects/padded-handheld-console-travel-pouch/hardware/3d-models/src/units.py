"""Correct mm-coordinate Blender pressure exports for standard glTF viewers."""
import json,struct,shutil
from pathlib import Path
for k in 'SML':
    path=Path('qa',k,'model_inflated.glb');b=path.read_bytes();n,flag=struct.unpack('<II',b[12:20]);doc=json.loads(b[20:20+n]);nodes=doc['nodes']
    if not any(nd.get('name')=='mm to metres' for nd in nodes):
        scene=doc['scenes'][0];nodes.append({'name':'mm to metres','children':scene['nodes'],'scale':[.001]*3});scene['nodes']=[len(nodes)-1];text=json.dumps(doc,separators=(',',':')).encode();text+=b' '*(-len(text)%4);path.write_bytes(b[:8]+struct.pack('<III',len(b)+len(text)-n,len(text),flag)+text+b[20+n:])
shutil.copy('qa/M/model_inflated.glb','model_inflated.glb')
