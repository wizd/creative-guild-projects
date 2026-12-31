"""Two-pose reference card. Run in the release directory after photos.py. MIT."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

def font(size,bold=False):
    try: return ImageFont.truetype('DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
    except OSError: return ImageFont.load_default(size=size)

if __name__=='__main__':
    c=Image.new('RGB',(2200,1450),'#FAF7F0');d=ImageDraw.Draw(c);ink='#143F3F';orange='#AA4119'
    d.text((74,48),'PocketBrew',font=font(70,True),fill=ink)
    d.text((2126,96),'CREATIVE GUILD     /     034',anchor='rm',font=font(27,True),fill=ink)
    d.line((74,161,2126,161),fill=ink,width=2)
    for x,file,name,dim,info in [(74,'deployed','01    OPEN','Ø118 × 128 mm','Three hinged legs  /  16° twist slots'),(1126,'stowed','02    PACKED','Ø110 × 20 mm','Tray as cover  /  stand only')]:
        img=Image.open(Path('renders')/(file+'.png')).convert('RGB');img=img.resize((1000,int(img.height*1000/img.width)),Image.Resampling.LANCZOS)
        if img.height<1000:
            ext=Image.new('RGB',(1000,1000));margin=(1000-img.height)//2
            ext.paste(img.crop((0,0,1000,1)).resize((1000,margin)),(0,0));ext.paste(img,(0,margin));ext.paste(img.crop((0,img.height-1,1000,img.height)).resize((1000,margin)),(0,1000-margin));img=ext
        c.paste(img,(x,195));d.text((x,1230),name,fill=orange,font=font(26,True));d.text((x,1276),dim,fill=ink,font=font(48,True));d.text((x,1350),info,fill=ink,font=font(30))
    c.save('renders/poses.png')
