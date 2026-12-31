# MIT 2026 Creative Guild Contributors | registration drawings in actual millimetres
from pathlib import Path
p=Path(__file__).resolve().parents[1]/'templates';p.mkdir(exist_ok=True)
for mode,w,h,cx,cy in [('base',297,420,148.5,180),('rotor',210,297,105,134)]:
    a=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}mm" height="{h}mm" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="white"/><g font-family="sans-serif" fill="#122f33">'];add=a.append
    def text(x,y,s,size=3.6,center=False):add(f'<text x="{x}" y="{y}" text-anchor="{"middle" if center else "start"}" font-size="{size}">{s}</text>')
    def label(x,y,s):text(cx+x,cy-y,s,3.1,True)
    def line(x,y,X,Y,sw=.16):add(f'<path d="M{x},{y} L{X},{Y}" stroke="#486165" stroke-width="{sw}"/>')
    def cross(x,y):
        x+=cx;y=cy-y;line(x-2,y,x+2,y);line(x,y-2,x,y+2)
    def circle(x,y,r,glue=False):add(f'<circle cx="{cx+x}" cy="{cy-y}" r="{r}" fill="none" stroke="{"#b14f20" if glue else "#19484b"}" stroke-width="{.34 if glue else .18}"/>')
    def box(x,y,dx,dy,glue=False):add(f'<rect x="{cx+x-dx/2}" y="{cy-y-dy/2}" width="{dx}" height="{dy}" fill="none" stroke="{"#b14f20" if glue else "#19484b"}" stroke-width="{.34 if glue else .18}"/>')
    text(12,16,'ZENSAND MINI    /    '+mode.upper(),6.2);text(12,24,'TOP VIEW     •     1 : 1     •     mm     /     '+('A3' if mode=='base' else 'A4')+'     /     100% actual size');R=117.64 if mode=='base' else 86;circle(0,0,R);line(cx-R-4,cy,cx+R+4,cy);line(cx,cy-R-4,cx,cy+R+4);label(0,R+8,'+Y    /    REAR' if mode=='base' else '+Y    /    MOTOR SIDE');label(R-10,-6,'+X')
    if mode=='base':
        circle(0,0,114);circle(0,0,14.5,True);circle(0,0,6.55);label(0,-20,'P08   |   slot faces -Y');box(0,70,85,55);label(0,72,'PCB    85 × 55');box(0,106,18,15,True);label(15,105,'P07');box(-70,0,10,8,True);label(-70,-10,'P09');circle(88.25,0,14);circle(96.25,0,2.5);label(88,24,'P10');label(0,-85,'P02    /    FRONT');cross(-70,0);cross(0,106)
        for x,y in [(39,46),(-39,46),(39,94),(-39,94),(88.25,17.5),(88.25,-17.5)]:circle(x,y,3.25);cross(x,y)
        notes=['P02   Register the four PCB posts and two motor posts before transferring centres.','P07   Align the connector with the rear opening before fixing the support.','P08   Centre the bearing tower. Orient the cable notch towards the front.','P09   Hall pedestal centred at X -70, Y 0. Check marker polarity first.']
    else:
        circle(0,0,4.075);box(0,32.5,45,35);circle(0,30.2,14);circle(0,22.2,4.5);label(0,55,'P13    /    45 × 35 opening');box(0,-3.4,152,23.4,True);label(0,-23,'P15   |   cable outlet faces +Y');label(0,-40,'P12   /   172T   /   pitch circle Ø172');circle(-70,0,2.1);label(-63,13,'Index on underside');cross(-70,0)
        for x in (-26.7,26.7):box(x,29,7,23,True);cross(x,29)
        for x in (-17.5,17.5):circle(x,30.2,1.7);cross(x,30.2)
        notes=['P12   Align centre bore and motor aperture. +X through centre of a tooth.','P13   Two lands 7 × 23 at X ±26.7, Y +29. Dry fit motor before bonding.','P15   152 × 23.4 at X 0, Y -3.4. Keep the wire chase and sensor free.']
    for i,n in enumerate(notes):text(12,cy+R+14+6*i,n,3.2)
    text(12,h-27,'Copper outlines mark mounting footprints. Registration only. Do not drill through.',3.25);line(12,h-15,112,h-15,.32)
    for k in range(11):line(12+10*k,h-15,12+10*k,h-15-(4 if k%5==0 else 2),.24)
    text(118,h-14,'100 mm   /   check scale');add('</g></svg>');(p/(mode+'.svg')).write_text('\n'.join(a))
