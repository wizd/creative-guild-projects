# MIT • quasi-static gravity only, not load certification
import json,math,numpy as np
from pathlib import Path
p=json.loads(Path('work/parts.json').read_text());ang=math.radians(13);s=math.sin(ang);c=math.cos(ang);H=66*c+18.5*s
r={'notes':'Assumed mass model; uniform effective density per printed solid. No cable, finger load, heat, shock, warp or slip.', 'assumptions':{'polymer_g_cm3':1.27,'effective_fractions':[.55,.97,.95,.65],'panel_g':145,'pcb_with_connections_g':[11,42],'misc_g':18},'poses':[]}
for portrait in [False,True]:
    weights=[];centres=[];contacts=[]
    for i,g in enumerate(p.values()):
        v=np.array(g['v']);x,y,d=v.T.copy()
        if portrait:
            if i==3:x-=33
            else:x,y=y,33-x
        a=np.stack([x,y*s+d*c,H+y*c-d*s],1);t=a[np.array(g['f'])];dv=np.sum(np.cross(t[:,0],t[:,1])*t[:,2],axis=1)/6
        # flipped virtual coordinate system, sign cancels in centroid
        centres.append(np.average(t.sum(1)/4,axis=0,weights=dv));weights.append(abs(dv.sum())/1000*1.27*r['assumptions']['effective_fractions'][i]);assert a[:,2].min()>-.00001
        if i in (0,3):
            foot=a[abs(a[:,2])<.00001,:2];assert len(foot)>=2;contacts.append([foot.min(0),foot.max(0)])
    (l,h),(u,k)=contacts;hull=np.array([l,h,k,[u[0],k[1]]]);row=dict(orientation='portrait' if portrait else 'landscape',desk_xy_support_hull_mm=hull.round(5).tolist(),checks=[])
    def pos(x,y,d):
        if portrait:x,y=y,33-x
        return [x,y*s+d*c,H+y*c-d*s]
    for board in (11,42):
        w=weights+[145,board,18];q=np.average(centres+[pos(0,0,7.75),pos(-29,0,15),pos(0,0,18)],axis=0,weights=w);dist=[]
        for a,b in zip(hull,np.roll(hull,-1,axis=0)):
            i,j=b-a;dist.append((i*(q[1]-a[1])-j*(q[0]-a[0]))/math.hypot(i,j))
        assert min(dist)>0;row['checks'].append(dict(board_g=board,mass_g=round(sum(w),2),centroid_mm=q.round(3).tolist(),nearest_support_edge_mm=round(min(dist),3)))
    r['poses'].append(row)
print(r['poses']);Path('output/qa/balance.json').write_text(json.dumps(r,indent=2))
