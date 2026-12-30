import sys; sys.path.insert(0,'/home/claude/ue/Tools')
from mesh import *
import mesh,hashlib,cv2,collections,shutil,json
R='/home/claude/uer/xw/raw/'; O='/home/claude/uer/Raw/'; mesh.OUT=O+'Mesh/'
M=json.load(open(R+'meta.json')); dead=np.fromfile(R+'dead.bin',np.uint8); mid=np.fromfile(R+'mid.bin',np.uint16)
P=np.fromfile(R+'pos.bin',np.float32).reshape(-1,3,3); NO=np.fromfile(R+'nor.bin',np.float32).reshape(-1,3,3); U=np.fromfile(R+'uv.bin',np.float32).reshape(-1,3,2); C=np.fromfile(R+'col.bin',np.uint8).reshape(-1,3)/200.
nt=np.bincount(mid[dead==0],minlength=len(M['mats']))
h2={}; slot=[]; info={}
for i,m in enumerate(M['mats']):
    s=None
    if nt[i] and m['bl']==1:
        mp=m['map']; ro=.7 if m['r'] is None else m['r']; mx=max(m['col'])
        if mp is None:
            if m['tr']: s='Glass' if ro<.4 else None
            elif m['ne'] and m['em'] and max(m['em'])>.05 and mx>.3: s='LampC'
            elif ro<=.16 and mx<.35: s='Glass'
            else: s='Paint'
        elif mp['src']=='leaf.webp': s='Leaf'
        elif mp['src']: s='T_'+mp['src'].split('.')[0]
        elif not mp['data']:
            f=R+f"tex{mp['id']}.png"; k=hashlib.md5(open(f,'rb').read()).hexdigest(); j=h2.setdefault(k,mp['id'])
            im=cv2.imread(f,-1); al=im.shape[2]==4 and im[...,3].min()<250
            s=('SignA_c%d' if al and (m['tr'] or m['at']) else 'Sign_c%d')%j; info[s]=(j,im.shape[1],im.shape[0])
    slot.append(s)
print('drop',sum(int(nt[i]) for i in range(len(slot)) if slot[i] is None))
for s,(j,w,h) in info.items():
    n=s.split('_')[1]; im=cv2.imread(R+f'tex{j}.png',-1); p=lambda v:min(2048,2**int(np.ceil(np.log2(v))))
    if (p(w),p(h))!=(w,h): im=cv2.resize(im,(p(w),p(h)),interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(O+f'Tex/T_S_{n}_BC.png',im if s.startswith('SignA') else im[...,:3])
for s in {s for s in slot if s and s.startswith('T_')}:
    for k in('BC','N'): shutil.copy(f'/home/claude/camp/Tex/T_W_{s[2:]}_{k}.png',O+'Tex/')
shutil.copy('/home/claude/camp/Tex/T_CLeaf_BC.png',O+'Tex/')
names=sorted({s for s in slot if s}); ni={s:i for i,s in enumerate(names)}; sid=np.array([ni[s] if s else -1 for s in slot]); T=sid[mid]; ok=(dead==0)&(T>=0)
mc=np.array([m['col'] for m in M['mats']],np.float32); mr=np.array([.7 if m['r'] is None else m['r'] for m in M['mats']],np.float32)
g=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); ar=np.linalg.norm(g,axis=1); ok&=ar>1e-8
P,NO,U,C,T,mi,g=[a[ok] for a in(P,NO,U,C,T,mid,g)]
fl=(g*NO.mean(1)).sum(1)<0; o=np.where(fl[:,None],[0,2,1],[0,1,2]); rr=np.arange(len(P))[:,None]; P,NO,U=P[rr,o],NO[rr,o],U[rr,o]
# 單片牆翻到看得見的那一面
from mathutils.bvhtree import BVHTree
import time; t0=time.time(); lfm=T==ni['Leaf']; S_=np.where(~lfm)[0]; tr=BVHTree.FromPolygons(P[S_].reshape(-1,3).tolist(),np.arange(len(S_)*3).reshape(-1,3).tolist()); g=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); ar=np.linalg.norm(g,axis=1); un=g/ar[:,None]; cen=P.mean(1); flip=np.zeros(len(P),bool); cand=S_[ar[S_]>.02]; rc=tr.ray_cast
rng=np.random.default_rng(1); nf=0
strp=json.load(open('/home/claude/uer/work/strip.json')); EY=np.array([[strp['TR'][k][0],strp['H'][k][10]+h_,strp['TR'][k][1]] for k in range(0,2550,6) for h_ in(1.7,)]); from scipy.spatial import cKDTree
_,NE=cKDTree(EY[:,[0,2]]).query(cen[:,[0,2]],k=1); ntk=0
for i in cand:
    n=un[i]; c=cen[i]; v=[0,0]
    for c_,k in ([(c,k) for k in(-9,-4,-1,0,1,4,9)] if ar[i]<1 else [(c*.12+P[i][q]*.88,k) for q in(0,1,2) for k in(-9,-4,-1,1,4,9)]+[((P[i][q]+P[i][q-1])/2*.92+c*.08,k) for q in(0,1,2) for k in(-9,0,9)]+[(c,0),(c,5)]):
        e=EY[min(max(NE[i]+k,0),len(EY)-1)]-c_; L=np.linalg.norm(e); e=e/L; q=e@n
        if abs(q)<.03 or L>450: continue
        sd=1 if q>0 else -1
        if v[0 if sd>0 else 1]<3 and not rc((c_+n*sd*.012+e*.003).tolist(),e.tolist(),L-.5)[0]: v[0 if sd>0 else 1]+=1
    if v[0]!=v[1]: ntk+=1; flip[i]=v[1]>v[0]; continue
    n=un[i]; t=np.cross(n,(0,1,0) if abs(n[1])<.9 else (1,0,0)); t/=np.linalg.norm(t); b_=np.cross(n,t); c=cen[i]; op=[0.,0.]
    for sd in(1,-1):
        for q,(x,y) in enumerate(((0,0),(.8,.2),(-.5,.7),(-.3,-.8),(1.5,.6),(-1.4,.9),(.4,1.8),(.2,-1.7))):
            d=n*sd+t*x+b_*y; d/=np.linalg.norm(d); d[1]=abs(d[1])+.06; d/=np.linalg.norm(d); d=d if d@n*sd>.02 else None
            if d is None: continue
            h=rc((c+n*sd*.01).tolist(),d.tolist(),250.); op[0 if sd>0 else 1]+=.02*min(h[3],20.)/20 if h[0] else 1.
    if op[1]>op[0]+.9 or (op[0]<.5 and op[1]<.5 and op[1]>op[0]*2.5+.02): flip[i]=True
print('賽道看得到',ntk,'翻面',flip.sum(),'/',len(cand),time.time()-t0,flush=True); P[flip]=P[flip][:,[0,2,1]]; U[flip]=U[flip][:,[0,2,1]]; NO[flip]=-NO[flip][:,[0,2,1]]
C=np.clip(C*mc[mi],0,None); C=np.concatenate([np.sqrt(np.clip(C/2.5,0,1)),np.clip(mr[mi],.03,1)[:,None]],1)
q=P.mean(1); B=[b for b in M['b'] if b['p']]
def poly_d(Q,x,z):
    Q=np.array(Q);n=len(Q);d=np.full(len(x),1e9);ins=np.zeros(len(x),bool)
    for i in range(n):
        a,b=Q[i],Q[(i+1)%n];e=b-a;t=np.clip(((x-a[0])*e[0]+(z-a[1])*e[1])/(e@e+1e-9),0,1);d=np.minimum(d,np.hypot(x-a[0]-t*e[0],z-a[1]-t*e[1]));c=((a[1]>z)!=(b[1]>z));k=np.where(c,(b[0]-a[0])*(z-a[1])/(b[1]-a[1]+1e-12)+a[0],-1e9);ins^=c&(x<k)
    return np.where(ins,0,d)
bi=np.full(len(P),-1);bd=np.full(len(P),6.)
for i,b in enumerate(B):
    Q=np.array(b['p']);r=(q[:,0]>Q[:,0].min()-6)&(q[:,0]<Q[:,0].max()+6)&(q[:,2]>Q[:,1].min()-6)&(q[:,2]<Q[:,1].max()+6)
    if r.any(): w=np.where(r)[0]; d=poly_d(b['p'],q[w,0],q[w,2]); s=d<bd[w]; bi[w[s]]=i; bd[w[s]]=d[s]
cell=180; far=(np.abs(q[:,0]-3)>720)|(np.abs(q[:,2])>730); cs=np.where(far,1100,cell); tx=np.floor(q[:,0]/cs).astype(int)*np.where(far,6,1); tz=np.floor(q[:,2]/cs).astype(int)*np.where(far,6,1)
key=np.where(bi>=0,10**6+bi,(tx+500)*1000+tz+500); lf=T==ni['Leaf']; rep={}; tot=0
np.savez('/home/claude/uer/xw/bld.npz',P=P.astype(np.float32),T=T); json.dump(names,open('/home/claude/uer/xw/slots_c.json','w'))
for v in np.unique(key):
    base=('B%02d'%(v-10**6)) if v>=10**6 else 'T%d_%d'%(v//1000,v%1000)
    for kd,s in(('M',(key==v)&~lf),('F',(key==v)&lf)):
        w=np.where(s)[0]
        if not len(w): continue
        w=w[np.argsort(T[w],kind='stable')]; clear(); u,m_=np.unique(T[w],return_inverse=True)
        V=P[w].reshape(-1,3)[:,[0,2,1]]*[1,-1,1]; NN=NO[w].reshape(-1,3)[:,[0,2,1]]*[1,-1,1]; Vq,inv=np.unique(np.round(V,4),axis=0,return_inverse=True); F=inv.reshape(-1,3); good=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]); cr=np.repeat(good,3); F=F[good]
        NN=NN/(np.linalg.norm(NN,axis=1,keepdims=True)+1e-9); uv=U[w].reshape(-1,2)[cr]; cc=np.repeat(C[w],3,0)[cr]; nm=f'SM_C_{base}_{kd}'
        ob=emit(nm,Vq,F.tolist(),[names[k] for k in u],m_[good].tolist(),uv,uv,NN[cr].tolist(),cc); export(ob); tot+=len(F); rep[nm]=dict(t=len(F),n=B[v-10**6]['n'] if v>=10**6 else '',m=[names[k] for k in u],lo=Vq.min(0).round(1).tolist(),hi=Vq.max(0).round(1).tolist())
json.dump(rep,open('/home/claude/uer/xw/rep.json','w'),ensure_ascii=False); print('TOTAL',len(rep),tot,len(names)); print(names)
