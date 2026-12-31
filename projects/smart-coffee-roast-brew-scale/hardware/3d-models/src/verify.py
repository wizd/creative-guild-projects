"""Reference fit study, GLB preview and plate layouts. Run with the deliverable root as argument."""
import sys,json,itertools,math
from pathlib import Path
import numpy as np
import trimesh as tm
import cadquery as cq
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import slab,disc,posts,pattern,dims,panel,port,marks
root=Path(sys.argv[1]); p=json.loads((root/'src/params.json').read_text())
w,d,h,a,k,l,t,top,F,C,A,H=dims(p)

def read(name,folder='parts'):
    part=cq.importers.importStep(str(root/folder/(name+'.step'))).val()
    assert part.isValid() and len(part.Solids())==1,name
    return part

parts={n:read(n) for n in ('chassis','bridge','ripple','lens','stopper')}
shades={'chassis':'#bc9c7d','bridge':'#5e5752','ripple':'#34302e','lens':'#11151a','stopper':'#594539',
        'beam':'#b4b8be','board':'#346a61','battery':'#8c939a','usb':'#afb8c1','oled':'#243342','timer':'#cb864b','tare':'#cb864b'}
# Conservative load-cell bounding block with threaded locations simplified to through bores.
x=p['beam_L']/2; y=p['beam_y']; z=p['floor']+p['foot_gap']; b=p['beam_W']; Z=z+p['beam_H']
cell=slab(2*x,b,z,Z,0,y)
for v in pattern(p):
    for s in (-1,1): cell=cell.cut(disc(4.,z-1,Z+1,s*v,y))
board=slab(p['pcb_w'],p['pcb_d'],p['pcb_z'],p['pcb_z']+p['pcb_t'],p['pcb_right']-p['pcb_w']/2,p['pcb_front']+p['pcb_d']/2)
for u,v in posts(p): board=board.cut(disc(2.3,0,h,u,v))
cz=p['pcb_z']+p['pcb_t']+p['port_h']/2
usb=port(p,slab(p['port_h'],p['port_w'],-p['port_face']-7.5,-p['port_face'],r=1.4))
czb=p['floor']+.4
pack=slab(p['pack_w'],p['pack_d'],czb,czb+p['pack_h'],p['pack_x'],p['pack_y'],1.)
oled=panel(p,slab(p['oled_w'],p['oled_h'],-p['inset']-.15-p['oled_t'],-p['inset']-.15))
ref={'beam':cell,'board':board,'battery':pack,'usb':usb,'oled':oled}
for s,n in [(-1,'timer'),(1,'tare')]: ref[n]=panel(p,disc(12,-p['inset']-.15,-p['inset']-.05,s*p['pad_x']))
refs={n:q.val() for n,q in ref.items()}; models={**parts,**refs}

def box(q):
    bound=q.BoundingBox();return np.round([[bound.xmin,bound.ymin,bound.zmin],[bound.xmax,bound.ymax,bound.zmax]],5).tolist()

def pair(q,r):
    gap=q.distance(r)
    volume=sum(s.Volume() for s in q.intersect(r).Solids()) if gap<1e-5 else 0.
    return dict(gap_mm=round(gap,5),common_mm3=round(volume,6))

result={'bounds_mm':{n:box(q) for n,q in models.items()},'nominal':{},'travel':{}}
for i,j in itertools.combinations(models,2):
    g=pair(models[i],models[j]);result['nominal'][i+' / '+j]=g
    if g['gap_mm']<.31:print(i,j,g,flush=True)
# Bound straight downward travel incl. ±0.25 mm lateral registration variation; the cell itself is not rigidly translated.
for dz in (0.,-.5):
    for dx,dy in ((0.,0.),(.25,.25),(-.25,-.25),(.25,-.25),(-.25,.25)):
        q=parts['ripple'].translate((dx,dy,dz)); r=parts['bridge'].translate((0,0,dz))
        moves={'sleeve_to_base':q.distance(parts['chassis']),'sleeve_to_plug':q.distance(parts['stopper']),
               'bridge_to_base':r.distance(parts['chassis']),'bridge_to_board':r.distance(refs['board']),
               'bridge_to_beam_except_land':top-p['al']+dz-Z,'beam_to_floor_except_land':z+dz-p['floor']}
        result['travel'][str((dx,dy,dz))]={n:round(v,5) for n,v in moves.items()}
for n in ('matrix','core'):
    q=read(n,'tooling');result['bounds_mm'][n]=box(q)
result['travel_min_mm']={n:min(row[n] for row in result['travel'].values()) for n in moves}
print('gaps',result['travel_min_mm']); (root/'checks/fit.json').write_text(json.dumps(result,indent=2))
assert max(row['common_mm3'] for row in result['nominal'].values())<1e-5
assert min(result['travel_min_mm'].values())>0
# Write both the designed parts and simplified envelope solids to a tagged STEP assembly.
assembly=cq.Assembly(name='BrewFlow')
for n,q in models.items():
    col=bytes.fromhex(shades[n][1:]);assembly.add(q,name=('REF_' if n in refs else '')+n,color=cq.Color(*[c/255 for c in col]))
assembly.export(str(root/'assembly.step'))
# Web model in metres with Z-up to Y-up change. Preserve the original CAD assembly file too.
scene=tm.load_scene(root/'checks/raw.glb'); rotate=tm.transformations.rotation_matrix(-math.pi/2,[1,0,0])
def mesh(shape):
    v,f=shape.tessellate(.025,.12);return tm.Trimesh([i.toTuple() for i in v],f)
def add(n,m,color,rough=.5,metal=0.):
    m.apply_transform(rotate);m.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=n,baseColorFactor=[*bytes.fromhex(color[1:]),255],metallicFactor=metal,roughnessFactor=rough));scene.add_geometry(m,geom_name=n,node_name=n)
for n,m in scene.geometry.items():
    m.visual.material.baseColorFactor=[*bytes.fromhex(shades[n][1:]),255];m.visual.material.roughnessFactor={'chassis':.37,'lens':.16,'ripple':.7}.get(n,.48)
for n,q in refs.items(): add(n,mesh(q),shades[n])
u=p['lens_t']-p['inset']; art=panel(p,marks(p).intersect(slab(p['lens_w'],p['lens_h'],u-1,u-.01)))
add('ink',mesh(art.val()),'#f0d4af')
for s in (-1,1):
    for x in pattern(p):
        head=cq.Workplane('XY').circle(4).workplane(offset=2).circle(2).loft().cut(cq.Workplane('XY').polygon(6,2.9).extrude(1.3))
        if s==1:head=head.rotate((0,0,0),(1,0,0),180)
        add('M4_'+str(s*x),mesh(head.translate((s*x,y,top-.3 if s==1 else .3)).val()),'#444343',.36,.5)
scene.apply_scale(.001);scene.export(root/'assembly.glb');print('web extent m',scene.extents)
# Independently place parts for single-material A1 prints. Keep the mixed set on a larger virtual sheet.
plate_layout={'rigid':{'chassis':(128,80),'bridge':(128,202)},'soft':{'ripple':(128,118),'stopper':(128,193)},'lens':{'lens':(128,128)},'matrix':{'matrix':(128,128)},'core':{'core':(128,128)},'all':{'chassis':(72,73),'bridge':(214,73),'ripple':(72,205),'lens':(214,178),'stopper':(215,219)}}
for name,layout in plate_layout.items():
    sh=tm.Scene();folder='tooling' if name in ['core','matrix'] else 'parts'
    for n,(cx,cy) in layout.items():
        m=tm.load_mesh(root/folder/(n+'.stl'));assert m.is_volume and m.body_count==1
        m.apply_translation([cx,cy,0]-np.array([*m.bounds.mean(axis=0)[:2],m.bounds[0,2]]));sh.add_geometry(m,geom_name=n,node_name=n)
    path=root/'parts.3mf' if name=='all' else root/'plates'/(name+'.3mf');sh.export(path)
    check=tm.load_scene(path);print(name,check.bounds);assert check.bounds.min()>-.001 and check.bounds.max()<=(300 if name=='all' else 256) and len(check.geometry)==len(layout)
    for m,n in itertools.combinations(check.geometry.values(),2):assert (np.maximum(m.bounds[0],n.bounds[0])-np.minimum(m.bounds[1],n.bounds[1])).max()>=3
