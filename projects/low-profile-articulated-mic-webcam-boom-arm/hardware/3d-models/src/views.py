"""Re-render the sample compositions with cadpython views.py output. MIT."""
from studio import *
from light import paint, Image
from model import SLATE,INK,LIGHT

def show(out,key,quick=False):
    p=SimpleNamespace(**json.loads((out/'src/params.json').read_text())); scene=tm.load_scene(out/'assembly.glb'); meshes={};colors={}
    for k,m in scene.geometry.items():
        colors[k]='#'+bytes(m.visual.material.baseColorFactor[:3]).hex().upper();meshes[k]=m.copy().apply_scale(1000).apply_transform(rotation(90,[0,0,0],[1,0,0]))
    def prop(k,s,c):meshes[k]=mesh(s); colors[k]=c
    camera=[.21,-1,.59]; angles=[44,-74,20,0]; wh=(1920,1080);fill=.90;shadow=False
    if key=='working':
        prop('C_slab',box(-38,400,-54,425,-p.desk,0).edges('|Z').fillet(12).edges('>Z or <Z').fillet(3),'#BA9171')
        # Original reference studio microphone, shown only as a context prop.
        x=p.reach; y=(p.disc_y-p.split)/2;z=p.arm_z+p.step_z+p.H/2+p.shelf+p.shelf_t+45
        def mic(name,s,c):prop('H_mic_'+name,s.translate((x,y,z)),c)
        mic('foot',cyl(16,0,13).edges().chamfer(1).cut(cyl(3.3,-1,7)),BLACK)
        mic('tube',cyl(27,13,93).edges().fillet(4),INK)
        mic('stripe',cyl(27.4,84,87),ORANGE);mic('top',cyl(26,91,152).edges('>Z').fillet(17),RUBBER)
        mic('base',cyl(21,9,14),IRON)
        mic('dial',yc(8,-32,-25,0,43).edges().chamfer(.7),SILVER);mic('led',yc(1.8,-27.5,-26,0,65),'#4DE0D6')
        for i in range(15):mic('band_'+str(i),cyl(26.4,95+i*2.65,96+i*2.65),INK)
        camera=[.28,-1,.48];angles=[51,-82,0,0];wh=(2000,1350)
    if key=='folded':angles=[0,180,0,0]; camera=[-.34,-1,.6];wh=(1500,1200)
    if key=='extended':angles=[0,0,0,0]; camera=[.1,-1,.25];wh=(1920,1200)
    if key=='exploded':
        angles=[0,0,0,0];wh=(2200,1380); camera=[.39,-1,.68];fill=.91
        for k,m in meshes.items():
            x,y,z=m.centroid; offset=np.zeros(3)
            if k[0]=='A':offset[2]=50
            if k[0]=='B':offset[:]=[88,0,140]
            if k[0] in 'AB':
                if k.endswith('lid'):offset[2]+=99;offset[0]+=45
                elif 'rail' in k:offset[1]+=75*np.sign(y);offset[0]+=45
                elif '_tie_' in k:offset[1]+=126*np.sign(y) if abs(y)>17 else -102;offset[0]+=45
                elif k.endswith('truss'):offset[2]+=28;offset[0]+=45
                elif k.endswith('end'):offset[0]+=88
                elif '608_' in k:offset[2]+=35*np.sign(z-42-(44 if k[0]=='B' else 0))
                elif 'cap' in k or 'upper' in k:offset[2]+=60
                elif 'liner' in k or 'lower' in k:offset[2]-=21
                elif k.endswith('lock') or k.endswith('washer'):offset[2]-=51
            if k[0]=='H':
                offset[:]=[176,0,140]
                if k in ['H_bolt','H_washer']:offset[1]=55
                elif k in ['H_knob','H_dialnut']:offset[1]=-135
                elif k=='H_clutch':offset[1]=-96
                elif k=='H_stud':offset[1]=6
                else:
                    offset[1]=-58
                    if k not in ('H_cradle','H_camera_pin','H_camera_hex'):offset[2]+=47
            if k in ['C_wheel','C_drive','C_jam']:offset[2]-=36
            if k in ['C_shoe','C_sole','C_button']:offset[1]-=76
            m.apply_translation(offset)
    if key=='detail':
        meshes={k:m for k,m in meshes.items() if k.startswith('H_') or k=='B_end' or k.startswith(('B_tie_2','B_tie_3'))}
        angles=[0,0,20,0];camera=[.7,-1,.35];wh=(1400,1400)
    if key=='routing':
        meshes={k:m for k,m in meshes.items() if k.startswith('A_')}
        angles=[0,0,0,0]; camera=[.39,-1,1.05];wh=(1850,970)
        meshes['A_lid'].apply_translation([0,0,44]);prop('A_wire',cyl(3.25,0,214).rotate((0,0,0),(0,1,0),90).translate((28,0,p.arm_z+p.floor+3.25)),'#02A9AC')
    meshes=placed(p,meshes,angles);objects=[(s,colors[k],float(colors[k] in [SILVER,IRON,BRASS])) for k,s in meshes.items()]
    mul=.52 if quick else 1.6
    pic=paint(objects,camera,tuple(int(d*mul) for d in wh),fill,12 if quick else 56,shadow=shadow)
    path=(out/'thumbnail.png') if key=='hero' else out/'renders'/(key+'.png')
    if quick:pic.save('work/'+key+'_preview.png')
    else:pic.resize(wh,Image.Resampling.LANCZOS).save(path)
    print('rendered',key,flush=True)
if __name__=='__main__':
    for key in sys.argv[2:]:
        if key!='--quick':show(Path(sys.argv[1]),key,'--quick' in sys.argv)
