"""Reference geometry for purchased components. Dimensions in mm. MIT."""
from model import *
STEEL='#A6B7C5'; RUBBER='#192839'; DARK='#0A1421'; SILVER='#D3DFE3'; COPPER='#FF8956'
# Stock sizes, separate from printable parameters. Threads shown at clearance/core diameter.
STOCK=dict(bar=(3,135,12),bolt=45,shaft=5,pin_len=20,ring_od=50,ring_id=40,ring_h=1.6,
           filter=(177,87.4,1),pad_w=11,pad_l=67,stop_pad=(9,1.5,12),
           damping=.70,fan_hub=14,fan_open=38.3,fan_shank=3.7,fan_head=7.6,fan_head_h=2.25)

def tube(x,y,z,od,id,h):
    return cq.Workplane('XY',origin=(x,y,z)).circle(od/2).circle(id/2).extrude(h)

def hardware(p,stock=STOCK):
    d=SimpleNamespace(**p); f=SimpleNamespace(**stock); a=d.angle; out={}
    def add(n,s,col,deck=False):
        if deck: s=rx(s,a).translate((0,0,d.axle))
        out[n]=dict(shape=s,color=col)
    def ax(s,x,y,z,sign): return s.rotate((0,0,0),(0,1,0),sign*90).translate((sign*x,y,z))
    def nut(x,y,z,across,t,bore_d):
        return cq.Workplane('XY',origin=(x,y,z)).polygon(6,across/cos(pi/6)).circle(bore_d/2).extrude(t)
    def cap(x,y,z,od,t,hex_width):
        return hole(x,y,z,od/2,t).edges('>Z').fillet(.5).cut(cq.Workplane('XY',origin=(x,y,z+t/2)).polygon(6,hex_width/cos(pi/6)).extrude(t))
    Y,Z,y,z,b=kinematics(d,a)
    edge=d.half-d.rail; rx0=d.half-d.rail/2; bx=d.half+d.gap+d.base/2; sx=bx+d.base/2+d.gap+d.stay_w/2
    upper=d.depth/2; seat=d.bridge_top; floor=seat-d.fan_depth-f.damping+d.grommet_sink
    for i,l in [(-1,'L'),(1,'R')]:
        for j,cy in enumerate([46,147]):
            add('grip_'+l+str(j),box(f.pad_w,f.pad_l,d.pad,i*rx0,cy,upper+d.pad/2,4).edges('>Z').fillet(.65),RUBBER,True)
        add('bar_'+l,box(*f.bar,i*rx0,d.strip_y,-upper+f.bar[2]/2+.15),STEEL,True)
        claw_x=edge-d.gap-d.claw_w/2
        pad=box(*f.stop_pad,i*claw_x,d.claw_r+f.stop_pad[1]/2,16-(d.adjust if d.low_stop else 0))
        add('lip_'+l,rx(pad,0 if a else 90),RUBBER,True)
        for j,cy in enumerate([5,135]): add('foot_'+l+str(j),box(11,22,d.foot,i*bx,cy,d.foot/2,3),RUBBER)
        for name,start,end,yy,zz in [('toe',claw_x-d.claw_w/2,bx+d.base/2,0,d.axle),('back',edge,sx+d.stay_w/2,Y,Z)]:
            n=name+'_'+l
            add(n+'_bolt',ax(hole(0,0,0,f.shaft/2,f.bolt),start,yy,zz,i),STEEL)
            add(n+'_head',ax(cap(0,0,0,9.5,3,3),-start,yy,zz,-i),STEEL)
            add(n+'_nut',ax(nut(0,0,0,8,5,5.2),end,yy,zz,i),STEEL)
        for j,pos in enumerate([edge-d.gap,d.half]):
            add('shim_'+l+str(j),ax(tube(0,0,0,10,5.2,d.gap),pos,0,d.axle,i),DARK)
        add('sleeve_'+l,ax(tube(0,0,0,8,5.3,sx-d.stay_w/2-d.half),d.half,Y,Z,i),STEEL)
        add('seat_pin_'+l,ax(hole(0,0,0,d.pin/2,f.pin_len),sx+d.stay_w/2-f.pin_len,y,z,i),SILVER)
        for j in [-1,1]:
            mx=i*d.latch_x; my=d.fan_y+j*(d.case_d/2+d.ear_y)
            for k in [-1,1]:
                add('mag_'+l+str(j)+'_'+str(k),hole(mx,my,seat+(d.mag_depth-d.mag_t if k>0 else -d.mag_depth),4,d.mag_t),STEEL,True)
        fx=i*d.fan_pitch/2; fy=d.fan_y
        shell=box(d.fan,d.fan,d.fan_depth,fx,fy,floor+d.fan_depth/2,4).cut(hole(fx,fy,floor-1,f.fan_open,d.fan_depth+2))
        for u in [-1,1]:
            for v in [-1,1]:
                xx=fx+u*d.fan_holes/2; yy=fy+v*d.fan_holes/2; name=l+str(u)+'_'+str(v)
                shell=shell.cut(hole(xx,yy,floor-1,2.14,d.fan_depth+2))
                add('isolator_'+name,tube(xx,yy,floor+d.fan_depth,8,4.4,f.damping),RUBBER,True)
                fastener=cap(xx,yy,seat+d.cover,f.fan_head,f.fan_head_h,2.5).union(hole(xx,yy,seat+d.cover-10,f.fan_shank/2,10.2))
                add('fastener_'+name,fastener,STEEL,True)
        add('fan_'+l,shell,DARK,True)
        add('motor_'+l,hole(fx,fy,floor+1,f.fan_hub,12.5),RUBBER,True)
        vanes=[]
        for k in range(9):
            vane=(cq.Workplane('XY').moveTo(14.2,-2).threePointArc((25,-3.5),(36,-.8))
                  .threePointArc((35,7),(31,16)).threePointArc((25,8),(14,4)).close().extrude(6)
                  .rotate((0,0,0),(0,0,1),40*k).translate((fx,fy,floor+5)))
            vanes.append(vane.val())
        add('impeller_'+l,cq.Compound.makeCompound(vanes),'#6C8A9C',True)
    add('screen',box(*f.filter,0,d.fan_y,d.track_bottom+f.filter[2]/2,1),'#54697B',True)
    # A folding horizontal dock. Keep the outer circle on the desk via a silicone foot.
    wx=bx+(1 if a else -1)*d.wing_len; wy=d.wing_y; wz=d.wing_floor+d.wing_t
    add('dock_pad',hole(wx,wy,0,26,d.wing_floor),RUBBER)
    def on_leaf(s):
        return rx(s,d.dock_angle if a else 0).translate((wx,wy-d.leaf_half,wz+d.hinge_tape))
    add('dock_magnet',on_leaf(tube(0,d.leaf_half,d.leaf_t,f.ring_od,f.ring_id,f.ring_h-.35).edges('>Z').fillet(.45)),DARK)
    add('dock_face',on_leaf(tube(0,d.leaf_half,d.leaf_t+f.ring_h-.35,f.ring_od-2,f.ring_id+2,.35)),TEAL)
    add('pivot_shim',tube(bx,wy,wz,10,4.4,d.heel_under-wz),RUBBER)
    add('pivot_nut',nut(bx,wy,d.heel_top,7,4.5,4.2),STEEL)
    taper=cq.Solid.makeCone(4,2,2,cq.Vector(bx,wy,d.wing_floor))
    add('pivot_screw',hole(bx,wy,d.wing_floor+1.9,2,16.1).union(taper),SILVER)
    return out
