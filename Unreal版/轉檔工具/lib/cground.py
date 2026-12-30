"""校園地面：地形、漢寶德館周邊細地形、水面、遮罩貼圖"""
import sys
from mesh import *
import mesh, cv2
C='/home/claude/camp/'; RAW=C+'raw/'; mesh.OUT=C+'Mesh/'
J=json.load(open(RAW+'meta.json')); DM=J['dims']; NX,NZ,GS,X0,Z0,W,H=[DM[k] for k in('nx','nz','gs','x0','z0','W','H')]
OW,OH,OX0,OZ0,OSX,OSZ=DM['ow']; HF=np.fromfile(RAW+'hf.f32',np.float32).reshape(NZ,NX).astype(float)
OX,OZ=(1484-1000)*.69,(1420-1030)*.69; HZ=13.28
wor=lambda a,b:(OX+.8*a+.6*b,OZ-.6*a+.8*b); loc=lambda x,z:(.8*(x-OX)-.6*(z-OZ),.6*(x-OX)+.8*(z-OZ))
def hAt(x,z,G=None):
    G=HF if G is None else G; u=np.clip((x-X0)/GS,0,NX-1.001);v=np.clip((z-Z0)/GS,0,NZ-1.001);i=u.astype(int);j=v.astype(int);u=u-i;v=v-j
    a,b,c,d=G[j,i],G[j,i+1],G[j+1,i],G[j+1,i+1]; return np.where(u+v<=1,a+(b-a)*u+(c-a)*v,d+(c-d)*(1-u)+(b-d)*(1-v))
def out(name,P,N,F,slot,col=None):
    """P,N 是網頁座標 (x,y,z)"""
    clear(); V=P[:,[0,2,1]]*[1,-1,1]; NN=None if N is None else (N/np.linalg.norm(N,axis=1,keepdims=True))[:,[0,2,1]]*[1,-1,1]; F=np.asarray(F)
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); f=n[:,2]<0; F=np.where(f[:,None],F[:,[0,2,1]],F); vi=F.ravel(); uv=V[vi][:,:2]/100
    export(emit(name,V,F.tolist(),[slot],[0]*len(F),uv,uv,None if NN is None else NN[vi].tolist(),None if col is None else col[vi]))
def han_patch():
    t=np.load('/tmp/terr.npz'); from scipy.interpolate import RegularGridInterpolator as RG
    f=RG((t['ga'],t['gb']),t['Z']); a0,a1,b0,b1=-38,50,-50,58; ga=np.arange(a0,a1+.1,.5);gb=np.arange(b0,b1+.1,.5);A,B=np.meshgrid(ga,gb,indexing='ij')
    Zl=f(np.stack([A,B],-1))+HZ; x,z=wor(A,B); Zh=hAt(x,z)+.02; e=np.minimum(np.minimum(A-a0,a1-A),np.minimum(B-b0,b1-B)); s=np.clip((e-5.8)/np.where(A<0,6,14),0,1); s=s*s*(3-2*s); s=np.where(A<=-26,0,s)
    Zp=Zh*(1-s)+Zl*s; inner=(e<13)&(s>.4)&(A>-25); print('邊緣高差 max',np.abs((Zl-Zh)[inner]).max().round(2),'路側 hAt-local a=-26:',np.percentile((Zh-HZ)[(A==-26)&(np.abs(B)<14)],[0,50,100]).round(2),'a=-24',np.percentile((Zh-HZ)[(A==-24)&(np.abs(B)<12)],[0,50,100]).round(2))
    # 把底下的粗格地形壓低，避免穿出
    HL=HF.copy(); I,Jj=np.meshgrid(np.arange(NX),np.arange(NZ)); la,lb=loc(X0+I*GS,Z0+Jj*GS); ins=(la>a0+.3)&(la<a1-.3)&(lb>b0+.3)&(lb<b1-.3); al=ins.copy()
    for di in(-1,0,1):
        for dj in(-1,0,1): al&=np.roll(np.roll(ins,di,1),dj,0)
    fp=RG((ga,gb),Zp,bounds_error=False,fill_value=1e3)
    for j,i in zip(*np.where(al)):
        aa,bb=np.meshgrid(np.linspace(-4.5,4.5,10),np.linspace(-4.5,4.5,10)); p=fp(np.stack([la[j,i]+aa.ravel(),lb[j,i]+bb.ravel()],-1)).min(); HL[j,i]=min(HF[j,i],p)-.45
    poke=(hAt(x,z,HL)-Zp); print('穿出點',(poke>-.005).sum(),poke.max().round(3),'壓低頂點',al.sum())
    P=np.stack([x,Zp,z],-1); da=np.gradient(P,axis=0);db=np.gradient(P,axis=1);N=np.cross(da,db);N*=np.sign(N[...,1:2]); n,m=len(ga),len(gb); K=np.arange(n*m).reshape(n,m); F=np.concatenate([np.stack([K[:-1,:-1],K[1:,:-1],K[1:,1:]],-1).reshape(-1,3),np.stack([K[:-1,:-1],K[1:,1:],K[:-1,1:]],-1).reshape(-1,3)])
    out('SM_CG_Han',P.reshape(-1,3),N.reshape(-1,3),F,'CGround'); np.savez(C+'han_h.npz',ga=ga,gb=gb,Z=Zp); return HL
def campus(HL):
    gy,gx=np.gradient(HF,GS); X,Z=np.meshgrid(X0+np.arange(NX)*GS,Z0+np.arange(NZ)*GS); N=np.stack([-gx,np.ones_like(gx),-gy],-1); P=np.stack([X,HL,Z],-1)
    for jj in range(0,NZ-1,44):
        for ii in range(0,NX-1,44):
            s=(slice(jj,min(jj+45,NZ)),slice(ii,min(ii+45,NX))); p=P[s];h,w=p.shape[:2];K=np.arange(h*w).reshape(h,w);a,b,c,d=K[:-1,:-1],K[:-1,1:],K[1:,:-1],K[1:,1:]
            F=np.concatenate([np.stack([a,c,b],-1).reshape(-1,3),np.stack([b,c,d],-1).reshape(-1,3)]); out(f'SM_CG_{ii//44}_{jj//44}',p.reshape(-1,3),N[s].reshape(-1,3),F,'CGround')
def raw(e):
    i=e['id'];P=np.fromfile(RAW+f'{i}.p',np.float32).reshape(-1,3).astype(float);N=np.fromfile(RAW+f'{i}.n',np.float32).reshape(-1,3).astype(float) if e['hasN'] else None
    F=(np.fromfile(RAW+f'{i}.i',np.uint32).astype(int) if e['ni'] else np.arange(len(P))).reshape(-1,3); return P,N,F
def outer():
    k=0
    for e in J['meta']:
        if e['mat']==2: out(f'SM_CG_Out_{k}',*raw(e),'CGroundOut'); k+=1
        if e['mat']==1 and e['nv']==2806: out('SM_CG_Seam',*raw(e),'CGround') if raw(e)[0].shape[0]==2806 else None
        if e['mat']==3:
            P,N,F=raw(e); c=np.fromfile(RAW+f"{e['id']}.c",np.float32).reshape(len(P),-1)[:,:3]; out('SM_CG_Ring',P,N,F,'Paint',np.concatenate([np.sqrt(np.clip(c/2.5,0,1)),np.full((len(P),1),.95)],1))
def water():
    PP,FF,o=[],[],0
    for e in J['meta']:
        if e['mat'] in(4,5,6): P,_,F=raw(e); PP.append(P);FF.append(F+o);o+=len(P)
        if e['mat']==7: P7=raw(e)[0]
    y=P7[0,1]; c=(np.fromfile(RAW+'ocl.u8',np.uint8).reshape(OH,OW)==4).astype(np.uint8); c=cv2.dilate(c,np.ones((9,9),np.uint8)); c=c[::2,::2]|c[1::2,::2]|c[::2,1::2]|c[1::2,1::2]; R=[(P7[i:i+6,0].min(),P7[i:i+6,0].max(),P7[i:i+6,2].min(),P7[i:i+6,2].max()) for i in range(0,len(P7),6)]; Q=[]
    for j in range(c.shape[0]):
        i=0
        while i<c.shape[1]:
            if not c[j,i]: i+=1; continue
            k=i
            while k<c.shape[1] and c[j,k]: k+=1
            for r in R:
                x0,x1,z0,z1=max(OX0+i*8,r[0]),min(OX0+k*8,r[1]),max(OZ0+j*8,r[2]),min(OZ0+j*8+8,r[3])
                if x1>x0 and z1>z0: Q.append((x0,x1,z0,z1))
            i=k
    for x0,x1,z0,z1 in Q: PP.append(np.array([(x0,y,z0),(x0,y,z1),(x1,y,z1),(x1,y,z0)]));FF.append(np.array([(0,1,2),(0,2,3)])+o);o+=4
    P=np.vstack(PP); out('SM_CG_Water',P,np.tile([0,1.,0],(len(P),1)),np.vstack(FF),'CWater'); print('水庫條',len(Q))
def tex():
    T=C+'Tex/'; w=lambda n,a:cv2.imwrite(T+n+'.png',a,[cv2.IMWRITE_PNG_COMPRESSION,3])
    q=lambda d:np.clip(np.round(d*10+128),0,255).astype(np.uint8)
    sd=np.fromfile(RAW+'sd.f32',np.float32).reshape(DM['sh'],DM['sw']); w('T_CSdf_M',q(cv2.GaussianBlur(cv2.resize(sd,(4096,4096),interpolation=cv2.INTER_CUBIC),(0,0),1.1)))
    os_=np.fromfile(RAW+'osd.f32',np.float32).reshape(OH,OW); w('T_CSdfOut_M',q(cv2.resize(os_,(2048,2048),interpolation=cv2.INTER_CUBIC)))
    wt=cv2.imread(RAW+'wt.png',-1); w('T_CWt_M',cv2.resize(wt[...,:3],(1024,1024)))
    def dil(bgr,al):
        a=al.astype(np.float32)/255;s=bgr.astype(np.float32)*a[...,None];d=a.copy();o=np.where(a[...,None]>.02,bgr,0).astype(np.float32);f=a>.02
        for k in(2,5,12,30,80):
            bs=cv2.GaussianBlur(s,(0,0),k);ba=cv2.GaussianBlur(d,(0,0),k);m=(~f)&(ba>1e-4);o[m]=(bs[m]/ba[m][:,None]);f|=m
        o[~f]=(60,80,80); return np.dstack([o.clip(0,255),al]).astype(np.uint8)
    pt=cv2.resize(cv2.imread(RAW+'pt.png',-1),(2048,2048),interpolation=cv2.INTER_AREA); w('T_CPaint_BC',dil(pt[...,:3],pt[...,3]))
    c=np.fromfile(RAW+'ocl.u8',np.uint8).reshape(OH,OW); L=lambda t:np.choose(np.clip(c,0,12),[t.get(i,0) for i in range(13)]).astype(np.uint8)
    w('T_CWtOut_M',cv2.resize(cv2.GaussianBlur(np.dstack([L({}),L({3:215,4:255,11:60}),L({1:255,2:80})]),(0,0),.7),(1024,1024)))
    n=2048;yy,xx=np.mgrid[0:n,0:n].astype(np.float32); px=OX0+(xx+.5)*OW*OSX/n; pz=OZ0+(yy+.5)*OH*OSZ/n
    hs=lambda x,y:np.modf(np.abs(np.sin(x*127.1+y*311.7)*43758.5453))[0]
    def ns(x,y):
        i,j=np.floor(x),np.floor(y);f,g=x-i,y-j;f=f*f*(3-2*f);g=g*g*(3-2*g);return (hs(i,j)*(1-f)+hs(i+1,j)*f)*(1-g)+(hs(i,j+1)*(1-f)+hs(i+1,j+1)*f)*g
    n2,n4=ns(px*.021,pz*.021),ns(px*.3,pz*.3); up=lambda m:cv2.resize(cv2.GaussianBlur(m.astype(np.float32),(0,0),.8),(n,n)); ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    qx=.9135*px+.4067*pz; qy=-.4067*px+.9135*pz; cx=np.floor(qx/104); of=hs(cx,cx*0)*17; cy=np.floor((qy+of)/31); fx=qx-cx*104; fy=qy+of-cy*31; h1,h2=hs(cx+3.1,cy+3.1),hs(cx+17.7,cy+17.7)
    lp=lambda a,b,t:np.array(a)*(1-t[...,None])+np.array(b)*t[...,None]; soil=np.array((.17,.115,.07)); h=h1[...,None]
    cr=np.where(h<.34,lp((.085,.15,.028),(.14,.21,.045),h2),np.where(h<.6,lp((.17,.19,.06),(.27,.23,.1),h2),np.where(h<.8,soil*(.7+.4*h2[...,None]),lp((.05,.095,.03),(.09,.13,.04),h2))))*(.8+.4*n4[...,None])
    edge=ss(.3,1.8,np.minimum(np.minimum(fx,104-fx)*.7,np.minimum(fy,31-fy)))[...,None]; cr=np.array((.11,.12,.045))*(1-edge)+cr*edge
    ff=ss(.35,.65,up(c==7)); tf=ss(.3,.8,up(c==9)+.35*up(c==11))*.55; wf=ss(.35,.6,up(c==12)); col=np.where((ff>.02)[...,None],cr,np.array((.075,.14,.03))*(.86+.3*n2[...,None])); al=np.maximum(ff*.95,tf); wet=lp((.028,.042,.022),(.05,.07,.045),n2); col=col*(1-wf[...,None])+wet*wf[...,None]; al=np.maximum(al,wf)
    s=np.where(col<.0031308,col*12.92,1.055*np.clip(col,1e-6,1)**(1/2.4)-.055); w('T_CPaintOut_BC',dil((s[...,::-1]*255).clip(0,255).astype(np.uint8),(al*255).astype(np.uint8)))
    w('T_Soil_BC',cv2.resize(cv2.imread('/home/claude/site3/tex/soil.jpg'),(1024,1024),interpolation=cv2.INTER_CUBIC)); m=cv2.resize(cv2.imread('/home/claude/site3/tex/soil_n.jpg'),(1024,1024),interpolation=cv2.INTER_CUBIC); m[...,1]=255-m[...,1]; w('T_Soil_N',m)
if __name__=='__main__':
    for k in(sys.argv[1:] or ['mesh','water','tex']):
        if k=='mesh': campus(han_patch()); outer()
        else: globals()[k]()
