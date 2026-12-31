"""PipoCube | Creative Guild #59 | MIT | all dimensions in mm, front = -Y."""
import math
import cadquery as cq

PARAMS = dict(size=54., clip=9., corner=3.2, lower=10., light=2., deck=21.4, height=24.,
              pad_size=35., pad_clip=8.4, pad_corner=5.2, bond=.15,
              inside_x=42.9, inside_y=43.2, inside_r=1.3, floor=1.8, roof=2.,
              slot_w=2.3, slot_l=22.4, slot_x=23.8, slot_r=.95,
              case_x=14.5,case_y=24.15,clear=2.4,pilot=1.6,head_d=4.0,head_h=1.8,tap=5.4,
              pcb=42.,pitch=36.,post_d=5.2,post_z=12.9,pcb_t=1.6,pcb_tap=6.,
              nut_af=11.55,nut_od=17.,nut_base=1.4,nut_z=5.6,stud=6.9,
              rail_x=11.4,rail_w=4.,rail_l=33.,shield_x=30.,shield_y=36.,shield_t=1.2,
              glue=.1,cell_x=30.,cell_y=35.,cell_t=5.,foam=.3,
              usb_x=-3.6,usb_z=16.1,usb_w=13.2,usb_h=5.8,usb_r=2.1,
              key_x=7.8,key_z=16.5,key_d=5.,key_gap=.3,key_inset=.7,flange=7.4,flange_t=1.4,
              fsr=18.,fsr_clear=.4,fsr_depth=.6,tail_w=8.4,tail_y=13.9,tail_l=4.,
              flex_r=12.4,flex_depth=.6,puck=11.6,key_reach=21.9,key_travel=.75,
              pocket=1.3,bezel_d=6.4,front_r=.45,flange_h=5.8,
              bottom_bevel=.45,seam=.26,halo_round=.28,top_round=1.45,pad_round=1.3,
              grip_r=.78,grip_cut=.4,grip_pitch=2.08,grip_land=1.45,
              engrave=.38,stroke=.62,tracking=1.53,letter_scale=1.02,legend_y=-22.5,
              mark_pitch=2.5,mark_y=22.3,mark_mid=3.5,mark_major=2.3,mark_minor=1.4,mark_width=.78,
              trim_offset=.8,trim_w=1.05,tread=2.6,tread_w=.85,relief=.35,
              wave=[3.6,7.2,12.,6.6,14.8,9.5,4.4],wave_w=1.8,wave_pitch=3.05)


def pin(x,y,z,d,t):
    return cq.Workplane('XY',origin=(x,y,z)).circle(d/2).extrude(t)


def side(x,y,z,d,l):
    return cq.Workplane('XZ',origin=(x,y,z)).circle(d/2).extrude(l)


def features(p,a,b,c,d):
    q=p['lower']; j=q+p['light']; top=p['deck']; seat=top+p['bond']
    front=-p['size']/2; floor=p['floor']; rail=p['nut_z']; ix=p['pitch']/2
    for sx in [-1,1]:
        a=a.union(box(sx*p['rail_x'],0,floor-.1,p['rail_w'],p['rail_l'],rail-floor+.1,.8))
        for sy in [-1,1]:
            x=sx*p['case_x']; y=sy*p['case_y']
            drill=pin(x,y,-1,p['clear'],j+2)
            a=a.cut(drill).cut(pin(x,y,-1,p['head_d'],p['head_h']+1))
            b=b.cut(drill); c=c.cut(pin(x,y,j-1,p['pilot'],p['tap']+1))
            x=sx*ix; y=sy*ix
            a=a.union(pin(x,y,floor-.1,p['post_d'],p['post_z']-floor+.1))
            a=a.cut(pin(x,y,p['post_z']-p['pcb_tap'],p['pilot'],p['pcb_tap']+1))
    a=a.union(pin(0,0,floor-.5,p['nut_od'],rail-floor+.5))
    socket=cq.Workplane('XY',origin=(0,0,p['nut_base'])).polygon(6,p['nut_af'],circumscribed=True).extrude(rail)
    a=a.cut(socket).cut(pin(0,0,-1,p['stud'],rail+2))
    shield=box(0,0,rail+p['glue'],p['shield_x'],p['shield_y'],p['shield_t'],1.5)
    opening=(cq.Workplane('XZ',origin=(p['usb_x'],0,p['usb_z'])).rect(p['usb_w'],p['usb_h'])
             .extrude(-front+1).edges('|Y').fillet(p['usb_r']))
    c=c.cut(opening)
    x=p['key_x']; z=p['key_z']; reach=-p['key_reach']; t=p['flange_t']; gap=p['key_gap']
    c=c.cut(side(x,0,z,p['key_d']+gap*2,1-front))
    def flats(tool,half):
        return tool.intersect(box(x,0,z-half,p['size'],p['size']*2,2*half))
    c=c.cut(flats(side(x,0,z,p['flange']+gap*2,-reach+t),p['flange_h']/2+gap))
    c=c.cut(side(x,front+p['pocket'],z,p['bezel_d'],p['pocket']+1))
    k=flats(side(x,reach,z,p['flange'],t),p['flange_h']/2).union(side(x,reach-t+.1,z,p['key_d'],reach-t+.1-front-p['key_inset']))
    c=c.cut(pin(0,0,top-p['fsr_depth'],p['fsr']+2*p['fsr_clear'],2))
    c=c.cut(box(0,p['tail_y']/2,top-p['fsr_depth'],p['tail_w'],p['tail_y'],2))
    c=c.cut(box(0,p['tail_y'],top-p['roof']-1,p['tail_w'],p['tail_l'],p['roof']+2,.65))
    groove=cq.Workplane('XY',origin=(0,0,seat-1)).circle(p['flex_r']).circle(p['puck']/2).extrude(p['flex_depth']+1)
    d=d.cut(groove)
    return a,b,c,d,shield,k


def octagon(w,clip,r,z,t):
    a=w/2; b=a-clip
    return (cq.Workplane('XY',origin=(0,0,z)).polyline([(a,b),(b,a),(-b,a),(-a,b),
            (-a,-b),(-b,-a),(b,-a),(a,-b)]).close().extrude(t).edges('|Z').fillet(r))


def box(x,y,z,w,d,t,r=0):
    b=cq.Workplane('XY',origin=(x,y,z)).box(w,d,t,centered=(True,True,False))
    return b.edges('|Z').fillet(r) if r else b


def parallel_pad(p,offset,z,t):
    return octagon(p['pad_size']+2*offset,p['pad_clip']+(2-math.sqrt(2))*offset,
                   p['pad_corner']+offset,z,t)


def legend(p,z):
    # Simple custom monoline lettering keeps the build independent of system fonts.
    paths={'P': [[(0,0),(0,3),(1.6,3),(2,2.6),(2,1.9),(1.6,1.5),(0,1.5)]],
           'I': [[(0,0),(0,3)]],
           'O': [[(.4,0),(1.6,0),(2,.4),(2,2.6),(1.6,3),(.4,3),(0,2.6),(0,.4),(.4,0)]],
           'C': [[(2,.3),(1.6,0),(.4,0),(0,.4),(0,2.6),(.4,3),(1.6,3),(2,2.7)]],
           'U': [[(0,3),(0,.5),(.5,0),(1.5,0),(2,.5),(2,3)]],
           'B': [[(0,0),(0,3),(1.6,3),(2,2.6),(2,1.9),(1.6,1.5),(0,1.5)],
                 [(1.6,1.5),(2,1.1),(2,.4),(1.6,0),(0,0)]],
           'E': [[(2,3),(0,3),(0,0),(2,0)],[(0,1.5),(1.55,1.5)]]}
    from manifold3d import CrossSection as CS
    letters='PIPOCUBE'; s=p['letter_scale']; k=p['tracking']; y=p['legend_y']-1.5*s
    x=-(14*s+7*k)/2; out=[]
    for ch in letters:
        face=CS(); dot=CS.circle(p['stroke']/2,12)
        for path in paths[ch]:
            pts=[dot.translate((x+u*s,y+v*s)) for u,v in path]
            for a,b in zip(pts,pts[1:]):
                face=face+CS.batch_hull([a,b])
        wp=cq.Workplane('XY',origin=(0,0,z-p['engrave']))
        for loop in face.simplify(.001).to_polygons():
            wp=wp.polyline([tuple(pt) for pt in loop]).close()
        out.append(wp.extrude(1).val()); x+=k+(0 if ch=='I' else 2*s)
    return cq.Compound.makeCompound(out)


def finish(p,a,b,c,d,k):
    top=p['deck']; h=p['height']; z=top-p['engrave']; f=p['size']/2
    # The cuts stop on both sides of the lens. The diagonal lands carry the grip.
    cutters=[]
    for angle in (45,135,225,315):
        for i in range(-2,3):
            x=(p['size']-p['clip'])/math.sqrt(2)+p['grip_r']-p['grip_cut']
            for start,end in [(p['grip_land'],p['lower']-p['grip_land']),
                              (p['lower']+p['light']+p['grip_land'],top-p['grip_land'])]:
                tool=pin(x,i*p['grip_pitch'],start,2*p['grip_r'],end-start).edges().fillet(.48)
                cutters.append(tool.rotate((0,0,0),(0,0,1),angle).val())
    grips=cq.Compound.makeCompound(cutters)
    a=a.cut(grips); c=c.cut(grips)
    border=parallel_pad(p,p['trim_offset']+p['trim_w'],z,1).cut(parallel_pad(p,p['trim_offset'],z-1,3))
    c=c.cut(border).cut(legend(p,top))
    marks=[]
    for i in range(-3,4):
        length=p['mark_mid'] if i==0 else (p['mark_major'] if abs(i)==3 else p['mark_minor'])
        marks.append(box(i*p['mark_pitch'],p['mark_y'],z,p['mark_width'],length,1,.32).val())
    c=c.cut(cq.Compound.makeCompound(marks))
    # The pressure pad prints face down. Negative relief leaves a continuous first layer around each groove.
    z=h-p['relief']; inset=p['tread']; lw=p['tread_w']
    track=parallel_pad(p,-inset,z,1).cut(parallel_pad(p,-inset-lw,z-1,3))
    d=d.cut(track)
    for i,length in enumerate(p['wave']):
        tool=box((i-len(p['wave'])//2)*p['wave_pitch'],0,z,p['wave_w'],length,1,p['wave_w']/2-.01)
        d=d.cut(tool)
    k=k.faces('<Y').edges().fillet(p['front_r'])
    return a,b,c,d,k


def build(p):
    q=p['lower']; j=q+p['light']; top=p['deck']; h=p['height']; seat=top+p['bond']
    if p['post_z']-sum(p[n] for n in ('nut_z','glue','shield_t','foam','cell_t')) < .5:
        raise ValueError('Battery clearance under PCB < 0.5 mm')
    if p['pitch']+p['post_d'] >= min(p['inside_x'],p['inside_y']) or p['pcb'] >= min(p['inside_x'],p['inside_y']):
        raise ValueError('Check board and post pattern against cavity')
    if min(p['slot_x']-p['inside_x']/2,p['size']/2-p['slot_x'])-p['slot_w']/2 < 1.19:
        raise ValueError('Strap wall < 1.2 mm')
    if p['key_reach']-p['key_travel'] < p['pcb']/2+.1:
        raise ValueError('Key travel reaches PCB edge')
    def frame(z,t):
        return octagon(p['size'],p['clip'],p['corner'],z,t)
    def core(z,t):
        return box(0,0,z,p['inside_x'],p['inside_y'],t,p['inside_r'])
    a=frame(0,q).edges('<Z').chamfer(p['bottom_bevel']).edges('>Z').chamfer(p['seam']).cut(core(p['floor'],q))
    b=frame(q,p['light']).edges('not |Z').fillet(p['halo_round']).cut(core(q-1,p['light']+2))
    c=frame(j,top-j).edges('>Z').fillet(p['top_round']).edges('<Z').chamfer(p['seam']).cut(core(j-1,top-j-p['roof']+1))
    d=octagon(p['pad_size'],p['pad_clip'],p['pad_corner'],seat,h-seat).edges('>Z').fillet(p['pad_round']).edges('<Z').chamfer(.35)
    for s in [-1,1]:
        tool=box(s*p['slot_x'],0,-1,p['slot_w'],p['slot_l'],h+2,p['slot_r'])
        a=a.cut(tool); b=b.cut(tool); c=c.cut(tool)
    a,b,c,d,shield,k=features(p,a,b,c,d)
    a,b,c,d,k=finish(p,a,b,c,d,k)
    return dict(tray=dict(shape=a,color='#273348'),halo=dict(shape=b,color='#34e1d7'),
                deck=dict(shape=c,color='#354258',print_rotate=[180,0,0]),
                pad=dict(shape=d,color='#ff602d',print_rotate=[180,0,0]),
                shield=dict(shape=shield,color='#7a8a96'),
                key=dict(shape=k,color='#ff602d',print_rotate=[-90,0,0]))
