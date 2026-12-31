"""Finish pockets, pack build plates and save an assembled STEP. Usage: cadpython -I publish.py BUILD OUTPUT"""
from pathlib import Path
import json,sys,shutil,math,csv
import trimesh as tm,numpy as np,cadquery as cq
from PIL import Image,ImageDraw
R=Path(sys.argv[1]);O=Path(sys.argv[2]);D=json.loads((R/'result.json').read_text());P=D['params']
for d in ['src','renders','plates','checks','parts']:(O/d).mkdir(exist_ok=True,parents=True)
for name,to in [('result.json','checks/geometry.json'),('motion.json','checks/motion.json'),('sheet.png','renders/sheet.png'),('params.json','src/params.json')]:
    if (R/name).exists():shutil.copyfile(R/name,O/to)
shutil.copytree(R/'parts',O/'parts',dirs_exist_ok=True)
for name in ['model.py','publish.py','test_motion.py','studio.py','rebuild.py','guide.py','requirements.txt']:
    path=Path(__file__).with_name(name)
    if path.exists() and path.resolve()!=(O/'src'/name).resolve():shutil.copyfile(path,O/'src'/name)
raw=tm.load(R/'assembly.glb');painted=tm.Scene();ass=cq.Assembly(name='Split_03')
cream='FFF1CB';orange='FF762E';blue='557B77'
for key,m in raw.geometry.items():
    col=D['parts'][key]['color'][1:];v=m.triangles_center[:,[0,2,1]].copy();v[:,1]*=-1;norm=m.face_normals[:,[0,2,1]].copy();norm[:,1]*=-1
    groups=np.full(len(m.faces),col,dtype='U6')
    if 'leaf' in key:
        # Perpendicular distance to the card midplane selects the actual cut floors on both sides.
        vec=norm[np.argmax(m.area_faces)];val=np.dot(v,vec);mid=(val.max()+val.min())/2
        same=(abs(norm@vec)>.9999)&(abs(abs(val-mid)-(P['leaf_t']/2-P['print_depth']))<.001)
        assert same.sum()>3,key
        groups[same]=cream
    if key=='fascia':
        use=(abs(v[:,1]-P['paint'])<.001)&(norm[:,1]<-.999)
        groups[use]=cream;groups[use&(v[:,2]>65)&(abs(((v[:,0]-P['first']+25)%50)-25)<3)]=orange
        groups[use&(v[:,0]>83)&(v[:,0]<86)&(v[:,2]<18)]=orange
    if 'index' in key:
        r=np.hypot(v[:,1]-P['axis_y'],v[:,2]-P['axis_z']);groups[(r>24)&(abs(norm[:,0])<.2)]='C98B41'
    for c in sorted(set(groups)):
        mm=m.submesh([np.where(groups==c)[0]],append=True,repair=False);name=key if c==col else key+'_paint_'+c
        mm=tm.Trimesh(mm.triangles.reshape(-1,3),np.arange(len(mm.faces)*3).reshape(-1,3),process=False)
        mm.visual=tm.visual.TextureVisuals(material=tm.visual.material.PBRMaterial(name=c,baseColorFactor=list(bytes.fromhex(c))+[255],metallicFactor=0.,roughnessFactor=.55))
        painted.add_geometry(mm,geom_name=name,node_name=name)
    obj=cq.importers.importStep(str(R/'parts'/(key+'.step')));assert len(obj.solids().vals())==1 and obj.val().isValid(),key
    ass.add(obj,name=key,color=cq.Color(*[i/255 for i in bytes.fromhex(col)]))
painted.export(O/'assembly.glb');ass.export(str(O/'assembly.step'))
# Separate plates keep PETG away from the PLA parts and allow independent support settings.
layout=tm.Scene();drawlist=[];used=set()
def plate(title,i,items):
    scene=tm.Scene();boxes=[]
    for name,x,y in items:
        assert name not in used;used.add(name)
        m=tm.load(R/'parts'/(name+'.stl'));assert m.is_volume and m.body_count==1
        m.apply_translation([x,y,0]-m.bounds[0]);lo,hi=m.bounds
        assert np.all(hi<256) and np.all(lo>=-.0001),(name,lo,hi)
        for a,b in boxes:assert any((lo[:2]-b[:2]>=3)|(a[:2]-hi[:2]>=3)),name
        boxes.append((lo,hi));drawlist.append([title,name,x,y]);scene.add_geometry(m.copy(),node_name=name,geom_name=name)
        m.apply_translation([(i%2)*280,(i//2)*280,0]);layout.add_geometry(m,node_name=name,geom_name=name)
    scene.export(O/'plates'/(title+'.3mf'))
plate('01_shell',0,[('hood',15,14),('floor',15,110),('spine',15,210)])
plate('02_drums',1,[('fascia',10,9)]+[(k+'_index',10+j*65,104) for j,k in enumerate('HTU')]+[(k+'_wheel',10+j*65,166) for j,k in enumerate('HTU')]+[(k+'_collar',12+j*28,226) for j,k in enumerate('HTU')]+[('tower_0',180,10),('tower_1',180,35),('transfer_0',180,64),('transfer_1',214,64),('U_stud',215,125),('T_stud',215,150)])
plate('03_cards',2,[(k+'_leaf_'+str(n),11+(n%5)*48,14+(j*2+n//5)*38) for j,k in enumerate('HTU') for n in range(10)])
plate('04_PETG',3,[(k+'_click',28+j*58,35) for j,k in enumerate('HTU')]+[('paddle',90,100),('pushcap',145,115),('stop_pin',160,150)])
assert used==set(raw.geometry)
layout.export(O/'parts.3mf')
with open(O/'plates'/'layout.csv','w') as f:
    w=csv.writer(f);w.writerow(['plate','part','xmin_mm','ymin_mm']);w.writerows(drawlist)
print('STEP and STL validated:',len(used),'| GLB face sets:',len(painted.geometry),'| plates:',len(list((O/'plates').glob('*.3mf'))))
