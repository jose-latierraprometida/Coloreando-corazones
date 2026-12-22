# Post-proceso fotográfico: textura de roca, bloom, aberración cromática, desenfoque de lente, grano
import numpy as np, sys
from PIL import Image, ImageFilter
src,out=sys.argv[1],sys.argv[2]
im=Image.open(src).convert('RGB'); W,H=im.size
a=np.asarray(im).astype(np.float32)/255
rng=np.random.default_rng(3)
def noise(scale,seed):
    r=np.random.default_rng(seed); n=r.random((H//scale+2,W//scale+2)).astype(np.float32)
    return np.asarray(Image.fromarray((n*255).astype(np.uint8)).resize((W,H),Image.BICUBIC)).astype(np.float32)/255
# textura de roca/estrías verticales (como montañas con luz rasante)
tex=.5*noise(6,1)+.3*noise(18,2)+.2*noise(60,3)
streak=np.asarray(Image.fromarray((noise(3,4)*255).astype(np.uint8)).resize((W//8,H)).resize((W,H),Image.BICUBIC)).astype(np.float32)/255
lum=a.mean(2,keepdims=True)
a=a*(1+(tex[...,None]-.5)*.35*np.clip(lum*2.2,0,1))*(1+(streak[...,None]-.5)*.12)
# bloom / halación cálida
hi=np.clip((a-.45)*1.8,0,1)
b1=np.asarray(Image.fromarray((hi*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(40))).astype(np.float32)/255
b2=np.asarray(Image.fromarray((hi*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(140))).astype(np.float32)/255
glow=(b1*.55+b2*.75)*np.array([1.0,.72,.45])
a=1-(1-a)*(1-glow)
# desenfoque de lente hacia los bordes
yy,xx=np.mgrid[0:H,0:W].astype(np.float32); cx,cy=W/2,H*.52
rad=np.sqrt(((xx-cx)/(W*.62))**2+((yy-cy)/(H*.62))**2)
bl=np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9))).astype(np.float32)/255
m=np.clip((rad-.45)/.6,0,1)[...,None]; a=a*(1-m)+bl*m
# aberración cromática radial
def shift(ch,k):
    sx=(xx-cx)*k; sy=(yy-cy)*k
    xi=np.clip(xx+sx,0,W-1).astype(np.int32); yi=np.clip(yy+sy,0,H-1).astype(np.int32)
    return ch[yi,xi]
a=np.stack([shift(a[...,0],.0045),a[...,1],shift(a[...,2],-.0045)],2)
# viñeta
a*=(1-np.clip(rad-.55,0,1)[...,None]*.55)
# gradación tipo película: negros levantados y cálidos
a=a*.93+np.array([.035,.022,.012])
# grano
g=rng.normal(0,.045,(H,W)).astype(np.float32)
g=np.asarray(Image.fromarray(((g+.5)*255).clip(0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.7))).astype(np.float32)/255-.5
a=a+g[...,None]*.5
Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).save(out,quality=95)
