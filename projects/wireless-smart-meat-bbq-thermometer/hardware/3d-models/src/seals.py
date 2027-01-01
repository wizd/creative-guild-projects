"""Optional soft tooling, MIT 2026 Creative Guild. Separate from hard fit masters.
Three free-state plugs and a paired open/press silicone mold. Tool halves are
shown side by side with their cavities up. All dimensions in mm.
"""
from pathlib import Path
import runpy
lib=runpy.run_path(str(Path(__file__).with_name('model.py')))
rr,cyl,port=lib['rr'],lib['cyl'],lib['port']
PARAMS={**lib['PARAMS'],'preload':.12,'tool_w':74.,'tool_h':23.,'tool_t':6.,
        'tool_r':3.,'tool_pitch':22.,'locate_x':32.5,'locate_y':7.5,'locate_d':3.3,
        'row_step':32.,'view_space':22.}

def build(p):
    w,h,t=p['tool_w'],p['tool_h'],p['tool_t']
    base=rr(w,h,p['tool_r'],-t,t)
    for i in (-1,1):
        for j in (-1,1):base=base.cut(cyl(p['locate_d'],-t-1,t+2,i*p['locate_x'],j*p['locate_y']))
    face=base.rotate((0,0,0),(1,0,0),180); stem=base; out={}
    for sign,name,tint in [(-1,'A','#F5733C'),(1,'B','#5BB99E'),(0,'USB','#22505A')]:
        usb=sign==0
        _,plug=port({**p,'plug_slack':-p['preload']},usb,0)
        if usb:plug=plug.rotate((0,0,0),(0,0,1),90)
        offset=(p['width'] if usb else p['height'])/2-p['cap_t']
        plug=plug.rotate((0,0,0),(1,0,0),90).translate((sign*p['tool_pitch'],p['seam'],-offset))
        face=face.cut(plug);stem=stem.cut(plug)
        out['soft_'+name]=dict(shape=plug.translate((0,-p['view_space'],0)),color=tint,print_rotate=[180,0,0])
    out['tool_face']=dict(shape=face.rotate((0,0,0),(1,0,0),180).translate((0,p['row_step'],0)),color='#E8D7B9')
    out['tool_stem']=dict(shape=stem,color='#79A093')
    return out
