"""Supplemental colour separation and embroidery placement master, in mm."""
import json,numpy as np
from pathlib import Path
from shapely.geometry import LineString,Polygon,Point,box
from shapely.ops import split
from shapely import affinity
from shapely.geometry import mapping
p=Path('patterns');pieces={x['id']:x for x in json.load(open(p/'pattern_manifest.json'))['pieces']}
cream='#FFF1D6';gold='#DC771F';dark='#331C22';coral='#F47E70';teal='#137A79'
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="590mm" height="385mm" viewBox="0 0 590 385">']
def path(v,close=True):return 'M'+' '.join('%.4f,%.4f'%tuple(x) for x in v)+(' Z' if close else '')
def shape(v,fill='none',stroke='none',w=0,close=True,extra=''):
    svg.append(f'<path d="{path(v,close)}" fill="{fill}" stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" {extra}/>')
for i,x,y,mirror in [('B3',77,194,False),('B4',219,194,False),('B5',361,194,False),('T1',502,72,False),('T1',502,207,True),('S2',457,343,False)]:
    a=pieces[i];svg.append(f'<g id="{i}_'+('reverse' if mirror else 'face')+f'" transform="translate({x} {y}) scale({-1 if mirror else 1} -1)">')
    poly=Polygon(a['cut_poly']);shape(a['cut_poly'],teal if i=='S2' else gold)
    for mark in a['marks']:
        v=np.asarray(mark['points']);key=mark['kind']
        if key=='MILK':
            reach=10 if i=='T1' else 26
            p0=v[0]-v[1];p1=v[-1]-v[-2]
            e=LineString([v[0]+p0*reach/np.linalg.norm(p0),*v,v[-1]+p1*reach/np.linalg.norm(p1)]);bits=split(poly,e).geoms;assert len(bits)==2
            face=min(bits,key=(lambda g:g.area) if i=='T1' else (lambda g:g.centroid.y));shape(face.exterior.coords,cream)
    for mark in a['marks']:
        k=mark['kind'];v=mark['points']
        if k in ['PAW','Glint','Eye','Brow','Nose','Blush']:shape(v,{'PAW':cream,'Glint':'white','Brow':cream,'Blush':coral}.get(k,dark))
        if k=='Smile':shape(v,'none',dark,2.6,False)
    svg.append('<g id="guide_'+i+('_mirror' if mirror else '')+'">');shape(a['sew_poly'],'none','#324D64',.23,True,'stroke-dasharray="2,1.5"');shape(a['cut_poly'],'none','#493632',.28)
    for mark in a['marks']:
        if mark['kind']=='register':shape(mark['points'],'none','#314A41',.25,False)
    svg.append('</g></g>')
    svg.append(f'<text x="{x}" y="{y+(31 if i=="S2" else (68 if i=="T1" else 187))}" font-family="sans-serif" font-size="4" fill="#183A43">{i}'+(' MIR' if mirror else '')+'</text>')
svg.append('<path d="M 453 291 v 4 m 0 -2 h 100 m 0 -2 v 4" fill="none" stroke="#183A43" stroke-width="0.3"/><text x="481" y="289" font-size="4">100 mm</text></svg>');(p/'artwork_1to1.svg').write_text('\n'.join(svg))
