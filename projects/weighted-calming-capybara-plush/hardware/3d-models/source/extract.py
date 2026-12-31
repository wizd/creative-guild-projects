import bpy,json
from pathlib import Path
m=bpy.data.objects['PlushBody'].data
uv=m.uv_layers.active.data
Path('work/map.json').write_text(json.dumps(dict(v=[list(v.co) for v in m.vertices],f=[[(m.loops[i].vertex_index,*uv[i].uv) for i in p.loop_indices] for p in m.polygons])))
