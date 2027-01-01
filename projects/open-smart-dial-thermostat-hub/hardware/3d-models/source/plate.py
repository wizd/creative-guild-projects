# Copyright 2026 Creative Guild Contributors. MIT
import sys,os
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
path=Path(sys.argv[1])/'renders';im=Image.new('RGB',(2048,1260),'#f3f2ed');d=ImageDraw.Draw(im);ink='#1c303a';rust='#994319';slate='#475861'
def lab(x,y,text,size,clr=ink,bold=False,anchor='lm'):
    f=ImageFont.truetype(os.getenv('HALO_FONT_DIR','/usr/share/fonts/truetype/liberation')+'/LiberationSans-'+('Bold' if bold else 'Regular')+'.ttf',size);d.text((x,y),text,font=f,fill=clr,anchor=anchor)
def rule(x,y,u,v,c='#b3b9b8',w=2):d.line((x,y,u,v),fill=c,width=w)
lay=Image.open(path/'layers.png').convert('RGBA');im.paste(lay,(0,80),lay)
lab(87,79,'HaloThermostat',54,bold=True);lab(548,83,'Assembly guide',32,slate);lab(1961,81,'CREATIVE GUILD     /     091      +      REV A',23,rust,True,'rm');rule(88,145,1960,145)
for i,(x,y,title,body) in enumerate([(256,716,'Wall dock','Magnets and contacts'),(660,812,'Sensor carrier','Vent collar and journal'),(1040,838,'Control stack','Ø72 PCB and round IPS'),(1410,968,'Rotary bezel','96-pole encoder ring'),(1795,1010,'Fixed face','Cover glass and IR port')]):
    rule(x,y,x,1045);d.ellipse((x-4,y-4,x+4,y+4),fill=rust);lab(x,1082,chr(65+i),26,rust,True,'mm');lab(x,1126,title,32,ink,True,'mm');lab(x,1169,body,24,slate,False,'mm')
im.save(path/'assembly.png')
