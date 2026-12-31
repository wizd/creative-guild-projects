from pathlib import Path
import json,math,csv
import numpy as np
import ezdxf
from shapely.geometry import Polygon,LineString,Point
from shapely.ops import substring,nearest_points
from matplotlib import pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Polygon as Patch
from matplotlib.collections import LineCollection
W=Path('work'); D=Path('output/patterns');D.mkdir(exist_ok=True,parents=True)
m=json.loads((W/'base/pattern_manifest.json').read_text());P=m['pieces']; pairs=[]; lines={};ids=[p['id'] for p in P];edge={};navy='#1b2941';teal='#007a70';red='#b52d46';gold='#ab5b04';violet='#5b42b0'
styles={1:(navy,.37),4:(teal,.39),7:(violet,.45),8:('#2974a6',.28),11:('#432044',.3),15:(navy,.19),16:(gold,.45),17:(red,.7),18:('#bb5473',.27)}
def geom(i,layer,pts,closed=False):
    v=np.array(pts,float);lines[i].append((layer,v,closed))
def label(i,xy,text,ht=3.2):
    t=TextPath((0,0),text,size=1,prop=FontProperties(family='DejaVu Sans',weight='bold'));bb=t.get_extents()
    for po in t.to_polygons():geom(i,15,(po-[bb.x0+bb.width/2,bb.y0+bb.height/2])*ht/.73+xy,True)
def arrow(i,x,y,L=16,ly=7):
    x=np.array(x);y=np.array(y);v=y-x;v=v/np.linalg.norm(v);n=np.array([-v[1],v[0]])
    geom(i,ly,[x,y]);geom(i,ly,[y-v*L*.3+n*L*.14,y,y-v*L*.3-n*L*.14])
def pos(e,s):return np.array(e.interpolate(s).coords[0])
def part(e,u,v):return substring(e,u,v)
def edgepath(i,s):return edge[i][s]
def reg(i,e,d,code,relief=False):
    p=P[i];q=pos(e,d);c=np.array(nearest_points(Point(q),LineString(p['cut_poly']+[p['cut_poly'][0]]))[1].coords[0]);v=(c-q)/np.linalg.norm(c-q);a=c-v*(4.8 if relief else 2.8)
    row={'p_in':a.tolist(),'p_out':c.tolist(),'sew_xy':q.tolist(),'mark':code};p['relief_clips' if relief else 'notches'].append(row);geom(i,16 if relief else 4,[a,c]);
    if not relief:geom(i,4,[q-v*1.2,q+v*1.2])
def pair(name,i,j,a,b,marks,turn=False):
    d=abs(a.length-b.length);assert d<=.5,(name,d);pairs.append(dict(seam_id=name,piece_a=ids[i],piece_b=ids[j],len_a_mm=round(a.length,4),len_b_mm=round(b.length,4),delta_mm=round(d,5),match_at_mm=[round(u*a.length,3) for u in marks],direction='first point to last point on both paths'))
    for k,e,h in [(i,a,j),(j,b,i)]:
        p=P[k];p['seam_segments'].append(dict(seam_id=name,pair_piece=ids[h],length_mm=round(e.length,4),points=list(e.coords)))
        for idx,r in enumerate(marks):reg(k,e,r*e.length,name+'.'+str(idx+1))
        # choose inside of the piece for direction arrows and labels
        poly=Polygon(p['sew_poly']);r=.22 if name[0] in 'AB' else .46
        if name[0]=='T':r=.43
        if name[0]=='M':r=.115
        d0=r*e.length;pt=pos(e,d0);v=pos(e,d0+1)-pos(e,d0-1);v/=np.linalg.norm(v);n=np.array([-v[1],v[0]]);n*=1 if poly.contains(Point(pt+n)) else -1
        vlen=min(14,e.length*.32);arrow(k,pt+n*3.2-v*vlen/2,pt+n*3.2+v*vlen/2,10,16)
        label(k,pt+n*(8 if name[0]!='M' else 10),name,2.75)
        if turn:
            g=part(e,e.length-93,e.length-28);p['turning_slot']={'start':g.coords[0],'end':g.coords[-1],'points':list(g.coords),'length_mm':65,'along_from_crown_mm':[round(e.length-93,3),round(e.length-28,3)],'close':'ladder stitch'};geom(k,17,g.coords)
            for s in [e.length-93,e.length-28]:reg(k,e,s,'OPEN')
            label(k,pos(g,31)+n*19,'OPEN 65',3.0)
for i,p in enumerate(P):
    p.update(seam_segments=[],notches=[],relief_clips=[],landmarks=[],turning_slot=None,color='Sakura' if i<6 else 'Iris',unwrap='ANGLE_BASED' if i%6>3 else 'MINIMUM_STRETCH');lines[i]=[];edge[i]={};b=np.array(p['sew_poly']);g=Polygon(b);c=Polygon(p['cut_poly']);assert c.is_valid and g.is_valid and c.contains(g)
    geom(i,1,p['cut_poly'],True);geom(i,8,b,True);foot=i%6>=4
    if foot:
        E=dict(L=b[:31],M=b[30:287],R=b[286:317][::-1],T=np.vstack([b[316:],b[0]])[::-1]);a=np.array([0,-88]);z=np.array([0,-109]);xy=[-100,-42];y2=[100,-42]
    else:
        E=dict(L=b[:103],R=np.vstack([b[166:],b[0]])[::-1],T=b[102:167]);a=np.array([0,-47]);z=np.array([0,-72]);xy=[0,-31];y2=[0,-156]
    edge[i]={k:LineString(v) for k,v in E.items()};p['nap_arrow']={'start':a.tolist(),'end':z.tolist()};arrow(i,a,z);label(i,xy,p['id'],6);label(i,y2,('A' if i<6 else 'B')+'  x1  /  7 mm',3.3)
    if foot:
        for k in [64,128,192]:
            loc=LineString(E['M'][:k+1]).length;reg(i,edge[i]['M'],loc,'valley',True)
        label(i,[0,-68],'T  /  FLIP',3.2) if False else None
    if i in (0,6):
        def oval(x,y,rx,ry,layer=11):
            t=np.linspace(0,math.tau,49);geom(i,layer,np.c_[x+rx*np.cos(t),y+ry*np.sin(t)],True)
        def mk(key,x,y):p['landmarks'].append({'name':key,'xy':[x,y]})
        for side in [-1,1]:
            x=side*31;oval(x,-108,9,9 if not i else 8);oval(x-2.7,-105,2.45,2.45);mk('eye_'+('L' if side<0 else 'R'),x,-108)
            if i:geom(i,11,[[side*17,-96],[side*37,-84],[side*45,-89]])
            oval(side*43,-122,6,3,18)
        x=np.linspace(-12,12,37);y=-122+(1 if i else -1)*7*(1-(x/12)**2);geom(i,11,np.c_[x,y]);mk('mouth_mid',0,float(y[18]));mk('hoop',0,-108)
        for xx,yy in [(0,-108),(-49,-100),(49,-100)]:
            geom(i,4,[[xx-2,yy],[xx+2,yy]]);geom(i,4,[[xx,yy-2],[xx,yy+2]])
        label(i,[0,-139],'E 62 +/- 1',2.6)
for u,ab in [(0,'A'),(6,'B')]:
    for k in range(4):
        i=u+k;j=u+(k+1)%4;pair(ab+str(k+1),i,j,edge[i]['R'],edge[j]['L'],[.32,.49,.92],i==8)
    for k in range(2):
        i=u+4+k;j=u+5-k;pair('J'+str(1+u//3+k),i,j,edge[i]['R'],edge[j]['L'],[.64]);e=edge[i]['T'];s=e.length/4
        for r,(off,p1,p2,lo,hi) in enumerate([(-1,.5,1,0,1),(0,0,1,1,3),(1,0,.5,3,4)]):
            j=u+(2*k+off)%4;h=edge[j]['T'];pair('T'+str(1+u+k*3+r),j,i,part(h,p1*h.length,p2*h.length),part(e,lo*s,hi*s),[.5] if r!=1 else [.25,.5,.75]);
        for v in [1,3]:reg(i,e,v*s,'head seam')
    for k in [1,3]:reg(u+k,edge[u+k]['T'],edge[u+k]['T'].length/2,'J')
for z in range(2):
    i=4+z;j=i+6;e=edge[i]['M'];seq=np.array(e.coords);f=edge[j]['M'];marks=[LineString(seq[:k+1]).length/e.length for k in [32,64,96,128,160,192,224]]
    pair('M'+str(1+z),i,j,e,LineString(list(f.coords)[::-1]),marks)
# Check full perimeter coverage and measure turnability at each arm base, away from closed tips.
for i,p in enumerate(P):
    assert abs(sum(x['length_mm'] for x in p['seam_segments'])-p['sew_perimeter_mm'])<.015
    if i%6>3:
        out=np.array(edge[i]['M'].coords);val=out[::64];p['valley_chords_mm']=np.linalg.norm(np.diff(val,axis=0),axis=1).round(2).tolist();p['ring_band_min_mm']=round(edge[i]['M'].distance(edge[i]['T']),2);p['width_proxy_mm']=p['min_channel_width_mm'];p['min_channel_width_mm']=min(p['width_proxy_mm'],p['ring_band_min_mm'],min(p['valley_chords_mm']),round(edge[i]['L'].length,2));print('band, valley, width',p['ring_band_min_mm'],p['valley_chords_mm'],p['min_channel_width_mm'])
    p['plot_geometry']=[dict(layer=ly,points=q.round(5).tolist(),closed=cl) for ly,q,cl in lines[i] if ly not in (1,8)]
# Two independently usable color rows, all nap down.
m['seam_pairs']=pairs;nest=m['nesting'];pl=[];gap=6;Y=6;X=0;orig={};areas=[]
for u in (0,6):
    x=6;H=0
    for i in range(u,u+6):
        p=P[i];b=p['cut_bbox'];h=b['h'];w=b['w'];H=max(H,h);pl.append(dict(piece_id=p['id'],x=round(x,3),y=round(Y,3),w=w,h=h,mirrored=False));orig[i]=np.array([x-b['xmin'],Y-b['ymin']]);x+=w+gap;X=max(X,x);areas.append(Polygon(p['cut_poly']).area)
    Y+=H+gap
m['nesting']={'roll_width_mm':1600,'placements':pl,'used_width_mm':round(X,3),'used_length_mm':round(Y,3),'linear_meters_per_pc':round(Y/1000,4),'total_cut_area_m2':round(sum(areas)/1e6,7),'fabric_weight_g_per_pc':round(sum(areas)*.000260,2),'utilization_pct':round(sum(areas)/(1600*Y)*100,2),'row_colors':['Sakura','Iris'],'one_color_min_length_with_two_margins_mm':round(H+12,2)}
print(m['nesting']);print([(s['seam_id'],s['len_a_mm'],s['delta_mm']) for s in pairs]);m['fabric']['seam_allowance_mm']=7;m['pdf_pages']=12;m['files']={'dxf':'patterns_aama.dxf','plt':'patterns.plt','svg':'patterns.svg','pdf':'patterns_a4_1to1.pdf'};m['layers']={'1':'CUT ONLY','4':'match ticks, hoop registration','7':'nap','8':'stitch','11':'face','15':'stroke labels','16':'sewing arrows & valley relief','17':'turning gap - close after stuffing','18':'blush'};m['flip']={'M':'join A to B along entire scalloped perimeter, mirrored','T':'secure both root seams together only after turning and filling lobes, keep central well hollow','T_net_circumference_mm':round(2*edge[4]['T'].length,3),'slot':'B3 on P09/P10'}
(D/'pattern_manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=1));
with (D/'seams.csv').open('w',encoding='utf-8-sig',newline='') as f:
    wr=csv.DictWriter(f,fieldnames=list(pairs[0]));wr.writeheader();wr.writerows(pairs)
with (D/'pieces.csv').open('w',encoding='utf-8-sig',newline='') as f:
    wr=csv.writer(f);wr.writerow(['编号','名称','颜色','片数','宽mm','高mm','裁切面积cm²','缝份mm','净缝编号','工艺口mm']);
    for i,p in enumerate(P):wr.writerow([p['id'],['前脸','右侧','后脑','左侧','前四足','后四足'][i%6],'粉' if i<6 else '深紫',1,p['cut_bbox']['w'],p['cut_bbox']['h'],round(areas[i]/100,2),7,' '.join(v['seam_id'] for v in p['seam_segments']),65 if p['turning_slot'] else 0])
for group,nm in [(range(12),'patterns'),(range(6),'A_pink'),(range(6,12),'B_violet')]:
    doc=ezdxf.new('R12');ms=doc.modelspace();hp=['IN;PA;SP1;'];svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{X}mm" height="{Y}mm" viewBox="0 0 {X} {Y}">'];
    for ly,clr in zip(styles,[1,3,5,4,6,7,2,1,6]):doc.layers.add(str(ly),color=clr)
    for i in group:
        offset=orig[i].copy();svg.append(f'<g id="{ids[i]}">');
        if nm=='B_violet':offset[1]-=H+gap
        for ly,q,cl in lines[i]:
            v=(q+offset).round(4);ms.add_polyline2d(v,close=cl,dxfattribs={'layer':str(ly)})
            if ly==1:
                pts=np.rint(np.vstack([v,v[0]])*40).astype(int);hp+=['PU%d,%d;PD'%tuple(pts[0])+','.join(str(n) for n in pts[1:].flatten())+';PU;']
            tag='polygon' if cl else 'polyline';rgb,lw=styles[ly];pts=' '.join(f'{x:.4f},{Y-y:.4f}' for x,y in v);ds=' stroke-dasharray="2 1.45"' if ly==8 else '';svg.append(f'<{tag} class="L{ly}" points="{pts}" stroke="{rgb}" stroke-width="{lw}" fill="none" stroke-linejoin="round"{ds}/>')
        svg.append('</g>')
    svg.append('</svg>');hp.append('SP0;');(D/(nm+'.plt')).write_text('\n'.join(hp),encoding='ascii');doc.saveas(D/(nm+('_aama' if nm=='patterns' else '')+'.dxf'),encoding='ascii');
    if nm=='patterns':(D/'patterns.svg').write_text('\n'.join(svg))
# One complete template per page. Physical coordinates remain in mm.
cn=FontProperties(fname='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc');plt.rcParams['pdf.fonttype']=42
with PdfPages(D/'patterns_a4_1to1.pdf') as pdf:
    for i,p in enumerate(P):
        ft=i%6>3;w,h=(297,210) if ft else (210,297);fig=plt.figure(figsize=(w/25.4,h/25.4));ax=fig.add_axes([0,0,1,1]);ax.set(xlim=(0,w),ylim=(0,h));ax.axis('off');b=p['cut_bbox'];o=np.array([w/2-(b['xmin']+b['xmax'])/2,h/2-(b['ymin']+b['ymax'])/2+(0 if ft else 3)])
        assert (b['w']<w-18) and (b['h']<h-34)
        def txt(x,y,t,sz=10,co=navy,align='left'):ax.text(x,y,t,fontsize=sz,fontproperties=cn,va='center',ha=align,color=co)
        for ly,(co,lw) in styles.items():
            curves=[(np.vstack([q,q[0]]) if cl else q)+o for ll,q,cl in lines[i] if ll==ly];ax.add_collection(LineCollection(curves,linewidths=lw*72/25.4,colors=co,linestyles=(0,(4,3)) if ly==8 else 'solid',capstyle='round',joinstyle='round'))
        color='A 樱粉' if i<6 else 'B 深紫';name=['前脸','右侧','后脑','左侧','前四足','后四足'][i%6];txt(12,h-13,f'潮汐八爪    /    {ids[i]}    {color} · {name}    × 1',12);txt(w-12,h-13,f'1 : 1     /     {i+1:02d}   —   12',10,teal,'right');
        if ft:
            txt(w/2,175,'底部翻转腔  /  此处不加底布',10,red,'center');txt(w/2,166,'T 合头足   ·   M 双色共缝   ·   J 拼半环',8.7,navy,'center');txt(w/2,157,'正面朝上   /   仅剪外实线   /   已含缝份 7 mm',8,navy,'center');txt(w/2,149,'金色箭头为车向，紫色箭头为毛向',8,navy,'center')
        else:
            txt(12,h-23,'正面朝上    /    外实线裁剪，虚线净缝    /    绿线对位    /    紫箭头毛向，金箭头车向',9);txt(12,34,'已含 7 mm 缝份    ·    B3 红段留 65 mm，翻正填棉后藏针封口' if i in (8,9) else '已含 7 mm 缝份    ·    眼距中心 62 ± 1 mm，十字仅作绣框定位' if i in (0,6) else '已含 7 mm 缝份    ·    自冠顶向足根车缝，同号边相合',9,red if i in(8,9) else teal)
        y=13 if ft else 19;ax.plot([12,112],[y,y],lw=.8,color=navy)
        for t in range(11):ax.plot([12+10*t]*2,[y-1.7,y+(2 if t in (0,5,10) else 0)],color=navy,lw=.8)
        txt(117,y,'100 mm   /   A4  实际大小 100% 打印',9);pdf.savefig(fig);
        if i in (0,4,8,10):fig.savefig(W/f'proof{i}.png',dpi=107)
        plt.close(fig)
