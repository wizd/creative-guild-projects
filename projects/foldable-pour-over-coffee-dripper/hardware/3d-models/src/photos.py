"""Render from the release directory. Optional props are for scale only, never exported as parts."""
import numpy as np
import cadquery as cq
import trimesh as tm
import sys, json
from studio import render
from math import pi,cos,sin,sqrt
from pathlib import Path
p=json.load(open('src/params.json')); orange='#EB682A'; pine='#145253'; mint='#7BC1A9'; steel='#A7B4B6'

def piece(shape):
    if isinstance(shape,cq.Workplane): shape=shape.val()
    v,f=shape.tessellate(.02,.075); return tm.Trimesh([pt.toTuple() for pt in v],f)

def moved(m,x=0,y=0,z=0,a=0):
    m=m.copy();m.apply_transform(tm.transformations.rotation_matrix(np.radians(a),[0,0,1]));m.apply_translation((x,y,z));return m

def shift(group,*t):return [(moved(m,*t),c,r) for m,c,r in group]
def source(name):
    scene=tm.load(name+'.glb'); meshes={}
    for k,m in scene.geometry.items():
        m.apply_transform(tm.transformations.rotation_matrix(pi/2,[1,0,0]));meshes[k]=m
    return meshes
op=source('assembly');fold=source('folded')

def part(name,src=op):
    color=orange if name.startswith('lower') or name=='dose_clip' else mint if name.startswith('upper') or name=='fan_lid' else pine
    return [(src[name],color,.55)]
def stand():return sum((part(k) for k in fold),[])
def disc():return sum((part(k,fold) for k in fold),[])
def folio():return shift(part('folio')+part('fan_lid'),-p['case_x'],-p['case_y'])
def scoop():return shift(part('dose_clip'),-p['scoop_x'],-p['scoop_y'])

def hardware():
    # Indicative flush screw heads, magnet faces and pivot spacers.
    r=p['leg_r']; e=p['leaf']+p['hinge_gap']/2; z=p['tray_h']+(p['height']-p['pack_h'])/2
    head=cq.Solid.makeCone(3.15,1.5,1.65,(r,e-.1,z),(0,-1,0))
    recess=cq.Workplane('XZ',origin=(r,e+.1,z)).polygon(6,2.31).extrude(1.1).val()
    disc=cq.Solid.makeCylinder(3,2,(p['magnet_r'],0,p['tray_h']-.15),(0,0,-1))
    set1=[(piece(head.cut(recess)),steel,2.2),(piece(disc.rotate((0,0,0),(0,0,1),60)),steel,2)]
    set1+=shift(set1[:1],0,0,-p['lock_pitch'])
    return sum((shift(set1,0,0,0,j) for j in (0,120,240)),[])

def brew():
    # A ceramic mug, a double-wall conical insert with a paper liner and coffee.
    mug=(cq.Workplane('XZ').moveTo(0,0).lineTo(35,0).threePointArc((39.24,1.76),(41,6)).lineTo(41,93)
        .threePointArc((39,95),(37,93)).lineTo(37,10).threePointArc((35.54,6.46),(32,5)).lineTo(0,5).close().revolve()).val()
    loop=(cq.Workplane('XZ').center(-41,53).ellipse(28,31).extrude(6,both=True).cut(cq.Workplane('XZ').center(-41,53).ellipse(19,22).extrude(8,both=True)))
    loop=loop.edges().fillet(3.4).val().cut(cq.Solid.makeCylinder(40,99))
    coffee=cq.Solid.makeCylinder(37,31,(0,0,5))
    z=p['height']-p['pack_h']+p['tray_h']-p['throat']*sqrt(3)
    cone=(cq.Workplane('XZ').polyline([(6,z+6*sqrt(3)),(52,z+52*sqrt(3)),(52,z+52*sqrt(3)+2),(50,z+52*sqrt(3)+2),(5,z+7*sqrt(3))]).close().revolve())
    collar=cq.Solid.makeTorus(52,1.7,(0,0,z+52*sqrt(3)+1))
    paper=(cq.Workplane('XZ').polyline([(2,z+8),(54,z+8+52*sqrt(3)),(53.45,z+8+52*sqrt(3)),(1.45,z+8)]).close().revolve())
    grounds=cq.Solid.makeCone(2,39,37*sqrt(3),(0,0,z+10))
    return shift([(piece(mug),'#FFE6BB',.75),(piece(loop),'#FFE6BB',.75),(piece(coffee),'#48230F',1.)],0,0,p['floor'])+[(piece(cone),'#848D90',1.5),(piece(collar),'#CFD4D2',2),(piece(paper),'#FFECD4',.15),(piece(grounds),'#4F2C1E',.18)]

def beans():
    a=tm.creation.icosphere(3);a.apply_scale([5.3,3.45,2.38]);v=a.vertices.copy();v[:,2]-=1.3*np.exp(-((v[:,1]-.35*np.sin(v[:,0]))/.53)**2)*np.maximum(0,v[:,2]/2.38);a.vertices=v
    return [(moved(a,x,y,2.38,t),c,.3) for x,y,t,c in [(0,0,35,'#542B1C'),(8,8,100,'#683923'),(13,-5,72,'#653424'),(24,3,-16,'#401F17')]]

def images():
    opened=stand()+hardware(); packed=disc()
    hero=shift(opened,-76,6,0,-13)+shift(packed,49,-61,0,-10)+shift(folio(),91,33,0,-9)+shift(scoop(),-92,-94,0,-24)+shift(beans(),-51,-88)
    yield 'thumbnail',hero,1920,1440,37,0
    yield 'deployed',shift(opened,0,0,0,-14),1500,1500,32,0
    yield 'stowed',shift(packed,0,0,0,-18),1500,1125,39,0
    yield 'inside',shift(part('crown',fold)+sum((part(k,fold) for k in fold if k.startswith(('upper','lower'))),[]),-62,0,0,-14)+shift(part('basin'),62,0),1760,990,62,0
    yield 'use',shift(opened,0,0,0,-15)+brew()+shift(beans(),-77,-40),1440,1600,22,0
    yield 'accessories',shift(folio(),0,-46,0,-8)+shift(scoop(),-54,-55,0,-15)+shift(beans(),-99,-21),1600,1200,56,0
    yield 'joint',shift(part('basin'),0,0)+shift(sum((part(k) for k in fold if k.startswith(('upper','lower'))),[])+hardware()[:1]+hardware()[2:4]+[hardware()[5]]+[hardware()[6]]+[hardware()[8]],0,0,24)+shift(part('crown'),0,0,48),1280,1600,33,-20

if __name__=='__main__':
    quick='quick' in sys.argv
    for label,items,w,h,angle,az in images():
        if 'all' not in sys.argv and label not in sys.argv:continue
        dest='thumbnail.png' if label=='thumbnail' else 'renders/'+label+'.png'
        if quick:dest='../work/'+label+'_test.png'
        render(items,dest,w//2 if quick else w,h//2 if quick else h,angle=angle,quality=26 if quick else 80,ss=1. if quick else 1.55,az=az)
