"""Build the complete kit from a checked cad run. MIT licence."""
import os,sys,shutil,json,itertools
from wood import *
import trimesh as tr
from trimesh.transformations import rotation_matrix as rot,translation_matrix as move
if not os.environ.get('OVM_CAD') or os.environ.get('TWIN_PORTABLE'):
    from portable import shape_to_mesh, _manifold, export_glb
else:
    sys.path.insert(0,str(Path(os.environ['OVM_CAD'])/'scripts'))
    from cadlib import shape_to_mesh
    from cad_render import Renderer
    from cad_check import _manifold
    from cad_run import export_glb

def R(a,axis=2):return rot(radians(a),np.eye(3)[axis])
def M(x=0,y=0,z=0):return move([x,y,z])
def blank(loops,t):
    mesh=mf.CrossSection(loops,mf.FillRule.EvenOdd).extrude(t).to_mesh()
    return tr.Trimesh(mesh.vert_properties[:,:3],mesh.tri_verts)
def assembly(p):
    items=[];counts=Counter();stock=solids(p);printers={n:shape_to_mesh(w.val())[0] for n,(w,c) in stock.items()}
    def add(n,mesh,color,T,group):
        counts[n]+=1;items.append(dict(name=n+f'_{counts[n]:02}',mesh=mesh.copy().apply_transform(T),color=color,group=group))
    for n,x,y,z,a in instances(p):add(n,printers[n],stock[n][1],M(x,y,z)@R(a),n)
    t=p['board'];w=p['lane'];r=p['rad'];y0=p['y0']-r;Z=heights(p);wood={i:blank(v,t) for i,v in shapes(p).items()}
    def part(i,T,group,k=0):
        color=('#EABA7D' if k%2==0 else '#D89659') if i in (6,7,15) else ('#DB995E' if i in (3,4,10) else '#F2CE93')
        add(f'W{i:02}',wood[i],color,T,group)
    part(8,M(p['x0'],p['y0'],Z[0]-t),'dock')
    for j in range(8):
        x,y,l,th=route(p)[j%4];off=j%2;group='slope'+str(j+1);a=pitch(p,'S' if off else 'L');base=M(x,y,Z[j])@R(th)
        ramp=base@M(p['seam'],0,-p['step'])@R(degrees(a),1)
        part(1+off,ramp@M(z=-t),group)
        for b in [-w/2,w/2+t]:part(3+off,ramp@M(y=b)@R(90,0),group)
        station=base@M(l,r,Z[j+1]-Z[j])@R(-90);group='bend'+str(j+1)
        part(5,station@M(z=-t),group)
        for k in range(p['layers']):
            for i in (6,7):part(i,station@M(z=k*t),group,k)
        if j==0:
            radius=p['ball']/2;add('Steel16',tr.creation.icosphere(subdivisions=3,radius=radius),'#8297A6',ramp@M(l*.24,0,radius),'ball')
    seat=M(p['axis_x'],y0,p['axis_z']);T=seat@R(p['angle_min'],1)@M(z=p['ax_drop'])
    part(9,T@M(z=-t),'rocker')
    for b in [-w/2,w/2+t]:part(10,T@M(y=b)@R(90,0),'rocker')
    add('M3',tr.creation.cylinder(radius=p['axle']/2,height=45,sections=32),'#637585',seat@R(90,0),'axle')
    for k in range(4+p['lip_n']):part(min(11+k,15),M(p['bowl_x'],y0,p['tray_h']+t*k),'funnel',k)
    return items

def overlaps(items,active=None):
    bounds=np.array([i['mesh'].bounds for i in items]);solids=[_manifold(i['mesh']) for i in items];assert all(x is not None for x in solids)
    pairs=[];n=0
    for j,k in itertools.combinations(range(len(items)),2):
        if active and not any(items[i]['group']==active for i in (j,k)):continue
        if np.any(np.minimum(bounds[j,1],bounds[k,1])-np.maximum(bounds[j,0],bounds[k,0])<1e-5):continue
        n+=1;v=(solids[j]^solids[k]).volume()
        if v>0.01:pairs.append([items[j]['name'],items[k]['name'],round(v,5)])
    return n,pairs

def motion(p,items):
    O=[p['axis_x'],p['y0']-p['rad'],p['axis_z']];res=[]
    for a in np.linspace(p['angle_min'],p['angle_max'],13):
        T=rot(radians(a-p['angle_min']),[0,1,0],O)
        test=[dict(i,mesh=i['mesh'].copy().apply_transform(T)) if i['group']=='rocker' else i for i in items]
        n,issues=overlaps(test,'rocker');res.append([a,issues])
    return res

def plate(out,p):
    dest=out/'3d_print';stock=out/'parts';scene=tr.Scene();counter=Counter();boxes=[]
    def row(y,names,gap=4):
        row=[tr.load_mesh(stock/(name+'.stl')) for name in names];x=(256-sum(m.extents[0] for m in row)-gap*(len(row)-1))/2
        for m,n in zip(row,names):
            m.apply_translation([x,y,0]-m.bounds[0]);counter[n]+=1;title=f'{n}_{counter[n]:02}';m.units='mm';scene.add_geometry(m,node_name=title,geom_name=title);x+=gap+m.extents[0];boxes.append(m.bounds)
    row(5,['Foot']*4+['Perch']*2,3)
    row(51,['Tray','Pivot','Perch','Perch'],3)
    row(104,['Start_L']*4+['End_L']*4+['Start_S']*2)
    row(139,['Start_S']*2+['End_S']*4+['Perch']*3)
    row(175,['Perch','Gate','Crown']+['Splice']*8)
    row(224,['Post150']*4+['Post100']*4+['Post050']*4,6)
    assert counter==Counter(n for n,*xyz in instances(p));assert np.min(scene.bounds[0])>=-1e-6 and np.max(scene.bounds[1])<=256
    for a,b in itertools.combinations(boxes,2):assert np.any(np.minimum(a[1],b[1])-np.maximum(a[0],b[0])<=-2.99)
    scene.export(out/'parts.3mf');shutil.copy(out/'parts.3mf',dest/'A1_full.3mf');back=tr.load_scene(out/'parts.3mf');assert len(back.geometry)==sum(counter.values()) and np.allclose(scene.bounds,back.bounds,atol=1e-3)
    return dict(qty=counter,bounds_mm=scene.bounds.tolist())

def views(items,out):
    renderer=Renderer(1680);d=out/'renders';shots={}
    def shot(name,sel,direction,up=(0,0,1)):
        parts=[i for i in items if sel(i)];renderer.set_meshes([v['mesh'] for v in parts],[v['color'] for v in parts]);P=np.vstack([i['mesh'].vertices for i in parts]);a=np.array(direction)/np.linalg.norm(direction);u=np.cross(up,a);u/=np.linalg.norm(u);v=np.cross(a,u);Q=np.array([u,v,a]);pts=P@Q.T;ctr=(pts.max(0)+pts.min(0))@Q/2
        for actor in renderer.actors[1::2]:actor.GetProperty().SetColor(.22,.15,.10);actor.GetProperty().SetLineWidth(1.1)
        img=renderer.shot(ctr,direction,up,max(np.ptp(pts[:,:2],axis=0))*.555);img.save(d/(name+'.png'));shots[name]=img
    shot('overview',lambda i:True,(.63,-1,.61));shot('front',lambda i:True,(0,-1,0));shot('plan',lambda i:True,(0,0,1),(0,1,0));shot('rear',lambda i:True,(-1,1,.86))
    shot('finish',lambda i:i['group'] in ['rocker','axle','Pivot','Tray','funnel','bend8'],(.28,-1,.57));shot('joint',lambda i:i['group'] in ['bend1','Perch','End_L','Start_S','Post050'] and i['mesh'].centroid[0]>270 and i['mesh'].centroid[1]<130 and i['mesh'].centroid[2]>250,(.6,-1,1.7))
    montage=Image.new('RGB',(1800,1300),'#f4f2ec');draw=ImageDraw.Draw(montage)
    for k,(title,img) in enumerate(shots.items()):
        x=k%3*600;y=k//3*650;montage.paste(img.resize((600,600),Image.Resampling.LANCZOS),(x,y+50));draw.text((x+22,y+1),['01   双圈总装','02   正视 · 前侧降坡','03   俯视 · 逆时针','04   背面','05   末端摇板与漏斗','06   转台与接头'][k],font=font(29),fill='#164852')
    montage.save(d/'sheet.png');renderer.win.Finalize()

def main(build,out,portable=False):
    p=json.loads((build/'params.json').read_text());out.mkdir(exist_ok=True);(out/'renders').mkdir(exist_ok=True);(out/'assembly').mkdir(exist_ok=True)
    for target in ('parts','3d_print'):shutil.copytree(build/'parts',out/target,dirs_exist_ok=True)
    if not portable:shutil.copy(build/'sheet.png',out/'renders'/'print_types.png')
    shutil.copy(build/'result.json',out/'assembly'/'cad-check.json')
    result={};result['plate']=plate(out,p);result['laser'],cnt=laser(p,out);items=assembly(p);assert cnt==Counter(int(i['name'][1:3]) for i in items if i['name'].startswith('W'))
    result['wood_qty']=cnt;result['bounds_mm']=np.round(np.ptp(np.vstack([i['mesh'].vertices for i in items]),axis=0),4).tolist();result['tested_pairs'],result['overlaps']=overlaps(items);result['rocker_deg_interferences']=motion(p,items);print(result,flush=True)
    export_glb(items,out/'assembly.glb');assert len(tr.load_scene(out/'assembly.glb').geometry)==len(items)
    (out/'assembly'/'verification.json').write_text(json.dumps(result,indent=2))
    if not portable:views(items,out)
    assert not result['overlaps'] and not any(z for a,z in result['rocker_deg_interferences'])
if __name__=='__main__':main(*map(Path,sys.argv[1:3]))
