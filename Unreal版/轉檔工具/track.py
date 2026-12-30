import sys; sys.path[:0]=['/home/claude/ue/Tools','/home/claude/uer/xw']
from fr import *
from PIL import Image,ImageDraw,ImageFont
import shapely.geometry as sg
CH=150; nch=(TN-1+CH-1)//CH; chunks=[(k,k*CH,min((k+1)*CH,TN-1)) for k in range(nch)]; tot={}
def grid(P,flip=False):
    n,m=P.shape[:2];K=np.arange(n*m).reshape(n,m);a,b,c,d=K[:-1,:-1].ravel(),K[:-1,1:].ravel(),K[1:,:-1].ravel(),K[1:,1:].ravel();F=np.concatenate([np.stack([a,b,d],1),np.stack([a,d,c],1)]);return F[:,::-1] if flip else F
def pt(s,o,dy=0.):
    s,o=np.broadcast_arrays(np.asarray(s,float),np.asarray(o,float)); x,z,_=at(s,o); return np.stack([x,strip(s,o)+dy,z],-1)
def up(P,F):
    g=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]);return np.where((g[:,1]<0)[:,None],F[:,::-1],F)
EO=.12; NL=64
def smo(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def ribbon(b,s0,s1,o0,o1,slot,dy,col,ds=.5,no=3):
    """貼著路面的一條；o0/o1 可為 s 的函數"""
    n=max(2,int(np.ceil((s1-s0)/ds))+1); s=np.linspace(s0,s1,n)[:,None]; a=o0(s) if callable(o0) else o0; c=o1(s) if callable(o1) else o1; f=np.linspace(0,1,no)[None]; o=np.broadcast_to(a+(c-a)*f,(n,no)); s=np.broadcast_to(s,o.shape); P=pt(s,o,dy); F=grid(P); P=P.reshape(-1,3); b.add(P,up(P,F),slot,np.c_[o.ravel(),(s-s0).ravel()],col,N=np.tile([0,1.,0],(len(P),1)))
WH=[*enc((.62,.62,.58)),.55]; YL=[*enc((.62,.40,.05)),.55]; BK=[*enc((.02,.02,.022)),.6]
ks=np.abs(RL)>1.9; ksf=np.convolve(np.pad(ks.astype(float),6,'edge'),np.ones(9)/9,'same')[6:-6]; ksd=np.sign(RL)
for k,a,e in chunks:
    b=Bag(); s=np.linspace(a,e,2*(e-a)+1)[:,None]; w=lin(W,s); f=np.linspace(-1,1,NL+1)[None]; o=f*(w+EO); st=o[:,1:2]-o[:,:1]; rn=np.round(o); o=np.where((np.abs(o-rn)<=st*.5)&(np.abs(f)<.9999),rn,o); S=np.broadcast_to(s,o.shape); P=pt(S,o); d=.25
    N=np.cross(pt(S+d,o)-pt(S-d,o),pt(S,o+d)-pt(S,o-d)); N*=np.sign(N[...,1:2]); rl=lin(RL,s)
    C=np.stack([np.clip(np.abs(o)/w,0,1),np.clip(np.abs(o-rl)/4,0,1),np.clip((w-np.abs(o))/3,0,1),np.ones_like(o)],-1); Q=P.reshape(-1,3); b.add(Q,up(Q,grid(P)),'Road',np.c_[o.ravel(),(S-a).ravel()],C.reshape(-1,4),N=N.reshape(-1,3)); tot['road']=tot.get('road',0)+b.out(f'SM_R_Road_{k:02d}')
    # 路肩
    b=Bag()
    for i in range(a,e):
        if ksf[i]<.3 or ksd[i]==0: continue
        sd=ksd[i]; ss=np.linspace(i,i+1,3)[:,None]; w=lin(W,ss); h=.04*smo(.3,.9,lin(ksf,ss)); pr=[(-.56,-.01),(-.50,.75),(-.44,1),(-.08,1),(.0,.7),(.08,-.4)]; o=np.concatenate([(w+q)*sd for q,_ in pr],1); dy=np.concatenate([h*q for _,q in pr],1); S=np.broadcast_to(ss,o.shape); P=pt(S,o,dy); Q=P.reshape(-1,3); r=i%2==0
        b.add(Q,up(Q,grid(P)),'KerbR' if r else 'KerbW',np.c_[o.ravel(),(S-a).ravel()],[*enc((.52,.03,.022) if r else (.70,.69,.65)),.55],smooth=True)
    tot['kerb']=tot.get('kerb',0)+b.out(f'SM_R_Kerb_{k:02d}')
    # 標線
    b=Bag()
    for sd in(-1,1): ribbon(b,a,e,lambda s,sd=sd:(lin(W,s)-.80)*sd,lambda s,sd=sd:(lin(W,s)-.65)*sd,'LineW',.006,WH,1.,2)
    for q in range(int(np.ceil(a/10))*10,e,10): ribbon(b,q,min(q+4.2,TN-1.1),-.075,.075,'LineY',.006,YL,.7,2)
    for s0,dr in((START,1),(TN-1-START,-1)):
        if a<=s0<e:
            for i in range(4):
                gs=s0-dr*(5+i*5.5); go=(-1 if i%2==0 else 1)*2.3*dr
                ribbon(b,gs-.06,gs+.06,go-1.2,go+1.2,'LineW',.0065,WH,.06,7)
                for q in(-1.2,1.08): ribbon(b,min(gs,gs-dr*1.6),max(gs,gs-dr*1.6),go+q,go+q+.12,'LineW',.0065,WH,.4,2)
    for s0 in(START,FIN):
        if a<=s0<e:
            w=W[s0]-.85; n=int(2*w/.6); q=2*w/n
            for i in range(n):
                for j in range(3): r=(i+j)%2; ribbon(b,s0+j*.6,s0+j*.6+.6,-w+i*q,-w+i*q+q,'LineW' if r else 'Paint',.0075,WH if r else BK,.3,3)
    tot['line']=tot.get('line',0)+b.out(f'SM_R_Line_{k:02d}')
# ---- 小工具：局部座標 (x 左, y 上, z 前) → 世界
def loc2w(p,h,P):
    P=np.asarray(P,float); return np.stack([p[0]+P[...,0]*np.cos(h)+P[...,2]*np.sin(h),p[1]+P[...,1],p[2]-P[...,0]*np.sin(h)+P[...,2]*np.cos(h)],-1)
def boxg(w,h,d,x,y,z,rz=0.):
    V=np.array([(i,j,k) for i in(-.5,.5) for j in(-.5,.5) for k in(-.5,.5)])*[w,h,d]
    if rz: c,s=np.cos(rz),np.sin(rz); V=np.c_[V[:,0]*c-V[:,1]*s,V[:,0]*s+V[:,1]*c,V[:,2]]
    F=np.array([(0,1,3),(0,3,2),(4,6,7),(4,7,5),(0,4,5),(0,5,1),(2,3,7),(2,7,6),(0,2,6),(0,6,4),(1,5,7),(1,7,3)]); return V+[x,y,z],F
def tubeg(p,q,r0,r1=None,n=10):
    p,q=np.array(p,float),np.array(q,float);r1=r0 if r1 is None else r1;d=q-p;d/=np.linalg.norm(d);u=np.cross(d,[0,1,0] if abs(d[1])<.9 else [1,0,0]);u/=np.linalg.norm(u);v=np.cross(d,u);t=np.arange(n)/n*2*np.pi;c=np.cos(t)[:,None]*u+np.sin(t)[:,None]*v
    P=np.vstack([p+c*r0,q+c*r1,p,q]);F=[]
    for i in range(n): j=(i+1)%n;F+=[(i,j,n+j),(i,n+j,n+i),(2*n,j,i),(2*n+1,n+i,n+j)]
    return P,np.array(F)
# ---- 護欄：W 型鋼
RO=np.minimum(W+.5,CL-.22)
arcp=[]; # 斷面：(向路內凸出, 高)
for u,h in((0,-.155),(.02,-.150),(.055,-.118),(.078,-.095),(.083,-.078),(.078,-.061),(.040,-.028),(.012,-.010),(.004,0),(.012,.010),(.040,.028),(.078,.061),(.083,.078),(.078,.095),(.055,.118),(.02,.150),(0,.155)): arcp.append((u,h))
A_=np.array(arcp); GL=[*enc((.46,.48,.49)),.42]; BO=[*enc((.36,.37,.37)),.5]
for k,a,e in chunks:
    b=Bag()
    for sd in(-1,1):
        s=np.arange(a,e+1.)[:,None]; ro=lin(RO,s)*sd; x,z,h=at(s,ro); rx,rz=-np.cos(h),np.sin(h); y=strip(s,np.clip(ro,-10,10))
        for bk in(0,1):
            u=A_[None,:,0]-(.004 if bk else 0); P=np.stack([x-rx*sd*u,y+.60+A_[None,:,1]+0*x,z-rz*sd*u],-1); F=grid(P); Q=P.reshape(-1,3); g=np.cross(Q[F[0,1]]-Q[F[0,0]],Q[F[0,2]]-Q[F[0,0]]); inw=np.array([-rx[0,0]*sd,0,-rz[0,0]*sd]); mid=[np.cross(Q[f[1]]-Q[f[0]],Q[f[2]]-Q[f[0]])@inw for f in F[:len(A_)-1]]; F=F if (np.sum(mid)>0)!=bool(bk) else F[:,::-1]
            b.add(Q,F,'RailSteel',np.c_[np.tile(A_[:,1],len(s)),np.repeat((s-a).ravel(),len(A_))],GL,smooth=True)
        for q in np.arange(a,e,2):
            rr=lin(RO,q)*sd; x,z,h=at(float(q),rr); y=float(strip(np.array([float(q)]),np.array([np.clip(rr,-10,10)]))[0]); hh=h+(np.pi if sd<0 else 0)  # 局部 +x 朝路內
            L=lambda P:loc2w((x,y,z),hh,P)
            full=q%4==0
            if full:
                for bx in((.012,.95,.12,-.17,.32,0),(.055,.95,.008,-.145,.32,.058),(.055,.95,.008,-.145,.32,-.058),(.10,.30,.10,-.055,.60,0)): V,F=boxg(*bx); b.add(L(V),F,'RailSteel',V[:,:2],GL)
                for dy in(-.0,): V,F=tubeg((.004,.60+dy,0),(.024,.60+dy,0),.019,.017,8); b.add(L(V),F,'RailSteel',V[:,:2],BO)
            if q%4==2:
                for zz in(-.11,.11):
                    for dy in(-.13,-.052,.052,.13): uu=np.interp(dy,A_[:,1],A_[:,0]); V,F=tubeg((uu-.002,.60+dy,zz),(uu+.014,.60+dy,zz),.015,.012,6); b.add(L(V),F,'RailSteel',V[:,:2],BO)
    tot['rail']=tot.get('rail',0)+b.out(f'SM_R_Rail_{k:02d}')
# ---- 裝飾
SER=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc',10,index=3)
def font(sz): return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc',sz,index=3)
print('font',font(20).getname())
def save(im,n,size): im.convert('RGB').resize(size,Image.LANCZOS).save(OUTR+f'Tex/T_S_{n}_BC.png')
PAL=[('#e2452c','#ffffff'),('#1f7fd1','#ffffff'),('#f2b01e','#20180a'),('#2f9e62','#ffffff'),('#8a3fb0','#ffffff')]
im=Image.new('RGB',(512,512),'#161513'); ImageDraw.Draw(im).polygon([(x*2,y*2) for x,y in((60,24),(140,24),(214,128),(140,232),(60,232),(134,128))],fill='#f0b51d'); save(im,'arrow',(512,512))
for n,t in(('gate0','南藝大嘉年華賽'),('gate1','終　點')):
    im=Image.new('RGB',(2048,261)); d=ImageDraw.Draw(im); c0,c1=np.array((143,29,23)),np.array((194,58,34))
    for x in range(2048): d.line([(x,0),(x,261)],fill=tuple((c0+(c1-c0)*x/2047).astype(int)))
    for i in range(8):
        for j in range(4):
            if (i+j)%2==0:
                for x0 in(0,2048-320): d.rectangle([x0+i*40,j*65.25,x0+i*40+39,j*65.25+64.5],fill='#f4f3ef')
    d.text((1024,126),t,font=font(168),fill='#fff',anchor='mm'); save(im,n,(2048,256))
D={}; bag=lambda s:D.setdefault(int(np.clip(s,0,TN-2))//CH,Bag())
def ground(x,z): return float(hAt(x,z))
def plane(b,p,h,w,hh,y,z,rot,slot,flipu=False,rough=.5,x=0.):
    r=1 if rot==0 else -1; V=np.array([(-w/2*r+x,y-hh/2,z),(w/2*r+x,y-hh/2,z),(w/2*r+x,y+hh/2,z),(-w/2*r+x,y+hh/2,z)]); U=np.array([(0,0),(1,0),(1,1),(0,1)],float)
    if flipu: U[:,0]=1-U[:,0]
    b.add(loc2w(p,h,V),[(0,1,2),(0,2,3)],slot,U,[*enc((1,1,1)),rough])
STL=[*enc((.40,.42,.44)),.36]; DRK=[*enc((.018,.020,.023)),.5]
# 門架
for s,(tf,tb) in((START,('gate0','gate1')),(FIN,('gate1','gate0'))):
    b=bag(s); w=min(W[s]+1.3,CL[s]-.5); x,z,h=at(float(s),0.); p=(x,ground(x,z),z); L=[]
    for e in(-1,1):
        for i,j in((-.3,-.3),(.3,-.3),(.3,.3),(-.3,.3)): L.append(tubeg((e*w+i,-.1,j),(e*w+i,6.85,j),.035,n=10))
        for k in range(6):
            for zz in(.3,-.3): L.append(boxg(.04,1.25,.04,e*w,.6+k*1.05,zz,.5*(1 if k%2 else -1)))
            for xx in(-.3,.3): L.append(boxg(.03,.03,.6,e*w+xx,1.1+k*1.05,0))
        L.append(boxg(1.1,.12,1.1,e*w,.04,0))
    for i,j in((-.3,0),(.3,0),(-.3,.6),(.3,.6)): L.append(tubeg((-w,6.25+j,i),(w,6.25+j,i),.035,n=10))
    for n,k in enumerate(np.arange(-w,w,.75)):
        for zz in(.3,-.3): L.append(boxg(.04,.96,.04,min(k+.37,w-.2),6.55,zz,.9*(1 if n%2 else -1)))
    for V,F in L: b.add(loc2w(p,h,V),F,'Paint',None,STL)
    V,F=boxg(10.72,1.47,.62,0,5.45,0); 
    if w<5.4: V=V*[(w-.1)/5.36,1,1]
    gw=min(10.6,2*w-.3); b.add(loc2w(p,h,V),F,'Paint',None,DRK); plane(b,p,h,gw,1.35,5.45,-.325,1,'Sign_'+tf); plane(b,p,h,gw,1.35,5.45,.325,0,'Sign_'+tb)
    V,F=boxg(3.4,.62,.16,0,4.45,-.3); b.add(loc2w(p,h,V),F,'Paint',None,DRK)
    for i in range(5): V,F=tubeg(((i-2)*.62,4.45,-.38),((i-2)*.62,4.45,-.41),.2,n=20); b.add(loc2w(p,h,V),F,'LampR' if False else 'Paint',None,[*enc((.10,.006,.004)),.2])
# 拱門
for i,(nm,s) in enumerate(LM):
    s=int(s); bg,fg=PAL[i%5]; c=hexc(int(bg[1:],16)); w=min(W[s]+1.45,CL[s]-.75); x,z,h=at(float(s),0.); p=(x,ground(x,z)-.1,z); b=bag(s)
    t=np.linspace(0,1,145); al=np.pi*t; X=-np.cos(al)*w; Y=np.sin(al).clip(0)**.55*6.1; dX=np.gradient(X); dY=np.gradient(Y); l=np.hypot(dX,dY); nx,ny=-dY/l,dX/l; nx[0],ny[0],nx[-1],ny[-1]=-1,0,1,0
    r=.55*(1+.05*np.abs(np.sin(t*24*np.pi))-.03); ph=np.arange(25)/24*2*np.pi; P=np.stack([X[:,None]+nx[:,None]*r[:,None]*np.cos(ph),Y[:,None]+ny[:,None]*r[:,None]*np.cos(ph),r[:,None]*np.sin(ph)],-1)
    F=grid(P); Q=P.reshape(-1,3); cen=np.repeat(np.c_[X,Y,0*X],25,0); g=np.cross(Q[F[:,1]]-Q[F[:,0]],Q[F[:,2]]-Q[F[:,0]]); F=np.where((g*(Q-cen)[F].mean(1)).sum(1)[:,None]<0,F[:,::-1],F); N=(Q-cen); st=((np.minimum(F.min(1)//25,143))//6)%2; N=loc2w((0,0,0),h,N); W_=loc2w(p,h,Q)
    b.add(W_,F[st==0],'Paint',None,[*enc((.80,.79,.76)),.36],N=N); b.add(W_,F[st==1],'Paint',None,[*enc(c),.36],N=N)
    for e in(-1,1): V,F=tubeg((e*w,-.05,0),(e*w,.12,0),.72,.66,24); b.add(loc2w(p,h,V),F,'Paint',None,DRK)
    im=Image.new('RGB',(2048,400),bg); d=ImageDraw.Draw(im); d.rectangle([24,24,2023,375],outline=fg,width=16); d.text((1024,192),nm,font=font(236),fill=fg,anchor='mm'); save(im,f'arch{i}',(2048,512))
    V,F=boxg(6.5,1.35,1.2,0,5.35,0); b.add(loc2w(p,h,V),F,'Paint',None,[*enc(c*.8),.5]); plane(b,p,h,6.4,1.25,5.35,.615,0,f'Sign_arch{i}'); plane(b,p,h,6.4,1.25,5.35,-.615,1,f'Sign_arch{i}')
# 箭頭牌（兩面都看得到同一個轉向）
na=0
for s in range(0,TN,5):
    if abs(TK[s])<.026 or CL[s]<W[s]+1.5: continue
    na+=1; sd=-np.sign(TK[s]); x,z,h=at(float(s),(W[s]+.95)*sd); p=(x,ground(x,z),z); b=bag(s)
    for V,F in(boxg(1.0,1.0,.03,0,1.45,0),boxg(.06,1.5,.06,-.3,.7,.045),boxg(.06,1.5,.06,.3,.7,.045)): b.add(loc2w(p,h,V),F,'Paint',None,DRK)
    fl=TK[s]<0; plane(b,p,h,.95,.95,1.45,-.017,1,'Sign_arrow',fl); plane(b,p,h,.95,.95,1.45,.017,0,'Sign_arrow',not fl)
# 旗子
def bz(a,b_,c,n=14): t=np.linspace(0,1,n)[:,None]; return (1-t)**2*np.array(a)+2*(1-t)*t*np.array(b_)+t*t*np.array(c)
poly=sg.Polygon(np.vstack([[(0,0),(0,3.7)],bz((0,3.7),(.12,4.3),(.55,4.25)),bz((.55,4.25),(.98,4.1),(.95,3.3)),bz((.82,.35),(.5,.05),(0,0))])).buffer(0)
ys=np.r_[.004,.05,.12,.22,np.linspace(.35,3.6,20),3.75,3.9,4.02,4.12,4.19,4.235]; rows=[]
for y in ys: q=poly.intersection(sg.LineString([(-1,y),(2,y)])).bounds; rows.append((q[0],q[2]) if q else rows[-1])
rows=np.array(rows); f=np.linspace(0,1,9); FX=rows[:,:1]+(rows[:,1:]-rows[:,:1])*f; FY=np.broadcast_to(ys[:,None],FX.shape); FP=np.stack([FX+.03,FY+.9,0*FX],-1).reshape(-1,3); FF=grid(np.zeros((*FX.shape,3))); FU=np.c_[FX.ravel(),FY.ravel()/4.3]
for i in range(3):
    a,c=PAL[i]; im=Image.new('RGB',(512,2048),a); d=ImageDraw.Draw(im)
    for y in(18,40,432,454,476): d.rectangle([0,y*4,512,y*4+39],fill='#f4f3ef')
    for k,ch in enumerate('南藝大'): d.text((248,(170+k*104)*4),ch,font=font(330),fill=c,anchor='ms')
    save(im,f'f{i}',(512,2048))
FL=[]
def addF(s,n,gap):
    for i in range(n):
        for e in(-1,1):
            k=int(np.clip(s+i*gap,0,TN-1))
            if CL[k]<W[k]+2: continue
            x,z,h=at(float(k),e*(W[k]+1.35)); FL.append((k,x,ground(x,z),z,h+np.pi,(i+(1 if e>0 else 0))%3))
addF(START-34,10,9); addF(FIN-40,8,9)
for _,s in LM: addF(int(s)-14,4,9)
for k,x,y,z,h,i in FL:
    b=bag(k); p=(x,y,z); FC=np.c_[np.tile(enc((1,1,1)),(len(FP),1)),np.clip(FX.ravel()/.98,0,1)]; nn=loc2w((0,0,0),h,np.tile([0,0,1.],(len(FP),1))); b.add(loc2w(p,h,FP),FF if np.cross(FP[FF[0,1]]-FP[FF[0,0]],FP[FF[0,2]]-FP[FF[0,0]])[2]>0 else FF[:,::-1],f'Flag_f{i}',FU,FC,N=nn)
    for V,F in(tubeg((0,0,0),(0,4.75,0),.03,.02,8),boxg(.5,.06,.5,0,.03,0)): b.add(loc2w(p,h,V),F,'Paint',None,[*enc((.68,.70,.71)),.3])
# 路燈
T=json.load(open('/home/claude/race/raw/track.json')); from scipy.spatial import cKDTree
kt=cKDTree(TR); nl=0
for l in T['lamps']:
    d,i=kt.query([l[0],l[2]]); s,o,_=proj(np.array([l[0]]),np.array([l[2]]),np.array([i]))
    if d<200 and abs(o[0])<=W[i]+.9: continue
    nl+=1; b=bag(i); p=(l[0],l[1],l[2]); h=l[3]; DK=[*enc((.012,.012,.013)),.45]
    for V,F in(tubeg((0,0,0),(0,3.7,0),.085,.06,12),tubeg((0,0,0),(0,.35,0),.13,.12,12),boxg(.07,.1,1.5,0,3.55,0),boxg(.42,.15,.62,0,3.6,.72),boxg(.42,.15,.62,0,3.6,-.72)): b.add(loc2w(p,h,V),F,'Paint',None,DK)
    for e in(-1,1): V,F=boxg(.36,.03,.54,0,3.52,.72*e); b.add(loc2w(p,h,V),F,'LampC',None,[*enc((.9,.82,.64)),.4])
for k,b in sorted(D.items()): tot['decor']=tot.get('decor',0)+b.out(f'SM_D_Decor_{k:02d}')
# 熱氣球
from scipy.interpolate import CubicSpline
pr=np.array([[0,0],[1.2,.1],[2.3,1.2],[4.6,4.2],[6.6,7.6],[7.2,10.4],[6.6,13.2],[4.6,15.4],[2.2,16.5],[0,16.8]]); cs=CubicSpline(np.r_[0,np.cumsum(np.hypot(*np.diff(pr,axis=0).T))],pr); L=cs(np.linspace(0,cs.x[-1],48)).clip(0)
for i,(s,o,y) in enumerate([[380,95,62],[600,140,84],[980,-150,70],[1500,-190,96],[2050,-140,60],[2380,180,90],[2720,120,120],[3080,130,74],[130,-170,105]]):
    x,z,_=at(s/3281*TN,float(o)); sc=1.15+(i%3)*.25; b=Bag(); a=np.arange(65)/64*2*np.pi; gore=1+.018*np.abs(np.sin(a*8))
    P=np.stack([L[:,:1]*np.cos(a)*gore,np.broadcast_to(L[:,1:]+4,(48,65)),-L[:,:1]*np.sin(a)*gore],-1); F=grid(P); Q=P.reshape(-1,3); g=np.cross(Q[F[:,1]]-Q[F[:,0]],Q[F[:,2]]-Q[F[:,0]]); F=np.where((g*(Q[F].mean(1)-[0,12,0])).sum(1)[:,None]<0,F[:,::-1],F); U=np.stack(np.broadcast_arrays(a/(2*np.pi),np.linspace(0,1,48)[:,None]),-1).reshape(-1,2)
    p=(x,ground(x,z)+y,z); b.add(loc2w(p,.7*i,Q*sc),F,f'Sign_b{i}',U,[*enc((1,1,1)),.62],smooth=True)
    for V,F in(boxg(1.7,1.2,1.7,0,.6,0),boxg(1.8,.1,1.8,0,1.2,0)): b.add(loc2w(p,.7*i,V*sc),F,'Paint',None,[*enc((.19,.085,.02)),.8])
    for u in(-1,1):
        for v in(-1,1): V,F=tubeg((u*.75,1.2,v*.75),(u*1.1,4.3,v*1.1),.03,n=6); b.add(loc2w(p,.7*i,V*sc),F,'Paint',None,DRK)
    A,c2=PAL[i%5][0],PAL[(i+2)%5][0]; im=Image.new('RGB',(2048,1024)); d=ImageDraw.Draw(im)
    for k in range(16): d.rectangle([k*128,0,k*128+127,1024],fill=[A,'#f6f1e2',c2,'#f6f1e2'][k%4])
    d.rectangle([0,384,2048,520],fill='#1c2536' if i%2 else A); [d.ellipse([k*128+28,416,k*128+100,488],fill='#f6f1e2') for k in range(16)]; save(im,f'b{i}',(2048,1024)); tot['balloon']=tot.get('balloon',0)+b.out(f'SM_D_Balloon_{i}')
print(tot,'arrows',na,'flags',len(FL),'lamps',nl)
