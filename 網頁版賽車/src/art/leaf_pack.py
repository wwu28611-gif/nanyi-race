"""把葉叢圖放進原圖集（同版面 4x2、2048x1024）：python3 art/leaf_pack.py 渲染目錄 原圖集 輸出目錄"""
import sys,cv2,numpy as np
from PIL import Image
D,OLD,OUT=sys.argv[1:4]; lin=lambda s:np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4); srgb=lambda l:np.where(l<=.0031308,l*12.92,1.055*np.clip(l,0,None)**(1/2.4)-.055)
def dilate(rgb,a):
    """顏色往透明處擴散（push-pull），避免 mip 後黑邊"""
    lv=[]; w=(a>.5).astype(np.float32)[...,None]; c=rgb*w; lv.append((c,w))
    while c.shape[0]>1: c=cv2.resize(c,(c.shape[1]//2,c.shape[0]//2),interpolation=cv2.INTER_AREA); w=cv2.resize(w,(c.shape[1],c.shape[0]),interpolation=cv2.INTER_AREA).reshape(c.shape[0],c.shape[1],1); c=c.reshape(*w.shape[:2],3); lv.append((c,w))
    f=lv[-1][0]/np.maximum(lv[-1][1],1e-6)
    for c,w in lv[-2::-1]: f=cv2.resize(f.astype(np.float32),(c.shape[1],c.shape[0]),interpolation=cv2.INTER_LINEAR); k=np.clip(w*4,0,1); f=c/np.maximum(w,1e-6)*k+f*(1-k)
    k=np.clip(a/.6,0,1)[...,None]; return np.where(a[...,None]>.5,rgb,f)
def load(n,sz):
    i=cv2.imread(f'{D}/{n}.png',cv2.IMREAD_UNCHANGED).astype(np.float32)/65535; a=i[...,3]; rgb=lin(i[...,2::-1]); p=np.dstack([rgb*a[...,None],a]); p=cv2.resize(p,(sz,sz),interpolation=cv2.INTER_AREA); a=p[...,3]; return p[...,:3]/np.maximum(a,1e-4)[...,None],a
def grade(rgb,a,mean,con=1.25):
    m=a>.5; l=rgb@[.21,.72,.07]; mu=l[m].mean(); g=(np.maximum(l,1e-5)/mu)**(con-1); rgb=rgb*g[...,None]; return rgb*(np.array(mean)/rgb[m].mean(0))**np.array([.8,1,.8])
def edge(a): return np.clip((a-.5)*1.25+.52,0,1)*(a>.02)   # 邊緣略收緊，覆蓋率不變
old=np.asarray(Image.open(OLD).convert('RGBA')).astype(np.float32)/255; out=old.copy()
for n,(cx,cy) in {'broad':(0,0),'rain':(1,0),'bauh':(2,0),'bush':(3,1)}.items():
    o=old[cy*512:cy*512+512,cx*512:cx*512+512]; m=o[...,3]>.5; mean=lin(o[...,:3])[m].mean(0); rgb,a=load(n,512); nf=mean
    if n=='bauh': mean=rgb[a>.5].mean(0)*(mean[1]/rgb[a>.5].mean(0)[1])
    rgb=grade(rgb,a,mean*1.15,1.6); f=dilate(rgb,a); print(n,'cover',round(m.mean(),2),'->',round((a>.42).mean(),2),'mean',np.round(nf,3)); q=np.dstack([srgb(np.clip(f,0,1)),edge(a)]); q[:3]=q[-3:]=0,0,0,0; q[:3,:,:3]=srgb(np.clip(f,0,1))[:3]; q[-3:,:,:3]=srgb(np.clip(f,0,1))[-3:]; q[:,:3,3]=q[:,-3:,3]=0; out[cy*512:cy*512+512,cx*512:cx*512+512]=q
for cx,cy in ((3,0),(0,1),(1,1),(2,1)): o=old[cy*512:cy*512+512,cx*512:cx*512+512]; out[cy*512:cy*512+512,cx*512:cx*512+512,:3]=srgb(np.clip(dilate(lin(o[...,:3]),o[...,3]),0,1))
Image.fromarray((np.clip(out,0,1)*255+.5).astype(np.uint8)).save(OUT+'/leaf.webp',quality=82,alpha_quality=85,method=6,exact=True)
rgb,a=load('umb',1024); rgb=grade(rgb,a,lin(np.array([84,112,44])/255)*.86,1.6); q=np.dstack([srgb(np.clip(dilate(rgb,a),0,1)),edge(a)]); q[:4,:,3]=q[-4:,:,3]=0; q[:,:4,3]=q[:,-4:,3]=0
Image.fromarray((np.clip(q,0,1)*255+.5).astype(np.uint8)).save(OUT+'/umb.webp',quality=70,alpha_quality=75,method=6,exact=True)
if len(sys.argv)>4:  # 路邊植物 2x2、1024：左上=腎蕨|月桃 各半、右上=馬纓丹、左下=蟛蜞菊、右下=落葉
    D=sys.argv[4]; P=np.zeros((1024,1024,4),np.float32)
    def put(n,x,y,w,mean,con,crop=0,gr=1):
        rgb,a=load(n,512)
        if crop: rgb,a=rgb[:,128:384],a[:,128:384]
        rgb=grade(rgb,a,mean if gr else rgb[a>.5].mean(0)*mean,con); q=np.dstack([srgb(np.clip(dilate_any(rgb,a),0,1)),edge(a)]); q[:3,:,3]=q[:,:3,3]=q[:,-3:,3]=0
        if not crop: q[-3:,:,3]=0
        P[y:y+512,x:x+w]=q
    def dilate_any(rgb,a):
        if rgb.shape[1]==512: return dilate(rgb,a)
        z=np.zeros((512,512,3),np.float32); b=np.zeros((512,512),np.float32); z[:,128:384]=rgb; b[:,128:384]=a; return dilate(z,b)[:,128:384]
    put('fern',0,0,256,[.075,.135,.022],1.3,1); put('ginger',256,0,256,[.055,.120,.022],1.5,1); put('lantana',512,0,512,.62,1.4,gr=0); put('wedelia',0,512,512,.62,1.4,gr=0); put('litter',512,512,512,.55,1.1,gr=0)
    Image.fromarray((np.clip(P,0,1)*255+.5).astype(np.uint8)).save(OUT+'/plants.webp',quality=74,alpha_quality=78,method=6,exact=True); print('plants cover',[round(float((P[y:y+512,x:x+512,3]>.4).mean()),2) for y in(0,512) for x in(0,512)])
import os
for f in('leaf','umb','plants'):
    if os.path.exists(f'{OUT}/{f}.webp'): print(f,os.path.getsize(f'{OUT}/{f}.webp'))
