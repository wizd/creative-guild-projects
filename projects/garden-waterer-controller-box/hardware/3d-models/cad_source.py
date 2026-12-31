"""GROW 02 | two-zone irrigation controller | MIT | mm, positive Y up on wall.
The three outputs are manufactured parts. See README for seals and bought hardware.
"""
import cadquery as cq

PARAMS = dict(
    width=120., depth=80., height=50., cover=4., corner=7.,
    bay_w=52., bay_d=26., wall=2.6, floor=2.6,
    lip=5.2, lip_h=3.4, groove=2.5, groove_h=1.5, cord=2.,
    cover_inset=7.2, cover_post=9.6, screw_x=8., right_inset=18.5, lower_inset=9.35,
    bevel=.5, top_round=.65, gusset=2.6, gusset_run=14., mark_size=5.2, mark_depth=.5,
    pilot=2.4, screw_clear=3.6, pilot_h=13.,
    water_d=14.4, water_pitch=24., water_z=21., water_h=38., water_t=3.6,
    drain_w=8., drain_h=5.,
    gland_d=12.8, lower_x=(14.5,35.), lower_z=28., side_y=-1.6, side_z=27.,
    dc_d=8.4, dc_y=-19.8, dc_z=22., usb_d=16.4, usb_y=20.4, usb_z=28.,
    mark_z=9., channel_z=33., mark_font='DejaVu Sans',
    relay_xy=(-22.,12.), relay_pitch=(44.,30.), esp_xy=(24.,2.), esp_pitch=(22.,45.),
    pcb_z=10., post_d=6., board_pilot=2., board_hole_depth=6.8,
    term_xy=(45.,-1.), term_size=(10.,26.), term_gap=.5, fence=1.6, fence_h=2.,
    clip_w=26., clip_l=66., clip_t=3.6, clip_x=21., rail_w=35., rail_t=1.,
    rail_gap=.35, rail_zgap=.45, jaw=3., bite=2.6, hook_t=2.4,
    clip_pitch=54., clip_boss=9., clip_boss_h=8.4, clip_pilot_h=6.2,
)


def perimeter(p, inset=0., z=0.):
    a,b=p['width']/2,p['depth']/2
    u,v=p['bay_w']-a,p['bay_d']-b
    r=p['corner']
    i=inset
    t=r-i
    # Tangent arcs with a common centre for all offsets, including the inside bend.
    return (cq.Workplane('XY',origin=(0,0,z)).moveTo(-a+r,b-i)
            .lineTo(a-r,b-i).radiusArc((a-i,b-r),t)
            .lineTo(a-i,-b+r).radiusArc((a-r,-b+i),t)
            .lineTo(u+r,-b+i).radiusArc((u+i,-b+r),t)
            .lineTo(u+i,v-r).radiusArc((u-r,v+i),-(r+i))
            .lineTo(-a+r,v+i).radiusArc((-a+i,v+r),t)
            .lineTo(-a+i,b-r).radiusArc((-a+r,b-i),t).close())


def screws(p):
    a,b=p['width']/2,p['depth']/2
    u,v=p['bay_w']-a,p['bay_d']-b
    i=p['cover_inset']
    return [(-a+i,b-i),(p['screw_x'],b-i),(a-p['right_inset'],b-i),
            (a-p['lower_inset'],-b+i),(u+i,-b+i),(u+i,v-p['corner']),(-a+i,v+i)]


def boards(p):
    return [(p[key+'_xy'][0]+sx*p[key+'_pitch'][0]/2,
             p[key+'_xy'][1]+sy*p[key+'_pitch'][1]/2)
            for key in ('relay','esp') for sx in (-1,1) for sy in (-1,1)]


def pins(pts,d,z,dz):
    return cq.Workplane('XY',origin=(0,0,z)).pushPoints(pts).circle(d/2).extrude(dz)


def block(x,y,z,w,d,h):
    return cq.Workplane('XY',origin=(x,y,z)).box(w,d,h,centered=(True,True,False))


def side_ports(p):
    return [(p[k+'_y'],p[k+'_z'],p['gland_d' if k=='side' else k+'_d']) for k in ('dc','side','usb')]


def water_x(p):
    return [(p['bay_w']-p['width']+s*p['water_pitch'])/2 for s in (-1,1)]


def rail(p):
    x=p['clip_x']
    w,l,t=p['clip_w'],p['clip_l'],p['clip_t']
    q=p['rail_w']/2+p['rail_gap']
    k=q+p['jaw']
    f=q-p['bite']
    z=t+p['rail_t']+p['rail_zgap']
    m=z+p['hook_t']
    # Continuous grooves for end loading. Screw heads are outside the rail footprint.
    half=[(l/2,0),(l/2,-t),(k,-t),(k,-m),(f,-m),(f,-z),(q,-z),(q,-t)]
    profile=half+[(-y,h) for y,h in half[::-1]]
    clip=cq.Workplane('YZ',origin=(x-w/2,0,0)).polyline(profile).close().extrude(w)
    points=[(x,s*p['clip_pitch']/2) for s in (-1,1)]
    clip=clip.edges('|Z').filter(lambda e: abs(e.Center().y)>k).fillet(p['jaw'])
    return clip.cut(pins(points,p['screw_clear'],1,-t-2)),points


def legend(p,plane,origin,name):
    return cq.Workplane(plane,origin=origin).text(name,p['mark_size'],-p['mark_depth']-.1,
               font=p['mark_font'],kind='bold',combine=False).val()


def build(p):
    a,b=p['width']/2,p['depth']/2
    w,h=p['wall'],p['height']-p['cover']
    r,lip=p['corner'],p['lip']
    f=p['floor']
    u,v=p['bay_w']-a,p['bay_d']-b
    margin=(lip-p['groove'])/2
    assert margin>=1.2 and r>lip>w and p['lip_h']>p['groove_h']
    assert p['clip_pilot_h']<=p['clip_boss_h']-2
    assert 0 < p['groove_h'] < p['cord'] and p['cord'] < p['groove']
    assert p['rail_w']>2*p['bite'] and p['clip_l']>p['clip_pitch']+p['screw_clear']
    assert p['board_hole_depth'] < p['pcb_z']-1.2 and p['pilot_h'] < h-f
    # Straight walls with a 45 degree flare under the sealing land.
    z=h-p['lip_h']
    low=z-(lip-w)
    outside=perimeter(p).extrude(h)
    inner=perimeter(p,w,f).extrude(low-f)
    slant=cq.Solid.makeLoft([perimeter(p,w,low).val(),perimeter(p,lip,z).val()],ruled=True)
    body=outside.cut(inner).cut(slant).cut(perimeter(p,lip,z).extrude(h-z+1))
    lid=perimeter(p,0,h).extrude(p['cover'])
    pts=screws(p)
    body=body.union(pins(pts,p['cover_post'],f-.5,h-f+.5))
    body=body.cut(pins(pts,p['pilot'],h+1,-1-p['pilot_h']))
    lid=lid.cut(pins(pts,p['screw_clear'],h-1,p['cover']+2))
    ring=perimeter(p,margin,h-p['groove_h']).extrude(p['groove_h']+1).cut(
        perimeter(p,lip-margin,h-p['groove_h']-1).extrude(p['groove_h']+3))
    body=body.cut(ring)
    # Open, drained, non-pressurised bracket, flush with the main housing.
    wt=p['water_t']
    wet=block(-a+(p['bay_w']+r)/2,-b+(p['bay_d']+r)/2,0,p['bay_w']+r,p['bay_d']+r,f)
    front=block(-a+(p['bay_w']+r)/2,-b+wt/2,0,p['bay_w']+r,wt,p['water_h'])
    body=body.union(wet).union(front)
    # Tie the exposed end of the water bracket to the backplate.
    root=-b+wt
    brace=(cq.Workplane('YZ',origin=(-a,0,0)).polyline([(root,f),(root,p['water_h']-p['gusset']),
              (root+p['gusset_run'],f)]).close().extrude(p['gusset']))
    body=body.union(brace)
    body=body.edges('|Z').filter(lambda e:e.Center().x < -a+.01 and e.Center().y < -b+.01).fillet(p['gusset']-.5)
    body=body.faces('<Z').edges().chamfer(p['bevel'])
    lid=lid.edges('>Z').filter(lambda e:e.geomType()!='CIRCLE' or e.radius()>p['screw_clear']/2+.1).fillet(p['top_round'])
    for x in water_x(p):
        body=body.cut(cq.Workplane('XZ',origin=(x,-b-1,p['water_z'])).circle(p['water_d']/2).extrude(-wt-2))
        body=body.cut(block(x,-b+wt/2,f,p['drain_w'],wt+2,p['drain_h']))
    for x in p['lower_x']:
        body=body.cut(cq.Workplane('XZ',origin=(x,-b-1,p['lower_z'])).circle(p['gland_d']/2).extrude(-w-2))
    for y,zh,d in side_ports(p):
        body=body.cut(cq.Workplane('YZ',origin=(a+1,y,zh)).circle(d/2).extrude(-w-2))
    # Electrically isolated blind fixings. DIN pilot holes are bored from the back.
    clip,mounts=rail(p)
    body=body.union(pins(mounts,p['clip_boss'],f-.5,p['clip_boss_h']-f+.5))
    body=body.cut(pins(mounts,p['pilot'],-1,p['clip_pilot_h']+1))
    body=body.union(pins(boards(p),p['post_d'],f-.5,p['pcb_z']-f+.5))
    body=body.cut(pins(boards(p),p['board_pilot'],p['pcb_z']+1,-1-p['board_hole_depth']))
    tx,ty=p['term_xy']
    tw,td=[e+2*p['term_gap'] for e in p['term_size']]
    s=p['fence']
    lipstop=block(tx,ty,f-.5,tw+2*s,td+2*s,p['fence_h']+.5).cut(block(tx,ty,0,tw,td,h))
    body=body.union(lipstop)
    for xs,level,labels in [(water_x(p),p['channel_z'],('01','02')),(p['lower_x'],p['mark_z'],('V1','V2'))]:
        for x,label in zip(xs,labels):
            body=body.cut(legend(p,'XZ',(x,-b-.1,level),label))
    for (y,_,_),label in zip(side_ports(p),('12V','AUX','USB-C')):
        body=body.cut(legend(p,'YZ',(a+.1,y,p['mark_z']),label))
    return {'base':dict(shape=body,color='#14766F'),
            'clear_lid':dict(shape=lid,color='#BEE4EB'),
            'din_clip':dict(shape=clip,color='#F3A53A',print_rotate=[0,90,0])}
