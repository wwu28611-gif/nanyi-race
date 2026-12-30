"""網頁版整個校園 → Unreal 用的合併模型（依建築／地塊分開，方便剔除）"""
from mesh import *
import mesh, collections
RAW='/home/claude/camp/raw/'; mesh.OUT='/home/claude/camp/Mesh/'
J=json.load(open(RAW+'meta.json')); MM=J['mats']; DM=J['dims']
f32=lambda n:np.fromfile(RAW+n,np.float32)
OX,OZ=(1484-1000)*.69,(1420-1030)*.69; HZ=13.28
loc=lambda x,z:(.8*(x-OX)-.6*(z-OZ),.6*(x-OX)+.8*(z-OZ)); wor=lambda a,b:(OX+.8*a+.6*b,OZ-.6*a+.8*b)
SK=2.5; enc=lambda c:np.sqrt(np.clip(np.asarray(c,float)/SK,0,1))
DET={'frameD','railG','steelW','alu','steel','d5T','d5G','d5S','p9G','p9St','barkD','bark','p9B','p2Rod','p4rail','p1net','netB','p6iron','wood','logW','grate','p7grate','fin','brass'}
def matname(m,mi):
    k=m['key']; s=(m['map'] or {}).get('src')
    if mi in(0,1,2,3): return None
    if mi in(4,5,6,7): return 'Water'
    if m['bl']!=1 or mi in(280,281,282,283): return None
    if s=='leaf.webp': return 'Leaf'
    if k in('glass','teal'): return 'Glass'
    if mi in(33,285) or k in('lampW',): return 'LampC'
    if s is None: return 'Paint'
    if s.startswith('cv'):
        r=m['map']['rep']; return ('SignA_' if m['tr'] or m['at'] else 'Sign_')+s[2:-4]
    return 'T_'+s.split('.')[0]
B=[b for b in J['b'] if b['p']]
def poly_d(P,x,z):
    P=np.array(P);n=len(P);d=np.full(len(x),1e9);ins=np.zeros(len(x),bool)
    for i in range(n):
        a,b=P[i],P[(i+1)%n];e=b-a;t=np.clip(((x-a[0])*e[0]+(z-a[1])*e[1])/(e@e+1e-9),0,1);d=np.minimum(d,np.hypot(x-a[0]-t*e[0],z-a[1]-t*e[1]));c=((a[1]>z)!=(b[1]>z));q=np.where(c,(b[0]-a[0])*(z-a[1])/(b[1]-a[1]+1e-12)+a[0],-1e9);ins^=c&(x<q)
    return np.where(ins,0,d)
def gather():
    out=collections.defaultdict(list)
    for e in J['meta']:
        if not e['cn'].startswith('Mesh'): continue
        m=MM[e['mat']]; name=matname(m,e['mat'])
        if name is None or name=='Water': continue
        i=e['id']; P=f32(f'{i}.p').reshape(-1,3); N=f32(f'{i}.n').reshape(-1,3) if e['hasN'] else None; U=f32(f'{i}.u').reshape(-1,2) if e['hasU'] else np.zeros((len(P),2),np.float32)
        I=np.fromfile(RAW+f'{i}.i',np.uint32).astype(int) if e['ni'] else np.arange(len(P)); C=f32(f'{i}.c').reshape(-1,e['cs'])[:,:3] if e['hasC'] else None
        if m['map']: U=U*m['map']['rep']+m['map']['off']
        mats=[np.array(e['M']).reshape(4,4).T]; ks=None
        if e['inst']: im=f32(f'{i}.m').reshape(-1,4,4).transpose(0,2,1); mats=[mats[0]@q for q in im]; ks=f32(f'{i}.k').reshape(-1,3) if e['ic'] else None
        T=I.reshape(-1,3); p0=P[T]; u0=U[T]; n0=N[T] if N is not None else None; c0=C[T] if C is not None else None; col=np.array(m['col'])
        ro=m.get('r') if m.get('r') is not None else .7
        for j,Q in enumerate(mats):
            p=p0@Q[:3,:3].T+Q[:3,3]; g=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]); ar=np.linalg.norm(g,axis=1); ok=ar>1e-9
            if n0 is not None: n=n0@np.linalg.inv(Q[:3,:3]); n/=np.linalg.norm(n,axis=2,keepdims=True)+1e-9
            else: n=np.repeat((g/(ar[:,None]+1e-12))[:,None],3,1)
            c=np.broadcast_to(col,(len(p),3,3)).copy()
            if c0 is not None: c=c*c0
            if ks is not None: c=c*ks[j]
            fl=(g*n.mean(1)).sum(1)<0; o=np.where(fl[:,None],np.array([0,2,1]),np.array([0,1,2])); R_=np.arange(len(p))[:,None]
            p,n,uu,c=p[R_,o],n[R_,o],u0[R_,o],c[R_,o]; 
            out[(name,m['key'] in DET or (not m['key'] and e['mat'] in(55,58,60,62)))].append((p[ok],n[ok],uu[ok],np.concatenate([enc(c),np.full(c.shape[:2]+(1,),np.clip(ro,.03,1))],-1)[ok]))
    return out
def build():
    G_=gather(); PT=collections.defaultdict(list); cut=0
    for (name,det),L in G_.items():
        p=np.concatenate([l[0] for l in L]);n=np.concatenate([l[1] for l in L]);u=np.concatenate([l[2] for l in L]);c=np.concatenate([l[3] for l in L]); q=p.mean(1)
        a,b=loc(q[:,0],q[:,2]); k=~((a>-26.5)&(a<13)&(b>-16)&(b<14)); cut+=(~k).sum(); p,n,u,c,q=p[k],n[k],u[k],c[k],q[k]
        if not len(p): continue
        bi=np.full(len(p),-1);bd=np.full(len(p),6.0)
        for i,bb in enumerate(B):
            P=np.array(bb['p']);r=(q[:,0]>P[:,0].min()-6)&(q[:,0]<P[:,0].max()+6)&(q[:,2]>P[:,1].min()-6)&(q[:,2]<P[:,1].max()+6)
            if r.any(): w=np.where(r)[0]; d=poly_d(bb['p'],q[w,0],q[w,2]); s=d<bd[w]; bi[w[s]]=i; bd[w[s]]=d[s]
        cell=290; tx=np.floor(q[:,0]/cell).astype(int);tz=np.floor(q[:,2]/cell).astype(int); far=(np.abs(q[:,0]-3)>720)|(np.abs(q[:,2])>730); tx=np.where(far,np.floor(q[:,0]/1100).astype(int)*4,tx); tz=np.where(far,np.floor(q[:,2]/1100).astype(int)*4,tz)
        key=np.where(bi>=0,10**6+bi,(tx+500)*1000+tz+500); kind=0
        for v in np.unique(key):
            s=key==v; g=('B%02d'%(v-10**6)) if v>=10**6 else 'T%d_%d'%(v//1000,v%1000); kd='F' if name=='Leaf' else 'D' if det and not far[s].all() else 'M'; PT[(g,kd)].append((name,p[s],n[s],u[s],c[s]))
    rep={}; print('cut',cut)
    for (g,kind),L in sorted(PT.items()):
        clear(); names=[]; mi=[]
        L.sort(key=lambda l:l[0]); 
        for l in L:
            if l[0] not in names: names.append(l[0])
            mi+= [names.index(l[0])]*len(l[1])
        p=np.concatenate([l[1] for l in L]);n=np.concatenate([l[2] for l in L]);u=np.concatenate([l[3] for l in L]);c=np.concatenate([l[4] for l in L]); m=len(p)
        V=p.reshape(-1,3)[:,[0,2,1]]*[1,-1,1]; NN=n.reshape(-1,3)[:,[0,2,1]]*[1,-1,1]; U=u.reshape(-1,2)
        # 換軸後手性翻轉一次，Blender 是右手、y 反向 → 仍為右手，面向不變
        F=np.arange(m*3).reshape(-1,3); Vq,inv=np.unique(np.round(V,4),axis=0,return_inverse=True); F=inv.reshape(-1,3); good=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2])
        F=F[good]; cr=np.repeat(good,3); o=emit('SM_C_%s_%s'%(g,kind),Vq,F.tolist(),names,list(np.array(mi)[good]),U[cr],U[cr],NN[cr].tolist(),c.reshape(-1,4)[cr])
        if len(o.data.polygons)!=len(F): print('!!',g,len(F),len(o.data.polygons))
        export(o); lo,hi=Vq.min(0),Vq.max(0); rep['SM_C_%s_%s'%(g,kind)]=dict(t=int(len(F)),n=B[int(g[1:])]['n'] if g[0]=='B' else '',c=[round(float((lo[i]+hi[i])/2),1) for i in range(3)],s=[round(float(hi[i]-lo[i]),1) for i in range(3)],m=names)
    json.dump(rep,open('/home/claude/camp/rep.json','w'),ensure_ascii=False); print(len(rep),sum(r['t'] for r in rep.values()))
if __name__=='__main__': build()
