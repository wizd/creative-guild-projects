# MIT · Creative Guild Contributors 2026. Run using Python, Pillow and NumPy.
from pathlib import Path
import numpy as np
from PIL import Image,ImageFont,ImageDraw
root=Path('work/art');root.mkdir(parents=True,exist_ok=True)
rng=np.random.default_rng(56)
# Typesetting at 5x resolution for the product photograph. A 400x300 reference is included too.
ink=(30,28,24);paper=(224,222,208);W=2000;H=1500
im=Image.new('RGB',(W,H),paper);d=ImageDraw.Draw(im)
def font(kind,size):return ImageFont.truetype('/usr/share/fonts/truetype/liberation/Liberation'+kind+'.ttf',size)
def centered(x,y,txt,kind,size,space=0,color=ink,stroke=0):
    f=font(kind,size);adv=[d.textlength(c,font=f)+space for c in txt];x-=(sum(adv)-space)/2
    for a,c in zip(adv,txt):
        d.text((x,y),c,color,f,anchor='ls',stroke_width=stroke);x+=a
def diamond(x,y,w,h):d.polygon([(x-w,y),(x,y-h),(x+w,y),(x,y+h)],ink)
centered(983,508,'12:00','Serif-Regular',539,-13)
for k in [-1,1]:
    x=1000+k*670;d.line((x,338,1000+k*839,338),ink,4);diamond(x,338,15,15)
    d.line((1000+k*54,634,1000+k*332,634),ink,4)
diamond(1000,634,23,23)
centered(1000,828,'It was precisely twelve','Serif-Regular',153,0,stroke=1)
centered(1000,1004,'o’clock; twelve by Big Ben;','Serif-Italic',146,0,stroke=1)
centered(1000,1202,'VIRGINIA WOOLF','Sans-Bold',63,15)
centered(1000,1325,'Mrs. Dalloway','Serif-Italic',90,1,stroke=1)
im.save(root/'folio.png');im.resize((400,300),Image.Resampling.LANCZOS).convert('1',dither=Image.Dither.NONE).save('output/preview_400x300.png')
# Figured walnut, earlywood, dark pores and a slightly rippling growth field. Pixels represent 0.078 mm.
def texture(name,nx,ny,palette):
    def noise(w,h):
        a=rng.normal(0,1,(h,w)).astype('f');return np.asarray(Image.fromarray(a).resize((nx,ny),Image.Resampling.BICUBIC))
    x=np.arange(nx,dtype='f')[None,:]; y=np.arange(ny,dtype='f')[:,None]
    field=noise(6,9)*13+noise(13,26)*2+noise(19,53)*.52
    wave=(y+field+np.sin(x*.003+y*.011)*13+4*np.sin(x*.008-y*.021))
    def layer(h,dy):
        a=noise(int(nx/240)+1,h);i=(wave*dy).astype(int)%ny;return a[i,np.arange(nx)]
    grain=layer(270,1.1)*5+layer(570,1.05)*4+layer(127,1.05)*6+layer(55,1.07)*6
    bands=(wave*.163+layer(23,.91)*1.8)+.16*noise(43,160)
    late=np.maximum(0,np.cos(bands))**7
    pores=np.maximum(0,noise(int(nx/10),int(ny/1.4))-1.1)**1.4
    fiber=grain-9*late+3.5*np.cos(bands-1.3)-pores*26+noise(nx,ny)*3.4+noise(6,14)*5
    a=np.clip(np.array(palette,'f')+fiber[:,:,None]*np.array([1,.76,.54],'f'),9,236).astype('uint8')
    Image.fromarray(a).save(root/name,quality=96,subsampling=0)
    Image.fromarray(np.uint8(np.clip(.2126*(a[:,:,0]/255)**2.2*255+.7152*(a[:,:,1]/255)**2.2*255+.0722*(a[:,:,2]/255)**2.2*255,0,255))).save(root/(name[:-4]+'_relief.jpg'),quality=98)
texture('walnut.jpg',3072,2048,[84,46,28]);texture('oak.jpg',2048,1536,[119,79,51])
