import numpy as np, cv2, sys
from PIL import Image, ImageDraw, ImageFont
O='../RawAssets/Tex/'
R=np.random.default_rng(7)
def noise(h,w,scale,seed=0,beta=0,aspect=1.0):
    """可無縫的雜訊：低解析隨機場放大，scale=特徵數"""
    r=np.random.default_rng(seed); a=np.zeros((h,w),np.float32)
    g=r.standard_normal((max(2,int(scale*aspect)),max(2,int(scale)))).astype(np.float32)
    p=3; g=np.pad(g,p,mode='wrap'); fy,fx=h/(g.shape[0]-2*p),w/(g.shape[1]-2*p)
    M=np.float32([[fx,0,-p*fx+fx/2-.5],[0,fy,-p*fy+fy/2-.5]])
    return cv2.warpAffine(g,M,(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REFLECT)
def fbm(h,w,s0,octs,seed=0,gain=.5,aspect=1.0):
    a=np.zeros((h,w),np.float32);k=1.
    for i in range(octs): a+=k*noise(h,w,s0*2**i,seed*31+i,aspect=aspect);k*=gain
    return a/a.std()
def normal(hm,mpp_x,mpp_y=None):
    mpp_y=mpp_y or mpp_x
    dx=(np.roll(hm,-1,1)-np.roll(hm,1,1))/(2*mpp_x);dy=(np.roll(hm,-1,0)-np.roll(hm,1,0))/(2*mpp_y)
    n=np.dstack([-dx,dy*-1*-1,np.ones_like(hm)]) # DirectX：綠色朝下
    n[...,1]=-dy
    n/=np.linalg.norm(n,axis=2,keepdims=True); return ((n*.5+.5)*255).clip(0,255).astype(np.uint8)
def save(name,bc,hm,rough,mx,my=None,ao=None,nscale=1):
    cv2.imwrite(O+f'T_{name}_BC.png',(bc.clip(0,1)*255).astype(np.uint8)[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1])
    cv2.imwrite(O+f'T_{name}_N.png',normal(hm*nscale,mx,my)[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1])
    if ao is None: ao=np.ones_like(hm)
    orm=np.dstack([ao,rough,np.zeros_like(hm)]).clip(0,1); cv2.imwrite(O+f'T_{name}_ORM.png',(orm*255).astype(np.uint8)[...,::-1],[cv2.IMWRITE_PNG_COMPRESSION,1]); print(name,bc.shape,flush=True)
def mixc(a,c,m): return a*(1-m[...,None])+np.float32(c)*m[...,None]
def dots(h,w,n,rmin,rmax,seed,depth=1):
    r=np.random.default_rng(seed);im=np.zeros((h,w),np.float32)
    for x,y,s in zip(r.random(n)*w,r.random(n)*h,rmin+(rmax-rmin)*r.random(n)**3): cv2.circle(im,(int(x*8),int(y*8)),int(s*8),1.,-1,cv2.LINE_AA,3)
    return im
def concrete(name,W,H,Wm,Hm,pw,ph,facade):
    mx,my=Wm/W,Hm/H; big=fbm(H,W,3,5,1);mid=fbm(H,W,24,4,2);fine=fbm(H,W,400,3,3,.6); cloud=fbm(H,W,7,5,9)
    X=(np.arange(W,dtype=np.float32)+.5)*np.float32(mx);Y=(np.arange(H,dtype=np.float32)+.5)*np.float32(my)
    v=.675+.02*big+.022*mid*.7+.012*fine+.016*cloud; hm=.0006*mid+.00012*fine
    r=np.random.default_rng(5); nx,ny=int(round(Wm/pw)),int(round(Hm/ph)); pid=(np.floor(Y/ph).astype(int)%ny)[:,None]*nx+(np.floor(X/pw).astype(int)%nx)[None]
    sh=r.normal(0,.022,nx*ny).astype(np.float32); v+=sh[pid]; hm+=r.normal(0,.0009,nx*ny).astype(np.float32)[pid]
    dx=np.abs((X/pw+.5)%1-.5)*pw;dy=np.abs((Y/ph+.5)%1-.5)*ph; wob=.0012*noise(H,W,60,44)
    j=np.maximum(np.exp(-((dx[None]+wob)/.0035)**2),np.exp(-((dy[:,None]+wob)/.0045)**2)); jw=np.maximum(np.exp(-(dx/.022)**2)[None]*np.ones((H,1),np.float32),np.exp(-(dy/.03)**2)[:,None]*np.ones((1,W),np.float32)).astype(np.float32)
    hm-=.0035*j; v-=.17*j*(.7+.3*mid.clip(-1,1)); v-=.035*jw*(1+cloud).clip(0,2)*.7; ao=1-.5*j
    # 夾板：每片中間一道淡接縫
    # 螺桿孔
    sx,sy=pw/4,ph/6; hx=(X/sx)%1-.5;hy=(Y/sy)%1-.5; d=np.sqrt((hx[None]*sx)**2+(hy[:,None]*sy)**2); hole=1/(1+np.exp((d-.0135)/.0012)); rim=np.exp(-((d-.021)/.007)**2)
    hm-=.012*hole; v=v*(1-.62*hole)-.03*rim; ao*=1-.6*hole
    hid=(np.floor(Y/sy).astype(int)[:,None]*977+np.floor(X/sx).astype(int)[None]*131)%997; hv=np.random.default_rng(3).random(997).astype(np.float32)[hid]
    drip=np.exp(-(hx[None]*sx/.009)**2)*np.where(hy[:,None]>0,np.exp(-(hy[:,None]*sy)/(.03+.22*hv)),0)*(hv>.55); v-=.075*drip
    # 氣泡孔
    bug=dots(H,W,int(Wm*Hm*70),.6,3.2*(W/Wm)/1000*2.2+.8,8); hm-=.0016*bug; v-=.2*bug
    # 直向水痕
    col=fbm(H,W,90,3,12,.6,aspect=.03); v-=.02*(col.clip(.3,3)-.3)*(1+cloud).clip(0,2)
    tint=np.dstack([v*1.012,v*.997,v*.935])
    if facade:
        top=np.exp(-Y/ (1.0))[:,None]; st=(fbm(H,W,120,3,21,.6,aspect=.02)*.6+fbm(H,W,14,3,22,.6,aspect=.05)*.7); s=(top*(st+.75).clip(0,3)*.55).clip(0,.8); tint=mixc(tint,(.33,.31,.24),s.astype(np.float32)*.85)
        edge=np.exp(-Y/.05)[:,None]*np.ones((1,W),np.float32); tint=mixc(tint,(.2,.19,.16),(edge*.55).astype(np.float32))
        bot=np.exp(-(Hm-Y)/.35)[:,None]*(.4+.3*cloud).clip(0,1); tint=mixc(tint,(.45,.43,.36),(bot*.35).astype(np.float32))
    rough=.80+.05*mid-.06*(big>0)*.3+.1*bug; save(name,tint.astype(np.float32),hm.astype(np.float32),rough,mx,my,ao)
def ground_conc():
    H=W=4096;m=6/W; big=fbm(H,W,4,5,31);mid=fbm(H,W,30,4,32);fine=fbm(H,W,700,3,33,.7); v=.47+.035*big+.03*mid+.03*fine; stain=fbm(H,W,6,6,34).clip(.6,3)-.6; v-=.07*stain
    hm=.0008*mid+.0005*fine; bc=np.dstack([v*1.02,v,v*.94]); moss=(fbm(H,W,9,6,36)-1.3).clip(0,1)*.5; bc=mixc(bc,(.22,.24,.16),moss)
    cr=crack(H,W,5,37); bc*= (1-.6*cr)[...,None]; hm-=.004*cr; p=dots(H,W,9000,1,4,38);hm-=.001*p;bc*=(1-.25*p)[...,None]; save('Pave',bc.astype(np.float32),hm,.86-.07*stain+.03*fine,m,ao=1-.5*cr)
def facdirt():
    H=W=4096; Y=(np.arange(H,dtype=np.float32)+.5)/H*14; top=np.exp(-Y/1.1)[:,None]
    s=(top*(.6*fbm(H,W,120,3,21,.6,aspect=.02)+.7*fbm(H,W,14,3,22,.6,aspect=.05)+.7).clip(0,3)*.5).clip(0,.85)
    s=np.maximum(s,(np.exp(-Y/.06)*.6)[:,None]); long=(fbm(H,W,60,3,23,.6,aspect=.012)-1.1).clip(0,2)*.16*(np.exp(-Y/6))[:,None]; bot=(np.exp(-(14-Y)/.4))[:,None]*(.35+.25*fbm(H,W,9,4,24)).clip(0,1)*.5; cl=(fbm(H,W,5,5,25)*.05).clip(-.1,.15)
    cv2.imwrite(O+'T_FacDirt_M.png',((1-(s+long+bot+cl).clip(0,.95))*255).astype(np.uint8)); print('dirt',flush=True)
def crack(H,W,n,seed):
    r=np.random.default_rng(seed);im=np.zeros((H,W),np.float32)
    def walk(x,y,a,l,w):
        pts=[(x,y)];a0=a
        for i in range(int(l/14)):
            a=a0+.86*(a-a0)+r.normal(0,.2);a0+=r.normal(0,.02);x+=14*np.cos(a);y+=14*np.sin(a);pts.append((x,y))
            if r.random()<.012 and w>1.4: walk(x,y,a+r.choice([-1,1])*r.uniform(.5,1.1),l*.35,w*.6)
        p=np.int32(np.array(pts)*8)
        for ox in(-W,0,W):
            for oy in(-H,0,H): cv2.polylines(im,[p+np.int32([ox*8,oy*8])],False,1.,max(1,int(w)),cv2.LINE_AA,3)
    for i in range(n): walk(r.random()*W,r.random()*H,r.random()*6.28,r.uniform(.4,1.1)*W,r.uniform(1.5,4))
    return cv2.GaussianBlur(im,(0,0),.8)
def asphalt():
    H=W=4096;m=5/W; r=np.random.default_rng(41); st=np.zeros((H,W),np.float32);hh=np.zeros((H,W),np.float32)
    n=230000;xs,ys=r.random(n)*W,r.random(n)*H;sz=r.uniform(2.2,6.5,n);vv=r.random(n)
    for x,y,s,v in zip(xs,ys,sz,vv):
        c=(int(x*8),int(y*8)); cv2.circle(st,c,int(s*8),float(.2+.8*v),-1,cv2.LINE_8,3); cv2.circle(hh,c,int(s*6),float(.5+.5*v),-1,cv2.LINE_8,3)
    hh=cv2.GaussianBlur(hh,(0,0),1.1);big=fbm(H,W,4,5,42);mid=fbm(H,W,40,4,43); wear=(.5+.3*big).clip(0,1); v=.235+.028*big+.018*mid+.10*(st-.45)*(.35+.65*wear); cr=crack(H,W,4,44); v*=(1-.65*cr)
    bc=np.dstack([v*1.02,v,v*.965]); oil=(fbm(H,W,11,4,45)-1.9).clip(0,1);bc*=(1-.4*oil)[...,None]; save('Asphalt',bc.astype(np.float32),(hh*.0024+.0006*mid-.006*cr).astype(np.float32),.84+.06*(1-st)-.3*oil,m,ao=(.72+.28*hh)*(1-.5*cr))
def lawn():
    H=W=4096;m=4/W; r=np.random.default_rng(51); big=fbm(H,W,5,5,52);mid=fbm(H,W,40,4,53);fine=fbm(H,W,600,3,54,.7); v=1+.12*mid+.12*fine
    soil=np.dstack([.27*v,.215*v,.15*v]);im=(soil*255).clip(0,255).astype(np.uint8).copy();hm=np.zeros((H,W),np.float32)
    n=210000
    for k in range(n):
        x,y=r.random(2)*W;a=r.random()*6.28;l=r.uniform(14,52);cv=r.normal(0,.5);t=r.random();b=k/n
        c=np.array([(.17,.21,.07),(.24,.28,.10),(.42,.38,.20),(.33,.33,.13)][int(t*4)])*(.6+.6*b)*r.uniform(.85,1.15)
        p=np.array([(x,y),(x+np.cos(a)*l*.5,y+np.sin(a)*l*.5),(x+np.cos(a+cv)*l,y+np.sin(a+cv)*l)]); pi=np.int32(p*8);w=int(r.integers(1,4)); cv2.polylines(im,[pi],False,tuple(float(q*255) for q in c),w,cv2.LINE_AA,3); cv2.polylines(hm,[pi],False,float(.3+.7*b),w,cv2.LINE_AA,3)
    bc=im.astype(np.float32)/255*(1+.1*big)[...,None]; save('Lawn',bc,cv2.GaussianBlur(hm,(0,0),1)*.006,np.full((H,W),.88,np.float32),m,ao=.55+.45*hm)
def litter():
    H=W=2048;m=3/W;r=np.random.default_rng(61);mid=fbm(H,W,30,5,62);v=1+.18*mid;im=(np.dstack([.17*v,.13*v,.085*v])*255).clip(0,255).astype(np.uint8).copy();hm=np.zeros((H,W),np.float32)
    for k in range(5200):
        x,y=r.random(2)*W;a=r.random()*360;l=r.uniform(14,40);c=np.array([(.34,.22,.11),(.27,.18,.10),(.42,.31,.17),(.21,.20,.09)][r.integers(4)])*r.uniform(.6,1.15)*(.6+.5*k/5200)
        q=((x,y),(l,l*r.uniform(.35,.55)),a);cv2.ellipse(im,(q[0],q[1],q[2]),tuple(float(t*255) for t in c),-1,cv2.LINE_AA);cv2.ellipse(hm,q,float(k/5200),-1,cv2.LINE_AA)
    save('Litter',im.astype(np.float32)/255,cv2.GaussianBlur(hm,(0,0),1.2)*.008,np.full((H,W),.9,np.float32),m,ao=.5+.5*hm)
def bark():
    H=W=2048;a=fbm(H,W,26,5,71,.55,aspect=.22);b=fbm(H,W,90,4,72,.6,aspect=.5);h=(-np.abs(a)*.8+b*.25);h=(h-h.min())/(h.max()-h.min());v=.10+.26*h**1.5+.02*b; bc=np.dstack([v*1.08,v*.98,v*.86]);li=(fbm(H,W,8,5,73)-.9).clip(0,1)*.6;bc=mixc(bc,(.40,.41,.35),li.astype(np.float32));save('Bark',bc.astype(np.float32),(h*.02).astype(np.float32),.92-.05*h,1/W,ao=.35+.65*h)
def palm():
    H=W=1024;y=np.arange(H)/H*10;ring=(y%1);n=fbm(H,W,30,4,81);rr=ring[:,None]+.05*n;h=(rr%1);v=.33+.10*h+.035*n-.16*np.exp(-(np.minimum(h,1-h)/.05)**2);bc=np.dstack([v*1.04,v*.98,v*.88]);save('PalmBark',bc.astype(np.float32),(.012*h+.002*n).astype(np.float32),np.full((H,W),.9,np.float32),1/W)
def tactile():
    H=W=2048;m=.6/W;X=(np.arange(W)+.5)/W*12;g=np.abs(X%1-.5);b=1/(1+np.exp((g-.24)/.02));n=fbm(H,W,60,4,91);hm=(b[None]*.004*np.ones((H,1),np.float32)+.0004*n);v=.40+.03*n+.05*b[None];bc=np.dstack([v*1.02,v,v*.95]);save('Strip',bc.astype(np.float32),hm.astype(np.float32),np.full((H,W),.85,np.float32),m,ao=.7+.3*b[None]*np.ones((H,1),np.float32))
def tan():
    H=W=2048;m=2/W;X=np.arange(W)*m;Y=np.arange(H)*m;r=np.random.default_rng(5);row=np.floor(Y/.0625).astype(int);u=X[None]+(row%2)[:,None]*.125;c=np.floor(u/.25).astype(int);id_=(row[:,None]*53+c%8*17)%499;t=r.normal(0,.05,499).astype(np.float32)[id_];dx=np.abs((u/.25+.5)%1-.5)*.25;dy=np.abs((Y/.0625+.5)%1-.5)*.0625;j=np.maximum(np.exp(-(dx/.004)**2),np.exp(-(dy/.004)**2)[:,None]);n=fbm(H,W,80,4,7);v=1+t+.05*n;bc=np.dstack([.60*v,.49*v,.34*v]);bc=mixc(bc.astype(np.float32),(.42,.38,.31),(j*.8).astype(np.float32));save('Tan',bc,(-.004*j+.0005*n).astype(np.float32),np.full((H,W),.85,np.float32),m,ao=1-.4*j)
def macro():
    a=fbm(1024,1024,4,6,101);b=fbm(1024,1024,9,6,102);c=fbm(1024,1024,20,5,103);cv2.imwrite(O+'T_Macro_M.png',np.dstack([(x*.17+.5).clip(0,1)*255 for x in(c,b,a)]).astype(np.uint8))
def water():
    a=fbm(1024,1024,12,4,111)+.6*fbm(1024,1024,40,3,112);cv2.imwrite(O+'T_Water_N.png',normal(a*.004,2/1024)[...,::-1])
def signs():
    f='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
    import subprocess;f=subprocess.run(['fc-match','-f','%{file}','serif:lang=zh-tw'],capture_output=True,text=True).stdout
    im=Image.new('L',(2048,512),0);d=ImageDraw.Draw(im);d.text((30,60),'漢寶德',font=ImageFont.truetype(f,340),fill=255);d.text((1130,90),'紀念館',font=ImageFont.truetype(f,130),fill=255);d.text((1134,270),'HAN PAO-TEH\nMEMORIAL',font=ImageFont.truetype(f,72),fill=255);im.save(O+'T_Name_A.png')
if __name__=='__main__':
    for k in (sys.argv[1:] or ['facade','conc','ground_conc','asphalt','lawn','litter','bark','palm','tactile','tan','macro','water','signs']):
        if k=='facade': facdirt()
        elif k=='conc': concrete('Conc',4096,4096,8,6.4,2,3.2,False)
        else: globals()[k]()
