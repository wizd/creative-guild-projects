"""Static sphere envelope check. The rolling floors are intentional contact surfaces."""
from kit import *

def test(p,items):
    path=[];Z=heights(p);r=p['ball']/2;R0=p['rad'];g=p['seam']
    for i in range(8):
        x,y,l,th=route(p)[i%4];a=pitch(p,'S' if i%2 else 'L');base=M(x,y,Z[i])@R(th)
        for u in np.linspace(g,l-g,math.ceil(l)+1):path.append((base@[u,0,-p['step']-(u-g)*tan(a)+r/cos(a),1])[:3])
        for b in np.linspace(-pi/2,0,81):path.append((base@[l+R0*cos(b),R0+R0*sin(b),Z[i+1]-Z[i]+r,1])[:3])
    def min_dist(pts,parts):
        closest=1.e9;name=''
        for part in parts:
            mesh=part['mesh'];a,b=mesh.bounds;sel=pts[((pts>=a-r-5)&(pts<=b+r+5)).all(1)]
            if not len(sel):continue
            d=tr.proximity.closest_point(mesh,sel)[1].min()
            if d<closest:closest=float(d);name=part['name']
        return {'samples':len(pts),'net_clearance_mm':round(closest-r,4),'nearest':name}
    fixed=[i for i in items if i['group']!='ball'];rail=min_dist(np.asarray(path),[i for i in fixed if not i['name'].startswith(('W01','W02','W05','W08','W09'))]);y=p['y0']-R0
    throat=min_dist(np.array([[p['bowl_x'],y,z] for z in range(40,98)]),fixed)
    poses=[]
    for a in [p['angle_min'],p['angle_max']]:
        O=[p['axis_x'],y,p['axis_z']];T=rot(radians(a-p['angle_min']),[0,1,0],O);testparts=[dict(i,mesh=i['mesh'].copy().apply_transform(T)) if i['group']=='rocker' else i for i in fixed if not i['name'].startswith(('W09','W05'))]
        B=M(*O)@R(a,1);pts=[(B@[x,0,p['ax_drop']+r,1])[:3] for x in range(-int(p['rock_left']),int(p['rock_right'])+1)];poses.append(min_dist(np.array(pts),testparts))
    data=dict(rail_sides=rail,rocker_sides=poses,vertical_throat=throat);print(data);assert all(d['net_clearance_mm']>0 for d in [rail,*poses,throat]);return data
if __name__=='__main__':
    build,out=map(Path,sys.argv[1:3]);p=json.loads((build/'params.json').read_text());data=test(p,assembly(p));(out/'assembly'/'ball-envelope.json').write_text(json.dumps(data,indent=2))
