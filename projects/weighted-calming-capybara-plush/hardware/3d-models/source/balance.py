"""Fit a smooth displacement field on each UV island with arc-length constraints.
All template coordinates are viewed from the wrong side. +v points to nose.
"""
import json,numpy as np,sys
from pathlib import Path
from scipy.sparse import coo_matrix,eye
from scipy.sparse.linalg import splu
D=json.load(open('work/map.json'));V=np.array(D['v']);G=np.array(json.load(open('work/grid.json')));F=D['f'];raw=json.load(open('work/patterns_raw.json'))
rev=json.load(open(sys.argv[1])) if len(sys.argv)>1 else {}
long=1.03*rev.get('global',{}).get('warp_scale',1.);wide=.96*rev.get('global',{}).get('weft_scale',1.)
parts=[-4,4,12,18,24,30,36,44];n=len(G);groups=[[] for _ in range(9)]
for k,f in enumerate(F):
    if k<(n-1)*48:
        j=k%48;j=j if j<=44 else j-48;idx=next(i for i in range(7) if parts[i]<j<=parts[i+1])
    else:idx=7+(k-(n-1)*48)//144
    groups[idx].append(f)
def length(p):return np.linalg.norm(np.diff(p,axis=0),axis=1).sum()
def areas(Q):
    def tri(a,b,c):return np.linalg.norm(np.cross(b-a,c-a),axis=1)/2
    a,b,c,d=Q.transpose(1,0,2);return tri(a,b,c)+tri(a,c,d)
def angle(X):
    u=np.roll(X,1,1)-X;v=np.roll(X,-1,1)-X
    return np.degrees(np.arccos(np.clip((u*v).sum(axis=2)/np.linalg.norm(u,axis=2)/np.linalg.norm(v,axis=2),-1,1)))
def mat(items,n):
    a,b,c=zip(*[(i,j,w) for i,row in enumerate(items) for j,w in row]);return coo_matrix((c,(a,b)),shape=(len(items),n)).tocsc()
paths={}
for i,(a,b) in enumerate(zip(parts,parts[1:])):
    for tag,k in [('F',0),('R',-1)]:paths[tag+str(i+1)]=G[k,np.arange(a,b+1)]
    paths['B'+str(i+1)]=G[:,a]
results=[];lookup={};links={}
for i,faces in enumerate(groups):
    ids=sorted({v[0] for f in faces for v in f});mp={k:j for j,k in enumerate(ids)};m=len(mp);P=V[ids];uv=np.zeros((m,2));q=[]
    for f in faces:
        q.append([mp[x[0]] for x in f]);
        for k,u,v in f:uv[mp[k]]=u,v
    q=np.array(q);Q=P[q];A=areas(Q);uv-=uv.mean(0);uv*=np.sqrt(A.sum()/areas(np.pad(uv[q],((0,0),(0,0),(0,1)))).sum())
    tags=[k for k,path in paths.items() if all(j in mp for j in path)];segs={k:np.array([mp[j] for j in paths[k]]) for k in tags}
    if i<7:
        a,b=parts[i:i+2];L=segs['B'+str(i+1)];R=segs['B'+str((i+1)%7+1)];axis=(uv[L[0]]+uv[R[0]]-uv[L[-1]]-uv[R[-1]])
        if i in (3,4):axis=uv[segs['B5'][8]]-uv[segs['B5'][-8]]
        axis/=np.linalg.norm(axis);X=uv@np.array([[axis[1],axis[0]],[-axis[0],axis[1]]]);
        if X[R,0].mean()<X[L,0].mean():X[:,0]*=-1
        X*=[wide,long];boundary=[segs['F'+str(i+1)],R,segs['R'+str(i+1)][::-1],L[::-1]]
    else:
        ref=P[:,[0,2]]*[(-1 if i==7 else 1),1];u,_,v=np.linalg.svd(uv.T@(ref-ref.mean(0)));X=(uv@u@v)*[wide,.99];boundary=list(segs.values())
    # H1 smoothness + second differences along each sewing curve; gradients update per iteration
    edges=set(tuple(sorted((int(a),int(b)))) for f in q for a,b in zip(f,np.roll(f,1)))
    W=mat([[(a,1),(b,-1)] for a,b in edges],m);smooth=[]
    for t in (list(segs.values()) if i<7 else [np.concatenate([b[:-1] for b in boundary]+[boundary[0][:2]])]):
        for a,b,c in zip(t,t[1:],t[2:]):
            u,v=np.linalg.norm(X[[a,c]]-X[b],axis=1);smooth.append([(a,2*v/(u+v)),(b,-2),(c,2*u/(u+v))])
    H=mat(smooth,m);S=splu((W.T@W+eye(m)*.0001+25*(H.T@H)).tocsc());tar={k:length(V[paths[k]])*(long if k[0]=='B' else wide) for k in tags}
    for iteration in range(10):
        J=[];err=[]
        for k,t in segs.items():
            vec=np.diff(X[t],axis=0);vec/=np.linalg.norm(vec,axis=1)[:,None];g=np.zeros_like(X);g[t[1:]]+=vec;g[t[:-1]]-=vec;J.append(g);err.append(tar[k]-length(X[t]))
        if 'B5' in segs:
            t=segs['B5'][9:-6]
            for j in t[1:]:
                g=np.zeros_like(X);g[j,0]=1;g[t[0],0]=-1;J.append(g);err.append(X[t[0],0]-X[j,0])
        if max(abs(np.array(err)))<1e-7:break
        J=np.array(J).reshape(len(err),-1);Y=S.solve(J.reshape(-1,m,2).transpose(1,0,2).reshape(m,-1)).reshape(m,-1,2).transpose(1,0,2).reshape(J.shape);X+=(np.linalg.solve(J@Y.T,err)@Y).reshape(-1,2)
    X-=X.mean(0);B=X[np.concatenate([t[:-1] for t in boundary])];XX=X[q];st=np.sqrt(areas(np.pad(XX,((0,0),(0,0),(0,1))))/A);an=abs(angle(XX)-angle(Q));dist=dict(min_stretch=round(float(st.min()),4),max_stretch=round(float(st.max()),4),max_angle_deg=round(float(an.max()),2));pid='P%02d'%(i+1)
    print(pid,dist, np.ptp(B,axis=0).round(1),round(max(abs(np.array(err))),8)); assert max(abs(np.array(err)))<.0001
    for k,t in segs.items():links.setdefault(k,[]).append((pid,length(X[t])))
    results.append(dict(id=pid,boundary_mm=B.tolist(),distortion=dist,segments={k:X[t].tolist() for k,t in segs.items()},land={str(j):x.tolist() for j,x in zip(ids,X)}))
    if i in (3,4):print('zip',X[segs['B5'][[9,-7]]],length(X[segs['B5'][9:-6]]))
assert all(len(v)==2 and abs(v[0][1]-v[1][1])<.0001 for v in links.values());Path('work/balanced.json').write_text(json.dumps(results))
