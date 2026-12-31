import json,numpy as np,sys
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
R=np.load('occ/r.npz'); seen,mx,pv,kind=R['seen'],R['mx'],R['pv'],R['kind']; H=json.load(open('occ/h.json'))
VB=np.fromfile('occ/v.bin',np.uint8).reshape(-1,24); IB=np.fromfile('occ/i.bin',np.uint32); vo=io=0; P=[];I=[];CH=[]
for k,(b,nv,ni,off,sc,um,bx) in enumerate(H):
    v=VB[vo:vo+nv]; P.append(v[:,:6].copy().view(np.int16).reshape(-1,3)*sc+np.array(off)); I.append(IB[io:io+ni].reshape(-1,3).astype(np.int64)+vo); CH.append(np.full(ni//3,k)); vo+=nv; io+=ni
P=np.concatenate(P);I=np.concatenate(I);CH=np.concatenate(CH); N=len(I); assert N==len(seen)
_,w=np.unique(np.round(P*50).astype(np.int64),axis=0,return_inverse=True); w=w.ravel(); T=w[I]
n=w.max()+1; g=coo_matrix((np.ones(2*N),(np.r_[T[:,0],T[:,0]],np.r_[T[:,1],T[:,2]])),shape=(n,n)); nc,lab=connected_components(g,False); C=lab[T[:,0]]
cs=np.bincount(C,seen,nc); ct=np.bincount(C,minlength=nc)
print('元件',nc)
for t in(0,20,60,150,400,1000): print('元件總像素<=',t,ct[cs<=t].sum())
c=P[I].mean(1); 
for S in(8,16):
    _,q=np.unique(np.floor(c[:,[0,2]]/S).astype(int),axis=0,return_inverse=True); q=q.ravel(); s=np.bincount(q,seen); t=np.bincount(q); print('格',S,len(t),[(x,int((s<=x).sum()),int(t[s<=x].sum())) for x in(0,50,200,600,2000,5000)])
print('---')
S=8; _,q=np.unique(np.floor(c[:,[0,2]]/S).astype(int),axis=0,return_inverse=True); q=q.ravel(); s=np.bincount(q,seen)
isdec=np.isin(kind[CH],[2])
drop=(cs[C]<=60)|(s[q]<=600)|(seen==0)
dec_keep=isdec&(seen>0); drop&=~dec_keep
print('刪',drop.sum(),'/',N,'整塊刪的格子',(s<=600).sum())
keep=~drop; lay={}
nH=[];VO=[];IO=[];old=[]
vo=io=0;to=0
for k,(b,nv,ni,off,sc,um,bx) in enumerate(H):
    v=VB[vo:vo+nv]; ix=IB[io:io+ni].reshape(-1,3); m=keep[to:to+ni//3]; vo+=nv;io+=ni;to+=ni//3
    ix=ix[m].ravel()
    if not len(ix): continue
    u,first=np.unique(ix,return_index=True); order=u[np.argsort(first)]; mp=np.zeros(nv,np.int64); mp[order]=np.arange(len(order)); vv=v[order]; jj=mp[ix].astype(np.uint32)
    pp=vv[:,:6].copy().view(np.int16).reshape(-1,3)*sc+np.array(off); bb=[float(np.floor(x*10)/10) for x in pp.min(0)]+[float(np.ceil(x*10)/10) for x in pp.max(0)]
    nH.append([b,len(vv),len(jj),off,sc,um,bb]); VO.append(vv);IO.append(jj);old.append(k)
    L=vv[:,20]; Lk=kind[k]
    if Lk==0:
        lay.setdefault('A5',set()).update(L[L<64].tolist()); lay.setdefault('A2',set()).update((L[(L>=64)&(L<250)]-64).tolist()); lay.setdefault('N',set()).update(vv[:,21].tolist())
    if Lk==1: lay.setdefault('AL',set()).update(L.tolist())
print('塊',len(nH),'頂點',len(VB),'->',sum(map(len,VO)),'三角',N,'->',sum(map(len,IO))//3); print({k:len(v) for k,v in lay.items()})
idx=old+list(range(len(H),pv.shape[1])); p=pv[:,idx]
# 每段前後各多看一段
a=p>=24; a[1:]|=p[:-1]>=24; a[:-1]|=p[1:]>=24
print('每段平均留',a[:,:len(old)].sum(1).mean(),'/',len(old),'地面',a[:,len(old):].sum(1).mean(),'/',pv.shape[1]-len(H))
import base64
vis=np.packbits(a,axis=1,bitorder='little'); np.concatenate(VO).tofile('occ/v2.bin'); np.concatenate(IO).tofile('occ/i2.bin'); json.dump({'H':nH,'v':base64.b64encode(vis.tobytes()).decode()},open('occ/h2.json','w'))
