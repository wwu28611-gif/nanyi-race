import sys; sys.path[:0]=['/home/claude/ue/Tools','/home/claude/uer/xw']
from fr import *
import cv2,shutil
R='/home/claude/uer/xw/raw/'; M=json.load(open(R+'meta.json'))
# ---- 校園地面
NX,NZ,GS,X0,Z0=347,356,4,-690.,-710.7; HF=np.fromfile(R+'hf.bin',np.float32).reshape(NZ,NX).astype(float)
gy,gx=np.gradient(HF,GS); NG=np.stack([-gx,np.ones_like(gx),-gy],-1)
from scipy.spatial import cKDTree
kt=cKDTree(TR); cx,cz=np.meshgrid(X0+(np.arange(NX-1)+.5)*GS,Z0+(np.arange(NZ-1)+.5)*GS); dc=kt.query(np.c_[cx.ravel(),cz.ravel()])[0].reshape(cx.shape)
def surf(x,z):
    """地面高：hAt，賽道下方壓低"""
    y=hAt(x,z); d,i=kt.query(np.c_[x,z]); m=d<13
    if m.any():
        s,o,k=proj(x[m],z[m],i[m]); w=W[k]; a=np.abs(o); drop=np.interp(a-w,[-.7,.25,1.9],[.12,.035,0]); ys=strip(s,np.clip(o,-10,10)); t=np.clip((w+1.9-a)/.8,0,1); ym=y[m]*(1-t)+ys*t; y[m]=ym-drop
    return y
def tile(ii,jj):
    P=[];N=[];F=[];o=0; b=(slice(jj,min(jj+44,NZ-1)),slice(ii,min(ii+44,NX-1)))
    J,I=np.mgrid[b]
    for lo,hi,n in((0,12,8),(12,27,3),(27,1e9,1)):
        k=(dc[b]>=lo)&(dc[b]<hi); j,i=J[k],I[k]
        if not len(j): continue
        u,v=np.meshgrid(np.arange(n+1)/n,np.arange(n+1)/n); m=(n+1)**2; x=X0+(i[:,None]+u.ravel())*GS; z=Z0+(j[:,None]+v.ravel())*GS
        a,b_,c,d=NG[j,i],NG[j,i+1],NG[j+1,i],NG[j+1,i+1]; uu=u.ravel()[None,:,None];vv=v.ravel()[None,:,None]; nn=(a[:,None]*(1-uu)*(1-vv)+b_[:,None]*uu*(1-vv)+c[:,None]*(1-uu)*vv+d[:,None]*uu*vv)
        y=surf(x.ravel(),z.ravel()); P.append(np.c_[x.ravel(),y,z.ravel()]); N.append(nn.reshape(-1,3)); K=np.arange(m).reshape(n+1,n+1); a,b1,c,d=K[:-1,:-1].ravel(),K[:-1,1:].ravel(),K[1:,:-1].ravel(),K[1:,1:].ravel()
        f=np.concatenate([np.stack([a,c,b1],1),np.stack([b1,c,d],1)]); F.append((f[None]+(np.arange(len(j))*m)[:,None,None]).reshape(-1,3)+o); o+=len(P[-1])
    P,N,F=np.vstack(P),np.vstack(N),np.vstack(F); _,ix,inv=np.unique(np.round(P,4),axis=0,return_index=True,return_inverse=True); return P[ix],N[ix],inv.reshape(-1)[F]
tot=0
for jj in range(0,NZ-1,44):
    for ii in range(0,NX-1,44):
        P,N,F=tile(ii,jj); gout(f'SM_CG_{ii//44}_{jj//44}',P,N,F,'CGround'); tot+=len(F)
def raw(i,ix=True):
    P=np.fromfile(R+f'o{i}.p',np.float32).reshape(-1,3).astype(float); o=M['other'][i]; F=(np.fromfile(R+f'o{i}.i',np.uint32).astype(int) if o['ni'] else np.arange(len(P))).reshape(-1,3); A=np.array(o['M']).reshape(4,4).T; P=P@A[:3,:3].T+A[:3,3]
    g=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); s=np.sign(g[:,1:2]); g*=np.where(s==0,1,s); N=np.zeros_like(P); [np.add.at(N,F[:,k],g) for k in range(3)]; N+=[0,1e-6,0]; u=np.unique(F); r=np.full(len(P),-1); r[u]=np.arange(len(u)); return P[u],N[u],r[F],u
for i in range(65,139): P,N,F,_=raw(i); gout(f'SM_CG_Out_{i}',P,N,F,'CGroundOut'); tot+=len(F)
P,N,F,_=raw(139); gout('SM_CG_Seam',P,N,F,'CGround')
P,N,F,u=raw(140); c=np.fromfile(R+'o140.c',np.float32).reshape(-1,3)[u]; gout('SM_CG_Ring',P,N,F,'Paint',np.c_[enc(c),np.full(len(P),.95)])
PP,FF,o=[],[],0
for i in range(141,145):
    P,_,F,_=raw(i); print('water',i,P.min(0).round(1),P.max(0).round(1),len(F)); PP.append(P);FF.append(F+o);o+=len(P)
P=np.vstack(PP); gout('SM_CG_Water',P,np.tile([0,1.,0],(len(P),1)),np.vstack(FF),'CWater')
print('ground tris',tot)
# ---- 遮罩貼圖：沿用 cground.tex
src=open('/home/claude/ue/Tools/cground.py').read(); D=M['D']; q='/home/claude/uer/xw/cg/'; os.makedirs(q+'raw',exist_ok=True); os.makedirs(q+'Tex',exist_ok=True)
json.dump({'dims':dict(nx=NX,nz=NZ,gs=4,x0=X0,z0=Z0,W=D['W'],H=D['H'],sw=2774,sh=2843,ow=[1088,1104,-2048,-2176,4,4]),'meta':[]},open(q+'raw/meta.json','w'))
for a,b in(('hf.bin','hf.f32'),('O_s2.bin','sd.f32'),('O_sd.bin','osd.f32'),('O_cl.bin','ocl.u8'),('wt0.png','wt.png'),('paint.png','pt.png')): shutil.copy(R+a,q+'raw/'+b)
g={}; exec(compile(src.split("if __name__")[0].replace("C='/home/claude/camp/'",f"C='{q}'"),'cg','exec'),g); g['tex'](); shutil.copytree(q+'Tex',OUTR+'Tex',dirs_exist_ok=True)
json.dump([["M_C_Ground","",[X0,Z0,D['W'],D['H']]],["M_C_GroundOut","Out",[-2048,-2176,4352,4416]]],open(OUTR+'ground.json','w'))
